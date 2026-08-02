# ═══════════════════════════════════════════════════════════════════════════
# report_worker.py
#
# PDF собирается в фоновом QThread (тот же паттерн, что уже используется в
# detail_window.ImageProcessorWorker для обработки фото) — иначе на время
# вёрстки документа (reportlab) UI-поток не успевает перерисовывать окно, и
# Windows считает программу "не отвечает", рисуя поверх неё мерцающее окно.
#
# ReportProgressDialog — немодальное окошко-индикатор:
#   • пока идёт генерация — крутит анимацию "✏ Формируется отчёт...";
#   • по готовности — показывает "Отчёт готов!" и путь к файлу, ЕГО НУЖНО
#     закрыть самому (крестик в заголовке или клик по самому окну) — оно
#     больше не пропадает автоматически, чтобы пользователь успел прочитать
#     путь к сохранённому файлу.
# ═══════════════════════════════════════════════════════════════════════════

from PySide6.QtCore import QObject, QThread, Qt, QTimer, Signal
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout


class _ReportWorker(QObject):
    """Выполняет report.generate_pdf() в фоновом потоке."""
    finished = Signal(str)   # путь к готовому файлу
    failed = Signal(str)     # текст ошибки

    def __init__(self, data: dict, output_path: str, generate_fn=None):
        super().__init__()
        self._data = data
        self._output_path = output_path
        self._generate_fn = generate_fn

    def run(self):
        try:
            if self._generate_fn is not None:
                self._generate_fn(self._data, self._output_path)
            else:
                from report import generate_pdf  # тяжёлый импорт (reportlab) — только здесь
                generate_pdf(self._data, self._output_path)
        except Exception as e:
            self.failed.emit(str(e))
            return
        self.finished.emit(self._output_path)


class ReportProgressDialog(QDialog):
    """Немодальное окошко-индикатор генерации отчёта.

    Пока PDF строится в фоновом потоке — крутит текстовую анимацию.
    По готовности — показывает "Отчёт готов!" и путь к файлу; закрывается
    ТОЛЬКО по действию пользователя (крестик в заголовке или клик по окну),
    само не исчезает — иначе путь к файлу мелькнёт и потеряется.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Формирование отчёта")
        self.setMinimumSize(340, 100)
        # Обычный крестик закрытия — окно можно закрыть в любой момент.
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setWindowModality(Qt.WindowModality.NonModal)

        layout = QVBoxLayout(self)
        self._label = QLabel("✏  Формируется отчёт")
        self._label.setWordWrap(True)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setStyleSheet("font-size: 11pt;")
        layout.addWidget(self._label)

        self._done = False
        self._dots = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(400)

    def _animate(self):
        self._dots = (self._dots + 1) % 4
        self._label.setText("✏  Формируется отчёт" + "." * self._dots)

    def show_done(self, output_path: str):
        """Финальное сообщение — остаётся на экране, пока пользователь сам
        не закроет окно (крестиком или кликом по нему)."""
        self._done = True
        self._timer.stop()
        self._label.setText(f"✓ Отчёт готов!\nФайл сохранён по пути:\n{output_path}")

    def show_error(self, message: str):
        self._done = True
        self._timer.stop()
        self._label.setText(f"✕ Ошибка формирования отчёта:\n{message}")

    def mousePressEvent(self, event):
        # После завершения (успех/ошибка) клик по окну тоже его закрывает —
        # не только крестик в заголовке.
        if self._done:
            self.close()
        super().mousePressEvent(event)

    def closeEvent(self, event):
        self._timer.stop()
        super().closeEvent(event)


def generate_report_async(parent, data: dict, output_path: str, on_finished=None, on_failed=None,
                          generate_fn=None):
    """Запускает генерацию PDF в фоновом потоке и показывает индикатор прогресса.

    parent       — окно-владелец (для индикатора и корректного времени жизни объектов).
    data         — словарь из DataCollector.collect_from_window().
    output_path  — куда сохранить PDF.
    on_finished  — callback(output_path), вызывается после успешной генерации
                   (индикатор сам покажет путь — колбэк нужен для доп. действий,
                   например обновления таблицы).
    on_failed    — callback(error_text), вызывается при ошибке.

    Поток/воркер/диалог держим как атрибуты parent (parent._report_thread и т.д.) —
    иначе сборщик мусора Python может удалить их раньше, чем поток завершится.
    """
    progress = ReportProgressDialog(parent)
    progress.show()

    thread = QThread(parent)
    worker = _ReportWorker(data, output_path, generate_fn=generate_fn)
    worker.moveToThread(thread)
    thread.started.connect(worker.run)

    def _cleanup():
        thread.quit()
        thread.wait()
        parent._report_thread = None
        parent._report_worker = None

    def _on_finished(path: str):
        progress.show_done(path)
        _cleanup()
        if on_finished:
            on_finished(path)

    def _on_failed(message: str):
        progress.show_error(message)
        _cleanup()
        if on_failed:
            on_failed(message)

    worker.finished.connect(_on_finished)
    worker.failed.connect(_on_failed)

    # Держим ссылки на поток/воркер на самом окне — без этого Python может
    # собрать их как мусор до завершения потока (QThread это не любит).
    parent._report_thread = thread
    parent._report_worker = worker

    thread.start()
