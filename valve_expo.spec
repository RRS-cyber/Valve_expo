# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller-спека сборки Valve_expo (one-folder).

Разворачивание: см. заметку valve-expo-deployment.
- one-folder (НЕ one-file) — быстрее старт с сетевого шара.
- Вшиты 5 DLL PostgreSQL (libpq + спутники) → на клиентах PostgreSQL не нужен.
- Qt-драйвер qsqlpsql.dll подтягивается хуком PySide6 (проверяется после сборки).
- Иконки/логотип уже в resources_rc.py (Qt qrc) — папку icons НЕ тащим.
- schema.sql и fonts/ вшиты как данные (нужны в рантайме: создание схемы / шрифты PDF).
- db_config.json в бандл НЕ кладём — он копируется РЯДОМ с .exe (один на всех, host=IP сервера).

Сборка:  .venv\Scripts\pyinstaller.exe valve_expo.spec --noconfirm
Результат: dist\valve_expo\valve_expo.exe
"""

import os

# Первую (отладочную) сборку удобно делать с консолью, чтобы видеть трейсбеки.
# Для «боевой» сборки поставить DEBUG_CONSOLE = False (окно без консоли).
DEBUG_CONSOLE = False

PG_BIN = r"C:\Program Files\PostgreSQL\17\bin"
PG_DLLS = [
    "libpq.dll",
    "libcrypto-3-x64.dll",
    "libssl-3-x64.dll",
    "libintl-9.dll",
    "libiconv-2.dll",
]

# 5 DLL PostgreSQL кладём в корень бандла (_internal). database._prepare_libpq
# при frozen добавляет этот каталог в поиск DLL, поэтому QPSQL их находит.
binaries = [(os.path.join(PG_BIN, dll), ".") for dll in PG_DLLS]

datas = [
    ("schema.sql", "."),      # применяется только на пустой БД (первый запуск сервера)
    ("fonts", "fonts"),       # reportlab грузит .ttf по пути (PDF-отчёты)
]

# Тяжёлые/условные модули импортируются лениво внутри функций — перечислим явно,
# чтобы анализатор их точно включил.
hiddenimports = [
    "resources_rc",
    "pandas",
    "matplotlib",
    "openpyxl",
    "reportlab",
    "bcrypt",
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="valve_expo",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=DEBUG_CONSOLE,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="logo.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="valve_expo",
)
