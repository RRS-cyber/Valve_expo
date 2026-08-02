# ═══════════════════════════════════════════════════════════════════════════
# series_report.py
#
# Рисует PDF «Отчёт по результатам испытаний крана шарового DN PN» —
# хронологию событий одной серии испытаний. Альбомная раскладка A4: таблица
# на 10 граф раскладывается на всю ширину листа.
#
# Данные приходят готовым словарём из series_report_data.collect_series() —
# этот файл про БД и Qt ничего не знает, только верстает.
#
# Стиль (шрифты, цвета, скруглённые плашки) наследуется от report.py, чтобы
# отчёт по серии зрительно совпадал с протоколом отдельного испытания.
# ═══════════════════════════════════════════════════════════════════════════

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
)

# Переиспользуем шрифты/цвета/скруглённую таблицу из основного отчёта.
from report import (
    _register_fonts, FONT, FONT_BOLD, RoundedTable,
    C_TEXT, C_MUTED, C_LABEL, C_BORDER, C_BADGE_BG, C_BADGE_TEXT,
    C_HEADER_1,
)

# Hex-строки (для inline <font color="#..."> внутри Paragraph).
_MUTED_HEX = "#" + C_MUTED.hexval()[2:]
_HEADER_HEX = "#" + C_HEADER_1.hexval()[2:]


# ─────────────────────────────────────────────────────────────────────────────
# ЦВЕТА СТАТУСОВ
# ─────────────────────────────────────────────────────────────────────────────
# Итоговый статус испытания (те же слова, что STATUS_PALETTE карты испытаний),
# приглушённые под печать.
SERIES_STATUS_HEX = {
    "Запланировано":  "#3A62B8",
    "В работе":       "#B87400",
    "Пройдено":       "#2E7D32",
    "Не пройдено":    "#C62828",
    "Приостановлено": "#7B4C93",
    "Отменено":       "#6B6B6B",
}
_DEFAULT_STATUS_HEX = "#4B5563"


def _conclusion_hex(status: str) -> str:
    return SERIES_STATUS_HEX.get((status or "").strip(), _DEFAULT_STATUS_HEX)


def _substatus_hex(text: str) -> str:
    """Цвет для под-статуса контроля («пройден»/«не пройден»/«—» или полного
    слова статуса ресурса)."""
    t = (text or "").strip().lower()
    if "не пройд" in t or "не соответ" in t:
        return "#C62828"
    if "пройд" in t or "соответ" in t:
        return "#2E7D32"
    if "работ" in t or "заплан" in t:
        return "#B87400"
    return "#8A929B"


# ─────────────────────────────────────────────────────────────────────────────
# СТИЛИ
# ─────────────────────────────────────────────────────────────────────────────
def _styles():
    base = ParagraphStyle("s_base", fontName=FONT, fontSize=7.5, leading=9.5, textColor=C_TEXT)
    return {
        "base": base,
        "org": ParagraphStyle("s_org", parent=base, fontSize=8.5, textColor=C_MUTED,
                               letterSpacing=0.3),
        "title": ParagraphStyle("s_title", parent=base, fontName=FONT_BOLD, fontSize=15,
                                 leading=18, textColor=C_HEADER_1),
        "subtitle": ParagraphStyle("s_subtitle", parent=base, fontSize=8.5, textColor=C_MUTED),
        "eyebrow": ParagraphStyle("s_eyebrow", parent=base, fontName=FONT_BOLD, fontSize=8,
                                  textColor=C_BADGE_TEXT),
        "sum_k": ParagraphStyle("s_sum_k", parent=base, fontSize=6.5, leading=8, textColor=C_LABEL),
        "sum_v": ParagraphStyle("s_sum_v", parent=base, fontName=FONT_BOLD, fontSize=8.5, leading=10.5),
        "sum_v_accent": ParagraphStyle("s_sum_va", parent=base, fontName=FONT_BOLD, fontSize=8.5,
                                       leading=10.5, textColor=C_HEADER_1),
        "th": ParagraphStyle("s_th", parent=base, fontName=FONT_BOLD, fontSize=7.5, leading=9,
                             alignment=TA_CENTER, textColor=C_TEXT),
        "td": ParagraphStyle("s_td", parent=base, fontSize=7.3, leading=9),
        "td_c": ParagraphStyle("s_td_c", parent=base, fontSize=7.5, leading=9, alignment=TA_CENTER),
        "td_num": ParagraphStyle("s_td_num", parent=base, fontName=FONT_BOLD, fontSize=8,
                                 alignment=TA_CENTER, leading=10),
        "td_muted": ParagraphStyle("s_td_muted", parent=base, fontSize=7, leading=9, textColor=C_MUTED),
        "footer": ParagraphStyle("s_footer", parent=base, fontSize=7, textColor=C_LABEL),
    }


# ─────────────────────────────────────────────────────────────────────────────
# ЯЧЕЙКИ СЛОЖНОГО СОДЕРЖИМОГО
# ─────────────────────────────────────────────────────────────────────────────
def _lines_cell(st, lines: list):
    """Ячейка-список: каждый элемент — с новой строки (для «Параметры
    испытания»). lines — список строк."""
    return [Paragraph(str(x), st["td"]) for x in lines] or [Paragraph("—", st["td"])]


def _status_cell(st, items: list):
    """Ячейка «Статус»: строки «Подпись — <цветной статус>»."""
    out = []
    for label, value in items:
        hexc = _substatus_hex(value)
        out.append(Paragraph(
            f'<font color="{_MUTED_HEX}">{label} — </font>'
            f'<font color="{hexc}"><b>{value}</b></font>',
            st["td"]))
    return out


def _cycles_cell(st, pairs: list):
    """Ячейка «Количество пройденных циклов»: направление — значение."""
    out = []
    for label, value in pairs:
        out.append(Paragraph(
            f'<font color="{_MUTED_HEX}">{label}: </font>'
            f'<b>{value}</b>', st["td"]))
    return out


def _conclusion_cell(st, status: str, text: str):
    """Ячейка «Заключение»: цветной статус + текст."""
    hexc = _conclusion_hex(status)
    return [
        Paragraph(f'<font color="{hexc}"><b>{status}</b></font>', st["td"]),
        Paragraph(text, st["td_muted"]),
    ]


# ─────────────────────────────────────────────────────────────────────────────
# СВОДКА СЕРИИ
# ─────────────────────────────────────────────────────────────────────────────
def _summary_block(st, data: dict, page_width):
    def cell(k, v, accent=False):
        return [Paragraph(k.upper(), st["sum_k"]),
                Paragraph(v or "—", st["sum_v_accent"] if accent else st["sum_v"])]

    row1 = [
        cell("Серия испытаний №", data["series_number"], accent=True),
        cell("Изделие", data["product"]),
        cell("Испытаний в серии", str(data["count"])),
        cell("Период проведения", data["period"]),
    ]
    row2 = [
        cell("Итераций доработки", str(data["iterations"])),
        cell("Из них неуспешных", str(data["failed_count"])),
        cell("Итог серии", data["verdict"], accent=True),
        [Paragraph("", st["sum_k"])],
    ]
    # «Итог серии» занимает 2 колонки — объединяем ячейки (SPAN).
    t = Table([row1, row2], colWidths=[page_width / 4] * 4)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, C_BORDER),
        ("SPAN", (2, 1), (3, 1)),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("BACKGROUND", (0, 0), (0, 0), C_BADGE_BG),
        ("BACKGROUND", (2, 1), (3, 1), C_BADGE_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


# ─────────────────────────────────────────────────────────────────────────────
# ОСНОВНАЯ ТАБЛИЦА-ХРОНОЛОГИЯ
# ─────────────────────────────────────────────────────────────────────────────
_HEADERS = [
    "Этап", "№ испытания", "Основание", "Период", "Параметры испытания",
    "Изменение конструкции\nотн. пред. этапа", "Статус",
    "Количество\nпройденных циклов", "Анализ и дефектация", "Заключение",
]
# Доли ширины страницы под каждую графу (в сумме = 1.0).
_FRACS = [0.035, 0.058, 0.062, 0.085, 0.10, 0.135, 0.135, 0.10, 0.14, 0.15]


def _chronology_table(st, rows: list, page_width):
    col_widths = [page_width * f for f in _FRACS]

    header = [Paragraph(h.replace("\n", "<br/>"), st["th"]) for h in _HEADERS]
    data = [header]
    for r in rows:
        data.append([
            Paragraph(str(r["stage"]), st["td_num"]),
            Paragraph(f'<b>{r["number"]}</b>', st["td_c"]),
            Paragraph(r["basis"], st["td_muted"]),
            Paragraph(r["period"], st["td_c"]),
            _lines_cell(st, r["params"]),
            Paragraph(r["construction"], st["td"]),
            _status_cell(st, r["status"]),
            _cycles_cell(st, r["cycles_passed"]),
            Paragraph(r["analysis"], st["td"]),
            _conclusion_cell(st, r["conclusion_status"], r["conclusion_text"]),
        ])

    t = Table(data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), C_BADGE_BG),
        ("LINEBELOW", (0, 0), (-1, 0), 1, C_BADGE_TEXT),
        ("GRID", (0, 0), (-1, -1), 0.4, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    # Лёгкая зебра для читаемости длинной таблицы.
    for i in range(1, len(data)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), colors.Color(0, 0, 0, alpha=0.02)))
    t.setStyle(TableStyle(cmds))
    return t


# ─────────────────────────────────────────────────────────────────────────────
# КОЛОНТИТУЛ
# ─────────────────────────────────────────────────────────────────────────────
def _make_footer(data: dict):
    page_w, _ = landscape(A4)

    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(FONT, 7)
        canvas.setFillColor(C_LABEL)
        canvas.drawString(14 * mm, 8 * mm,
                          f"Серия испытаний № {data['series_number']} · "
                          f"{data['product']} · сформировано автоматически из карты испытаний")
        canvas.drawRightString(page_w - 14 * mm, 8 * mm, f"Лист {doc.page}")
        canvas.restoreState()

    return _footer


# ─────────────────────────────────────────────────────────────────────────────
# ТОЧКА ВХОДА
# ─────────────────────────────────────────────────────────────────────────────
def generate_series_pdf(data: dict, output_path: str):
    """Строит альбомный PDF-отчёт по серии и сохраняет его в output_path."""
    _register_fonts()
    st = _styles()

    doc = SimpleDocTemplate(
        output_path, pagesize=landscape(A4),
        leftMargin=14 * mm, rightMargin=14 * mm,
        topMargin=12 * mm, bottomMargin=14 * mm,
        title=f"Отчёт по серии испытаний № {data['series_number']}",
    )
    page_width = landscape(A4)[0] - doc.leftMargin - doc.rightMargin

    E = [
        Paragraph(data["org_name"], st["org"]),
        Spacer(1, 2 * mm),
        Paragraph(
            f'Отчёт по результатам испытаний крана шарового '
            f'<font color="{_HEADER_HEX}">DN {data["dn"]} PN {data["pn"]}</font>',
            st["title"]),
        Spacer(1, 1 * mm),
        Paragraph("Хронология событий серии испытаний — история доводки изделия", st["subtitle"]),
        Spacer(1, 4 * mm),
        _summary_block(st, data, page_width),
        Spacer(1, 5 * mm),
        Paragraph("ХРОНОЛОГИЯ СОБЫТИЙ СЕРИИ", st["eyebrow"]),
        Spacer(1, 2 * mm),
        _chronology_table(st, data["rows"], page_width),
    ]

    footer = _make_footer(data)
    doc.build(E, onFirstPage=footer, onLaterPages=footer)
