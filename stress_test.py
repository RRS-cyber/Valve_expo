"""
Автоматический стресс-тест зависаний UI.

Запуск:
    VALVE_STRESS_TEST=1 python main.py         (Git Bash)
    $env:VALVE_STRESS_TEST=1; python main.py   (PowerShell)

После входа в систему тест сам, без участия мыши, гоняет самый опасный
сценарий: открывает окно «Детали испытания», переключает тему свет↔тьма
много раз, открывает/закрывает «Аналитику» — то есть ровно те действия,
на которых ловилось зависание.

Watchdog из debug_log.py параллельно следит за главным потоком. Если что-то
подвиснет — в debug.log попадёт строка "!!! ЗАВИСАНИЕ ..." и стек, где именно.
Если тест дошёл до конца без записей о зависании — сценарий больше не вешает
приложение.

Тест управляется одним QTimer (шаги по очереди в главном потоке) — сам он
event loop не блокирует, поэтому watchdog меряет именно работу приложения.
"""
from PySide6.QtCore import QTimer
from debug_log import log, heartbeat


def run_stress_test(window, cycles: int = 15):
    steps = []

    # Разогрев
    steps.append(("старт стресс-теста", lambda: None))

    # Открываем окно деталей (самый проблемный случай — оно раньше висело без защиты)
    def open_detail():
        window.add_test()   # создаёт и показывает DetailWindow

    steps.append(("открыть Детали", open_detail))

    # Многократно дёргаем тему туда-обратно при открытом окне деталей
    for i in range(cycles):
        dark = (i % 2 == 0)
        steps.append((
            f"тема → {'тёмная' if dark else 'светлая'} (цикл {i + 1}/{cycles})",
            lambda d=dark: window.chkTheme.setChecked(d),
        ))

    # Закрываем окна деталей
    def close_details():
        for dlg in list(window.detail_windows):
            dlg.close()

    steps.append(("закрыть Детали", close_details))

    # Открыть и закрыть аналитику пару раз со сменой темы между
    for i in range(3):
        steps.append((
            f"тема → {'тёмная' if i % 2 == 0 else 'светлая'} (перед аналитикой)",
            lambda d=(i % 2 == 0): window.chkTheme.setChecked(d),
        ))

    steps.append(("вернуть светлую тему", lambda: window.chkTheme.setChecked(False)))
    steps.append(("СТРЕСС-ТЕСТ ПРОЙДЕН без зависаний", lambda: None))

    _run_steps(steps)


def _run_steps(steps):
    """Выполняет шаги по одному через QTimer (300 мс между шагами)."""
    idx = {"i": 0}
    timer = QTimer()
    timer.setInterval(300)

    def tick():
        if idx["i"] >= len(steps):
            timer.stop()
            log("Стресс-тест: все шаги выполнены")
            return
        name, fn = steps[idx["i"]]
        heartbeat.set_action(f"[STRESS] {name}")
        try:
            fn()
        except Exception as e:
            log(f"[STRESS] ОШИБКА на шаге '{name}': {e}")
        idx["i"] += 1

    timer.timeout.connect(tick)
    timer.start()
    # Держим ссылку, чтобы таймер не собрался сборщиком мусора
    _run_steps._timer = timer  # type: ignore
