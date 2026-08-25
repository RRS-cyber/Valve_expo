import os
from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QTableWidgetItem, QListWidgetItem,
    QAbstractItemView, QPushButton, QLabel, QListWidget, QTableView, QVBoxLayout,
    QHeaderView, QApplication, QComboBox, QMessageBox, QHeaderView as QHeaderViewClass,
    QInputDialog, QLineEdit, QHBoxLayout, QSplitter, QWidget, QButtonGroup,
    QScrollArea
)
from PySide6.QtGui import QPixmap, QIcon, QImage, QTransform
from PySide6.QtCore import QSize, Qt, QThread, Signal, QObject, QDir, QDateTime, QDate, QEvent, QTimer
from PySide6.QtSql import QSqlQuery, QSqlQueryModel
from ui.detail_window_ui import Ui_DetailWindow
import resources_rc  # noqa: F401 — регистрирует встроенные ресурсы :/... (схемы нагружения)
from app_paths import to_unc_path
# report (reportlab) и report_data — тяжёлые/условные импорты, подключаются лениво
# внутри generate_report(), чтобы не тормозить открытие окна детализации
from Styles import AppStyle
from debug_log import log


# Класс-работник для обработки изображений в фоне.
# ВАЖНО: в фоновом потоке работаем ТОЛЬКО с QImage (он потокобезопасен). QPixmap/QIcon —
# это GUI-ресурсы, их нельзя создавать вне главного потока: иначе интерфейс подвисает
# (создание QPixmap сериализуется с GUI-потоком). Конвертация QImage→QPixmap делается
# уже в главном потоке в DetailWindow._on_thumbnail_ready (мгновенная операция в памяти).
class ImageProcessorWorker(QObject):
    image_ready = Signal(QImage, str, str)
    finished = Signal()

    def __init__(self, filepaths):
        super().__init__()
        self.filepaths = filepaths
        self._abort = False

    def stop(self):
        """Кооперативная остановка — проверяется между изображениями (см. closeEvent)."""
        self._abort = True

    def process_images(self):
        thumbnail_size = QSize(150, 150)
        for path in self.filepaths:
            if self._abort:
                break
            image = QImage(path)
            if image.isNull():
                continue
            thumbnail = image.scaled(thumbnail_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            filename = os.path.basename(path)
            self.image_ready.emit(thumbnail, filename, path)
        self.finished.emit()


class _PhotoViewer(QScrollArea):
    """Просмотрщик фото с зумом (колесо, центр под курсором) и панорамой (drag).

    Держит оригинальный QPixmap, показывает его в QLabel масштабированным по
    текущему коэффициенту; QScrollArea даёт прокрутку, когда фото больше окна.
    """
    _MIN, _MAX = 0.05, 8.0

    def __init__(self, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self._orig = pixmap
        self._rotation = 0        # угол поворота (0/90/180/270), только для просмотра
        self._rotated = pixmap    # кэш повёрнутого оригинала (пересчёт только при повороте)
        self._scale = 1.0
        self._fitted = False
        self._pan_start = None
        self._label = QLabel()
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWidget(self._label)
        self.setWidgetResizable(False)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("QScrollArea { background: #202531; }")
        self._label.installEventFilter(self)
        self._apply()

    # -- масштаб --------------------------------------------------------------
    def _apply(self):
        base = self._rotated
        w = max(1, int(base.width() * self._scale))
        h = max(1, int(base.height() * self._scale))
        self._label.setPixmap(base.scaled(
            w, h, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        self._label.resize(w, h)

    # -- поворот (только просмотр, оригинал на диске не меняется) --------------
    def rotate(self, delta: int):
        self._rotation = (self._rotation + delta) % 360
        self._rotated = (self._orig if self._rotation == 0
                         else self._orig.transformed(
                             QTransform().rotate(self._rotation),
                             Qt.TransformationMode.SmoothTransformation))
        self.fit()   # после поворота подгоняем под окно (иначе съедет прокрутка)

    def set_scale(self, scale: float):
        self._scale = max(self._MIN, min(self._MAX, scale))
        self._apply()

    def zoom_by(self, factor: float):
        self.set_scale(self._scale * factor)

    def fit(self):
        vp = self.viewport().size()
        base = self._rotated
        if base.width() and base.height():
            s = min(vp.width() / base.width(),
                    vp.height() / base.height())
            self.set_scale(min(s, 1.0))  # по размеру, но не крупнее 100%

    def showEvent(self, e):
        super().showEvent(e)
        if not self._fitted:          # первичная подгонка, когда известен размер окна
            self._fitted = True
            self.fit()

    # -- события мыши на изображении -----------------------------------------
    def eventFilter(self, obj, ev):
        if obj is self._label:
            t = ev.type()
            if t == QEvent.Type.Wheel:
                self._wheel(ev); return True
            if t == QEvent.Type.MouseButtonPress:
                self._pan_start = ev.globalPosition()
                self.setCursor(Qt.CursorShape.ClosedHandCursor); return True
            if t == QEvent.Type.MouseMove and self._pan_start is not None:
                d = ev.globalPosition() - self._pan_start
                self._pan_start = ev.globalPosition()
                self.horizontalScrollBar().setValue(
                    self.horizontalScrollBar().value() - int(d.x()))
                self.verticalScrollBar().setValue(
                    self.verticalScrollBar().value() - int(d.y()))
                return True
            if t == QEvent.Type.MouseButtonRelease:
                self._pan_start = None
                self.setCursor(Qt.CursorShape.ArrowCursor); return True
        return super().eventFilter(obj, ev)

    def _wheel(self, ev):
        """Зум с сохранением точки под курсором."""
        p = ev.position()   # координаты внутри label (= координаты содержимого)
        hbar, vbar = self.horizontalScrollBar(), self.verticalScrollBar()
        vp_x, vp_y = p.x() - hbar.value(), p.y() - vbar.value()
        rel_x = p.x() / max(1, self._label.width())
        rel_y = p.y() / max(1, self._label.height())
        self.zoom_by(1.25 if ev.angleDelta().y() > 0 else 0.8)
        hbar.setValue(int(rel_x * self._label.width() - vp_x))
        vbar.setValue(int(rel_y * self._label.height() - vp_y))


class DetailWindow(QDialog, Ui_DetailWindow):

    data_saved = Signal()

    def __init__(self, parent: Optional['MainWindow'] = None, mode='edit'):  # type: ignore
        # Qt-родителя НЕ передаём (super().__init__(None)): окно с транзитным
        # родителем на Windows считается "owned" и не получает собственную кнопку
        # на панели задач, а также не разворачивается корректно. Логическая ссылка
        # на главное окно хранится отдельно в self._parent (см. ниже).
        super().__init__(None)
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

        # Фон scrollArea_test совпадает с основным фоном приложения.
        # Используем #id-селектор: в Qt он применяется ТОЛЬКО к виджету с этим именем,
        # и не каскадирует к дочерним виджетам (GroupBox, Line, TextEdit и т.д.).
        if hasattr(self, 'scrollArea_test'):
            self.scrollArea_test.setStyleSheet(
                f"QScrollArea#scrollArea_test {{ background-color: {AppStyle.BG_CARD}; border: none; }}"
            )
        if hasattr(self, 'scrollAreaWidgetContents_test'):
            self.scrollAreaWidgetContents_test.setStyleSheet(
                f"QWidget#scrollAreaWidgetContents_test {{ background-color: {AppStyle.BG_CARD}; }}"
            )

        self._parent = parent  # Переименовано, чтобы избежать конфликта с QDialog.parent
        self.mode = mode
        self.test_id: Optional[int] = None  # Для хранения ID записи из БД
        self._thread = None
        self._worker = None
        self._lock_held = False   # держим ли замок редактирования (test_locks)
        self._lock_timer = None   # QTimer для продления замка (пульс)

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
        
        # FIX v5: Раздел "Связанные испытания" теперь управляется ТОЛЬКО из карты испытаний.
        # Кнопки "Добавить" и "Удалить" убраны — таблица read-only.
        # if hasattr(self, 'btnAddLink'):
        #     self.btnAddLink.clicked.connect(self.on_add_link_clicked)
        # if hasattr(self, 'btnRemoveLink'):
        #     self.btnRemoveLink.clicked.connect(self.on_remove_link_clicked)
        
        # Кнопка "Карта испытаний"
        if hasattr(self, 'btnTestMap'):
            self.btnTestMap.clicked.connect(self.on_test_map_clicked)
        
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
            self.tableWidgetSpec.horizontalHeader().resizeSection(1, 450)
            self.tableWidgetSpec.horizontalHeader().resizeSection(2, 120)
            self.tableWidgetSpec.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)  # Растягиваем "Наименование" # type: ignore
            self._setup_table_selection(self.tableWidgetSpec)  # Делегат — выравнивание не теряется после загрузки
        
        if hasattr(self, 'tableWidget'):  # Таблица в табе "Испытание" - "Входной контроль"
            self.tableWidget.setColumnCount(2)  # Установка 2 столбцов
            self.tableWidget.setRowCount(5)  # Установка 4 строк
            self.tableWidget.setHorizontalHeaderLabels(["Pисп =", "Pисп ="])  # Заголовки столбцов
            self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка столбцов равномерно
            self.setup_table_properties(self.tableWidget)  # Вызов настройки свойств
            self.tableWidget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        if hasattr(self, 'tableWidget_2'): # Таблица в табе "Испытание" - "Промежуточный контроль"
            self.tableWidget_2.setColumnCount(2)  # Установка 2 столбцов
            self.tableWidget_2.setRowCount(5)  # Установка 4 строк
            self.tableWidget_2.setHorizontalHeaderLabels(["Pисп =", "Pисп ="])  # Заголовки столбцов
            self.tableWidget_2.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка столбцов равномерно
            self.setup_table_properties(self.tableWidget_2)  # Вызов настройки свойств
            self.tableWidget_2.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        if hasattr(self, 'tableWidget_3'): # Таблица в табе "Испытание" - "Выходной контроль"
            self.tableWidget_3.setColumnCount(2)  # Установка 2 столбцов
            self.tableWidget_3.setRowCount(5)  # Установка 4 строк
            self.tableWidget_3.setHorizontalHeaderLabels(["Pисп =", "Pисп ="])  # Заголовки столбцов
            self.tableWidget_3.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Растяжка столбцов равномерно
            self.setup_table_properties(self.tableWidget_3)  # Вызов настройки свойств
            self.tableWidget_3.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        if hasattr(self, 'tableWidget_4'): # Таблица в табе "Испытание" - "Циклы"
            self.tableWidget_4.setRowCount(2)
            self.tableWidget_4.setColumnCount(5)
            self.tableWidget_4.setHorizontalHeaderLabels(
                ["Левый прямой", "Левый реверс", "Правый прямой", "Правый реверс",
                 "Одновременное нагружение:\nлевый прямой + правый прямой"])
            self.tableWidget_4.setVerticalHeaderLabels(["Перепад давления","Количество циклов"])
            h4 = self.tableWidget_4.horizontalHeader()
            for c in range(4):  # Первые 4 столбца — одинаковой фиксированной ширины
                h4.setSectionResizeMode(c, QHeaderView.ResizeMode.Stretch)
                # h4.resizeSection(c, 180)
            h4.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)  # 5-й забирает остаток — выходит шире
            self.tableWidget_4.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)  # Высота строк по содержимому — как у остальных таблиц
            self.tableWidget_4.horizontalHeader().setFixedHeight(48)  # Под 2-строчный заголовок 5-го столбца
            self.tableWidget_4.verticalHeader().setFixedWidth(200)  # Ширина достаточная для "Перепад давления (при ресурсе)"
            self._setup_table_selection(self.tableWidget_4)  # Делегат — выравнивание не теряется после загрузки
            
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
            
            header.resizeSection(0, 150)   # Обозначение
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
            # Комфортный минимальный размер таблицы оснастки: раздел "Тип управления"
            # находится рядом (отдельным блоком), поэтому таблице задаём разумный минимум.
            self.tableWidgetEquipment.setMinimumWidth(560)
            self.tableWidgetEquipment.setMinimumHeight(200)

        # Раздел "Тип управления" (создан в detail_window.ui, отдельным блоком рядом с оснасткой).
        # Радиокнопки внутри groupBoxControlType взаимоисключающие автоматически.
        if hasattr(self, 'radioHandle'):
            for rb in (self.radioHandle, self.radioGearbox,
                       self.radioElectric, self.radioPneumatic):
                rb.toggled.connect(self._update_control_type_fields)
            # Начальное состояние — тип не выбран, зависимые поля отключены,
            # в полях серым цветом показывается placeholder "Информации нет".
            self._update_control_type_fields()

         # Таблицы "Испытание на функционирование" — входной и выходной контроль момента
        if hasattr(self, 'tableWidgetTorqueInput'):
            t = self.tableWidgetTorqueInput
            t.setColumnCount(4)
            t.setHorizontalHeaderLabels([
                "Подача\nсреды",
                "Перепад\nдавления, МПа",
                "Расчётный момент\nкручения, Н·м",
                "Фактический момент\nкручения, Н·м",
            ])
            h = t.horizontalHeader()
            h.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            h.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
            h.setMinimumSectionSize(80)
            t.setWordWrap(True)
            self._setup_table_selection(t)

        if hasattr(self, 'tableWidgetTorqueOutput'):
            t = self.tableWidgetTorqueOutput
            t.setColumnCount(3)
            t.setHorizontalHeaderLabels([
                "Подача\nсреды",
                "Расчётный момент\nкручения, Н·м",
                "Фактический момент\nкручения, Н·м",
            ])
            h = t.horizontalHeader()
            h.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            h.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
            h.setMinimumSectionSize(80)
            t.setWordWrap(True)
            self._setup_table_selection(t)

        # Подключение статусных меток к радиокнопкам герметичности (все три блока)
        for _suffix in ('input', 'intermediate', 'output'):
            self._setup_seal_status(_suffix)
        self._setup_resource_status()

        # Выпадающие списки "Узел отказа" и "На каком цикле" с добавлением вариантов
        self._setup_failure_combos()

        # Комбобоксы "Узел дефекта" / "Категория дефекта" (2 пары, вкладка Результат)
        self._setup_defect_combos()

        # Настройка в зависимости от режима
        if mode == "view":
            self._mode_label = "Режим просмотра"
            self.setWindowTitle("Детали испытания — Режим просмотра")
            self._set_read_only()
        elif mode == "edit":
            self._mode_label = "Режим редактирования"
            self.setWindowTitle("Детали испытания — Режим редактирования")
            self.btnOK.setText("Сохранить")
        else:  # add
            self._mode_label = "Режим добавления"
            self.setWindowTitle("Детали испытания — Режим добавления")
            self.btnOK.setText("Принять")
            today = QDate.currentDate()
            if hasattr(self, 'dateEditStart'):
                self.dateEditStart.setDate(today)
            if hasattr(self, 'dateEditEnd'):
                self.dateEditEnd.setDate(today)

        # Подключение кнопок Принять / Отмена
        # ВАЖНО: btnOK подключён ТОЛЬКО к on_accept_clicked — он сам решает закрывать или нет
        self.btnOK.clicked.connect(self.on_accept_clicked)
        # НЕ подключаем self.btnOK.clicked.connect(self.accept) — это вызывало двойное сохранение
        self.btnCancel.clicked.connect(self.on_cancel_clicked_with_confirm)

        # Отключаем autoDefault: QDialog по умолчанию перехватывает Enter и кликает
        # кнопку-по-умолчанию — это закрывало окно при нажатии Enter в любом поле.
        self.btnOK.setDefault(False)
        self.btnOK.setAutoDefault(False)
        if hasattr(self, 'btnCancel'):
            self.btnCancel.setDefault(False)
            self.btnCancel.setAutoDefault(False)

        self.spinBoxTemp.setEnabled(self.checkBoxHeat.isChecked())
        self.checkBoxHeat.stateChanged.connect(self.toggle_temp_field)
        
        self.lineEditResource.setEnabled(self.checkBoxResource.isChecked()) # Отключаем ввод ресурса, если галочка не стоит
        self.checkBoxResource.toggled.connect(self.toggle_resource_input)
        
        if hasattr(self, 'btnAddObject'):
            self.btnAddObject.clicked.connect(self.add_spec_row)
            if hasattr(self, 'btnDeleteObject'):
                self.btnDeleteObject.clicked.connect(self.on_delete_object_clicked)

        # Первая группа фото — сетка миниатюр, клик=превью, двойной клик=полное фото
        if hasattr(self, 'btnAddConstructionPhoto') and hasattr(self, 'listWidgetPhotos'):
            self._setup_photo_widget(self.listWidgetPhotos, self.labelConstructionPreview)
            self.btnAddConstructionPhoto.clicked.connect(
                lambda: self.add_photos(self.btnAddConstructionPhoto, self.listWidgetPhotos))
            if hasattr(self, 'btnDeleteConstructionPhoto'):
                self.btnDeleteConstructionPhoto.clicked.connect(
                    lambda: self.delete_photo(self.listWidgetPhotos))

        # Вторая группа фото
        if hasattr(self, 'btnAddResultPhoto') and hasattr(self, 'listWidgetPhotos_2'):
            self._setup_photo_widget(self.listWidgetPhotos_2, self.labelResultPreview)
            self.btnAddResultPhoto.clicked.connect(
                lambda: self.add_photos(self.btnAddResultPhoto, self.listWidgetPhotos_2))
            if hasattr(self, 'btnDeleteResultPhoto'):
                self.btnDeleteResultPhoto.clicked.connect(
                    lambda: self.delete_photo(self.listWidgetPhotos_2))

        # Кнопка генерации отчёта PDF
        if hasattr(self, 'btnGenerateReport'):
            self.btnGenerateReport.clicked.connect(self.generate_report)
        
        # ESC — обрабатывается в keyPressEvent
    
        # Заполнение списков пользователями
        self._load_users_to_combobox(self.comboBoxIssuedBy)
        self._load_users_to_combobox(self.comboBoxConductedBy)

        # FIX #4: окно испытания открывается поверх карты испытаний.
        # Window flags устанавливаются один раз — дублирующий вызов убран.
        # Window (а не Dialog) — чтобы окно получало собственную кнопку на панели
        # задач и отображалось отдельной миниатюрой при наведении на иконку.
        # Minimize-хинт добавлен, т.к. у полноценного окна он нужен.
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowMaximizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        # Открываем окно развёрнутым на весь экран. Состояние задаём ДО первого
        # показа — тогда .show() у вызывающего кода сразу покажет окно
        # максимизированным. resize/move выше задают "нормальный" размер, к
        # которому окно вернётся, если пользователь свернёт из максимизации.
        # (Отложенный showMaximized через QTimer на Windows выставлял только бит
        # состояния, но не реальную геометрию — окно оставалось маленьким.)
        self.setWindowState(Qt.WindowState.WindowMaximized)
        # ВНИМАНИЕ: раньше здесь стоял self.installEventFilter(self), а eventFilter
        # на WindowActivate вызывал raise_()/activateWindow(). Это создавало петлю
        # обратной связи (активация → raise_ → активация → ...), которая при смене
        # темы намертво вешала приложение. Окно и так открывается поверх родителя
        # за счёт parent=self + Qt.Dialog — фильтр не нужен. НЕ возвращать.

    def _spawn_photo_worker(self, paths, list_widget: QListWidget, button: Optional[QPushButton] = None):
        """Грузит миниатюры фото в ФОНОВОМ потоке и добавляет их в list_widget по мере
        готовности. GUI не блокируется — окно открывается сразу, картинки «доезжают»
        следом. Используется и при добавлении фото, и при открытии карточки.

        Ссылки на поток/воркер держим в списках, чтобы их не собрал сборщик мусора до
        завершения (в отличие от старого одиночного self._thread, который перетирался
        при параллельной загрузке двух списков)."""
        preview_label = getattr(self, "_preview_labels", {}).get(list_widget)

        paths = [p for p in paths if p]
        if not paths:
            self._set_photo_status(preview_label, "Фото отсутствует")
            if button is not None:
                button.setEnabled(True)
            return

        if not hasattr(self, "_photo_threads"):
            self._photo_threads = []
            self._photo_workers = []

        total = len(paths)
        self._set_photo_status(preview_label, f"Загрузка фото… 0/{total}")

        thread = QThread()
        worker = ImageProcessorWorker(paths)
        worker.moveToThread(thread)
        thread.started.connect(worker.process_images)
        worker.image_ready.connect(
            lambda image, filename, path: self._on_thumbnail_ready(image, filename, path, list_widget))
        # Счётчик прогресса в label-превью (растёт по мере поступления миниатюр).
        progress = {"n": 0}

        def _on_progress(*_):
            progress["n"] += 1
            self._set_photo_status(preview_label, f"Загрузка фото… {progress['n']}/{total}")
        worker.image_ready.connect(_on_progress)

        def _on_done():
            cnt = list_widget.count()
            if cnt == 0:
                self._set_photo_status(preview_label, "Файлы фото недоступны")
            else:
                self._set_photo_status(preview_label, f"Фото: {cnt} — выберите для просмотра")
        worker.finished.connect(_on_done)

        worker.finished.connect(thread.quit)
        if button is not None:
            button.setEnabled(False)
            thread.finished.connect(lambda: button.setEnabled(True))

        self._photo_threads.append(thread)
        self._photo_workers.append(worker)
        thread.start()

    def _on_thumbnail_ready(self, image: QImage, filename: str, path: str, list_widget: QListWidget):
        """Слот в ГЛАВНОМ потоке: конвертирует потокобезопасный QImage в QPixmap/QIcon
        (это дёшево и безопасно только здесь) и добавляет миниатюру в список."""
        icon = QIcon(QPixmap.fromImage(image))
        self.add_thumbnail_item(icon, filename, path, list_widget)

    def add_photos(self, button: QPushButton, list_widget: QListWidget):
        """Открывает диалог выбора файлов и запускает обработку в фоне."""
        filepaths, _ = QFileDialog.getOpenFileNames(self, "Выберите изображения", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if not filepaths:
            return
        # Фото лежат на сетевом сервере. Если выбрали через подключённый диск (Z:\),
        # переводим путь в UNC (\\server\share\...) — иначе на других машинах не откроется.
        filepaths = [to_unc_path(p) for p in filepaths]
        self._spawn_photo_worker(filepaths, list_widget, button=button)

    def on_add_methodology(self): # Добавляет методику
        name, ok = QInputDialog.getText(self, "Новая методика", "Введите название методики:")
        if ok and name.strip():
            self._parent.db.add_methodology(name.strip())  # type: ignore[attr-defined]
            self.comboBoxTestMethodology.addItem(name.strip())
            self.comboBoxTestMethodology.setCurrentText(name.strip())
    
    def _setup_photo_widget(self, list_widget: QListWidget, preview_label: QLabel):
        """Настраивает QListWidget как сетку миниатюр с превью и открытием полного фото"""
        list_widget.setViewMode(QListWidget.ViewMode.IconMode)
        list_widget.setIconSize(QSize(110, 100))
        list_widget.setGridSize(QSize(130, 140))
        list_widget.setResizeMode(QListWidget.ResizeMode.Adjust)
        list_widget.setMovement(QListWidget.Movement.Static)
        list_widget.setWordWrap(True)
        list_widget.setSpacing(4)
        list_widget.setStyleSheet(f"""
            QListWidget {{ background: {AppStyle.INPUT_BG}; border: 1px solid {AppStyle.BORDER}; border-radius: 4px; }}
            QListWidget::item {{ border-radius: 4px; padding: 2px; }}
            QListWidget::item:selected {{ background: {AppStyle.SELECTION}; border: 1px solid {AppStyle.ACCENT_LIGHT}; }}
            QListWidget::item:hover {{ background: {AppStyle.MENU_HOVER}; }}
        """)
        # Клик — превью справа
        list_widget.currentItemChanged.connect(
            lambda cur, prev: self.display_photo(cur, prev, preview_label))
        # Двойной клик — открыть полностью
        list_widget.itemDoubleClicked.connect(self.open_full_photo)

        # Связь "список миниатюр → его label-превью": нужна, чтобы показывать статус
        # загрузки фото (маркер) в этом же label до выбора конкретной картинки.
        if not hasattr(self, "_preview_labels"):
            self._preview_labels = {}
        self._preview_labels[list_widget] = preview_label
        self._set_photo_status(preview_label, "Фото отсутствует")

    def _set_photo_status(self, label: Optional[QLabel], text: str):
        """Показывает крупным шрифтом текст-маркер в label-превью (нет фото / загрузка /
        количество). При выборе миниатюры display_photo перекроет текст картинкой."""
        if not label:
            return
        f = label.font()
        f.setPointSize(14)
        label.setFont(f)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setText(text)

    def open_full_photo(self, item: QListWidgetItem):
        """Двойной клик — открывает фото в полный размер во ВСТРОЕННОМ окне.

        Раньше открывали через системный просмотрщик (QDesktopServices/ShellExecute),
        но это зависит от файловых ассоциаций Windows: на офисных машинах у .jpeg
        часто нет ассоциации → ShellExecute падает с ошибкой 31 (SE_ERR_NOASSOC) и
        в собранной версии «ничего не происходит». QPixmap читает изображение сам
        (тот же путь уже грузится для превью), поэтому формат/ассоциации не важны.
        """
        if not item:
            return
        # Обрезаем случайные пробелы/переводы строки (могли попасть в путь при
        # старом сохранении через '\n').
        path = (item.data(Qt.ItemDataRole.UserRole) or "").strip()
        if not path:
            QMessageBox.warning(self, "Нет пути", "У этого фото не задан путь к файлу.")
            return
        pixmap = QPixmap(path)
        if pixmap.isNull():
            if not os.path.exists(path):
                QMessageBox.warning(self, "Файл не найден", f"Файл не найден:\n{path}")
            else:
                QMessageBox.warning(self, "Не удалось открыть",
                                    f"Не удалось прочитать изображение:\n{path}")
            return
        self._show_photo_dialog(pixmap, os.path.basename(path))

    def _show_photo_dialog(self, pixmap: QPixmap, title: str):
        """Окно с фото: зум (колесо/кнопки) и панорама (перетаскивание)."""
        dlg = QDialog(self)
        dlg.setWindowTitle(title)
        dlg.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        viewer = _PhotoViewer(pixmap, dlg)

        bar = QHBoxLayout()
        b_out = QPushButton("−")
        b_in = QPushButton("+")
        b_100 = QPushButton("100%")
        b_fit = QPushButton("По размеру")
        b_rccw = QPushButton("↺ 90°")   # против часовой
        b_rcw = QPushButton("↻ 90°")    # по часовой
        for b in (b_out, b_in, b_100, b_fit, b_rccw, b_rcw):
            b.setFixedHeight(28)
            bar.addWidget(b)
        bar.addStretch(1)
        bar.addWidget(QLabel("Колесо мыши — масштаб · перетаскивание — перемещение"))
        b_out.clicked.connect(lambda: viewer.zoom_by(0.8))
        b_in.clicked.connect(lambda: viewer.zoom_by(1.25))
        b_100.clicked.connect(lambda: viewer.set_scale(1.0))
        b_fit.clicked.connect(viewer.fit)
        b_rccw.clicked.connect(lambda: viewer.rotate(-90))
        b_rcw.clicked.connect(lambda: viewer.rotate(90))

        layout.addLayout(bar)
        layout.addWidget(viewer, 1)

        screen = QApplication.primaryScreen().availableGeometry()
        dlg.resize(int(screen.width() * 0.8), int(screen.height() * 0.8))
        dlg.exec()

    def add_thumbnail_item(self, icon: QIcon, filename: str, path: str, list_widget: QListWidget):
        """Добавляет миниатюру в QListWidget — сетка иконок"""
        # Обрезаем длинное имя файла для подписи
        display_name = filename if len(filename) <= 20 else filename[:17] + "..."
        item = QListWidgetItem(icon, display_name)
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setToolTip(filename)  # Полное имя — в тултипе
        item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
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
    
    def showEvent(self, event):
        """При показе окна перекрашиваем системный заголовок под текущую тему."""
        super().showEvent(event)
        if not getattr(self, '_titlebar_themed', False):
            AppStyle.apply_native_titlebar(self)
            self._titlebar_themed = True

    def toggle_resource_input(self, checked):    # Включает/отключает ввод ресурса в зависимости от галочки в spinboxResource
        self.lineEditResource.setEnabled(checked)

    # ────────────────────────────────────────────────
    # Раздел "Тип управления" (вкладка "Оснастка и др.")
    # Виджеты создаются в detail_window.ui; здесь — только логика активации полей.
    # ────────────────────────────────────────────────
    def _update_control_type_fields(self, *args):
        """Включает/выключает зависимые поля раздела «Тип управления»
        в зависимости от выбранного типа управления:
        - «Модель» — для редуктора, электро- и пневмопривода;
        - «Усилие при перестановке» и «Усилие для момента срыва» — только для редуктора;
        - «Время открытия» и «Время закрытия затвора» — для редуктора, электро- и пневмопривода."""
        if not hasattr(self, 'radioGearbox'):
            return
        is_gearbox   = self.radioGearbox.isChecked()
        is_electric  = self.radioElectric.isChecked()
        is_pneumatic = self.radioPneumatic.isChecked()

        # «Модель» — для редуктора, электро- и пневмопривода
        model_enabled = is_gearbox or is_electric or is_pneumatic
        # Усилия — только для редуктора
        force_enabled = is_gearbox
        # Время открытия/закрытия — для редуктора, электро- и пневмопривода
        time_enabled  = is_gearbox or is_electric or is_pneumatic

        for w in (self.labelControlModel, self.lineEditControlModel):
            w.setEnabled(model_enabled)
        for w in (self.labelForceMove, self.lineEditForceMove,
                  self.labelForceBreak, self.lineEditForceBreak):
            w.setEnabled(force_enabled)
        for w in (self.labelOpenTime, self.lineEditOpenTime,
                  self.labelCloseTime, self.lineEditCloseTime):
            w.setEnabled(time_enabled)

    def _set_read_only(self):
        """Переводит все поля и кнопки в режим только для чтения (view mode)"""

        # Поля ввода — только чтение
        for name in ['lineEditDN', 'lineEditPN', 'lineEditTestName', 'lineEditModifiedBy',
                     'lineEditResource',
                     'lineEditControlModel', 'lineEditForceMove',
                     'lineEditForceBreak', 'lineEditOpenTime', 'lineEditCloseTime']:
            w = getattr(self, name, None)
            if w: w.setReadOnly(True)

        # Тип управления — запретить смену типа (поля остаются read-only, но читаемыми)
        for name in ['radioHandle', 'radioGearbox', 'radioElectric', 'radioPneumatic']:
            w = getattr(self, name, None)
            if w: w.setEnabled(False)

        # Текстовые поля — только чтение
        for name in ['textEditGoal', 'textEditConstruction', 'textEditTasks',
                     'textEditAnalysis', 'textEditConclusion']:
            w = getattr(self, name, None)
            if w: w.setReadOnly(True)

        # Виджеты — отключить
        for name in ['comboBoxTestType', 'comboBoxTestMethodology', 'comboBoxStatus',
                     'comboBoxIssuedBy', 'comboBoxConductedBy',
                     'comboBoxDefectNode_1', 'comboBoxDefectCategory_1',
                     'comboBoxDefectNode_2', 'comboBoxDefectCategory_2',
                     'checkBoxResource', 'checkBoxHeat', 'spinBoxTemp',
                     'dateEditStart', 'dateEditEnd', 'dateEditLastModified',
                     'checkBoxTorqueTest',
                     'comboBoxFailureNode', 'lineEditFailureCycle']:
            w = getattr(self, name, None)
            if w: w.setEnabled(False)

        # Таблицы — запретить редактирование
        for name in ['tableWidgetSpec', 'tableWidget', 'tableWidget_2', 'tableWidget_3',
                     'tableWidget_4', 'tableWidgetEquipment',
                     'tableWidgetTorqueInput', 'tableWidgetTorqueOutput']:
            w = getattr(self, name, None)
            if w: w.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        # Радиокнопки герметичности и ресурса — запретить изменение
        _radio_names = []
        for _sfx in ('input', 'intermediate', 'output'):
            _radio_names += [
                f'radioButtonClosurePassed_{_sfx}', f'radioButtonClosureFailed_{_sfx}',
                f'radioButtonClosureNotTested_{_sfx}',
                f'radioButtonExternalPassed_{_sfx}', f'radioButtonExternalFailed_{_sfx}',
                f'radioButtonExternalNotTested_{_sfx}',
            ]
        _radio_names += ['radioButtonResourcePassed', 'radioButtonResourceFailed',
                         'radioButtonResourceNotTested']
        for _name in _radio_names:
            _w = getattr(self, _name, None)
            if _w:
                _w.setEnabled(False)

        # ВСЕ кнопки действий — отключить (включая btnOK и btnCancel в режиме view)
        for name in ['btnOK', 'btnCancel',
                     'btnAddObject', 'btnDeleteObject',
                     'btnAddConstructionPhoto', 'btnDeleteConstructionPhoto',
                     'btnAddResultPhoto', 'btnDeleteResultPhoto',
                     'btnAddLink', 'btnRemoveLink',
                     'btnAddEquipment', 'btnRemoveEquipment',
                     'btnAddRowInput', 'btnRemoveRowInput',
                     'btnAddRowOutput', 'btnRemoveRowOutput',
                     'btnAddMethodology']:
            w = getattr(self, name, None)
            if w: w.setEnabled(False)

    # ------------------------------------------------------------------
    #  Блокировка одновременного редактирования (вариант Б: warn + read-only)
    # ------------------------------------------------------------------
    def _current_fio(self) -> str:
        try:
            return (self._parent.user or {}).get('fio', '') or ''
        except Exception:
            return ''

    def try_lock_for_edit(self):
        """Вызывается после установки test_id в режиме edit. Пытается занять
        запись. Если занята другим — предупреждаем и переводим окно в режим
        только чтения. Иначе держим замок и продлеваем его пульсом."""
        db = getattr(self._parent, 'db', None)
        if not db or not self.test_id or self.mode != 'edit':
            log(f"[LOCK] try_lock SKIP: db={bool(db)} test_id={self.test_id} mode={self.mode}")
            return
        fio = self._current_fio()
        holder = db.acquire_test_lock(self.test_id, fio)
        log(f"[LOCK] try_lock test_id={self.test_id} me='{fio}' -> holder='{holder}'")
        if holder:
            QMessageBox.warning(
                self, "Запись занята",
                f"Эту запись сейчас редактирует: {holder}.\n\n"
                f"Она открыта в режиме «только чтение» — сохранить изменения нельзя.")
            self.mode = "view"                 # чтобы closeEvent не переспрашивал
            self.setWindowTitle("Детали испытания — Только чтение (занято)")
            self._set_read_only()
            self._lock_held = False
            return
        # Замок наш — продлеваем раз в минуту и снимаем при закрытии.
        self._lock_held = True
        self._lock_timer = QTimer(self)
        self._lock_timer.setInterval(60_000)
        self._lock_timer.timeout.connect(self._refresh_lock)
        self._lock_timer.start()
        self.finished.connect(self._release_lock)

    def _refresh_lock(self):
        db = getattr(self._parent, 'db', None)
        if self._lock_held and db and self.test_id:
            try:
                db.refresh_test_lock(self.test_id, self._current_fio())
            except Exception:
                pass

    def _release_lock(self, *_):
        db = getattr(self._parent, 'db', None)
        if self._lock_held and db and self.test_id:
            try:
                db.release_test_lock(self.test_id, self._current_fio())
            except Exception:
                pass
        self._lock_held = False
        if self._lock_timer:
            self._lock_timer.stop()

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

    def _setup_table_selection(self, table):
        """Центрирование через делегат + сброс выделения при потере фокуса.
        Делегат переопределяет выравнивание независимо от TextAlignmentRole у item."""
        from PySide6.QtWidgets import QStyledItemDelegate
        from PySide6.QtCore import Qt

        class _CenterDelegate(QStyledItemDelegate):
            def initStyleOption(self, option, index):
                super().initStyleOption(option, index)
                # Принудительно центрируем — перекрываем любое выравнивание у QTableWidgetItem
                option.displayAlignment = Qt.AlignmentFlag.AlignCenter

            def paint(self, painter, option, index):
                option2 = option.__class__(option)
                option2.displayAlignment = Qt.AlignmentFlag.AlignCenter
                super().paint(painter, option2, index)

        for col in range(table.columnCount()):
            table.setItemDelegateForColumn(col, _CenterDelegate(table))
        table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        table.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        orig = table.focusOutEvent
        def _focus_out(event, _orig=orig, _t=table):
            _t.clearSelection()
            _orig(event)
        table.focusOutEvent = _focus_out

    def _setup_seal_status(self, suffix: str):
        """Связывает статус-лейбл с результатами двух пар радиокнопок герметичности.

        В Qt все QRadioButton внутри одного родительского виджета автоматически
        конкурируют друг с другом. Чтобы группы «затвор» и «к внешней среде»
        работали независимо, создаём явные QButtonGroup.
        """
        label_names = {
            'input': 'labelInputStatus',
            'intermediate': 'labelIntermediateStatus',
            'output': 'labelOutputStatus',
        }
        label     = getattr(self, label_names.get(suffix, ''), None)
        rb_cp     = getattr(self, f'radioButtonClosurePassed_{suffix}', None)
        rb_cf     = getattr(self, f'radioButtonClosureFailed_{suffix}', None)
        rb_cn     = getattr(self, f'radioButtonClosureNotTested_{suffix}', None)
        rb_ep     = getattr(self, f'radioButtonExternalPassed_{suffix}', None)
        rb_ef     = getattr(self, f'radioButtonExternalFailed_{suffix}', None)
        rb_en     = getattr(self, f'radioButtonExternalNotTested_{suffix}', None)

        if not all([label, rb_cp, rb_cf, rb_cn, rb_ep, rb_ef, rb_en]):
            return

        # assert сужает тип для статического анализатора (все переменные уже не None)
        assert label and rb_cp and rb_cf and rb_cn and rb_ep and rb_ef and rb_en

        # Разбиваем автогруппу Qt на две независимые эксклюзивные группы
        bg_closure = QButtonGroup(self)
        bg_closure.setExclusive(True)
        bg_closure.addButton(rb_cp)
        bg_closure.addButton(rb_cf)
        bg_closure.addButton(rb_cn)

        bg_external = QButtonGroup(self)
        bg_external.setExclusive(True)
        bg_external.addButton(rb_ep)
        bg_external.addButton(rb_ef)
        bg_external.addButton(rb_en)

        # По умолчанию — «Не проводилось»
        rb_cn.setChecked(True)
        rb_en.setChecked(True)

        def _update():
            closure = ('failed' if rb_cf.isChecked() else
                       'passed' if rb_cp.isChecked() else 'not_tested')
            external = ('failed' if rb_ef.isChecked() else
                        'passed' if rb_ep.isChecked() else 'not_tested')

            # Приоритет: «Не пройдено» > «Пройдено» > «Не проводилось»
            if closure == 'failed' or external == 'failed':
                label.setText('Не пройдено')
                label.setStyleSheet(
                    'color: #c62828; font-weight: bold;'
                    ' border: 2px solid #c62828; border-radius: 4px; padding: 2px 6px;'
                )
            elif closure == 'passed' or external == 'passed':
                label.setText('Пройдено')
                label.setStyleSheet(
                    'color: #2e7d32; font-weight: bold;'
                    ' border: 2px solid #2e7d32; border-radius: 4px; padding: 2px 6px;'
                )
            else:
                label.setText('Не проводилось')
                label.setStyleSheet(
                    'color: gray;'
                    ' border: 2px dashed gray; border-radius: 4px; padding: 2px 6px;'
                )

        for rb in (rb_cp, rb_cf, rb_cn, rb_ep, rb_ef, rb_en):
            rb.toggled.connect(_update)

        # Сохраняем группы — иначе GC их уничтожит и эксклюзивность сломается
        if not hasattr(self, '_seal_button_groups'):
            self._seal_button_groups: list = []
        self._seal_button_groups.extend([bg_closure, bg_external])

        _update()  # начальное состояние

    def _setup_resource_status(self):
        """Связывает labelResourceStatus с одной группой из 3 радиокнопок ресурса."""
        label       = getattr(self, 'labelResourceStatus', None)
        rb_passed   = getattr(self, 'radioButtonResourcePassed', None)
        rb_failed   = getattr(self, 'radioButtonResourceFailed', None)
        rb_not      = getattr(self, 'radioButtonResourceNotTested', None)

        if not all([label, rb_passed, rb_failed, rb_not]):
            return
        assert label and rb_passed and rb_failed and rb_not

        bg = QButtonGroup(self)
        bg.setExclusive(True)
        bg.addButton(rb_passed)
        bg.addButton(rb_failed)
        bg.addButton(rb_not)

        rb_not.setChecked(True)

        def _update():
            if rb_failed.isChecked():
                label.setText('Не пройдено')
                label.setStyleSheet(
                    'color: #c62828; font-weight: bold;'
                    ' border: 2px solid #c62828; border-radius: 4px; padding: 2px 6px;'
                )
            elif rb_passed.isChecked():
                label.setText('Пройдено')
                label.setStyleSheet(
                    'color: #2e7d32; font-weight: bold;'
                    ' border: 2px solid #2e7d32; border-radius: 4px; padding: 2px 6px;'
                )
            else:
                label.setText('Не проводилось')
                label.setStyleSheet(
                    'color: gray;'
                    ' border: 2px dashed gray; border-radius: 4px; padding: 2px 6px;'
                )

        for rb in (rb_passed, rb_failed, rb_not):
            rb.toggled.connect(_update)

        if not hasattr(self, '_seal_button_groups'):
            self._seal_button_groups: list = []
        self._seal_button_groups.append(bg)

        _update()

    def _setup_failure_combos(self):
        """Загружает варианты справочника 'Узел отказа' из БД и позволяет добавлять новые.

        Enter не закрывает окно: btnOK.setAutoDefault(False) установлен в __init__.
        lineEditFailureCycle — QLineEdit только для целых чисел (QIntValidator).
        """
        from PySide6.QtGui import QIntValidator

        db = getattr(self._parent, 'db', None) if self._parent else None

        # --- Целочисленный валидатор на lineEditFailureCycle ---
        le_cycle = getattr(self, 'lineEditFailureCycle', None)
        if le_cycle is not None:
            le_cycle.setValidator(QIntValidator(0, 999_999, self))

        # --- comboBoxFailureNode: загрузка вариантов из БД ---
        combo = getattr(self, 'comboBoxFailureNode', None)
        if combo is None:
            return

        combo.clear()
        combo.addItem('')  # пустой первый элемент
        if db:
            for val in db.get_combobox_options('failure_node'):
                combo.addItem(val)

        # --- подключаем Enter в поле ввода комбобокса к добавлению нового варианта ---
        line_edit = combo.lineEdit()
        if line_edit is not None:
            line_edit.returnPressed.connect(self._add_failure_node_item)

    def _add_failure_node_item(self):
        """Добавляет текущий текст comboBoxFailureNode в список, если его там ещё нет."""
        combo = getattr(self, 'comboBoxFailureNode', None)
        if combo is None:
            return
        line_edit = combo.lineEdit()
        if line_edit is None:
            return
        text = line_edit.text().strip()
        if not text:
            return

        existing_lower = [combo.itemText(i).lower() for i in range(combo.count())]
        if text.lower() in existing_lower:
            # Уже есть — синхронизируем индекс (на случай разного регистра)
            for i in range(combo.count()):
                if combo.itemText(i).lower() == text.lower():
                    combo.setCurrentIndex(i)
                    break
            return

        # Новый вариант — сохраняем в БД и добавляем в список
        db = getattr(self._parent, 'db', None) if self._parent else None
        if db:
            db.add_combobox_option('failure_node', text)
        combo.addItem(text)
        combo.setCurrentText(text)

    # ------------------------------------------------------------------
    # Дефектация: пары Node/Category (вкладка "Результат" → блок "Анализ")
    # ------------------------------------------------------------------

    def _setup_defect_combos(self):
        """Настраивает 2 пары Node/Category для дефектов.

        Поведение:
        - comboBoxDefectNode_*   : узлы из БД; Enter добавляет новый узел
        - comboBoxDefectCategory_*: категории только для выбранного узла; Enter добавляет
        - Popup принудительно шире самого комбобокса (длинные тексты видны полностью)
        """
        db = getattr(self._parent, 'db', None) if self._parent else None

        pairs: list[tuple] = [
            (getattr(self, 'comboBoxDefectNode_1', None),
             getattr(self, 'comboBoxDefectCategory_1', None)),
            (getattr(self, 'comboBoxDefectNode_2', None),
             getattr(self, 'comboBoxDefectCategory_2', None)),
        ]

        nodes: list[str] = db.get_defect_nodes() if db else []

        for node_cb, cat_cb in pairs:
            if node_cb is None or cat_cb is None:
                continue

            # --- Заполняем узлы ---
            node_cb.clear()
            node_cb.addItem('')
            for n in nodes:
                node_cb.addItem(n)

            # --- Широкий popup: устанавливаем минимальную ширину представления ---
            # view().parent() — это контейнер popup'а; setMinimumWidth на нём
            # позволяет popup'у вылезать за пределы самого комбобокса.
            for cb in (node_cb, cat_cb):
                cb.view().setMinimumWidth(460)

            # --- Зависимость: смена узла → перезагрузка категорий ---
            def _make_cat_loader(ncb, ccb):
                def _load_cats():
                    node = ncb.currentText().strip()
                    current_cat = ccb.currentText()
                    ccb.clear()
                    ccb.addItem('')
                    if db and node:
                        for cat in db.get_defect_categories(node):
                            if cat:  # пропускаем запись-заглушку пустой категории
                                ccb.addItem(cat)
                    # восстанавливаем ранее выбранную категорию если она осталась в списке
                    idx = ccb.findText(current_cat)
                    if idx >= 0:
                        ccb.setCurrentIndex(idx)
                return _load_cats

            loader = _make_cat_loader(node_cb, cat_cb)
            node_cb.currentTextChanged.connect(lambda _, _f=loader: _f())
            loader()  # начальное заполнение

            # --- Enter в Node: добавить новый узел ---
            def _make_node_adder(ncb, ccb):
                def _add_node():
                    le = ncb.lineEdit()
                    if le is None:
                        return
                    text = le.text().strip()
                    if not text:
                        return
                    # Уже есть?
                    if ncb.findText(text) >= 0:
                        ncb.setCurrentText(text)
                        return
                    if db:
                        db.add_defect_node(text)
                    ncb.addItem(text)
                    ncb.setCurrentText(text)
                    # Категорий у нового узла пока нет
                    ccb.clear()
                    ccb.addItem('')
                return _add_node

            node_le = node_cb.lineEdit()
            if node_le is not None:
                node_le.returnPressed.connect(_make_node_adder(node_cb, cat_cb))

            # --- Enter в Category: добавить новую категорию к текущему узлу ---
            def _make_cat_adder(ncb, ccb):
                def _add_cat():
                    le = ccb.lineEdit()
                    if le is None:
                        return
                    text = le.text().strip()
                    node = ncb.currentText().strip()
                    if not text or not node:
                        return
                    if ccb.findText(text) >= 0:
                        ccb.setCurrentText(text)
                        return
                    if db:
                        db.add_defect_category(node, text)
                    ccb.addItem(text)
                    ccb.setCurrentText(text)
                return _add_cat

            cat_le = cat_cb.lineEdit()
            if cat_le is not None:
                cat_le.returnPressed.connect(_make_cat_adder(node_cb, cat_cb))

    def align_table_cells_center_1(self, tableWidget):
        """Совместимость — теперь использует делегат"""
        if tableWidget:
            self._setup_table_selection(tableWidget)

    def setup_table_properties(self, tableWidget):
        if tableWidget:
            tableWidget.horizontalHeader().setVisible(False)  # Показ горизонтальных заголовков (было False, что скрывало их)
            tableWidget.verticalHeader().setVisible(True)  # Показ вертикальных заголовков (на всякий случай, по умолчанию True)
            tableWidget.verticalHeader().setFixedWidth(130)  # Фиксированная ширина вертикальных заголовков
            tableWidget.setWordWrap(True)  # Включение переноса слов
            tableWidget.setTextElideMode(Qt.TextElideMode.ElideNone)  # Отключение усечения текста
            name_of_vertical_header = [
                "Левый прямой",
                "Левый реверс",
                "Правый прямой",
                "Правый реверс"
            ]
            for row in range(len(name_of_vertical_header)):  # Цикл по 4 заголовкам
                item = QTableWidgetItem(name_of_vertical_header[row])  # Создание элемента заголовка
                tableWidget.setVerticalHeaderItem(row + 1, item)  # Установка для строк 0-3
            # Строка 0 — служебная: сюда вводится ДАВЛЕНИЕ ЗАМЕРА (Pисп) для каждого из
            # двух столбцов (низкое/высокое), а не результат по направлению. Раньше строка
            # была без подписи (показывался просто номер "1") — непонятно, что туда вводить.
            tableWidget.setVerticalHeaderItem(0, QTableWidgetItem("Pисп ="))
            tableWidget.resizeRowsToContents()  # Авторазмер строк по содержимому
            # Вычисляем минимальную высоту чтобы все строки были видны без внутреннего скроллбара.
            # resizeRowsToContents() — синхронная операция, высоты строк корректны уже здесь.
            _min_h = 4  # рамка
            for _r in range(tableWidget.rowCount()):
                _min_h += max(tableWidget.rowHeight(_r), 28)
            tableWidget.setMinimumHeight(_min_h)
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
        # report_worker.generate_report_async() строит PDF в фоновом потоке — при
        # синхронной генерации на UI-потоке Windows считала окно "не отвечает" и
        # рисовала поверх него мерцающее окно перерисовки на время вёрстки.
        from report_data import DataCollector
        from report_worker import generate_report_async
        if self._parent and hasattr(self._parent, 'get_seq_num_for_record') and hasattr(self._parent, 'generate_formatted_number') and self.test_id is not None:
            report_data = DataCollector.collect_from_window(self)
            if report_data:
                date_start = self.dateEditStart.date().toString("yyyy-MM-dd") if hasattr(self, 'dateEditStart') and self.dateEditStart else ""
                year = date_start[:4] if date_start else ""
                seq_num = self._parent.get_seq_num_for_record(self.test_id, year) if year else 0
                formatted_num = self._parent.generate_formatted_number(date_start, seq_num) if date_start and seq_num else ""
                if formatted_num:
                    report_data["header"]["protocol_num"] = formatted_num
            file_path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", QDir.homePath(), "PDF files (*.pdf)")
            if file_path and report_data:
                # Результат (готово/ошибка + путь к файлу) показывает само окно
                # прогресса ReportProgressDialog — отдельный QMessageBox не нужен.
                generate_report_async(self, report_data, file_path)
    
    def _load_users_to_combobox(self, combo: 'QComboBox'): # Заполняет QComboBox ФИО из таблицы users
        if not self._parent or not hasattr(self._parent, 'db'):
            return
        combo.clear()
        query = QSqlQuery(self._parent.db.db)
        # Только активные — архивные не предлагаем для новых назначений
        # (в старых записях их ФИО остаётся текстом и никуда не девается).
        query.exec("SELECT fio FROM users WHERE active = TRUE ORDER BY fio")
        while query.next():
            combo.addItem(query.value(0))
    
    def on_accept_clicked(self):
        print("КНОПКА 'ПРИНЯТЬ' НАЖАТА!")
        if not self._parent or not hasattr(self._parent, 'user'):
            return

        # === ВАЛИДАЦИЯ ОБЯЗАТЕЛЬНЫХ ПОЛЕЙ ===
        errors = []
        if hasattr(self, 'lineEditTestName') and not self.lineEditTestName.text().strip():
            errors.append("• Название испытания")
        if hasattr(self, 'lineEditDN') and not self.lineEditDN.text().strip():
            errors.append("• DN (диаметр)")
        if hasattr(self, 'lineEditPN') and not self.lineEditPN.text().strip():
            errors.append("• PN (давление)")
        if hasattr(self, 'dateEditStart'):
            if self.dateEditStart.date() == QDate(2000, 1, 1) or not self.dateEditStart.date().isValid():
                errors.append("• Дата начала")

        if errors:
            QMessageBox.warning(
                self, "Заполните обязательные поля",
                "Следующие поля обязательны для заполнения:\n\n" + "\n".join(errors)
            )
            return  # Не сохраняем, не закрываем

        # === АВТОЗАПОЛНЕНИЕ СЛУЖЕБНЫХ ПОЛЕЙ ===
        current_user = self._parent.user['fio']
        current_data = QDateTime.currentDateTime()
        if hasattr(self, 'dateEditLastModified'):
            self.dateEditLastModified.setDateTime(current_data)
        if hasattr(self, 'lineEditModifiedBy'):
            self.lineEditModifiedBy.setText(current_user)

        # === СОХРАНЕНИЕ ===
        self._parent.save_dialog_data(self)
        self.accept()  # Закрываем только после успешной валидации и сохранения

    def update_window_title(self):
        """Обновляет заголовок: Детали испытания №XX-XXX  Название — Режим"""
        num  = ""
        name = ""
        dn   = ""
        pn   = ""
        if hasattr(self, 'label_num_exp'):
            raw = self.label_num_exp.text()
            num = raw.replace("Испытание №", "").replace("Испытание № ", "").strip()
            if num in ("(новое)", ""):
                num = ""
        if hasattr(self, 'lineEditTestName'):
            name = self.lineEditTestName.text().strip()
        if hasattr(self, 'lineEditDN'):
            dn = self.lineEditDN.text().strip()
        if hasattr(self, 'lineEditPN'):
            pn = self.lineEditPN.text().strip()

        spec = "  ".join(filter(None, [f"DN{dn}" if dn else "", f"PN{pn}" if pn else ""]))
        parts = [p for p in [f"№{num}" if num else "", name, spec] if p]
        detail = "  ".join(parts)
        mode_label = getattr(self, '_mode_label', '')
        if detail:
            self.setWindowTitle(f"Детали испытания  {detail} — {mode_label}")
        else:
            self.setWindowTitle(f"Детали испытания — {mode_label}")

    def update_test_number_display(self, test_number: Optional[str] = None) -> None:
        """Обновляет QLabel с номером испытания и заголовок окна"""

        if not hasattr(self, 'label_num_exp'):
            return

        if test_number is not None:
            self.label_num_exp.setText(f"Испытание № {test_number}")
            self.update_window_title()
            return

        if self.test_id and self._parent and hasattr(self._parent, 'db'):
            try:
                row = self._parent.db.get_test_by_id(self.test_id)
                if row and len(row) > 1 and row[1]:
                    self.label_num_exp.setText(f"Испытание №{row[1]}")
                    self.update_window_title()
                    return
            except Exception as e:
                print(f"Ошибка получения номера из БД: {e}")

        self.label_num_exp.setText("Испытание №(новое)")
        self.update_window_title()
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.on_cancel_clicked_with_confirm()
            event.accept()
        else:
            super().keyPressEvent(event)

    def _stop_photo_threads(self):
        """Останавливаем фоновые потоки загрузки фото перед закрытием окна, иначе
        Qt ругается 'QThread: Destroyed while thread is still running' (и возможен
        краш). Флаг _abort прерывает воркер между изображениями — закрытие мгновенное."""
        for worker in getattr(self, "_photo_workers", []):
            worker.stop()
        for thread in getattr(self, "_photo_threads", []):
            if thread.isRunning():
                thread.quit()
                thread.wait(3000)

    def closeEvent(self, event):
        """Перехватываем закрытие крестиком — то же поведение что и Отмена"""
        # Если уже решили закрыть (флаг от reject) — просто закрываем
        if getattr(self, '_skip_confirm', False) or self.mode == "view":
            self._stop_photo_threads()
            event.accept()
            return
        # Если диалог уже открыт — не открываем второй
        if getattr(self, '_confirm_in_progress', False):
            event.ignore()
            return
        # В режиме редактирования/добавления — переспросить
        if self.mode in ("edit", "add") and self.is_modified():
            event.ignore()          # Блокируем закрытие — пусть диалог решает
            self.on_cancel_clicked_with_confirm()
        else:
            self._stop_photo_threads()
            event.accept()

    def on_cancel_clicked_with_confirm(self):
        """Кнопка Отмена / ESC — с подтверждением если есть изменения"""
        if self.mode == "view":
            self.reject()
            return

        if not self.is_modified():
            self.reject()
            return

        # Флаг защиты от повторного вызова (closeEvent → reject → closeEvent...)
        if getattr(self, '_confirm_in_progress', False):
            return
        self._confirm_in_progress = True

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Подтверждение выхода")
        msg_box.setText("У вас есть несохранённые изменения.")
        msg_box.setInformativeText("Сохранить перед выходом?")
        msg_box.setIcon(QMessageBox.Icon.Question)
        msg_box.setStandardButtons(
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No |
            QMessageBox.StandardButton.Cancel
        )
        msg_box.setDefaultButton(QMessageBox.StandardButton.Yes)
        msg_box.button(QMessageBox.StandardButton.Yes).setText("Да")
        msg_box.button(QMessageBox.StandardButton.No).setText("Нет")
        msg_box.button(QMessageBox.StandardButton.Cancel).setText("Отмена")

        ret = msg_box.exec()
        self._confirm_in_progress = False  # Сбрасываем флаг ПОСЛЕ exec()

        if ret == QMessageBox.StandardButton.Yes:
            # Сохраняем и закрываем — ставим флаг чтобы closeEvent не переспрашивал
            self._skip_confirm = True
            self.on_accept_clicked()
        elif ret == QMessageBox.StandardButton.No:
            # Выходим без сохранения — ставим флаг чтобы closeEvent не переспрашивал
            self._skip_confirm = True
            self.reject()
        # Cancel — ничего не делаем, остаёмся в окне
    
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
        return super().eventFilter(obj, event)
    
    def on_add_link_clicked(self):
        """Диалог выбора связанного испытания — таблица с поиском"""
        if not self._parent or not hasattr(self._parent, 'db'):
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Добавить связанное испытание")
        dlg.resize(900, 550)
        AppStyle.apply_to_widget(dlg)

        layout = QVBoxLayout(dlg)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)

        # Строка поиска
        search_row = QHBoxLayout()
        search_label = QLabel("Поиск:")
        search_edit = QLineEdit()
        search_edit.setPlaceholderText("Номер, название, DN, PN... (используйте * для сужения)")
        search_edit.setClearButtonEnabled(True)
        search_row.addWidget(search_label)
        search_row.addWidget(search_edit)
        layout.addLayout(search_row)

        # Таблица
        table = QTableView(dlg)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setAlternatingRowColors(True)
        table.setSortingEnabled(True)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setStretchLastSection(True)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(table)

        # Кнопки
        btn_row = QHBoxLayout()
        btn_cancel = QPushButton("Отмена")
        btn_select = QPushButton("Добавить связь")
        btn_select.setEnabled(False)
        btn_row.addStretch()
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_select)
        layout.addLayout(btn_row)

        # Модель с поиском
        model = QSqlQueryModel(dlg)

        def reload_table(search_text=""):
            if not self._parent or not hasattr(self._parent, 'db'):
                return
            parts = [p.strip() for p in search_text.split('*') if p.strip()]
            conditions: list = ["id != ?"]
            binds: list = [self.test_id or 0]
            search_cols = ["test_number", "test_name", "dn", "pn", "status"]
            for part in parts:
                # CAST(... AS TEXT): dn/pn теперь INTEGER
                sub = " OR ".join([f"LOWER(CAST({c} AS TEXT)) LIKE LOWER(?)" for c in search_cols])
                conditions.append(f"({sub})")
                for _ in search_cols:
                    binds.append(f"%{part}%")
            where = " AND ".join(conditions)
            sql = f"""SELECT test_number AS "Номер",
                             test_name   AS "Название",
                             dn          AS "DN",
                             pn          AS "PN",
                             CASE WHEN date_start IS NOT NULL
                                  THEN to_char(date_start, 'DD.MM.YYYY') ELSE '' END AS "Дата начала",
                             status      AS "Статус",
                             id          AS "_id"
                      FROM tests WHERE {where}
                      ORDER BY date_start DESC"""
            query = QSqlQuery(self._parent.db.db)
            query.prepare(sql)
            for v in binds:
                query.addBindValue(v)
            query.exec()
            model.setQuery(query)
            table.setColumnHidden(6, True)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        def do_select():
            if not self._parent or not hasattr(self._parent, 'db'):
                return
            rows = table.selectionModel().selectedRows()
            if not rows:
                return
            row = rows[0].row()
            linked_id = int(model.index(row, 6).data())
            if linked_id != self.test_id:
                self._parent.db.add_link(self.test_id, linked_id)
                self.load_links()
            dlg.accept()

        reload_table()
        table.setModel(model)
        table.setColumnHidden(6, True)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        search_edit.textChanged.connect(reload_table)
        table.selectionModel().selectionChanged.connect(
            lambda: btn_select.setEnabled(bool(table.selectionModel().selectedRows())))

        btn_select.clicked.connect(do_select)
        btn_cancel.clicked.connect(dlg.reject)
        table.doubleClicked.connect(lambda idx: do_select())

        dlg.exec()

    def add_selected_link(self, select_dialog, table):
        selected = table.selectionModel().selectedRows()
        if selected:
            row = selected[0].row()
            linked_id = int(table.model().index(row, 3).data())  # id — 3-я колонка
            if linked_id != self.test_id:
                self._parent.db.add_link(self.test_id, linked_id)   # type: ignore[attr-defined]
                self.load_links()  # Перезагружаем список
            select_dialog.accept()

    # FIX v5: DEPRECATED — управление связями теперь только через карту испытаний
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
    
    def on_link_double_clicked(self, item):
        """Двойной клик по элементу списка связанных экспериментов — открывает выбранный эксперимент"""
        if not self._parent:
            return
        linked_id = int(item.data(Qt.UserRole))  # type: ignore[attr-defined]
        if linked_id:
            # Открываем как при редактировании (можно сделать "view" если хочешь только просмотр)
            self._parent.edit_test_by_id(linked_id)  # Нужно добавить этот метод в MainWindow

    def _refresh_linked_tests(self):
        """FIX v5: Обновляет таблицу 'Связанные испытания' из БД.
        Вызывается после закрытия карты испытаний."""
        if not hasattr(self, 'listWidgetLinks') or self.test_id is None:
            return
        self.listWidgetLinks.clear()
        db = self._parent.db if self._parent else None  # type: ignore[attr-defined]
        if not db:
            return
        # Получаем ID группы текущего испытания
        group_id = db.get_group_id_for_test(self.test_id)
        if not group_id:
            return
        # Загружаем всех членов группы
        member_ids = db.get_group_members(group_id)
        all_tests = db.get_all_tests_for_map()
        tests_map = {t[0]: t for t in all_tests}
        for member_id in member_ids:
            if member_id == self.test_id:
                continue  # Не показываем саму себя в списке
            t = tests_map.get(member_id)
            if t:
                item = QListWidgetItem(f"№ {t[1]}  DN{t[2]} PN{t[3]}\n{t[4]}")
                item.setData(Qt.ItemDataRole.UserRole, int(member_id))
                self.listWidgetLinks.addItem(item)

    def on_test_map_clicked(self):
        """Открывает карту испытаний, центрированную на текущем испытании.
        
        v5: Карта теперь используется для управления всеми связями и членством в группе.
        Таблица "Связанные испытания" остаётся read-only и просто отражает состояние группы.
        """
        from test_map_window import TestMapWindow
        _user = getattr(self._parent, 'user', {}) or {}
        _viewer = _user.get('role', 'viewer') == 'viewer'
        dlg = TestMapWindow(parent=self._parent, focus_id=self.test_id, viewer=_viewer)
        # Сохраняем ссылку, чтобы окно не было удалено сборщиком мусора
        if not hasattr(self, '_map_windows'):
            self._map_windows = []
        self._map_windows.append(dlg)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        
        def on_map_closed():
            # Удаляем из списка и обновляем таблицу
            if dlg in self._map_windows:
                self._map_windows.remove(dlg)
            self._refresh_linked_tests()
        
        dlg.destroyed.connect(on_map_closed)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
    
    def on_add_equipment_clicked(self):
        """Открывает справочник оснастки (EquipmentCatalogDialog) для выбора позиций"""
        if not self._parent or not hasattr(self._parent, 'db'):
            return

        try:
            from equipment_catalog_dialog import EquipmentCatalogDialog
            dlg = EquipmentCatalogDialog(self._parent, selection_mode=True)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                selected = dlg.get_selected_items()  # список (designation, name, code_1c, location, quantity)
                current_row = self.tableWidgetEquipment.rowCount()
                for item in selected:
                    self.tableWidgetEquipment.insertRow(current_row)
                    for col, val in enumerate(item):
                        self.tableWidgetEquipment.setItem(
                            current_row, col, QTableWidgetItem(str(val)))
                    current_row += 1
        except Exception as e:
            # Fallback — если EquipmentCatalogDialog не поддерживает selection_mode
            self._on_add_equipment_fallback()

    def _on_add_equipment_fallback(self):
        """Резервный диалог выбора оснастки если EquipmentCatalogDialog не поддерживает selection_mode"""
        if not self._parent or not hasattr(self._parent, 'db'):
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Выбор оснастки")
        dlg.resize(900, 550)
        AppStyle.apply_to_widget(dlg)
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(12, 12, 12, 12)

        search_row = QHBoxLayout()
        search_edit = QLineEdit()
        search_edit.setPlaceholderText("Поиск по обозначению, наименованию...")
        search_edit.setClearButtonEnabled(True)
        search_row.addWidget(QLabel("Поиск:"))
        search_row.addWidget(search_edit)
        layout.addLayout(search_row)

        table = QTableView(dlg)
        table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        layout.addWidget(table)

        model = QSqlQueryModel(dlg)

        def reload(text=""):
            if not self._parent or not hasattr(self._parent, 'db'):
                return
            parts = [p.strip() for p in text.split('*') if p.strip()]
            conds: list = []
            binds: list = []
            for p in parts:
                conds.append("(LOWER(designation) LIKE LOWER(?) OR LOWER(name) LIKE LOWER(?))")
                binds.append(f"%{p}%")
                binds.append(f"%{p}%")
            where = ("WHERE " + " AND ".join(conds)) if conds else ""
            q = QSqlQuery(self._parent.db.db)
            q.prepare(f"SELECT designation, name, code_1c, location, quantity FROM equipment_catalog {where} ORDER BY name")
            for v in binds:
                q.addBindValue(v)
            q.exec()
            model.setQuery(q)
            model.setHeaderData(0, Qt.Orientation.Horizontal, "Обозначение")
            model.setHeaderData(1, Qt.Orientation.Horizontal, "Наименование")
            model.setHeaderData(2, Qt.Orientation.Horizontal, "Код 1С")
            model.setHeaderData(3, Qt.Orientation.Horizontal, "Местоположение")
            model.setHeaderData(4, Qt.Orientation.Horizontal, "Кол-во")
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        reload()
        table.setModel(model)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        search_edit.textChanged.connect(reload)

        btn_row = QHBoxLayout()
        btn_cancel = QPushButton("Отмена")
        btn_add = QPushButton("Добавить выбранное")
        btn_row.addStretch()
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_add)
        layout.addLayout(btn_row)

        def do_add():
            rows = table.selectionModel().selectedRows()
            current_row = self.tableWidgetEquipment.rowCount()
            for idx in rows:
                r = idx.row()
                vals = [model.index(r, c).data() or "" for c in range(5)]
                self.tableWidgetEquipment.insertRow(current_row)
                for col, v in enumerate(vals):
                    self.tableWidgetEquipment.setItem(current_row, col, QTableWidgetItem(str(v)))
                current_row += 1
            dlg.accept()

        btn_add.clicked.connect(do_add)
        btn_cancel.clicked.connect(dlg.reject)
        table.doubleClicked.connect(lambda: do_add())
        dlg.exec()

    def add_selected_equipment(self, select_dialog, table):
        """Добавляет все выбранные строки оснастки в таблицу (legacy)"""
        selected_rows = table.selectionModel().selectedRows()
        if not selected_rows:
            return
        current_row = self.tableWidgetEquipment.rowCount()
        for model_index in selected_rows:
            row = model_index.row()
            vals = [table.model().index(row, c).data() or "" for c in range(5)]
            self.tableWidgetEquipment.insertRow(current_row)
            for col, val in enumerate(vals):
                self.tableWidgetEquipment.setItem(current_row, col, QTableWidgetItem(str(val)))
            current_row += 1
        select_dialog.accept()

    def on_remove_equipment_clicked(self):
        """Удаляет выбранную строку из таблицы оснастки"""
        current_row = self.tableWidgetEquipment.currentRow()
        if current_row >= 0:
            self.tableWidgetEquipment.removeRow(current_row)

    def on_torque_test_changed(self, state):
        """Активация/деактивация таблиц замера момента кручения по чекбоксу"""
        # stateChanged может передавать int или Qt.CheckState — обрабатываем оба варианта
        if isinstance(state, Qt.CheckState):
            enabled = (state == Qt.CheckState.Checked)
        else:
            enabled = (int(state) == 2)  # 2 = Qt.CheckState.Checked

        # В режиме просмотра кнопки всегда неактивны
        if getattr(self, 'mode', None) == "view":
            return

        for name in ['tableWidgetTorqueInput', 'tableWidgetTorqueOutput',
                     'btnAddRowInput', 'btnRemoveRowInput',
                     'btnAddRowOutput', 'btnRemoveRowOutput']:
            w = getattr(self, name, None)
            if w:
                w.setEnabled(enabled)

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