r"""
Миграция 002 — добавляет «характеристику серии» (зачем серия начата).

Идемпотентна (ADD COLUMN IF NOT EXISTS). Применять на ЖИВОЙ БД ТОЛЬКО этим
скриптом, НЕ через schema.sql (там DROP TABLE). Перед запуском — backup:
    ..\.venv\Scripts\python.exe backups\backup_db.py

Запуск:  ..\.venv\Scripts\python.exe migrations\002_add_series_characteristic.py
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
os.chdir(_ROOT)

from PySide6.QtWidgets import QApplication  # QPSQL требует QCoreApplication
from PySide6.QtSql import QSqlQuery
from database import Database


STATEMENTS = [
    # Характеристика серии — свободный текст (почему серия начата, ключевые изменения).
    "ALTER TABLE test_groups ADD COLUMN IF NOT EXISTS characteristic TEXT",
]


def main():
    app = QApplication(sys.argv)  # noqa: F841 — нужен для QPSQL
    db = Database()

    db.db.transaction()
    for i, sql in enumerate(STATEMENTS, 1):
        q = QSqlQuery(db.db)
        if not q.exec(sql):
            db.db.rollback()
            print(f"[FAIL] шаг {i}: {q.lastError().text()}")
            sys.exit(1)
        print(f"[OK] шаг {i}")

    q = QSqlQuery(db.db)
    q.exec("SELECT COALESCE(MAX(version), 0) FROM schema_version")
    cur = q.value(0) if q.next() else 0
    if cur < 3:
        q2 = QSqlQuery(db.db)
        q2.prepare("INSERT INTO schema_version (version) VALUES (3)")
        q2.exec()
        print("[OK] schema_version -> 3")
    else:
        print(f"[skip] schema_version уже {cur}")

    db.db.commit()
    print("\nМиграция 002 применена успешно.")


if __name__ == "__main__":
    main()
