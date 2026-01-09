from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

def generate_pdf(report_data, output_path):

    # Регистрируем шрифт с поддержкой кириллицы
    font_path = os.path.join(os.path.dirname(__file__), "fonts", "DejaVuSans.ttf")  # Из папки fonts внутри проекта вытягиваем файл "DejaVuSans.ttf"
    pdfmetrics.registerFont(TTFont('DejaVuSans', font_path))

    # Теперь используем этот шрифт везде
    styles = getSampleStyleSheet()
    styles['Heading1'].fontName = 'DejaVuSans'
    styles['Normal'].fontName = 'DejaVuSans'
    styles['BodyText'].fontName = 'DejaVuSans' 

    # Создаём кастомный стиль для заголовков русского текста
    russian_style_heading = ParagraphStyle(
        'Russian',
        parent=styles['Normal'],
        fontName='DejaVuSans',
        fontSize=12,
        leading=12,
        alignment=0  # 0-left, 1-center, 2-right
    )

    # Создаём кастомный стиль для основного русского текста
    russian_style = ParagraphStyle(
        'Russian',
        parent=styles['Normal'],
        fontName='DejaVuSans',
        fontSize=10,
        leading=12,
        alignment=0  # 0-left, 1-center, 2-right
    )

    data = report_data.get_report_data()    # Вызываем report_data.get_report_data() → получаем словарь data.
    
    # Разбираем data на части:
    basic = data['basic_params']            # basic = data['basic_params'] (DN, PN, номер, статус и т.д.)
    tech = data['tech_task']                # tech = data['tech_task'] (цель, объекты, фото конструкции)
    control = data['control_data']          # control = data['control_data'] (таблицы входного/промежуточного/выходного контроля)
    cycles = data['cycles_data']            # cycles = data['cycles_data'] (циклы нагружения)
    control = data['control_data']          # 
    analysis = data['analysis_data']        # analysis = data['analysis_data'] (анализ + фото)
    conclusion = data['conclusion']         # conclusion = текст заключения

    print(f"Генерация PDF с данными: DN={basic['dn']}, PN={basic['pn']}, Date={basic['date_start']}")
    doc = SimpleDocTemplate(output_path, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    heading = russian_style_heading 
    normal = russian_style
    indented = ParagraphStyle('indented', parent=normal, leftIndent=5*mm)

    # Заголовок
    elements.append(Paragraph(f"Протокол испытаний № {basic['num']}", ParagraphStyle('Heading1', fontName='DejaVuSans', fontSize=14, spaceAfter=12)))
    elements.append(Paragraph(f"Дата проведения испытаний: {basic['date_start']} – {basic['date_end']}", normal))
    elements.append(Paragraph(f"Кран DN {basic['dn']} PN {basic['pn']}", ParagraphStyle('Heading1', fontName='DejaVuSans', fontSize=14, spaceAfter=12)))
    elements.append(Spacer(1, 12))

    # Цель
    elements.append(Paragraph("Цель испытаний", heading))
    elements.append(Paragraph(tech['goal'], indented))

    # Объект
    elements.append(Paragraph("Объект испытания", heading))
    # object_text = f"Испытаниям подвергался кран DN {basic['dn']} PN {basic['pn']}, укомплектованный {', '.join(tech['object_items'])}. Особенностью конструкции поданной на испытания было: {tech['construction_features']['text']}"
    object_list = [f"{row[0]} ({row[1]})" for row in tech['object_items'] if len(row) >= 2]
    object_str = ', '.join(object_list) if object_list else "—"
    object_text = f"Испытаниям подвергался кран DN {basic['dn']} PN {basic['pn']}, укомплектованный {object_str}. Особенностью конструкции поданной на испытания было: {tech['construction_text']}"
    elements.append(Paragraph(object_text, normal))

    # Фото особенностей (по 3 в ряд)
    if tech['construction_photos']:
        photo_rows = [tech['construction_photos'][i:i+3] for i in range(0, len(tech['construction_photos']), 3)]
        for row in photo_rows:
            photo_table_data = []
            for path in row:
                try:
                    img = Image(path, width=150*mm, height=150*mm)
                    photo_table_data.append(img)
                except Exception as e:
                    print(f"Ошибка загрузки фото {path}: {e}")
                    photo_table_data.append(Paragraph("Фото не загружено"))
            if photo_table_data:  # Проверяем, не пустая ли строка
                photo_table = Table([photo_table_data], colWidths=[150*mm]*len(photo_table_data))
                photo_table.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
                elements.append(photo_table)
            elements.append(Spacer(1, 12))

    # Условия
    elements.append(Paragraph("Условия испытания", heading))
    # env = "вода" if basic['method'] == "Гидравлический" else "воздух"
    # elements.append(Paragraph(f"Среда: {env}", normal))
    elements.append(Paragraph(f"Давление испытания: {basic['pn']}", normal))
    elements.append(Paragraph(f"Температура среды: {basic['temp']} ºС", normal))

    # Техническое задание
    elements.append(Paragraph("Техническое задание", heading))
    elements.append(Paragraph(tech['tasks'], normal))

    # Методы контроля
    # elements.append(Paragraph("Методы контроля герметичности на этапах проведения испытания:", heading))
    # for idx, line in enumerate(test['method_text'], 1):
    #    elements.append(Paragraph(f"{idx}. {line}", normal))

    # Результаты (таблицы)
    elements.append(Paragraph("Результаты проведенных испытаний", heading))
    criterion = Paragraph("Критерий исправного состояния: - отсутствие видимой пузырьковой утечки на всём времени замера герметичности (не менее 180 с)<br/>перед замером необходимо провести выдержку на давлении испытания (не менее 300 с)", normal)

    for idx, (table_name, table_data) in enumerate(control.items(), 1):
        elements.append(Paragraph(f"Таблица {idx} {table_name.capitalize()} контроль", heading))
        elements.append(criterion)
        if table_data:  # Проверяем, не пустая ли таблица
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 0.5, colors.black),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
            ]))
            elements.append(table)
        elements.append(Spacer(1, 12))

    # Анализ
    elements.append(Paragraph("Анализ результатов испытаний", heading))
    if analysis['analysis_photos']:
        photo_rows = [analysis['analysis_photos'][i:i+3] for i in range(0, len(analysis['analysis_photos']), 3)]
        for row in photo_rows:
            photo_table_data = []
            for path in row:
                try:
                    img = Image(path, width=150*mm, height=150*mm)
                    photo_table_data.append(img)
                except Exception as e:
                    print(f"Ошибка загрузки фото {path}: {e}")
                    photo_table_data.append(Paragraph("Фото не загружено"))
            if photo_table_data:
                photo_table = Table([photo_table_data], colWidths=[150*mm]*len(photo_table_data))
                photo_table.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
                elements.append(photo_table)
            elements.append(Spacer(1, 12))
    elements.append(Paragraph(analysis['analysis_text'], normal))

    # Заключение
    elements.append(Paragraph("Заключение", heading))
    elements.append(Paragraph(conclusion, normal))

    print(f"Содержимое elements: {[type(elem).__name__ for elem in elements]}")  # Отладка типов
    try:
        doc.build(elements)
        print(f"PDF успешно сгенерирован в {output_path}")
    except Exception as e:
        print(f"Ошибка при построении PDF: {e}")