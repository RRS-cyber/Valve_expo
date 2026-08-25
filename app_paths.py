"""Пути к файлам, устойчивые к сборке PyInstaller (one-folder).

Проблема: во всём проекте пути считались как `os.path.dirname(__file__)`. В
собранном .exe это указывает ВНУТРЬ распакованного бандла (`_internal`), а не
туда, куда нужно:
  - `db_config.json` должен лежать РЯДОМ с .exe (один конфиг на всех, host = IP
    сервера) — это writable-каталог приложения → app_dir();
  - `schema.sql`, `fonts/` — только читаются, кладутся В бандл → bundle_dir();
  - `debug.log` при работе с сетевого шара нельзя писать в общий каталог (все
    машины писали бы в один файл) → пишем в локальный профиль → log_dir().

В режиме разработки (не frozen) все три сводятся к корню проекта, поэтому
текущее поведение при запуске из исходников не меняется (кроме debug.log,
который в dev остаётся в корне).
"""
import os
import sys

# Корень проекта в dev-режиме = папка, где лежит этот модуль.
_SRC_DIR = os.path.dirname(os.path.abspath(__file__))


def is_frozen() -> bool:
    """True, если запущены как собранный PyInstaller-бандл."""
    return bool(getattr(sys, "frozen", False))


def bundle_dir() -> str:
    """Каталог с вшитыми read-only ресурсами (schema.sql, fonts/).

    frozen: `sys._MEIPASS` — распакованный бандл (в one-folder это `_internal`).
    dev:    корень проекта.
    """
    if is_frozen():
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return _SRC_DIR


def app_dir() -> str:
    """Каталог приложения — где лежит .exe (или корень проекта в dev).

    Сюда кладётся db_config.json (рядом с .exe, один на всех).
    """
    if is_frozen():
        return os.path.dirname(sys.executable)
    return _SRC_DIR


def log_dir() -> str:
    """Локальный (per-user, per-machine) каталог для логов.

    frozen: %LOCALAPPDATA%\\ValveExpo — чтобы машины не писали в общий файл на
            сетевом шаре. Каталог создаётся при первом обращении.
    dev:    корень проекта (поведение как было).
    """
    if not is_frozen():
        return _SRC_DIR
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "ValveExpo")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        return app_dir()
    return d


def resource_path(*parts: str) -> str:
    """Абсолютный путь к вшитому ресурсу: resource_path('fonts', 'DejaVuSans.ttf')."""
    return os.path.join(bundle_dir(), *parts)


def to_unc_path(path: str) -> str:
    """Путь с буквы подключённого сетевого диска (Z:\\...) → UNC (\\\\server\\share\\...).

    Зачем: фото испытаний лежат на сетевом сервере и путь сохраняется в БД. Если
    пользователь выберет фото через подключённый диск (Z:), путь Z:\\... на других
    машинах не откроется (у них другая буква или диск не подключён). UNC-путь
    \\\\server\\share\\... работает на всех машинах в сети.

    Локальные диски (C:), уже-UNC пути и не-Windows — возвращаются без изменений.
    """
    if not path or sys.platform != "win32":
        return path
    if path[:2] in ("\\\\", "//"):
        return path  # уже UNC
    drive, rest = os.path.splitdrive(path)
    if len(drive) != 2 or drive[1] != ":" or not drive[0].isalpha():
        return path
    try:
        import ctypes
        from ctypes import wintypes
        size = wintypes.DWORD(2048)
        buf = ctypes.create_unicode_buffer(size.value)
        # WNetGetConnectionW: для сетевого диска вернёт 0 и UNC-корень \\server\share;
        # для локального диска — код ошибки (ERROR_NOT_CONNECTED) → путь не трогаем.
        res = ctypes.windll.mpr.WNetGetConnectionW(drive, buf, ctypes.byref(size))
        if res != 0 or not buf.value:
            return path
        return buf.value + rest
    except Exception:
        return path
