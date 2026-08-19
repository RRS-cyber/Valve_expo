"""
Фоновый наблюдатель: при сохранении .ui файла автоматически
генерирует _ui.py через pyside6-uic.
Запуск: python ui_watcher.py
"""
import subprocess, sys, time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

UI_DIR = Path(__file__).parent / "ui"

class UiHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.is_directory:
            return
        p = Path(event.src_path)
        if p.suffix == ".ui":
            out = p.with_name(p.stem + "_ui.py")
            print(f"[uic] {p.name} -> {out.name}")
            subprocess.run(["pyside6-uic", str(p), "-o", str(out)])

if __name__ == "__main__":
    observer = Observer()
    observer.schedule(UiHandler(), str(UI_DIR), recursive=True)
    observer.start()
    print(f"Слежу за {UI_DIR}  (Ctrl+C для остановки)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
