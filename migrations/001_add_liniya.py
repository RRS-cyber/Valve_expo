r"""
Миграция 001 — вводит сущность «Линейка» (объединение серий).

Идемпотентна: можно запускать повторно (IF NOT EXISTS / проверка констрейнта).
Применять на ЖИВОЙ БД ТОЛЬКО этим скриптом (ALTER/CREATE), НЕ через schema.sql
(там DROP TABLE). Перед запуском сделать backup: python backups/backup_db.py

Запуск:  ..\.venv\Scripts\python.exe migrations\001_add_liniya.py
"""
import os
import sys

# Позволяем импортировать database.py из корня проекта независимо от cwd
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
os.chdir(_ROOT)

from PySide6.QtWidgets import QApplication  # QPSQL требует QCoreApplication
from PySide6.QtSql import QSqlQuery
from database import Database


STATEMENTS = [
    # Таблица линеек. Номер вида «Л 2026-001» (family_year/family_seq — как у серий).
    # name — необязательное человекочитаемое название, редактируется на карте линейки.
    """
    CREATE TABLE IF NOT EXISTS test_families (
        id            SERIAL PRIMARY KEY,
        family_number TEXT UNIQUE,
        family_year   INTEGER,
        family_seq    INTEGER,
        name          TEXT,
        created_at    TIMESTAMP NOT NULL DEFAULT now()
    )
    """,
    # Ссылка серии (test_groups) на линейку. Серия — максимум в одной линейке.
    "ALTER TABLE test_groups ADD COLUMN IF NOT EXISTS family_id INTEGER",
    # FK добавляем через DO-блок (в PostgreSQL нет ADD CONSTRAINT IF NOT EXISTS).
    """
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint WHERE conname = 'fk_test_groups_family'
        ) THEN
            ALTER TABLE test_groups
                ADD CONSTRAINT fk_test_groups_family
                FOREIGN KEY (family_id) REFERENCES test_families(id) ON DELETE SET NULL;
        END IF;
    END$$
    """,
    "CREATE INDEX IF NOT EXISTS idx_groups_family ON test_groups(family_id)",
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
            print("SQL:", sql.strip()[:120])
            sys.exit(1)
        print(f"[OK] шаг {i}")

    # Отметка версии схемы (для истории; append-таблица)
    q = QSqlQuery(db.db)
    q.exec("SELECT COALESCE(MAX(version), 0) FROM schema_version")
    cur = q.value(0) if q.next() else 0
    if cur < 2:
        q2 = QSqlQuery(db.db)
        q2.prepare("INSERT INTO schema_version (version) VALUES (2)")
        q2.exec()
        print("[OK] schema_version -> 2")
    else:
        print(f"[skip] schema_version уже {cur}")

    db.db.commit()
    print("\nМиграция 001 применена успешно.")


if __name__ == "__main__":
    main()
