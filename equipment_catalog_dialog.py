from PySide6.QtWidgets import (QDialog, QTableWidgetItem, QMessageBox, QHeaderView, 
                               QAbstractItemView, QStyledItemDelegate, QLineEdit,
                               QFileDialog)
from PySide6.QtCore import Qt, QSortFilterProxyModel, QRegularExpression
from PySide6.QtGui import QIcon
from PySide6.QtSql import QSqlQuery
from datetime import datetime
import resources_rc  # noqa: F401 — регистрирует встроенные ресурсы :/... (на случай отдельного запуска)
# pandas — тяжёлый импорт, подключается лениво внутри метода экспорта в Excel




class CenterDelegate(QStyledItemDelegate):
    """Делегат для центрирования текста во всех ячейках"""
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.displayAlignment = Qt.AlignmentFlag.AlignCenter


class EquipmentCatalogDialog(QDialog):
    def __init__(self, parent=None, selection_mode=False):
        super().__init__(parent)
        self.main_window = parent
        self.selection_mode = selection_mode  # True — режим выбора из detail_window

        self.is_loading = False

        from ui.equipment_catalog_dialog_ui import Ui_EquipmentCatalogDialog
        self.ui = Ui_EquipmentCatalogDialog()
        self.ui.setupUi(self)

        self.setWindowTitle("Справочник оснастки" if not selection_mode else "Выбор оснастки")
        
        self.table = self.ui.tableWidgetEquipment

        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Обозначение", "Наименование", "Код 1С", "Местоположение", "Количество"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers if selection_mode
            else QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setSortingEnabled(True)

        for col in range(5):
            header = self.table.horizontalHeaderItem(col)
            if header:
                header.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItemDelegateForColumn(col, CenterDelegate())

        self.setup_search()
        self.setup_buttons()

        if not selection_mode:
            self.table.itemChanged.connect(self.on_item_changed)
        else:
            # В режиме выбора: двойной клик = принять, добавляем кнопку "Добавить выбранное"
            from PySide6.QtWidgets import QPushButton, QHBoxLayout
            self.ui.btnAdd.setText("Добавить выбранное")
            self.ui.btnAdd.clicked.disconnect()
            self.ui.btnAdd.clicked.connect(self.accept)
            self.ui.btnDelete.setVisible(False)
            self.ui.btnRefresh.setVisible(False)
            self.ui.btnExport.setVisible(False)
            self.table.doubleClicked.connect(lambda: self.accept())

        self.load_data()

    def get_selected_items(self):
        """Возвращает список выбранных строк как (designation, name, code_1c, location, quantity)"""
        result = []
        for idx in self.table.selectionModel().selectedRows():
            row = idx.row()
            result.append(tuple(
                (self.table.item(row, c) or QTableWidgetItem("")).text()
                for c in range(5)
            ))
        return result

    def setup_search(self):
        """Настраивает поле поиска"""
        # Предполагаем, что в Qt Designer у тебя есть QLineEdit с именем lineEditSearch
        self.search_line = self.ui.lineEditSearch  # ← убедись, что такое имя есть в .ui файле
        
        self.search_line.setPlaceholderText("Поиск по всем полям...")
        self.search_line.textChanged.connect(self.filter_table)

    def setup_buttons(self):
        """Настраивает кнопки иконка + текст (современно и удобно)"""

        # Кнопка "Добавить"
        self.ui.btnAdd.setText(" Добавить")
        self.ui.btnAdd.setIcon(QIcon(":/icons/plus.png"))
        self.ui.btnAdd.clicked.connect(self.add_empty_row) # Подключаем действие
        
        # Кнопка "Удалить"
        self.ui.btnDelete.setText(" Удалить")
        self.ui.btnDelete.setIcon(QIcon(":/icons/trash.png"))
        #self.ui.btnDelete.setIcon(QIcon.fromTheme("edit-delete"))
        self.ui.btnDelete.clicked.connect(self.delete_selected_row) # Подключаем действие

        # Кнопка "Закрыть"
        self.ui.btnClose.setText(" Закрыть")
        self.ui.btnClose.setIcon(QIcon(":/icons/cross.png"))
        #self.ui.btnClose.setIcon(QIcon.fromTheme("window-close"))
        self.ui.btnClose.clicked.connect(self.reject) # Подключаем действие

        # Кнопка "Обновить"
        self.ui.btnRefresh.setText(" Обновить")
        self.ui.btnRefresh.setIcon(QIcon(":/icons/refresh.png"))
        #self.ui.btnRefresh.setIcon(QIcon.fromTheme("view-refresh"))
        self.ui.btnRefresh.clicked.connect(self.load_data) # Подключаем действие 

        # Кнопка "Экспорт в Excel"
        self.ui.btnExport.setText(" Экспорт в Excel")
        self.ui.btnExport.setIcon(QIcon(":/icons/export_excel.png"))
        # self.ui.btnExport.setIcon(QIcon.fromTheme("document-save"))
        self.ui.btnExport.clicked.connect(self.export_to_excel) # Подключаем действие          
        

    def filter_table(self, text: str):
        """Фильтрация таблицы в реальном времени"""
        text = text.strip()
        for row in range(self.table.rowCount()):
            match = False
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item and text.lower() in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(row, not match)

    def load_data(self):
        """Загрузка данных из базы с сохранением размеров колонок"""
        if not self.main_window or not hasattr(self.main_window, 'db'):
            QMessageBox.warning(self, "Ошибка", "Нет доступа к базе данных")
            return

        self.is_loading = True                    # ← БЛОКИРУЕМ сохранение

        # Сохраняем текущее состояние растягивания последнего столбца
        header = self.table.horizontalHeader()
        stretch_last = header.stretchLastSection()

        self.table.setRowCount(0)

        query = QSqlQuery(self.main_window.db.db)
        query.exec("""
            SELECT designation, name, code_1c, location, quantity
            FROM equipment_catalog
            ORDER BY name
        """)

        while query.next():
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(query.value(0) or ""))
            self.table.setItem(row, 1, QTableWidgetItem(query.value(1) or ""))
            self.table.setItem(row, 2, QTableWidgetItem(str(query.value(2) or "")))
            self.table.setItem(row, 3, QTableWidgetItem(query.value(3) or ""))
            self.table.setItem(row, 4, QTableWidgetItem(str(query.value(4) or 0)))

        self.table.resizeColumnsToContents() # Восстанавливаем красивый вид таблицы
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch) # Растягиваем последний столбец (Количество) на всё оставшееся пространство

        # Если хочешь растягивать другой столбец (например "Наименование"), замени 4 на нужный индекс
        # header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)  # Наименование
        
        self.is_loading = False                   # ← РАЗБЛОКИРУЕМ сохранение

    def add_empty_row(self):
        """Добавление пустой строки"""
        row = self.table.rowCount()
        self.table.insertRow(row)

        for col in range(5):
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, col, item)

        self.table.setCurrentCell(row, 0)
        self.table.edit(self.table.currentIndex())
        
        self.table.setCurrentCell(row, 0) # Принудительно вызываем сохранение после добавления пустой строки (если нужно)

    def validate_designation_unique(self, designation: str, current_row: int = -1) -> bool:
        """Проверяет, существует ли уже такое обозначение (кроме текущей строки)"""
        if not designation:
            return False

        for row in range(self.table.rowCount()):
            if row == current_row:
                continue
            item = self.table.item(row, 0)
            if item and item.text().strip().upper() == designation.upper():
                QMessageBox.warning(
                    self, 
                    "Дубликат!", 
                    f"Обозначение «{designation}» уже существует в справочнике!"
                )
                return False
        return True

    def delete_selected_row(self):
        """Удаление одной или нескольких выбранных строк"""
        selected_rows = sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True)
        
        if not selected_rows:
            QMessageBox.information(self, "Внимание", "Выберите строку(и) для удаления")
            return

        # Собираем обозначения для подтверждения
        designations = []
        for row in selected_rows:
            item = self.table.item(row, 0)
            if item and item.text().strip():
                designations.append(item.text().strip())

        if not designations:
            # Если все строки пустые — просто удаляем
            for row in selected_rows:
                self.table.removeRow(row)
            return

        text = "\n".join([f"• {d}" for d in designations])
        reply = QMessageBox.question(
            self, 
            "Подтверждение удаления",
            f"Удалить {len(designations)} записей?\n\n{text}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        if not self.main_window or not hasattr(self.main_window, 'db'):
            QMessageBox.warning(self, "Ошибка", "Нет доступа к базе данных")
            return

        db = self.main_window.db.db
        success_count = 0

        for row in selected_rows:
            designation_item = self.table.item(row, 0)
            designation = designation_item.text().strip() if designation_item else ""

            if designation:
                q = QSqlQuery(db)
                q.prepare("DELETE FROM equipment_catalog WHERE designation = ?")
                q.addBindValue(designation)
                if q.exec():
                    success_count += 1
                else:
                    QMessageBox.warning(self, "Ошибка", f"Не удалось удалить {designation}")
            else:
                # Пустая строка — просто удаляем из таблицы
                success_count += 1

            self.table.removeRow(row)

        QMessageBox.information(
            self, 
            "Готово", 
            f"Успешно удалено записей: {success_count}"
        )

    def on_item_changed(self, item: QTableWidgetItem):
        """Сохранение изменения ячейки"""
        if self.is_loading or not item:
            return

        row = item.row()
        t = self.table

        designation_item = t.item(row, 0)
        if not designation_item or not designation_item.text().strip():
            return

        designation = designation_item.text().strip()

        # === Проверка уникальности обозначения ===
        if not self.validate_designation_unique(designation, row):
            # Откатываем изменение, если дубликат
            self.load_data()   # или можно просто вернуть старое значение, но reload проще
            return

        # Собираем значения
        values = []
        for c in range(5):
            cell = t.item(row, c)
            if not cell:
                val = 0 if c in (2, 4) else ""
            else:
                txt = cell.text().strip()
                if c == 2:
                    val = int(txt.replace(" ", "")) if txt.replace(" ", "").isdigit() else 0
                elif c == 4:
                    val = int(txt) if txt.isdigit() else 0
                else:
                    val = txt
            values.append(val)

        if not self.main_window or not hasattr(self.main_window, 'db'):
            return

        q = QSqlQuery(self.main_window.db.db)

        q.prepare("SELECT COUNT(*) FROM equipment_catalog WHERE designation = ?")
        q.addBindValue(designation)
        q.exec()
        exists = q.next() and q.value(0) > 0

        try:
            if exists:
                q.prepare("""UPDATE equipment_catalog
                             SET name=?, code_1c=?, location=?, quantity=?
                             WHERE designation=?""")
                q.addBindValue(values[1])
                q.addBindValue(values[2])
                q.addBindValue(values[3])
                q.addBindValue(values[4])
                q.addBindValue(designation)
            else:
                q.prepare("""INSERT INTO equipment_catalog
                             (designation, name, code_1c, location, quantity)
                             VALUES (?, ?, ?, ?, ?)""")
                q.addBindValue(designation)
                q.addBindValue(values[1])
                q.addBindValue(values[2])
                q.addBindValue(values[3])
                q.addBindValue(values[4])

            if q.exec():
                print(f"Сохранено: {designation}")  # можно оставить для отладки
            else:
                QMessageBox.warning(self, "Ошибка БД", q.lastError().text())

        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def export_to_excel(self):
        """Экспорт таблицы в Excel файл"""
        if self.table.rowCount() == 0:
            QMessageBox.information(self, "Экспорт", "Таблица пуста. Нечего экспортировать.")
            return

        # Диалог сохранения файла
        default_name = f"Оснастка_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.xlsx"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить как Excel",
            default_name,
            "Excel Files (*.xlsx);;All Files (*)"
        )

        if not file_path:
            return

        try:
            import pandas as pd  # Тяжёлый импорт — только когда реально нужен экспорт
            # Собираем данные из таблицы
            data = []
            headers = ["Обозначение", "Наименование", "Код 1С", "Местоположение", "Количество"]

            for row in range(self.table.rowCount()):
                row_data = []
                for col in range(5):
                    item = self.table.item(row, col)
                    row_data.append(item.text() if item else "")
                data.append(row_data)

            # Создаём DataFrame
            df = pd.DataFrame(data, columns=headers)

            # Сохраняем в Excel с форматированием
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name="Оснастка")

                # Получаем объект workbook для форматирования
                workbook = writer.book
                worksheet = writer.sheets["Оснастка"]

                # Автоподбор ширины колонок
                for i, col in enumerate(df.columns):
                    max_length = max(
                        df[col].astype(str).map(len).max(),
                        len(col)
                    ) + 2
                    worksheet.column_dimensions[worksheet.cell(row=1, column=i+1).column_letter].width = max_length

            QMessageBox.information(
                self, 
                "Экспорт завершён", 
                f"Данные успешно экспортированы в файл:\n{file_path}"
            )

        except Exception as e:
            QMessageBox.critical(
                self, 
                "Ошибка экспорта", 
                f"Не удалось сохранить файл:\n{str(e)}"
            )