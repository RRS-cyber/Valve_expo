from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

class AppStyle:
    # === ЦВЕТА ===
    BG_MAIN = "#F8F9FA"           # Фон окон
    BG_CARD = "#FFFFFF"           # Фон карточек
    ACCENT = "#1E3A8A"            # Тёмно-синий (основной)
    ACCENT_HOVER = "#1E40AF"
    ACCENT_LIGHT = "#3B82F6"      # Синий для кнопок
    TEXT = "#1F2937"
    BORDER = "#E5E7EB"
    BORDER2 = "#262627"
    BORDER_LIGHT = "#D1D5DB"

    # === ШРИФТЫ ===
    FONT_FAMILY = "Segoe UI, Arial, sans-serif"
    FONT_SIZE_BASE = 10
    FONT_SIZE_TITLE = 12
    FONT_SIZE_SMALL = 9

    # === РАЗМЕРЫ ===
    PADDING = 8
    MARGIN = 8
    BORDER_RADIUS = 4
    BUTTON_HEIGHT = 32

    @staticmethod
    def global_stylesheet() -> str:
        return f"""
        /* === ГЛОБАЛЬНЫЙ ФОН === */
        QMainWindow, QDialog {{
            background-color: {AppStyle.BG_MAIN};
            color: {AppStyle.TEXT};
            font-family: '{AppStyle.FONT_FAMILY}';
            font-size: {AppStyle.FONT_SIZE_BASE}pt;
        }}

        /* === КАРТОЧКИ === */
        QGroupBox {{
            font-weight: bold;
            border: 1px solid {AppStyle.BORDER};
            border-radius: {AppStyle.BORDER_RADIUS}px;
            margin: {AppStyle.MARGIN}px;
            padding-top: 16px;
            background-color: {AppStyle.BG_CARD};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 {AppStyle.PADDING}px;
            color: {AppStyle.ACCENT};
            font-size: {AppStyle.FONT_SIZE_TITLE}pt;
        }}

        /* === КНОПКИ (глобально) === */
        QPushButton {{
            background-color: {AppStyle.ACCENT};
            color: white;
            border: none;
            padding: {AppStyle.PADDING}px 16px;
            border-radius: {AppStyle.BORDER_RADIUS}px;
            font-weight: 500;
            /* min-height здесь НЕ задаём — управляем через тулбар ниже */
        }}
        QPushButton:hover {{
            background-color: {AppStyle.ACCENT_HOVER};
        }}
        QPushButton#btnGenerateReport, QPushButton#btnPrimary {{
            background-color: {AppStyle.ACCENT_LIGHT};
            font-weight: bold;
        }}
        QPushButton#btnGenerateReport:hover {{
            background-color: #2563EB;
        }}

        /* === ТАБЫ === */
        QTabWidget::pane {{
            border: 1px solid {AppStyle.BORDER};
            border-radius: {AppStyle.BORDER_RADIUS}px;
            background-color: {AppStyle.BG_CARD};
            top: -1px;
        }}
        QTabBar::tab {{
            background-color: {AppStyle.BORDER};
            padding: 10px 20px;
            margin-right: 2px;
            border-top-left-radius: {AppStyle.BORDER_RADIUS}px;
            border-top-right-radius: {AppStyle.BORDER_RADIUS}px;
            min-width: 100px;
        }}
        QTabBar::tab:selected {{
            background-color: {AppStyle.ACCENT};
            color: white;
        }}
        QTabBar::tab:hover:!selected {{
            background-color: {AppStyle.BORDER_LIGHT};
        }}

        /* === ПОЛЯ ВВОДА === */
        QLineEdit, QComboBox, QSpinBox, QDateEdit, QDateTimeEdit, QTextEdit, QTableWidget {{
            border: 1px solid {AppStyle.BORDER_LIGHT};
            border-radius: {AppStyle.BORDER_RADIUS}px;
            padding: 6px;
            background-color: white;
            selection-background-color: {AppStyle.ACCENT_LIGHT};
        }}
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus, QDateTimeEdit:focus {{
            border: 2px solid {AppStyle.ACCENT};
            padding: 5px;
        }}

        /* === ТАБЛИЦЫ === */
        QTableWidget {{
            gridline-color: {AppStyle.BORDER};
            alternate-background-color: #F9FAFB;
        }}
        QHeaderView::section {{
            background-color: {AppStyle.BORDER};
            padding: 8px;
            border: none;
            font-weight: bold;
            color: {AppStyle.TEXT};
        }}

        /* === СПИСКИ ФОТО === */
        QListWidget {{
            border: 1px solid {AppStyle.BORDER_LIGHT};
            border-radius: {AppStyle.BORDER_RADIUS}px;
            background-color: white;
        }}
        QListWidget::item {{
            padding: 4px;
            border-bottom: 1px solid {AppStyle.BORDER_LIGHT};
        }}
        QListWidget::item:selected {{
            background-color: {AppStyle.ACCENT_LIGHT};
            color: white;
        }}

        /* === СКРОЛЛБАРЫ === */
        QScrollBar:vertical {{
            border: none;
            background: {AppStyle.BORDER};
            width: 12px;
            margin: 0px;
            border-radius: 6px;
        }}
        QScrollBar::handle:vertical {{
            background: {AppStyle.BORDER_LIGHT};
            min-height: 20px;
            border-radius: 6px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {AppStyle.ACCENT};
        }}
            
        /* === ТУЛБАР === */
        QWidget#topToolbar, QWidget#filterPanel {{
            background-color: #ffffff;
            border-bottom: 1px solid #e5e7eb;
        }}

        /* ══════════════════════════════════════════════════════
           КНОПКИ ТУЛБАРА — редактируй размер ТОЛЬКО здесь.
           Высота контейнера задаётся в main_window_ui.py:
             topToolbar.setMaximumSize(..., 55)  ← меняй 55
           Если кнопки не влезают — увеличь оба значения.
        ══════════════════════════════════════════════════════ */
        QWidget#topToolbar QPushButton {{
            min-height: 30px;      /* ← высота кнопок  */
            padding: 4px 14px;     /* ← отступы        */
            font-size: 9.5pt;      /* ← шрифт          */
            border-radius: 6px;
        }}


        /* Убираем стрелки у QDateEdit и делаем компактнее */
        QDateEdit {{
            max-width: 135px;
            min-width: 120px;
        }}

        QDateEdit::down-button, QDateEdit::up-button {{
            width: 16px;
        }}

        """

    @staticmethod
    def set_global_font(widget):
        font = QFont(AppStyle.FONT_FAMILY, AppStyle.FONT_SIZE_BASE)
        widget.setFont(font)

    @staticmethod
    def apply_to_widget(widget):
        """Применить стиль к конкретному виджету"""
        widget.setStyleSheet(AppStyle.global_stylesheet())
        AppStyle.set_global_font(widget)