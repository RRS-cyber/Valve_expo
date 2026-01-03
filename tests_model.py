from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PySide6.QtWidgets import QTableWidgetItem  # Добавлен импорт
from typing import List, Any

class TestsTableModel(QAbstractTableModel):
    def __init__(self, data: List[List[Any]]):
        super().__init__()
        self._data = data
        self._headers = ["№", "DN", "PN", "Метод", "Ресурс", "Нагрев", "Название", "Дата начала", "Дата окончания", "Результат", "ID"]

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._data)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._headers)  # 11 колонок, включая скрытую ID
    
    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            value = self._data[index.row()][index.column()]
            if isinstance(value, QTableWidgetItem):
                return value.text()
            return str(value)
        elif role == Qt.ItemDataRole.TextAlignmentRole:  # Добавьте это для центрирования
            return Qt.AlignmentFlag.AlignCenter
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self._headers[section]
        return None

    def add_row(self, row_data: List[Any]):
        self.beginInsertRows(QModelIndex(), self.rowCount(), self.rowCount())
        self._data.append(row_data)
        self.endInsertRows()
    
    def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder):
        if column < 0 or column >= self.columnCount():
            return
        # Сортируем данные по столбцу
        self.beginResetModel()
        self._data.sort(key=lambda row: self._get_sort_key(row[column], column), reverse=(order == Qt.SortOrder.DescendingOrder))
        self.endResetModel()

    def _get_sort_key(self, item, column: int):
        # Если item - QTableWidgetItem, берём текст; иначе str
        value = item.text() if isinstance(item, QTableWidgetItem) else str(item)
        # Для числовых столбцов (например, DN, PN, Resource) - сортировка как числа
        if column in [1, 2, 4]:  # DN (1), PN (2), Resource (4) - предполагаем числа
            try:
                return float(value)
            except ValueError:
                return value
        # Для дат (столбцы 7, 8: date_start, date_end)
        elif column in [7, 8]:
            from datetime import datetime
            try:
                return datetime.strptime(value, "yyyy-MM-dd")
            except ValueError:
                return value
        # Для остальных - строковая сортировка
        return value.lower()