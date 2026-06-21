from PySide6.QtSql import QSqlDatabase, QSqlQuery
from typing import List, Tuple, Optional
import bcrypt  # Для хэшей
import json

class Database:
    def __init__(self, db_name: str = "valve_expo.db"):
        self.db = QSqlDatabase.addDatabase("QSQLITE")
        self.db.setDatabaseName(db_name)
        
        if not self.db.open():
            raise Exception(f"Cannot open database: {self.db.lastError().text()}")
        self._create_tables()
        self._migrate_columns()

    def _create_tables(self):
        query = QSqlQuery(self.db)
        query.exec('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fio TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL  -- admin / viewer
            )
        ''')
        query.exec('''
            CREATE TABLE IF NOT EXISTS test_methodologies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        query.exec('''
            CREATE TABLE IF NOT EXISTS tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_number TEXT,
                dn TEXT,
                pn TEXT,
                test_type TEXT,
                resource TEXT,
                heat TEXT,
                temp TEXT,
                test_name TEXT,
                date_start TEXT,
                date_end TEXT,
                goal TEXT,
                object_items TEXT,
                construction_text TEXT,
                construction_photos TEXT,
                tasks TEXT,
                input_control TEXT,
                intermediate_control TEXT,
                output_control TEXT,
                cycles TEXT,
                analysis_text TEXT,
                analysis_photos TEXT,
                conclusion TEXT,
                last_modified TEXT,
                modified_by TEXT,
                issued_by TEXT,
                conducted_by TEXT,
                status TEXT
            )
        ''')
        query.exec('''
            CREATE TABLE IF NOT EXISTS test_links (
                test_id1 INTEGER NOT NULL,
                test_id2 INTEGER NOT NULL,
                PRIMARY KEY (test_id1, test_id2),
                FOREIGN KEY (test_id1) REFERENCES tests(id) ON DELETE CASCADE,
                FOREIGN KEY (test_id2) REFERENCES tests(id) ON DELETE CASCADE
            )
        ''')
        # Новые таблицы для группировки испытаний
        query.exec('''
            CREATE TABLE IF NOT EXISTS test_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        query.exec('''
            CREATE TABLE IF NOT EXISTS test_group_members (
                group_id INTEGER NOT NULL,
                test_id INTEGER NOT NULL,
                PRIMARY KEY (group_id, test_id),
                FOREIGN KEY (group_id) REFERENCES test_groups(id) ON DELETE CASCADE,
                FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE
            )
        ''')
        query.exec('CREATE INDEX IF NOT EXISTS idx_date_start ON tests(date_start)')
        query.exec('CREATE INDEX IF NOT EXISTS idx_id ON tests(id)')

        # Таблица для справочника оснастки предприятия
        query.exec('''
            CREATE TABLE IF NOT EXISTS equipment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                designation TEXT NOT NULL,      -- Обозначение
                name TEXT NOT NULL,             -- Наименование
                code_1c TEXT,                   -- Код 1С
                location TEXT,                  -- Местоположение
                quantity INTEGER DEFAULT 0      -- Количество по умолчанию
            )
        ''')


    def add_user(self, fio, password, role='admin'):
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        query = QSqlQuery(self.db)
        query.prepare("INSERT INTO users (fio, password, role) VALUES (?, ?, ?)")
        query.bindValue(0, fio)
        query.bindValue(1, hashed.decode('utf-8'))
        query.bindValue(2, role)
        query.exec()
   
    def _migrate_columns(self):
        query = QSqlQuery(self.db)
        query.exec("PRAGMA table_info(tests)")              # получает все колонки таблицы (имена в value(1))
        existing_cols = set()
        while query.next():
            existing_cols.add(query.value(1))               # собирает имена в set (value(1) = имя колонки)

        # Переименования
        if 'method' in existing_cols:
            if not query.exec("ALTER TABLE tests RENAME COLUMN method TO test_type"):
                print(f"Migration error: {query.lastError().text()}")  # Не raise, чтобы не ломать запуск

        # Новые колонки
        new_cols = [
            ("load_method", "TEXT DEFAULT ''"),
            ("medium", "TEXT DEFAULT ''"),
            ("test_methodology", "TEXT DEFAULT ''")
        ]
        
        for col_name, col_def in new_cols:
            if col_name not in existing_cols:
                if not query.exec(f"ALTER TABLE tests ADD COLUMN {col_name} {col_def}"):
                    print(f"Migration error for {col_name}: {query.lastError().text()}")
        
        # Переименования (если есть старые)
        if 'method' in existing_cols:
            query.exec("ALTER TABLE tests RENAME COLUMN method TO test_type")

        # Новые колонки для оснастки и замера момента
        new_cols = [
            ("equipment_json", "TEXT DEFAULT '[]'"),           # JSON со списком оснастки
            ("torque_test_enabled", "TEXT DEFAULT 'Нет'"),     # "Да"/"Нет" — чекбокс
            ("torque_input_json", "TEXT DEFAULT '[]'"),        # JSON таблицы входного контроля
            ("torque_output_json", "TEXT DEFAULT '[]'")        # JSON таблицы выходного контроля
        ]

        for col_name, col_def in new_cols:
            if col_name not in existing_cols:
                query.exec(f"ALTER TABLE tests ADD COLUMN {col_name} {col_def}")
                print(f"Добавлена колонка: {col_name}")

    def insert_test(self, data: Tuple) -> Tuple[Optional[int], str]:
        query = QSqlQuery(self.db)
        query.prepare('''
            INSERT INTO tests (
                test_number, dn, pn, test_type, resource, heat, temp, test_name, date_start, date_end,
                goal, object_items, construction_text, construction_photos, tasks,
                input_control, intermediate_control, output_control, cycles,
                analysis_text, analysis_photos, conclusion, status, last_modified, modified_by, issued_by, conducted_by,
                load_method, medium, test_methodology,
                equipment_json, torque_test_enabled, torque_input_json, torque_output_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''')
        for i, value in enumerate(data):
            query.bindValue(i, value)
        if not query.exec():
            raise Exception(f"Insert error: {query.lastError().text()}")
        test_id = query.lastInsertId()
        test_number = data[0]
        return test_id, test_number

    def get_all_tests(self) -> List[Tuple]:
        query = QSqlQuery(self.db)
        query.exec('SELECT * FROM tests')
        result = []
        while query.next():
            result.append(tuple(query.value(i) for i in range(query.record().count())))
        return result

    def get_test_by_id(self, test_id: int) -> Optional[Tuple]:
        query = QSqlQuery(self.db)
        query.prepare('SELECT * FROM tests WHERE id = ?')
        query.bindValue(0, test_id)
        if query.exec() and query.next():
            return tuple(query.value(i) for i in range(query.record().count()))
        return None

    def update_test(self, test_id: int, data: Tuple):
        query = QSqlQuery(self.db)
        query.prepare('''
            UPDATE tests SET 
                test_number = ?, dn = ?, pn = ?, test_type = ?, resource = ?, heat = ?, temp = ?,
                test_name = ?, date_start = ?, date_end = ?, goal = ?, object_items = ?,
                construction_text = ?, construction_photos = ?, tasks = ?,
                input_control = ?, intermediate_control = ?, output_control = ?, cycles = ?,
                analysis_text = ?, analysis_photos = ?, conclusion = ?, status = ?,
                last_modified = ?, modified_by = ?, issued_by = ?, conducted_by = ?,
                load_method = ?, medium = ?, test_methodology = ?,
                equipment_json = ?, torque_test_enabled = ?, torque_input_json = ?, torque_output_json = ?
            WHERE id = ?
        ''')
        for i, value in enumerate(data):
            query.bindValue(i, value)
        query.bindValue(len(data), test_id)
        if not query.exec():
            raise Exception(f"Update error: {query.lastError().text()}")

    def delete_test(self, test_id: int):
        query = QSqlQuery(self.db)
        query.prepare('DELETE FROM tests WHERE id = ?')
        query.bindValue(0, test_id)
        if not query.exec():
            raise Exception(f"Delete error: {query.lastError().text()}")
    
    def add_link(self, test_id1: int, test_id2: int):
        """Добавляет взаимную связь между тестами (если нет)"""
        if test_id1 == test_id2:
            return  # Не связываем с самим собой
        
        query = QSqlQuery(self.db)
        query.prepare("INSERT OR IGNORE INTO test_links (test_id1, test_id2) VALUES (?, ?)")
        query.bindValue(0, min(test_id1, test_id2))  # Чтобы избежать дубликатов (всегда id1 < id2)
        query.bindValue(1, max(test_id1, test_id2))
        query.exec()

    def remove_link(self, test_id1: int, test_id2: int):
        """Удаляет взаимную связь"""
        query = QSqlQuery(self.db)
        query.prepare("DELETE FROM test_links WHERE (test_id1 = ? AND test_id2 = ?) OR (test_id1 = ? AND test_id2 = ?)")
        query.bindValue(0, test_id1)
        query.bindValue(1, test_id2)
        query.bindValue(2, test_id2)
        query.bindValue(3, test_id1)
        query.exec()
  
    def get_links(self, test_id: int) -> List[Tuple]:  #Возвращает связанные тесты: (id, test_number, test_name, date_start)
        query = QSqlQuery(self.db)
        query.prepare("""
            SELECT t.id, t.test_number, t.test_name, t.date_start, t.dn, t.pn, t.date_end, t.status
            FROM test_links l
            JOIN tests t ON (l.test_id1 = t.id OR l.test_id2 = t.id)
            WHERE (l.test_id1 = ? OR l.test_id2 = ?) AND t.id != ?
            ORDER BY t.date_start ASC
        """)
        query.bindValue(0, test_id)
        query.bindValue(1, test_id)
        query.bindValue(2, test_id)
        query.exec()
        
        links = []
        while query.next():
            links.append((                
                query.value(0),  # id
                query.value(1),  # test_number
                query.value(2),  # test_name
                query.value(3),  # date_start (не используется)
                query.value(4),  # dn
                query.value(5),  # pn
                query.value(6),   # date_end
                query.value(7)   # status
            ))

        return links

    def add_methodology(self, name: str, description: str = ""):
        query = QSqlQuery(self.db)
        query.prepare("INSERT OR IGNORE INTO test_methodologies (name, description) VALUES (?, ?)")
        query.bindValue(0, name.strip())
        query.bindValue(1, description.strip())
        query.exec()

    def get_all_methodologies(self) -> List[str]:
        query = QSqlQuery(self.db)
        query.exec("SELECT name FROM test_methodologies ORDER BY name")
        return [query.value(0) for _ in iter(query.next, False)]

    def remove_methodology(self, name: str):
        query = QSqlQuery(self.db)
        query.prepare("DELETE FROM test_methodologies WHERE name = ?")
        query.bindValue(0, name)
        query.exec()
    
    def add_equipment(self, designation: str, name: str, code_1c: str = "", location: str = "", quantity: int = 0):
        """Добавляет новую оснастку в справочник"""
        query = QSqlQuery(self.db)
        query.prepare("INSERT INTO equipment (designation, name, code_1c, location, quantity) VALUES (?, ?, ?, ?, ?)")
        query.bindValue(0, designation.strip())
        query.bindValue(1, name.strip())
        query.bindValue(2, code_1c.strip())
        query.bindValue(3, location.strip())
        query.bindValue(4, quantity)
        query.exec()

    def get_all_equipment(self) -> List[Tuple]:
        """Возвращает весь справочник оснастки"""
        query = QSqlQuery(self.db)
        query.exec("SELECT designation, name, code_1c, location, quantity FROM equipment ORDER BY name")
        result = []
        while query.next():
            result.append((
                query.value(0), query.value(1), query.value(2), query.value(3), query.value(4)
            ))
        return result


    def get_all_tests_for_map(self):
        """Все испытания для карты: (id, num, dn, pn, name, status, construction_text, date_end)"""
        query = QSqlQuery(self.db)
        query.exec(
            "SELECT id, test_number, dn, pn, test_name, status, construction_text, date_end "
            "FROM tests ORDER BY id"
        )
        results = []
        while query.next():
            results.append((
                query.value(0), query.value(1), query.value(2),
                query.value(3), query.value(4), query.value(5),
                query.value(6), query.value(7),
            ))
        return results

    def get_all_links(self):
        """Все связи: [(id1, id2)]"""
        query = QSqlQuery(self.db)
        query.exec("SELECT test_id1, test_id2 FROM test_links")
        results = []
        while query.next():
            results.append((query.value(0), query.value(1)))
        return results

    def get_map_layout(self):
        """Загружает сохранённые позиции узлов карты из таблицы settings."""
        query = QSqlQuery(self.db)
        query.prepare("SELECT value FROM settings WHERE key = 'map_layout'")
        query.exec()
        if query.next():
            try:
                return json.loads(query.value(0))
            except Exception:
                return {}
        return {}

    def save_map_layout(self, layout: dict):
        """Сохраняет позиции узлов карты в таблицу settings."""
        # Создаём таблицу settings если нет
        QSqlQuery(self.db).exec(
            "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)"
        )
        query = QSqlQuery(self.db)
        query.prepare(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('map_layout', :v)"
        )
        query.bindValue(":v", json.dumps(layout))
        query.exec()

    # ──────────────────────────────────────────────────────────────────────
    # Методы для работы с группами испытаний
    # ──────────────────────────────────────────────────────────────────────

    def get_or_create_group(self, group_name: Optional[str] = None) -> int:
        """Создаёт новую группу (или возвращает ID существующей по имени).
        Если group_name не задано, генерируется автоматическое имя."""
        query = QSqlQuery(self.db)
        if group_name:
            # Проверяем, существует ли уже такая группа
            query.prepare("SELECT id FROM test_groups WHERE name = ?")
            query.bindValue(0, group_name)
            if query.exec() and query.next():
                return query.value(0)
        # Создаём новую группу с автогенерированным именем
        import time
        auto_name = f"Group-{int(time.time() * 1000) % 1000000}"
        query.prepare("INSERT INTO test_groups (name) VALUES (?)")
        query.bindValue(0, group_name if group_name else auto_name)
        query.exec()
        return query.lastInsertId()

    def get_group_id_for_test(self, test_id: int) -> Optional[int]:
        """Возвращает ID группы, к которой принадлежит испытание (или None)."""
        query = QSqlQuery(self.db)
        query.prepare("SELECT group_id FROM test_group_members WHERE test_id = ?")
        query.bindValue(0, test_id)
        if query.exec() and query.next():
            return query.value(0)
        return None

    def add_test_to_group(self, test_id: int, group_id: int) -> bool:
        """Добавляет испытание в группу."""
        query = QSqlQuery(self.db)
        query.prepare(
            "INSERT OR IGNORE INTO test_group_members (group_id, test_id) VALUES (?, ?)"
        )
        query.bindValue(0, group_id)
        query.bindValue(1, test_id)
        return query.exec()

    def remove_test_from_group(self, test_id: int) -> bool:
        """Удаляет испытание из его группы."""
        query = QSqlQuery(self.db)
        query.prepare("DELETE FROM test_group_members WHERE test_id = ?")
        query.bindValue(0, test_id)
        return query.exec()

    def get_group_members(self, group_id: int) -> List[int]:
        """Возвращает список ID всех испытаний в группе."""
        query = QSqlQuery(self.db)
        query.prepare("SELECT test_id FROM test_group_members WHERE group_id = ?")
        query.bindValue(0, group_id)
        result = []
        if query.exec():
            while query.next():
                result.append(query.value(0))
        return result

    def merge_groups(self, group_id_from: int, group_id_to: int) -> bool:
        """Переносит все члены group_id_from в group_id_to и удаляет group_id_from."""
        query = QSqlQuery(self.db)
        # Переносим всех членов
        query.prepare(
            "UPDATE test_group_members SET group_id = ? WHERE group_id = ?"
        )
        query.bindValue(0, group_id_to)
        query.bindValue(1, group_id_from)
        if not query.exec():
            return False
        # Удаляем пустую группу
        query.prepare("DELETE FROM test_groups WHERE id = ?")
        query.bindValue(0, group_id_from)
        return query.exec()

    def delete_group(self, group_id: int) -> bool:
        """Удаляет группу (автоматически удалит все test_group_members через CASCADE)."""
        query = QSqlQuery(self.db)
        query.prepare("DELETE FROM test_groups WHERE id = ?")
        query.bindValue(0, group_id)
        return query.exec()

    def __del__(self):
        self.db.close()