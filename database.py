from PySide6.QtSql import QSqlDatabase, QSqlQuery
from typing import List, Tuple, Optional
import bcrypt  # Для хэшей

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
        query.exec('CREATE INDEX IF NOT EXISTS idx_date_start ON tests(date_start)')
        query.exec('CREATE INDEX IF NOT EXISTS idx_id ON tests(id)')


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
        query.exec("SELECT name FROM pragma_table_info('tests') WHERE name = 'method'")
        if query.next():
            if not query.exec("ALTER TABLE tests RENAME COLUMN method TO test_type"):
                raise Exception(f"Migration error: {query.lastError().text()}")

    def insert_test(self, data: Tuple) -> Tuple[Optional[int], str]:
        query = QSqlQuery(self.db)
        query.prepare('''
            INSERT INTO tests (
                test_number, dn, pn, test_type, resource, heat, temp, test_name, date_start, date_end,
                goal, object_items, construction_text, construction_photos, tasks,
                input_control, intermediate_control, output_control, cycles,
                analysis_text, analysis_photos, conclusion, status, last_modified, modified_by, issued_by, conducted_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                last_modified = ?, modified_by = ?, issued_by = ?, conducted_by = ?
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

    def __del__(self):
        self.db.close()