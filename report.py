# ═══════════════════════════════════════════════════════════════════════════
# report.py
#
# Рисует PDF-протокол испытания.
#
# Этот файл НЕ знает про Qt и про окно DetailWindow — он получает готовый
# словарь `data` (см. report_data.py::DataCollector.collect_from_window) и
# просто раскладывает его в flowable-элементы ReportLab (Paragraph/Table/...).
# Если нужно поменять СОДЕРЖИМОЕ отчёта (какие поля выводятся) — правим
# report_data.py. Если нужно поменять ВНЕШНИЙ ВИД (цвета/отступы/шрифты) —
# правим этот файл.
#
# Несколько важных технических приёмов, на которых всё держится:
#
#   1. RoundedTable — обычная reportlab Table, которая перед отрисовкой
#      содержимого рисует под собой скруглённый прямоугольник-подложку
#      (canvas.roundRect). Сам ReportLab круглых углов не умеет — все
#      "плашки"/"пилюли" в отчёте построены через этот класс.
#
#   2. Строгая белая шапка первой страницы: логотип + организация слева, итог-
#      статус словом справа, крупный графитовый заголовок, линия-разделитель и
#      штамп-реквизиты на светло-сером фоне (см. _build_elements). Прежняя синяя
#      full-bleed шапка (_FullBleedHeader) сохранена в файле, но НЕ используется —
#      исходная «форма №1» целиком лежит в report_form1.py.
#
#   3. Число страниц ("Всего листов: N") нужно знать ДО того, как страница
#      с этой надписью будет напечатана — а ReportLab узнаёт итоговое число
#      страниц только в самом конце. Поэтому generate_pdf() строит документ
#      ДВАЖДЫ: первый раз "вхолостую" (в память, только чтобы посчitать
#      страницы), второй раз — уже "начисто" с правильным числом.
#
#   4. KeepTogether — заголовок раздела всегда идёт на одной странице хотя
#      бы с началом своего содержимого (не остаётся "сиротой" внизу страницы),
#      а раздел "Заключение" целиком (шапка+итог+подписи+подвал) держится
#      на одной странице безусловно.
# ═══════════════════════════════════════════════════════════════════════════

import io
import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as reportlab_canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
    Flowable, KeepTogether,
)


# ─────────────────────────────────────────────────────────────────────────────
# ШРИФТЫ
# ─────────────────────────────────────────────────────────────────────────────
from app_paths import resource_path
_FONTS_DIR = resource_path("fonts")  # вшивается в бандл (reportlab грузит .ttf по пути)


def _register_fonts():
    pdfmetrics.registerFont(TTFont('DejaVuSans', os.path.join(_FONTS_DIR, 'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', os.path.join(_FONTS_DIR, 'DejaVuSans-Bold.ttf')))


# Весь отчёт использует ОДНО семейство шрифтов — DejaVu Sans (обычный +
# полужирный). Раньше значения плашек параметров рисовались засечковым
# Tinos-Bold, но по требованию — не более двух шрифтов в документе, поэтому
# всё унифицировано под DejaVu (различаем только начертанием/кеглем).
FONT = 'DejaVuSans'
FONT_BOLD = 'DejaVuSans-Bold'
FONT_VALUE = FONT_BOLD


# ─────────────────────────────────────────────────────────────────────────────
# ЦВЕТА
# ─────────────────────────────────────────────────────────────────────────────
# Градиент синей шапки первой страницы: слева тёмный, справа чуть светлее.
C_HEADER_1 = colors.HexColor('#0f3d5c')
C_HEADER_2 = colors.HexColor('#144d6c')

# Бейдж номера раздела / фон плашек параметров / линия-разделитель после
# заголовка раздела — везде один и тот же светлый голубовато-серый.
C_BADGE_BG = colors.HexColor('#eaf1f6')
C_BADGE_TEXT = colors.HexColor('#0f3d92')

C_TEXT = colors.HexColor('#111827')          # основной текст
C_MUTED = colors.HexColor('#4B5563')         # серые подписи/лейблы (темнее для Ч/Б печати)
C_LABEL = colors.HexColor('#42505F')         # мелкие капслок-подписи над значением (темнее для Ч/Б)
C_BORDER = colors.HexColor('#E5E7EB')        # тонкие рамки таблиц/плашек
C_NAVY_LABEL = colors.HexColor('#93B4F0')    # мелкие подписи на синем фоне шапки

# Цвета статусов (насыщенные) — ТЕ ЖЕ, что в detail_window._setup_seal_status()/
# _setup_resource_status(), чтобы отчёт зрительно совпадал с программой.
STATUS_HEX = {
    'Пройдено': '#2E7D32',
    'Не пройдено': '#C62828',
    'Не проводилось': '#9E9E9E',
    'Проводилось': '#2E7D32',
}
# Бледные подложки под "пилюли" статусов — тот же тон, но осветлённый.
STATUS_PALE_HEX = {
    'Пройдено': '#E6F4EA',
    'Не пройдено': '#FCEAEA',
    'Не проводилось': '#F0F0F0',
    'Проводилось': '#E6F4EA',
}
STATUS_COLORS = {k: colors.HexColor(v) for k, v in STATUS_HEX.items()}

# ── Палитра НОВОЙ (строгой) формы протокола ──────────────────────────────────
# Один сдержанный графитовый акцент для заголовка/номеров разделов/линий; цвет
# остаётся только у статусов. Отдельные константы (не C_HEADER_*/C_BADGE_*),
# чтобы не задеть отчёты по серии/линейке, которые импортируют старые цвета.
C_ACCENT = colors.HexColor('#26313B')        # графит — заголовки, номера, штамп
C_ACCENT_BG = colors.HexColor('#EEF0F2')     # нейтральный светло-серый фон плашек
C_DIVIDER = colors.HexColor('#C9CFD6')       # тонкие линии-разделители

# Глифы статуса для сводной таблицы (лаконичные, вместо цветных «карточек»).
STATUS_GLYPH = {
    'Пройдено': '✓',
    'Проводилось': '✓',
    'Не пройдено': '✕',
    'Не проводилось': '—',
}


def _status_glyph(text: str) -> str:
    return STATUS_GLYPH.get((text or '').strip(), '—')


def _status_hex(text: str) -> str:
    return STATUS_HEX.get((text or '').strip(), STATUS_HEX['Не проводилось'])


def _status_color(text: str):
    return STATUS_COLORS.get((text or '').strip(), STATUS_COLORS['Не проводилось'])


def _status_pale_color(text: str):
    return colors.HexColor(STATUS_PALE_HEX.get((text or '').strip(), STATUS_PALE_HEX['Не проводилось']))


# ─────────────────────────────────────────────────────────────────────────────
# СТИЛИ ТЕКСТА
# ─────────────────────────────────────────────────────────────────────────────
def _build_styles():
    base_font = ParagraphStyle('base_font', fontName=FONT, fontSize=9.5, leading=13, textColor=C_TEXT)
    styles = {
        # 'prose' — обычный текстовый абзац (цель испытания, техническое задание,
        # описание конструкции, анализ): красная строка + выключка по ширине.
        'prose': ParagraphStyle('prose', parent=base_font, alignment=TA_JUSTIFY,
                                 firstLineIndent=5 * mm, spaceAfter=1.5 * mm, leading=14),
        # 'plain' — короткие однострочные подписи вида "Затвор: ...", без отступа
        # и без выключки (это не абзацы, а строки-значения).
        'plain': ParagraphStyle('plain', parent=base_font),
        # Название испытания — обычным начертанием (не жирным), уменьшено (было 16),
        # чтобы не спорить с «ПРОТОКОЛ ИСПЫТАНИЯ» и логотипом.
        'title': ParagraphStyle('title', parent=base_font, fontName=FONT, fontSize=13,
                                 leading=16, textColor=C_ACCENT),
        # Надзаголовок-«eyebrow» над названием («ПРОТОКОЛ ИСПЫТАНИЯ») — увеличен и
        # разрежен, это главный титул страницы.
        'eyebrow': ParagraphStyle('eyebrow', parent=base_font, fontName=FONT_BOLD, fontSize=11.5,
                                   leading=14, textColor=C_ACCENT),
        'org': ParagraphStyle('org', parent=base_font, fontName=FONT_BOLD, fontSize=10,
                               textColor=C_ACCENT),
        'badge': ParagraphStyle('badge', parent=base_font, fontName=FONT_BOLD, fontSize=10,
                                 textColor=colors.white, alignment=TA_CENTER),
        # Штамп-реквизиты в шапке (на белом): мелкая серая подпись + тёмное значение.
        'meta_label': ParagraphStyle('meta_label', parent=base_font, fontSize=6.8, leading=9,
                                      textColor=C_LABEL),
        'meta_value': ParagraphStyle('meta_value', parent=base_font, fontName=FONT_BOLD, fontSize=9,
                                      leading=12, textColor=C_TEXT),
        # Сводная таблица результата контроля.
        'result_head': ParagraphStyle('result_head', parent=base_font, fontName=FONT_BOLD, fontSize=8.5,
                                       leading=11, textColor=colors.white, alignment=TA_LEFT),
        'result_label': ParagraphStyle('result_label', parent=base_font, fontSize=9, leading=12,
                                        textColor=C_TEXT),
        'result_status': ParagraphStyle('result_status', parent=base_font, fontName=FONT_BOLD,
                                         fontSize=9, leading=12, alignment=TA_LEFT),
        # Заголовок раздела — мягче: меньше кегль и более светлый графит, чтобы
        # не перетягивать внимание (было 12.5 / насыщенный графит).
        'h2': ParagraphStyle('h2', parent=base_font, fontName=FONT_BOLD, fontSize=11, leading=14,
                              textColor=colors.HexColor('#3D4A56')),
        # Номер раздела — графит на светлом фоне (было белый на тёмном квадрате).
        'h2_num': ParagraphStyle('h2_num', parent=base_font, fontName=FONT_BOLD, fontSize=8.5,
                                  leading=9, textColor=C_ACCENT, alignment=TA_CENTER),
        'label': ParagraphStyle('label', parent=base_font, fontSize=7, leading=9, textColor=C_LABEL),
        'value': ParagraphStyle('value', parent=base_font, fontName=FONT_VALUE, fontSize=10.5, leading=13),
        'navy_label': ParagraphStyle('navy_label', parent=base_font, fontSize=6.8, leading=9,
                                      textColor=C_NAVY_LABEL),
        'navy_value': ParagraphStyle('navy_value', parent=base_font, fontName=FONT_BOLD, fontSize=9.5,
                                      leading=12, textColor=colors.white),
        'muted': ParagraphStyle('muted', parent=base_font, fontSize=9, textColor=C_MUTED),
        'muted_italic': ParagraphStyle('muted_italic', parent=base_font, fontSize=8.5, textColor=C_MUTED,
                                        italic=True),
        'stage_title': ParagraphStyle('stage_title', parent=base_font, fontName=FONT_BOLD, fontSize=10),
        'pill': ParagraphStyle('pill', parent=base_font, fontName=FONT_BOLD, fontSize=8.5,
                                alignment=TA_CENTER),
        'cell': ParagraphStyle('cell', parent=base_font, fontSize=9, leading=11, alignment=TA_CENTER),
        'cell_left': ParagraphStyle('cell_left', parent=base_font, fontSize=9, leading=11, alignment=TA_LEFT),
        'cell_header': ParagraphStyle('cell_header', parent=base_font, fontName=FONT_BOLD, fontSize=9,
                                       leading=12, alignment=TA_CENTER, textColor=C_TEXT),
        'cell_header_left': ParagraphStyle('cell_header_left', parent=base_font, fontName=FONT_BOLD,
                                            fontSize=9, leading=12, alignment=TA_LEFT, textColor=C_TEXT),
        'photo_caption': ParagraphStyle('photo_caption', parent=base_font, fontSize=8.5,
                                         textColor=C_MUTED, alignment=TA_CENTER),
        'footer': ParagraphStyle('footer', parent=base_font, fontSize=8, textColor=C_LABEL),
    }
    return styles


# ─────────────────────────────────────────────────────────────────────────────
# RoundedTable — Table со скруглёнными углами и заливкой/рамкой
# ─────────────────────────────────────────────────────────────────────────────
class RoundedTable(Table):
    """Обычная reportlab Table, но перед отрисовкой контента рисует под собой
    скруглённый прямоугольник (заливка + при желании рамка)."""

    def __init__(self, data, radius=6, bg=None, border=None, border_width=0.75, **kwargs):
        Table.__init__(self, data, **kwargs)
        self._radius = radius
        self._bg = bg
        self._border = border
        self._border_width = border_width

    def draw(self):
        if self._bg is not None or self._border is not None:
            c = self.canv
            c.saveState()
            if self._bg is not None:
                c.setFillColor(self._bg)
            if self._border is not None:
                c.setStrokeColor(self._border)
                c.setLineWidth(self._border_width)
            c.roundRect(0, 0, self._width, self._height, self._radius,
                        fill=1 if self._bg is not None else 0,
                        stroke=1 if self._border is not None else 0)
            c.restoreState()
        Table.draw(self)


# ─────────────────────────────────────────────────────────────────────────────
# _HLine — тонкая горизонтальная линия на всю доступную ширину колонки
# ─────────────────────────────────────────────────────────────────────────────
class _HLine(Flowable):
    """Используется как разделитель после текста заголовка раздела — линия,
    вертикально отцентрированная по высоте строки заголовка."""

    def __init__(self, color, thickness=1.2, row_height=18):
        Flowable.__init__(self)
        self._color = color
        self._thickness = thickness
        self._row_height = row_height
        self._w = 0

    def wrap(self, availWidth, availHeight):
        self._w = availWidth
        return (availWidth, self._row_height)

    def draw(self):
        c = self.canv
        c.saveState()
        c.setStrokeColor(self._color)
        c.setLineWidth(self._thickness)
        c.line(0, self._row_height / 2, self._w, self._row_height / 2)
        c.restoreState()


# ─────────────────────────────────────────────────────────────────────────────
# _FullBleedHeader — синяя градиентная шапка первой страницы "во весь лист"
# ─────────────────────────────────────────────────────────────────────────────
# SimpleDocTemplate создаёт рамку (Frame) с внутренним отступом 6pt со всех
# сторон. Flowable фактически стоит на (margin + 6pt), поэтому контр-трансляцию
# фона нужно делать на эту же величину, иначе слева/сверху остаётся щель ~2мм.
_FRAME_PAD = 6

class _FullBleedHeader(Flowable):
    """Первый flowable документа. Обычный flowable рисует только внутри полей
    страницы — здесь же фон (градиентная заливка) физически выходит ЗА поля,
    до самого края бумаги и до самого верха страницы, а собственно текст/
    таблица внутри шапки остаются с нормальными отступами от края.

    Приём: при отрисовке фона холст временно контр-транслируется на величину
    левого поля документа (по X) и рисуется на topMargin выше объявленной
    высоты (по Y) — то есть фон физически перекрывает область, которая иначе
    осталась бы пустым полем страницы. Сам ReportLab это разрешает: рисование
    внутри draw() ничем не ограничено пределами объявленного бокса flowable."""

    def __init__(self, content, content_width, left_margin, top_margin, page_width, c1, c2, bottom_pad=8 * mm):
        Flowable.__init__(self)
        self._content = content
        self._content_width = content_width
        self._left_margin = left_margin
        self._top_margin = top_margin
        self._page_width = page_width
        self._c1 = c1
        self._c2 = c2
        self._bottom_pad = bottom_pad
        self._h = None

    def wrap(self, availWidth, availHeight):
        total_h = 0
        for f in self._content:
            _, h = f.wrap(self._content_width, availHeight)
            total_h += h
        self._h = total_h + self._bottom_pad
        return (availWidth, self._h)

    def _draw_gradient(self, c, x, y, w, h, steps=100):
        r1, g1, b1 = self._c1.red, self._c1.green, self._c1.blue
        r2, g2, b2 = self._c2.red, self._c2.green, self._c2.blue
        strip_w = w / steps
        for i in range(steps):
            t = i / (steps - 1)
            c.setFillColorRGB(r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)
            c.rect(x + i * strip_w, y, strip_w + 0.75, h, fill=1, stroke=0)

    def draw(self):
        c = self.canv
        c.saveState()
        # Компенсируем и поле документа, и внутренний отступ фрейма (_FRAME_PAD),
        # иначе градиент начинается на 6pt правее/ниже края листа (белая полоса).
        c.translate(-(self._left_margin + _FRAME_PAD), 0)
        full_h = self._h + self._top_margin + _FRAME_PAD
        self._draw_gradient(c, 0, 0, self._page_width, full_h)
        c.restoreState()

        y = self._h
        for f in self._content:
            _, h = f.wrap(self._content_width, self._h)
            y -= h
            f.drawOn(c, 0, y)


# ─────────────────────────────────────────────────────────────────────────────
# НУМЕРАЦИЯ СТРАНИЦ ("Лист N / M" в нижнем колонтитуле, кроме 1-й страницы)
# ─────────────────────────────────────────────────────────────────────────────
def _make_numbered_canvas(page_count_holder=None, footer_left: str = ""):
    """Возвращает класс canvas. Классический приём: итоговое число страниц
    известно только в save(), поэтому каждая страница сохраняется как снимок
    состояния canvas, а номер дорисовывается уже post-factum. Первая страница
    — особая: у нее нет колонтитула вообще (там сразу синяя шапка)."""

    class _NumberedCanvas(reportlab_canvas.Canvas):
        def __init__(self, *args, **kwargs):
            reportlab_canvas.Canvas.__init__(self, *args, **kwargs)
            self._saved_pages = []

        def showPage(self):
            self._saved_pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._saved_pages)
            if page_count_holder is not None:
                page_count_holder['total'] = total
            for state in self._saved_pages:
                self.__dict__.update(state)
                self.setFont(FONT, 8)
                self.setFillColor(C_LABEL)
                if footer_left:
                    self.drawString(14 * mm, 10 * mm, footer_left)
                if self._pageNumber > 1:
                    self.drawRightString(A4[0] - 14 * mm, 10 * mm,
                                          f"Лист {self._pageNumber} / {total}")
                reportlab_canvas.Canvas.showPage(self)
            reportlab_canvas.Canvas.save(self)

    return _NumberedCanvas


def make_page_number_canvas(page_width, y_mm: float = 8.0):
    """Переиспользуемый canvas: дорисовывает «Лист N / M» справа внизу на КАЖДОЙ
    странице. Общее число страниц (M) известно только в save(), поэтому страницы
    буферизуются, а номер проставляется post-factum. Используется отчётами по
    серии и линейке (landscape); левый текст колонтитула там рисуется отдельно
    через onPage-callback."""

    class _PageNumCanvas(reportlab_canvas.Canvas):
        def __init__(self, *args, **kwargs):
            reportlab_canvas.Canvas.__init__(self, *args, **kwargs)
            self._saved_pages = []

        def showPage(self):
            self._saved_pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._saved_pages)
            for state in self._saved_pages:
                self.__dict__.update(state)
                self.setFont(FONT, 7)
                self.setFillColor(C_LABEL)
                self.drawRightString(page_width - 14 * mm, y_mm * mm,
                                      f"Лист {self._pageNumber} / {total}")
                reportlab_canvas.Canvas.showPage(self)
            reportlab_canvas.Canvas.save(self)

    return _PageNumCanvas


# ─────────────────────────────────────────────────────────────────────────────
# ПЕРЕИСПОЛЬЗУЕМЫЕ БЛОКИ МАКЕТА
# ─────────────────────────────────────────────────────────────────────────────
def _meta_cell(styles, label: str, value: str):
    """Содержимое одной ячейки штампа-реквизитов шапки: мелкая серая подпись +
    тёмное жирное значение (на светлом фоне новой строгой формы)."""
    return [Paragraph(label.upper(), styles['meta_label']), Paragraph(value or '—', styles['meta_value'])]


def _param_box(styles, label: str, value: str, width):
    """Плашка параметра ("МЕТОД КОНТРОЛЯ / Гидравлический") — заливка C_BADGE_BG,
    без рамки; значение — шрифтом FONT_VALUE (не тяжёлый гротеск)."""
    box = Table(
        [[Paragraph(label.upper(), styles['label'])],
         [Paragraph(value or '—', styles['value'])]],
        colWidths=[width] if width else None,
    )
    box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), C_ACCENT_BG),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (0, 0), 6),
        ('BOTTOMPADDING', (0, 0), (0, 0), 2),
        ('TOPPADDING', (0, 1), (0, 1), 0),
        ('BOTTOMPADDING', (0, 1), (0, 1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    return box


def _param_grid(styles, rows: list, col_width, gap=3 * mm):
    """Сетка из _param_box: rows — список строк, каждая строка — список
    (label, value), с реальным зазором между плашками. Суммарная ширина
    строки в точности равна ширине текста раздела (col_width подобран
    вызывающим кодом) — плашки не выступают за текст."""
    elements = []
    for row in rows:
        cells, widths = [], []
        for i, (label, value) in enumerate(row):
            cells.append(_param_box(styles, label, value, width=col_width))
            widths.append(col_width)
            if i < len(row) - 1:
                cells.append('')
                widths.append(gap)
        grid = Table([cells], colWidths=widths)
        grid.setStyle(TableStyle([
            ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        elements.append(grid)
    return elements


def _status_card(styles, title: str, subtitle: str, status_text: str, width):
    """Отдельная скруглённая карточка статуса (5 штук на 1-й странице)."""
    hexcolor = _status_hex(status_text)
    # Маркер-точка — отдельной колонкой с VALIGN MIDDLE, чтобы она была
    # вертикально по центру строки статуса, а не «висела» на базовой линии;
    # размер точки уменьшен (6.5pt) относительно текста статуса (10.5pt).
    dot = Paragraph(f'<font size="6.5" color="{hexcolor}">●</font>',
                    ParagraphStyle('cs_dot', parent=styles['pill'], fontSize=6.5, alignment=TA_CENTER))
    status_para = Paragraph(f'<font color="{hexcolor}">{status_text or "—"}</font>',
                            ParagraphStyle('cs', parent=styles['pill'], fontSize=10.5, alignment=TA_LEFT))
    status_line = Table([[dot, status_para]], colWidths=[9, width - 18 - 9])
    status_line.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (0, 0), 3),
        ('RIGHTPADDING', (1, 0), (1, 0), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    content = [
        Paragraph(title, styles['stage_title']),
        Paragraph(subtitle.upper(), styles['label']),
        Spacer(1, 2),
        status_line,
    ]
    card = RoundedTable([[content]], colWidths=[width], radius=6,
                         bg=colors.white, border=C_BORDER, border_width=0.7)
    card.setStyle(TableStyle([
        ('LEFTPADDING', (0, 0), (-1, -1), 10), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    return card


def _status_card_row(styles, cards: list, page_width, per_row=3, gap=4 * mm, align_left=False):
    """Ряд ОТДЕЛЬНЫХ карточек статуса. align_left=True — ряд прижимается к
    левому краю (для неполного второго ряда), а не центрируется."""
    card_width = (page_width - gap * (per_row - 1)) / per_row
    cells, widths = [], []
    for j, (t, s, v) in enumerate(cards):
        cells.append(_status_card(styles, t, s, v, card_width))
        widths.append(card_width)
        if j < len(cards) - 1:
            cells.append('')
            widths.append(gap)
    row = Table([cells], colWidths=widths)
    row.setStyle(TableStyle([
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 4 * mm),
    ]))
    if align_left:
        row.hAlign = 'LEFT'
    return row


def _pill_width(text: str, padding=26) -> float:
    """Ширина "пилюли" статуса по фактическому тексту (pdfmetrics.stringWidth —
    чистая функция, без побочных эффектов на объектах-флоуэблах)."""
    return pdfmetrics.stringWidth(text or "—", FONT_BOLD, 8.5) + padding


def _status_pill(styles, text: str):
    """Маленькая скруглённая "пилюля" статуса: насыщенный цвет текста на
    бледной подложке того же цвета (Пройдено — зелёный/светло-зелёный,
    Не пройдено — красный/светло-красный, Не проводилось — серый/светло-серый)."""
    hexcolor = _status_hex(text)
    pill = RoundedTable(
        [[Paragraph(f'<font color="{hexcolor}">{text or "—"}</font>', styles['pill'])]],
        radius=6, bg=_status_pale_color(text),
    )
    pill.setStyle(TableStyle([
        ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    return pill


def _section_heading(styles, number: int, title: str, page_width, right_status_text=None):
    """Заголовок раздела: синий-на-голубом номер-бейдж + текст + линия-
    разделитель до правого края страницы (или до правой "пилюли" статуса,
    если задан right_status_text — например итог ресурсного испытания).

    right_status_text — именно ТЕКСТ статуса, а не готовый объект пилюли:
    ширина колонки под пилюлю считается по тексту (pdfmetrics.stringWidth),
    а сама пилюля создаётся и используется здесь один раз — предварительный
    вызов .wrap() на уже готовом объекте ломает его последующую раскладку
    внутри таблицы (см. аналогичный комментарий в _seal_stage_block)."""
    badge = RoundedTable([[Paragraph(str(number), styles['h2_num'])]],
                          colWidths=[15], rowHeights=[15], radius=3, bg=C_ACCENT_BG,
                          border=C_DIVIDER, border_width=0.6)
    badge.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    heading = Paragraph(f"<b>{title}</b>", styles['h2'])
    text_w = pdfmetrics.stringWidth(title, FONT_BOLD, 11) + 12
    line = _HLine(C_DIVIDER, thickness=0.8, row_height=15)

    row_items = [badge, heading, line]
    col_widths = [24, text_w, None]
    if right_status_text is not None:
        pill = _status_pill(styles, right_status_text)
        row_items.append(pill)
        col_widths.append(_pill_width(right_status_text))

    row = Table([row_items], colWidths=col_widths)
    row.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (-1, 0), (-1, 0), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    return [Spacer(1, 4.5 * mm), row, Spacer(1, 2 * mm)]


def _photo_grid(styles, photos: list, photo_width=72 * mm, gap=8 * mm):
    """Фото по 2 в ряд с гарантированным зазором (отдельная колонка-разделитель)."""
    elements = []
    if not photos:
        return elements
    rows = [photos[i:i + 2] for i in range(0, len(photos), 2)]
    for row in rows:
        cells, captions = [], []
        for path, caption in row:
            try:
                img = Image(path, width=photo_width, height=photo_width * 3 / 4)
            except Exception as e:
                img = Paragraph(f"Фото не загружено ({e})", styles['plain'])
            cells.append(img)
            captions.append(Paragraph(caption, styles['photo_caption']))

        if len(cells) == 1:
            col_widths = [photo_width]
        else:
            col_widths = [photo_width, gap, photo_width]
            cells.insert(1, '')
            captions.insert(1, '')

        t = Table([cells, captions], colWidths=col_widths)
        t.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, 0), 'BOTTOM'),
            ('TOPPADDING', (0, 1), (-1, 1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        elements.append(t)
        elements.append(Spacer(1, 8 * mm))
    return elements


def _simple_table(styles, header_row: list, body_rows: list, col_widths=None,
                   first_col_left=True, rounded=False):
    """Минималистичная таблица без вертикальной сетки — подчёркивание
    заголовка + тонкие горизонтальные линии между строками."""
    header_style = styles['cell_header_left'] if first_col_left else styles['cell_header']
    data = [[Paragraph(str(h), header_style if i == 0 else styles['cell_header'])
             for i, h in enumerate(header_row)]]
    for row in body_rows:
        cells = []
        for i, c in enumerate(row):
            style = styles['cell_left'] if (first_col_left and i == 0) else styles['cell']
            cells.append(Paragraph(str(c), style))
        data.append(cells)

    cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), C_ACCENT_BG),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]
    if not rounded:
        cmds.append(('LINEBELOW', (0, 0), (-1, 0), 1, C_ACCENT))
        for r in range(1, len(data)):
            cmds.append(('LINEBELOW', (0, r), (-1, r), 0.4, C_BORDER))
        t = Table(data, colWidths=col_widths, repeatRows=1)
    else:
        for r in range(1, len(data)):
            cmds.append(('LINEBELOW', (0, r), (-1, r), 0.4, C_BORDER))
        t = RoundedTable(data, colWidths=col_widths, repeatRows=1, radius=6,
                          bg=colors.white, border=C_BORDER, border_width=0.6)
    t.setStyle(TableStyle(cmds))
    return t


# ─────────────────────────────────────────────────────────────────────────────
# БЛОК "ИСПЫТАНИЯ НА ГЕРМЕТИЧНОСТЬ" — один этап (входной/промежуточный/выходной)
# ─────────────────────────────────────────────────────────────────────────────
def _seal_stage_block(styles, title: str, stage: dict, page_width):
    """Один этап — ОДНА скруглённая таблица из 2 строк:
      строка 1 (фон C_BADGE_BG): название этапа | "Среда для проведения
                                  испытания: Рниз = ..., Рвыс = ..."
      строка 2: таблица результатов замера (тоже со скруглёнными углами) +
                статус "Затвор: [пилюля]   К внешней среде: [пилюля]".
    Вся конструкция по ширине равна ширине текста раздела (page_width)."""
    if not stage['has_data']:
        row = RoundedTable(
            [[Paragraph(f"<b>{title}</b>", styles['stage_title']),
              Paragraph("не проводился", styles['muted_italic'])]],
            colWidths=[page_width * 0.5, page_width * 0.5], radius=6, bg=C_ACCENT_BG,
        )
        row.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
            ('LEFTPADDING', (0, 0), (-1, -1), 10), ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ]))
        return [row, Spacer(1, 5 * mm)]

    # Внутренняя ширина карточки = page_width минус её боковые паддинги (10+10),
    # иначе вложенные таблицы шире доступного места и вылезают за скруглённую рамку.
    inner_w = page_width - 20

    medium_style = ParagraphStyle('medium_right', parent=styles['cell_left'], alignment=TA_RIGHT)
    header_row = Table(
        [[Paragraph(f"<b>{title}</b>", styles['stage_title']),
          Paragraph(f"Среда для испытания: Р<sub>низ</sub> = {stage['medium_low']}, "
                    f"Р<sub>выс</sub> = {stage['medium_high']}", medium_style)]],
        colWidths=[inner_w * 0.32, inner_w * 0.68],
    )
    header_row.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    inner = _simple_table(
        styles, ["Подача среды", stage['pressure_low'], stage['pressure_high']],
        [[r['name'], r['low'], r['high']] for r in stage['rows']],
        [inner_w * 0.36, inner_w * 0.32, inner_w * 0.32],
        rounded=True,
    )

    # Колонки со статусом-"пилюлей" считаем строго по фактическому размеру
    # содержимого через pdfmetrics.stringWidth() — ЧИСТУЮ функцию без побочных
    # эффектов. Предварительный вызов .wrap() на самом объекте пилюли (чтобы
    # измерить его размер) ломает последующую раскладку той же пилюли внутри
    # таблицы — Table этого не любит, поэтому размер считаем по тексту заранее,
    # а сам объект пилюли создаём и используем только один раз.
    label_closure = Paragraph("Затвор:", styles['plain'])
    label_external = Paragraph("К внешней среде:", styles['plain'])
    label_closure_w = pdfmetrics.stringWidth("Затвор:", FONT, 9.5) + 4
    label_external_w = pdfmetrics.stringWidth("К внешней среде:", FONT, 9.5) + 4

    pill_closure = _status_pill(styles, stage['closure_text'])
    pill_external = _status_pill(styles, stage['external_text'])
    pill_closure_w = _pill_width(stage['closure_text'])
    pill_external_w = _pill_width(stage['external_text'])

    status_row = Table(
        [[label_closure, pill_closure, '', label_external, pill_external]],
        colWidths=[label_closure_w, pill_closure_w, 10 * mm,
                   label_external_w, pill_external_w],
    )
    status_row.hAlign = 'LEFT'
    status_row.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    outer = RoundedTable(
        [[header_row], [[inner, Spacer(1, 3 * mm), status_row]]],
        colWidths=[page_width], radius=8, bg=colors.white, border=C_BORDER, border_width=0.6,
    )
    outer.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), C_ACCENT_BG),
        ('LEFTPADDING', (0, 0), (-1, -1), 10), ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (0, 0), 8), ('BOTTOMPADDING', (0, 0), (0, 0), 8),
        ('TOPPADDING', (0, 1), (0, 1), 8), ('BOTTOMPADDING', (0, 1), (0, 1), 8),
    ]))
    return [outer, Spacer(1, 6 * mm)]


# ─────────────────────────────────────────────────────────────────────────────
# ОСНОВНАЯ ФУНКЦИЯ
# ─────────────────────────────────────────────────────────────────────────────
def generate_pdf(data: dict, output_path: str):
    """Строит PDF-протокол по словарю `data` (см. report_data.py) и сохраняет
    его в output_path. Внутри — два прохода рендера (см. заголовок файла,
    пункт 3), чтобы в шапке можно было написать точное "Всего листов: N"."""
    _register_fonts()
    styles = _build_styles()

    holder = {}
    _render(data, styles, io.BytesIO(), total_pages_text="—", page_count_holder=holder)
    total_pages = holder.get('total', 1)
    _render(data, styles, output_path, total_pages_text=str(total_pages))


def _render(data: dict, styles: dict, output, total_pages_text: str, page_count_holder=None):
    doc = SimpleDocTemplate(
        output, pagesize=A4,
        leftMargin=14 * mm, rightMargin=14 * mm,
        topMargin=7 * mm, bottomMargin=14 * mm,
    )
    page_width = A4[0] - doc.leftMargin - doc.rightMargin
    E = _build_elements(data, styles, page_width, doc.leftMargin, doc.topMargin, total_pages_text)
    h = data['header']
    footer_left = (f"Протокол № {h['protocol_num']} · DN {h['dn']}  PN {h['pn']} · "
                   f"сформирован автоматически из карты испытания")
    doc.build(E, canvasmaker=_make_numbered_canvas(page_count_holder, footer_left=footer_left))


def _logo_flowable(data: dict, size_mm: float = 10.0):
    """Логотип компании для строгой шапки. Сначала пробуем байты из data
    ('logo_bytes', ресурс :/logo.png — работает и в собранном .exe), иначе —
    файл logo.png рядом с исходником; иначе None."""
    raw = data.get('logo_bytes')
    try:
        if raw:
            return Image(io.BytesIO(raw), width=size_mm * mm, height=size_mm * mm)
    except Exception:
        pass
    try:
        disk = os.path.join(os.path.dirname(__file__), 'logo.png')
        if os.path.exists(disk):
            return Image(disk, width=size_mm * mm, height=size_mm * mm)
    except Exception:
        pass
    return None


def _result_summary_table(styles, cards: dict, page_width):
    """Строгая сводная таблица «Сводный результат контроля» (замена цветных
    карточек статуса): вид контроля → глиф + статус словом. Цвет — только у
    статуса; всё остальное графит/серое."""
    defs = [
        ("Герметичность — входной контроль", cards.get('input')),
        ("Герметичность — промежуточный контроль", cards.get('intermediate')),
        ("Герметичность — контроль после испытания", cards.get('output')),
        ("Ресурс (количество циклов)", cards.get('resource')),
        ("Функционирование — момент кручения", cards.get('functioning')),
    ]
    head = Paragraph("СВОДНЫЙ РЕЗУЛЬТАТ КОНТРОЛЯ", styles['result_head'])
    rows = [[head, '']]
    for label, status in defs:
        st = (status or 'Не проводилось').strip()
        hexc = _status_hex(st)
        glyph = _status_glyph(st)
        status_par = Paragraph(
            f'<font color="{hexc}">{glyph}&nbsp;&nbsp;{st}</font>', styles['result_status'])
        rows.append([Paragraph(label, styles['result_label']), status_par])

    label_w = page_width * 0.62
    t = Table(rows, colWidths=[label_w, page_width - label_w])
    style = [
        ('SPAN', (0, 0), (1, 0)),
        ('BACKGROUND', (0, 0), (1, 0), C_ACCENT),          # шапка таблицы — графит
        ('BOX', (0, 0), (-1, -1), 0.8, C_DIVIDER),
        ('INNERGRID', (0, 1), (-1, -1), 0.5, C_DIVIDER),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, C_ACCENT),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, 0), 5), ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        ('TOPPADDING', (0, 1), (-1, -1), 4), ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
    ]
    # Лёгкая зебра по строкам данных для читаемости.
    for i in range(1, len(rows)):
        if i % 2 == 0:
            style.append(('BACKGROUND', (0, i), (-1, i), colors.Color(0, 0, 0, alpha=0.02)))
    t.setStyle(TableStyle(style))
    return t


def _prose_flow(styles, text: str, style_key: str = 'prose'):
    """Многострочный текст из окна программы: каждый Enter (перевод строки) →
    отдельный абзац с красной строкой, пустая строка (двойной Enter) → интервал.
    Иначе reportlab схлопывает переводы строк в пробелы и текст читается сплошняком."""
    text = (text or '').strip()
    if not text:
        return [Paragraph('—', styles[style_key])]
    flows = []
    for line in text.replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        s = line.strip()
        if s:
            flows.append(Paragraph(s, styles[style_key]))
        else:
            flows.append(Spacer(1, 2 * mm))
    return flows


def _param_table(styles, pairs: list, page_width):
    """Строгая таблица «Параметры и условия» (замена карточек): пары
    «параметр → значение» по две в строке, тонкая сетка, без заливок."""
    # Раскладываем плоский список пар по 2 в строку (4 колонки: подпись|значение).
    # Непарный последний параметр (модель привода) занимает строку целиком —
    # его значение растягивается на 3 колонки (SPAN).
    rows = []
    span_cmds = []
    for i in range(0, len(pairs), 2):
        left = pairs[i]
        if i + 1 < len(pairs):
            right = pairs[i + 1]
            rows.append([
                Paragraph(left[0].upper(), styles['meta_label']),
                Paragraph(left[1] or '—', styles['meta_value']),
                Paragraph(right[0].upper(), styles['meta_label']),
                Paragraph(right[1] or '—', styles['meta_value']),
            ])
        else:
            r = len(rows)
            rows.append([
                Paragraph(left[0].upper(), styles['meta_label']),
                Paragraph(left[1] or '—', styles['meta_value']),
                '', '',
            ])
            span_cmds.append(('SPAN', (1, r), (3, r)))   # значение — на 3 колонки
    lw, vw = page_width * 0.19, page_width * 0.31
    t = Table(rows, colWidths=[lw, vw, lw, vw])
    t.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, C_DIVIDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ] + span_cmds))
    return t


def _build_elements(data: dict, styles: dict, page_width, left_margin, top_margin, total_pages_text: str) -> list:
    header = data['header']
    params = data['params']
    E = []
    sec_num = 0  # счётчик нумерованных разделов

    def add_section(title: str, first_content=None, right_status_text=None):
        """Заголовок раздела; first_content (если задан) держится с ним на
        одной странице через KeepTogether — заголовок никогда не остаётся
        "сиротой" внизу страницы, когда содержимое уходит на следующую."""
        nonlocal sec_num
        sec_num += 1
        heading_flow = _section_heading(styles, sec_num, title, page_width,
                                         right_status_text=right_status_text)
        if first_content:
            E.append(KeepTogether(heading_flow + first_content))
        else:
            E.extend(heading_flow)

    # === СТРОГАЯ БЕЛАЯ ШАПКА (1-я страница) ===
    # Слева логотип + организация; справа — итоговый статус протокола словом
    # (цвет — единственный сигнал). Ниже — крупный графитовый заголовок,
    # линия-разделитель и штамп-реквизиты на светло-сером фоне.
    status_text = (header['status'] or '—').strip()
    status_par = Paragraph(
        f'<font color="{_status_hex(status_text)}">{status_text}</font>',
        ParagraphStyle('hdr_status', parent=styles['meta_value'], fontSize=11, alignment=TA_RIGHT))

    logo = _logo_flowable(data)
    if logo is not None:
        org_block = Table([[logo, Paragraph(header['org_name'], styles['org'])]],
                          colWidths=[12 * mm, None])
        org_block.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (0, 0), 6),
            ('RIGHTPADDING', (1, 0), (1, 0), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
    else:
        org_block = Paragraph(header['org_name'], styles['org'])

    top_row = Table([[org_block, status_par]], colWidths=[page_width * 0.68, page_width * 0.32])
    top_row.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    E.append(top_row)
    E.append(Spacer(1, 3.5 * mm))
    E.append(Paragraph("ПРОТОКОЛ ИСПЫТАНИЯ", styles['eyebrow']))
    E.append(Spacer(1, 1 * mm))
    E.append(Paragraph(header['test_name'] or 'Протокол испытания', styles['title']))
    E.append(_HLine(C_ACCENT, thickness=1.2, row_height=6 * mm))

    dates_value = f"{header['date_start']} – {header['date_end']}" if header['date_start'] else "—"
    meta_row1 = [
        _meta_cell(styles, "протокол №", header['protocol_num']),
        _meta_cell(styles, "серия испытаний №", header['series_num']),
        _meta_cell(styles, "даты проведения", dates_value),
        _meta_cell(styles, "всего листов", total_pages_text),
    ]
    meta_row2 = [
        _meta_cell(styles, "типоразмер", f"DN {header['dn']}  PN {header['pn']}"),
        _meta_cell(styles, "вид испытания", header['test_type'] or '—'),
        _meta_cell(styles, "нагрев", header['heat_label']),
        _meta_cell(styles, "ресурс", header['resource_label']),
    ]
    meta_table = Table([meta_row1, meta_row2], colWidths=[page_width / 4] * 4,
                        rowHeights=[13 * mm, 11 * mm])
    meta_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, C_DIVIDER),
        ('BACKGROUND', (0, 0), (-1, -1), C_ACCENT_BG),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    E.append(meta_table)
    E.append(Spacer(1, 5 * mm))

    # === СВОДНЫЙ РЕЗУЛЬТАТ КОНТРОЛЯ (строгая таблица вместо цветных карточек) ===
    E.append(_result_summary_table(styles, data['status_cards'], page_width))
    E.append(Spacer(1, 2 * mm))

    # === 1. ЦЕЛЬ ИСПЫТАНИЯ ===
    add_section("Цель испытания", first_content=_prose_flow(styles, data['goal']))

    # === 2. ПАРАМЕТРЫ И УСЛОВИЯ (строгая таблица вместо карточек) ===
    control = params['control_type']
    model_value = control['model'] or ('(рукоятка)' if control['type'] == 'Рукоятка' else '—')
    param_pairs = [
        ("метод контроля", params['control_method']),
        ("испытательная среда", params['medium']),
        ("давление испытания", params['pressure']),
        ("нагрев", params['heat']),
        ("ресурс · кол-во циклов", params['resource_cycles']),
        ("тип управления", control['type']),
        ("методика", params['methodology']),
        ("вид испытания", params['test_type']),
        ("модель привода", model_value),
    ]
    add_section("Параметры и условия", first_content=[_param_table(styles, param_pairs, page_width)])

    # === 3. ОБЪЕКТ ИСПЫТАНИЯ (перед «Техническим заданием», чтобы таблица
    # ложилась на первый лист) ===
    if data['objects']:
        header_row = ["№", "Наименование", "Обозначение", "Код 1С"]
        body_rows = [[i + 1, name or '—', designation or '—', code or '—']
                     for i, (name, designation, code) in enumerate(data['objects'])]
        # Наименование уже, «Обозначение» и «Код 1С» шире (было 0.5/0.32/0.1).
        col_widths = [page_width * 0.07, page_width * 0.33, page_width * 0.37, page_width * 0.23]
        add_section("Объект испытания",
                    first_content=[_simple_table(styles, header_row, body_rows, col_widths)])

    # === 4. ТЕХНИЧЕСКОЕ ЗАДАНИЕ (переносы/абзацы из окна сохраняются) ===
    add_section("Техническое задание", first_content=_prose_flow(styles, params['tech_task']))

    # === 5. КОНСТРУКТИВНЫЕ ОСОБЕННОСТИ ===
    construction = data['construction']
    if construction['text'] or construction['photos']:
        first = _prose_flow(styles, construction['text']) if construction['text'] else []
        add_section("Конструктивные особенности", first_content=first or None)
        if construction['text']:
            E.append(Spacer(1, 3 * mm))
        E.extend(_photo_grid(styles, construction['photos']))

    # === 6. СХЕМЫ НАГРУЖЕНИЯ (статическая легенда, без кодов ЛП/ЛР/ПП/ПР) ===
    scheme_legend = [
        "Левый прямой — подача в левый патрубок, контроль из корпуса",
        "Левый реверс — подача правый патрубок + корпус, контроль слева",
        "Правый прямой — подача в правый патрубок, контроль из корпуса",
        "Правый реверс — подача левый патрубок + корпус, контроль справа",
    ]
    legend_cells = [Paragraph(text, ParagraphStyle('legend', parent=styles['plain'], fontSize=8.5, leading=11))
                     for text in scheme_legend]
    legend_table = Table([[legend_cells[0], legend_cells[1]], [legend_cells[2], legend_cells[3]]],
                          colWidths=[page_width / 2] * 2)
    legend_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, C_BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, C_BORDER),
        ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    add_section("Схемы нагружения", first_content=[legend_table])

    # === 7. ИСПЫТАНИЯ НА ГЕРМЕТИЧНОСТЬ (3 этапа) ===
    criterion = Paragraph(
        "Критерий: отсутствие видимой пузырьковой утечки на всём времени замера "
        "(не менее 180 с); перед замером — выдержка на давлении испытания не менее 300 с.",
        styles['muted_italic'])
    add_section("Испытания на герметичность", first_content=[criterion])
    seal = data['seal_tests']
    # KeepTogether — этап целиком на одной странице: при разрыве RoundedTable
    # теряет фон/рамку (split пересоздаёт фрагменты без bg/border), и обводка
    # карточки пропадает. Держим весь блок вместе, чтобы этого не случалось.
    E.append(KeepTogether(_seal_stage_block(styles, "Входной контроль", seal['input'], page_width)))
    E.append(KeepTogether(_seal_stage_block(styles, "Промежуточный контроль", seal['intermediate'], page_width)))
    E.append(KeepTogether(_seal_stage_block(styles, "Выходной контроль", seal['output'], page_width)))

    # === 8. РЕСУРСНОЕ ИСПЫТАНИЕ (статус — в правом углу строки заголовка) ===
    resource = data['resource_test']
    resource_status_text = resource['summary'] if resource['has_data'] else None
    if resource['has_data']:
        header_row = ["Параметр"] + [r['name'] for r in resource['rows']]
        row_diff = ["Перепад давления"] + [r['diff_pressure'] for r in resource['rows']]
        row_cyc = ["Количество циклов"] + [r['cycles'] for r in resource['rows']]
        n = len(resource['rows'])  # число направлений (сейчас 5: 4 обычных + одновременное)
        col0 = page_width * 0.17
        col_widths = [col0] + [(page_width - col0) / n] * n
        table = _simple_table(styles, header_row, [row_diff, row_cyc], col_widths)
        footer_line = Paragraph(
            f"Узел отказа: {resource['failure_node']}"
            f"&nbsp;&nbsp;&nbsp;&nbsp;Цикл отказа: {resource['failure_cycle']}",
            styles['plain'])
        first = [table, Spacer(1, 2 * mm), footer_line]
    else:
        first = [Paragraph("не проводилось", styles['muted_italic'])]
    add_section("Ресурсное испытание", first_content=first, right_status_text=resource_status_text)

    # === 9. ИСПЫТАНИЕ НА ФУНКЦИОНИРОВАНИЕ (момент кручения) ===
    functioning = data['functioning']
    if functioning['enabled'] and functioning['rows']:
        header_row = ["Подача среды", "Перепад давления, МПа", "Расчётный крутящий момент, Н·м",
                       "Факт. момент, входной контроль, Н·м", "Факт. момент, после испытания, Н·м"]
        body_rows = [[r['feed'], r['diff_pressure'], r['calc_moment'], r['actual_input'], r['actual_output']]
                     for r in functioning['rows']]
        col0 = page_width * 0.2
        col_widths = [col0] + [(page_width - col0) / 4] * 4
        first = [_simple_table(styles, header_row, body_rows, col_widths)]
    else:
        first = [Paragraph("не проводилось", styles['muted_italic'])]
    add_section("Испытание на функционирование", first_content=first)
    E.append(Spacer(1, 2 * mm))
    E.append(Paragraph(f"Тип управления: {_drive_summary_text(control)}", styles['plain']))

    # === 10. АНАЛИЗ · РАЗБОРКА И ДЕФЕКТАЦИЯ ===
    analysis = data['analysis']
    first = _prose_flow(styles, analysis['text']) if analysis['text'] else None
    add_section("Анализ · разборка и дефектация", first_content=first)
    if analysis['text']:
        E.append(Spacer(1, 2 * mm))
    if analysis['defects']:
        header_row = ["Узел дефекта", "Категория дефекта"]
        body_rows = [[d['node'], d['category']] for d in analysis['defects']]
        E.append(_simple_table(styles, header_row, body_rows, [page_width * 0.5, page_width * 0.5]))
        E.append(Spacer(1, 3 * mm))
    E.extend(_photo_grid(styles, analysis['photos']))

    # === 11. ЗАКЛЮЧЕНИЕ — целиком на одной странице (KeepTogether), не через
    # add_section(), т.к. держать нужно ВЕСЬ блок целиком, а не только начало ===
    conclusion = data['conclusion']
    sec_num += 1
    conclusion_heading = _section_heading(styles, sec_num, "Заключение", page_width)

    is_failed = 'не пройден' in (conclusion['text'] or '').lower()
    itog_table = RoundedTable([[_prose_flow(styles, conclusion['text'])]],
                               colWidths=[page_width], radius=4,
                               bg=colors.white, border=C_BORDER, border_width=0.6)
    itog_table.setStyle(TableStyle([
        ('LINEBEFORE', (0, 0), (0, 0), 3, STATUS_COLORS['Не пройдено'] if is_failed else C_ACCENT),
        ('LEFTPADDING', (0, 0), (-1, -1), 10), ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))

    # Подписанты приходят готовыми из report_data (роль/ФИО/должность/факсимиле/дата).
    sign_block = _signature_block(page_width, conclusion.get('signers') or [])

    # Реквизиты протокола («Протокол № … · DN … · сформирован автоматически …»)
    # теперь рисуются в нижнем колонтитуле каждой страницы (_make_numbered_canvas),
    # а не отдельной строкой в конце заключения.
    conclusion_block = conclusion_heading + [
        itog_table, Spacer(1, 6 * mm),
    ] + sign_block
    E.append(KeepTogether(conclusion_block))

    return E


def _facsimile_image(fax_bytes, max_w, max_h):
    """reportlab Image из PNG-байтов факсимиле, вписанный в max_w×max_h (мм уже
    переданы в пунктах). None — если байтов нет или картинка не читается."""
    if not fax_bytes:
        return None
    try:
        img = Image(io.BytesIO(fax_bytes))
        iw, ih = img.imageWidth, img.imageHeight
        if not iw or not ih:
            return None
        scale = min(max_w / iw, max_h / ih)
        img.drawWidth = iw * scale
        img.drawHeight = ih * scale
        return img
    except Exception:
        return None


def _signature_block(page_width, signers: list) -> list:
    """Блок подписей. Каждый подписант — dict: role/fio/position/date/facsimile.
    Строка из 4 полей: должность · ФИО · подпись(факсимиле) · дата — заполнены
    данными; под каждым полем линия и пояснение. Стили строит сам (не зависит от
    конкретного отчёта), поэтому переиспользуется протоколом/серией/линейкой.
    Весь блок держится вместе (KeepTogether в вызывающем коде)."""
    cap_st = ParagraphStyle('sign_cap', fontName=FONT, fontSize=7.5,
                            textColor=C_MUTED, alignment=TA_CENTER)
    role_st = ParagraphStyle('sign_role', fontName=FONT_BOLD, fontSize=9, textColor=C_TEXT)
    val_st = ParagraphStyle('sign_val', fontName=FONT, fontSize=9,
                            textColor=C_TEXT, alignment=TA_CENTER)

    # доли ширины: [поле, зазор, поле, зазор, поле, зазор, поле]
    fracs = [0.32, 0.03, 0.24, 0.03, 0.22, 0.03, 0.13]
    widths = [page_width * f for f in fracs]
    field_cols = [0, 2, 4, 6]
    captions = ["(должность)", "(ФИО)", "(подпись)", "(дата)"]
    row_h = 11 * mm   # высота строки-поля (хватает под факсимиле)

    out = []
    for s in signers:
        vals = [''] * 7
        vals[0] = Paragraph(s.get('position') or '', val_st)
        vals[2] = Paragraph(s.get('fio') or '', val_st)
        fax = _facsimile_image(s.get('facsimile'), widths[4] * 0.95, row_h * 0.85)
        if fax is not None:
            vals[4] = fax
        vals[6] = Paragraph(s.get('date') or '', val_st)

        cap_cells = [''] * 7
        for ci, cap_text in zip(field_cols, captions):
            cap_cells[ci] = Paragraph(cap_text, cap_st)

        t = Table([vals, cap_cells], colWidths=widths, rowHeights=[row_h, None])
        cmds = [
            ('VALIGN', (0, 0), (-1, 0), 'BOTTOM'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, 0), 0), ('BOTTOMPADDING', (0, 0), (-1, 0), 1),
            ('TOPPADDING', (0, 1), (-1, 1), 1), ('BOTTOMPADDING', (0, 1), (-1, 1), 0),
        ]
        for ci in field_cols:
            cmds.append(('LINEBELOW', (ci, 0), (ci, 0), 0.8, C_TEXT))
        t.setStyle(TableStyle(cmds))

        out.append(Paragraph(s.get('role') or '', role_st))
        out.append(Spacer(1, 1.5 * mm))
        out.append(t)
        out.append(Spacer(1, 4 * mm))
    return out


def _drive_summary_text(control: dict) -> str:
    """Текстовая сводка по типу управления/привода для подписи под таблицей
    "Испытание на функционирование".

    Рукоятка — доп. параметры не нужны. Редуктор — важны усилие И время
    открытия/закрытия. Электро-/пневмопривод — только время (усилие не
    измеряется приводом)."""
    t = control.get('type', '—')
    model = control.get('model', '').strip()
    model_part = model if model else ('(рукоятка)' if t == 'Рукоятка' else '—')

    if t == 'Рукоятка':
        return f"{t} — дополнительные параметры привода не требуются."

    parts = []
    if t == 'Редуктор':
        if control.get('force_move'):
            parts.append(f"усилие открытия {control['force_move']}")
        if control.get('force_break'):
            parts.append(f"усилие страгивания {control['force_break']}")
    if control.get('open_time'):
        parts.append(f"время открытия {control['open_time']}")
    if control.get('close_time'):
        parts.append(f"время закрытия {control['close_time']}")

    extra = "; ".join(parts) if parts else "дополнительные параметры не указаны"
    return f"{t} — модель: {model_part}; {extra}."
