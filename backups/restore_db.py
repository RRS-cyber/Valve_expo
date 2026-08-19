"""
Восстановление базы valve_expo из дампа, созданного backup_db.py.

Живёт в папке backups/. Дампы ищет здесь же. Параметры подключения — из
../db_config.json (в корне проекта).

Запуск (из терминала, находясь в корне проекта):
    python backups/restore_db.py latest       # самая свежая копия
    python backups/restore_db.py <файл>.dump  # конкретная копия
    python backups/restore_db.py              # показать список копий
Или двойным кликом по backups/restore_latest.bat — терминал не нужен.

ВНИМАНИЕ: восстановление ПЕРЕЗАПИСЫВАЕТ текущее содержимое базы данными из
дампа. Выполняется одной транзакцией: при ошибке база останется как была.
"""
import os
import sys
import json
import glob
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))          # папка backups/
PROJECT_ROOT = os.path.dirname(HERE)                       # корень проекта


def load_cfg() -> dict:
    with open(os.path.join(PROJECT_ROOT, "db_config.json"), encoding="utf-8") as f:
        return json.load(f)


def find_tool(name: str) -> str:
    for pat in (r"C:\Program Files\PostgreSQL\*\bin",
                r"C:\Program Files (x86)\PostgreSQL\*\bin"):
        for d in sorted(glob.glob(pat), reverse=True):
            exe = os.path.join(d, name)
            if os.path.isfile(exe):
                return exe
    return name


def _list_backups() -> list:
    """Все копии в этой папке, самая свежая — первой."""
    return sorted(glob.glob(os.path.join(HERE, "*.dump")), reverse=True)


def main():
    # Без аргумента (напр. запуск кнопкой ▶) — показываем список и подсказку.
    if len(sys.argv) < 2:
        dumps = _list_backups()
        if not dumps:
            print("В папке backups/ нет копий (.dump). Сначала сделай бэкап.")
            return
        print("Не указано, какую копию восстанавливать.\n")
        print("Доступные копии (сверху — самая свежая):")
        for d in dumps[:10]:
            print("    " + os.path.basename(d))
        print("\nВосстановить САМУЮ СВЕЖУЮ — в терминале:")
        print("    python backups/restore_db.py latest")
        return

    arg = sys.argv[1]
    if arg == "latest":
        dumps = _list_backups()
        if not dumps:
            print("В папке backups/ нет копий (.dump).")
            sys.exit(1)
        dump = dumps[0]
        print("Восстанавливаю самую свежую копию:", os.path.basename(dump))
    else:
        # Разрешаем указывать как полный путь, так и просто имя файла
        dump = arg if os.path.isfile(arg) else os.path.join(HERE, arg)

    if not os.path.isfile(dump):
        print("Файл не найден:", dump)
        sys.exit(1)

    cfg = load_cfg()
    env = dict(os.environ, PGPASSWORD=str(cfg["password"]))
    pg_restore = find_tool("pg_restore.exe")
    cmd = [pg_restore, "-h", cfg["host"], "-p", str(cfg["port"]),
           "-U", cfg["user"], "-d", cfg["dbname"],
           "--clean", "--if-exists",
           "--single-transaction",
           dump]
    result = subprocess.run(cmd, env=env)
    if result.returncode != 0:
        print("ОШИБКА восстановления")
        sys.exit(1)
    print("База восстановлена из", dump)


if __name__ == "__main__":
    main()
