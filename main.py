from PySide6.QtWidgets import (QApplication, QMainWindow, QHeaderView, QTableView, QTableWidgetItem,
                                QLabel, QStyledItemDelegate, QMenu, QMessageBox, QAbstractItemView,
                                QDialog, QFileDialog, QHBoxLayout, QWidget, QPushButton, QSizePolicy,
                                QScrollArea, QFrame, QCheckBox)
from PySide6.QtCore import QDate, QDateTime, Qt, QModelIndex, QEvent, QRect
from PySide6.QtGui import QPixmap, QIcon, QAction, QColor, QPen
from PySide6.QtSql import QSqlQueryModel, QSqlQuery
import os
import sys
import json
from ui.main_window_ui import Ui_MainWindow
import resources_rc  # noqa: F401 — регистрирует встроенные ресурсы (иконки/схемы) под путями :/...
from detail_window import DetailWindow
from database import Database
from typing import Optional
from Styles import AppStyle # Подключение файла со стилем программы
from login_window import LoginWindow
from users_window import UsersWindow
from version import VERSION_LABEL, SCHEMA_VERSION, APP_VERSION
from debug_log import log, heartbeat, reset_log
# EquipmentCatalogDialog (тянет pandas) и AnalyticsWindow (тянет matplotlib) — тяжёлые
# импорты, подключаются лениво внутри open_equipment_catalog()/open_analytics(),
# чтобы не тормозить старт приложения, когда эти окна не открываются

class CenterDelegate(QStyledItemDelegate):  # Делегат для центрирования текста в ячейках таблицы
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.displayAlignment = Qt.AlignmentFlag.AlignCenter

class StatusDelegate(QStyledItemDelegate):
    """Ячейка статуса: заливка всей ячейки цветом, текст по центру"""
    STATUS_COLORS = {
        "Запланировано": QColor(59,  130, 246),   # синий
        "В работе":      QColor(245, 158,  11),   # янтарный
        "Пройдено":      QColor(34,  197,  94),   # зелёный
        "Не пройдено":   QColor(239,  68,  68),   # красный
    }

    def paint(self, painter, option, index):
        status = index.data() or ""
        color  = self.STATUS_COLORS.get(status, QColor(156, 163, 175))

        painter.save()
        painter.fillRect(option.rect, color)
        text_color = QColor("white") if color.lightness() < 160 else QColor(30, 30, 30)
        painter.setPen(text_color)
        painter.drawText(option.rect, Qt.AlignmentFlag.AlignCenter, status)
        painter.restore()


class RowTintDelegate(QStyledItemDelegate):
    """Для остальных колонок: лёгкий тинт (~12%) строки по статусу + выравнивание по центру"""
    STATUS_COLORS = StatusDelegate.STATUS_COLORS

    def paint(self, painter, option, index):
        status_index = index.sibling(index.row(), 11)
        status = status_index.data() or ""
        color  = self.STATUS_COLORS.get(status, None)

        painter.save()
        if color:
            tint = QColor(color)
            tint.setAlpha(28)   # ~11% прозрачности — едва заметный оттенок
            painter.fillRect(option.rect, tint)
        painter.restore()

        # Стандартная отрисовка с выравниванием по центру
        option2 = option.__class__(option)
        option2.displayAlignment = Qt.AlignmentFlag.AlignCenter
        super().paint(painter, option2, index)



class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()  # Инициализация родительского класса

        self.db = Database()  # Инициализация базы данных

        # === СВЕРКА ВЕРСИИ СТРУКТУРЫ БД ===
        # База одна на всех; если она мигрирована, а программа старая (или наоборот) —
        # показываем понятное сообщение вместо будущей SQL-ошибки. db_ver == 0 значит
        # прочитать не удалось (напр. таблицы schema_version нет) — тогда не мешаем.
        db_ver = self.db.get_schema_version()
        if db_ver and db_ver != SCHEMA_VERSION:
            if db_ver > SCHEMA_VERSION:
                msg = (f"База данных обновлена (версия структуры v{db_ver}), а эта "
                       f"программа рассчитана на v{SCHEMA_VERSION}.\n\n"
                       "Обновите программу до свежей версии (запустите «Обновить.bat» "
                       "или скопируйте актуальную сборку с общего сервера) и войдите снова.")
            else:
                msg = (f"Эта программа рассчитана на версию структуры БД v{SCHEMA_VERSION}, "
                       f"а в базе сейчас v{db_ver}.\n\n"
                       "Нужно применить миграцию базы на сервере. Обратитесь к "
                       "администратору (Рязанов Роман).")
            QMessageBox.critical(None, "Несовместимая версия базы данных", msg)
            sys.exit(1)

        # === ГЕЙТ МИНИМАЛЬНОЙ ВЕРСИИ ПРОГРАММЫ ===
        # На сетевом шаре рядом с эталоном лежит required_version.txt (одна строка —
        # минимально допустимая версия, напр. "1.1.0"). Путь задаётся в db_config.json
        # ключом "min_version_file". Файл читаем НАПРЯМУЮ с шара (всегда свежий),
        # поэтому даже устаревший клиент — в т.ч. после релиза БЕЗ смены схемы —
        # узнает, что пора обновиться. Недоступен шар/нет файла/нет ключа — не мешаем.
        required = None
        try:
            min_file = (getattr(self.db, 'cfg', {}) or {}).get("min_version_file")
            if min_file:
                with open(min_file, encoding="utf-8-sig") as f:
                    required = f.read().strip() or None
        except Exception:
            required = None
        if required:
            def _vt(v):
                nums = [int(p) if p.isdigit() else 0
                        for p in str(v).strip().split(".")[:3]]
                return tuple(nums + [0] * (3 - len(nums)))
            if _vt(APP_VERSION) < _vt(required):
                QMessageBox.critical(
                    None, "Требуется обновление",
                    f"Установлена версия {APP_VERSION}, а требуется не ниже {required}.\n\n"
                    "Запустите «Обновить.bat» с общего сервера, чтобы обновить программу.")
                sys.exit(1)

        # === ЛОГИН ===
        query = QSqlQuery(self.db.db)
        query.exec("SELECT COUNT(*) FROM users")
        has_users = False
        if query.next():
            has_users = query.value(0) > 0

        if not has_users:
            print("Пользователи не найдены. Создаём пользователя по умолчанию...")
            self.db.add_user("Рязанов Роман", "7845", "admin")  # ← ТВОЙ ПОЛЬЗОВАТЕЛЬ
            QMessageBox.information(self, "Первый запуск", 
                "Создан пользователь:\n\n"
                "ФИО: Рязанов Роман\n"
                "Пароль: 7845\n\n"
                "Войдите с этими данными.")
        
        login = LoginWindow(self.db)
        if login.exec() == 0:
            sys.exit(0)
        self.user = login.user #Сохраняем пользователя
        # После входа в систему
        role = self.user['role'] # type: ignore

        self.setupUi(self)  # Настройка UI из Ui_MainWindow
        # Версия в заголовке окна — видно, какая сборка стоит на машине
        self.setWindowTitle(f"{self.windowTitle()} — v{VERSION_LABEL}")
        self.apply_modern_style()
        AppStyle.apply_to_widget(self) # Подключение единого стиля программы

        self._activating = False  # Флаг для блокировки событий активации во время смены темы

        if role == 'viewer': # только просмотр
            self.btnAdd.setEnabled(False)
            self.btnEdit.setEnabled(False)
            self.btnDelete.setEnabled(False)
            self.tableView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.btnManageUsers.setVisible(False)

        elif role == 'user': # --- User: может всё по испытаниям, НО НЕ удалять записи и НЕ управлять пользователями ---
            self.btnAdd.setEnabled(True)
            self.btnEdit.setEnabled(True)
            self.btnDelete.setEnabled(False)           # ← УДАЛЕНИЕ ЗАПРЕЩЕНО ДЛЯ USER
            self.tableView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.btnManageUsers.setVisible(False)      # Управление пользователями — только админу

        else:  # role == 'admin' --- Admin: полный доступ ---
            self.btnAdd.setEnabled(True)
            self.btnEdit.setEnabled(True)
            self.btnDelete.setEnabled(True)            # Админ может удалять
            self.tableView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.btnManageUsers.setVisible(True)
            self.btnManageUsers.clicked.connect(self.open_users_window)

        # Пагинация
        self.page_size = 50  # Размер страницы для пагинации
        self.current_page = 0  # Текущая страница

        # Модель и таблица
        self.model = QSqlQueryModel(self)  # Модель данных для таблицы
        self.tableView.setModel(self.model)  # Установка модели в таблицу
        self.tableView.setItemDelegate(CenterDelegate(self))  # Делегат для центрирования

        # Настройка заголовка таблицы
        header = self.tableView.horizontalHeader()
        self.fixed_widths = [60, 80, 90, 50, 50, 150, 80, 80, 300, 110, 140, 110]  # Размеры колонок (после «Серия» добавлена «Линейка»)
        for i, width in enumerate(self.fixed_widths):
            header.resizeSection(i, width)  # Установка ширины
            if i == 8:  # "Название" - растяжимая
                header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
            else:
                header.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed)
        header.setSectionHidden(12, True)  # Скрытие колонки ID

        # Сортировка и фильтрация
        # setSortingEnabled(True) вызывает внутреннюю Qt-сортировку которая конфликтует с нашей SQL-сортировкой — отключаем
        self.tableView.setSortingEnabled(False)
        self.sort_columns = [0]  # Список активных колонок сортировки (по умолчанию — № по возрастанию)
        self.sort_order = Qt.SortOrder.AscendingOrder  # Текущий порядок
        self._col_sort_orders = {0: Qt.SortOrder.AscendingOrder}  # Запоминаем порядок отдельно для каждой колонки
        header.sectionClicked.connect(self.sort_by_column)  # Единственный обработчик клика
        header.setSortIndicator(0, Qt.SortOrder.AscendingOrder)  # Стартовый индикатор — № по возрастанию
        header.setSortIndicatorShown(True)
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self.show_filter_menu)

        # Диалоговые окна
        self.detail_windows = []  # Список открытых диалоговых окон

        # Пагинация из UI
        self.btnPrevPage.clicked.connect(self.prev_page)  # Кнопка предыдущей страницы
        self.btnPrevPage.setText("◀  Предыдущая") # Иконка
        self.btnNextPage.clicked.connect(self.next_page)  # Кнопка следующей страницы
        self.btnNextPage.setText("Следующая  ▶") # Иконка
        self.labelPageInfo.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Центрирование текста в лейбле
      
        # Инициализация сортировки и фильтров
        self.filters = {}  # Для хранения активных фильтров
        self._search_text = ""  # Текущий поисковый запрос
        self._period_filter_idx = 0  # Индекс фильтра по периоду
        self.col_names = ["test_number", "series", "family", "dn", "pn", "test_type", "resource", "heat_temp", "test_name", "date_start", "date_end", "result", "id"]

        # Кнопки действий
        self.btnAdd.clicked.connect(self.add_test)  # Кнопка добавления
        self.btnAdd.setIcon(QIcon(":/icons/plus.png")) # Иконка
        self.btnEdit.clicked.connect(self.edit_test)  # Кнопка редактирования
        self.btnEdit.setIcon(QIcon(":/icons/edit.png")) # Иконка
        self.btnDelete.clicked.connect(self.delete_test)  # Кнопка удаления
        self.btnDelete.setIcon(QIcon(":/icons/trash.png")) # Иконка
        self.btnRefresh.clicked.connect(self.refresh_table)  # Кнопка обновления
        self.btnRefresh.setIcon(QIcon(":/icons/refresh.png")) # Иконка
        self.btnExport.clicked.connect(self.export_to_excel)  # Экспорт в Excel
        self.btnExport.setIcon(QIcon(":/icons/export_excel.png")) # Иконка
        self.btnResetFilters.clicked.connect(self.reset_all_filters)  # Сброс фильтров
        self.btnResetFilters.setIcon(QIcon(":/icons/reset_filter.png")) # Иконка

        self.btnEquipmentCatalog.clicked.connect(self.open_equipment_catalog) # Оснастка
        self.btnEquipmentCatalog.setIcon(QIcon(":/icons/ball.png")) # Иконка

        self.btnManageUsers.setIcon(QIcon(":/icons/ball-valve.png")) # Иконка
        self.btnAnalytics.setIcon(QIcon(":/icons/analytics.png")) # Иконка

        # Поиск: реагируем на каждое изменение текста с небольшой задержкой
        self.lineEditSearch.textChanged.connect(self.on_search_changed)

        # Фильтр по периоду
        self.comboFilterPeriod.addItems(["Все периоды", "Текущий год", "Текущий квартал", "Текущий месяц", "Произвольный период"])
        self.comboFilterPeriod.currentIndexChanged.connect(self.on_period_filter_changed)
        self.dateEditFrom.setDate(QDate.currentDate().addMonths(-1))
        self.dateEditTo.setDate(QDate.currentDate())
        self.dateEditFrom.setVisible(False)
        self.dateEditTo.setVisible(False)
        self.labelDateTo.setVisible(False)
        self.dateEditFrom.dateChanged.connect(lambda: self.load_page_reset())
        self.dateEditTo.dateChanged.connect(lambda: self.load_page_reset())

        # Таблица
        self.tableView.doubleClicked.connect(self.open_detail_window)  # Двойной клик для просмотра
        self.tableView.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)  # Выбор строк

        # Загрузка данных при запуске
        self.load_page()  # Загрузка первой страницы
        self.update_page_info()  # Обновление информации о страницах
        self.go_to_last_page()  # Переход на последнюю страницу

        self.tableView.setItemDelegateForColumn(11, StatusDelegate(self))  # колонка статуса — бейдж
        # Лёгкий тинт строки для всех остальных колонок
        self._row_tint = RowTintDelegate(self)
        for col in range(11):
            self.tableView.setItemDelegateForColumn(col, self._row_tint)

        # === КОНТЕКСТНОЕ МЕНЮ ПО ПКМ НА СТРОКЕ ===
        self.tableView.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tableView.customContextMenuRequested.connect(self.show_row_context_menu)

        # === ПАНЕЛЬ АКТИВНЫХ ФИЛЬТРОВ (чипы) ===
        self._chip_panel = QWidget(self.centralwidget)
        self._chip_panel.setObjectName("chipPanel")
        self._chip_panel.setMaximumHeight(36)
        self._chip_layout = QHBoxLayout(self._chip_panel)
        self._chip_layout.setContentsMargins(8, 2, 8, 2)
        self._chip_layout.setSpacing(6)
        self._chip_panel.setVisible(False)

        # Вставляем панель чипов между filterPanel и tableView
        self.verticalLayout.insertWidget(2, self._chip_panel)

        # === СТАТУС-БАР: имя пользователя ===
        fio  = (self.user or {}).get('fio', '—')
        role = (self.user or {}).get('role', '—')
        self._user_label = QLabel(f"  👤 {fio}  |  Роль: {role}")
        self._user_label.setStyleSheet(f"color: {AppStyle.TEXT_MUTED}; font-size: 9pt;")
        self.statusbar.addPermanentWidget(self._user_label)
        self._status_hint = QLabel("")
        self._status_hint.setStyleSheet(f"color: {AppStyle.TEXT_MUTED}; font-size: 9pt;")
        self.statusbar.addWidget(self._status_hint)

        # === ПЕРЕКЛЮЧАТЕЛЬ ТЁМНОЙ ТЕМЫ (в статус-баре, справа) ===
        self.chkTheme = QCheckBox()
        self.chkTheme.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chkTheme.setToolTip("Переключить светлую / тёмную тему оформления")
        # Приложение всегда стартует со светлой темой — сохранённое значение
        # из БД сознательно не читаем на старте (пользователь переключает
        # тему вручную каждый раз при необходимости, чекбокс это лишь отражает).
        saved_theme = 'light'
        self.chkTheme.setChecked(saved_theme == 'dark')          # до connect — без срабатывания сигнала
        self.chkTheme.setText("☀  Светлая тема" if saved_theme == 'dark' else "🌙  Тёмная тема")
        self.statusbar.addPermanentWidget(self.chkTheme)
        self.chkTheme.toggled.connect(self.toggle_theme)
        # Применяем тему ко всему приложению
        AppStyle.apply_theme(saved_theme)
        self._apply_statusbar_style()

        # Подсказка для поиска
        self.lineEditSearch.setToolTip(
            "Поиск по номеру, названию, DN, PN, виду испытания, статусу, цели, заключению.\n"
            "Используйте * для сужения: кран*давление*2025"
        )
        self.lineEditSearch.setPlaceholderText(" Поиск по номеру, названию, DN, PN...  (используйте * для сужения: кран*давление)")

        self.btnAnalytics.clicked.connect(self.open_analytics)

    
    # ─────────────────────────────────────────────────────────────
    #  КОНТЕКСТНОЕ МЕНЮ СТРОКИ
    # ─────────────────────────────────────────────────────────────
    def show_row_context_menu(self, pos):
        index = self.tableView.indexAt(pos)
        if not index.isValid():
            return

        row = index.row()
        test_id = int(self.model.data(self.model.index(row, 12)))
        test_num = str(self.model.data(self.model.index(row, 0)) or "")
        role = (self.user or {}).get('role', 'viewer')

        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{ background: {AppStyle.MENU_BG}; color: {AppStyle.MENU_TEXT}; border: 1px solid {AppStyle.BORDER}; border-radius: 6px; padding: 4px; }}
            QMenu::item {{ padding: 7px 20px 7px 12px; border-radius: 4px; font-size: 9.5pt; }}
            QMenu::item:selected {{ background: {AppStyle.MENU_HOVER}; color: {AppStyle.TEXT}; }}
            QMenu::separator {{ height: 1px; background: {AppStyle.BORDER}; margin: 3px 8px; }}
        """)

        act_view = menu.addAction("🔍  Открыть просмотр")
        act_edit = menu.addAction("✏️  Редактировать")
        act_edit.setEnabled(role in ('admin', 'user'))
        menu.addSeparator()

        act_copy = menu.addAction(f"📋  Копировать номер  ({test_num})")

        # Членство испытания: серия (группа со сформированным номером серии) и
        # линейка. Определяет доступность пунктов карт и отчётов.
        _group_id = self.db.get_group_id_for_test(test_id)
        _series_num = self.db.get_series_number(_group_id) if _group_id else None
        _in_series = bool(_series_num)
        _family_id = self.db.get_family_id_for_test(test_id)
        _in_line = _family_id is not None

        # ── Раздел «Карты» ──
        menu.addSection("Карты")
        act_links = menu.addAction("🗺️  Открыть карту серии")
        act_family = menu.addAction("🧬  Открыть карту линейки")
        # Пункт линейки активен только если серия этого испытания входит в линейку
        act_family.setEnabled(_in_line)
        menu.addSeparator()

        submenu_report = menu.addMenu("📄  Сформировать отчёт в PDF")
        submenu_report.setStyleSheet(menu.styleSheet())
        act_rep_test   = submenu_report.addAction("📃  Отчёт по испытанию")
        act_rep_series = submenu_report.addAction("🗂️  Отчёт по серии")
        act_rep_line   = submenu_report.addAction("🗄️  Отчёт по линейке")
        # Отчёт по испытанию доступен всегда; серия/линейка — по членству.
        act_rep_series.setEnabled(_in_series)
        act_rep_line.setEnabled(_in_line)
        submenu_report.addSeparator()
        # Техническое задание — по данным испытания, доступно всегда.
        act_rep_tz = submenu_report.addAction("📋  Техническое задание")
        menu.addSeparator()

        act_delete = menu.addAction("🗑️  Удалить")
        act_delete.setEnabled(role == 'admin')

        chosen = menu.exec(self.tableView.viewport().mapToGlobal(pos))

        if chosen == act_view:
            dialog = DetailWindow(self, mode="view")
            self.load_data_to_dialog(test_id, dialog)
            dialog.show()
            self.detail_windows.append(dialog)
            dialog.finished.connect(lambda r: self.safe_remove_dialog(dialog))

        elif chosen == act_edit:
            dialog = DetailWindow(self, mode="edit")
            dialog.test_id = test_id
            self.load_data_to_dialog(test_id, dialog)
            # Блокировка одновременного редактирования: если запись занята другим —
            # окно перейдёт в режим только чтения (внутри try_lock_for_edit).
            dialog.try_lock_for_edit()
            dialog.data_saved.connect(lambda: self.save_dialog_data(dialog))
            dialog.finished.connect(lambda r: self.on_detail_finished(dialog, r))
            dialog.show()
            self.detail_windows.append(dialog)

        elif chosen == act_copy:
            QApplication.clipboard().setText(test_num)
            self._status_hint.setText(f"Скопировано: {test_num}")

        elif chosen == act_links:
            # Открываем карту испытаний, центрированную на выбранном испытании
            # (та же карта, что открывается из detail_window → «Оснастка и др» → «Карта испытаний»)
            from test_map_window import TestMapWindow
            _viewer = role == 'viewer'
            dlg = TestMapWindow(parent=self, focus_id=test_id, viewer=_viewer)
            if not hasattr(self, '_map_windows'):
                self._map_windows = []
            self._map_windows.append(dlg)
            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

            def _on_map_closed():
                if dlg in self._map_windows:
                    self._map_windows.remove(dlg)

            dlg.destroyed.connect(_on_map_closed)
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()

        elif chosen == act_family:
            # Открываем карту линейки, в которую входит серия этого испытания
            from test_map_window import FamilyMapWindow
            _viewer = role == 'viewer'
            dlg = FamilyMapWindow(parent=self, family_id=_family_id, viewer=_viewer)
            if not hasattr(self, '_map_windows'):
                self._map_windows = []
            self._map_windows.append(dlg)
            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
            dlg.destroyed.connect(lambda: self._map_windows.remove(dlg) if dlg in self._map_windows else None)
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()

        elif chosen == act_rep_test:
            self._generate_report(test_id, fmt="pdf")

        elif chosen == act_rep_series:
            self._generate_series_report(_group_id, _series_num)

        elif chosen == act_rep_line:
            self._generate_line_report(_family_id)

        elif chosen == act_rep_tz:
            self._generate_tz(test_id)

        elif chosen == act_delete:
            name = str(self.model.data(self.model.index(row, 8)) or "")
            reply = QMessageBox.question(
                self, "Подтверждение удаления",
                f"Удалить запись?\n\n{test_num} — {name}",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.db.delete_test(test_id)
                self.load_page()

    def _generate_report(self, test_id: int, fmt: str):
        """Генерация отчёта PDF или DOCX для одной записи.

        Сам рендеринг PDF (reportlab) выполняется в фоновом потоке через
        report_worker.generate_report_async() — иначе на время вёрстки
        документа окно программы "замирает" и Windows рисует поверх него
        мерцающее окно перерисовки (кажется, что программа зависла)."""
        try:
            row = self.db.get_test_by_id(test_id)
            if not row:
                QMessageBox.warning(self, "Отчёт", "Запись не найдена")
                return
            ext = "PDF файлы (*.pdf)" if fmt == "pdf" else "Word файлы (*.docx)"
            default = f"Протокол_{row[1]}.{fmt}"
            path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", default, ext)
            if not path:
                return
            # Сбор данных через DataCollector — быстрый (просто чтение виджетов),
            # его можно оставить на UI-потоке. Долгая часть — сама генерация PDF.
            from detail_window import DetailWindow
            from report_data import DataCollector, _captioned_photos
            from report_worker import generate_report_async
            dlg = DetailWindow(self, mode="view")
            self.load_data_to_dialog(test_id, dlg)
            data = DataCollector.collect_from_window(dlg)
            # Фото в listWidget грузятся АСИНХРОННО (_spawn_photo_worker), поэтому
            # к моменту collect_from_window они ещё не в виджете и в отчёт не
            # попадают. Берём пути к фото напрямую из строки БД (те же индексы,
            # что в load_data_to_dialog: 14 — конструкция, 21 — анализ).
            constr_paths = [p for p in ((row[14] or "").split('\n')) if p]
            analysis_paths = [p for p in ((row[21] or "").split('\n')) if p]
            data['construction']['photos'] = _captioned_photos(constr_paths, "Фото конструкции")
            data['analysis']['photos'] = _captioned_photos(analysis_paths, "Фото результата")
            # Результат (готово/ошибка + путь к файлу) показывает само окно
            # прогресса ReportProgressDialog — отдельный QMessageBox не нужен.
            generate_report_async(self, data, path)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка отчёта", str(e))

    def _generate_tz(self, test_id: int):
        """PDF «Техническое задание» по данным испытания (в фоне). Использует тот
        же DataCollector, что и протокол; фото ТЗ не нужны."""
        try:
            row = self.db.get_test_by_id(test_id)
            if not row:
                QMessageBox.warning(self, "Техническое задание", "Запись не найдена")
                return
            path, _ = QFileDialog.getSaveFileName(
                self, "Сохранить техническое задание",
                f"ТЗ_{row[1]}.pdf", "PDF файлы (*.pdf)")
            if not path:
                return
            from detail_window import DetailWindow
            from report_data import DataCollector
            from report_worker import generate_report_async
            from tz_report import generate_tz_pdf
            dlg = DetailWindow(self, mode="view")
            self.load_data_to_dialog(test_id, dlg)
            data = DataCollector.collect_from_window(dlg)
            generate_report_async(self, data, path, generate_fn=generate_tz_pdf)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка ТЗ", str(e))

    def _logo_bytes(self):
        """Логотип из встроенных ресурсов (:/logo.png) байтами — для отчётов
        по серии/линейке. None, если ресурс недоступен."""
        try:
            from PySide6.QtCore import QFile, QIODevice
            f = QFile(":/logo.png")
            if f.open(QIODevice.OpenModeFlag.ReadOnly):
                raw = bytes(f.readAll().data())
                f.close()
                return raw
        except Exception:
            pass
        return None

    def _generate_series_report(self, group_id: int, series_num: str):
        """PDF «Отчёт по серии» для серии выбранного испытания (в фоне)."""
        if not group_id:
            return
        try:
            from series_report_data import collect_series
            data = collect_series(self.db, group_id)
        except Exception as e:
            QMessageBox.critical(self, "Отчёт по серии", f"Не удалось собрать данные серии:\n{e}")
            return
        if not data or not data.get("rows"):
            QMessageBox.information(self, "Отчёт по серии", "В серии нет данных для отчёта.")
            return
        logo = self._logo_bytes()
        if logo is not None:
            data["logo_bytes"] = logo
        default = f"Отчёт_по_серии_{str(series_num or data.get('series_number','')).replace(' ', '_')}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт по серии", default, "PDF файлы (*.pdf)")
        if not path:
            return
        from series_report import generate_series_pdf
        from report_worker import generate_report_async
        generate_report_async(self, data, path, generate_fn=generate_series_pdf)

    def _generate_line_report(self, family_id: int):
        """PDF «Отчёт по линейке» для линейки выбранного испытания (в фоне)."""
        if family_id is None:
            return
        try:
            from line_report_data import collect_line
            data = collect_line(self.db, family_id)
        except Exception as e:
            QMessageBox.critical(self, "Отчёт по линейке", f"Не удалось собрать данные:\n{e}")
            return
        if not data or not data.get("series"):
            QMessageBox.information(self, "Отчёт по линейке",
                                    "В линейке нет серий с данными для отчёта.")
            return
        logo = self._logo_bytes()
        if logo is not None:
            data["logo_bytes"] = logo
        default = f"Отчёт_по_линейке_{str(data['family_number']).replace(' ', '_')}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт по линейке", default, "PDF файлы (*.pdf)")
        if not path:
            return
        from line_report import generate_line_pdf
        from report_worker import generate_report_async
        generate_report_async(self, data, path, generate_fn=generate_line_pdf)

    # ─────────────────────────────────────────────────────────────
    #  ПАНЕЛЬ ЧИПОВ (активные фильтры)
    # ─────────────────────────────────────────────────────────────
    FILTER_COL_LABELS = {
        1: "DN", 2: "PN", 3: "Вид", 4: "Ресурс", 5: "Нагрев", 9: "Статус"
    }

    def refresh_chip_panel(self):
        """Перерисовывает панель активных фильтров"""
        # Очищаем старые чипы
        while self._chip_layout.count():
            item = self._chip_layout.takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.deleteLater()

        chips = []

        # Чипы по столбцовым фильтрам
        for col_idx, val in self.filters.items():
            label = self.FILTER_COL_LABELS.get(col_idx, f"Кол.{col_idx}")
            chips.append((f"{label}: {val}", lambda c=col_idx: self._remove_chip_filter(c)))

        # Чип поиска
        if getattr(self, '_search_text', ''):
            chips.append((f"🔍 {self._search_text}", self._clear_search_chip))

        # Чип периода
        period_labels = ["", "Текущий год", "Текущий квартал", "Текущий месяц", "Произвольный период"]
        pidx = getattr(self, '_period_filter_idx', 0)
        if pidx > 0:
            chips.append((f"📅 {period_labels[pidx]}", self._clear_period_chip))

        for text, callback in chips:
            chip = QPushButton(f"  {text}  ✕")
            chip.setStyleSheet("""
                QPushButton {
                    background: #eff6ff; color: #1e40af;
                    border: 1px solid #bfdbfe; border-radius: 12px;
                    padding: 2px 10px; font-size: 9pt;
                    max-height: 24px;
                }
                QPushButton:hover { background: #dbeafe; }
            """)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(callback)
            self._chip_layout.addWidget(chip)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._chip_layout.addWidget(spacer)

        self._chip_panel.setVisible(bool(chips))

    def _remove_chip_filter(self, col_idx: int):
        self.filters.pop(col_idx, None)
        self.load_page_reset()
        self.refresh_chip_panel()

    def _clear_search_chip(self):
        self._search_text = ""
        self.lineEditSearch.blockSignals(True)
        self.lineEditSearch.clear()
        self.lineEditSearch.blockSignals(False)
        self.load_page_reset()
        self.refresh_chip_panel()

    def _clear_period_chip(self):
        self._period_filter_idx = 0
        self.comboFilterPeriod.blockSignals(True)
        self.comboFilterPeriod.setCurrentIndex(0)
        self.comboFilterPeriod.blockSignals(False)
        self.dateEditFrom.setVisible(False)
        self.dateEditTo.setVisible(False)
        self.labelDateTo.setVisible(False)
        self.load_page_reset()
        self.refresh_chip_panel()

    def open_users_window(self):
        """Открывает окно управления пользователями (только для админа)"""
        users_win = UsersWindow(self.db, self)
        users_win.exec()

    def generate_formatted_number(self, date_start: str, seq_num: int) -> str:
        """Формирует номер вида 25-001 из даты начала и порядкового номера."""
        if not date_start or len(date_start) < 4:
            return "??-???"
        short_year = date_start[2:4]   # "2025" → "25"
        return f"{short_year}-{seq_num:03d}"

    def get_seq_num_for_record(self, test_id: Optional[int], year: str) -> int:
        """
        Возвращает СЛЕДУЮЩИЙ СВОБОДНЫЙ порядковый номер для указанного года.

        Алгоритм: берём MAX существующего номера среди записей этого года
        (исключая саму редактируемую запись) и возвращаем MAX + 1.
        Это надёжнее COUNT(*), т.к. не ломается при удалении записей из середины
        и при параллельном открытии нескольких окон редактирования.
        """
        if not year or len(year) < 4:
            return 1

        short_year = year[2:4]   # "2025" → "25"
        prefix = f"{short_year}-%"

        query = QSqlQuery(self.db.db)
        query.prepare("""
            SELECT COALESCE(MAX(CAST(SUBSTR(test_number, 4) AS INTEGER)), 0)
            FROM tests
            WHERE test_number LIKE ?
              AND id != ?
        """)
        query.bindValue(0, prefix)
        query.bindValue(1, test_id or 0)

        if not query.exec() or not query.next():
            return 1

        max_seq = query.value(0) or 0
        return int(max_seq) + 1

    def is_test_number_unique(self, test_number: str, exclude_id: Optional[int] = None) -> bool:
        """Проверяет, что номер test_number не занят другой записью в БД."""
        query = QSqlQuery(self.db.db)
        query.prepare("""
            SELECT COUNT(*) FROM tests
            WHERE test_number = ?
              AND id != ?
        """)
        query.bindValue(0, test_number)
        query.bindValue(1, exclude_id or 0)
        if query.exec() and query.next():
            return query.value(0) == 0
        return True

    def build_where(self):  # Построение WHERE-условия для фильтров и поиска
        conditions = []
        binds = []

        # === 1. Фильтры по столбцам (правый клик по заголовку) ===
        # heat и resource в PostgreSQL — BOOLEAN, поэтому фильтр по ним
        # передаётся как True/False (в меню пользователь видит "Да"/"Нет").
        BOOL_FILTER_COLS = {"heat_temp": "heat", "resource": "resource"}
        for col_idx, val in self.filters.items():
            col = self.col_names[col_idx]
            if col in BOOL_FILTER_COLS:
                conditions.append(f"{BOOL_FILTER_COLS[col]} = ?")
                binds.append(val == "Да")
            elif col == "series":
                # Виртуальная колонка: серия хранится в test_groups через members.
                conditions.append(
                    "EXISTS (SELECT 1 FROM test_group_members m "
                    "JOIN test_groups g ON g.id = m.group_id "
                    "WHERE m.test_id = tests.id AND g.series_number = ?)")
                binds.append(val)
            elif col == "family":
                # Виртуальная колонка: линейка через group.family_id → test_families.
                conditions.append(
                    "EXISTS (SELECT 1 FROM test_group_members m "
                    "JOIN test_groups g ON g.id = m.group_id "
                    "JOIN test_families f ON f.id = g.family_id "
                    "WHERE m.test_id = tests.id AND f.family_number = ?)")
                binds.append(val)
            else:
                conditions.append(f"{col} = ?")
                binds.append(val)

        # === 2. Полнотекстовый поиск по строке поиска ===
        # Поддерживает * как разделитель слов (сужает поиск через AND)
        search_text = getattr(self, '_search_text', '').strip()
        if search_text:
            # Разбиваем по * — каждый фрагмент должен встречаться хоть в одном поле
            parts = [p.strip() for p in search_text.split('*') if p.strip()]
            search_cols = ["test_number", "test_name", "dn", "pn", "test_type", "status", "goal", "conclusion"]
            # Поиск по номеру серии: серия хранится не в tests, а в test_groups
            # (через test_group_members), поэтому ищем её отдельным EXISTS-подзапросом.
            series_cond = ("EXISTS (SELECT 1 FROM test_group_members m "
                           "JOIN test_groups g ON g.id = m.group_id "
                           "WHERE m.test_id = tests.id "
                           "AND LOWER(g.series_number) LIKE LOWER(?))")
            for part in parts:
                like_val = f"%{part}%"
                # CAST(... AS TEXT): dn/pn теперь INTEGER — LOWER() к числу в PostgreSQL нельзя
                col_conds = [f"LOWER(CAST({col} AS TEXT)) LIKE LOWER(?)" for col in search_cols]
                conditions.append("(" + " OR ".join(col_conds + [series_cond]) + ")")
                binds.extend([like_val] * len(search_cols))
                binds.append(like_val)   # bind для series_cond

        # === 3. Фильтр по периоду ===
        period_idx = getattr(self, '_period_filter_idx', 0)
        if period_idx == 1:  # Текущий год
            year = QDate.currentDate().year()
            conditions.append("substr(date_start, 1, 4) = ?")
            binds.append(str(year))
        elif period_idx == 2:  # Текущий квартал
            today = QDate.currentDate()
            q_start = QDate(today.year(), ((today.month() - 1) // 3) * 3 + 1, 1)
            q_end = q_start.addMonths(3).addDays(-1)
            conditions.append("date_start >= ? AND date_start <= ?")
            binds.extend([q_start.toString("yyyy-MM-dd"), q_end.toString("yyyy-MM-dd")])
        elif period_idx == 3:  # Текущий месяц
            today = QDate.currentDate()
            m_start = QDate(today.year(), today.month(), 1)
            m_end = m_start.addMonths(1).addDays(-1)
            conditions.append("date_start >= ? AND date_start <= ?")
            binds.extend([m_start.toString("yyyy-MM-dd"), m_end.toString("yyyy-MM-dd")])
        elif period_idx == 4:  # Произвольный период
            d_from = self.dateEditFrom.date().toString("yyyy-MM-dd")
            d_to = self.dateEditTo.date().toString("yyyy-MM-dd")
            conditions.append("date_start >= ? AND date_start <= ?")
            binds.extend([d_from, d_to])

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        return where_clause, binds

    def get_total_count(self): # Получение общего количества записей (с фильтрами)
        where_clause, binds = self.build_where()  # Условия фильтров
        query_str = f"SELECT COUNT(*) FROM tests{where_clause}"
        query = QSqlQuery(self.db.db)
        query.prepare(query_str)
        for i, val in enumerate(binds):
            query.bindValue(i, val)
        if query.exec() and query.next():
            return query.value(0)
        return 0

    def load_page(self):     # Загрузка страницы с данными
        # 1. Формируем WHERE-условие для фильтров
        where_clause, binds = self.build_where()  # Получаем SQL-условие и значения для фильтров

        # 2. Определяем колонку для сортировки
        sort_parts = []
        # Колонки, требующие специальной сортировки:
        #   DN (1), PN (2)  → CAST AS INTEGER (числа хранятся как TEXT)
        #   №  (0)          → по году, потом по номеру
        #   heat (5)        → по признаку, потом по температуре
        #   date_start (7), date_end (8) → ISO YYYY-MM-DD, строчная = хронологическая; OK
        # sort_map: индекс колонки → выражение для ORDER BY.
        # Даты: явно пишем "tests.date_start" вместо "date_start",
        # иначе SQLite возьмёт одноимённый алиас из SELECT (уже в формате dd.mm.yyyy)
        # и отсортирует строчно по дню, а не хронологически.
        sort_map = {
            0: "test_number",
            1: "series",
            2: "family",
            3: "dn",
            4: "pn",
            5: "test_type",
            6: "resource",
            7: "heat",
            8: "test_name",
            9: "tests.date_start",   # ISO YYYY-MM-DD в таблице → хронологический порядок
            10: "tests.date_end",    # ISO YYYY-MM-DD в таблице → хронологический порядок
            11: "status",
            12: "id"
        }
        # Колонки с числовым значением в текстовом поле
        NUMERIC_COLS = {3, 4}   # DN, PN

        # 3. Определяем порядок сортировки
        for col_idx in self.sort_columns:
            col_order = self._col_sort_orders.get(col_idx, Qt.SortOrder.AscendingOrder)
            order = "DESC" if col_order == Qt.SortOrder.DescendingOrder else "ASC"
            if col_idx == 0:  # № — по году, потом по порядковому номеру
                sort_parts.append(f"SUBSTR(test_number, 1, 2) {order}")
                sort_parts.append(f"CAST(SUBSTR(test_number, 4) AS INTEGER) {order}")
            elif col_idx == 7:  # Нагрев
                sort_parts.append(f"heat {order}, temp {order}")
            elif col_idx in NUMERIC_COLS:
                # DN и PN — числа в TEXT-поле, кастим для правильной сортировки
                base_col = sort_map[col_idx]
                sort_parts.append(f"CAST({base_col} AS INTEGER) {order}")
            else:
                base_col = sort_map.get(col_idx, "id")
                sort_parts.append(f"{base_col} {order}")
        sort_col = ", ".join(sort_parts) + ", id ASC" if sort_parts else "id ASC"

        # 4. Формируем SQL-запрос
        query_str = f"""
            SELECT test_number,
                COALESCE((
                    SELECT g.series_number
                    FROM test_group_members m
                    JOIN test_groups g ON g.id = m.group_id
                    WHERE m.test_id = tests.id AND g.series_number IS NOT NULL
                    LIMIT 1
                ), '—') AS series,
                COALESCE((
                    SELECT f.family_number
                    FROM test_group_members m
                    JOIN test_groups g ON g.id = m.group_id
                    JOIN test_families f ON f.id = g.family_id
                    WHERE m.test_id = tests.id AND f.family_number IS NOT NULL
                    LIMIT 1
                ), '—') AS family,
                dn, pn, test_type,
                CASE WHEN resource THEN 'Да' ELSE 'Нет' END AS resource,
                CASE WHEN heat THEN 'Да, ' || COALESCE(temp::text, '') || '°C' ELSE 'Нет' END AS heat_temp,
                test_name,
                CASE WHEN date_start IS NOT NULL
                     THEN to_char(date_start, 'DD.MM.YYYY') ELSE '' END AS date_start,
                CASE WHEN date_end IS NOT NULL
                     THEN to_char(date_end, 'DD.MM.YYYY') ELSE '' END AS date_end,
                status, id
            FROM tests{where_clause}
            ORDER BY {sort_col}
            LIMIT {self.page_size} OFFSET {self.current_page * self.page_size}
        """
        query = QSqlQuery(self.db.db)
        query.prepare(query_str)
        for i, val in enumerate(binds):
            query.bindValue(i, val)  # Привязываем значения фильтров
        if not query.exec():
            print(f"Query error: {query.lastError().text()}")  # Вывод ошибки, если запрос не удался
        self.model.setQuery(query)  # Установка результата в модель

        # 5. Устанавливаем заголовки таблицы
        headers = ["№", "Серия", "Линейка", "DN", "PN", "Вид испытания", "Ресурс", "Нагрев", "Название", "Дата начала", "Дата окончания", "Результат", "ID"]
        for i, h in enumerate(headers):
            self.model.setHeaderData(i, Qt.Orientation.Horizontal, h)

        # 6. Настраиваем размеры и режимы колонок
        header = self.tableView.horizontalHeader()
        for i, width in enumerate(self.fixed_widths):
            header.resizeSection(i, width)  # Устанавливаем ширину
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch if i == 8 else QHeaderView.ResizeMode.Fixed)  # Название — растяжимая
        header.setSectionHidden(12, True)  # Скрываем колонку ID

        # 7. Обновляем информацию о страницах (Пагинация)
        self.update_page_info()

        # 8. Если страница пуста и не первая — возвращаемся назад
        if self.model.rowCount() == 0 and self.current_page > 0:
            self.current_page -= 1
            self.load_page()

    def show_filter_menu(self, pos):     # Отображение меню фильтрации
        header = self.tableView.horizontalHeader()
        logical_index = header.logicalIndexAt(pos)
        # Только для нужных колонок (после «Серия»/«Линейка» индексы сдвинуты)
        # 1 series, 2 family, 3 DN, 4 PN, 5 test_type, 6 resource, 7 heat_temp, 11 result
        if logical_index not in [1, 2, 3, 4, 5, 6, 7, 11]:
            return

        unique_values = self.get_unique_values(logical_index)
        menu = QMenu(self)

        # Сброс фильтра
        if logical_index in self.filters:
            reset_action = menu.addAction("Сбросить фильтр")
            reset_action.triggered.connect(lambda: self.set_filter(logical_index, None))
            menu.addSeparator()

        # Значения
        for val in sorted(unique_values):
            action = menu.addAction(str(val))
            action.triggered.connect(lambda _, v=val: self.set_filter(logical_index, v))

        menu.exec(header.mapToGlobal(pos))

    def get_unique_values(self, col_index):     # Получение уникальных значений для колонки БЕЗ учёта текущих фильтров
        col = self.col_names[col_index]
        # heat и resource в БД — BOOLEAN; в меню фильтра показываем "Да"/"Нет"
        if col in ("heat_temp", "resource"):
            return ["Да", "Нет"]

        # Виртуальные колонки (нет в tests) — берём значения из своих таблиц.
        if col == "series":
            query_str = ("SELECT DISTINCT series_number FROM test_groups "
                         "WHERE series_number IS NOT NULL ORDER BY series_number")
        elif col == "family":
            query_str = ("SELECT DISTINCT family_number FROM test_families "
                         "WHERE family_number IS NOT NULL ORDER BY family_number")
        else:
            # Убираем фильтры, чтобы видеть ВСЕ возможные значения
            query_str = f"SELECT DISTINCT {col} FROM tests WHERE {col} IS NOT NULL ORDER BY {col}"
        query = QSqlQuery(self.db.db)
        if not query.exec(query_str):
            print(f"Error getting unique values: {query.lastError().text()}")
            return []
        
        values = []
        while query.next():
            values.append(query.value(0))
        return values

    def set_filter(self, col_index, value): # Установка/сброс фильтра
        if value is None:
            self.filters.pop(col_index, None)
        else:
            self.filters[col_index] = value
        self.go_to_last_page()
        self.refresh_chip_panel()

    def on_search_changed(self, text: str):
        """Вызывается при изменении строки поиска"""
        self._search_text = text
        self.current_page = 0
        self.load_page()
        self.update_page_info()
        self.refresh_chip_panel()

    def on_period_filter_changed(self, idx: int):
        """Переключение фильтра по периоду"""
        self._period_filter_idx = idx
        show_custom = (idx == 4)
        self.dateEditFrom.setVisible(show_custom)
        self.dateEditTo.setVisible(show_custom)
        self.labelDateTo.setVisible(show_custom)
        self.load_page_reset()
        self.refresh_chip_panel()

    def load_page_reset(self):
        """Сброс на первую страницу и перезагрузка"""
        self.current_page = 0
        self.load_page()
        self.update_page_info()

    def reset_all_filters(self):
        """Сбрасывает все фильтры, поиск и период"""
        self.filters = {}
        self._search_text = ""
        self._period_filter_idx = 0
        self.lineEditSearch.blockSignals(True)
        self.lineEditSearch.clear()
        self.lineEditSearch.blockSignals(False)
        self.comboFilterPeriod.blockSignals(True)
        self.comboFilterPeriod.setCurrentIndex(0)
        self.comboFilterPeriod.blockSignals(False)
        self.dateEditFrom.setVisible(False)
        self.dateEditTo.setVisible(False)
        self.labelDateTo.setVisible(False)
        self.current_page = 0
        self.load_page()
        self.update_page_info()
        self.refresh_chip_panel()

    def refresh_table(self):
        """Обновляет таблицу без сброса фильтров"""
        self.load_page()
        self.update_page_info()

    def export_to_excel(self):
        """Экспортирует текущую (отфильтрованную) выборку в Excel"""
        import pandas as pd  # Тяжёлый импорт — только когда реально нужен экспорт
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить как", "", "Excel файлы (*.xlsx)")
        if not path:
            return
        try:
            where_clause, binds = self.build_where()
            sort_col = "id ASC"
            query_str = f"""
                SELECT test_number,
                    COALESCE((
                        SELECT g.series_number
                        FROM test_group_members m
                        JOIN test_groups g ON g.id = m.group_id
                        WHERE m.test_id = tests.id AND g.series_number IS NOT NULL
                        LIMIT 1
                    ), '—') AS series,
                    COALESCE((
                        SELECT f.family_number
                        FROM test_group_members m
                        JOIN test_groups g ON g.id = m.group_id
                        JOIN test_families f ON f.id = g.family_id
                        WHERE m.test_id = tests.id AND f.family_number IS NOT NULL
                        LIMIT 1
                    ), '—') AS family,
                    dn, pn, test_type,
                    CASE WHEN resource THEN 'Да' ELSE 'Нет' END AS resource,
                    CASE WHEN heat THEN 'Да, ' || COALESCE(temp::text, '') || '°C' ELSE 'Нет' END AS heat_temp,
                    test_name,
                    CASE WHEN date_start IS NOT NULL THEN to_char(date_start, 'DD.MM.YYYY') ELSE '' END AS date_start,
                    CASE WHEN date_end IS NOT NULL THEN to_char(date_end, 'DD.MM.YYYY') ELSE '' END AS date_end,
                    status
                FROM tests{where_clause}
                ORDER BY {sort_col}
            """
            query = QSqlQuery(self.db.db)
            query.prepare(query_str)
            for i, val in enumerate(binds):
                query.bindValue(i, val)
            query.exec()
            headers = ["№", "Серия", "Линейка", "DN", "PN", "Вид испытания", "Ресурс", "Нагрев", "Название", "Дата начала", "Дата окончания", "Статус"]
            rows = []
            while query.next():
                rows.append([query.value(i) for i in range(12)])
            df = pd.DataFrame(rows, columns=headers)
            df.to_excel(path, index=False)
            QMessageBox.information(self, "Экспорт", f"Файл сохранён:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))

    def sort_by_column(self, logical_index: int):
        """
        Единственный обработчик клика по заголовку.
        - Обычный клик: сортировка по одной колонке, повторный — меняет порядок ASC/DESC.
        - Ctrl+клик: добавляет колонку к многоколоночной сортировке.
        """
        modifiers = QApplication.keyboardModifiers()

        if modifiers == Qt.KeyboardModifier.ControlModifier:
            # Многоколоночная сортировка — добавляем/переключаем
            if logical_index not in self.sort_columns:
                self.sort_columns.append(logical_index)
                self._col_sort_orders[logical_index] = Qt.SortOrder.AscendingOrder
            else:
                # Переключаем порядок для этой колонки
                cur = self._col_sort_orders.get(logical_index, Qt.SortOrder.AscendingOrder)
                self._col_sort_orders[logical_index] = (
                    Qt.SortOrder.DescendingOrder if cur == Qt.SortOrder.AscendingOrder
                    else Qt.SortOrder.AscendingOrder
                )
        else:
            # Одиночная сортировка
            if self.sort_columns == [logical_index]:
                # Та же колонка — переключаем порядок
                cur = self._col_sort_orders.get(logical_index, Qt.SortOrder.AscendingOrder)
                self._col_sort_orders[logical_index] = (
                    Qt.SortOrder.DescendingOrder if cur == Qt.SortOrder.AscendingOrder
                    else Qt.SortOrder.AscendingOrder
                )
            else:
                # Новая колонка — сбрасываем, начинаем по убыванию
                self.sort_columns = [logical_index]
                self._col_sort_orders[logical_index] = Qt.SortOrder.DescendingOrder

        # Обновляем визуальный индикатор стрелки в заголовке
        header = self.tableView.horizontalHeader()
        order = self._col_sort_orders.get(logical_index, Qt.SortOrder.AscendingOrder)
        header.setSortIndicator(logical_index, order)
        header.setSortIndicatorShown(True)

        # Синхронизируем sort_order для load_page (используется как fallback)
        self.sort_order = self._col_sort_orders.get(logical_index, Qt.SortOrder.AscendingOrder)

        self.current_page = 0  # При смене сортировки возвращаемся на первую страницу
        self.load_page()
        self.update_page_info()

    def save_dialog_data(self, dialog: DetailWindow):
        print("СИГНАЛ ПОЛУЧЕН! Начинаем сохранение...")

        data = self.collect_all_data_from_dialog(dialog)
        if not data or len(data) < 35:
            print(f"ОШИБКА: неверное количество полей: {len(data) if data else 'None'}")
            return

        date_start = data[7] if len(data) > 7 else ""
        year = date_start[:4] if date_start and len(date_start) >= 4 else ""

        is_new_record       = not dialog.test_id   # True — новая запись
        current_id: Optional[int] = None            # int для существующей записи, None для новой

        # ── Определяем номер испытания ─────────────────────────────────────
        if is_new_record:
            # Новая запись: генерируем следующий свободный номер
            seq_num     = self.get_seq_num_for_record(None, year)
            test_number = self.generate_formatted_number(date_start, seq_num)

            # Защита от гонки: если номер уже занят — берём следующий
            attempts = 0
            while not self.is_test_number_unique(test_number) and attempts < 50:
                seq_num    += 1
                test_number = self.generate_formatted_number(date_start, seq_num)
                attempts   += 1

        else:
            # Редактирование существующей записи.
            # dialog.test_id здесь гарантированно не None (is_new_record = False).
            # assert сужает тип до int и убирает предупреждение статического анализатора.
            assert dialog.test_id is not None
            current_id = dialog.test_id
            row = self.db.get_test_by_id(current_id)
            test_number = row[1] if row and row[1] else self.generate_formatted_number(
                date_start, self.get_seq_num_for_record(current_id, year))

            # Если дата изменилась и год стал другим — номер нужно обновить
            if row and row[1]:
                old_year_prefix = row[1][:2]     # "25" из "25-003"
                new_year_prefix = year[2:4] if len(year) >= 4 else ""
                if new_year_prefix and old_year_prefix != new_year_prefix:
                    # Год сменился — выдаём новый номер в новом году
                    seq_num     = self.get_seq_num_for_record(current_id, year)
                    test_number = self.generate_formatted_number(date_start, seq_num)
                    attempts    = 0
                    while not self.is_test_number_unique(test_number, current_id) and attempts < 50:
                        seq_num    += 1
                        test_number = self.generate_formatted_number(date_start, seq_num)
                        attempts   += 1

        # Финальная проверка уникальности перед записью в БД
        # current_id = None для новой записи, int — для существующей; оба варианта корректны
        if not self.is_test_number_unique(test_number, current_id):
            QMessageBox.critical(
                self, "Конфликт номера",
                f"Номер испытания {test_number} уже существует в базе данных.\n"
                "Сохранение отменено. Попробуйте изменить дату начала или обратитесь к администратору."
            )
            return

        full_data = (test_number,) + data

        try:
            if is_new_record:
                test_id, _ = self.db.insert_test(full_data)
                dialog.test_id = test_id
                print(f"Создана запись ID={test_id} → {test_number}")
            else:
                # current_id гарантированно не None в этой ветке (см. assert выше, строка ~874).
                assert current_id is not None, "current_id должна быть задана для существующей записи"
                safe_id: int = current_id
                self.db.update_test(safe_id, full_data)
                print(f"Обновлена запись ID={safe_id} → {test_number}")

            self.go_to_last_page()

            if hasattr(dialog, 'update_test_number_display'):
                dialog.update_test_number_display(test_number)

        except Exception as e:
            print(f"ОШИБКА СОХРАНЕНИЯ: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{e}")

    def add_test(self):  # Добавление новой записи
        dialog = DetailWindow(self, mode="edit")

        # Подключаем сигналы
        dialog.data_saved.connect(lambda: self.save_dialog_data(dialog))
        dialog.finished.connect(lambda result: self.on_detail_finished(dialog, result))

        dialog.show()  # Немодальное открытие
        self.detail_windows.append(dialog)  # Добавляем в список открытых окон

    def collect_all_data_from_dialog(self, dialog: DetailWindow) -> Optional[tuple]: #Сбор всех данных из окна детализации в кортеж для БД
        try:
            # === ОСНОВНЫЕ ПАРАМЕТРЫ ===
            dn = dialog.lineEditDN.text() if dialog.lineEditDN else ""
            pn = dialog.lineEditPN.text() if dialog.lineEditPN else ""
            test_type = dialog.comboBoxTestType.currentText() if dialog.comboBoxTestType else ""
            resource = "Да" if dialog.checkBoxResource.isChecked() else "Нет"
            heat = "Да" if dialog.checkBoxHeat.isChecked() else "Нет"
            temp = str(dialog.spinBoxTemp.value()) if dialog.checkBoxHeat.isChecked() else ""
            test_name = dialog.lineEditTestName.text() if dialog.lineEditTestName else ""
            date_start = dialog.dateEditStart.date().toString("yyyy-MM-dd") if dialog.dateEditStart else ""
            date_end = dialog.dateEditEnd.date().toString("yyyy-MM-dd") if dialog.dateEditEnd else ""
            load_method = dialog.comboBoxLoadMethod.currentText() if hasattr(dialog, 'comboBoxLoadMethod') else ""
            medium = dialog.lineEditMedium.text() if hasattr(dialog, 'lineEditMedium') else ""
            methodology = dialog.comboBoxTestMethodology.currentText() if hasattr(dialog, 'comboBoxTestMethodology') else ""

            # === ЦЕЛЬ И ОБЪЕКТЫ ===
            goal = dialog.textEditGoal.toPlainText() if dialog.textEditGoal else ""
            object_items = []
            if dialog.tableWidgetSpec:
                object_items = [
                    [
                        (dialog.tableWidgetSpec.item(row, col) or QTableWidgetItem("")).text()
                        for col in range(min(3, dialog.tableWidgetSpec.columnCount()))
                    ]
                    for row in range(dialog.tableWidgetSpec.rowCount())
                ]
            object_items_json = json.dumps(object_items)

            # === КОНСТРУКЦИЯ ===
            construction_text = dialog.textEditConstruction.toPlainText() if dialog.textEditConstruction else ""
            # Разделитель путей — '\n', а НЕ запятая: имена файлов могут содержать
            # запятую (напр. "Клапан №11, шаровый КШ11.png") и тогда путь рвётся.
            construction_photos = '\n'.join([
                dialog.listWidgetPhotos.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(dialog.listWidgetPhotos.count())
            ]) if dialog.listWidgetPhotos else ""

            # === ЗАДАЧИ И ОТВЕТСТВЕННЫЕ ===
            tasks = dialog.textEditTasks.toPlainText() if dialog.textEditTasks else ""
            issued_by = dialog.comboBoxIssuedBy.currentText() if dialog.comboBoxIssuedBy else ""
            conducted_by = dialog.comboBoxConductedBy.currentText() if dialog.comboBoxConductedBy else ""

            # === КОНТРОЛЬ (входной, промежуточный, выходной) ===
            def table_to_json(table):
                if not table:
                    return "[]"
                return json.dumps([
                    [(table.item(row, col) or QTableWidgetItem("")).text()
                    for col in range(table.columnCount())]
                    for row in range(table.rowCount())
                ])
            input_control = table_to_json(dialog.tableWidget)
            intermediate_control = table_to_json(dialog.tableWidget_2)
            output_control = table_to_json(dialog.tableWidget_3)

            # === ЦИКЛЫ ===
            # tableWidget_4: строка 0 — "Перепад давления", строка 1 — "Количество циклов"
            # (4 столбца — левый прямой/реверс, правый прямой/реверс). Раньше сохранялась
            # только строка 1 — "Перепад давления" терялась при каждой перезагрузке записи.
            cycles: dict = {}
            if dialog.tableWidget_4:
                cycles = {
                    "left_pipe": (dialog.tableWidget_4.item(1, 0) or QTableWidgetItem("")).text(),
                    "left_with_body": (dialog.tableWidget_4.item(1, 1) or QTableWidgetItem("")).text(),
                    "right_pipe": (dialog.tableWidget_4.item(1, 2) or QTableWidgetItem("")).text(),
                    "right_with_body": (dialog.tableWidget_4.item(1, 3) or QTableWidgetItem("")).text(),
                    # 5-й столбец: одновременное нагружение (прямой левый + прямой правый)
                    "both_direct": (dialog.tableWidget_4.item(1, 4) or QTableWidgetItem("")).text(),
                    "diff_pressure": {
                        "left_pipe": (dialog.tableWidget_4.item(0, 0) or QTableWidgetItem("")).text(),
                        "left_with_body": (dialog.tableWidget_4.item(0, 1) or QTableWidgetItem("")).text(),
                        "right_pipe": (dialog.tableWidget_4.item(0, 2) or QTableWidgetItem("")).text(),
                        "right_with_body": (dialog.tableWidget_4.item(0, 3) or QTableWidgetItem("")).text(),
                        "both_direct": (dialog.tableWidget_4.item(0, 4) or QTableWidgetItem("")).text(),
                    },
                }
            # === СТАТУСЫ ГЕРМЕТИЧНОСТИ (затвор + внешняя среда, раздельно, для всех 3 этапов) ===
            # Раньше в БД сохранялся только ОДИН итоговый текст (labelInputStatus, только
            # для входного контроля) — при переоткрытии записи промежуточный/выходной
            # контроль сбрасывались на "Не проводилось", а входной терял разделение на
            # "затвор"/"внешняя среда". Теперь сохраняем сырое состояние всех 6 радиокнопок
            # для каждого из 3 этапов — восстановление становится точным 1:1.
            cycles["seal_status"] = {
                suffix: self._get_seal_status(dialog, suffix)
                for suffix in ('input', 'intermediate', 'output')
            }
            # failure_node — общий справочник, но выбранное значение хранится per-test
            # failure_cycle — номер цикла конкретного испытания
            cycles["failure_node"] = (
                dialog.comboBoxFailureNode.currentText()
                if hasattr(dialog, 'comboBoxFailureNode') else ""
            )
            cycles["failure_cycle"] = (
                dialog.lineEditFailureCycle.text()
                if hasattr(dialog, 'lineEditFailureCycle') else ""
            )
            # Плановый ресурс и статусы этапов — существующие виджеты, ранее не
            # сохранялись. Нужны окну аналитики (KPI «Плановый ресурс», воронка
            # ресурсных, линия плана в графике серии).
            cycles["planned_resource"] = (
                dialog.lineEditResource.text()
                if hasattr(dialog, 'lineEditResource') else ""
            )
            cycles["input_status"] = (
                dialog.labelInputStatus.text()
                if hasattr(dialog, 'labelInputStatus') else ""
            )
            cycles["resource_status"] = (
                dialog.labelResourceStatus.text()
                if hasattr(dialog, 'labelResourceStatus') else ""
            )
            cycles_json = json.dumps(cycles)

            # === АНАЛИЗ И ЗАКЛЮЧЕНИЕ ===
            analysis_text = dialog.textEditAnalysis.toPlainText() if dialog.textEditAnalysis else ""
            # Разделитель '\n' (см. пояснение выше для construction_photos).
            analysis_photos = '\n'.join([
                dialog.listWidgetPhotos_2.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(dialog.listWidgetPhotos_2.count())
            ]) if dialog.listWidgetPhotos_2 else ""
            conclusion = dialog.textEditConclusion.toPlainText() if dialog.textEditConclusion else ""

            # === СТАТУС И АУДИТ ===
            status = dialog.comboBoxStatus.currentText() if dialog.comboBoxStatus else "Запланировано"
            last_modified = dialog.dateEditLastModified.dateTime().toString("yyyy-MM-dd hh:mm:ss") if hasattr(dialog, 'dateEditLastModified') else ""
            modified_by = dialog.lineEditModifiedBy.text() if dialog.lineEditModifiedBy else ""

            # === ОСНАСТКА ===
            if hasattr(dialog, 'tableWidgetEquipment'):
                equipment_rows = []                                         # Список всех строк таблицы
                row_count = dialog.tableWidgetEquipment.rowCount()
                col_count = dialog.tableWidgetEquipment.columnCount()

                for r in range(row_count):
                    row_data = []                                           # Данные одной строки
                    for c in range(col_count):
                        item = dialog.tableWidgetEquipment.item(r, c)
                        cell_text = item.text() if item is not None else ""
                        row_data.append(cell_text)
                    equipment_rows.append(row_data)

                equipment_json = json.dumps(equipment_rows)
            else:
                equipment_json = "[]"

            # === ЗАМЕР МОМЕНТА КРУЧЕНИЯ — чекбокс + таблицы ===
            torque_test_enabled = "Да" if dialog.checkBoxTorqueTest.isChecked() else "Нет"

            # === ВХОДНОЙ КОНТРОЛЬ (таблица замера момента) ===
            torque_input_json = "[]"
            if torque_test_enabled == "Да" and hasattr(dialog, 'tableWidgetTorqueInput'):
                input_rows = []  
                row_count = dialog.tableWidgetTorqueInput.rowCount()
                col_count = dialog.tableWidgetTorqueInput.columnCount()
                
                for r in range(row_count):
                    row_data = []  
                    for c in range(col_count):
                        item = dialog.tableWidgetTorqueInput.item(r, c)
                        cell_text = item.text() if item is not None else ""
                        row_data.append(cell_text)
                    input_rows.append(row_data)
                
                torque_input_json = json.dumps(input_rows)

            # === ВЫХОДНОЙ КОНТРОЛЬ (таблица замера момента) ===
            torque_output_json = "[]"
            if torque_test_enabled == "Да" and hasattr(dialog, 'tableWidgetTorqueOutput'):
                output_rows = []  
                row_count = dialog.tableWidgetTorqueOutput.rowCount()
                col_count = dialog.tableWidgetTorqueOutput.columnCount()
                
                for r in range(row_count):
                    row_data = []  
                    for c in range(col_count):
                        item = dialog.tableWidgetTorqueOutput.item(r, c)
                        cell_text = item.text() if item is not None else ""
                        row_data.append(cell_text)
                    output_rows.append(row_data)
                
                torque_output_json = json.dumps(output_rows)

            # === ДЕФЕКТЫ (узел + категория, 2 пары) ===
            defects = {
                'node_1':     (dialog.comboBoxDefectNode_1.currentText()
                               if hasattr(dialog, 'comboBoxDefectNode_1') else ''),
                'category_1': (dialog.comboBoxDefectCategory_1.currentText()
                               if hasattr(dialog, 'comboBoxDefectCategory_1') else ''),
                'node_2':     (dialog.comboBoxDefectNode_2.currentText()
                               if hasattr(dialog, 'comboBoxDefectNode_2') else ''),
                'category_2': (dialog.comboBoxDefectCategory_2.currentText()
                               if hasattr(dialog, 'comboBoxDefectCategory_2') else ''),
            }
            defects_json = json.dumps(defects, ensure_ascii=False)

            # === ТИП УПРАВЛЕНИЯ (вкладка «Оснастка и др.») ===
            control_type = ""
            if hasattr(dialog, 'radioHandle'):
                if dialog.radioGearbox.isChecked():
                    control_type = "Редуктор"
                elif dialog.radioElectric.isChecked():
                    control_type = "Электропривод"
                elif dialog.radioPneumatic.isChecked():
                    control_type = "Пневмопривод"
                elif dialog.radioHandle.isChecked():
                    control_type = "Рукоятка"
            control = {
                'type':        control_type,
                'model':       dialog.lineEditControlModel.text() if hasattr(dialog, 'lineEditControlModel') else "",
                'force_move':  dialog.lineEditForceMove.text()    if hasattr(dialog, 'lineEditForceMove')    else "",
                'force_break': dialog.lineEditForceBreak.text()   if hasattr(dialog, 'lineEditForceBreak')   else "",
                'open_time':   dialog.lineEditOpenTime.text()     if hasattr(dialog, 'lineEditOpenTime')     else "",
                'close_time':  dialog.lineEditCloseTime.text()    if hasattr(dialog, 'lineEditCloseTime')    else "",
            }
            control_json = json.dumps(control, ensure_ascii=False)

            # === ЗАМЕЧАНИЯ + РАБОЧАЯ СРЕДА ПО ЭТАПАМ ===
            remarks = dialog.textEditRemarks.toPlainText() if hasattr(dialog, 'textEditRemarks') else ""
            def _medium(name):
                w = getattr(dialog, name, None)
                return w.currentText() if w else ""
            media_low_input   = _medium('comboBoxMediumLow_input')
            media_high_input  = _medium('comboBoxMediumHigh_input')
            media_low_inter   = _medium('comboBoxMediumLow_intermediate')
            media_high_inter  = _medium('comboBoxMediumHigh_intermediate')
            media_low_output  = _medium('comboBoxMediumLow_output')
            media_high_output = _medium('comboBoxMediumHigh_output')

            # === ВОЗВРАЩАЕМ КОРТЕЖ ===
            return (
                dn,                    # 0
                pn,                    # 1
                test_type,             # 2
                resource,              # 3
                heat,                  # 4
                temp,                  # 5
                test_name,             # 6
                date_start,            # 7
                date_end,              # 8
                goal,                  # 9
                object_items_json,     # 10
                construction_text,     # 11
                construction_photos,   # 12
                tasks,                 # 13
                input_control,         # 14
                intermediate_control,  # 15
                output_control,        # 16
                cycles_json,           # 17
                analysis_text,         # 18
                analysis_photos,       # 19
                conclusion,            # 20
                status,                # 21  ← из comboBoxStatus
                last_modified,         # 22  ← из dateEditLastModified
                modified_by,           # 23  ← из lineEditModifiedBy
                issued_by,             # 24  ← из comboBoxIssuedBy
                conducted_by,          # 25  ← из comboBoxConductedBy
                load_method,           # 26
                medium,                # 27
                methodology,           # 28
                equipment_json,        # 29
                torque_test_enabled,   # 30
                torque_input_json,     # 31
                torque_output_json,    # 32
                defects_json,          # 33
                control_json,          # 34
                remarks,               # 35  ← textEditRemarks
                media_low_input,       # 36  ← comboBoxMediumLow_input
                media_high_input,      # 37  ← comboBoxMediumHigh_input
                media_low_inter,       # 38  ← comboBoxMediumLow_intermediate
                media_high_inter,      # 39  ← comboBoxMediumHigh_intermediate
                media_low_output,      # 40  ← comboBoxMediumLow_output
                media_high_output,     # 41  ← comboBoxMediumHigh_output
            )

        except Exception as e:
            print(f"Ошибка при сборе данных: {e}")
            return None
        

    def edit_test(self):  # Редактирование записи
        selection_model = self.tableView.selectionModel()
        if not selection_model or not selection_model.selectedRows():
            return
        row = selection_model.selectedRows()[0].row()
        test_id_index = self.model.index(row, 12)
        test_id = int(self.model.data(test_id_index))

        dialog = DetailWindow(self, mode="edit")
        dialog.test_id = test_id
        self.load_data_to_dialog(test_id, dialog)

        # Подключаем сигналы
        dialog.data_saved.connect(lambda: self.save_dialog_data(dialog))
        dialog.finished.connect(lambda result: self.on_detail_finished(dialog, result))

        dialog.show()  # Немодальное открытие (т.е. можно параллельно открывать несколько окон, иначе ставить exec)
        self.detail_windows.append(dialog)  # Добавляем в список открытых окон

    def on_detail_finished(self, dialog: DetailWindow, result):
        if result == QDialog.DialogCode.Accepted:
            self.save_dialog_data(dialog)
        if dialog in self.detail_windows:
            self.detail_windows.remove(dialog)
    
    def update_test_number(self, test_id: int):
        row = self.db.get_test_by_id(test_id)
        if row:
            date_start = row[9]  # date_start
            if date_start:
                year = date_start[:4]
                seq_num = self.get_seq_num_for_record(test_id, year)
                new_num = self.generate_formatted_number(date_start, seq_num)
                query = QSqlQuery(self.db.db)
                query.prepare("UPDATE tests SET test_number = ? WHERE id = ?")
                query.bindValue(0, new_num)
                query.bindValue(1, test_id)
                if not query.exec():
                    print(f"Error updating test_number: {query.lastError().text()}")

    def load_data_to_dialog(self, test_id: int, dialog: DetailWindow): # Загрузка данных в диалог
        row = self.db.get_test_by_id(test_id)
        if row:
            if dialog.lineEditDN:
                dialog.lineEditDN.setText(row[2])  # DN
            if dialog.lineEditPN:
                dialog.lineEditPN.setText(row[3])  # PN
            if dialog.comboBoxTestType:
                dialog.comboBoxTestType.setCurrentText(row[4])  # Вид испытания
            if dialog.checkBoxResource:
                dialog.checkBoxResource.setChecked(row[5] == "Да") # Ресурс
            if dialog.checkBoxHeat:
                dialog.checkBoxHeat.setChecked(row[6] == "Да")  # Нагрев
            if dialog.spinBoxTemp:
                dialog.spinBoxTemp.setValue(int(row[7]) if row[7] else 0)  # Температура
            if dialog.lineEditTestName:
                dialog.lineEditTestName.setText(row[8])  # Название
            if dialog.dateEditStart:
                dialog.dateEditStart.setDate(QDate.fromString(row[9], "yyyy-MM-dd"))  # Дата начала
            if dialog.dateEditEnd:
                dialog.dateEditEnd.setDate(QDate.fromString(row[10], "yyyy-MM-dd"))  # Дата окончания
            if dialog.textEditGoal:
                dialog.textEditGoal.setPlainText(row[11])  # Цель
            if dialog.tableWidgetSpec:
                object_items = json.loads(row[12]) if row[12] else []  # Объекты
                dialog.tableWidgetSpec.setRowCount(len(object_items))
                for r, item in enumerate(object_items):
                    for c, val in enumerate(item):
                        cell = QTableWidgetItem(val or "")
                        cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                        dialog.tableWidgetSpec.setItem(r, c, cell)
            if dialog.textEditConstruction:
                dialog.textEditConstruction.setPlainText(row[13])  # Конструкция
            if dialog.listWidgetPhotos:
                photos = row[14].split('\n') if row[14] else []  # Фото конструкции
                # Фоновая загрузка — окно открывается сразу, миниатюры «доезжают»
                # следом (сетевые файлы читаются не в GUI-потоке). Воркер сам
                # пропускает несуществующие/битые пути.
                dialog._spawn_photo_worker(photos, dialog.listWidgetPhotos)
            if dialog.textEditTasks:
                dialog.textEditTasks.setPlainText(row[15])  # Задачи
            def json_to_table(json_str, table):  # Конвертация JSON в таблицу
                if not table or not json_str:
                    return
                data = json.loads(json_str)
                # НЕ уменьшаем число строк ниже уже настроенного шаблона таблицы
                # (иначе для старых записей с пустым JSON "[]" таблица схлопывалась
                #  в 0 строк — пропадали сетка, заголовки левого столбца и строка "Рисп =").
                if len(data) > table.rowCount():
                    table.setRowCount(len(data))
                for r, row_data in enumerate(data):
                    for c, val in enumerate(row_data):
                        cell = QTableWidgetItem(val or "")
                        # Центрируем при загрузке — иначе после повторного открытия
                        # ячейки становились по левому краю (при первичном заполнении
                        # они центрированы настройкой таблицы).
                        cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                        table.setItem(r, c, cell)
            json_to_table(row[16], dialog.tableWidget)  # Входной контроль
            json_to_table(row[17], dialog.tableWidget_2)  # Промежуточный
            json_to_table(row[18], dialog.tableWidget_3)  # Выходной
            cycles = json.loads(row[19]) if row[19] else {}  # Циклы
            if dialog.tableWidget_4:
                dialog.tableWidget_4.setItem(1, 0, QTableWidgetItem(cycles.get("left_pipe", "0")))
                dialog.tableWidget_4.setItem(1, 1, QTableWidgetItem(cycles.get("left_with_body", "0")))
                dialog.tableWidget_4.setItem(1, 2, QTableWidgetItem(cycles.get("right_pipe", "0")))
                dialog.tableWidget_4.setItem(1, 3, QTableWidgetItem(cycles.get("right_with_body", "0")))
                dialog.tableWidget_4.setItem(1, 4, QTableWidgetItem(cycles.get("both_direct", "0")))
                diff_pressure = cycles.get("diff_pressure", {})
                dialog.tableWidget_4.setItem(0, 0, QTableWidgetItem(diff_pressure.get("left_pipe", "")))
                dialog.tableWidget_4.setItem(0, 1, QTableWidgetItem(diff_pressure.get("left_with_body", "")))
                dialog.tableWidget_4.setItem(0, 2, QTableWidgetItem(diff_pressure.get("right_pipe", "")))
                dialog.tableWidget_4.setItem(0, 3, QTableWidgetItem(diff_pressure.get("right_with_body", "")))
                dialog.tableWidget_4.setItem(0, 4, QTableWidgetItem(diff_pressure.get("both_direct", "")))
            # failure_node: значение per-test, но варианты из общего справочника
            if hasattr(dialog, 'comboBoxFailureNode'):
                node = cycles.get("failure_node", "")
                if node:
                    # Если значение уже есть в списке — выбираем, иначе просто вписываем текст
                    idx = dialog.comboBoxFailureNode.findText(node)
                    if idx >= 0:
                        dialog.comboBoxFailureNode.setCurrentIndex(idx)
                    else:
                        dialog.comboBoxFailureNode.setCurrentText(node)
            if hasattr(dialog, 'lineEditFailureCycle'):
                dialog.lineEditFailureCycle.setText(cycles.get("failure_cycle", ""))

            # Плановый ресурс + восстановление статусов этапов (см. save-часть в
            # collect_data). Без восстановления открытие+пересохранение теста
            # сбросило бы метки в «Не проводилось» и затёрло сохранённый статус.
            if hasattr(dialog, 'lineEditResource'):
                dialog.lineEditResource.setText(cycles.get("planned_resource", ""))
            self._restore_resource_status(dialog, cycles.get("resource_status", ""))
            seal_statuses = cycles.get("seal_status", {})
            for _suffix in ('input', 'intermediate', 'output'):
                self._restore_seal_status(dialog, _suffix, seal_statuses.get(_suffix, {}))

            if dialog.textEditAnalysis:
                dialog.textEditAnalysis.setPlainText(row[20])  # Анализ
            if dialog.listWidgetPhotos_2:
                analysis_photos = row[21].split('\n') if row[21] else []  # Фото анализа
                # Фоновая загрузка (см. пояснение для listWidgetPhotos выше).
                dialog._spawn_photo_worker(analysis_photos, dialog.listWidgetPhotos_2)
            if dialog.textEditConclusion:
                dialog.textEditConclusion.setPlainText(row[22])  # Заключение
            if hasattr(dialog, 'dateEditLastModified') and row[23]:
                dt = QDateTime.fromString(row[23], "yyyy-MM-dd hh:mm:ss")
                dialog.dateEditLastModified.setDateTime(dt)
            if hasattr(dialog, 'lineEditModifiedBy'):
                dialog.lineEditModifiedBy.setText(row[24] or "")
            if hasattr(dialog, 'comboBoxIssuedBy'):
                dialog.comboBoxIssuedBy.setCurrentText(row[25] or "")
            if hasattr(dialog, 'comboBoxConductedBy'):
                dialog.comboBoxConductedBy.setCurrentText(row[26] or "")
            if hasattr(dialog, 'comboBoxStatus'):
                dialog.comboBoxStatus.setCurrentText(row[27] or "Запланировано")
            if hasattr(dialog, 'comboBoxLoadMethod') and row[28]:
                dialog.comboBoxLoadMethod.setCurrentText(row[28])
            if hasattr(dialog, 'lineEditMedium') and row[29]:
                dialog.lineEditMedium.setText(row[29])
            if hasattr(dialog, 'comboBoxTestMethodology') and row[30]:
                dialog.comboBoxTestMethodology.setCurrentText(row[30])
            
            # Загрузка оснастки
            if hasattr(dialog, 'tableWidgetEquipment') and row[31]: 
                equipment = json.loads(row[31])
                dialog.tableWidgetEquipment.setRowCount(len(equipment))
                for r, row_data in enumerate(equipment):
                    for c, val in enumerate(row_data):
                        item = QTableWidgetItem(val)
                        dialog.tableWidgetEquipment.setItem(r, c, item)

            # Загрузка замера момента
            if hasattr(dialog, 'checkBoxTorqueTest') and len(row) > 32 and row[32]:
                enabled = row[32] == "Да"
                dialog.checkBoxTorqueTest.setChecked(enabled)
                
                # Вызываем обработчик с правильным состоянием
                state = Qt.CheckState.Checked if enabled else Qt.CheckState.Unchecked
                dialog.on_torque_test_changed(state)

            if hasattr(dialog, 'tableWidgetTorqueInput') and row[33]:
                input_data = json.loads(row[33])
                dialog.tableWidgetTorqueInput.setRowCount(len(input_data))
                for r, row_data in enumerate(input_data):
                    for c, val in enumerate(row_data):
                        item = QTableWidgetItem(val)
                        dialog.tableWidgetTorqueInput.setItem(r, c, item)

            if hasattr(dialog, 'tableWidgetTorqueOutput') and row[34]:
                output_data = json.loads(row[34])
                dialog.tableWidgetTorqueOutput.setRowCount(len(output_data))
                for r, row_data in enumerate(output_data):
                    for c, val in enumerate(row_data):
                        item = QTableWidgetItem(val)
                        dialog.tableWidgetTorqueOutput.setItem(r, c, item)

            # Загрузка дефектов (узел + категория, 2 пары)
            if len(row) > 35 and row[35]:
                defects = json.loads(row[35]) if row[35] else {}
                for idx, (node_attr, cat_attr) in enumerate([
                    ('comboBoxDefectNode_1', 'comboBoxDefectCategory_1'),
                    ('comboBoxDefectNode_2', 'comboBoxDefectCategory_2'),
                ], start=1):
                    node_val = defects.get(f'node_{idx}', '')
                    cat_val  = defects.get(f'category_{idx}', '')
                    node_cb = getattr(dialog, node_attr, None)
                    cat_cb  = getattr(dialog, cat_attr, None)
                    if node_cb and node_val:
                        i = node_cb.findText(node_val)
                        node_cb.setCurrentIndex(i) if i >= 0 else node_cb.setCurrentText(node_val)
                    if cat_cb and cat_val:
                        i = cat_cb.findText(cat_val)
                        cat_cb.setCurrentIndex(i) if i >= 0 else cat_cb.setCurrentText(cat_val)

            # Загрузка типа управления (вкладка «Оснастка и др.»)
            if len(row) > 36 and row[36] and hasattr(dialog, 'radioHandle'):
                control = json.loads(row[36]) if row[36] else {}
                radio_by_type = {
                    'Рукоятка':      'radioHandle',
                    'Редуктор':      'radioGearbox',
                    'Электропривод': 'radioElectric',
                    'Пневмопривод':  'radioPneumatic',
                }
                rb_attr = radio_by_type.get(control.get('type', ''))
                if rb_attr and hasattr(dialog, rb_attr):
                    getattr(dialog, rb_attr).setChecked(True)  # включит нужные поля через toggled
                if hasattr(dialog, 'lineEditControlModel'):
                    dialog.lineEditControlModel.setText(control.get('model', ''))
                    dialog.lineEditForceMove.setText(control.get('force_move', ''))
                    dialog.lineEditForceBreak.setText(control.get('force_break', ''))
                    dialog.lineEditOpenTime.setText(control.get('open_time', ''))
                    dialog.lineEditCloseTime.setText(control.get('close_time', ''))

            # === Замечания + рабочая среда по этапам (поля 37..43, добавлены при миграции) ===
            if hasattr(dialog, 'textEditRemarks') and len(row) > 37:
                dialog.textEditRemarks.setPlainText(row[37] or "")
            for _name, _idx in (
                ('comboBoxMediumLow_input',         38),
                ('comboBoxMediumHigh_input',        39),
                ('comboBoxMediumLow_intermediate',  40),
                ('comboBoxMediumHigh_intermediate', 41),
                ('comboBoxMediumLow_output',        42),
                ('comboBoxMediumHigh_output',       43),
            ):
                _w = getattr(dialog, _name, None)
                if _w and len(row) > _idx and row[_idx]:
                    _i = _w.findText(row[_idx])
                    _w.setCurrentIndex(_i) if _i >= 0 else _w.setCurrentText(row[_idx])

        dialog.test_id = test_id

        test_number = str(row[1]) if row and len(row) > 1 and row[1] else None  # Получаем строковый номер испытания

        if hasattr(dialog, 'update_test_number_display'):
            dialog.update_test_number_display(test_number)

        if hasattr(dialog, 'load_links'):   # Загружаем связанные тесты
            dialog.load_links()

    @staticmethod
    def _get_seal_status(dialog, suffix: str) -> dict:
        """Считывает сырое состояние двух групп радиокнопок герметичности одного этапа
        (_input/_intermediate/_output): "затвор" (Closure) и "к внешней среде" (External).
        Возвращает {'closure': 'passed'|'failed'|'not_tested', 'external': ...} —
        именно в таком сыром виде статус сохраняется в БД (cycles.seal_status),
        чтобы при следующем открытии записи восстановить каждую радиокнопку точно."""
        def state(group: str) -> str:
            failed = getattr(dialog, f'radioButton{group}Failed_{suffix}', None)
            passed = getattr(dialog, f'radioButton{group}Passed_{suffix}', None)
            if failed and failed.isChecked():
                return 'failed'
            if passed and passed.isChecked():
                return 'passed'
            return 'not_tested'
        return {'closure': state('Closure'), 'external': state('External')}

    @staticmethod
    def _restore_seal_status(dialog, suffix: str, seal_status: dict):
        """Восстанавливает обе группы радиокнопок герметичности одного этапа из сырого
        состояния, сохранённого _get_seal_status(). В отличие от старого варианта
        (восстановление из одного объединённого текстового статуса), здесь "затвор" и
        "к внешней среде" переключаются независимо и точно как были сохранены."""
        cap = {'passed': 'Passed', 'failed': 'Failed', 'not_tested': 'NotTested'}
        for group, key in (('Closure', 'closure'), ('External', 'external')):
            value = seal_status.get(key, 'not_tested')
            rb = getattr(dialog, f'radioButton{group}{cap.get(value, "NotTested")}_{suffix}', None)
            if rb:
                rb.setChecked(True)

    @staticmethod
    def _restore_resource_status(dialog, status: str):
        """Восстанавливает радиокнопки статуса ресурса из сохранённого текста метки.
        Отображение 1:1 (одна эксклюзивная группа из 3 кнопок)."""
        mapping = {
            'Пройдено':    'radioButtonResourcePassed',
            'Не пройдено': 'radioButtonResourceFailed',
        }
        target = mapping.get(status, 'radioButtonResourceNotTested')
        rb = getattr(dialog, target, None)
        if rb:
            rb.setChecked(True)

    def delete_test(self): # Удаление записи
        current_index = self.tableView.currentIndex()
        if not current_index.isValid():
            QMessageBox.warning(self, "Удаление", "Выберите запись для удаления")
            return
        row = current_index.row()
        test_id_index = self.model.index(row, 12)
        test_id = int(self.model.data(test_id_index, Qt.ItemDataRole.DisplayRole))
        # Получаем название для подтверждения
        name_index = self.model.index(row, 8)
        name = self.model.data(name_index) or ""
        reply = QMessageBox.question(
            self, "Подтверждение удаления",
            f"Удалить запись?\n\n{name}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.db.delete_test(test_id)
        self.load_page() # Обновление страницы после удаления

    def open_detail_window(self, index: QModelIndex):
        row_idx = index.row()
        test_id_index = self.model.index(row_idx, 12)
        test_id = int(self.model.data(test_id_index))

        dialog = DetailWindow(self, mode="view")
        dialog.test_id = test_id

        # Загружаем данные и сразу передаём номер испытания
        row = self.db.get_test_by_id(test_id)
        self.load_data_to_dialog(test_id, dialog)  # внутри уже будет правильная передача

        dialog.show()
        self.detail_windows.append(dialog)
        dialog.finished.connect(lambda result: self.safe_remove_dialog(dialog))
    
    def safe_remove_dialog(self, dialog):
        if dialog in self.detail_windows:
            self.detail_windows.remove(dialog)
    
    def update_page_info(self): # Обновление информации о страницах
        total = self.get_total_count()
        pages = (total + self.page_size - 1) // self.page_size if total > 0 else 1
        current = self.current_page + 1
        self.labelPageInfo.setText(f"Страница {current} из {pages}")
        self.labelTotalRecords.setText(f"Всего записей: {total}")
        self.btnPrevPage.setEnabled(current > 1)
        self.btnNextPage.setEnabled(current < pages)

    def go_to_last_page(self): # Переход на последнюю страницу
        total = self.get_total_count()
        if total > 0:
            self.current_page = (total - 1) // self.page_size
        self.load_page()
        self.update_page_info()

    def prev_page(self): # Предыдущая страница
        if self.current_page > 0:
            self.current_page -= 1
            self.load_page()
            self.update_page_info()

    def next_page(self): # Следующая страница
        total = self.get_total_count()
        if (self.current_page + 1) * self.page_size < total:
            self.current_page += 1
            self.load_page()
            self.update_page_info()
    
    def open_equipment_catalog(self): # Открывает окно справочника оснастки
        from equipment_catalog_dialog import EquipmentCatalogDialog  # Тяжёлый импорт (pandas) — лениво
        dialog = EquipmentCatalogDialog(self) # ← передаём self (MainWindow)
        dialog.exec()
    
    def apply_modern_style(self):
        """Применяет современный стиль к главному окну"""
        # Улучшаем таблицу
        self.tableView.setAlternatingRowColors(True)
        self.tableView.setShowGrid(True)
        self.tableView.verticalHeader().setVisible(False)
        self.tableView.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tableView.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)  # Shift + выбор

        header = self.tableView.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumSectionSize(80)
        header.setStretchLastSection(False)

        # Стиль статус-бара — из активной темы
        self._apply_statusbar_style()

    def _apply_statusbar_style(self):
        """Красит статус-бар и его подписи по текущей теме (свет/тьма)."""
        self.statusbar.setStyleSheet(f"""
            QStatusBar {{
                background-color: {AppStyle.STATUSBAR_BG};
                border-top: 1px solid {AppStyle.BORDER};
                color: {AppStyle.TEXT};
            }}
        """)
        if hasattr(self, '_user_label'):
            self._user_label.setStyleSheet(f"color: {AppStyle.TEXT_MUTED}; font-size: 9pt;")
        if hasattr(self, '_status_hint'):
            self._status_hint.setStyleSheet(f"color: {AppStyle.TEXT_MUTED}; font-size: 9pt;")

    def toggle_theme(self, checked: bool):
        """Переключает тему оформления всего приложения и запоминает выбор."""
        name = 'dark' if checked else 'light'
        heartbeat.set_action(f"toggle_theme → {name}")
        AppStyle.apply_theme(name)          # применяет ко всем открытым окнам
        self._apply_statusbar_style()       # статус-бар со своим stylesheet — обновляем отдельно
        self.chkTheme.setText("☀  Светлая тема" if checked else "🌙  Тёмная тема")
        try:
            self.db.set_setting('theme', name)
        except Exception as e:
            print(f"Не удалось сохранить тему: {e}")
        heartbeat.set_action("toggle_theme завершён")
        try:
            self.db.set_setting('theme', name)
        except Exception as e:
            print(f"Не удалось сохранить тему: {e}")

    def eventFilter(self, obj, event):
        return super().eventFilter(obj, event)

    def edit_test_by_id(self, test_id: int):
        """Открывает тест по ID (используется из вкладки Связь)"""
        dialog = DetailWindow(self, mode="edit")
        dialog.test_id = test_id
        self.load_data_to_dialog(test_id, dialog)

        # Подключаем сигналы
        dialog.data_saved.connect(lambda: self.save_dialog_data(dialog))
        dialog.finished.connect(lambda result: self.on_detail_finished(dialog, result))

        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        self.detail_windows.append(dialog)

    def view_test_by_id(self, test_id: int):
        """Открывает тест по ID в режиме просмотра (из карты испытаний).
        Окно открывается ПОВЕРХ карты испытаний."""
        dialog = DetailWindow(self, mode="view")
        dialog.test_id = test_id
        self.load_data_to_dialog(test_id, dialog)
        dialog.finished.connect(lambda result: self.safe_remove_dialog(dialog))
        # FIX #4: показываем и принудительно поднимаем поверх всех окон
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        self.detail_windows.append(dialog)
        return dialog
    
    def open_analytics(self):
        from analytics_window import AnalyticsWindow  # Тяжёлый импорт (matplotlib) — лениво
        dialog = AnalyticsWindow(self, self.db)
        dialog.exec()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Явный AppUserModelID — Windows группирует ВСЕ окна приложения под одной
    # иконкой на панели задач (main + все detail_window показываются миниатюрами
    # при наведении), а не под python.exe.
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RRS.ValveExpo.App")
        except Exception:
            pass
    # Логотип компании — заголовок окна + панель задач (для всех окон приложения)
    app.setWindowIcon(QIcon(":/icons/logo.ico"))

    # Подсказки (tooltip) — в тёмной теме по умолчанию тёмный текст на тёмном фоне,
    # почти не видно. Задаём читаемый стиль глобально для всего приложения.
    app.setStyleSheet(app.styleSheet() + """
        QToolTip {
            color: #F0F3F8;
            background-color: #2A3040;
            border: 1px solid #5A6B82;
            border-radius: 4px;
            padding: 4px 7px;
            font: 12px 'Segoe UI';
        }
    """)

    reset_log()
    heartbeat.start()   # watchdog зависаний (см. debug_log.py)

    # === Запуск приложения ===
    window = MainWindow()
    window.showMaximized()
    # Системный заголовок окна перекрашиваем под тему уже после показа окна
    AppStyle.apply_native_titlebar(window)

    # Стресс-тест: если VALVE_STRESS_TEST=1 — автоматически молотим смену темы
    # и открытие/закрытие окон, чтобы ловить зависания без ручных кликов.
    if os.environ.get("VALVE_STRESS_TEST") == "1":
        from stress_test import run_stress_test
        run_stress_test(window)

    sys.exit(app.exec())