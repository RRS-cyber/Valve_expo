from PySide6.QtWidgets import QApplication, QMainWindow, QHeaderView, QTableView, QTableWidgetItem, QLabel, QStyledItemDelegate, QMenu, QMessageBox, QAbstractItemView, QDialog
from PySide6.QtCore import QDate, QDateTime, Qt, QModelIndex, QEvent
from PySide6.QtGui import QPixmap, QIcon, QAction, QColor
from PySide6.QtSql import QSqlQueryModel, QSqlQuery
import os
import json
from ui.main_window_ui import Ui_MainWindow
from detail_window import DetailWindow
from database import Database
from typing import Optional
from Styles import AppStyle # Подключение файла со стилем программы
from login_window import LoginWindow
from users_window import UsersWindow
from equipment_catalog_dialog import EquipmentCatalogDialog
import bcrypt  # Для хэшей

class CenterDelegate(QStyledItemDelegate):  # Делегат для центрирования текста в ячейках таблицы
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.displayAlignment = Qt.AlignmentFlag.AlignCenter

class StatusDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        status = index.data()
        color = {
            "Запланировано": QColor(100, 180, 255),
            "В работе": QColor(255, 200, 100),
            "Пройдено": QColor(100, 200, 100),
            "Не пройдено": QColor(220, 100, 100),
        }.get(status, QColor(200, 200, 200))

        painter.save()
        painter.fillRect(option.rect, color)
        # Используем QColor вместо Qt.white/black
        text_color = QColor("white") if color.lightness() < 128 else QColor("black")
        painter.setPen(text_color)
        painter.drawText(option.rect, Qt.AlignmentFlag.AlignCenter, status)
        painter.restore()

class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()  # Инициализация родительского класса

        self.db = Database()  # Инициализация базы данных
        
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

        self.installEventFilter(self)  # ← Вот это главное!

        if role == 'viewer': # только просмотр
            self.btnAdd.setEnabled(False)
            self.btnEdit.setEnabled(False)
            self.btnDelete.setEnabled(False)
            self.tableView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers.NoEditTriggers)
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

        AppStyle.apply_to_widget(self) # Подключение единого стиля программы

        # Пагинация
        self.page_size = 50  # Размер страницы для пагинации
        self.current_page = 0  # Текущая страница

        # Модель и таблица
        self.model = QSqlQueryModel(self)  # Модель данных для таблицы
        self.tableView.setModel(self.model)  # Установка модели в таблицу
        self.tableView.setItemDelegate(CenterDelegate(self))  # Делегат для центрирования

        # Настройка заголовка таблицы
        header = self.tableView.horizontalHeader()
        self.fixed_widths = [60, 50, 50, 150, 80, 80, 300, 110, 110, 110]  # Размеры колонок
        for i, width in enumerate(self.fixed_widths):
            header.resizeSection(i, width)  # Установка ширины
            if i == 6:  # "Название" - растяжимая
                header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
            else:
                header.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed)
        header.setSectionHidden(10, True)  # Скрытие колонки ID

        # Сортировка и фильтрация
        self.tableView.setSortingEnabled(True)  # Включение сортировки
        self.sort_columns = []  # Список колонок для сортировки
        self.sort_order = Qt.SortOrder.DescendingOrder  # Порядок по умолчанию
        header.sectionClicked.connect(self.sort_by_column)  # Обработчик клика по заголовку
        header.sectionClicked.connect(self.on_header_clicked) # Множественная сортировка: Ctrl + клик
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)  # Включение контекстного меню (исправлено)
        header.customContextMenuRequested.connect(self.show_filter_menu)  # Обработчик правого клика

        # Диалоговые окна
        self.detail_windows = []  # Список открытых диалоговых окон

        # Пагинация из UI
        self.btnPrevPage.clicked.connect(self.prev_page)  # Кнопка предыдущей страницы
        self.btnNextPage.clicked.connect(self.next_page)  # Кнопка следующей страницы
        self.labelPageInfo.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Центрирование текста в лейбле
      
        self.btnManageUsers.setStyleSheet("""
                QPushButton {
                    text-align: center;
                    padding: 8px;
                }
            """)

        # Инициализация сортировки и фильтров
        self.sort_order = Qt.SortOrder.DescendingOrder  # Новые сверху
        self.filters = {}  # Для хранения активных фильтров
        self.col_names = ["test_number", "dn", "pn", "test_type", "resource", "heat_temp", "test_name", "date_start", "date_end", "result", "id"]  # Имена колонок

        # Кнопки действий
        self.btnAdd.clicked.connect(self.add_test)  # Кнопка добавления
        self.btnEdit.clicked.connect(self.edit_test)  # Кнопка редактирования
        self.btnDelete.clicked.connect(self.delete_test)  # Кнопка удаления

        self.btnEquipmentCatalog.clicked.connect(self.open_equipment_catalog) # Оснастка

        # Таблица
        self.tableView.doubleClicked.connect(self.open_detail_window)  # Двойной клик для просмотра
        self.tableView.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)  # Выбор строк

        # Загрузка данных при запуске
        self.load_page()  # Загрузка первой страницы
        self.update_page_info()  # Обновление информации о страницах
        self.go_to_last_page()  # Переход на последнюю страницу

        self.tableView.setItemDelegateForColumn(9, StatusDelegate(self))  # колонка "Результат" окрашивается в нужный цвет

        self.installEventFilter(self)
    
    def migrate_test_numbers(self): # Миграция номеров тестов (если нужно)
        tests = self.db.get_all_tests()  # Получение всех записей
        for row in tests:
            test_id = row[0]  # ID записи
            date_start = row[9]  # Дата начала
            if date_start:
                year = date_start[:4]  # Год
                seq_num = self.get_seq_num_for_record(test_id, year)  # Порядковый номер
                new_test_number = self.generate_formatted_number(date_start, seq_num)  # Новый номер
                query = QSqlQuery(self.db.db)  # Запрос обновления
                query.prepare("UPDATE tests SET test_number = ? WHERE id = ?")
                query.bindValue(0, new_test_number)
                query.bindValue(1, test_id)
                if not query.exec():
                    print(f"Error updating test_number for id {test_id}: {query.lastError().text()}")
    
    def open_users_window(self):
        """Открывает окно управления пользователями (только для админа)"""
        users_win = UsersWindow(self.db, self)
        users_win.exec()

    def generate_formatted_number(self, date_start: str, seq_num: int) -> str:
        
        """ Формирует номер вида 25-001 из даты начала и порядкового номера """
        
        if not date_start or len(date_start) < 4:
            return "??-???"
        
        year = date_start[:4]
        short_year = year[2:4]  # 2025 → 25
        return f"{short_year}-{seq_num:03d}"  # :03d → 001, 002, ..., 045

    def get_seq_num_for_record(self, test_id: Optional[int], year: str) -> int:
        
        """
        Возвращает следующий порядковый номер для указанного года.
        Если test_id передан — значит, редактируем существующую запись,
        и нужно посчитать её "старое" место в последовательности.
        """

        if not year or len(year) < 4:
            return 1

        short_year = year[2:4]  # "2025" → "25"

        query = QSqlQuery(self.db.db)
        query.prepare("""
            SELECT COUNT(*) FROM tests 
            WHERE substr(date_start, 1, 4) = ? 
            AND id != ? 
            AND date_start != ''
        """)
        query.bindValue(0, year[:4])  # полный год: "2025"
        query.bindValue(1, test_id or 0)
        
        if not query.exec() or not query.next():
            return 1
        
        count = query.value(0)
        return count + 1

    def build_where(self):  # Построение WHERE-условия для фильтров
        conditions = []  # Список условий
        binds = []  # Значения для привязки
        for col_idx, val in self.filters.items():
            col = self.col_names[col_idx]  # Имя колонки
            if col == "heat_temp":
                conditions.append("heat = ?")
                binds.append("Да" if val == "Да" else "Нет")
            else:
                conditions.append(f"{col} = ?")
                binds.append(val)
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
        sort_map = {
            0: "test_number",  # №
            1: "dn",           # DN
            2: "pn",           # PN
            3: "test_type",    # Вид испытания
            4: "resource",     # Ресурс
            5: "heat",         # Нагрев (сортируем по heat, затем temp)
            6: "test_name",    # Название
            7: "date_start",   # Дата начала
            8: "date_end",     # Дата окончания
            9: "status",       # Статус
            10: "id"           # ID (скрытая колонка)
        }

        # 3. Определяем порядок сортировки
        for col_idx in self.sort_columns:
            if col_idx == 0:  # ← Специально для колонки "№"
                order = "DESC" if self.sort_order == Qt.SortOrder.DescendingOrder else "ASC"
                # Сортируем по году (первые 2 символа после '-') и номеру (после '-')
                sort_parts.append(f"SUBSTR(test_number, 1, 2) {order}")     # 25, 26
                sort_parts.append(f"CAST(SUBSTR(test_number, 4) AS INTEGER) {order}")  # 001 → 1
            elif col_idx == 5:  # Нагрев
                order = "DESC" if self.sort_order == Qt.SortOrder.DescendingOrder else "ASC"
                sort_parts.append(f"heat {order}, temp {order}")
            else:
                base_col = sort_map.get(col_idx, "id")
                order = "DESC" if self.sort_order == Qt.SortOrder.DescendingOrder else "ASC"
                sort_parts.append(f"{base_col} {order}")
        sort_col = ", ".join(sort_parts) + ", id ASC" if sort_parts else "id ASC"

        # 4. Формируем SQL-запрос
        query_str = f"""
            SELECT test_number, dn, pn, test_type, resource,
                CASE WHEN heat = 'Да' THEN 'Да, ' || temp || '°C' ELSE 'Нет' END AS heat_temp,
                test_name, date_start, date_end, status, id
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
        headers = ["№", "DN", "PN", "Вид испытания", "Ресурс", "Нагрев", "Название", "Дата начала", "Дата окончания", "Результат", "ID"]
        for i, h in enumerate(headers):
            self.model.setHeaderData(i, Qt.Orientation.Horizontal, h)

        # 6. Настраиваем размеры и режимы колонок
        header = self.tableView.horizontalHeader()
        for i, width in enumerate(self.fixed_widths):
            header.resizeSection(i, width)  # Устанавливаем ширину
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch if i == 6 else QHeaderView.ResizeMode.Fixed)  # Название — растяжимая
        header.setSectionHidden(10, True)  # Скрываем колонку ID

        # 7. Обновляем информацию о страницах (Пагинация)
        self.update_page_info()

        # 8. Если страница пуста и не первая — возвращаемся назад
        if self.model.rowCount() == 0 and self.current_page > 0:
            self.current_page -= 1
            self.load_page()

    def show_filter_menu(self, pos):     # Отображение меню фильтрации
        header = self.tableView.horizontalHeader()
        logical_index = header.logicalIndexAt(pos)
        # Только для нужных колонок
        if logical_index not in [1, 2, 3, 4, 5, 9]:  # DN, PN, test_type, resource, heat_temp, result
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
        if col == "heat_temp":
            return ["Да", "Нет"]
        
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

    def sort_by_column(self, logical_index: int):
        modifiers = QApplication.keyboardModifiers()

        if modifiers == Qt.KeyboardModifier.ControlModifier:
            # Множественная сортировка: добавляем колонку
            if logical_index not in self.sort_columns:
                self.sort_columns.append(logical_index)
        else:
            # Одиночная сортировка
            self.sort_columns = [logical_index]
            # Переключение направления
            self.sort_order = (Qt.SortOrder.DescendingOrder 
                            if getattr(self, 'sort_order', Qt.SortOrder.AscendingOrder) == Qt.SortOrder.AscendingOrder 
                            else Qt.SortOrder.AscendingOrder)
        self.load_page()

    def save_dialog_data(self, dialog: DetailWindow):
        print("СИГНАЛ ПОЛУЧЕН! Начинаем сохранение...")
        
        data = self.collect_all_data_from_dialog(dialog)
        if not data or len(data) != 29:
            print(f"ОШИБКА: неверное количество полей: {len(data) if data else 'None'}")
            return

        # Дата начала — 7-й индекс в data (dn, pn, test_type, ..., date_start)
        date_start = data[7] if len(data) > 7 else ""
        year = date_start[:4] if date_start and len(date_start) >= 4 else ""

        # Правильно считаем seq_num
        seq_num = self.get_seq_num_for_record(dialog.test_id, year)

        # Генерируем номер
        test_number = self.generate_formatted_number(date_start, seq_num)

        # Полный кортеж: test_number + 26 полей
        full_data = (test_number,) + data

        try:
            if dialog.test_id:
                # Редактирование
                self.db.update_test(dialog.test_id, full_data)
                print(f"Обновлена запись ID={dialog.test_id} → {test_number}")
            else:
                # Новая запись
                test_id, _ = self.db.insert_test(full_data)
                dialog.test_id = test_id
                print(f"Создана запись ID={test_id} → {test_number}")

            # Обязательно обновляем test_number в БД (на случай, если он изменился при редактировании года)
            if dialog.test_id:
                query = QSqlQuery(self.db.db)
                query.prepare("UPDATE tests SET test_number = ? WHERE id = ?")
                query.bindValue(0, test_number)
                query.bindValue(1, dialog.test_id)
                query.exec()

            self.go_to_last_page()

            if hasattr(dialog, 'update_test_number_display'): # Обновляем отображение номера испытания
                dialog.update_test_number_display(test_number)

        except Exception as e:
            print(f"ОШИБКА СОХРАНЕНИЯ: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{e}")
            return

        # dialog.accept()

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
            construction_photos = ','.join([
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
            cycles = {}
            if dialog.tableWidget_4:
                cycles = {
                    "left_pipe": (dialog.tableWidget_4.item(1, 0) or QTableWidgetItem("")).text(),
                    "left_with_body": (dialog.tableWidget_4.item(1, 1) or QTableWidgetItem("")).text(),
                    "right_pipe": (dialog.tableWidget_4.item(1, 2) or QTableWidgetItem("")).text(),
                    "right_with_body": (dialog.tableWidget_4.item(1, 3) or QTableWidgetItem("")).text()
                }
            cycles_json = json.dumps(cycles)

            # === АНАЛИЗ И ЗАКЛЮЧЕНИЕ ===
            analysis_text = dialog.textEditAnalysis.toPlainText() if dialog.textEditAnalysis else ""
            analysis_photos = ','.join([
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
                torque_output_json     # 32
            )

        except Exception as e:
            print(f"Ошибка при сборе данных: {e}")
            return None
        

    def edit_test(self):  # Редактирование записи
        selection_model = self.tableView.selectionModel()
        if not selection_model or not selection_model.selectedRows():
            return
        row = selection_model.selectedRows()[0].row()
        test_id_index = self.model.index(row, 10)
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
                dialog.checkBoxResource.setChecked(row[6] == "Да") # Ресурс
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
                        dialog.tableWidgetSpec.setItem(r, c, QTableWidgetItem(val or ""))
            if dialog.textEditConstruction:
                dialog.textEditConstruction.setPlainText(row[13])  # Конструкция
            if dialog.listWidgetPhotos:
                photos = row[14].split(',') if row[14] else []  # Фото конструкции
                for path in photos:
                    if os.path.exists(path):
                        dialog.add_thumbnail_item(QIcon(QPixmap(path)), os.path.basename(path), path, dialog.listWidgetPhotos)
            if dialog.textEditTasks:
                dialog.textEditTasks.setPlainText(row[15])  # Задачи
            def json_to_table(json_str, table):  # Конвертация JSON в таблицу
                if not table or not json_str:
                    return
                data = json.loads(json_str)
                table.setRowCount(len(data))
                for r, row_data in enumerate(data):
                    for c, val in enumerate(row_data):
                        table.setItem(r, c, QTableWidgetItem(val or ""))
            json_to_table(row[16], dialog.tableWidget)  # Входной контроль
            json_to_table(row[17], dialog.tableWidget_2)  # Промежуточный
            json_to_table(row[18], dialog.tableWidget_3)  # Выходной
            if dialog.tableWidget_4:
                cycles = json.loads(row[19]) if row[19] else {}  # Циклы
                dialog.tableWidget_4.setItem(1, 0, QTableWidgetItem(cycles.get("left_pipe", "0")))
                dialog.tableWidget_4.setItem(1, 1, QTableWidgetItem(cycles.get("left_with_body", "0")))
                dialog.tableWidget_4.setItem(1, 2, QTableWidgetItem(cycles.get("right_pipe", "0")))
                dialog.tableWidget_4.setItem(1, 3, QTableWidgetItem(cycles.get("right_with_body", "0")))
            if dialog.textEditAnalysis:
                dialog.textEditAnalysis.setPlainText(row[20])  # Анализ
            if dialog.listWidgetPhotos_2:
                analysis_photos = row[21].split(',') if row[21] else []  # Фото анализа
                for path in analysis_photos:
                    if os.path.exists(path):
                        dialog.add_thumbnail_item(QIcon(QPixmap(path)), os.path.basename(path), path, dialog.listWidgetPhotos_2)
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

        dialog.test_id = test_id
   
        test_number = str(row[1]) if row and len(row) > 1 and row[1] else None  # Получаем строковый номер испытания

        if hasattr(dialog, 'update_test_number_display'):
            dialog.update_test_number_display(test_number)

        if hasattr(dialog, 'load_links'):   # Загружаем связанные тесты
            dialog.load_links()

    def delete_test(self): # Удаление записи
        current_index = self.tableView.currentIndex()
        if not current_index.isValid():
            return
        row = current_index.row()
        test_id_index = self.model.index(row, 10)
        test_id = int(self.model.data(test_id_index, Qt.ItemDataRole.DisplayRole))
        self.db.delete_test(test_id)
        self.load_page() # Обновление страницы после удаления

    def open_detail_window(self, index: QModelIndex):
        row_idx = index.row()
        test_id_index = self.model.index(row_idx, 10)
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
        dialog = EquipmentCatalogDialog(self) # ← передаём self (MainWindow)
        dialog.exec()
          
    def on_header_clicked(self, logical_index): # Обработчик клика по заголовку (с поддержкой Ctrl)
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers == Qt.KeyboardModifier.ControlModifier:
            # Добавляем колонку в сортировку
            if logical_index not in self.sort_columns:
                self.sort_columns.append(logical_index)
        else:
            # Одиночная сортировка
            self.sort_columns = [logical_index]
            self.sort_order = (Qt.SortOrder.DescendingOrder 
                            if self.sort_order == Qt.SortOrder.AscendingOrder 
                            else Qt.SortOrder.AscendingOrder)
        
        self.sort_column = logical_index  # Для совместимости
        self.load_page()
    
    def eventFilter(self, obj, event):
        if obj == self and event.type() in (QEvent.Type.WindowActivate, QEvent.Type.MouseButtonPress):
            self.raise_()
            self.activateWindow()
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
        self.detail_windows.append(dialog)

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)

    # === Запуск приложения ===
    window = MainWindow()
    window.show()
    sys.exit(app.exec())