"""
Окно аналитики испытаний (AnalyticsWindow).

Две вкладки:
  • «Обзор» — сводные KPI и 4 графика по всему массиву испытаний с фильтрами
    (период / DN / PN).
  • «Анализ серии испытаний» — детальный разбор одной серии (циклы, тренд).

Данные читаются напрямую из таблицы `tests` и из серий (`test_groups`).
Окно работает только на чтение — экспорта/правок отсюда не производится.

Цветовая схема статусов совпадает с main.py `StatusDelegate.STATUS_COLORS`.
Категорийная палитра дефектов и последовательная (воронка) — из валидированной
палитры скилла dataviz.
"""

import json
from datetime import datetime
from typing import TYPE_CHECKING, cast

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QComboBox,
    QDateEdit, QPushButton, QFrame, QMessageBox, QTabWidget, QWidget,
    QCompleter, QLayout, QSizePolicy, QScrollArea,
)
from PySide6.QtGui import QGuiApplication
from PySide6.QtCore import Qt, QDate, QRect, QSize, QPoint, QEvent

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from Styles import AppStyle

if TYPE_CHECKING:
    from database import Database


# ─────────────────────────────────────────────────────────────────────────────
# Константы цветов и колонок
# ─────────────────────────────────────────────────────────────────────────────

# Единая палитра статусов (точные HEX из main.py StatusDelegate.STATUS_COLORS)
STATUS_COLORS = {
    "Запланировано": "#3B82F6",   # синий
    "В работе":      "#F59E0B",   # янтарный
    "Пройдено":      "#22C55E",   # зелёный
    "Не пройдено":   "#EF4444",   # красный
}
STATUS_ORDER = ["Пройдено", "В работе", "Не пройдено", "Запланировано"]

# Категорийная палитра (dataviz, light-режим) — для категорий дефектов
CATEGORY_PALETTE = [
    "#2a78d6", "#1baf7a", "#eda100", "#008300",
    "#4a3aa7", "#e34948", "#e87ba4", "#eb6834",
]
OTHER_COLOR = "#9ca3af"  # «Прочее» / нейтральный

# Последовательная (ordinal) шкала синего для воронки — светлый → тёмный
FUNNEL_COLORS = ["#86b6ef", "#3987e5", "#256abf", "#0d366b"]

INK_MUTED = "#6b7280"

# Индексы колонок tests (SELECT * / get_all_tests)
C_ID, C_NUM, C_DN, C_PN, C_TYPE, C_RESOURCE = 0, 1, 2, 3, 4, 5
C_DATE_START, C_DATE_END = 9, 10
C_CYCLES = 19
C_STATUS = 27
C_DEFECTS = 35

MONTHS_RU = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн",
             "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]

NO_DATA_TEXT = "Нет данных за выбранный период"


# ─────────────────────────────────────────────────────────────────────────────
# Мелкие утилиты
# ─────────────────────────────────────────────────────────────────────────────

def _parse_date(value):
    """'yyyy-MM-dd...' → date | None."""
    if not value:
        return None
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _to_int(value):
    """Безопасно приводит текст к целому (иначе 0)."""
    try:
        return int(float(str(value).strip().replace(",", ".")))
    except Exception:
        return 0


def _parse_json(value):
    if not value:
        return {}
    try:
        data = json.loads(value)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


# ─────────────────────────────────────────────────────────────────────────────
# FlowLayout — перенос KPI-карточек при сужении окна
# ─────────────────────────────────────────────────────────────────────────────

class FlowLayout(QLayout):
    def __init__(self, parent=None, spacing=12):
        super().__init__(parent)
        self._items = []
        self._spacing = spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        return size

    def _do_layout(self, rect, test_only):
        x, y, line_height = rect.x(), rect.y(), 0
        for item in self._items:
            hint = item.sizeHint()
            w, h = hint.width(), hint.height()
            next_x = x + w
            if next_x - rect.x() > rect.width() and line_height > 0:
                x = rect.x()
                y = y + line_height + self._spacing
                next_x = x + w
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x + self._spacing
            line_height = max(line_height, h)
        return y + line_height - rect.y()


# ─────────────────────────────────────────────────────────────────────────────
# Основное окно
# ─────────────────────────────────────────────────────────────────────────────

class AnalyticsWindow(QDialog):
    def __init__(self, parent=None, db=None):
        super().__init__(parent)
        if not db or not hasattr(db, "db"):
            QMessageBox.critical(self, "Ошибка", "Нет подключения к базе данных")
            self.reject()
            return
        # cast: наличие БД уже проверено выше — сообщаем анализатору тип Database,
        # чтобы не было ложных «... is not a known attribute of None».
        self.db = cast("Database", db)

        self.setWindowTitle("📊 Аналитика испытаний")
        self.setMinimumSize(980, 640)

        # Окно аналитики всегда светлое, независимо от темы приложения: графики
        # matplotlib и KPI-карточки здесь рисуются с жёстко заданным белым фоном
        # (см. _card()/_new_canvas()), тёмная тема их только испортит.
        # property("themeLocked") — маркер для AppStyle.apply_theme(): она пропускает
        # такие окна при перекраске stylesheet/palette/titlebar остальных окон.
        self.setProperty("themeLocked", True)
        self.setObjectName("analyticsWindowRoot")
        # QPalette одной ставить недостаточно: как только в приложении включена
        # тёмная тема (app.setStyleSheet(...) на QApplication), Qt красит фон
        # дочерних контейнеров (QScrollArea, их viewport, обычные QWidget-страницы
        # внутри вкладок) по стилю приложения, а не по унаследованной палитре
        # диалога — палитра тут не главная. Поэтому фон принудительно фиксируем
        # явным QSS-правилом, привязанным к objectName этого окна: свой стиль
        # виджета всегда приоритетнее унаследованного от QApplication.
        light_bg = AppStyle.LIGHT["BG_MAIN"]
        light_text = AppStyle.LIGHT["TEXT"]
        self.setStyleSheet(AppStyle.light_stylesheet() + f"""
            QDialog#analyticsWindowRoot,
            QDialog#analyticsWindowRoot QWidget,
            QDialog#analyticsWindowRoot QScrollArea,
            QDialog#analyticsWindowRoot QScrollArea > QWidget,
            QDialog#analyticsWindowRoot QTabWidget::pane {{
                background-color: {light_bg};
                color: {light_text};
            }}
        """)
        self.setPalette(AppStyle.light_qpalette())
        AppStyle.apply_native_titlebar(self, force_light=True)
        # QDialog по умолчанию без кнопок свернуть/развернуть — добавляем, чтобы
        # окно можно было развернуть на весь экран.
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )

        # canvas → (ax, artists, labels, annotation) для hover-подсказок
        self._hover = {}
        self._series_ready = False   # вкладка серии рисуется лениво

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)

        self.tabs = QTabWidget()
        self.tabs.currentChanged.connect(self._on_tab_changed)
        root.addWidget(self.tabs)

        self._build_overview_tab()
        self._build_series_tab()

        self.update_overview()

        # Открываемся на 3/4 высоты экрана по центру (не maximized) — окно можно
        # растянуть на весь экран вручную. Фиксированный resize() больше экрана не
        # ставим (Qt ругался «Unable to set geometry»), берём геометрию экрана.
        screen = QGuiApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            w = min(1500, int(avail.width() * 0.85))
            h = int(avail.height() * 0.75)
            self.resize(w, h)
            self.move(avail.x() + (avail.width() - w) // 2,
                      avail.y() + (avail.height() - h) // 2)

    # ── общие мелкие фабрики UI ───────────────────────────────────────────────

    @staticmethod
    def _card(title, value_color=None):
        """Возвращает (QFrame, value_label) — KPI-карточка."""
        frame = QFrame()
        frame.setMinimumSize(176, 90)
        frame.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        frame.setStyleSheet(
            "QFrame { background-color: white; border: 1px solid #e5e7eb;"
            " border-radius: 10px; }"
        )
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(2)

        value = QLabel("—")
        vcolor = value_color or "#111827"
        value.setStyleSheet(
            f"border: none; color: {vcolor}; font-size: 24pt; font-weight: 700;"
        )
        caption = QLabel(title)
        caption.setStyleSheet("border: none; color: #6b7280; font-size: 10pt;")

        lay.addWidget(value)
        lay.addWidget(caption)
        lay.addStretch()
        return frame, value

    def _new_canvas(self, hover=False):
        # Без tight_layout / constrained_layout: их решатель пересчитывается на
        # КАЖДОЙ перерисовке (сотни мс на 4 графика) и всё равно не влезает с
        # длинными подписями узлов — сыпал предупреждениями. Вместо него —
        # фиксированные поля через subplots_adjust в каждом графике (O(1)).
        fig = Figure(figsize=(5, 4))
        fig.patch.set_facecolor("white")
        ax = fig.add_subplot(111)
        canvas = FigureCanvas(fig)
        canvas.setStyleSheet("background-color: white;")
        # matplotlib-канвас перехватывает колесо мыши и не пускает его в скролл —
        # ловим Wheel через eventFilter и прокручиваем охватывающий QScrollArea.
        canvas.installEventFilter(self)
        if hover:
            canvas.mpl_connect("motion_notify_event", self._on_motion)
        return fig, canvas, ax

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Wheel:
            w = obj
            while w is not None:
                if isinstance(w, QScrollArea):
                    sb = w.verticalScrollBar()
                    sb.setValue(sb.value() - event.angleDelta().y())
                    return True
                w = w.parentWidget()
        return super().eventFilter(obj, event)

    @staticmethod
    def _placeholder(ax, text=NO_DATA_TEXT):
        ax.clear()
        ax.text(0.5, 0.5, text, ha="center", va="center",
                transform=ax.transAxes, color=INK_MUTED, fontsize=12)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

    @staticmethod
    def _make_annot(ax):
        annot = ax.annotate(
            "", xy=(0, 0), xytext=(14, 14), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.4", fc="#111827", ec="none"),
            color="white", fontsize=9, zorder=20, annotation_clip=False,
        )
        annot.set_visible(False)
        return annot

    def _on_motion(self, event):
        entry = self._hover.get(event.canvas)
        if not entry:
            return
        ax, artists, labels, annot = entry
        if event.inaxes is not ax:
            if annot.get_visible():
                annot.set_visible(False)
                event.canvas.draw_idle()
            return
        for art, label in zip(artists, labels):
            try:
                hit, _ = art.contains(event)
            except Exception:
                hit = False
            if hit:
                annot.xy = (event.xdata, event.ydata)
                annot.set_text(label)
                annot.set_visible(True)
                event.canvas.draw_idle()
                return
        if annot.get_visible():
            annot.set_visible(False)
            event.canvas.draw_idle()

    # ── данные ────────────────────────────────────────────────────────────────

    def _all_rows(self):
        try:
            return self.db.get_all_tests()
        except Exception as exc:
            print(f"Analytics: ошибка чтения tests: {exc}")
            return []

    def _distinct(self, col_idx):
        vals = set()
        for row in self._all_rows():
            if col_idx < len(row) and row[col_idx] is not None:
                v = str(row[col_idx]).strip()
                if v:
                    vals.add(v)

        def key(x):
            try:
                return (0, float(x), "")
            except Exception:
                return (1, 0.0, x)

        return sorted(vals, key=key)

    def _period_range(self):
        """(lo, hi) как date | None по текущему выбору периода."""
        text = self.comboPeriod.currentText()
        today = QDate.currentDate()
        y = today.year()
        if text.startswith("Всё"):
            return None, None
        if text.startswith("Этот год"):
            return datetime(y, 1, 1).date(), datetime(y, 12, 31).date()
        if text.startswith("Этот квартал"):
            q = (today.month() - 1) // 3
            start = datetime(y, q * 3 + 1, 1).date()
            end_month = q * 3 + 3
            end = QDate(y, end_month, 1)
            end = end.addMonths(1).addDays(-1)
            return start, datetime(end.year(), end.month(), end.day()).date()
        if text.startswith("Этот месяц"):
            start = QDate(y, today.month(), 1)
            end = start.addMonths(1).addDays(-1)
            return (datetime(start.year(), start.month(), start.day()).date(),
                    datetime(end.year(), end.month(), end.day()).date())
        # Произвольный период
        d1 = self.dateFrom.date()
        d2 = self.dateTo.date()
        return (datetime(d1.year(), d1.month(), d1.day()).date(),
                datetime(d2.year(), d2.month(), d2.day()).date())

    def _bucket_mode(self):
        """'month' | 'week' — шаг агрегации графика динамики."""
        text = self.comboPeriod.currentText()
        if text.startswith("Этот месяц"):
            return "week"
        if text.startswith("Произвольный"):
            lo, hi = self._period_range()
            if lo and hi and (hi - lo).days < 35:
                return "week"
            return "month"
        return "month"

    def _filtered_rows(self):
        lo, hi = self._period_range()
        dn = self.comboDN.currentText()
        pn = self.comboPN.currentText()
        out = []
        for row in self._all_rows():
            ds = _parse_date(row[C_DATE_START])
            if lo is not None:
                if ds is None or ds < lo:
                    continue
            if hi is not None:
                if ds is None or ds > hi:
                    continue
            if dn != "Все" and str(row[C_DN]).strip() != dn:
                continue
            if pn != "Все" and str(row[C_PN]).strip() != pn:
                continue
            out.append(row)
        return out

    # ══════════════════════════════════════════════════════════════════════════
    #  Вкладка «Обзор»
    # ══════════════════════════════════════════════════════════════════════════

    def _build_overview_tab(self):
        # Контент ограничен по ширине и центрируется; при нехватке высоты окна
        # появляется вертикальный скролл, а графики сохраняют минимальный размер
        # (иначе нижние подписи становятся нечитаемыми при сжатии).
        content = QWidget()
        content.setMaximumWidth(1600)
        outer = QVBoxLayout(content)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(12)

        # — Панель фильтров —
        filt_frame = QFrame()
        filt_frame.setStyleSheet(
            "QFrame { background-color: white; border: 1px solid #e5e7eb;"
            " border-radius: 8px; }"
        )
        filt_wrap = QVBoxLayout(filt_frame)
        filt_wrap.setContentsMargins(12, 10, 12, 10)
        filt_wrap.setSpacing(8)

        row1 = QHBoxLayout()
        row1.setSpacing(10)
        row1.addWidget(self._plain_label("Период:"))
        self.comboPeriod = QComboBox()
        self.comboPeriod.addItems([
            "Всё время", "Этот год", "Этот квартал", "Этот месяц",
            "Произвольный период",
        ])
        self.comboPeriod.currentIndexChanged.connect(self.on_period_changed)
        row1.addWidget(self.comboPeriod)

        row1.addSpacing(16)
        row1.addWidget(self._plain_label("DN:"))
        self.comboDN = QComboBox()
        self.comboDN.addItem("Все")
        self.comboDN.addItems(self._distinct(C_DN))
        self.comboDN.currentIndexChanged.connect(self.update_overview)
        row1.addWidget(self.comboDN)

        row1.addSpacing(16)
        row1.addWidget(self._plain_label("PN:"))
        self.comboPN = QComboBox()
        self.comboPN.addItem("Все")
        self.comboPN.addItems(self._distinct(C_PN))
        self.comboPN.currentIndexChanged.connect(self.update_overview)
        row1.addWidget(self.comboPN)
        row1.addStretch()
        filt_wrap.addLayout(row1)

        # — строка произвольного периода (скрыта по умолчанию) —
        self.customDateWidget = QWidget()
        drow = QHBoxLayout(self.customDateWidget)
        drow.setContentsMargins(0, 0, 0, 0)
        drow.setSpacing(8)
        drow.addWidget(self._plain_label("с"))
        self.dateFrom = QDateEdit()
        self.dateFrom.setCalendarPopup(True)
        self.dateFrom.setDisplayFormat("dd.MM.yyyy")
        self.dateFrom.setDate(QDate.currentDate().addYears(-1))
        self.dateFrom.dateChanged.connect(self._validate_custom)
        drow.addWidget(self.dateFrom)
        drow.addWidget(self._plain_label("до"))
        self.dateTo = QDateEdit()
        self.dateTo.setCalendarPopup(True)
        self.dateTo.setDisplayFormat("dd.MM.yyyy")
        self.dateTo.setDate(QDate.currentDate())
        self.dateTo.dateChanged.connect(self._validate_custom)
        drow.addWidget(self.dateTo)
        self.btnApply = QPushButton("Применить")
        self.btnApply.clicked.connect(self.update_overview)
        drow.addWidget(self.btnApply)
        drow.addStretch()
        self.customDateWidget.setVisible(False)
        filt_wrap.addWidget(self.customDateWidget)

        outer.addWidget(filt_frame)

        # — KPI-карточки —
        self.kpi_labels = {}
        kpi_container = QWidget()
        flow = FlowLayout(kpi_container, spacing=12)
        for key, title, color in [
            ("total", "Всего испытаний", None),
            ("success", "Пройдено успешно", STATUS_COLORS["Пройдено"]),
            ("failed", "Не пройдено", STATUS_COLORS["Не пройдено"]),
            ("rate", "Процент успеха", STATUS_COLORS["Пройдено"]),
            ("duration", "Средняя длительность", None),
        ]:
            frame, value = self._card(title, color)
            self.kpi_labels[key] = value
            flow.addWidget(frame)
        outer.addWidget(kpi_container)

        # — Графики —
        grid = QGridLayout()
        grid.setSpacing(12)
        self.fig_dyn, self.canvas_dyn, self.ax_dyn = self._new_canvas()
        self.fig_pie, self.canvas_pie, self.ax_pie = self._new_canvas(hover=True)
        self.fig_def, self.canvas_def, self.ax_def = self._new_canvas(hover=True)
        self.fig_fun, self.canvas_fun, self.ax_fun = self._new_canvas()
        self.fig_work, self.canvas_work, self.ax_work = self._new_canvas(hover=True)
        for c in (self.canvas_dyn, self.canvas_pie, self.canvas_fun):
            c.setMinimumSize(340, 300)
        self.canvas_def.setMinimumSize(360, 420)     # подписи узлов + легенда снизу
        self.canvas_work.setMinimumSize(700, 300)     # на всю ширину
        grid.addWidget(self._chart_frame(self.canvas_dyn), 0, 0)
        grid.addWidget(self._chart_frame(self.canvas_pie), 0, 1)
        grid.addWidget(self._chart_frame(self.canvas_def), 1, 0)
        grid.addWidget(self._chart_frame(self.canvas_fun), 1, 1)
        grid.addWidget(self._chart_frame(self.canvas_work), 2, 0, 1, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        outer.addLayout(grid, 1)

        # центрируем контент по горизонтали + вертикальный скролл
        page = QWidget()
        hcenter = QHBoxLayout(page)
        hcenter.setContentsMargins(0, 0, 0, 0)
        hcenter.addStretch(1)
        hcenter.addWidget(content, 20)
        hcenter.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setWidget(page)
        self.tabs.addTab(scroll, "Обзор")

    @staticmethod
    def _plain_label(text):
        lbl = QLabel(text)
        lbl.setStyleSheet("border: none;")
        return lbl

    @staticmethod
    def _chart_frame(canvas):
        frame = QFrame()
        frame.setStyleSheet(
            "QFrame { background-color: white; border: 1px solid #e5e7eb;"
            " border-radius: 8px; }"
        )
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.addWidget(canvas)
        return frame

    # ── обработчики фильтров ───────────────────────────────────────────────────

    def on_period_changed(self, _idx):
        is_custom = self.comboPeriod.currentText().startswith("Произвольный")
        self.customDateWidget.setVisible(is_custom)
        if is_custom:
            self._validate_custom()   # пересчёт только по «Применить»
        else:
            self.update_overview()

    def _validate_custom(self):
        ok = self.dateFrom.date() <= self.dateTo.date()
        self.btnApply.setEnabled(ok)
        self.btnApply.setToolTip(
            "" if ok else "Дата начала не может быть позже даты конца")

    # ── пересчёт вкладки «Обзор» ───────────────────────────────────────────────

    def _on_tab_changed(self, index):
        # Первый показ вкладки серии — отрисовать её (лениво, чтобы не тормозить
        # открытие окна лишней отрисовкой matplotlib).
        if not self._series_ready and self.tabs.widget(index) is getattr(self, "_series_tab", None):
            self._series_ready = True
            self.update_series()

    def update_overview(self):
        rows = self._filtered_rows()
        self._update_kpi(rows)
        self._update_dynamics(rows)
        self._update_pie(rows)
        self._update_defects(rows)
        self._update_funnel(rows)
        self._update_workload(rows)

    def _update_kpi(self, rows):
        total = len(rows)
        success = sum(1 for r in rows if r[C_STATUS] == "Пройдено")
        failed = sum(1 for r in rows if r[C_STATUS] == "Не пройдено")
        rate = round(success / total * 100) if total else 0

        durations = []
        for r in rows:
            ds, de = _parse_date(r[C_DATE_START]), _parse_date(r[C_DATE_END])
            if ds and de and de >= ds:
                durations.append((de - ds).days)
        avg = round(sum(durations) / len(durations), 1) if durations else 0.0

        self.kpi_labels["total"].setText(str(total))
        self.kpi_labels["success"].setText(str(success))
        self.kpi_labels["failed"].setText(str(failed))
        self.kpi_labels["rate"].setText(f"{rate}%")
        self.kpi_labels["duration"].setText(f"{avg} дн.")

    def _update_dynamics(self, rows):
        ax = self.ax_dyn
        ax.clear()
        self.fig_dyn.subplots_adjust(left=0.10, right=0.97, top=0.90, bottom=0.12)
        ax.set_title("Динамика испытаний по периодам", fontsize=11, fontweight="bold")

        mode = self._bucket_mode()
        buckets = {}          # key → [passed, failed]
        labels = {}           # key → подпись оси X
        for r in rows:
            status = r[C_STATUS]
            if status not in ("Пройдено", "Не пройдено"):
                continue
            de = _parse_date(r[C_DATE_END])
            if de is None:
                continue
            if mode == "month":
                key = (de.year, de.month)
                labels[key] = MONTHS_RU[de.month - 1]
            else:
                iso = de.isocalendar()
                key = (iso[0], iso[1])
                labels[key] = de.strftime("%d.%m")
            slot = buckets.setdefault(key, [0, 0])
            if status == "Пройдено":
                slot[0] += 1
            else:
                slot[1] += 1

        if not buckets:
            self._placeholder(ax)
            self.canvas_dyn.draw()
            return

        keys = sorted(buckets.keys())
        n = len(keys)
        xs = list(range(n))
        passed = [buckets[k][0] for k in keys]
        failed = [buckets[k][1] for k in keys]
        totals = [p + f for p, f in zip(passed, failed)]

        dense = n > 18
        step = max(1, (n + 13) // 14)   # не более ~14 подписей по X

        # подписи оси X: прореживаем при большом числе бакетов; в режиме месяцев
        # добавляем год на границе года (или на первом бакете)
        xlabels = []
        prev_year = None
        for i, k in enumerate(keys):
            if mode == "month":
                yr, mo = k
                year_changed = (yr != prev_year)
                prev_year = yr
                text = f"{MONTHS_RU[mo - 1]}\n{yr}" if year_changed else MONTHS_RU[mo - 1]
                keep = (i % step == 0) or year_changed
            else:
                text = labels[k]
                keep = (i % step == 0)
            xlabels.append(text if keep else "")

        bar_w = 0.6 if n <= 30 else 0.85
        ax.bar(xs, passed, color=STATUS_COLORS["Пройдено"], label="Пройдено",
               width=bar_w)
        ax.bar(xs, failed, bottom=passed, color=STATUS_COLORS["Не пройдено"],
               label="Не пройдено", width=bar_w)
        ax.plot(xs, totals, color="#374151", linestyle="--", linewidth=1.2,
                marker="" if dense else "o", markersize=4, zorder=5)
        # подписи сумм над столбцами — только когда столбцов немного
        if not dense:
            for x, tot in zip(xs, totals):
                ax.annotate(str(tot), (x, tot), textcoords="offset points",
                            xytext=(0, 5), ha="center", fontsize=9,
                            fontweight="bold", color="#374151")

        rotate = dense or mode == "week"
        ax.set_xticks(xs)
        ax.set_xticklabels(xlabels, fontsize=8,
                           rotation=45 if rotate else 0,
                           ha="right" if rotate else "center")
        ax.set_ylabel("Количество", fontsize=9)
        ax.margins(x=0.01, y=0.18)
        ax.legend(fontsize=8, loc="upper left")
        ax.grid(axis="y", linestyle=":", alpha=0.4)
        if rotate:
            self.fig_dyn.subplots_adjust(bottom=0.18)
        self.canvas_dyn.draw()

    def _update_pie(self, rows):
        ax = self.ax_pie
        ax.clear()
        self.fig_pie.subplots_adjust(left=0.04, right=0.96, top=0.90, bottom=0.16)
        ax.set_title("Распределение статусов испытаний", fontsize=11,
                     fontweight="bold")

        counts = [sum(1 for r in rows if r[C_STATUS] == s) for s in STATUS_ORDER]
        total = sum(counts)
        if total == 0:
            self._placeholder(ax)
            self._hover[self.canvas_pie] = None
            self.canvas_pie.draw()
            return

        colors = [STATUS_COLORS[s] for s in STATUS_ORDER]
        # pie() без autopct возвращает (wedges, texts); берём первый элемент
        # индексом, чтобы не спорить с перегрузками типов (2- или 3-кортеж).
        wedges = ax.pie(
            counts, colors=colors, startangle=90,
            wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
        )[0]
        ax.set_aspect("equal")

        legend_labels = []
        hover_labels = []
        for s, cnt in zip(STATUS_ORDER, counts):
            pct = round(cnt / total * 100)
            legend_labels.append(f"{s} — {pct}%")
            hover_labels.append(f"{s} {pct}% или {cnt} испытаний")
        ax.legend(wedges, legend_labels, loc="upper center",
                  bbox_to_anchor=(0.5, -0.02), ncol=2, fontsize=8,
                  frameon=False)

        annot = self._make_annot(ax)
        self._hover[self.canvas_pie] = (ax, list(wedges), hover_labels, annot)
        self.canvas_pie.draw()

    def _update_defects(self, rows):
        ax = self.ax_def
        ax.clear()
        # широкое левое поле под названия узлов + низ под легенду в 2 ряда
        self.fig_def.subplots_adjust(left=0.32, right=0.97, top=0.90, bottom=0.24)
        ax.set_title("Топ-5 узлов по дефектам", fontsize=11, fontweight="bold")

        # node → {category → count}
        node_cat = {}
        for r in rows:
            defects = _parse_json(r[C_DEFECTS] if len(r) > C_DEFECTS else "")
            for i in (1, 2):
                node = str(defects.get(f"node_{i}", "")).strip()
                cat = str(defects.get(f"category_{i}", "")).strip()
                if not node:
                    continue
                cat = cat or "Без категории"
                node_cat.setdefault(node, {})
                node_cat[node][cat] = node_cat[node].get(cat, 0) + 1

        if not node_cat:
            self._placeholder(ax, "Дефекты не зафиксированы")
            self._hover[self.canvas_def] = None
            self.canvas_def.draw()
            return

        # топ-5 узлов по суммарному числу дефектов
        node_totals = {n: sum(c.values()) for n, c in node_cat.items()}
        top_nodes = sorted(node_totals, key=lambda n: node_totals[n],
                           reverse=True)[:5]
        top_nodes.reverse()  # barh рисует снизу вверх — крупнейший наверху

        # единая цветовая карта категорий: топ-7 + «Прочее»
        cat_totals = {}
        for n in top_nodes:
            for c, v in node_cat[n].items():
                cat_totals[c] = cat_totals.get(c, 0) + v
        ordered_cats = sorted(cat_totals, key=lambda c: cat_totals[c],
                              reverse=True)
        keep = ordered_cats[:6]
        color_map = {c: CATEGORY_PALETTE[i] for i, c in enumerate(keep)}
        has_other = len(ordered_cats) > 6
        if has_other:
            color_map["Прочее"] = OTHER_COLOR

        def cat_key(c):
            return c if c in color_map else "Прочее"

        ys = list(range(len(top_nodes)))
        lefts = [0.0] * len(top_nodes)
        artists, hover_labels = [], []
        plotted = set()
        legend_cats = keep + (["Прочее"] if has_other else [])
        for cat in legend_cats:
            widths = []
            for n in top_nodes:
                w = sum(v for c, v in node_cat[n].items() if cat_key(c) == cat)
                widths.append(w)
            if sum(widths) == 0:
                continue
            bars = ax.barh(ys, widths, left=lefts, color=color_map[cat],
                           edgecolor="white", linewidth=1,
                           label=cat if cat not in plotted else None)
            plotted.add(cat)
            for rect, w in zip(bars, widths):
                if w > 0:
                    artists.append(rect)
                    hover_labels.append(
                        f"По категории «{cat}» зафиксировано замечаний: {w} шт")
            lefts = [l + w for l, w in zip(lefts, widths)]

        ax.set_yticks(ys)
        ax.set_yticklabels([self._wrap(n) for n in top_nodes], fontsize=8)
        ax.set_xlabel("Кол-во дефектов", fontsize=9)

        # Легенда категорий — 2 столбца, выравнивание по левому краю, с явным
        # зазором от подписи оси абсцисс. Длинные названия обрезаем (полный текст
        # виден во всплывающей подсказке).
        handles, full_labels = ax.get_legend_handles_labels()
        n_leg = len(handles)
        ncol = 2
        rows = (n_leg + ncol - 1) // ncol
        # 2 столбца → меньше строк → больше места под сам график
        self.fig_def.subplots_adjust(left=0.30, top=0.92,
                                     bottom=min(0.38, 0.12 + 0.06 * rows))
        ax.legend(handles, [self._short(l, 24) for l in full_labels],
                  loc="upper left", bbox_to_anchor=(0.0, -0.28),
                  ncol=ncol, fontsize=7, frameon=False,
                  labelspacing=0.6, columnspacing=1.4, handletextpad=0.5)
        ax.grid(axis="x", linestyle=":", alpha=0.4)

        annot = self._make_annot(ax)
        self._hover[self.canvas_def] = (ax, artists, hover_labels, annot)
        self.canvas_def.draw()

    def _update_funnel(self, rows):
        ax = self.ax_fun
        ax.clear()
        self.fig_fun.subplots_adjust(left=0.10, right=0.97, top=0.90, bottom=0.14)
        ax.set_title("Анализ ресурсных испытаний", fontsize=11, fontweight="bold")

        resource_rows = [r for r in rows if str(r[C_RESOURCE]).strip() == "Да"]
        if not resource_rows:
            self._placeholder(ax, "Нет ресурсных испытаний")
            self.canvas_fun.draw()
            return

        # Вложенные подмножества (воронка монотонно убывает)
        stage1 = resource_rows
        stage2 = [r for r in stage1
                  if _parse_json(r[C_CYCLES]).get("input_status") == "Пройдено"]
        stage3 = [r for r in stage2
                  if _parse_json(r[C_CYCLES]).get("resource_status") == "Пройдено"]
        stage4 = [r for r in stage3 if r[C_STATUS] == "Пройдено"]
        values = [len(stage1), len(stage2), len(stage3), len(stage4)]

        labels = ["Всего\nпройдено\nресурсных\nиспытаний", "Пройден\nэтап\n«Входной\nконтроль»",
                  "Успешно\nпройдены\nресурсные\nциклы", "Кран\nгерметичен\nитог\n«Пройдено»"]
        xs = list(range(4))
        ax.bar(xs, values, color=FUNNEL_COLORS, width=0.62)
        for x, v in zip(xs, values):
            ax.annotate(str(v), (x, v), textcoords="offset points",
                        xytext=(0, 5), ha="center", fontsize=10,
                        fontweight="bold", color="#374151")
        ax.set_xticks(xs)
        ax.set_xticklabels(labels, fontsize=8)
        ax.set_ylabel("Количество", fontsize=9)
        ax.margins(y=0.18)
        ax.grid(axis="y", linestyle=":", alpha=0.4)
        self.canvas_fun.draw()

    def _update_workload(self, rows):
        """Загрузка испытательного центра по типоразмерам (DN/PN)."""
        ax = self.ax_work
        ax.clear()
        self.fig_work.subplots_adjust(left=0.20, right=0.97, top=0.88, bottom=0.14)
        ax.set_title("Загрузка по типоразмерам (DN/PN)", fontsize=11,
                     fontweight="bold")

        combo = {}
        for r in rows:
            dn = str(r[C_DN]).strip() or "—"
            pn = str(r[C_PN]).strip() or "—"
            combo[f"DN{dn} PN{pn}"] = combo.get(f"DN{dn} PN{pn}", 0) + 1

        if not combo:
            self._placeholder(ax)
            self._hover[self.canvas_work] = None
            self.canvas_work.draw()
            return

        items = sorted(combo.items(), key=lambda kv: kv[1], reverse=True)
        top = items[:10]
        other = sum(v for _, v in items[10:])
        top.reverse()                       # barh снизу вверх → крупнейший сверху
        labels = [k for k, _ in top]
        values = [v for _, v in top]
        if other:
            labels.insert(0, "Прочее")
            values.insert(0, other)

        total = sum(values)
        colors = [OTHER_COLOR if lbl == "Прочее" else "#2a78d6" for lbl in labels]
        ys = list(range(len(labels)))
        bars = ax.barh(ys, values, color=colors, edgecolor="white")

        artists, hover_labels = [], []
        for rect, v, lbl in zip(bars, values, labels):
            ax.annotate(str(v),
                        (rect.get_width(), rect.get_y() + rect.get_height() / 2),
                        xytext=(4, 0), textcoords="offset points", va="center",
                        fontsize=8, fontweight="bold", color="#374151")
            pct = round(v / total * 100) if total else 0
            artists.append(rect)
            hover_labels.append(f"{lbl}: {v} испытаний ({pct}%)")

        ax.set_yticks(ys)
        ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlabel("Кол-во испытаний", fontsize=9)
        ax.margins(x=0.12)
        ax.grid(axis="x", linestyle=":", alpha=0.4)

        annot = self._make_annot(ax)
        self._hover[self.canvas_work] = (ax, artists, hover_labels, annot)
        self.canvas_work.draw()

    @staticmethod
    def _short(text, limit):
        text = str(text)
        return text if len(text) <= limit else text[:limit - 1] + "…"

    @staticmethod
    def _wrap(text, width=15, max_lines=3):
        """Перенос длинной подписи по словам на несколько строк."""
        words = str(text).split()
        lines, cur = [], ""
        for wd in words:
            cand = (cur + " " + wd).strip()
            if not cur or len(cand) <= width:
                cur = cand
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        if len(lines) > max_lines:
            lines = lines[:max_lines]
            lines[-1] = lines[-1][:width - 1] + "…"
        return "\n".join(lines)

    # ══════════════════════════════════════════════════════════════════════════
    #  Вкладка «Анализ серии испытаний»
    # ══════════════════════════════════════════════════════════════════════════

    def _build_series_tab(self):
        content = QWidget()
        content.setMaximumWidth(1600)
        outer = QVBoxLayout(content)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(12)

        # — выбор серии —
        top = QFrame()
        top.setStyleSheet(
            "QFrame { background-color: white; border: 1px solid #e5e7eb;"
            " border-radius: 8px; }"
        )
        trow = QHBoxLayout(top)
        trow.setContentsMargins(12, 10, 12, 10)
        trow.addWidget(self._plain_label("Серия испытаний:"))
        self.comboSeries = QComboBox()
        self.comboSeries.setEditable(True)
        self.comboSeries.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.comboSeries.setMinimumWidth(420)
        completer = self.comboSeries.completer()
        if completer:
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            completer.setCompletionMode(
                QCompleter.CompletionMode.PopupCompletion)
        self._populate_series_combo()
        self.comboSeries.currentIndexChanged.connect(self.update_series)
        trow.addWidget(self.comboSeries)
        trow.addStretch()
        outer.addWidget(top)

        # — KPI серии —
        self.series_kpi = {}
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        for key, title, color in [
            ("total", "Всего испытаний в серии", None),
            ("duration", "Средняя длительность", None),
            ("resource", "Плановый ресурс", None),
        ]:
            frame, value = self._card(title, color)
            self.series_kpi[key] = value
            kpi_row.addWidget(frame)
        kpi_row.addStretch()
        outer.addLayout(kpi_row)

        # — график серии —
        self.fig_series, self.canvas_series, self.ax_series = self._new_canvas(hover=True)
        self.canvas_series.setMinimumSize(480, 360)
        outer.addWidget(self._chart_frame(self.canvas_series), 1)

        # центрирование + вертикальный скролл (как на вкладке «Обзор»)
        page = QWidget()
        hcenter = QHBoxLayout(page)
        hcenter.setContentsMargins(0, 0, 0, 0)
        hcenter.addStretch(1)
        hcenter.addWidget(content, 20)
        hcenter.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        self._series_tab = scroll
        self.tabs.addTab(scroll, "Анализ серии испытаний")

    def _populate_series_combo(self):
        self.comboSeries.clear()
        try:
            series = self.db.get_all_series()
        except Exception as exc:
            print(f"Analytics: ошибка чтения серий: {exc}")
            series = []
        if not series:
            self.comboSeries.addItem("— нет серий —", userData=None)
            self.comboSeries.setEnabled(False)
            return
        for s in series:
            gid = s.get("group_id")
            members = self.db.get_group_members(gid) if gid is not None else []
            dn = pn = ""
            if members:
                first = self.db.get_test_by_id(members[0])
                if first:
                    dn = str(first[C_DN] or "")
                    pn = str(first[C_PN] or "")
            dn_pn = f"DN{dn} PN{pn}".strip()
            label = (f"Серия №{s.get('series_number')} — {dn_pn} "
                     f"({len(members)} испытаний)")
            self.comboSeries.addItem(label, userData=gid)

    def update_series(self):
        if not self._series_ready:
            return
        gid = self.comboSeries.currentData()
        ax = self.ax_series
        ax.clear()
        self.fig_series.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.20)
        ax.set_title("Пройденные циклы по испытаниям", fontsize=11,
                     fontweight="bold")

        for k in self.series_kpi.values():
            k.setText("—")

        if gid is None:
            self._placeholder(ax, "Серия не выбрана")
            self._hover[self.canvas_series] = None
            self.canvas_series.draw()
            return

        member_ids = self.db.get_group_members(gid)
        rows = []
        for tid in sorted(member_ids):
            row = self.db.get_test_by_id(tid)
            if row:
                rows.append(row)

        if not rows:
            self._placeholder(ax)
            self._hover[self.canvas_series] = None
            self.canvas_series.draw()
            return

        # KPI серии
        durations = []
        planned_values = []
        passed_cycles = []
        numbers = []
        for r in rows:
            ds, de = _parse_date(r[C_DATE_START]), _parse_date(r[C_DATE_END])
            if ds and de and de >= ds:
                durations.append((de - ds).days)
            cyc = _parse_json(r[C_CYCLES])
            planned = _to_int(cyc.get("planned_resource", 0))
            if planned > 0:
                planned_values.append(planned)
            passed = (_to_int(cyc.get("left_pipe")) + _to_int(cyc.get("left_with_body"))
                      + _to_int(cyc.get("right_pipe")) + _to_int(cyc.get("right_with_body")))
            passed_cycles.append(passed)
            numbers.append(str(r[C_NUM] or f"#{r[C_ID]}"))

        avg = round(sum(durations) / len(durations), 1) if durations else 0.0
        plan = max(planned_values) if planned_values else 0
        self.series_kpi["total"].setText(str(len(rows)))
        self.series_kpi["duration"].setText(f"{avg} дн.")
        self.series_kpi["resource"].setText(
            f"{plan} циклов" if plan else "—")

        # цвета столбцов: первый серый; далее рост=зел., падение=крас., равно=серый
        colors = [OTHER_COLOR]
        for i in range(1, len(passed_cycles)):
            if passed_cycles[i] > passed_cycles[i - 1]:
                colors.append(STATUS_COLORS["Пройдено"])
            elif passed_cycles[i] < passed_cycles[i - 1]:
                colors.append(STATUS_COLORS["Не пройдено"])
            else:
                colors.append(OTHER_COLOR)

        xs = list(range(len(rows)))
        bars = ax.bar(xs, passed_cycles, color=colors, width=0.6)

        # числовые подписи над столбцами — точное число пройденных циклов
        for x, pc in zip(xs, passed_cycles):
            ax.annotate(str(pc), (x, pc), textcoords="offset points",
                        xytext=(0, 4), ha="center", fontsize=8,
                        fontweight="bold", color="#374151")

        if plan:
            ax.axhline(plan, color="#374151", linestyle="--", linewidth=1.5)
            ax.annotate(f"План: {plan} циклов", xy=(0, plan),
                        xytext=(4, 4), textcoords="offset points",
                        fontsize=9, color="#374151", fontweight="bold")

        ax.set_xticks(xs)
        ax.set_xticklabels(numbers, fontsize=8, rotation=30, ha="right")
        ax.set_ylabel("Пройдено циклов", fontsize=9)
        ax.margins(y=0.18)
        ax.grid(axis="y", linestyle=":", alpha=0.4)

        artists = list(bars)
        hover_labels = [f"{num}: {pc} циклов"
                        for num, pc in zip(numbers, passed_cycles)]
        annot = self._make_annot(ax)
        self._hover[self.canvas_series] = (ax, artists, hover_labels, annot)
        self.canvas_series.draw()
