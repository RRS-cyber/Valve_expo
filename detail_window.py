import os
from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QTableWidgetItem, QListWidgetItem,
    QAbstractItemView, QPushButton, QLabel, QListWidget, QTableView, QVBoxLayout,
    QHeaderView, QApplication, QComboBox, QMessageBox, QHeaderView as QHeaderViewClass,
    QInputDialog 
)
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtCore import QSize, Qt, QThread, Signal, QObject, QDir, QDateTime, QDate, QEvent
from PySide6.QtSql import QSqlQuery, QSqlQueryModel
from PySide6.QtCore import Signal
from ui.detail_window_ui import Ui_DetailWindow
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import mm
from typing import Optional
from report_data import DataCollector
from report import generate_pdf  # Предполагается, что есть report.py
from Styles import AppStyle # Подключение файла со стилем программы


# Класс-работник для обработки изображений в фоне
class ImageProcessorWorker(QObject):
    image_ready = Signal(QIcon, str, str)
    finished = Signal()

    def __init__(self, filepaths):
        super().__init__()
        self.filepaths = filepaths

    def process_images(self):
        thumbnail_size = QSize(150, 150)
        for path in self.filepaths:
            pixmap = QPixmap(path)
            if pixmap.isNull():
                continue
            thumbnail = pixmap.scaled(thumbnail_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            icon = QIcon(thumbnail)
            filename = os.path.basename(path)
            self.image_ready.emit(icon, filename, path)
        self.finished.emit()
 

class DetailWindow(QDialog, Ui_DetailWindow):

    data_saved = Signal()

    def __init__(self, parent: Optional['MainWindow'] = None, mode='edit'):  # type: ignore
        super().__init__(parent)
        self.setupUi(self)

        # === АДАПТИВНЫЙ РАЗМЕР ОКНА ===
        screen = QApplication.primaryScreen().availableGeometry()  # Получаем размеры экрана
        target_height = int(screen.height() * 8 / 9)  # 5/7 от высоты экрана
        min_width = 1200  # Минимальная ширина
        min_height = 500  # Минимальная высота

        # Устанавливаем размер: ширина — минимум, высота — 5/7
        self.resize(min_width, max(min_height, target_height))
        self.setMinimumSize(min_width, min_height)

        # Центрируем окно
        self.move(
            screen.center().x() - self.width() // 2,
            screen.center().y() - self.height() // 2
        )
        
        AppStyle.apply_to_widget(self) # Подключение единого стиля программы

        self._parent = parent  # Переименовано, чтобы избежать конфликта с QDialog.parent
        self.mode = mode
        self.test_id: Optional[int] = None  # Для хранения ID записи из БД
        self._thread = None
        self._worker = None

        # Заполняем ComboBox имеющимися методиками из БД
        if hasattr(self, 'comboBoxTestMethodology'):
            methodologies = self._parent.db.get_all_methodologies() if self._parent else []
            self.comboBoxTestMethodology.addItems(methodologies)
        
        # Кнопка добавления методики
        if hasattr(self, 'btnAddMethodology'):
            self.btnAddMethodology.clicked.connect(self.on_add_methodology)
        
        # ────────────────────────────────────────────────
        # Подключение кнопок и чекбокса на вкладке "Оснастка и др."
        # ────────────────────────────────────────────────
        
        # Раздел 1: Подключаем кнопки "Добавить" и "Удалить" на вкладке "Связь"
        if hasattr(self, 'btnAddLink'):
            self.btnAddLink.clicked.connect(self.on_add_link_clicked)
        if hasattr(self, 'btnRemoveLink'):
            self.btnRemoveLink.clicked.connect(self.on_remove_link_clicked)
        
        # Подключаем двойной клик по связи в окне связанных экспериментов — открывает выбранный эксперимент
        if hasattr(self, 'listWidgetLinks'):
            self.listWidgetLinks.itemDoubleClicked.connect(self.on_link_double_clicked)
        
        # Раздел 2: Оснастка
        if hasattr(self, 'btnAddEquipment'):
            self.btnAddEquipment.clicked.connect(self.on_add_equipment_clicked)
        if hasattr(self, 'btnRemoveEquipment'):
            self.btnRemoveEquipment.clicked.connect(self.on_remove_equipment_clicked)

        # Раздел 3: Замер момента кручения
        if hasattr(self, 'checkBoxTorqueTest'):
            self.checkBoxTorqueTest.stateChanged.connect(self.on_torque_test_changed)
            # Изначально отключаем таблицы, если чекбокс выключен
            self.on_torque_test_changed(self.checkBoxTorqueTest.checkState())

        if hasattr(self, 'btnAddRowInput'):
            self.btnAddRowInput.clicked.connect(lambda: self.add_table_row(self.tableWidgetTorqueInput))
        if hasattr(self, 'btnRemoveRowInput'):
            self.btnRemoveRowInput.clicked.connect(lambda: self.remove_table_row(self.tableWidgetTorqueInput))

        if hasattr(self, 'btnAddRowOutput'):
            self.btnAddRowOutput.clicked.connect(lambda: self.add_table_row(self.tableWidgetTorqueOutput))
        if hasattr(self, 'btnRemoveRowOutput'):
            self.btnRemoveRowOutput.clicked.connect(lambda: self.remove_table_row(self.tableWidgetTorqueOutput))        

        # Инициализация таблиц с реальными размерами
        if hasattr(self, 'tableWidgetSpec'): # Таблица в табе "Основное" - "Объекты испытания"
            self.tableWidgetSpec.setRowCount(0)
            self.tableWidgetSpec.setColumnCount(3)  # Устанавливаем количество колонок
            self.tableWidgetSpec.setHorizontalHeaderLabels(["Наименование", "Обозначение", "Код 1С"])
            self.tableWidgetSpec.horizontalHeader().resizeSection(0, 200)
            self.tableWidgetSpec.horizontalHeader().resizeSection(1, 250)
            self.tableWidgetSpec.horizontalHeader().resizeSection(2, 120)
            self.tableWidgetSpec.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)  # Растягиваем "Наименование" # type: ignore
        
        if hasattr(self, 'tableWidget'):  # Таблица в табе "Испытание" - "Входной контроль"
            self.tableWidget.setColumnCount(2)  # Установка 2 столбцов
            self.tableWidget.setRowCount(5)  # Установка 4 строк
            self.tableWidget.setHorizontalHeaderLabels(["Pисп =", "Pисп ="])  # Заголовки столбцов
            self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка столбцов равномерно
            self.setup_table_properties(self.tableWidget)  # Вызов настройки свойств

        if hasattr(self, 'tableWidget_2'): # Таблица в табе "Испытание" - "Промежуточный контроль"
            self.tableWidget_2.setColumnCount(2)  # Установка 2 столбцов
            self.tableWidget_2.setRowCount(5)  # Установка 4 строк
            self.tableWidget_2.setHorizontalHeaderLabels(["Pисп =", "Pисп ="])  # Заголовки столбцов
            self.tableWidget_2.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка столбцов равномерно
            self.setup_table_properties(self.tableWidget_2)  # Вызов настройки свойств

        if hasattr(self, 'tableWidget_3'): # Таблица в табе "Испытание" - "Выходной контроль"
            self.tableWidget_3.setColumnCount(2)  # Установка 2 столбцов
            self.tableWidget_3.setRowCount(5)  # Установка 4 строк
            self.tableWidget_3.setHorizontalHeaderLabels(["Pисп =", "Pисп ="])  # Заголовки столбцов
            self.tableWidget_3.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка столбцов равномерно
            self.setup_table_properties(self.tableWidget_3)  # Вызов настройки свойств
        
        if hasattr(self, 'tableWidget_4'): # Таблица в табе "Испытание" - "Циклы"
            self.tableWidget_4.setRowCount(2)
            self.tableWidget_4.setColumnCount(4)
            self.tableWidget_4.setHorizontalHeaderLabels(["В левый патрубок\n(Прямой левый)", "В левый + корпус\n(Реверс правый)", "В правый патрубок\n(Прямой правый", "В правый + корпус\n(Реверс левый)"])
            self.tableWidget_4.setVerticalHeaderLabels(["Перепад давления (при ресурсе)","Количество циклов"])
            self.tableWidget_4.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка столбцов равномерно
            self.tableWidget_4.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка строк равномерно
            self.tableWidget_4.horizontalHeader().setFixedHeight(60)
            self.tableWidget_4.verticalHeader().setFixedWidth(260)
            
            row_count = self.tableWidget_4.rowCount()  # Кол-во строк
            col_count = self.tableWidget_4.columnCount()  # Кол-во столбцов
            for r in range(row_count):  # Цикл по строкам
                for c in range(col_count):  # Цикл по столбцам
                    item = self.tableWidget_4.item(r, c)  # Получение элемента
                    if item is None:  # Если пусто
                        item = QTableWidgetItem("")  # Создание пустого
                        self.tableWidget_4.setItem(r, c, item)  # Добавление
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)  # Выравнивание по центру
        
        if hasattr(self, 'tableWidgetEquipment'):  # Таблица в табе "Оснастка и др" - "Оснастка"
            header = self.tableWidgetEquipment.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)     # Обозначение
            header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)   # Наименование — растягивается
            header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)     # Код 1С
            header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)     # Местоположение
            header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)     # Количество
            
            header.resizeSection(0, 140)   # Обозначение
            header.resizeSection(2, 120)   # Код 1С
            header.resizeSection(3, 150)   # Местоположение
            header.resizeSection(4, 90)    # Количество
            
            # Центрируем все столбцы, кроме "Наименование"
            self.align_table_cells_center(self.tableWidgetEquipment)
            # Наименование — по левому краю
            for r in range(self.tableWidgetEquipment.rowCount()):
                item = self.tableWidgetEquipment.item(r, 1)
                if item:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        
        for table in [self.tableWidgetTorqueInput, self.tableWidgetTorqueOutput]:  # Таблицы в табе "Оснастка и др" - "Замер моменты кручения входной / выходной контроли"
            if hasattr(self, table.objectName()):
                header = table.horizontalHeader()
                header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
                header.resizeSection(0, 140)  # Подача
                header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
                header.resizeSection(1, 140)  # Перепад давления
                header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
                header.resizeSection(2, 160)  # Расчётный момент
                header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
                header.resizeSection(3, 160)  # Фактический момент
                
                # Центрируем текст во всех ячейках
                for r in range(table.rowCount()):
                    for c in range(table.columnCount()):
                        item = table.item(r, c)
                        if item:
                            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

        # Настройка в зависимости от режима
        if mode == "view":
            self.setWindowTitle("Детали испытания — Режим просмотра")
            self._set_read_only()
        elif mode == "edit":
            self.setWindowTitle("Детали испытания — Режим редактирования")
            if hasattr(self, 'btnOk'):
                self.btnOK.setText("Сохранить")
        else:  # add
            self.setWindowTitle("Детали испытания — Режим добавления")
            if hasattr(self, 'btnOk'):
                self.btnOK.setText("Принять")

        # Подключение кнопок Принять / Отмена
        self.btnOK.clicked.connect(self.on_accept_clicked)
        self.btnOK.clicked.connect(self.accept)  # Сохраняет изменения и закрывает
        self.btnCancel.clicked.connect(self.reject)  # Закрывает без сохранения

        self.spinBoxTemp.setEnabled(self.checkBoxHeat.isChecked())
        self.checkBoxHeat.stateChanged.connect(self.toggle_temp_field)
        
        self.lineEditResource.setEnabled(self.checkBoxResource.isChecked()) # Отключаем ввод ресурса, если галочка не стоит
        self.checkBoxResource.toggled.connect(self.toggle_resource_input)
        
        if hasattr(self, 'btnAddObject'):
            self.btnAddObject.clicked.connect(self.add_spec_row)
            if hasattr(self, 'btnDeleteObject'):
                self.btnDeleteObject.clicked.connect(self.on_delete_object_clicked)

        # Первая группа фото
        if hasattr(self, 'btnAddConstructionPhoto') and hasattr(self, 'listWidgetPhotos'):
            self.btnAddConstructionPhoto.clicked.connect(lambda: self.add_photos(self.btnAddConstructionPhoto, self.listWidgetPhotos))
            self.listWidgetPhotos.currentItemChanged.connect(lambda current, previous: self.display_photo(current, previous, self.labelConstructionPreview))
            if hasattr(self, 'btnDeleteConstructionPhoto'):
                self.btnDeleteConstructionPhoto.clicked.connect(lambda: self.delete_photo(self.listWidgetPhotos))

        # Вторая группа фото
        if hasattr(self, 'btnAddResultPhoto') and hasattr(self, 'listWidgetPhotos_2'):
            self.btnAddResultPhoto.clicked.connect(lambda: self.add_photos(self.btnAddResultPhoto, self.listWidgetPhotos_2))
            self.listWidgetPhotos_2.currentItemChanged.connect(lambda current, previous: self.display_photo(current, previous, self.labelResultPreview))
            if hasattr(self, 'btnDeleteResultPhoto'):
                self.btnDeleteResultPhoto.clicked.connect(lambda: self.delete_photo(self.listWidgetPhotos_2))

        # Кнопка генерации отчёта
        if hasattr(self, 'btnGenerateReport'):
            self.btnGenerateReport.clicked.connect(self.generate_report)
        
        # Отмена - если нажать на ESC
        if hasattr(self, 'btnCancel'):
            self.btnCancel.clicked.connect(self.on_cancel_clicked_with_confirm)
    
        # Заполнение списков пользователями
        self._load_users_to_combobox(self.comboBoxIssuedBy)
        self._load_users_to_combobox(self.comboBoxConductedBy)

        # Окно всегда поднимается впереди остальных при клике на него мышкой
        self.setWindowFlags(Qt.WindowType.Dialog)
        self.installEventFilter(self)

    def add_photos(self, button: QPushButton, list_widget: QListWidget):
        """Открывает диалог выбора файлов и запускает обработку в фоне."""
        filepaths, _ = QFileDialog.getOpenFileNames(self, "Выберите изображения", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if not filepaths:
            return

        button.setEnabled(False)  # Выключаем кнопку на время обработки

        self._thread = QThread()
        self._worker = ImageProcessorWorker(filepaths)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.process_images)
        self._worker.image_ready.connect(lambda icon, filename, path: self.add_thumbnail_item(icon, filename, path, list_widget))
        self._worker.finished.connect(self._thread.quit)  # Завершаем поток после обработки
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.finished.connect(lambda: button.setEnabled(True))  # Включаем кнопку после завершения
        self._thread.start()

    def on_add_methodology(self): # Добавляет методику
        name, ok = QInputDialog.getText(self, "Новая методика", "Введите название методики:")
        if ok and name.strip():
            self._parent.db.add_methodology(name.strip())  # type: ignore[attr-defined]
            self.comboBoxTestMethodology.addItem(name.strip())
            self.comboBoxTestMethodology.setCurrentText(name.strip())
    
    def add_thumbnail_item(self, icon: QIcon, filename: str, path: str, list_widget: QListWidget):
        """Добавляет миниатюру в QListWidget."""
        item = QListWidgetItem(icon, filename)
        item.setData(Qt.ItemDataRole.UserRole, path)
        list_widget.addItem(item)

    def display_photo(self, current: Optional[QListWidgetItem], previous: Optional[QListWidgetItem], label: QLabel): # Отображает выбранное фото в QLabel по центру

        if current and label:
            path = current.data(Qt.ItemDataRole.UserRole)
            pixmap = QPixmap(path)
            scaled_pixmap = pixmap.scaled(label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            label.setPixmap(scaled_pixmap)
            # Выравнивание по центру
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        else:
            if label:
                label.clear()
    def update_preview(self, file_path, preview_label): # Обновляет превью фото с сохранением пропорций
        if file_path and os.path.exists(file_path):
            pixmap = QPixmap(file_path)
            scaled_pixmap = pixmap.scaled(preview_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            preview_label.setPixmap(scaled_pixmap)
        else:
            preview_label.clear()
            preview_label.setText("Выберите фото")

    def delete_photo(self, list_widget: QListWidget):
        """Удаляет выбранный элемент из QListWidget."""
        if list_widget:
            selected_item = list_widget.currentItem()
            if selected_item:
                row = list_widget.row(selected_item)
                list_widget.takeItem(row)

    def toggle_temp_field(self, state: int):
        if hasattr(self, 'spinBoxTemp'):
            self.spinBoxTemp.setEnabled(state == Qt.CheckState.Checked.value)
            if state != Qt.CheckState.Checked.value and hasattr(self, 'spinBoxTemp'):
                self.spinBoxTemp.setValue(self.spinBoxTemp.minimum())
    
    def toggle_resource_input(self, checked):    # Включает/отключает ввод ресурса в зависимости от галочки в spinboxResource
        self.lineEditResource.setEnabled(checked)

    def _set_read_only(self):
        if hasattr(self, 'lineEditDN'):
            self.lineEditDN.setReadOnly(True)
        if hasattr(self, 'lineEditPN'):
            self.lineEditPN.setReadOnly(True)
        if hasattr(self, 'comboBoxMethod'):
            self.comboBoxTestType.setEnabled(False)
        if hasattr(self, 'checkBoxResource'):
            self.checkBoxResource.setEnabled(False)
        if hasattr(self, 'checkBoxHeat'):
            self.checkBoxHeat.setEnabled(False)
        if hasattr(self, 'spinBoxTemp'):
            self.spinBoxTemp.setEnabled(False)
        if hasattr(self, 'lineEditTestName'):
            self.lineEditTestName.setReadOnly(True)
        if hasattr(self, 'dateEditStart'):
            self.dateEditStart.setEnabled(False)
        if hasattr(self, 'dateEditEnd'):
            self.dateEditEnd.setEnabled(False)
        if hasattr(self, 'textEdit_3'):
            self.textEditGoal.setReadOnly(True)
        if hasattr(self, 'tableWidgetSpec'):
            self.tableWidgetSpec.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        if hasattr(self, 'textEdit_2'):
            self.textEditConstruction.setReadOnly(True)
        if hasattr(self, 'btn_add_photo'):
            self.btnAddConstructionPhoto.setEnabled(False)
        if hasattr(self, 'btn_del_photo'):
            self.btnDeleteConstructionPhoto.setEnabled(False)
        if hasattr(self, 'textEdit'):
            self.textEditTasks.setReadOnly(True)
        if hasattr(self, 'tableWidget'):
            self.tableWidget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        if hasattr(self, 'tableWidget_2'):
            self.tableWidget_2.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        if hasattr(self, 'tableWidget_3'):
            self.tableWidget_3.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        if hasattr(self, 'tableWidget_4'):
            self.tableWidget_4.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        if hasattr(self, 'textEdit_5'):
            self.textEditAnalysis.setReadOnly(True)
        if hasattr(self, 'btn_add_photo_2'):
            self.btnAddResultPhoto.setEnabled(False)
        if hasattr(self, 'btn_del_photo_2'):
            self.btnDeleteResultPhoto.setEnabled(False)
        if hasattr(self, 'textEdit_6'):
            self.textEditConclusion.setReadOnly(True)
        if hasattr(self, 'btnOk'):
            self.btnOK.setEnabled(False)
        if hasattr(self, 'dateEditLastModified'):
            self.dateEditLastModified.setReadOnly(True)
        if hasattr(self, 'lineEditModifiedBy'):
            self.lineEditModifiedBy.setReadOnly(True)
        if hasattr(self, 'comboBoxIssuedBy'):
            self.comboBoxIssuedBy.setEnabled(False)
        if hasattr(self, 'comboBoxConductedBy'):
            self.comboBoxConductedBy.setEnabled(False)
        if hasattr(self, 'comboBoxStatus'):
            self.comboBoxStatus.setEnabled(False)

    def add_spec_row(self):                      # Добавляет строку в таблицу объектов испытания
        if hasattr(self, 'tableWidgetSpec'):
            row_count = self.tableWidgetSpec.rowCount()
            self.tableWidgetSpec.insertRow(row_count)
            item_name = QTableWidgetItem("")
            item_name.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tableWidgetSpec.setItem(row_count, 0, item_name)
            item_designation = QTableWidgetItem("")
            item_designation.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tableWidgetSpec.setItem(row_count, 1, item_designation)
            item_code_1c = QTableWidgetItem("")
            item_code_1c.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tableWidgetSpec.setItem(row_count, 2, item_code_1c)
    
    def on_delete_object_clicked(self):                     # Удаляет выбранную строку из таблицы объектов испытания
        if hasattr(self, 'tableWidgetSpec'):
            current_row = self.tableWidgetSpec.currentRow()
            if current_row >= 0:
                self.tableWidgetSpec.removeRow(current_row)
            else:
                print("Нет выбранной строки для удаления")

    def setup_table_properties(self, tableWidget):
        if tableWidget:
            tableWidget.horizontalHeader().setVisible(False)  # Показ горизонтальных заголовков (было False, что скрывало их)
            tableWidget.verticalHeader().setVisible(True)  # Показ вертикальных заголовков (на всякий случай, по умолчанию True)
            tableWidget.verticalHeader().setFixedWidth(130)  # Фиксированная ширина вертикальных заголовков
            tableWidget.setWordWrap(True)  # Включение переноса слов
            tableWidget.setTextElideMode(Qt.TextElideMode.ElideNone)  # Отключение усечения текста
            name_of_vertical_header = [
                "В правый патрубок\n(Прямой правый)",
                "В правый + корпус\n(Реверс левый)",
                "В левый патрубок\n(Прямой левый)",
                "В левый + корпус\n(Реверс правый)"
            ]
            for row in range(len(name_of_vertical_header)):  # Цикл по 4 заголовкам
                item = QTableWidgetItem(name_of_vertical_header[row])  # Создание элемента заголовка
                tableWidget.setVerticalHeaderItem(row + 1, item)  # Установка для строк 0-3
            tableWidget.resizeRowsToContents()  # Авторазмер строк по содержимому
            # Выравнивание по центру для всех ячеек
            row_count = tableWidget.rowCount()  # Кол-во строк
            col_count = tableWidget.columnCount()  # Кол-во столбцов
            for r in range(row_count):  # Цикл по строкам
                for c in range(col_count):  # Цикл по столбцам
                    item = tableWidget.item(r, c)  # Получение элемента
                    if item is None:  # Если пусто
                        item = QTableWidgetItem("")  # Создание пустого
                        tableWidget.setItem(r, c, item)  # Добавление
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)  # Выравнивание по центру

    def align_table_cells_center(self, tableWidget):
        if tableWidget:
            row_count = tableWidget.rowCount()
            col_count = tableWidget.columnCount()
            for row in range(row_count):
                for col in range(col_count):
                    item = tableWidget.item(row, col)
                    if item is None:
                        item = QTableWidgetItem("")
                        tableWidget.setItem(row, col, item)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

    def generate_report(self):
        if self._parent and hasattr(self._parent, 'get_seq_num_for_record') and hasattr(self._parent, 'generate_formatted_number') and self.test_id is not None:
            report_data = DataCollector.collect_from_window(self)
            if report_data:
                date_start = self.dateEditStart.date().toString("yyyy-MM-dd") if hasattr(self, 'dateEditStart') and self.dateEditStart else ""
                year = date_start[:4] if date_start else ""
                seq_num = self._parent.get_seq_num_for_record(self.test_id, year) if year else 0
                formatted_num = self._parent.generate_formatted_number(date_start, seq_num) if date_start and seq_num else ""
                # Используем # type: ignore, так как ReportData создаётся динамически
                report_data.basic_params["num"] = formatted_num  # type: ignore
            file_path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", QDir.homePath(), "PDF files (*.pdf)")
            if file_path and report_data:
                print(f"Попытка сохранить файл в: {file_path}")
                try:
                    generate_pdf(report_data, file_path)
                    print(f"Файл успешно сохранён в: {file_path}")
                except Exception as e:
                    print(f"Ошибка при сохранении файла: {e}")
    
    def _load_users_to_combobox(self, combo: 'QComboBox'): # Заполняет QComboBox ФИО из таблицы users
        if not self._parent or not hasattr(self._parent, 'db'):
            return
        combo.clear()
        query = QSqlQuery(self._parent.db.db)
        query.exec("SELECT fio FROM users ORDER BY fio")
        while query.next():
            combo.addItem(query.value(0))
    
    def on_accept_clicked(self): # При нажатии 'Принять' — фиксируем дату и пользователя
        print("КНОПКА 'ПРИНЯТЬ' НАЖАТА!")
        if not self._parent or not hasattr(self._parent, 'user'):
            return
        
        current_user = self._parent.user['fio']
        current_data = QDateTime.currentDateTime()                     # ← берём текущую дату + время
        date_str = current_data.toString("yyyy-MM-dd hh:mm:ss")         # ← для записи в БД

        # Устанавливаем в поле "Дата и время последнего изменения"
        if hasattr(self, 'dateEditLastModified'):
            self.dateEditLastModified.setDateTime(current_data)       # ← важно: setDateTime, а не setDate!

        # Устанавливаем "Кем изменено"
        if hasattr(self, 'lineEditModifiedBy'):
            self.lineEditModifiedBy.setText(current_user)

        # Сохраняем в БД (в collect_all_data_from_dialog это уже попадёт)
        # self.data_saved.emit()
        self._parent.save_dialog_data(self)

    def update_test_number_display(self, test_number: Optional[str] = None) -> None: #Обновляет QLabel с номером испытания

        if not hasattr(self, 'label_num_exp'):
            return

        if test_number is not None:  # Явно проверяем на None
            self.label_num_exp.setText(f"Испытание № {test_number}")
            return

        if self.test_id and self._parent and hasattr(self._parent, 'db'):
            try:
                row = self._parent.db.get_test_by_id(self.test_id)
                if row and len(row) > 1 and row[1]:
                    self.label_num_exp.setText(f"Испытание №{row[1]}")
                    return
            except Exception as e:
                print(f"Ошибка получения номера из БД: {e}")

        # Если номер не найден — показываем "новое"
        self.label_num_exp.setText("Испытание №(новое)")
    
    def keyPressEvent(self, event):                 # Перехватываем стандартный вызов ESC — спрашиваем, сохранить ли изменения
        if event.key() == Qt.Key.Key_Escape:
            self.on_cancel_clicked_with_confirm()
            event.accept()                          # Чтобы не срабатывал стандартный reject()
        else:
            super().keyPressEvent(event)

    def on_cancel_clicked_with_confirm(self):       # Общий метод для кнопки Отмена и ESC с русификацией кнопок

        if self.mode == "view":                     # Если окно в режиме просмотра — просто закрываем без вопросов
            self.reject()
            return

        if self.is_modified():                      # Если есть несохранённые изменения
                                                    # Создаём QMessageBox
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Подтверждение выхода")
            msg_box.setText("У вас есть несохранённые изменения.")
            msg_box.setInformativeText("Сохранить перед выходом?")
            msg_box.setIcon(QMessageBox.Icon.Question)
            
                                                    # Устанавливаем стандартные кнопки: YES, NO, Cancel
            msg_box.setStandardButtons(
                QMessageBox.StandardButton.Yes | 
                QMessageBox.StandardButton.No | 
                QMessageBox.StandardButton.Cancel
            )
            msg_box.setDefaultButton(QMessageBox.StandardButton.Yes)
            
                                                    # Русифицируем кнопки ЛОКАЛЬНО (после setStandardButtons!)
            yes_button = msg_box.button(QMessageBox.StandardButton.Yes)
            yes_button.setText("Да")
            
            no_button = msg_box.button(QMessageBox.StandardButton.No)
            no_button.setText("Нет")
            
            cancel_button = msg_box.button(QMessageBox.StandardButton.Cancel)
            cancel_button.setText("Отмена")
            
                                                    # Показываем диалог и получаем результат
            ret = msg_box.exec()
            
            if ret == QMessageBox.StandardButton.Yes:
                self.on_accept_clicked()            # Сохраняем
                self.data_saved.emit()              # Эмитируем сигнал
                self.accept()                       # Закрываем с сохранением
            elif ret == QMessageBox.StandardButton.No:
                self.reject()                       # Закрываем без сохранения                                    
        else:                                       # Cancel — ничего не делаем, остаёмся в окне
            self.reject()                           # Нет изменений — просто выходим
    
    def is_modified(self) -> bool:
        """Простая проверка: есть ли заполненные поля"""
        # Можно улучшить — сравнивать с исходными данными
        # А пока — если есть хоть одно поле с текстом
        checks = [
            hasattr(self, 'lineEditDN') and self.lineEditDN.text().strip(),
            hasattr(self, 'lineEditPN') and self.lineEditPN.text().strip(),
            hasattr(self, 'lineEditTestName') and self.lineEditTestName.text().strip(),
            hasattr(self, 'textEditGoal') and self.textEditGoal.toPlainText().strip(),
        ]
        return any(checks)

    def eventFilter(self, obj, event):
        if obj == self and event.type() in (QEvent.Type.WindowActivate, QEvent.Type.MouseButtonPress):
            self.raise_()
            self.activateWindow()
        return super().eventFilter(obj, event)
    
    def on_add_link_clicked(self):
            """Открывает диалог выбора теста из главной таблицы"""
            if not self._parent or not hasattr(self._parent, 'db'):
                return

            select_dialog = QDialog(self)
            select_dialog.setWindowTitle("Выберите связанный эксперимент")
            select_dialog.resize(800, 600)
            
            table = QTableView(select_dialog)
            model = QSqlQueryModel(select_dialog)
            
            # Правильный способ с параметром
            query = QSqlQuery(self._parent.db.db)  # type: ignore[attr-defined]
            sql = "SELECT test_number, test_name, date_start, id FROM tests WHERE id != ? ORDER BY date_start DESC"
            query.prepare(sql)
            query.addBindValue(self.test_id or 0)
            if not query.exec():
                print(f"Ошибка запроса: {query.lastError().text()}")
            
            model.setQuery(query)
            
            table.setModel(model)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)  # type: ignore[attr-defined]
            
            layout = QVBoxLayout(select_dialog)
            layout.addWidget(table)
            
            btn_select = QPushButton("Выбрать")
            btn_select.clicked.connect(lambda: self.add_selected_link(select_dialog, table))
            layout.addWidget(btn_select)
            
            select_dialog.exec()

    def add_selected_link(self, select_dialog, table):
        selected = table.selectionModel().selectedRows()
        if selected:
            row = selected[0].row()
            linked_id = int(table.model().index(row, 3).data())  # id — 3-я колонка
            if linked_id != self.test_id:
                self._parent.db.add_link(self.test_id, linked_id)   # type: ignore[attr-defined]
                self.load_links()  # Перезагружаем список
            select_dialog.accept()

    def on_remove_link_clicked(self):
        if hasattr(self, 'listWidgetLinks'):
            current_item = self.listWidgetLinks.currentItem()
            if current_item:
                linked_id = int(current_item.data(Qt.UserRole))  # Храним ID в data  # type: ignore[attr-defined]
                self._parent.db.remove_link(self.test_id, linked_id)  # type: ignore[attr-defined]
                self.load_links()

    def load_links(self):
            """Загружает список связанных тестов в listWidgetLinks с новым форматом"""
            if hasattr(self, 'listWidgetLinks') and self.test_id:
                self.listWidgetLinks.clear()
                links = self._parent.db.get_links(self.test_id)  # type: ignore[attr-defined]
                for test_id, num, name, date_start, dn, pn, date_end, status in links:  # Добавил dn, pn, date_end, status
                    # Форматируем дату окончания
                    if date_end:
                        formatted_end = QDate.fromString(date_end, "yyyy-MM-dd").toString("dd.MM.yyyy")
                    else:
                        formatted_end = "не завершено"
                    
                    # Формируем строку
                    text = f"{num} ---- DN{dn} PN{pn} ---- {name} ---- (Дата окончания испытания: {formatted_end}) ---- [Статус испытания: {status}]"
                    
                    item = QListWidgetItem(text)
                    item.setData(Qt.UserRole, test_id)  # type: ignore[attr-defined]
                    self.listWidgetLinks.addItem(item)
    
    def closeEvent(self, event):
        """Перехватываем закрытие крестиком — ведём как Отмена"""
        self.on_cancel_clicked_with_confirm()
        event.ignore()  # Не даём закрыться сразу — ждём решения пользователя
    
    def on_link_double_clicked(self, item):
        """Двойной клик по элементу списка связанных экспериментов — открывает выбранный эксперимент"""
        if not self._parent:
            return
        linked_id = int(item.data(Qt.UserRole))  # type: ignore[attr-defined]
        if linked_id:
            # Открываем как при редактировании (можно сделать "view" если хочешь только просмотр)
            self._parent.edit_test_by_id(linked_id)  # Нужно добавить этот метод в MainWindow
    
    def on_add_equipment_clicked(self):
        """Открывает диалог выбора оснастки с множественным выбором"""
        if not self._parent or not hasattr(self._parent, 'db'):
            return

        select_dialog = QDialog(self)
        select_dialog.setWindowTitle("Справочник оснастки")
        select_dialog.resize(900, 600)

        table = QTableView(select_dialog)
        model = QSqlQueryModel(select_dialog)

        query = QSqlQuery(self._parent.db.db)
        query.exec("SELECT designation, name, code_1c, location, quantity FROM equipment ORDER BY name")
        model.setQuery(query)

        model.setHeaderData(0, Qt.Orientation.Horizontal, "Обозначение")
        model.setHeaderData(1, Qt.Orientation.Horizontal, "Наименование")
        model.setHeaderData(2, Qt.Orientation.Horizontal, "Код 1С")
        model.setHeaderData(3, Qt.Orientation.Horizontal, "Местоположение")
        model.setHeaderData(4, Qt.Orientation.Horizontal, "Количество")

        table.setModel(model)
        table.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)  # ← Множественный выбор!
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        layout = QVBoxLayout(select_dialog)
        layout.addWidget(table)

        btn_select = QPushButton("Добавить выбранное")
        btn_select.clicked.connect(lambda: self.add_selected_equipment(select_dialog, table))
        layout.addWidget(btn_select)

        select_dialog.exec()

    def add_selected_equipment(self, select_dialog, table):
        """Добавляет все выбранные строки оснастки в таблицу"""
        selected_rows = table.selectionModel().selectedRows()
        if not selected_rows:
            return

        current_row = self.tableWidgetEquipment.rowCount()

        for model_index in selected_rows:
            row = model_index.row()
            designation = table.model().index(row, 0).data() or ""
            name        = table.model().index(row, 1).data() or ""
            code_1c     = table.model().index(row, 2).data() or ""
            location    = table.model().index(row, 3).data() or ""
            quantity    = table.model().index(row, 4).data() or "1"  # по умолчанию 1

            self.tableWidgetEquipment.insertRow(current_row)
            self.tableWidgetEquipment.setItem(current_row, 0, QTableWidgetItem(designation))
            self.tableWidgetEquipment.setItem(current_row, 1, QTableWidgetItem(name))
            self.tableWidgetEquipment.setItem(current_row, 2, QTableWidgetItem(code_1c))
            self.tableWidgetEquipment.setItem(current_row, 3, QTableWidgetItem(location))
            self.tableWidgetEquipment.setItem(current_row, 4, QTableWidgetItem(quantity))
            current_row += 1

        select_dialog.accept()

    def on_remove_equipment_clicked(self):
        """Удаляет выбранную строку из таблицы оснастки"""
        current_row = self.tableWidgetEquipment.currentRow()
        if current_row >= 0:
            self.tableWidgetEquipment.removeRow(current_row)

    def on_torque_test_changed(self, state):
        """Активация/деактивация таблиц замера момента кручения"""
        enabled = state == Qt.CheckState.Checked
        for widget in [self.tableWidgetTorqueInput, self.tableWidgetTorqueOutput,
                       self.btnAddRowInput, self.btnRemoveRowInput,
                       self.btnAddRowOutput, self.btnRemoveRowOutput]:
            if hasattr(self, widget.objectName()):
                getattr(self, widget.objectName()).setEnabled(enabled)

    def add_table_row(self, table):
        """Добавляет новую пустую строку в указанную таблицу"""
        row = table.rowCount()
        table.insertRow(row)
        # Можно задать значения по умолчанию, если нужно
        for col in range(table.columnCount()):
            table.setItem(row, col, QTableWidgetItem(""))

    def remove_table_row(self, table):
        """Удаляет выбранную строку из таблицы"""
        row = table.currentRow()
        if row >= 0:
            table.removeRow(row)

if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication
    import sys
    app = QApplication(sys.argv)
    window = DetailWindow()
    window.show()
    sys.exit(app.exec())