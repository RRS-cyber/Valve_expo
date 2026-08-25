from PySide6.QtWidgets import (
    QDialog, QInputDialog, QMessageBox, QTableWidgetItem, QLineEdit,
    QComboBox, QCheckBox, QLabel, QFormLayout, QVBoxLayout, QHBoxLayout,
    QPushButton, QFileDialog, QDialogButtonBox, QWidget
)
from PySide6.QtCore import Qt, QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtSql import QSqlQuery
from ui.users_window_ui import Ui_UsersWindow
from Styles import AppStyle
import bcrypt


# Факсимиле — рекомендуемый размер PNG с прозрачным фоном ~400×150 (до 600×200).
# Перед записью в БД нормализуем по ширине, чтобы дампы не пухли.
_FACSIMILE_MAX_W = 600


def _image_to_png_bytes(image: QImage) -> bytes:
    """QImage → PNG-байты (с прозрачностью), с ограничением ширины."""
    if image.width() > _FACSIMILE_MAX_W:
        image = image.scaledToWidth(_FACSIMILE_MAX_W, Qt.TransformationMode.SmoothTransformation)
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buf, "PNG")
    buf.close()
    return bytes(ba)


class UserEditDialog(QDialog):
    """Форма добавления/редактирования пользователя: ФИО, роль, должность,
    «может утверждать» и факсимиле (PNG → BYTEA). Пароль — только при добавлении."""

    def __init__(self, parent=None, *, with_password=False, fio="", role="viewer",
                 position="", can_approve=False, facsimile=None, active=True):
        super().__init__(parent)
        self.setWindowTitle("Пользователь")
        self.setMinimumWidth(420)
        self._facsimile = facsimile          # текущие байты PNG или None
        self._facsimile_changed = False      # менялось ли факсимиле в этой сессии
        self._with_password = with_password

        form = QFormLayout()
        self.editFio = QLineEdit(fio)
        form.addRow("ФИО:", self.editFio)

        if with_password:
            self.editPassword = QLineEdit()
            self.editPassword.setEchoMode(QLineEdit.EchoMode.Password)
            form.addRow("Пароль:", self.editPassword)

        self.comboRole = QComboBox()
        self.comboRole.addItems(["admin", "user", "viewer"])
        idx = self.comboRole.findText(role)
        self.comboRole.setCurrentIndex(idx if idx >= 0 else 2)
        form.addRow("Роль:", self.comboRole)

        self.editPosition = QLineEdit(position or "")
        form.addRow("Должность:", self.editPosition)

        self.checkApprove = QCheckBox("Может утверждать (утверждающий подписант)")
        self.checkApprove.setChecked(bool(can_approve))
        form.addRow("", self.checkApprove)

        self.checkActive = QCheckBox("Активен (снять — отправить в архив)")
        self.checkActive.setChecked(bool(active))
        form.addRow("", self.checkActive)

        # Факсимиле: превью + кнопки выбрать/очистить.
        self.labelFax = QLabel()
        self.labelFax.setFixedSize(220, 80)
        self.labelFax.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.labelFax.setStyleSheet("border: 1px solid #5A6B82; border-radius: 4px;")
        btnPick = QPushButton("Выбрать PNG…")
        btnClear = QPushButton("Очистить")
        btnPick.clicked.connect(self._pick_facsimile)
        btnClear.clicked.connect(self._clear_facsimile)
        faxBtns = QVBoxLayout()
        faxBtns.addWidget(btnPick)
        faxBtns.addWidget(btnClear)
        faxBtns.addStretch(1)
        faxRow = QHBoxLayout()
        faxRow.addWidget(self.labelFax)
        faxRow.addLayout(faxBtns)
        faxWrap = QWidget()
        faxWrap.setLayout(faxRow)
        form.addRow("Факсимиле:", faxWrap)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        root = QVBoxLayout(self)
        root.addLayout(form)
        root.addWidget(buttons)

        AppStyle.apply_to_widget(self)
        self._update_fax_preview()

    def _update_fax_preview(self):
        if self._facsimile:
            pm = QPixmap()
            pm.loadFromData(QByteArray(self._facsimile))
            if not pm.isNull():
                self.labelFax.setPixmap(pm.scaled(
                    self.labelFax.size(), Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation))
                return
        self.labelFax.setText("нет")

    def _pick_facsimile(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите факсимиле (PNG)", "", "Изображения (*.png *.jpg *.jpeg *.bmp)")
        if not path:
            return
        img = QImage(path)
        if img.isNull():
            QMessageBox.warning(self, "Ошибка", "Не удалось прочитать изображение.")
            return
        self._facsimile = _image_to_png_bytes(img)
        self._facsimile_changed = True
        self._update_fax_preview()

    def _clear_facsimile(self):
        self._facsimile = None
        self._facsimile_changed = True
        self._update_fax_preview()

    def _on_accept(self):
        if not self.editFio.text().strip():
            QMessageBox.warning(self, "Ошибка", "Введите ФИО.")
            return
        if self._with_password and not self.editPassword.text():
            QMessageBox.warning(self, "Ошибка", "Введите пароль.")
            return
        self.accept()

    def values(self) -> dict:
        return {
            "fio": self.editFio.text().strip(),
            "password": self.editPassword.text() if self._with_password else None,
            "role": self.comboRole.currentText(),
            "position": self.editPosition.text().strip(),
            "can_approve": self.checkApprove.isChecked(),
            "active": self.checkActive.isChecked(),
            "facsimile": self._facsimile,
            "facsimile_changed": self._facsimile_changed,
        }


class UsersWindow(QDialog, Ui_UsersWindow):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        AppStyle.apply_to_widget(self)
        self.db = db

        self.btnAdd.clicked.connect(self.add_user)
        self.btnEdit.clicked.connect(self.edit_user)
        self.btnDelete.clicked.connect(self.delete_user)
        self.btnChangePass.clicked.connect(self.change_password)
        self.btnClose.clicked.connect(self.close)

        self.load_users()

    def load_users(self):
        """Загружает пользователей: ФИО, роль, должность, признак утверждающего.
        id пользователя прячем в UserRole ячейки ФИО (для редактирования)."""
        self.tableUsers.setColumnCount(5)
        self.tableUsers.setHorizontalHeaderLabels(
            ["ФИО", "Роль", "Должность", "Утверждает", "Статус"])
        self.tableUsers.setRowCount(0)

        query = QSqlQuery(self.db.db)
        query.exec("SELECT id, fio, role, position, can_approve, active "
                   "FROM users ORDER BY active DESC, fio")
        row = 0
        while query.next():
            uid = query.value(0)
            values = [
                query.value(1) or "",                      # ФИО
                query.value(2) or "",                      # роль
                query.value(3) or "",                      # должность
                "Да" if query.value(4) else "Нет",         # утверждает
                "Активен" if query.value(5) else "Архив",  # статус
            ]
            self.tableUsers.insertRow(row)
            for col, val in enumerate(values):
                item = QTableWidgetItem(str(val))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, int(uid))
                self.tableUsers.setItem(row, col, item)
            row += 1
        self.tableUsers.resizeColumnsToContents()

    def _selected_user_id(self):
        row = self.tableUsers.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return None
        fio_item = self.tableUsers.item(row, 0)
        if not fio_item:
            return None
        return fio_item.data(Qt.ItemDataRole.UserRole)

    def add_user(self):
        dlg = UserEditDialog(self, with_password=True)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        v = dlg.values()
        hashed = bcrypt.hashpw(v["password"].encode('utf-8'), bcrypt.gensalt())
        try:
            q = QSqlQuery(self.db.db)
            q.prepare("INSERT INTO users (fio, password, role, position, can_approve, active, facsimile) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?)")
            q.bindValue(0, v["fio"])
            q.bindValue(1, hashed.decode('utf-8'))
            q.bindValue(2, v["role"])
            q.bindValue(3, v["position"] or None)
            q.bindValue(4, v["can_approve"])
            q.bindValue(5, v["active"])
            q.bindValue(6, QByteArray(v["facsimile"]) if v["facsimile"] else None)
            if not q.exec():
                raise Exception(q.lastError().text())
            self.load_users()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить:\n{e}")

    def edit_user(self):
        user_id = self._selected_user_id()
        if user_id is None:
            return
        # Полные данные пользователя (вкл. факсимиле) читаем по id.
        q = QSqlQuery(self.db.db)
        q.prepare("SELECT fio, role, position, can_approve, active, facsimile FROM users WHERE id = ?")
        q.bindValue(0, user_id)
        q.exec()
        if not q.next():
            QMessageBox.warning(self, "Ошибка", "Пользователь не найден")
            return
        fax = q.value(5)
        fax_bytes = bytes(fax) if isinstance(fax, QByteArray) and not fax.isEmpty() else None

        dlg = UserEditDialog(
            self, with_password=False,
            fio=q.value(0) or "", role=q.value(1) or "viewer",
            position=q.value(2) or "", can_approve=bool(q.value(3)),
            active=bool(q.value(4)), facsimile=fax_bytes)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        v = dlg.values()
        try:
            # Факсимиле переписываем только если его меняли — иначе оставляем как было.
            if v["facsimile_changed"]:
                qu = QSqlQuery(self.db.db)
                qu.prepare("UPDATE users SET fio=?, role=?, position=?, can_approve=?, active=?, facsimile=? WHERE id=?")
                qu.bindValue(0, v["fio"]); qu.bindValue(1, v["role"])
                qu.bindValue(2, v["position"] or None); qu.bindValue(3, v["can_approve"])
                qu.bindValue(4, v["active"])
                qu.bindValue(5, QByteArray(v["facsimile"]) if v["facsimile"] else None)
                qu.bindValue(6, user_id)
            else:
                qu = QSqlQuery(self.db.db)
                qu.prepare("UPDATE users SET fio=?, role=?, position=?, can_approve=?, active=? WHERE id=?")
                qu.bindValue(0, v["fio"]); qu.bindValue(1, v["role"])
                qu.bindValue(2, v["position"] or None); qu.bindValue(3, v["can_approve"])
                qu.bindValue(4, v["active"]); qu.bindValue(5, user_id)
            if not qu.exec():
                raise Exception(qu.lastError().text())
            self.load_users()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить:\n{e}")

    def delete_user(self):
        user_id = self._selected_user_id()
        if user_id is None:
            return
        row = self.tableUsers.currentRow()
        fio = self.tableUsers.item(row, 0).text()

        # Если пользователь встречается в испытаниях (исполнитель/подписант) — НЕ
        # удаляем (иначе факсимиле/должность пропадут из старых отчётов), а
        # отправляем в архив. Удаляем насовсем только «чистых» пользователей.
        refs = self.db.count_user_references(fio)
        if refs > 0:
            reply = QMessageBox.question(
                self, "В архив",
                f"Пользователь «{fio}» встречается в {refs} испытаниях как "
                f"исполнитель/подписант, поэтому удалить его нельзя.\n\n"
                f"Отправить в архив? (пропадёт из списков выбора, но факсимиле и "
                f"должность сохранятся для старых отчётов)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.db.set_user_active(user_id, False)
                self.load_users()
            return

        reply = QMessageBox.question(
            self, "Удалить", f"Пользователь «{fio}» нигде не используется. Удалить насовсем?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            q = QSqlQuery(self.db.db)
            q.prepare("DELETE FROM users WHERE id = ?")
            q.bindValue(0, user_id)
            q.exec()
            self.load_users()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить:\n{e}")

    def change_password(self):
        user_id = self._selected_user_id()
        if user_id is None:
            return
        row = self.tableUsers.currentRow()
        fio = self.tableUsers.item(row, 0).text()
        password, ok = QInputDialog.getText(
            self, "Сменить пароль", f"Новый пароль для {fio}:",
            QLineEdit.EchoMode.Password)
        if not ok or not password:
            return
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
