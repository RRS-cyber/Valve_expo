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
    pdfmetrics.registerFont(TTFont('Tinos', os.path.join(os.path.dirname(__file__), "fonts", "Tinos-Regular.ttf")))
    pdfmetrics.registerFont(TTFont('DejaVuSans', os.path.join(os.path.dirname(__file__), "fonts", "DejaVuSans.ttf")))  # Из папки fonts внутри проекта вытягиваем файл "DejaVuSans.ttf"

    # Теперь используем этот шрифт везде
    styles = getSampleStyleSheet()
    styles['Heading1'].fontName = 'Tinos'
    styles['Normal'].fontName = 'Tinos'
    styles['BodyText'].fontName = 'Tinos' 

    # Создаём кастомный стиль - один общий стиль для всего русского текста
    russian_style_base = ParagraphStyle(
        'Russian',
        parent=styles['Normal'],
        fontName='Tinos',
        fontSize=9.5,              # Размер - 9.5
        leading=12,               # межстрочный интервал (≈1.2 × fontSize)
        alignment=4,              # 0 = слева, 1 = центр, 2 = справа, 4 = по ширине
        leftIndent=0*mm,          # отступ слева от левого поля
        rightIndent=0*mm,         # отступ справа
        firstLineIndent=5*mm,     # красная строка (отступ первой строки)
        spaceBefore=2*mm,         # отступ перед абзацем
        spaceAfter=2*mm           # отступ после абзаца
    )

    # Заголовок — используем базовый + меняем размер
    heading_style = ParagraphStyle(
        'Heading',
        parent=russian_style_base,
        fontSize=11,              # крупный для заголовка
        spaceBefore=4*mm,         # отступ перед абзацем
        spaceAfter=4*mm          # больше отступа после
    )

    # Создаём лист А4 с назначением полей
    doc = SimpleDocTemplate(  
        output_path,
        pagesize=A4,
        rightMargin=10*mm,   # справа
        leftMargin=20*mm,    # слева
        topMargin=10*mm,     # сверху
        bottomMargin=10*mm   # снизу
    )

    data = report_data.get_report_data()    # Вызываем report_data.get_report_data() → получаем словарь data из файла report_data
    
    # Разбираем data на части:
    basic = data['basic_params']            # basic = data['basic_params'] (DN, PN, номер, статус и т.д.)
    tech = data['tech_task']                # tech = data['tech_task'] (цель, объекты, фото конструкции)
    control = data['control_data']          # control = data['control_data'] (таблицы входного/промежуточного/выходного контроля)
    cycles = data['cycles_data']            # cycles = data['cycles_data'] (циклы нагружения)
    control = data['control_data']          # 
    analysis = data['analysis_data']        # analysis = data['analysis_data'] (анализ + фото)
    conclusion = data['conclusion']         # conclusion = текст заключения

    print(f"Генерация PDF с данными: DN={basic['dn']}, PN={basic['pn']}, Date={basic['date_start']}")
   
    elements = []
    styles = getSampleStyleSheet()
    indented = ParagraphStyle('indented', parent=russian_style_base, leftIndent=5*mm)

    # Заголовок
    elements.append(Paragraph(f"Протокол испытаний № {basic['num']}", ParagraphStyle('Заголовок по центру', heading_style, alignment=1, fontSize=11, spaceAfter=6*mm )))  
    elements.append(Paragraph(f"Дата проведения испытаний: {basic['date_start']} – {basic['date_end']}", russian_style_base))
    elements.append(Paragraph(f"Результат испытаний: {basic['status']}", russian_style_base))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"Испытуемое изделие:", ParagraphStyle('Заголовок по центру', heading_style, alignment=1, fontSize=11, spaceAfter=0*mm)))
    elements.append(Paragraph(f"Номинальный диаметр DN {basic['dn']}, номинальное давление PN {basic['pn']}", ParagraphStyle('Заголовок по центру', heading_style, alignment=1, fontSize=11, spaceAfter=4*mm)))

    # Цель
    elements.append(Paragraph("Цель испытаний", heading_style))
    elements.append(Paragraph(tech['goal'], russian_style_base))

    # Объект испытания
    elements.append(Paragraph("Объект испытания", heading_style))
    
    # Формируем нумерованный список объектов испытания
    object_items = tech['object_items']
    object_list = []

    # Собираем только непустые строки (если в таблице есть пустые — пропускаем)
    for row in object_items:
        if len(row) >= 2 and row[0].strip():  # Проверяем, что есть наименование
            item_text = f"{row[0]}"  # Наименование
            if len(row) >= 2 and row[1].strip():
                item_text += f" {row[1]}"  # Добавляем обозначение, если есть
            object_list.append(item_text)

    # Если список не пустой — формируем нумерованный текст
    if object_list:
        # Создаём текст нумерованного списка (каждый пункт — отдельный Paragraph)
        list_text = "<br/>".join(f"{i}) {item}" for i, item in enumerate(object_list, 1))       
        object_text_1 = (
            f"Испытаниям подвергался кран DN {basic['dn']} PN {basic['pn']}, "
            f"поданный в составе:<br/>"
        )

        elements.append(Paragraph(object_text_1, russian_style_base))
        elements.append(Paragraph(list_text, ParagraphStyle('Оформление списка', parent=russian_style_base, firstLineIndent=0*mm, leftIndent=10*mm, spaceBefore=4*mm, spaceAfter=4*mm)
        ))

    else:
        object_text_1 = f"Испытаниям подвергался кран DN {basic['dn']} PN {basic['pn']}, без дополнительной комплектации."
        elements.append(Paragraph(object_text_1, russian_style_base))

    object_text_2 = f"Особенностью конструкции, поданной на испытания, было: {tech['construction_text']}"
    elements.append(Paragraph(object_text_2, russian_style_base))
    elements.append(Spacer(1, 6))

    # Фото особенностей конструкции (по 2 в ряд, центрирование, адаптивный размер)
    if tech['construction_photos']:
        photos = tech['construction_photos']
        # Делим на строки по 2 фото (можно изменить на 3, если хочешь)
        photo_rows = [photos[i:i+2] for i in range(0, len(photos), 2)]
        
        for row in photo_rows:
            photo_table_data = []
            num_photos = len(row)
            
            # Ширина одной фотографии (оставляем поля 20 мм слева/справа + между фото)
            photo_width = (A4[0] - 40*mm - (num_photos-1)*10*mm) / num_photos  # A4[0] = ширина страницы
            photo_height = photo_width  # пропорция 4:3, можно подогнать
            
            for path in row:
                try:
                    img = Image(path, width=photo_width, height=photo_height)
                    photo_table_data.append(img)
                except Exception as e:
                    print(f"Ошибка загрузки фото {path}: {e}")
                    photo_table_data.append(Paragraph("Фото не загружено", russian_style_base))
            
            if photo_table_data:
                # Создаём таблицу с текущим количеством фото
                photo_table = Table([photo_table_data], colWidths=[photo_width]*num_photos)
                
                # Стиль: центрирование, без внутренних рамок, отступы
                photo_table.setStyle(TableStyle([
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),        # все ячейки — по центру
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),       # вертикально по центру
                    ('LEFTPADDING', (0,0), (-1,-1), 0),
                    ('RIGHTPADDING', (0,0), (-1,-1), 0),
                    ('TOPPADDING', (0,0), (-1,-1), 0),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 0),
                    ('GRID', (0,0), (-1,-1), 0, colors.transparent)  # без видимых линий
                ]))
                
                elements.append(photo_table)
            
            elements.append(Spacer(1, 8*mm))  # небольшой отступ между строками фото

    # Подпись картинок
    elements.append(Paragraph("Рис.1 Объект, поступивший на испытания", ParagraphStyle('Заголовок по центру', russian_style_base, alignment=1)))

    # Условия
    elements.append(Paragraph("Условия испытания", heading_style))
    # env = "вода" if basic['method'] == "Гидравлический" else "воздух"
    # elements.append(Paragraph(f"Среда: {env}", normal))
    elements.append(Paragraph(f"Давление испытания: {basic['pn']} атм", russian_style_base))
    elements.append(Paragraph(f"Температура среды: {basic['temp']} ºС", russian_style_base))

    # Техническое задание
    elements.append(Paragraph("Техническое задание", heading_style))
    elements.append(Paragraph(tech['tasks'], russian_style_base))

    # Методы контроля
    # elements.append(Paragraph("Методы контроля герметичности на этапах проведения испытания:", heading))
    # for idx, line in enumerate(test['method_text'], 1):
    #    elements.append(Paragraph(f"{idx}. {line}", normal))

    # Результаты (таблицы)
    elements.append(Paragraph("Результаты проведенных испытаний", heading_style))
    criterion_text = f"Критерий исправного состояния: отсутствие видимой пузырьковой утечки на всём времени замера герметичности (не менее 180 с) перед замером необходимо провести выдержку на давлении испытания (не менее 300 с)"
    criterion = Paragraph(criterion_text, russian_style_base)

    for idx, (table_name, table_data) in enumerate(control.items(), 1):

        # Определяем заголовки строк
        row_headers = [
            "Подача",
            "В правый патрубок <br/> (Правый прямой)",
            "В правый патрубок + корпус <br/> (левый реверс)",
            "В левый патрубок <br/> (Левый прямой)",
            "В левый патрубок + корпус <br/> (правый реверс)"
        ]

        # Добавляем левый столбец с заголовками (если строк меньше — обрезаем)
        for i in range(len(table_data)):
            if i < len(row_headers):
                table_data[i].insert(0, row_headers[i])  # Вставляем заголовок слева
            else:
                table_data[i].insert(0, "")  # Пустая для лишних строк

        # Формируем основную таблицу
        elements.append(Paragraph(f"Таблица {idx} {table_name.capitalize()}", heading_style))
        elements.append(criterion)

        # Проверяем, есть ли реальные данные внутри таблиц (не пустой список и не только пустые строки)
        has_data = False
        if table_data:
            for row in table_data:
                if any(cell.strip() for cell in row):  # Если хоть одна ячейка не пустая
                    has_data = True
                    break

        if has_data:                                                # Если таблица заполнена в программе, т.е. существует - создаём ее в отчёте
            
            # Преобразуем все ячейки в Paragraph для поддержки переноса текста
            cell_style = ParagraphStyle('CellStyle', parent=russian_style_base, fontSize=9, leading=11, alignment=1, firstLineIndent=0*mm, spaceBefore=2*mm, spaceAfter=2*mm)

            table_data_para = [] 
            for row in table_data:          
                new_row = []
                for cell in row:                                    # Если ячейка пустая — ставим "-", иначе оборачиваем в Paragraph
                    text = cell.strip() if cell.strip() else "-"
                    new_row.append(Paragraph(text, cell_style))
                table_data_para.append(new_row)

            table = Table(table_data_para)                          # Отрисовываем таблицу
            table.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 0.5, colors.black),        # Рисуем сетку (границы) вокруг всех ячеек: (0,0) — левый верхний угол таблицы, (-1,-1) — правый нижний угол (т.е. вся таблица), 0.5 — толщина линии в пунктах (0.5 pt — тонкая линия), colors.black — цвет линий (чёрный)
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),                # Выравнивание текста по горизонтали во всех ячейках, 'CENTER' — по центру (можно 'LEFT', 'RIGHT')
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),               # Выравнивание текста по вертикали во всех ячейках, 'MIDDLE' — посередине (можно 'TOP', 'BOTTOM')
                ('FONTNAME', (0,0), (-1,-1), 'DejaVuSans'),         # Устанавливаем шрифт DejaVuSans для ВСЕХ ячеек таблицы ← Кириллица в таблицах
                ('FONTSIZE', (0,0), (-1,-1), 10),                   # Устанавливаем размер шрифта 10 pt для всех ячеек
                ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),    # Серый фон для первой строки (заголовок)
                #('BACKGROUND', (0,0), (0,-1), colors.lightgrey),   # Серый фон для левого столбца (заголовок)
                ('BOX', (0,0), (-1,-1), 1, colors.black),           # Толстая внешняя рамка
                ('ROWHEIGHT', (0,0), (-1,-1), 14*mm),               # Фиксированная высота всех строк
            ]))
            elements.append(table)
        
        elements.append(Spacer(1, 12))

    # Анализ
    elements.append(Paragraph("Анализ результатов испытаний", heading_style))
  
    if analysis['analysis_photos']:
        photos = analysis['analysis_photos']
        # Делим на строки по 2 фото (можно изменить на 3, если хочешь)
        photo_rows = [photos[i:i+2] for i in range(0, len(photos), 2)]
        
        for row in photo_rows:
            photo_table_data = []
            num_photos = len(row)
            
            # Ширина одной фотографии (оставляем поля 20 мм слева/справа + между фото)
            # photo_width = (A4[0] - 40*mm - (num_photos-1)*10*mm) / num_photos  # A4[0] = ширина страницы
            photo_width = 80 * mm
            photo_height = photo_width  # пропорция 4:3, можно подогнать
            
            for path in row:
                try:
                    img = Image(path, width=photo_width, height=photo_height)
                    photo_table_data.append(img)
                except Exception as e:
                    print(f"Ошибка загрузки фото {path}: {e}")
                    photo_table_data.append(Paragraph("Фото не загружено", russian_style_base))
            
            if photo_table_data:
                # Создаём таблицу с текущим количеством фото
                photo_table = Table([photo_table_data], colWidths=[photo_width]*num_photos)
                
                # Стиль: центрирование, без внутренних рамок, отступы
                photo_table.setStyle(TableStyle([
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),        # все ячейки — по центру
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),       # вертикально по центру
                    ('LEFTPADDING', (0,0), (-1,-1), 0),
                    ('RIGHTPADDING', (0,0), (-1,-1), 0),
                    ('TOPPADDING', (0,0), (-1,-1), 0),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 0),
                    ('GRID', (0,0), (-1,-1), 0, colors.transparent)  # без видимых линий
                ]))
                
                elements.append(photo_table)
            
            elements.append(Spacer(1, 8*mm))  # небольшой отступ между строками фото
    
    elements.append(Paragraph(analysis['analysis_text'], russian_style_base))

    # Заключение
    elements.append(Paragraph("Заключение", heading_style))
    elements.append(Paragraph(conclusion, russian_style_base))

    print(f"Содержимое elements: {[type(elem).__name__ for elem in elements]}")  # Отладка типов
    try:
        doc.build(elements)
        print(f"PDF успешно сгенерирован в {output_path}")
    except Exception as e:
        print(f"Ошибка при построении PDF: {e}")