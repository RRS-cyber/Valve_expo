"""
Резервное копирование базы valve_expo (PostgreSQL) через pg_dump.

Живёт в папке backups/. Дампы складываются сюда же. Параметры подключения
берутся из ../db_config.json (в корне проекта).

Запуск (из терминала, находясь в корне проекта):
    python backups/backup_db.py
Или двойным кликом по backups/backup.bat — терминал не нужен.
"""
import os
import sys
import json
import glob
import subprocess
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))          # папка backups/
PROJECT_ROOT = os.path.dirname(HERE)                       # корень проекта
BACKUP_DIR = HERE                                          # дампы кладём в backups/
KEEP = 30   # сколько последних бэкапов хранить


def load_cfg() -> dict:
    with open(os.path.join(PROJECT_ROOT, "db_config.json"), encoding="utf-8") as f:
        return json.load(f)


def find_tool(name: str) -> str:
    """Ищет pg_dump/pg_restore в стандартных папках установки PostgreSQL."""
    for pat in (r"C:\Program Files\PostgreSQL\*\bin",
                r"C:\Program Files (x86)\PostgreSQL\*\bin"):
        for d in sorted(glob.glob(pat), reverse=True):   # предпочитаем свежую версию
            exe = os.path.join(d, name)
            if os.path.isfile(exe):
                return exe
    return name   # надеемся, что в PATH


def main():
    cfg = load_cfg()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out = os.path.join(BACKUP_DIR, f"valve_expo_{stamp}.dump")

    env = dict(os.environ, PGPASSWORD=str(cfg["password"]))
    pg_dump = find_tool("pg_dump.exe")
    cmd = [pg_dump, "-h", cfg["host"], "-p", str(cfg["port"]),
           "-U", cfg["user"], "-d", cfg["dbname"],
           "-Fc",              # custom-формат: сжатый, восстанавливается pg_restore
           "-f", out]
    result = subprocess.run(cmd, env=env)
    if result.returncode != 0:
        print("ОШИБКА: бэкап не создан")
        sys.exit(1)

    size_kb = os.path.getsize(out) / 1024
    print(f"Бэкап создан: {out}  ({size_kb:.1f} КБ)")

    # Чистка: оставляем только последние KEEP копий
    dumps = sorted(glob.glob(os.path.join(BACKUP_DIR, "valve_expo_*.dump")))
    for old in dumps[:-KEEP]:
        os.remove(old)
        print("Удалён старый бэкап:", os.path.basename(old))


if __name__ == "__main__":
    main()
