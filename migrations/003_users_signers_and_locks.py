r"""
Миграция 003 — подписанты в отчётах + блокировка одновременного редактирования.

Добавляет:
  users.position    TEXT             — должность (для блока подписантов в отчётах)
  users.can_approve BOOLEAN          — «может утверждать» (утверждающий подписант)
  users.facsimile   BYTEA            — картинка факсимиле (подпись), PNG в БД
  таблица test_locks                 — кто сейчас редактирует испытание (замок)

Всё АДДИТИВНО (ADD COLUMN/CREATE TABLE IF NOT EXISTS) — существующие данные не
трогаются. Применять на ЖИВОЙ БД ТОЛЬКО этим скриптом, НЕ через schema.sql
(там DROP TABLE). Перед запуском — backup:
    ..\.venv\Scripts\python.exe backups\backup_db.py

Запуск:  ..\.venv\Scripts\python.exe migrations\003_users_signers_and_locks.py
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
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS position TEXT",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS can_approve BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS facsimile BYTEA",
    # active=FALSE — «архивный» пользователь: пропадает из списков выбора и логина,
    # но остаётся в базе, чтобы факсимиле/должность подставлялись в старые отчёты.
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS active BOOLEAN NOT NULL DEFAULT TRUE",
    # Замок редактирования испытания: одна строка = один занятый тест.
    # heartbeat обновляется, пока окно открыто; протухшие замки считаются снятыми.
    """
    CREATE TABLE IF NOT EXISTS test_locks (
        test_id   INTEGER PRIMARY KEY REFERENCES tests(id) ON DELETE CASCADE,
        fio       TEXT NOT NULL,
        opened_at TIMESTAMP NOT NULL DEFAULT now(),
        heartbeat TIMESTAMP NOT NULL DEFAULT now()
    )
    """,
]

TARGET_VERSION = 4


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
    if cur < TARGET_VERSION:
        q2 = QSqlQuery(db.db)
        q2.prepare("INSERT INTO schema_version (version) VALUES (?)")
        q2.bindValue(0, TARGET_VERSION)
        q2.exec()
        print(f"[OK] schema_version -> {TARGET_VERSION}")
    else:
        print(f"[skip] schema_version уже {cur}")

    db.db.commit()
    print("\nМиграция 003 применена успешно.")


if __name__ == "__main__":
    main()
