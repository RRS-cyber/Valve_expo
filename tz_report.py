# ═══════════════════════════════════════════════════════════════════════════
# tz_report.py  —  ПРОТОТИП
#
# Рисует PDF «Техническое задание на проведение испытаний» по данным одного
# испытания (тот же словарь data, что и у протокола — report_data.DataCollector).
# Стиль намеренно строгий/официальный: без цветных бейджей и логотипа-акцента,
# монохром, классическая шапка с блоком «УТВЕРЖДАЮ».
#
# Это ПРОТОТИП для согласования вида. После утверждения — встраивание в
# программу (пункт меню + генерация в фоне), как у отчётов по серии/линейке.
#
# Про Qt/БД модуль не знает: получает готовый data и только верстает.
# ═══════════════════════════════════════════════════════════════════════════

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.pdfgen import canvas as reportlab_canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable,
)

from report import _register_fonts, FONT, FONT_BOLD

# Монохромная официальная палитра.
C_INK = colors.HexColor('#111111')     # основной текст/линии
C_RULE = colors.HexColor('#000000')    # рамки таблиц (чёрные, как в бланках)
C_SOFT = colors.HexColor('#555555')    # приглушённые подписи


def _styles():
    # Компактный базовый кегль (было 10/leading14) — весь документ плотнее.
    base = ParagraphStyle('tz_base', fontName=FONT, fontSize=8.5, leading=11, textColor=C_INK)
    return {
        'base': base,
        'org': ParagraphStyle('tz_org', parent=base, fontName=FONT_BOLD, fontSize=9,
                              alignment=TA_LEFT),
        'title': ParagraphStyle('tz_title', parent=base, fontName=FONT_BOLD, fontSize=13,
                                alignment=TA_CENTER, leading=15),
        'subtitle': ParagraphStyle('tz_subtitle', parent=base, fontSize=9, alignment=TA_CENTER,
                                   leading=12),
        'h': ParagraphStyle('tz_h', parent=base, fontName=FONT_BOLD, fontSize=9.5, leading=12),
        'prose': ParagraphStyle('tz_prose', parent=base, alignment=TA_JUSTIFY,
                                firstLineIndent=7 * mm, spaceAfter=1 * mm, leading=11.5),
        'label': ParagraphStyle('tz_label', parent=base, fontSize=8.5, textColor=C_SOFT),
        'value': ParagraphStyle('tz_value', parent=base, fontName=FONT_BOLD, fontSize=8.5),
        'cell': ParagraphStyle('tz_cell', parent=base, fontSize=8.5, leading=10.5),
        'cell_c': ParagraphStyle('tz_cell_c', parent=base, fontSize=8.5, leading=10.5,
                                 alignment=TA_CENTER),
        'cell_h': ParagraphStyle('tz_cell_h', parent=base, fontName=FONT_BOLD, fontSize=8.5,
                                 leading=10.5, alignment=TA_CENTER),
        'sign': ParagraphStyle('tz_sign', parent=base, fontSize=8.5, leading=11),
        'cap': ParagraphStyle('tz_cap', parent=base, fontSize=7, textColor=C_SOFT,
                              alignment=TA_CENTER),
    }


def _prose_lines(st, text, key='prose'):
    """Многострочный текст: каждый Enter → отдельный абзац с красной строкой."""
    text = (text or '').strip()
    if not text:
        return [Paragraph('—', st[key])]
    out = []
    for line in text.replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        s = line.strip()
        out.append(Paragraph(s, st[key]) if s else Spacer(1, 2 * mm))
    return out


def _section(st, number, title):
    """Заголовок раздела: «N. НАЗВАНИЕ» + тонкая линия под ним."""
    p = Paragraph(f'{number}.&nbsp;&nbsp;{title}', st['h'])
    line = HRFlowable(width="100%", thickness=0.6, color=C_INK,
                      spaceBefore=0.8 * mm, spaceAfter=1.5 * mm)
    # Увеличенный отступ перед заголовком раздела — отделяет от предыдущего блока.
    return [Spacer(1, 6.5 * mm), p, line]


def _kv_table(st, pairs, page_width):
    """Таблица условий «как в протоколе»: две пары «подпись|значение» в строке
    (4 колонки). Непарный последний параметр (модель привода) — отдельной строкой
    на всю ширину: его значение растягивается на 3 колонки (SPAN)."""
    rows = []
    span_cmds = []
    for i in range(0, len(pairs), 2):
        left = pairs[i]
        if i + 1 < len(pairs):
            right = pairs[i + 1]
            rows.append([
                Paragraph(left[0].upper(), st['label']),
                Paragraph(left[1] or '—', st['value']),
                Paragraph(right[0].upper(), st['label']),
                Paragraph(right[1] or '—', st['value']),
            ])
        else:
            r = len(rows)
            rows.append([
                Paragraph(left[0].upper(), st['label']),
                Paragraph(left[1] or '—', st['value']),
                '', '',
            ])
            span_cmds.append(('SPAN', (1, r), (3, r)))
    lw, vw = page_width * 0.20, page_width * 0.30
    t = Table(rows, colWidths=[lw, vw, lw, vw])
    t.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, C_RULE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ] + span_cmds))
    return t


def _objects_table(st, objects, page_width):
    header = ['№', 'Наименование', 'Обозначение', 'Код 1С']
    data = [[Paragraph(h, st['cell_h']) for h in header]]
    for i, (name, desig, code) in enumerate(objects, start=1):
        data.append([
            Paragraph(str(i), st['cell_c']),
            Paragraph(name or '—', st['cell']),
            Paragraph(desig or '—', st['cell_c']),
            Paragraph(code or '—', st['cell_c']),
        ])
    t = Table(data, colWidths=[page_width * 0.07, page_width * 0.45,
                               page_width * 0.28, page_width * 0.20], repeatRows=1)
    t.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, C_RULE),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0F0F0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    return t


def _signatures(st, page_width):
    """Подписи «Составил / Согласовал» внизу (Утвердил — в шапке)."""
    # Колонки: 0=роль, 1=должность, 2=зазор, 3=ФИО, 4=зазор, 5=подпись, 6=зазор,
    # 7=дата. Зазоры нужны, чтобы линии полей НЕ сливались в одну сплошную.
    def role_row(role):
        return [Paragraph(role, st['sign']), '', '', '', '', '', '', '']

    def cap_row():
        return ['', Paragraph('(должность)', st['cap']), '',
                Paragraph('(ФИО)', st['cap']), '',
                Paragraph('(подпись)', st['cap']), '',
                Paragraph('(дата)', st['cap'])]

    widths = [page_width * w for w in
              (0.13, 0.24, 0.02, 0.22, 0.02, 0.19, 0.02, 0.16)]
    data = [role_row('Составил:'), cap_row(), role_row('Согласовал:'), cap_row()]
    t = Table(data, colWidths=widths)
    style = [
        ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
        ('LEFTPADDING', (0, 0), (-1, -1), 2), ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, 0), 10), ('TOPPADDING', (0, 2), (-1, 2), 14),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
    ]
    for c in (1, 3, 5, 7):                       # линии под полями в строках ролей
        style.append(('LINEBELOW', (c, 0), (c, 0), 0.6, C_INK))
        style.append(('LINEBELOW', (c, 2), (c, 2), 0.6, C_INK))
    t.setStyle(TableStyle(style))
    return t


def _make_canvas(footer_left='', header_left=''):
    class _C(reportlab_canvas.Canvas):
        def __init__(self, *a, **k):
            reportlab_canvas.Canvas.__init__(self, *a, **k)
            self._pages = []

        def showPage(self):
            self._pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._pages)
            for state in self._pages:
                self.__dict__.update(state)
                self.setFont(FONT, 8)
                self.setFillColor(C_SOFT)
                # Верхний колонтитул: организация слева, серым.
                if header_left:
                    self.drawString(18 * mm, A4[1] - 9 * mm, header_left)
                # Нижний колонтитул: реквизиты слева, номер листа справа.
                if footer_left:
                    self.drawString(18 * mm, 10 * mm, footer_left)
                self.drawRightString(A4[0] - 18 * mm, 10 * mm,
                                     f'Лист {self._pageNumber} / {total}')
                reportlab_canvas.Canvas.showPage(self)
            reportlab_canvas.Canvas.save(self)

    return _C


def generate_tz_pdf(data: dict, output_path: str):
    """Строит PDF «Техническое задание» по словарю data и сохраняет в output_path."""
    _register_fonts()
    st = _styles()
    h = data['header']
    params = data['params']
    control = params.get('control_type') or {}

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
        title=f"Техническое задание № {h.get('protocol_num', '')}",
    )
    pw = A4[0] - doc.leftMargin - doc.rightMargin

    E = []
    # ── ШАПКА ──
    # Организация вынесена в верхний колонтитул (см. _make_canvas), чтобы не терять
    # место сверху; блок «УТВЕРЖДАЮ» убран.
    E.append(Paragraph('ТЕХНИЧЕСКОЕ ЗАДАНИЕ', st['title']))
    E.append(Spacer(1, 1 * mm))
    prod = f"DN&nbsp;{h.get('dn', '')} PN&nbsp;{h.get('pn', '')}"
    E.append(Paragraph(f'на проведение испытаний — {prod}', st['subtitle']))
    E.append(Spacer(1, 1 * mm))
    # Номер ТЗ отдельно не вводится — привязан к номеру испытания.
    E.append(Paragraph(
        f'<font color="#555555">к испытанию № {h.get("protocol_num", "—")} '
        f'от {h.get("date_start") or "«____» __________ 20___ г."}</font>', st['subtitle']))

    # ── 1. ЦЕЛЬ ИСПЫТАНИЙ ──
    E += _section(st, 1, 'ЦЕЛЬ ИСПЫТАНИЙ')
    E += _prose_lines(st, data.get('goal'))

    # ── 2. ОБЪЕКТ ИСПЫТАНИЙ ──
    E += _section(st, 2, 'ОБЪЕКТ ИСПЫТАНИЙ')
    E.append(Paragraph(
        f'Изделие: <b>{h.get("test_name") or "—"}</b>, типоразмер <b>{prod}</b>, '
        f'вид испытания: <b>{h.get("test_type") or "—"}</b>.', st['base']))
    E.append(Spacer(1, 2 * mm))
    if data.get('objects'):
        E.append(_objects_table(st, data['objects'], pw))

    # ── 3. УСЛОВИЯ И ТРЕБОВАНИЯ К ИСПЫТАНИЯМ ──
    E += _section(st, 3, 'УСЛОВИЯ И ТРЕБОВАНИЯ К ИСПЫТАНИЯМ')
    model = control.get('model') or ('(рукоятка)' if control.get('type') == 'Рукоятка' else '—')
    # Порядок как в протоколе; «Модель привода» — последняя (нечётная) → одиночная
    # строка на всю ширину.
    pairs = [
        ('Метод контроля', params.get('control_method')),
        ('Испытательная среда', params.get('medium')),
        ('Давление испытания', params.get('pressure')),
        ('Нагрев / температура', params.get('heat')),
        ('Ресурс (кол-во циклов)', params.get('resource_cycles')),
        ('Тип управления', control.get('type')),
        ('Методика испытаний', params.get('methodology')),
        ('Вид испытания', h.get('test_type')),
        ('Модель привода', model),
    ]
    E.append(_kv_table(st, pairs, pw))

    # ── 4. СОДЕРЖАНИЕ ТЕХНИЧЕСКОГО ЗАДАНИЯ (текст поля ТЗ) ──
    E += _section(st, 4, 'СОДЕРЖАНИЕ ТЕХНИЧЕСКОГО ЗАДАНИЯ')
    E += _prose_lines(st, params.get('tech_task'))

    # ── ПОДПИСИ ── (единым блоком: обе подписи всегда на одной странице)
    E.append(Spacer(1, 5 * mm))
    E.append(KeepTogether([_signatures(st, pw)]))

    footer_left = (f"Техническое задание № {h.get('protocol_num', '—')} · "
                   f"DN {h.get('dn', '')}  PN {h.get('pn', '')}")
    doc.build(E, canvasmaker=_make_canvas(footer_left=footer_left,
                                          header_left=h.get('org_name', '')))
