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
import io

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether,
)

# Переиспользуем шрифты/цвета/скруглённую таблицу из основного отчёта.
from report import (
    _register_fonts, FONT, FONT_BOLD, RoundedTable, make_page_number_canvas,
    _signature_block,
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
    """Ячейка «Статус»: для каждого контроля наименование и статус — на РАЗНЫХ
    строках (наименование сверху приглушённо, статус снизу цветной жирный).
    Раньше было в одну строку «Подпись — статус», из-за чего в узкой колонке
    рвалось «не / пройден». Пустой статус или «—» → «не проводился»."""
    lbl_st = st.setdefault(
        "st_ctrl_lbl",
        ParagraphStyle("s_ctrl_lbl", parent=st["td"], fontSize=7, leading=8.5,
                       textColor=C_MUTED))
    val_st = st.setdefault(
        "st_ctrl_val",
        ParagraphStyle("s_ctrl_val", parent=st["td"], fontName=FONT_BOLD,
                       leading=9, spaceAfter=4))
    out = []
    for label, value in items:
        v = (value or "").strip()
        if v in ("", "—", "-"):
            v = "не проводился"
        hexc = _substatus_hex(v)
        out.append(Paragraph(label, lbl_st))
        out.append(Paragraph(f'<font color="{hexc}">{v}</font>', val_st))
    return out


def _cycles_cell(st, pairs: list):
    """Ячейка «Количество пройденных циклов»: направление и значение — на РАЗНЫХ
    строках (то же выравнивание, что в «Статусе»): подпись сверху приглушённо,
    значение снизу жирным."""
    lbl_st = st.setdefault(
        "st_ctrl_lbl",
        ParagraphStyle("s_ctrl_lbl", parent=st["td"], fontSize=7, leading=8.5,
                       textColor=C_MUTED))
    val_st = st.setdefault(
        "st_ctrl_val",
        ParagraphStyle("s_ctrl_val", parent=st["td"], fontName=FONT_BOLD,
                       leading=9, spaceAfter=4))
    out = []
    for label, value in pairs:
        out.append(Paragraph(label, lbl_st))
        out.append(Paragraph(str(value), val_st))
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
# Графы СТРОКИ-ДАННЫХ (7 шт). №/основание/период вынесены в узкую строку-шапку
# над каждым испытанием, поэтому отдельных колонок под них больше нет.
_HEADERS = [
    "Этап", "Параметры испытания",
    "Изменение конструкции\nотн. пред. этапа", "Статус",
    "Количество\nпройденных циклов", "Анализ и дефектация", "Заключение",
]
# Доли ширины под каждую графу строки-данных (в сумме = 1.0). Освободившуюся от
# №/основания/периода ширину (+ сужение «Статуса») отдали «Изменению
# конструкции» и «Анализу и дефектации».
_FRACS = [0.05, 0.10, 0.24, 0.10, 0.10, 0.26, 0.15]
_NCOLS = len(_HEADERS)


def _meta_strip(st, r: dict):
    """Узкая строка-шапка испытания на всю ширину: № испытания, основание,
    период — одной аккуратной строкой (раньше это были три узкие колонки)."""
    strip_st = st.setdefault(
        "st_meta",
        ParagraphStyle("s_meta", parent=st["base"], fontSize=7.5, leading=10,
                       alignment=TA_LEFT, textColor=C_TEXT))
    sep = '<font color="%s">&nbsp;&nbsp;·&nbsp;&nbsp;</font>' % _MUTED_HEX
    segs = [f'<b><font color="{_HEADER_HEX}">Испытание&nbsp;№&nbsp;{r["number"]}</font></b>']
    basis = (r.get("basis") or "").strip()
    if basis:
        segs.append(f'<font color="{_MUTED_HEX}">Основание:</font> {basis}')
    period = (r.get("period") or "").strip()
    if period:
        segs.append(f'<font color="{_MUTED_HEX}">Период:</font> {period}')
    return Paragraph(sep.join(segs), strip_st)


def _chronology_table(st, rows: list, page_width):
    col_widths = [page_width * f for f in _FRACS]
    stage_st = st.setdefault(
        "st_stage",
        ParagraphStyle("s_stage_big", parent=st["base"], fontName=FONT_BOLD,
                       fontSize=13, leading=15, alignment=TA_CENTER,
                       textColor=C_HEADER_1))

    header = [Paragraph(h.replace("\n", "<br/>"), st["th"]) for h in _HEADERS]
    data = [header]
    spans = []              # SPAN-команды (заполняем по мере добавления строк)
    stripe_rows = []        # строки-данные для зебры
    for r in rows:
        meta_i = len(data)          # индекс строки-шапки
        data_i = meta_i + 1         # индекс строки-данных
        # Строка-шапка: col0 — «Этап» (объединяется вниз), cols 1..N-1 — полоса.
        meta_row = [Paragraph(str(r["stage"]), stage_st), _meta_strip(st, r)]
        meta_row += [""] * (_NCOLS - 2)
        data.append(meta_row)
        # Строка-данных: col0 пуст (перекрыт вертикальным SPAN «Этапа»).
        data.append([
            "",
            _lines_cell(st, r["params"]),
            Paragraph(r["construction"], st["td"]),
            _status_cell(st, r["status"]),
            _cycles_cell(st, r["cycles_passed"]),
            Paragraph(r["analysis"], st["td"]),
            _conclusion_cell(st, r["conclusion_status"], r["conclusion_text"]),
        ])
        # «Этап» — вертикальный SPAN на 2 строки (заодно склеивает их: reportlab
        # не разорвёт спан между листами, шапка не осиротеет от своих данных).
        spans.append(("SPAN", (0, meta_i), (0, data_i)))
        # Полоса-шапка — горизонтальный SPAN по остальным колонкам.
        spans.append(("SPAN", (1, meta_i), (_NCOLS - 1, meta_i)))
        stripe_rows.append((meta_i, data_i))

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
    cmds += spans
    # «Этап» по центру обеих строк.
    for meta_i, data_i in stripe_rows:
        cmds.append(("VALIGN", (0, meta_i), (0, data_i), "MIDDLE"))
    # Строки-шапки — тонированный фон (как под-заголовки испытаний).
    for meta_i, _ in stripe_rows:
        cmds.append(("BACKGROUND", (1, meta_i), (_NCOLS - 1, meta_i),
                     colors.Color(0, 0, 0, alpha=0.045)))
        cmds.append(("TOPPADDING", (1, meta_i), (_NCOLS - 1, meta_i), 3))
        cmds.append(("BOTTOMPADDING", (1, meta_i), (_NCOLS - 1, meta_i), 3))
    # Лёгкая зебра по строкам-данным каждого 2-го испытания.
    for k, (_, data_i) in enumerate(stripe_rows):
        if k % 2 == 1:
            cmds.append(("BACKGROUND", (1, data_i), (-1, data_i),
                         colors.Color(0, 0, 0, alpha=0.02)))
    t.setStyle(TableStyle(cmds))
    # Если одно испытание даёт очень высокую строку (длинные тексты в графах),
    # разрешаем переносить её содержимое на следующий лист — иначе reportlab
    # падает «too large on page». splitByRow — между строк, splitInRow — внутри
    # строки (reportlab ≥ 4).
    t.splitByRow = 1
    t.splitInRow = 1
    return t


# ─────────────────────────────────────────────────────────────────────────────
# КОЛОНТИТУЛ
# ─────────────────────────────────────────────────────────────────────────────
def _make_footer(data: dict):
    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(FONT, 7)
        canvas.setFillColor(C_LABEL)
        canvas.drawString(14 * mm, 8 * mm,
                          f"Серия испытаний № {data['series_number']} · "
                          f"{data['product']} · сформировано автоматически из карты испытаний")
        # Номер страницы «Лист N / M» рисует make_page_number_canvas (итог известен
        # только в конце), здесь — только левый текст колонтитула.
        canvas.restoreState()

    return _footer


# ─────────────────────────────────────────────────────────────────────────────
# ТОЧКА ВХОДА
# ─────────────────────────────────────────────────────────────────────────────
def _logo_flowable(data: dict, size_mm: float = 8.0):
    """Image с логотипом из data['logo_bytes'] (или None, если байтов нет)."""
    raw = data.get("logo_bytes")
    if not raw:
        return None
    try:
        return Image(io.BytesIO(raw), width=size_mm * mm, height=size_mm * mm)
    except Exception:
        return None


def _org_line(st, data: dict):
    """Строка организации с логотипом слева (если логотип передан)."""
    org_par = Paragraph(data["org_name"], st["org"])
    logo = _logo_flowable(data)
    if logo is None:
        return org_par
    t = Table([[logo, org_par]], colWidths=[9 * mm, None])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 4), ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def _characteristic(st, text: str):
    """Блок «Характеристика серии» (зачем начата) — плашка с левой цветной полосой."""
    if text:
        cstyle = ParagraphStyle("s_char", parent=st["base"], fontSize=8, leading=11,
                                alignment=TA_LEFT, textColor=C_TEXT)
        cstyle.alignment = 4  # TA_JUSTIFY — по ширине
        body = Paragraph(text, cstyle)
    else:
        cstyle = ParagraphStyle("s_char_empty", parent=st["base"], fontSize=8, leading=11,
                                textColor=C_LABEL)
        body = Paragraph("<i>Характеристика серии не заполнена</i>", cstyle)
    label = Paragraph(
        f'<font color="{_HEADER_HEX}"><b>ХАРАКТЕРИСТИКА СЕРИИ</b></font>',
        ParagraphStyle("s_char_lbl", parent=st["base"], fontSize=6.5, leading=8))
    t = Table([[label], [body]], colWidths=[None])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_BADGE_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 2, C_HEADER_1),
        ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (0, 0), 5), ("BOTTOMPADDING", (0, 0), (0, 0), 1),
        ("TOPPADDING", (0, 1), (0, 1), 0), ("BOTTOMPADDING", (0, 1), (0, 1), 6),
    ]))
    t.splitByRow = 1
    t.splitInRow = 1
    return t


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
        _org_line(st, data),
        Spacer(1, 2 * mm),
        Paragraph(
            f'Отчёт по результатам испытаний крана шарового '
            f'<font color="{_HEADER_HEX}">DN {data["dn"]} PN {data["pn"]}</font>',
            st["title"]),
        Spacer(1, 1 * mm),
        Paragraph("Хронология событий серии испытаний — история доводки изделия", st["subtitle"]),
        Spacer(1, 4 * mm),
        _summary_block(st, data, page_width),
        Spacer(1, 4 * mm),
        _characteristic(st, data.get("characteristic", "")),
        Spacer(1, 5 * mm),
        Paragraph("ХРОНОЛОГИЯ СОБЫТИЙ СЕРИИ", st["eyebrow"]),
        Spacer(1, 2 * mm),
        _chronology_table(st, data["rows"], page_width),
    ]

    # Подписи (Подготовил / Утвердил) — обе держатся вместе (KeepTogether),
    # чтобы не разрывались между листами (переносятся на следующий лист парой).
    signers = data.get("signers") or []
    if signers:
        E.append(Spacer(1, 8 * mm))
        E.append(KeepTogether(_signature_block(page_width, signers)))

    footer = _make_footer(data)
    doc.build(E, onFirstPage=footer, onLaterPages=footer,
              canvasmaker=make_page_number_canvas(landscape(A4)[0]))
