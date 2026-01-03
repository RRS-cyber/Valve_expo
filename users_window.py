from PySide6.QtWidgets import (
    QDialog, QInputDialog, QMessageBox, QTableWidgetItem, QLineEdit
)
from PySide6.QtCore import Qt
from PySide6.QtSql import QSqlQuery
from ui.users_window_ui import Ui_UsersWindow
from Styles import AppStyle
import bcrypt


class UsersWindow(QDialog, Ui_UsersWindow):
    def __init__(self, db, parent=None):
        """
        Инициализация окна управления пользователями
        :param db: объект Database
        :param parent: родительское окно (MainWindow)
        """
        super().__init__(parent)
        self.setupUi(self)
        AppStyle.apply_to_widget(self)
        self.db = db  # Ссылка на базу данных

        # === ПОДКЛЮЧЕНИЕ КНОПОК ===
        self.btnAdd.clicked.connect(self.add_user)           # Добавить
        self.btnEdit.clicked.connect(self.edit_user)         # Изменить
        self.btnDelete.clicked.connect(self.delete_user)     # Удалить
        self.btnChangePass.clicked.connect(self.change_password)  # Сменить пароль
        self.btnClose.clicked.connect(self.close)            # Закрыть

        self.load_users()  # Загружаем список пользователей при открытии


    def load_users(self):
        """
        Загружает всех пользователей из таблицы `users` в QTableWidget
        Заполняет все ячейки, даже если значение NULL → ""
        """
        query = QSqlQuery(self.db.db)
        query.exec("SELECT id, fio, role FROM users ORDER BY fio")

        self.tableUsers.setRowCount(0)  # Очищаем таблицу
        row = 0
        while query.next():
            self.tableUsers.insertRow(row)  # Новая строка
            for col in range(3):  # По 3 колонкам: ID, ФИО, Роль
                value = query.value(col)
                # Преобразуем NULL → пустую строку
                item_text = str(value) if value is not None else ""
                item = QTableWidgetItem(item_text)
                # Запрещаем редактирование ячеек
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.tableUsers.setItem(row, col, item)
            row += 1
        # Автоматическая подгонка ширины колонок
        self.tableUsers.resizeColumnsToContents()


    def add_user(self):
        """Добавляет нового пользователя через диалоги"""
        # === Ввод ФИО ===
        fio, ok = QInputDialog.getText(self, "Новый пользователь", "ФИО:")
        if not ok or not fio.strip():
            return

        # === Ввод пароля (скрытый) ===
        password, ok = QInputDialog.getText(
            self, "Пароль", "Пароль:", QLineEdit.EchoMode.Password
        )
        if not ok or not password:
            return

        # === Выбор роли ===
        role, ok = QInputDialog.getItem(
            self, "Роль", "Выберите роль:", ["admin", "user", "viewer"], 0, False
        )
        if not ok:
            return

        # === Хэширование пароля ===
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        # === Сохранение в БД ===
        try:
            q = QSqlQuery(self.db.db)
            q.prepare("INSERT INTO users (fio, password, role) VALUES (?, ?, ?)")
            q.bindValue(0, fio.strip())
            q.bindValue(1, hashed.decode('utf-8'))
            q.bindValue(2, role)
            q.exec()
            self.load_users()  # Обновляем таблицу
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить:\n{e}")


    def edit_user(self):
        """Изменяет ФИО и роль выбранного пользователя"""
        row = self.tableUsers.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return

        # === Проверка: ячейки не должны быть None ===
        id_item = self.tableUsers.item(row, 0)
        fio_item = self.tableUsers.item(row, 1)
        if not id_item or not fio_item:
            QMessageBox.warning(self, "Ошибка", "Данные не загружены")
            return

        user_id = int(id_item.text())
        old_fio = fio_item.text()

        # === Редактирование ФИО ===
        fio, ok = QInputDialog.getText(
            self, "Изменить ФИО", "Новое ФИО:", QLineEdit.EchoMode.Normal, old_fio
        )
        if not ok:
            return

        # === Редактирование роли ===
        role_item = self.tableUsers.item(row, 2)
        current_role = role_item.text() if role_item else "viewer"
        role, ok = QInputDialog.getItem(
            self, "Роль", "Роль:", ["admin", "user", "viewer"],
            ["admin", "user", "viewer"].index(current_role), False
        )
        if not ok:
            return

        # === Обновление в БД ===
        try:
            q = QSqlQuery(self.db.db)
            q.prepare("UPDATE users SET fio = ?, role = ? WHERE id = ?")
            q.bindValue(0, fio.strip())
            q.bindValue(1, role)
            q.bindValue(2, user_id)
            q.exec()
            self.load_users()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить:\n{e}")


    def delete_user(self):
        """Удаляет выбранного пользователя после подтверждения"""
        row = self.tableUsers.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return

        id_item = self.tableUsers.item(row, 0)
        fio_item = self.tableUsers.item(row, 1)
        if not id_item or not fio_item:
            return

        user_id = int(id_item.text())
        fio = fio_item.text()

        # === Подтверждение удаления ===
        reply = QMessageBox.question(
            self, "Удалить", f"Удалить пользователя {fio}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # === Удаление из БД ===
        try:
            q = QSqlQuery(self.db.db)
            q.prepare("DELETE FROM users WHERE id = ?")
            q.bindValue(0, user_id)
            q.exec()
            self.load_users()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить:\n{e}")


    def change_password(self):
        """Меняет пароль выбранного пользователя"""
        row = self.tableUsers.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return

        id_item = self.tableUsers.item(row, 0)
        fio_item = self.tableUsers.item(row, 1)
        if not id_item or not fio_item:
            return

        user_id = int(id_item.text())
        fio = fio_item.text()

        # === Ввод нового пароля ===
        password, ok = QInputDialog.getText(
            self, "Сменить пароль", f"Новый пароль для {fio}:",
            QLineEdit.EchoMode.Password
        )
        if not ok or not password:
            return

        # === Хэширование и обновление ===
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        try:
            q = QSqlQuery(self.db.db)
            q.prepare("UPDATE users SET password = ? WHERE id = ?")
            q.bindValue(0, hashed.decode('utf-8'))
            q.bindValue(1, user_id)
            q.exec()
            QMessageBox.information(self, "Успех", "Пароль изменён")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сменить пароль:\n{e}")