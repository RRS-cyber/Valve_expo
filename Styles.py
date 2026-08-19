import sys
from PySide6.QtGui import QFont, QPalette, QColor
from PySide6.QtWidgets import QApplication

try:
    from debug_log import log
except Exception:  # debug_log не обязателен для работы приложения
    def log(msg):  # type: ignore
        pass


class AppStyle:
    """Единый источник оформления программы (цвета, шрифты, размеры, QSS).

    Поддерживает две темы: 'light' (по умолчанию) и 'dark' (в стиле VS Code Dark+).
    Активная тема хранится в атрибутах класса (AppStyle.BG_CARD и т.д.), поэтому
    весь остальной код продолжает обращаться к AppStyle.BG_CARD как раньше — при
    переключении темы эти атрибуты просто обновляются методом set_theme().
    """

    # === ПАЛИТРА: СВЕТЛАЯ ТЕМА ===
    LIGHT = {
        "BG_MAIN":        "#F8F9FA",   # Фон окон
        "BG_CARD":        "#FFFFFF",   # Фон карточек / групп
        "ACCENT":         "#1E3A8A",   # Основной акцент (тёмно-синий)
        "ACCENT_HOVER":   "#1E40AF",
        "ACCENT_LIGHT":   "#3B82F6",   # Синий для акцентных кнопок
        "TITLE_COLOR":    "#1E3A8A",   # Заголовки групп
        "TEXT":           "#1F2937",   # Основной текст
        "TEXT_MUTED":     "#6B7280",   # Второстепенный текст
        "BORDER":         "#E5E7EB",
        "BORDER2":        "#262627",
        "BORDER_LIGHT":   "#D1D5DB",
        "INPUT_BG":       "#FFFFFF",   # Фон полей ввода / таблиц
        "INPUT_TEXT":     "#1F2937",
        "ALT_ROW":        "#F9FAFB",   # Чередование строк таблицы
        "GRID_COLOR":     "#D1D5DB",   # Линии сетки таблиц (границы ячеек)
        "HEADER_BG":      "#E5E7EB",   # Заголовки таблиц
        "SELECTION":      "#3B82F6",   # Выделение
        "SELECTION_TEXT": "#FFFFFF",
        "MENU_BG":        "#FFFFFF",
        "MENU_HOVER":     "#EFF6FF",
        "MENU_TEXT":      "#1F2937",
        "TOOLBAR_BG":     "#FFFFFF",
        "STATUSBAR_BG":   "#F8F9FA",
        "TOOLTIP_BG":     "#FFFFFF",
        "TOOLTIP_TEXT":   "#1F2937",
        "DISABLED_TEXT":  "#9CA3AF",
        "DISABLED_BG":    "#F3F4F6",
    }

    # === ПАЛИТРА: ТЁМНАЯ ТЕМА (VS Code Dark+) ===
    DARK = {
        "BG_MAIN":        "#1E1E1E",   # Основной фон (как редактор VS Code)
        "BG_CARD":        "#252526",   # Панели / группы (боковая панель VS Code)
        "ACCENT":         "#0E639C",   # Синяя кнопка VS Code
        "ACCENT_HOVER":   "#1177BB",
        "ACCENT_LIGHT":   "#1177BB",
        "TITLE_COLOR":    "#4FC1FF",   # Голубой заголовок (символы VS Code)
        "TEXT":           "#D4D4D4",   # Основной текст редактора
        "TEXT_MUTED":     "#9DA5B4",
        "BORDER":         "#3C3C3C",
        "BORDER2":        "#454545",
        "BORDER_LIGHT":   "#4B4B4B",
        "INPUT_BG":       "#3C3C3C",   # Фон полей ввода VS Code
        "INPUT_TEXT":     "#D4D4D4",
        "ALT_ROW":        "#2A2A2B",
        "GRID_COLOR":     "#5A5A5A",   # Светло-серые линии сетки — видны границы ячеек
        "HEADER_BG":      "#2D2D30",
        "SELECTION":      "#094771",   # Выделение строки в списках VS Code
        "SELECTION_TEXT": "#FFFFFF",
        "MENU_BG":        "#252526",
        "MENU_HOVER":     "#094771",
        "MENU_TEXT":      "#D4D4D4",
        "TOOLBAR_BG":     "#2D2D30",
        "STATUSBAR_BG":   "#2D2D30",
        "TOOLTIP_BG":     "#252526",
        "TOOLTIP_TEXT":   "#D4D4D4",
        "DISABLED_TEXT":  "#6B6B6B",
        "DISABLED_BG":    "#2D2D30",
    }

    current_theme = "light"

    # === Активные значения (по умолчанию — светлая тема; обновляются set_theme) ===
    BG_MAIN        = LIGHT["BG_MAIN"]
    BG_CARD        = LIGHT["BG_CARD"]
    ACCENT         = LIGHT["ACCENT"]
    ACCENT_HOVER   = LIGHT["ACCENT_HOVER"]
    ACCENT_LIGHT   = LIGHT["ACCENT_LIGHT"]
    TITLE_COLOR    = LIGHT["TITLE_COLOR"]
    TEXT           = LIGHT["TEXT"]
    TEXT_MUTED     = LIGHT["TEXT_MUTED"]
    BORDER         = LIGHT["BORDER"]
    BORDER2        = LIGHT["BORDER2"]
    BORDER_LIGHT   = LIGHT["BORDER_LIGHT"]
    INPUT_BG       = LIGHT["INPUT_BG"]
    INPUT_TEXT     = LIGHT["INPUT_TEXT"]
    ALT_ROW        = LIGHT["ALT_ROW"]
    GRID_COLOR     = LIGHT["GRID_COLOR"]
    HEADER_BG      = LIGHT["HEADER_BG"]
    SELECTION      = LIGHT["SELECTION"]
    SELECTION_TEXT = LIGHT["SELECTION_TEXT"]
    MENU_BG        = LIGHT["MENU_BG"]
    MENU_HOVER     = LIGHT["MENU_HOVER"]
    MENU_TEXT      = LIGHT["MENU_TEXT"]
    TOOLBAR_BG     = LIGHT["TOOLBAR_BG"]
    STATUSBAR_BG   = LIGHT["STATUSBAR_BG"]
    TOOLTIP_BG     = LIGHT["TOOLTIP_BG"]
    TOOLTIP_TEXT   = LIGHT["TOOLTIP_TEXT"]
    DISABLED_TEXT  = LIGHT["DISABLED_TEXT"]
    DISABLED_BG    = LIGHT["DISABLED_BG"]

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

    # ──────────────────────────────────────────────────────────────────────
    # Переключение темы
    # ──────────────────────────────────────────────────────────────────────
    @classmethod
    def set_theme(cls, name: str):
        """Обновляет активные цвета класса из выбранной палитры ('light'/'dark')."""
        palette = cls.DARK if name == "dark" else cls.LIGHT
        for key, value in palette.items():
            setattr(cls, key, value)
        cls.current_theme = "dark" if name == "dark" else "light"

    @classmethod
    def build_qpalette(cls) -> QPalette:
        """QPalette для нативных элементов (индикаторы чекбоксов, тултипы, меню)."""
        p = QPalette()
        p.setColor(QPalette.ColorRole.Window,          QColor(cls.BG_MAIN))
        p.setColor(QPalette.ColorRole.WindowText,      QColor(cls.TEXT))
        p.setColor(QPalette.ColorRole.Base,            QColor(cls.INPUT_BG))
        p.setColor(QPalette.ColorRole.AlternateBase,   QColor(cls.ALT_ROW))
        p.setColor(QPalette.ColorRole.Text,            QColor(cls.INPUT_TEXT))
        p.setColor(QPalette.ColorRole.Button,          QColor(cls.BG_CARD))
        p.setColor(QPalette.ColorRole.ButtonText,      QColor(cls.TEXT))
        p.setColor(QPalette.ColorRole.ToolTipBase,     QColor(cls.TOOLTIP_BG))
        p.setColor(QPalette.ColorRole.ToolTipText,     QColor(cls.TOOLTIP_TEXT))
        p.setColor(QPalette.ColorRole.Highlight,       QColor(cls.SELECTION))
        p.setColor(QPalette.ColorRole.HighlightedText, QColor(cls.SELECTION_TEXT))
        p.setColor(QPalette.ColorRole.PlaceholderText, QColor(cls.TEXT_MUTED))
        p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text,       QColor(cls.DISABLED_TEXT))
        p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(cls.DISABLED_TEXT))
        p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(cls.DISABLED_TEXT))
        return p

    @staticmethod
    def apply_native_titlebar(widget, force_light: bool = False):
        """Windows: перекрашивает системный заголовок окна (title bar) под текущую тему.

        Использует DWM-атрибут DWMWA_USE_IMMERSIVE_DARK_MODE (20; на старых сборках 19).
        На не-Windows платформах ничего не делает.

        force_light=True — игнорирует активную тему приложения и красит titlebar
        светлым в любом случае. Нужен окнам, которые всегда должны быть светлыми
        (например AnalyticsWindow), даже когда включена тёмная тема всего приложения.
        """
        if sys.platform != "win32":
            return
        try:
            import ctypes
            from ctypes import wintypes
            # HWND оборачиваем в c_void_p (wintypes.HWND) — иначе на 64-бит хэндл
            # обрезается до 32 бит и вызов уходит "в никуда".
            hwnd = wintypes.HWND(int(widget.winId()))
            dark = ctypes.c_int(1 if (AppStyle.current_theme == "dark" and not force_light) else 0)
            dwm = ctypes.windll.dwmapi
            for attr in (20, 19):   # 20 — Win10 2004+, 19 — более ранние сборки
                dwm.DwmSetWindowAttribute(
                    hwnd, ctypes.c_uint(attr), ctypes.byref(dark), ctypes.sizeof(dark)
                )
            # Принудительная перерисовка рамки окна (иначе цвет обновится только при resize)
            SWP_NOMOVE, SWP_NOSIZE, SWP_NOZORDER, SWP_FRAMECHANGED = 0x2, 0x1, 0x4, 0x20
            ctypes.windll.user32.SetWindowPos(
                hwnd, wintypes.HWND(0), 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED
            )
        except Exception as e:
            print(f"Не удалось перекрасить заголовок окна: {e}")

    @classmethod
    def apply_theme(cls, name: str):
        """Переключает тему на уровне всего приложения и обновляет открытые окна."""
        cls.set_theme(name)
        app = QApplication.instance()
        if app is None:
            return
        qss = cls.global_stylesheet()
        app.setStyleSheet(qss)           # общий стиль для меню, тултипов, будущих окон
        app.setPalette(cls.build_qpalette())
        # Обновляем уже открытые окна, которые задали собственный stylesheet.
        # ВАЖНО: не фильтруем по isVisible() — при старте приложения этот метод
        # вызывается из MainWindow.__init__() ДО window.show(), то есть само
        # главное окно на этот момент ещё невидимо. Если пропускать невидимые
        # окна, титлбар MainWindow не перекрашивался бы при запуске и оставался
        # бы дефолтным (тёмным на тёмной Windows), выправляясь только после
        # ручного переключения темы пользователем — реальный баг, который был.
        # Пропускаем только окна с property("themeLocked") — они всегда светлые
        # (например AnalyticsWindow) и сами отвечают за своё оформление.
        windows = app.topLevelWidgets()
        log(f"apply_theme({name}): окон для перекраски = {len(windows)}")
        for i, w in enumerate(windows):
            if w.property("themeLocked"):
                continue
            log(f"  [{i}] перекраска {type(w).__name__} '{w.objectName()}'")
            if w.styleSheet():
                w.setStyleSheet(qss)
            w.setFont(QFont(cls.FONT_FAMILY, cls.FONT_SIZE_BASE))
            st = w.style()
            if st:
                st.unpolish(w)
                st.polish(w)
            w.update()
            cls.apply_native_titlebar(w)   # системный заголовок — тоже под тему
        log(f"apply_theme({name}): готово")

    @staticmethod
    def global_stylesheet() -> str:
        return f"""
        /* === ГЛОБАЛЬНЫЙ ФОН === */
        QMainWindow, QDialog, QWidget {{
            color: {AppStyle.TEXT};
            font-family: '{AppStyle.FONT_FAMILY}';
            font-size: {AppStyle.FONT_SIZE_BASE}pt;
        }}
        QMainWindow, QDialog {{
            background-color: {AppStyle.BG_MAIN};
        }}

        /* Текст стандартных подписей/переключателей — по активной теме */
        QLabel, QCheckBox, QRadioButton {{
            color: {AppStyle.TEXT};
            background: transparent;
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
            color: {AppStyle.TITLE_COLOR};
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
        }}
        QPushButton:hover {{
            background-color: {AppStyle.ACCENT_HOVER};
        }}
        QPushButton:disabled {{
            background-color: {AppStyle.DISABLED_BG};
            color: {AppStyle.DISABLED_TEXT};
        }}
        QPushButton#btnGenerateReport, QPushButton#btnPrimary {{
            background-color: {AppStyle.ACCENT_LIGHT};
            font-weight: bold;
        }}
        QPushButton#btnGenerateReport:hover {{
            background-color: {AppStyle.ACCENT_HOVER};
        }}

        /* === ТАБЫ === */
        QTabWidget::pane {{
            border: 1px solid {AppStyle.BORDER};
            border-radius: {AppStyle.BORDER_RADIUS}px;
            background-color: {AppStyle.BG_CARD};
            top: -1px;
        }}
        QTabBar::tab {{
            background-color: {AppStyle.HEADER_BG};
            color: {AppStyle.TEXT};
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
        QLineEdit, QComboBox, QSpinBox, QDateEdit, QDateTimeEdit, QTextEdit, QPlainTextEdit,
        QTableWidget, QTableView {{
            border: 1px solid {AppStyle.BORDER_LIGHT};
            border-radius: {AppStyle.BORDER_RADIUS}px;
            padding: 6px;
            background-color: {AppStyle.INPUT_BG};
            color: {AppStyle.INPUT_TEXT};
            selection-background-color: {AppStyle.SELECTION};
            selection-color: {AppStyle.SELECTION_TEXT};
        }}
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus, QDateTimeEdit:focus,
        QTextEdit:focus, QPlainTextEdit:focus {{
            border: 2px solid {AppStyle.ACCENT_LIGHT};
            padding: 5px;
        }}
        QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDateEdit:disabled,
        QTextEdit:disabled, QPlainTextEdit:disabled {{
            background-color: {AppStyle.DISABLED_BG};
            color: {AppStyle.DISABLED_TEXT};
        }}
        /* Выпадающий список комбобокса */
        QComboBox QAbstractItemView {{
            background-color: {AppStyle.MENU_BG};
            color: {AppStyle.MENU_TEXT};
            border: 1px solid {AppStyle.BORDER};
            selection-background-color: {AppStyle.SELECTION};
            selection-color: {AppStyle.SELECTION_TEXT};
        }}

        /* === ТАБЛИЦЫ === */
        QTableWidget, QTableView {{
            gridline-color: {AppStyle.GRID_COLOR};
            alternate-background-color: {AppStyle.ALT_ROW};
        }}
        QHeaderView::section {{
            background-color: {AppStyle.HEADER_BG};
            padding: 8px;
            border: none;
            font-weight: bold;
            color: {AppStyle.TEXT};
        }}
        QTableCornerButton::section {{
            background-color: {AppStyle.HEADER_BG};
            border: none;
        }}

        /* === СПИСКИ ФОТО === */
        QListWidget {{
            border: 1px solid {AppStyle.BORDER_LIGHT};
            border-radius: {AppStyle.BORDER_RADIUS}px;
            background-color: {AppStyle.INPUT_BG};
            color: {AppStyle.INPUT_TEXT};
        }}
        QListWidget::item {{
            padding: 4px;
            border-bottom: 1px solid {AppStyle.BORDER_LIGHT};
        }}
        QListWidget::item:selected {{
            background-color: {AppStyle.SELECTION};
            color: {AppStyle.SELECTION_TEXT};
        }}

        /* === МЕНЮ === */
        QMenu {{
            background-color: {AppStyle.MENU_BG};
            color: {AppStyle.MENU_TEXT};
            border: 1px solid {AppStyle.BORDER};
            border-radius: 6px;
            padding: 4px;
        }}
        QMenu::item {{
            padding: 7px 20px 7px 12px;
            border-radius: 4px;
        }}
        QMenu::item:selected {{
            background-color: {AppStyle.MENU_HOVER};
            color: {AppStyle.TEXT};
        }}
        QMenu::separator {{
            height: 1px;
            background: {AppStyle.BORDER};
            margin: 3px 8px;
        }}
        QMenuBar {{
            background-color: {AppStyle.TOOLBAR_BG};
            color: {AppStyle.TEXT};
        }}
        QMenuBar::item:selected {{
            background-color: {AppStyle.MENU_HOVER};
        }}

        /* === ТУЛТИПЫ === */
        QToolTip {{
            background-color: {AppStyle.TOOLTIP_BG};
            color: {AppStyle.TOOLTIP_TEXT};
            border: 1px solid {AppStyle.BORDER};
            padding: 4px;
        }}

        /* === СКРОЛЛБАРЫ === */
        QScrollBar:vertical {{
            border: none;
            background: {AppStyle.BG_CARD};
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
            background: {AppStyle.ACCENT_LIGHT};
        }}
        QScrollBar:horizontal {{
            border: none;
            background: {AppStyle.BG_CARD};
            height: 12px;
            margin: 0px;
            border-radius: 6px;
        }}
        QScrollBar::handle:horizontal {{
            background: {AppStyle.BORDER_LIGHT};
            min-width: 20px;
            border-radius: 6px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background: {AppStyle.ACCENT_LIGHT};
        }}

        /* === ТУЛБАР / ПАНЕЛЬ ФИЛЬТРОВ === */
        QWidget#topToolbar, QWidget#filterPanel {{
            background-color: {AppStyle.TOOLBAR_BG};
            border-bottom: 1px solid {AppStyle.BORDER};
        }}

        /* ══════════════════════════════════════════════════════
           КНОПКИ ТУЛБАРА — редактируй размер ТОЛЬКО здесь.
           Высота контейнера задаётся в main_window_ui.py:
             topToolbar.setMaximumSize(..., 55)  ← меняй 55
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

    @classmethod
    def light_stylesheet(cls) -> str:
        """QSS всегда светлой темы, независимо от текущей активной темы приложения.

        Нужен окнам, которые должны оставаться светлыми, даже когда в приложении
        включена тёмная тема (например AnalyticsWindow — графики matplotlib там
        рисуются с белым фоном, тёмная тема их только испортит).
        Временно переключает активные атрибуты класса на LIGHT, строит QSS-строку
        (значения подставляются сразу, а не по ссылке) и возвращает атрибуты обратно —
        на активную тему остального приложения это не влияет.
        """
        prev_theme = cls.current_theme
        prev_values = {key: getattr(cls, key) for key in cls.LIGHT}
        cls.set_theme("light")
        qss = cls.global_stylesheet()
        for key, value in prev_values.items():
            setattr(cls, key, value)
        cls.current_theme = prev_theme
        return qss

    @classmethod
    def light_qpalette(cls) -> QPalette:
        """QPalette всегда светлой темы — аналог light_stylesheet() для нативных элементов."""
        prev_theme = cls.current_theme
        prev_values = {key: getattr(cls, key) for key in cls.LIGHT}
        cls.set_theme("light")
        palette = cls.build_qpalette()
        for key, value in prev_values.items():
            setattr(cls, key, value)
        cls.current_theme = prev_theme
        return palette

    @staticmethod
    def set_global_font(widget):
        font = QFont(AppStyle.FONT_FAMILY, AppStyle.FONT_SIZE_BASE)
        widget.setFont(font)

    @staticmethod
    def apply_to_widget(widget):
        """Применить текущий стиль к конкретному виджету (окну)."""
        widget.setStyleSheet(AppStyle.global_stylesheet())
        AppStyle.set_global_font(widget)
