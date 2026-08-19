# ═══════════════════════════════════════════════════════════════════════════
# line_report.py
#
# Рисует PDF «Отчёт по линейке испытаний» — объединение серий одного изделия.
# Альбомный A4. Шапка линейки (логотип + организация, заголовок, номер+название,
# реквизиты) → сводка → по каждой серии: под-заголовок + характеристика +
# таблица-хронология (переиспользуется из series_report) → подписи → подвал.
#
# Данные — готовый словарь из line_report_data.collect_line(). Про БД/Qt модуль
# не знает; логотип приходит байтами в data["logo_bytes"].
# ═══════════════════════════════════════════════════════════════════════════

import io

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether,
    HRFlowable, PageBreak,
)

from report import (
    _register_fonts, FONT, FONT_BOLD,
    C_TEXT, C_MUTED, C_LABEL, C_BORDER, C_BADGE_BG, C_BADGE_TEXT, C_HEADER_1,
)
# Стили, таблица-хронология и цвета статусов — из отчёта по серии (единый вид).
from series_report import _styles, _chronology_table, _conclusion_hex

_HEADER_HEX = "#" + C_HEADER_1.hexval()[2:]
_MUTED_HEX = "#" + C_MUTED.hexval()[2:]


# ─────────────────────────────────────────────────────────────────────────────
# ШАПКА
# ─────────────────────────────────────────────────────────────────────────────
def _logo_flowable(data: dict, size_mm: float = 8.0):
    """Image с логотипом из data['logo_bytes'] (или None, если байтов нет)."""
    raw = data.get("logo_bytes")
    if not raw:
        return None
    try:
        img = Image(io.BytesIO(raw), width=size_mm * mm, height=size_mm * mm)
        return img
    except Exception:
        return None


def _header(st, data: dict, page_width):
    """Двухколоночная шапка: слева логотип+организация, заголовок, номер+название;
    справа — реквизиты документа."""
    org_par = Paragraph(data["org_name"], st["org"])
    logo = _logo_flowable(data)
    if logo is not None:
        top = Table([[logo, org_par]], colWidths=[9 * mm, None])
        top.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 4), ("RIGHTPADDING", (1, 0), (1, 0), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
    else:
        top = org_par

    title = Paragraph("ОТЧЁТ ПО ЛИНЕЙКЕ ИСПЫТАНИЙ", st["title"])
    left = [top, Spacer(1, 2 * mm), title]

    prod = _nb_product(data["product"])
    meta_st = ParagraphStyle("meta", parent=st["base"], fontSize=7.5, leading=11,
                             alignment=TA_RIGHT, textColor=C_LABEL)
    meta = [
        Paragraph(f'<font color="{_MUTED_HEX}">Документ №</font> <b>{data["doc_number"]}</b>', meta_st),
        Paragraph(f'<font color="{_MUTED_HEX}">Дата формирования:</font> <b>{data["date_made"]}</b>', meta_st),
        Paragraph(f'<font color="{_MUTED_HEX}">Изделие:</font> <b>{prod}</b>', meta_st),
    ]

    t = Table([[left, meta]], colWidths=[page_width - 78 * mm, 78 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (0, 0), "TOP"), ("VALIGN", (1, 0), (1, 0), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def _nb_product(product: str) -> str:
    """«DN200 PN160» не должно рваться на строки: между DN.. и PN.. ставим
    неразрывный пробел ( )."""
    return product.replace(" PN", " PN")


def _subtitle(st, data: dict):
    """Строка «Л-26-001 — «название»» на всю ширину листа (одной строкой)."""
    name = data.get("family_name") or ""
    txt = f'<b><font color="{_HEADER_HEX}">{data["family_number"]}</font></b>'
    if name:
        txt += f' — «{name}»'
    sub_st = ParagraphStyle("s_sub_full", parent=st["subtitle"], fontSize=9, leading=12)
    return Paragraph(txt, sub_st)


# ─────────────────────────────────────────────────────────────────────────────
# СВОДКА ЛИНЕЙКИ
# ─────────────────────────────────────────────────────────────────────────────
def _summary(st, data: dict, page_width):
    def cell(k, v, accent=False):
        # Небольшой отступ между заголовком графы и значением — чтобы не «слипались».
        return [Paragraph(k.upper(), st["sum_k"]),
                Spacer(1, 3),
                Paragraph(v or "—", st["sum_v_accent"] if accent else st["sum_v"])]

    verdict = data["verdict_status"]
    verdict_cell = [
        Paragraph("ИТОГ ЛИНЕЙКИ", st["sum_k"]),
        Spacer(1, 3),
        Paragraph(f'<font color="{_conclusion_hex(verdict)}"><b>{verdict}</b></font>', st["sum_v"]),
    ]
    row = [
        cell("Изделие", _nb_product(data["product"])),
        cell("Период линейки", data["period"]),
        cell("Серий", str(data["series_count"])),
        cell("Испытаний всего", str(data["test_count"])),
        verdict_cell,
    ]
    # Первая графа (Изделие) шире — чтобы «DN200 PN160» помещалось в одну строку.
    fr = [0.26, 0.21, 0.12, 0.17, 0.24]
    t = Table([row], colWidths=[page_width * f for f in fr])
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, C_BORDER),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("BACKGROUND", (4, 0), (4, 0), C_BADGE_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


# ─────────────────────────────────────────────────────────────────────────────
# БЛОК ОДНОЙ СЕРИИ
# ─────────────────────────────────────────────────────────────────────────────
def _series_head(st, sb: dict, page_width):
    """Строка-заголовок серии: слева «Серия С-…», справа «Итог: …»,
    посередине равномерно — «Период: …» и «Испытаний в серии: …»."""
    hexc = _conclusion_hex(sb["verdict_status"])
    s_left = ParagraphStyle("s_sh_l", parent=st["base"], fontName=FONT_BOLD,
                            fontSize=10.5, leading=13, textColor=C_HEADER_1, alignment=TA_LEFT)
    s_mid = ParagraphStyle("s_sh_m", parent=st["base"], fontSize=8.5, leading=12,
                           alignment=TA_CENTER, textColor=C_TEXT)
    s_right = ParagraphStyle("s_sh_r", parent=st["base"], fontSize=9, leading=12,
                             alignment=TA_RIGHT, textColor=C_TEXT)

    left = Paragraph(f'Серия {sb["series_number"]}', s_left)
    period = Paragraph(f'<font color="{_MUTED_HEX}">Период:</font> {sb["period"]}', s_mid)
    count = Paragraph(f'<font color="{_MUTED_HEX}">Испытаний в серии:</font> <b>{sb["count"]}</b>', s_mid)
    verdict = Paragraph(
        f'<font color="{_MUTED_HEX}">Итог:</font> '
        f'<font color="{hexc}"><b>{sb["verdict_status"]}</b></font>', s_right)

    fr = [0.26, 0.26, 0.24, 0.24]
    t = Table([[left, period, count, verdict]], colWidths=[page_width * f for f in fr])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -1), 0.6, C_BORDER),
    ]))
    return t


def _characteristic(st, text: str):
    if text:
        cstyle = ParagraphStyle("s_char", parent=st["base"], fontSize=8, leading=11,
                                alignment=TA_JUSTIFY, textColor=C_TEXT)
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
    # Длинная характеристика может быть выше листа — разрешаем перенос на след. лист.
    t.splitByRow = 1
    t.splitInRow = 1
    return t


# ─────────────────────────────────────────────────────────────────────────────
# ПОДПИСИ
# ─────────────────────────────────────────────────────────────────────────────
def _signatures(st, page_width):
    cap = ParagraphStyle("s_sign_cap", parent=st["base"], fontSize=6.5, leading=8,
                         alignment=TA_CENTER, textColor=C_LABEL)
    role = ParagraphStyle("s_sign_role", parent=st["base"], fontName=FONT_BOLD,
                          fontSize=8.5, textColor=C_TEXT)

    # Колонки: 0=роль, 1=должность, 2=разрыв, 3=ФИО, 4=разрыв, 5=подпись,
    # 6=разрыв, 7=дата. Разрывы нужны, чтобы линии полей НЕ сливались в одну.
    def role_row(name):
        return [Paragraph(name, role), "", "", "", "", "", "", ""]

    def cap_row():
        return ["", Paragraph("(должность)", cap), "",
                Paragraph("(ФИО)", cap), "",
                Paragraph("(подпись)", cap), "",
                Paragraph("(дата)", cap)]

    widths = [page_width * w for w in
              (0.10, 0.235, 0.03, 0.235, 0.03, 0.17, 0.03, 0.16)]
    data = [role_row("Подготовил:"), cap_row(),
            ["", "", "", "", "", "", "", ""],
            role_row("Утвердил:"), cap_row()]
    t = Table(data, colWidths=widths)
    # Отдельная линия под каждым полем (колонки 1,3,5,7), в строках 0 и 3.
    field_cols = (1, 3, 5, 7)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, 0), 18), ("TOPPADDING", (0, 3), (-1, 3), 18),
    ]
    for c in field_cols:
        style.append(("LINEBELOW", (c, 0), (c, 0), 0.7, C_TEXT))
        style.append(("LINEBELOW", (c, 3), (c, 3), 0.7, C_TEXT))
    t.setStyle(TableStyle(style))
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
                          f"Отчёт по линейке {data['family_number']} · "
                          f"{data['product']} · сформировано автоматически из карты линейки")
        canvas.drawRightString(page_w - 14 * mm, 8 * mm, f"Лист {doc.page}")
        canvas.restoreState()

    return _footer


# ─────────────────────────────────────────────────────────────────────────────
# ТОЧКА ВХОДА
# ─────────────────────────────────────────────────────────────────────────────
def generate_line_pdf(data: dict, output_path: str):
    """Строит альбомный PDF-отчёт по линейке и сохраняет его в output_path."""
    _register_fonts()
    st = _styles()

    doc = SimpleDocTemplate(
        output_path, pagesize=landscape(A4),
        leftMargin=14 * mm, rightMargin=14 * mm,
        topMargin=12 * mm, bottomMargin=14 * mm,
        title=f"Отчёт по линейке испытаний {data['family_number']}",
    )
    page_width = landscape(A4)[0] - doc.leftMargin - doc.rightMargin

    E = [
        _header(st, data, page_width),
        Spacer(1, 4 * mm),                 # абзац после заголовка листа
        _subtitle(st, data),               # номер + название линейки (на всю ширину)
        HRFlowable(width="100%", thickness=1.2, color=C_TEXT,
                   spaceBefore=4 * mm, spaceAfter=4 * mm),   # линия-разделитель с отступами
        _summary(st, data, page_width),
        Spacer(1, 6 * mm),
    ]

    for i, sb in enumerate(data["series"]):
        # Каждая новая серия (2-я и далее) — с новой страницы.
        if i > 0:
            E.append(PageBreak())
        # Каждая серия — с новой страницы (PageBreak выше), поэтому заголовок не
        # осиротеет и KeepTogether не нужен. Не оборачиваем в KeepTogether, чтобы
        # длинная характеристика могла переноситься на следующий лист.
        E.append(_series_head(st, sb, page_width))
        E.append(Spacer(1, 3 * mm))
        E.append(_characteristic(st, sb["characteristic"]))
        E.append(Spacer(1, 3 * mm))
        tbl = _chronology_table(st, sb["rows"], page_width)
        # Если одно испытание даёт очень высокую строку (длинные тексты в ячейках),
        # разрешаем переносить её содержимое на следующий лист — иначе reportlab
        # падает с «too large on page». splitByRow — между строками, splitInRow —
        # внутри одной строки (reportlab ≥ 4 поддерживает).
        tbl.splitByRow = 1
        tbl.splitInRow = 1
        E.append(tbl)

    E.append(Spacer(1, 8 * mm))
    E.append(_signatures(st, page_width))

    footer = _make_footer(data)
    doc.build(E, onFirstPage=footer, onLaterPages=footer)
