from PySide6.QtWidgets import QDialog, QMessageBox, QApplication, QLabel
from PySide6.QtGui import QPixmap
from PySide6.QtSql import QSqlQuery
from PySide6.QtCore import Qt, QSettings
from ui.login_window_ui import Ui_LoginWindow
import resources_rc  # noqa: F401 — регистрирует встроенные ресурсы :/...
from Styles import AppStyle  # Подключение стиля
from version import VERSION_LABEL
import bcrypt  # Для хэшей
import os

class LoginWindow(QDialog, Ui_LoginWindow):
    def __init__(self, db):
        super().__init__()
        self.setupUi(self)
        AppStyle.apply_to_widget(self)  # Стиль

        screen = QApplication.primaryScreen().geometry()
        self.move(
            (screen.width() - self.width()) // 2,
            (screen.height() - self.height()) // 2 + 100  # +100px вниз
        )

        self.db = db  # База данных
        self.user = None  # Залогиненный пользователь

        # === ЗАПОЛНЯЕМ ФИО ИЗ БД ===
        query = QSqlQuery(self.db.db)
        query.exec("SELECT fio FROM users WHERE active = TRUE ORDER BY fio")
        while query.next():
            self.comboBoxFIO.addItem(query.value(0))

        # === ПОСЛЕДНИЙ ПОЛЬЗОВАТЕЛЬ === предвыбираем ФИО из прошлого входа
        # (хранится локально на этой машине в QSettings; пароль не запоминаем).
        self._settings = QSettings("ValveExpo", "ValveExpo")
        last_fio = self._settings.value("login/last_fio", "", type=str)
        if last_fio:
            idx = self.comboBoxFIO.findText(last_fio)
            if idx >= 0:
                self.comboBoxFIO.setCurrentIndex(idx)

        # === ЛОГОТИП С ПРОПОРЦИЯМИ ===
        # Логотип берётся из встроенных ресурсов (:/logo.png) — работает при любом
        # рабочем каталоге и в собранном .exe. isNull() покрывает и случай "не найден".
        pixmap = QPixmap(":/logo.png")
        if not pixmap.isNull():
            # Масштабируем до 100x100, сохраняя пропорции
            scaled_pixmap = pixmap.scaled(
                100, 100,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.labelLogo.setPixmap(scaled_pixmap)
        else:
            self.labelLogo.setText("Ошибка загрузки логотипа")

        self.btnLogin.clicked.connect(self.login)  # Вход
        self.btnViewMode.clicked.connect(self.view_mode)  # Просмотр

        # === ЦЕНТРИРОВАНИЕ ===
        screen = QApplication.primaryScreen().geometry()
        self.move((screen.width() - self.width()) // 2, (screen.height() - self.height()) // 2 + 100)

        self.btnLogin.clicked.connect(self.login)
        self.btnViewMode.clicked.connect(self.view_mode)

        # === ВЕРСИЯ ПРИЛОЖЕНИЯ === (мелким приглушённым текстом внизу окна)
        self.labelVersion = QLabel(f"Версия {VERSION_LABEL}", self)
        self.labelVersion.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.labelVersion.setStyleSheet("color: #8A97A8; font-size: 11px;")
        self.layout().addWidget(self.labelVersion)


    def login(self):  # Аутентификация
        fio = self.comboBoxFIO.currentText()
        password = self.lineEditPassword.text().strip()
        if not fio or not password:
            QMessageBox.warning(self, "Ошибка", "Введите ФИО и пароль")
            return

        query = QSqlQuery(self.db.db)
        query.prepare("SELECT fio, password, role FROM users WHERE fio = ?")
        query.bindValue(0, fio)
        query.exec()
        if query.next():
            stored_password = query.value(1)
            if bcrypt.checkpw(password.encode('utf-8'), stored_password.encode('utf-8')):
                self.user = {"fio": fio, "role": query.value(2)}
                self._settings.setValue("login/last_fio", fio)  # запомним для след. запуска
                self.accept()  # Закрываем с OK
                return
        QMessageBox.warning(self, "Ошибка", "Неверные ФИО или пароль")

    def view_mode(self):  # Режим просмотра
        self.user = {"fio": "Viewer", "role": "viewer"}
        self.accept()  # Закрываем с OK