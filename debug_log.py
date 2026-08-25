"""
Лёгкая диагностика зависаний UI.

Две вещи:
  1. log(msg) — пишет строку в debug.log с меткой времени и НЕМЕДЛЕННО
     сбрасывает на диск (flush + fsync). Даже при жёстком зависании
     последняя записанная строка гарантированно окажется в файле.

  2. Heartbeat — watchdog. В главном потоке QTimer каждые ~200 мс отмечает
     "я жив". Фоновый поток-сторож проверяет метку: если главный поток не
     обновлял её дольше HANG_SECONDS — значит event loop заблокирован
     (зависание). Сторож пишет в лог, СКОЛЬКО висим, ПОСЛЕ КАКОГО действия,
     и дампит стек всех потоков (faulthandler) — по нему видно точную
     строку Python, на которой застрял главный поток.

Включается переменной окружения VALVE_DEBUG (по умолчанию включено).
Отключить: VALVE_DEBUG=0.
"""
import os
import sys
import time
import faulthandler
import threading
from datetime import datetime

from app_paths import log_dir
# В собранном .exe пишем в %LOCALAPPDATA%\ValveExpo (per-user), чтобы машины с
# сетевого шара не толкались в один общий debug.log. В dev — в корне проекта.
_LOG_PATH = os.path.join(log_dir(), "debug.log")
_ENABLED = os.environ.get("VALVE_DEBUG", "1") != "0"

# Порог зависания: если главный поток "молчит" дольше — считаем, что завис.
HANG_SECONDS = 2.0


def log(msg: str) -> None:
    """Пишет строку в debug.log и сразу сбрасывает на диск."""
    if not _ENABLED:
        return
    line = f"{datetime.now():%H:%M:%S.%f}  {msg}\n"
    try:
        with open(_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
    except Exception:
        pass  # логирование не должно ронять приложение


def reset_log() -> None:
    """Очищает лог (вызывается при старте, чтобы не мешалась старая сессия)."""
    if not _ENABLED:
        return
    try:
        with open(_LOG_PATH, "w", encoding="utf-8") as f:
            f.write(f"=== Сессия {datetime.now():%Y-%m-%d %H:%M:%S} ===\n")
    except Exception:
        pass


class Heartbeat:
    """Сторож зависаний главного потока (event loop)."""

    def __init__(self, interval_ms: int = 200):
        self._interval_ms = interval_ms
        self._last_beat = time.monotonic()
        self._action = "<старт>"
        self._dumped = False
        self._timer = None
        self._lock = threading.Lock()

    def set_action(self, name: str) -> None:
        """Отметить, какое действие сейчас выполняется. Попадёт в отчёт о зависании."""
        with self._lock:
            self._action = name
        log(f"→ {name}")

    def start(self) -> None:
        if not _ENABLED:
            return
        # QTimer в главном потоке — «пульс»
        from PySide6.QtCore import QTimer
        self._timer = QTimer()
        self._timer.setInterval(self._interval_ms)
        self._timer.timeout.connect(self._beat)
        self._timer.start()
        # Фоновый поток-сторож
        t = threading.Thread(target=self._watch, name="hang-watchdog", daemon=True)
        t.start()
        log("Heartbeat запущен")

    def _beat(self) -> None:
        with self._lock:
            self._last_beat = time.monotonic()
            self._dumped = False  # ожил — снова готовы ловить следующее зависание

    def _watch(self) -> None:
        while True:
            time.sleep(0.5)
            with self._lock:
                gap = time.monotonic() - self._last_beat
                action = self._action
                already = self._dumped
            if gap > HANG_SECONDS and not already:
                log(f"!!! ЗАВИСАНИЕ: главный поток не отвечает {gap:.1f} с. "
                    f"Последнее действие: {action}")
                self._dump_stacks()
                with self._lock:
                    self._dumped = True

    @staticmethod
    def _dump_stacks() -> None:
        """Дамп стека всех потоков — видно, на какой строке застрял главный поток."""
        try:
            with open(_LOG_PATH, "a", encoding="utf-8") as f:
                f.write("--- СТЕК ПОТОКОВ (точка зависания) ---\n")
                faulthandler.dump_traceback(file=f, all_threads=True)
                f.write("--- конец стека ---\n")
                f.flush()
                os.fsync(f.fileno())
        except Exception:
            pass


# Единственный экземпляр сторожа на всё приложение
heartbeat = Heartbeat()
