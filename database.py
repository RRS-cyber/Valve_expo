"""
Слой доступа к БД (PostgreSQL через Qt-драйвер QPSQL).

Ключевая идея миграции: ХРАНИЛИЩЕ нормализовано (таблица tests + 11 дочерних
таблиц, см. schema.sql), но публичный интерфейс для формы испытания остался
«кортежным» — insert_test/update_test принимают тот же 36-элементный кортеж,
а get_test_by_id/get_all_tests возвращают тот же 37-элементный кортеж (с id),
что и раньше в SQLite. Раскладка по дочерним таблицам и обратная сборка целиком
инкапсулированы здесь. Благодаря этому main.py/detail_window.py менять почти
не нужно, а аналитика может читать нормализованные таблицы напрямую.

Подключение: параметры берутся из db_config.json (host/port/dbname/user/password).
libpq.dll (нужна драйверу QPSQL) ищется автоматически в стандартных папках
установки PostgreSQL и добавляется в пути поиска DLL до открытия соединения.
"""
from PySide6.QtSql import QSqlDatabase, QSqlQuery
from PySide6.QtCore import QByteArray
from typing import List, Tuple, Optional
import bcrypt
import json
import os
import sys
import glob
from app_paths import app_dir, bundle_dir, is_frozen
from debug_log import log


# ── Индексы полей во ВХОДНОМ кортеже insert_test/update_test (36 элементов) ──
#   Соответствует порядку, который собирает main.py.collect_all_data_from_dialog
#   (+ test_number впереди). НЕ менять без синхронной правки main.py.
(I_TEST_NUMBER, I_DN, I_PN, I_TEST_TYPE, I_RESOURCE, I_HEAT, I_TEMP, I_TEST_NAME,
 I_DATE_START, I_DATE_END, I_GOAL, I_OBJECT_ITEMS, I_CONSTRUCTION_TEXT,
 I_CONSTRUCTION_PHOTOS, I_TASKS, I_INPUT_CONTROL, I_INTERMEDIATE_CONTROL,
 I_OUTPUT_CONTROL, I_CYCLES, I_ANALYSIS_TEXT, I_ANALYSIS_PHOTOS, I_CONCLUSION,
 I_STATUS, I_LAST_MODIFIED, I_MODIFIED_BY, I_ISSUED_BY, I_CONDUCTED_BY,
 I_LOAD_METHOD, I_MEDIUM, I_METHODOLOGY, I_EQUIPMENT, I_TORQUE_ENABLED,
 I_TORQUE_INPUT, I_TORQUE_OUTPUT, I_DEFECTS, I_CONTROL,
 # Добавлены позже (persist среды по этапам и поля замечаний). Идут в конце
 # кортежа, чтобы не сдвигать существующие индексы.
 I_REMARKS, I_MEDIA_LOW_INPUT, I_MEDIA_HIGH_INPUT, I_MEDIA_LOW_INTER,
 I_MEDIA_HIGH_INTER, I_MEDIA_LOW_OUTPUT, I_MEDIA_HIGH_OUTPUT) = range(43)

# Порядок 6 «сред»: (этап, уровень, индекс во входном кортеже)
MEDIA_MAP = [
    ("input",        "low",  I_MEDIA_LOW_INPUT),
    ("input",        "high", I_MEDIA_HIGH_INPUT),
    ("intermediate", "low",  I_MEDIA_LOW_INTER),
    ("intermediate", "high", I_MEDIA_HIGH_INTER),
    ("output",       "low",  I_MEDIA_LOW_OUTPUT),
    ("output",       "high", I_MEDIA_HIGH_OUTPUT),
]

# Порядок 4 комбинаций циклов ↔ ключи в старом JSON cycles
CYCLE_COMBOS = [
    ("left",  "direct",  "left_pipe"),
    ("left",  "reverse", "left_with_body"),
    ("right", "direct",  "right_pipe"),
    ("right", "reverse", "right_with_body"),
]
SEAL_STAGES = ("input", "intermediate", "output")
CONTROL_STAGES = {
    I_INPUT_CONTROL: "input",
    I_INTERMEDIATE_CONTROL: "intermediate",
    I_OUTPUT_CONTROL: "output",
}


def _find_libpq_dirs() -> list:
    """Папки с libpq.dll от установленного PostgreSQL (для драйвера QPSQL)."""
    patterns = [
        r"C:\Program Files\PostgreSQL\*\bin",
        r"C:\Program Files (x86)\PostgreSQL\*\bin",
    ]
    dirs = []
    for pat in patterns:
        for d in glob.glob(pat):
            if os.path.isfile(os.path.join(d, "libpq.dll")):
                dirs.append(d)
    return dirs


def _prepare_libpq(config: dict) -> None:
    """Добавляет папку libpq в пути поиска DLL до открытия соединения QPSQL."""
    if sys.platform != "win32":
        return
    dirs = []
    override = config.get("libpq_dir")
    if override and os.path.isdir(override):
        dirs.append(override)
    # В собранном .exe libpq и её спутники (libcrypto/libssl/libintl/libiconv)
    # вшиты в бандл — PostgreSQL на клиентских машинах не установлен, поэтому
    # папку бандла (и папку рядом с .exe) добавляем в поиск DLL ПЕРВОЙ.
    if is_frozen():
        for d in (bundle_dir(), app_dir()):
            if os.path.isdir(d):
                dirs.append(d)
    dirs.extend(_find_libpq_dirs())
    for d in dirs:
        try:
            os.add_dll_directory(d)
        except Exception:
            pass
    # Дублируем в PATH — некоторым зависимостям libpq так надёжнее найтись
    if dirs:
        os.environ["PATH"] = os.pathsep.join(dirs) + os.pathsep + os.environ.get("PATH", "")


def _to_int(value) -> Optional[int]:
    """'12' → 12, '' / None → None. Для dn, pn, temp (в БД INTEGER)."""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        return int(float(s.replace(",", ".")))
    except (ValueError, TypeError):
        return None


def _to_date(value) -> Optional[str]:
    """'2025-01-31' → так и есть; '' / None → None (в БД DATE, пустая строка недопустима)."""
    if not value:
        return None
    s = str(value).strip()
    return s or None


def _ru_bool(value) -> bool:
    """'Да' → True, всё остальное → False."""
    return str(value).strip() == "Да"


def _bool_ru(value) -> str:
    """True → 'Да', False → 'Нет' (обратно, для кортежа-DTO при чтении)."""
    return "Да" if value else "Нет"


def _s(value) -> str:
    """Значение из БД → строка ('' вместо None). Для кортежа-DTO при чтении."""
    return "" if value is None else str(value)


def _date_str(value) -> str:
    """DATE из БД (QPSQL отдаёт QDate) → 'yyyy-MM-dd' строкой."""
    if value is None or value == "":
        return ""
    if hasattr(value, "toString"):          # QDate
        return value.toString("yyyy-MM-dd")
    return str(value)[:10]


def _datetime_str(value) -> str:
    """TIMESTAMP из БД (QPSQL отдаёт QDateTime) → 'yyyy-MM-dd hh:mm:ss' строкой."""
    if value is None or value == "":
        return ""
    if hasattr(value, "toString"):          # QDateTime
        return value.toString("yyyy-MM-dd hh:mm:ss")
    return str(value)


def _load_json(value, default):
    try:
        return json.loads(value) if value else default
    except (ValueError, TypeError):
        return default


class Database:
    def __init__(self, config_path: str = "db_config.json"):
        cfg = self._load_config(config_path)
        self.cfg = cfg  # доступен снаружи (напр. main.py читает min_version_file)
        _prepare_libpq(cfg)

        self.db = QSqlDatabase.addDatabase("QPSQL")
        self.db.setHostName(cfg["host"])
        self.db.setPort(int(cfg["port"]))
        self.db.setDatabaseName(cfg["dbname"])
        self.db.setUserName(cfg["user"])
        self.db.setPassword(cfg["password"])

        if not self.db.open():
            raise Exception(f"Cannot open PostgreSQL: {self.db.lastError().text()}")

        self._ensure_schema()
        self._populate_defect_catalog()

    # ------------------------------------------------------------------
    #  Конфиг и схема
    # ------------------------------------------------------------------
    @staticmethod
    def _load_config(config_path: str) -> dict:
        # db_config.json лежит РЯДОМ с .exe (в dev — в корне проекта): один конфиг
        # на всех, host = сетевой IP сервера с БД. См. app_paths.app_dir().
        here = app_dir()
        path = config_path if os.path.isabs(config_path) else os.path.join(here, config_path)
        if not os.path.isfile(path):
            raise FileNotFoundError(
                f"Не найден {path}. Создайте db_config.json с host/port/dbname/user/password."
            )
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def get_schema_version(self) -> int:
        """Текущая версия структуры БД (MAX из таблицы schema_version).

        0 — если таблицы нет или прочитать не удалось. Используется для сверки с
        version.SCHEMA_VERSION при старте (совместимость программы и базы).
        """
        try:
            q = QSqlQuery(self.db)
            if q.exec("SELECT COALESCE(MAX(version), 0) FROM schema_version") and q.next():
                return int(q.value(0))
        except Exception:
            pass
        return 0

    def _table_exists(self, name: str) -> bool:
        q = QSqlQuery(self.db)
        q.prepare("SELECT to_regclass(?)")
        q.bindValue(0, f"public.{name}")
        if q.exec() and q.next():
            return q.value(0) is not None
        return False

    def _ensure_schema(self) -> None:
        """Если таблиц ещё нет — применяет schema.sql (создание с нуля)."""
        if self._table_exists("tests"):
            return
        # schema.sql — read-only ресурс, вшит в бандл. Читается только на пустой
        # БД (первый запуск на сервере); на клиентах tests уже есть → выходим выше.
        schema_path = os.path.join(bundle_dir(), "schema.sql")
        with open(schema_path, encoding="utf-8") as f:
            raw = f.read()
        # Убираем построчные комментарии и внешнюю транзакцию (обернём своей)
        lines = []
        for line in raw.splitlines():
            idx = line.find("--")
            if idx >= 0:
                line = line[:idx]
            lines.append(line)
        body = "\n".join(lines)
        statements = [s.strip() for s in body.split(";") if s.strip()]
        self.db.transaction()
        try:
            for stmt in statements:
                if stmt.upper() in ("BEGIN", "COMMIT"):
                    continue
                q = QSqlQuery(self.db)
                if not q.exec(stmt):
                    raise Exception(f"Schema error: {q.lastError().text()}\n{stmt[:120]}")
        except Exception:
            self.db.rollback()
            raise
        else:
            self.db.commit()

    # ------------------------------------------------------------------
    #  Справочник дефектов (начальное наполнение)
    # ------------------------------------------------------------------
    _DEFECT_CATALOG: 'dict[str, list[str]]' = {
        'Антистатик': ['Смятие'],
        'Корпус': [
            'Коррозия внутренней пов-ти',
            'Повреждение уплотнительной пов-ти',
            'Деформация геометрии (овальность)',
        ],
        'Крепёж корпусной': ['Вытягивание крепежа', 'Срез / смятие резьбы'],
        'Крепёж поршневой': ['Вытягивание крепежа', 'Срез / смятие резьбы'],
        'Крепёж шпиндельной втулки': ['Вытягивание крепежа', 'Срез / смятие резьбы'],
        'Левый штуцер / патрубок': [
            'Повреждение уплотнительной пов-ти под кольцо',
            'Деформация посадочных мест под поршень',
            'Коррозия внутренней пов-ти',
            'Срез / смятие резьбы (для разборной конструкции)',
        ],
        'Левый поршень': [
            'Плохая поверхность уплотнения после расточки',
            'Деформация геометрии деталей',
            'Коррозия комплектующих',
            'Повреждение уплотнительной пов-ти под кольцо',
            'Выдавливание материала седла из посадочного гнезда',
            'Повреждение седла абразивными частицами',
            'Потеря упругости пружин поджатия седла',
            'Низкая высота уплотнения',
        ],
        'Правый штуцер / патрубок': [
            'Повреждение уплотнительной пов-ти под кольцо',
            'Деформация посадочных мест под поршень',
            'Коррозия внутренней пов-ти',
            'Срез / смятие резьбы (для разборной конструкции)',
        ],
        'Правый поршень': [
            'Плохая поверхность уплотнения после расточки',
            'Деформация геометрии деталей',
            'Коррозия комплектующих',
            'Повреждение уплотнительной пов-ти под кольцо',
            'Выдавливание материала седла из посадочного гнезда',
            'Повреждение седла абразивными частицами',
            'Потеря упругости пружин поджатия седла',
            'Низкая высота уплотнения',
        ],
        'Реверсивная втулка': [
            'Пористость материала',
            'Несоответствие геометрических размеров',
            'Смятие / деформация',
        ],
        'Резиновые / полиуретановые / прочие кольца': [
            'Несоответствие геометрических размеров',
            'Остаточная деформация сжатия',
            'Изменение формы поперечного сечения',
            'Скручивание кольца в канавке',
            'Выдавливание (экструзия) в зазор',
            'Набухание',
            'Отслоение поверхностного слоя',
            'Абразивный износ поверхности',
            'Радиальные трещины по наружному диаметру',
        ],
        'Уплотнение Полиуретан': [
            'Несоответствие геометрических размеров',
            'Срезание / слизывание уплотнительной кромки',
            'Абразивный износ от частиц в рабочей среде',
            'Локальный выров в месте охрупчивания',
            'Выров сектора уплотнения',
            'Выдавливание сектора уплотнения',
            'Усталостное разрушение (образование трещин)',
            'Канавообразные углубления',
            'Кавитационная эррозия',
        ],
        'Уплотнение Фторопласт': [
            'Несоответствие геометрических размеров',
            'Локальное расплющивание, вытекание материала',
            'Срезание / слизывание уплотнительной кромки',
            'Абразивный износ от частиц в рабочей среде',
            'Раковины и поры в зоне контакта',
            'Борозды и задиры в зоне контакта',
            'Канавообразные углубления',
            'Увеличение ширины уплотнения (раздавливание)',
        ],
        'Уплотнение PEEK': [
            'Несоответствие геометрических размеров',
            'Биение намятой уплотнительной поверхности',
            'Борозды и задиры в зоне контакта',
            'Канавообразные углубления',
            'Абразивный износ от частиц в рабочей среде',
        ],
        'Защитные кольца': [
            'Несоответствие геометрических размеров',
            'Скручивание кольца в канавке',
            'Выдавливание (экструзия) в зазор',
        ],
        'Пробка': [
            'Несоответствие геометрических размеров',
            'Риски и царапины от твёрдых частиц в среде',
            'Абразивный износ',
            'Кавитационная эрозия',
            'Несферичность сферы пробки',
            'Несоосность цапф',
            'Овализация проходного отверстия',
        ],
    }

    def _populate_defect_catalog(self) -> None:
        # Досеваем справочник при КАЖДОМ старте: ON CONFLICT DO NOTHING делает это
        # безопасным и дешёвым, а новые узлы/категории, добавленные в _DEFECT_CATALOG,
        # подхватываются даже в уже заполненной базе (иначе не появлялись бы никогда).
        self.db.transaction()
        try:
            for node, categories in self._DEFECT_CATALOG.items():
                for cat in categories:
                    ins = QSqlQuery(self.db)
                    ins.prepare(
                        "INSERT INTO defect_catalog (node, category) VALUES (?, ?) "
                        "ON CONFLICT (node, category) DO NOTHING"
                    )
                    ins.bindValue(0, node)
                    ins.bindValue(1, cat)
                    ins.exec()
        finally:
            self.db.commit()

    # ------------------------------------------------------------------
    #  API справочника дефектов
    # ------------------------------------------------------------------
    def get_defect_nodes(self) -> list:
        query = QSqlQuery(self.db)
        # Порядок вставки сохраняем через MIN(id) внутри узла
        query.exec("SELECT node FROM defect_catalog GROUP BY node ORDER BY MIN(id)")
        result: list = []
        while query.next():
            result.append(query.value(0))
        return result

    def get_defect_categories(self, node: str) -> list:
        query = QSqlQuery(self.db)
        query.prepare("SELECT category FROM defect_catalog WHERE node = ? ORDER BY id")
        query.bindValue(0, node)
        query.exec()
        result: list = []
        while query.next():
            if query.value(0):
                result.append(query.value(0))
        return result

    def add_defect_node(self, node: str) -> bool:
        node = node.strip()
        if not node:
            return False
        query = QSqlQuery(self.db)
        query.prepare("SELECT COUNT(*) FROM defect_catalog WHERE node = ?")
        query.bindValue(0, node)
        query.exec()
        if query.next() and query.value(0) > 0:
            return False
        query.prepare(
            "INSERT INTO defect_catalog (node, category) VALUES (?, '') "
            "ON CONFLICT (node, category) DO NOTHING"
        )
        query.bindValue(0, node)
        query.exec()
        return query.numRowsAffected() > 0

    def add_defect_category(self, node: str, category: str) -> bool:
        node = node.strip()
        category = category.strip()
        if not node or not category:
            return False
        query = QSqlQuery(self.db)
        query.prepare(
            "INSERT INTO defect_catalog (node, category) VALUES (?, ?) "
            "ON CONFLICT (node, category) DO NOTHING"
        )
        query.bindValue(0, node)
        query.bindValue(1, category)
        query.exec()
        return query.numRowsAffected() > 0

    # ------------------------------------------------------------------
    #  Справочник значений комбобоксов
    # ------------------------------------------------------------------
    def get_combobox_options(self, combobox_name: str) -> list:
        query = QSqlQuery(self.db)
        query.prepare("SELECT value FROM combobox_options WHERE combobox_name = ? ORDER BY value")
        query.bindValue(0, combobox_name)
        query.exec()
        result = []
        while query.next():
            result.append(query.value(0))
        return result

    def add_combobox_option(self, combobox_name: str, value: str) -> bool:
        value = value.strip()
        if not value:
            return False
        query = QSqlQuery(self.db)
        query.prepare(
            "INSERT INTO combobox_options (combobox_name, value) VALUES (?, ?) "
            "ON CONFLICT (combobox_name, value) DO NOTHING"
        )
        query.bindValue(0, combobox_name)
        query.bindValue(1, value)
        query.exec()
        return query.numRowsAffected() > 0

    # ------------------------------------------------------------------
    #  Пользователи
    # ------------------------------------------------------------------
    def add_user(self, fio, password, role='admin'):
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        query = QSqlQuery(self.db)
        query.prepare("INSERT INTO users (fio, password, role) VALUES (?, ?, ?)")
        query.bindValue(0, fio)
        query.bindValue(1, hashed.decode('utf-8'))
        query.bindValue(2, role)
        query.exec()

    # ------------------------------------------------------------------
    #  Подписанты отчётов (должность/факсимиле по ФИО, утверждающий)
    # ------------------------------------------------------------------
    def get_user_signature(self, fio: str) -> Optional[dict]:
        """По ФИО — данные для подписи: {fio, position, facsimile(bytes|None),
        can_approve}. None, если пользователь не найден или ФИО пустое."""
        if not fio or not str(fio).strip():
            return None
        q = QSqlQuery(self.db)
        q.prepare("SELECT fio, position, can_approve, facsimile FROM users WHERE fio = ?")
        q.bindValue(0, str(fio).strip())
        if not (q.exec() and q.next()):
            return None
        fax = q.value(3)
        fax_bytes = bytes(fax) if isinstance(fax, QByteArray) and not fax.isEmpty() else None
        return {
            "fio": q.value(0) or "",
            "position": q.value(1) or "",
            "can_approve": bool(q.value(2)),
            "facsimile": fax_bytes,
        }

    def get_approver(self) -> Optional[dict]:
        """Единственный утверждающий (can_approve = TRUE): {fio, position,
        facsimile}. None, если такого пользователя нет. Утверждающий один
        (по договорённости); при нескольких берём первого по ФИО."""
        q = QSqlQuery(self.db)
        q.exec("SELECT fio, position, facsimile FROM users "
               "WHERE can_approve = TRUE AND active = TRUE ORDER BY fio LIMIT 1")
        if not q.next():
            return None
        fax = q.value(2)
        fax_bytes = bytes(fax) if isinstance(fax, QByteArray) and not fax.isEmpty() else None
        return {
            "fio": q.value(0) or "",
            "position": q.value(1) or "",
            "facsimile": fax_bytes,
        }

    def count_user_references(self, fio: str) -> int:
        """Сколько испытаний ссылаются на этого пользователя как исполнителя/
        подписанта (conducted_by/modified_by/issued_by). Нужно, чтобы решить:
        архивировать (если есть ссылки) или можно удалять насовсем."""
        if not fio:
            return 0
        q = QSqlQuery(self.db)
        q.prepare("SELECT COUNT(*) FROM tests "
                  "WHERE conducted_by = ? OR modified_by = ? OR issued_by = ?")
        q.bindValue(0, fio); q.bindValue(1, fio); q.bindValue(2, fio)
        if q.exec() and q.next():
            return int(q.value(0))
        return 0

    def set_user_active(self, user_id: int, active: bool) -> None:
        q = QSqlQuery(self.db)
        q.prepare("UPDATE users SET active = ? WHERE id = ?")
        q.bindValue(0, bool(active)); q.bindValue(1, user_id)
        q.exec()

    # ------------------------------------------------------------------
    #  Блокировка одновременного редактирования испытания (test_locks)
    # ------------------------------------------------------------------
    LOCK_STALE_SECONDS = 180   # замок «протухает» через 3 мин без пульса

    def acquire_test_lock(self, test_id: int, fio: str) -> Optional[str]:
        """Пытается занять испытание на редактирование. Возвращает ФИО текущего
        держателя, если оно уже занято ДРУГИМ пользователем (свежий замок);
        иначе занимает/обновляет замок за собой и возвращает None. Протухшие
        замки (нет пульса дольше LOCK_STALE_SECONDS) снимаются автоматически."""
        if not test_id:
            return None
        self.db.transaction()
        try:
            q = QSqlQuery(self.db)
            q.prepare("DELETE FROM test_locks WHERE heartbeat < now() - (? * interval '1 second')")
            q.bindValue(0, self.LOCK_STALE_SECONDS)
            q.exec()

            q2 = QSqlQuery(self.db)
            q2.prepare("SELECT fio FROM test_locks WHERE test_id = ?")
            q2.bindValue(0, test_id)
            if not q2.exec():
                log(f"[LOCK] SELECT holder FAILED test_id={test_id}: {q2.lastError().text()}")
            holder = q2.value(0) if q2.next() else None
            log(f"[LOCK] acquire test_id={test_id} me='{fio}' holder='{holder}'")
            if holder and holder != fio:
                self.db.commit()
                return holder

            q3 = QSqlQuery(self.db)
            q3.prepare("INSERT INTO test_locks (test_id, fio, opened_at, heartbeat) "
                       "VALUES (?, ?, now(), now()) "
                       "ON CONFLICT (test_id) DO UPDATE SET fio = EXCLUDED.fio, heartbeat = now()")
            q3.bindValue(0, test_id); q3.bindValue(1, fio)
            if not q3.exec():
                log(f"[LOCK] INSERT/UPSERT FAILED test_id={test_id}: {q3.lastError().text()}")
            self.db.commit()
            return None
        except Exception as e:
            self.db.rollback()
            log(f"[LOCK] acquire EXCEPTION test_id={test_id}: {e}")
            return None

    def refresh_test_lock(self, test_id: int, fio: str) -> None:
        """Продлевает замок (обновляет heartbeat), пока окно редактирования открыто."""
        q = QSqlQuery(self.db)
        q.prepare("UPDATE test_locks SET heartbeat = now() WHERE test_id = ? AND fio = ?")
        q.bindValue(0, test_id); q.bindValue(1, fio)
        q.exec()

    def release_test_lock(self, test_id: int, fio: str) -> None:
        """Снимает замок при закрытии окна редактирования."""
        q = QSqlQuery(self.db)
        q.prepare("DELETE FROM test_locks WHERE test_id = ? AND fio = ?")
        q.bindValue(0, test_id); q.bindValue(1, fio)
        q.exec()

    # ------------------------------------------------------------------
    #  Серии испытаний
    # ------------------------------------------------------------------
    def get_series_number(self, group_id: int) -> Optional[str]:
        query = QSqlQuery(self.db)
        query.prepare("SELECT series_number FROM test_groups WHERE id = ?")
        query.bindValue(0, group_id)
        if query.exec() and query.next():
            val = query.value(0)
            return str(val) if val else None
        return None

    def assign_series_number(self, group_id: int, year: int) -> str:
        existing = self.get_series_number(group_id)
        if existing:
            return existing
        query = QSqlQuery(self.db)
        query.prepare("SELECT COALESCE(MAX(series_seq), 0) FROM test_groups WHERE series_year = ?")
        query.bindValue(0, year)
        last_seq = 0
        if query.exec() and query.next():
            v = query.value(0)
            last_seq = int(v) if v else 0
        seq = last_seq + 1
        number = f"С-{str(year)[-2:]}-{seq:03d}"
        q2 = QSqlQuery(self.db)
        q2.prepare(
            "UPDATE test_groups SET series_number = ?, series_year = ?, series_seq = ? WHERE id = ?"
        )
        q2.bindValue(0, number)
        q2.bindValue(1, year)
        q2.bindValue(2, seq)
        q2.bindValue(3, group_id)
        q2.exec()
        return number

    def get_all_series(self) -> List[dict]:
        query = QSqlQuery(self.db)
        query.exec(
            "SELECT id, series_number, series_year, series_seq, created_at "
            "FROM test_groups WHERE series_number IS NOT NULL "
            "ORDER BY series_year DESC, series_seq ASC"
        )
        results = []
        while query.next():
            results.append({
                "group_id":      query.value(0),
                "series_number": query.value(1),
                "year":          query.value(2),
                "seq":           query.value(3),
                "created_at":    query.value(4),
            })
        return results

    def get_series_characteristic(self, group_id: int) -> str:
        """Характеристика серии (зачем начата). Пусто → ''."""
        q = QSqlQuery(self.db)
        q.prepare("SELECT characteristic FROM test_groups WHERE id = ?")
        q.bindValue(0, group_id)
        if q.exec() and q.next() and not q.isNull(0):
            return str(q.value(0))
        return ""

    def set_series_characteristic(self, group_id: int, text: Optional[str]) -> None:
        q = QSqlQuery(self.db)
        q.prepare("UPDATE test_groups SET characteristic = ? WHERE id = ?")
        q.bindValue(0, (text or "").strip() or None)
        q.bindValue(1, group_id)
        q.exec()

    # ==================================================================
    #  ЛИНЕЙКИ (test_families) — объединение серий (test_groups)
    # ==================================================================
    def get_family_number(self, family_id: int) -> Optional[str]:
        q = QSqlQuery(self.db)
        q.prepare("SELECT family_number FROM test_families WHERE id = ?")
        q.bindValue(0, family_id)
        if q.exec() and q.next():
            val = q.value(0)
            return str(val) if val else None
        return None

    def assign_family_number(self, family_id: int, year: int) -> str:
        """Присваивает линейке автономер вида «Л 2026-001» (если ещё не присвоен)."""
        existing = self.get_family_number(family_id)
        if existing:
            return existing
        q = QSqlQuery(self.db)
        q.prepare("SELECT COALESCE(MAX(family_seq), 0) FROM test_families WHERE family_year = ?")
        q.bindValue(0, year)
        last_seq = 0
        if q.exec() and q.next():
            v = q.value(0)
            last_seq = int(v) if v else 0
        seq = last_seq + 1
        number = f"Л-{str(year)[-2:]}-{seq:03d}"  # единообразно с сериями «С-26-001»
        q2 = QSqlQuery(self.db)
        q2.prepare(
            "UPDATE test_families SET family_number = ?, family_year = ?, family_seq = ? WHERE id = ?"
        )
        q2.bindValue(0, number)
        q2.bindValue(1, year)
        q2.bindValue(2, seq)
        q2.bindValue(3, family_id)
        q2.exec()
        return number

    def create_family(self, year: int, name: Optional[str] = None) -> int:
        """Создаёт новую линейку с автономером и (опционально) названием, возвращает id."""
        q = QSqlQuery(self.db)
        q.prepare("INSERT INTO test_families (name) VALUES (?) RETURNING id")
        q.bindValue(0, name if name else None)
        if not q.exec() or not q.next():
            raise Exception(f"create_family: {q.lastError().text()}")
        fid = int(q.value(0))
        self.assign_family_number(fid, year)
        return fid

    def get_family_name(self, family_id: int) -> Optional[str]:
        q = QSqlQuery(self.db)
        q.prepare("SELECT name FROM test_families WHERE id = ?")
        q.bindValue(0, family_id)
        if q.exec() and q.next():
            val = q.value(0)
            return str(val) if val else None
        return None

    def set_family_name(self, family_id: int, name: Optional[str]) -> None:
        q = QSqlQuery(self.db)
        q.prepare("UPDATE test_families SET name = ? WHERE id = ?")
        q.bindValue(0, name if name else None)
        q.bindValue(1, family_id)
        q.exec()

    def set_group_family(self, group_id: int, family_id: Optional[int]) -> None:
        """Привязывает серию (группу) к линейке. family_id=None — отвязать."""
        q = QSqlQuery(self.db)
        q.prepare("UPDATE test_groups SET family_id = ? WHERE id = ?")
        q.bindValue(0, family_id if family_id else None)
        q.bindValue(1, group_id)
        q.exec()

    def get_family_id_for_group(self, group_id: int) -> Optional[int]:
        q = QSqlQuery(self.db)
        q.prepare("SELECT family_id FROM test_groups WHERE id = ?")
        q.bindValue(0, group_id)
        # ВАЖНО: QPSQL отдаёт NULL-integer как 0, поэтому NULL ловим через isNull(),
        # а не сравнением значения (иначе 0 спутается с валидным id и сломает
        # проверки «линейка есть?»).
        if q.exec() and q.next() and not q.isNull(0):
            return int(q.value(0))
        return None

    def get_family_id_for_test(self, test_id: int) -> Optional[int]:
        """Линейка испытания: test → его группа → family_id группы."""
        q = QSqlQuery(self.db)
        q.prepare(
            "SELECT g.family_id FROM test_group_members m "
            "JOIN test_groups g ON g.id = m.group_id "
            "WHERE m.test_id = ? LIMIT 1"
        )
        q.bindValue(0, test_id)
        if q.exec() and q.next() and not q.isNull(0):  # NULL-integer → isNull (см. выше)
            return int(q.value(0))
        return None

    def get_family_members(self, family_id: int) -> List[int]:
        """group_id всех серий линейки в порядке прогрессии (год/номер серии)."""
        q = QSqlQuery(self.db)
        q.prepare(
            "SELECT id FROM test_groups WHERE family_id = ? "
            "ORDER BY series_year NULLS LAST, series_seq NULLS LAST, id"
        )
        q.bindValue(0, family_id)
        out: List[int] = []
        if q.exec():
            while q.next():
                out.append(int(q.value(0)))
        return out

    def get_all_families(self) -> List[dict]:
        q = QSqlQuery(self.db)
        q.exec(
            "SELECT id, family_number, name, family_year, family_seq "
            "FROM test_families ORDER BY family_year DESC NULLS LAST, family_seq ASC NULLS LAST"
        )
        results = []
        while q.next():
            results.append({
                "family_id":     q.value(0),
                "family_number": q.value(1),
                "name":          q.value(2),
                "year":          q.value(3),
                "seq":           q.value(4),
            })
        return results

    # ==================================================================
    #  ИСПЫТАНИЯ: запись (раскладка кортежа по нормализованным таблицам)
    # ==================================================================
    def insert_test(self, data: Tuple) -> Tuple[Optional[int], str]:
        self.db.transaction()
        try:
            test_id = self._insert_core(data)
            self._write_children(test_id, data)
        except Exception as e:
            self.db.rollback()
            raise Exception(f"Insert error: {e}")
        else:
            self.db.commit()
        return test_id, data[I_TEST_NUMBER]

    def update_test(self, test_id: int, data: Tuple):
        self.db.transaction()
        try:
            self._update_core(test_id, data)
            self._write_children(test_id, data)   # дочерние — полная перезапись
        except Exception as e:
            self.db.rollback()
            raise Exception(f"Update error: {e}")
        else:
            self.db.commit()

    def _core_values(self, data: Tuple) -> list:
        """Значения полей ядра tests из входного кортежа (с приведением типов)."""
        return [
            data[I_TEST_NUMBER],
            _to_int(data[I_DN]),
            _to_int(data[I_PN]),
            data[I_TEST_TYPE],
            _ru_bool(data[I_RESOURCE]),
            _ru_bool(data[I_HEAT]),
            _to_int(data[I_TEMP]),
            data[I_TEST_NAME],
            _to_date(data[I_DATE_START]),
            _to_date(data[I_DATE_END]),
            data[I_GOAL],
            data[I_TASKS],
            data[I_CONSTRUCTION_TEXT],
            data[I_ANALYSIS_TEXT],
            data[I_CONCLUSION],
            data[I_REMARKS],
            data[I_STATUS] or "Запланировано",
            data[I_LOAD_METHOD],
            data[I_MEDIUM],
            data[I_ISSUED_BY],
            data[I_CONDUCTED_BY],
            _ru_bool(data[I_TORQUE_ENABLED]),
            data[I_LAST_MODIFIED] or None,   # last_modified TIMESTAMP: '' → NULL
            data[I_MODIFIED_BY],
        ]

    _CORE_COLS = (
        "test_number, dn, pn, test_type, resource, heat, temp, test_name, "
        "date_start, date_end, goal, tasks, construction_text, analysis_text, "
        "conclusion, remarks, status, load_method, medium, issued_by, conducted_by, "
        "torque_test_enabled, last_modified, modified_by"
    )

    def _insert_core(self, data: Tuple) -> int:
        # methodology хранится по FK — резолвим/создаём и добавляем отдельным полем
        method_id = self._resolve_methodology_id(data[I_METHODOLOGY])
        cols = self._CORE_COLS + ", methodology_id"
        vals = self._core_values(data) + [method_id]
        placeholders = ", ".join(["?"] * len(vals))
        q = QSqlQuery(self.db)
        q.prepare(f"INSERT INTO tests ({cols}) VALUES ({placeholders}) RETURNING id")
        for i, v in enumerate(vals):
            q.bindValue(i, v)
        if not q.exec():
            raise Exception(q.lastError().text())
        if not q.next():
            raise Exception("RETURNING id пуст")
        return int(q.value(0))

    def _update_core(self, test_id: int, data: Tuple) -> None:
        method_id = self._resolve_methodology_id(data[I_METHODOLOGY])
        assignments = ", ".join(f"{c.strip()} = ?" for c in self._CORE_COLS.split(","))
        assignments += ", methodology_id = ?"
        q = QSqlQuery(self.db)
        q.prepare(f"UPDATE tests SET {assignments} WHERE id = ?")
        vals = self._core_values(data) + [method_id]
        for i, v in enumerate(vals):
            q.bindValue(i, v)
        q.bindValue(len(vals), test_id)
        if not q.exec():
            raise Exception(q.lastError().text())

    def _resolve_methodology_id(self, name) -> Optional[int]:
        name = (name or "").strip()
        if not name:
            return None
        q = QSqlQuery(self.db)
        q.prepare("SELECT id FROM methodologies WHERE name = ?")
        q.bindValue(0, name)
        if q.exec() and q.next():
            return int(q.value(0))
        q.prepare("INSERT INTO methodologies (name) VALUES (?) "
                  "ON CONFLICT (name) DO NOTHING RETURNING id")
        q.bindValue(0, name)
        if q.exec() and q.next():
            return int(q.value(0))
        # Уже существовала (гонка) — читаем ещё раз
        q.prepare("SELECT id FROM methodologies WHERE name = ?")
        q.bindValue(0, name)
        if q.exec() and q.next():
            return int(q.value(0))
        return None

    def _exec(self, sql: str, *params) -> QSqlQuery:
        q = QSqlQuery(self.db)
        q.prepare(sql)
        for i, p in enumerate(params):
            q.bindValue(i, p)
        if not q.exec():
            raise Exception(q.lastError().text())
        return q

    def _write_children(self, test_id: int, data: Tuple) -> None:
        """Полная перезапись всех дочерних таблиц для одного испытания."""
        # Чистим старые строки (при insert их нет — no-op)
        for tbl in ("test_objects", "test_controls", "test_cycles", "test_seal_status",
                    "test_equipment", "test_torque", "test_defects", "test_photos",
                    "test_media"):
            self._exec(f"DELETE FROM {tbl} WHERE test_id = ?", test_id)
        self._exec("DELETE FROM test_drive WHERE test_id = ?", test_id)

        # --- Объекты испытания ---
        for ordinal, row in enumerate(_load_json(data[I_OBJECT_ITEMS], [])):
            row = list(row) + ["", "", ""]
            self._exec(
                "INSERT INTO test_objects (test_id, ordinal, name, designation, code_1c) "
                "VALUES (?, ?, ?, ?, ?)",
                test_id, ordinal, row[0], row[1], row[2],
            )

        # --- Контроль (input/intermediate/output) ---
        for field_idx, stage in CONTROL_STAGES.items():
            grid = _load_json(data[field_idx], [])
            for r, row in enumerate(grid):
                for c, val in enumerate(row):
                    self._exec(
                        "INSERT INTO test_controls (test_id, stage, row_no, col_no, value) "
                        "VALUES (?, ?, ?, ?, ?)",
                        test_id, stage, r, c, val,
                    )

        # --- Циклы + герметичность + связанные поля ядра ---
        cycles = _load_json(data[I_CYCLES], {})
        diff = cycles.get("diff_pressure", {}) if isinstance(cycles, dict) else {}
        for side, mode, key in CYCLE_COMBOS:
            self._exec(
                "INSERT INTO test_cycles (test_id, side, mode, diff_pressure, cycles_count) "
                "VALUES (?, ?, ?, ?, ?)",
                test_id, side, mode, diff.get(key, ""), cycles.get(key, ""),
            )
        seal = cycles.get("seal_status", {}) if isinstance(cycles, dict) else {}
        for stage in SEAL_STAGES:
            st = seal.get(stage, {}) if isinstance(seal, dict) else {}
            for target in ("closure", "external"):
                self._exec(
                    "INSERT INTO test_seal_status (test_id, stage, target, result) "
                    "VALUES (?, ?, ?, ?)",
                    test_id, stage, target, st.get(target, "not_tested"),
                )
        # Поля ядра, жившие в cycles JSON
        self._exec(
            "UPDATE tests SET planned_resource = ?, input_status = ?, resource_status = ?, "
            "failure_node = ?, failure_cycle = ? WHERE id = ?",
            cycles.get("planned_resource", "") if isinstance(cycles, dict) else "",
            cycles.get("input_status", "") if isinstance(cycles, dict) else "",
            cycles.get("resource_status", "") if isinstance(cycles, dict) else "",
            cycles.get("failure_node", "") if isinstance(cycles, dict) else "",
            cycles.get("failure_cycle", "") if isinstance(cycles, dict) else "",
            test_id,
        )

        # --- Оснастка ---
        for ordinal, row in enumerate(_load_json(data[I_EQUIPMENT], [])):
            row = list(row) + ["", "", "", "", ""]
            self._exec(
                "INSERT INTO test_equipment (test_id, ordinal, designation, name, code_1c, location, quantity) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                test_id, ordinal, row[0], row[1], row[2], row[3], row[4],
            )

        # --- Момент кручения: input (4 колонки) и output (3 колонки) ---
        for ordinal, row in enumerate(_load_json(data[I_TORQUE_INPUT], [])):
            row = list(row) + ["", "", "", ""]
            self._exec(
                "INSERT INTO test_torque (test_id, kind, ordinal, medium_feed, diff_pressure, calc_torque, actual_torque) "
                "VALUES (?, 'input', ?, ?, ?, ?, ?)",
                test_id, ordinal, row[0], row[1], row[2], row[3],
            )
        for ordinal, row in enumerate(_load_json(data[I_TORQUE_OUTPUT], [])):
            row = list(row) + ["", "", ""]
            self._exec(
                "INSERT INTO test_torque (test_id, kind, ordinal, medium_feed, diff_pressure, calc_torque, actual_torque) "
                "VALUES (?, 'output', ?, ?, NULL, ?, ?)",
                test_id, ordinal, row[0], row[1], row[2],
            )

        # --- Дефекты (2 слота) ---
        defects = _load_json(data[I_DEFECTS], {})
        if isinstance(defects, dict):
            for slot in (1, 2):
                node = defects.get(f"node_{slot}", "")
                cat = defects.get(f"category_{slot}", "")
                if node or cat:
                    self._exec(
                        "INSERT INTO test_defects (test_id, slot, node, category) VALUES (?, ?, ?, ?)",
                        test_id, slot, node, cat,
                    )

        # --- Тип управления (1:1) ---
        control = _load_json(data[I_CONTROL], {})
        if isinstance(control, dict) and any(control.values()):
            self._exec(
                "INSERT INTO test_drive (test_id, type, model, force_move, force_break, open_time, close_time) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                test_id, control.get("type", ""), control.get("model", ""),
                control.get("force_move", ""), control.get("force_break", ""),
                control.get("open_time", ""), control.get("close_time", ""),
            )

        # --- Фото (construction + analysis) ---
        for kind, field_idx in (("construction", I_CONSTRUCTION_PHOTOS),
                                 ("analysis", I_ANALYSIS_PHOTOS)):
            # Разделитель путей — '\n', а НЕ запятая: имена файлов могут содержать
            # запятую и тогда путь рвётся на куски (см. main.py save_dialog_data).
            csv = data[field_idx] or ""
            for ordinal, path in enumerate(p for p in csv.split("\n") if p):
                self._exec(
                    "INSERT INTO test_photos (test_id, kind, path, ordinal) VALUES (?, ?, ?, ?)",
                    test_id, kind, path, ordinal,
                )

        # --- Рабочая среда по этапам (6 значений) ---
        for stage, level, idx in MEDIA_MAP:
            val = data[idx]
            if val:
                self._exec(
                    "INSERT INTO test_media (test_id, stage, level, medium) VALUES (?, ?, ?, ?)",
                    test_id, stage, level, val,
                )

    # ==================================================================
    #  ИСПЫТАНИЯ: чтение (сборка нормализованных таблиц обратно в кортеж)
    # ==================================================================
    #  Порядок 37-элементного кортежа совпадает со старым SELECT * из SQLite:
    #  0 id,1 test_number,2 dn,3 pn,4 test_type,5 resource,6 heat,7 temp,
    #  8 test_name,9 date_start,10 date_end,11 goal,12 object_items,
    #  13 construction_text,14 construction_photos,15 tasks,16 input_control,
    #  17 intermediate_control,18 output_control,19 cycles,20 analysis_text,
    #  21 analysis_photos,22 conclusion,23 last_modified,24 modified_by,
    #  25 issued_by,26 conducted_by,27 status,28 load_method,29 medium,
    #  30 test_methodology,31 equipment_json,32 torque_test_enabled,
    #  33 torque_input_json,34 torque_output_json,35 defects,36 control_json
    # ------------------------------------------------------------------
    def get_test_by_id(self, test_id: int) -> Optional[Tuple]:
        q = QSqlQuery(self.db)
        q.prepare(
            "SELECT t.id, t.test_number, t.dn, t.pn, t.test_type, t.resource, t.heat, "
            "t.temp, t.test_name, t.date_start, t.date_end, t.goal, t.construction_text, "
            "t.tasks, t.analysis_text, t.conclusion, t.status, t.load_method, t.medium, "
            "t.issued_by, t.conducted_by, t.torque_test_enabled, t.last_modified, "
            "t.modified_by, t.planned_resource, t.input_status, t.resource_status, "
            "t.failure_node, t.failure_cycle, m.name AS methodology, t.remarks "
            "FROM tests t LEFT JOIN methodologies m ON m.id = t.methodology_id "
            "WHERE t.id = ?"
        )
        q.bindValue(0, test_id)
        if not (q.exec() and q.next()):
            return None
        return self._assemble_tuple(q)

    def get_all_tests(self) -> List[Tuple]:
        q = QSqlQuery(self.db)
        q.exec(
            "SELECT t.id, t.test_number, t.dn, t.pn, t.test_type, t.resource, t.heat, "
            "t.temp, t.test_name, t.date_start, t.date_end, t.goal, t.construction_text, "
            "t.tasks, t.analysis_text, t.conclusion, t.status, t.load_method, t.medium, "
            "t.issued_by, t.conducted_by, t.torque_test_enabled, t.last_modified, "
            "t.modified_by, t.planned_resource, t.input_status, t.resource_status, "
            "t.failure_node, t.failure_cycle, m.name AS methodology, t.remarks "
            "FROM tests t LEFT JOIN methodologies m ON m.id = t.methodology_id ORDER BY t.id"
        )
        result = []
        while q.next():
            result.append(self._assemble_tuple(q))
        return result

    def _assemble_tuple(self, q: QSqlQuery) -> Tuple:
        """Собирает legacy-кортеж из строки ядра + дочерних таблиц.

        37 базовых полей (0..36) как в старом SQLite + 7 добавленных в конце
        (37 remarks, 38..43 — 6 «сред» по этапам). Новые поля идут в хвосте,
        чтобы не сдвигать индексы, на которые опираются main.py и аналитика."""
        test_id = int(q.value(0))
        object_items = self._read_objects(test_id)
        input_c, inter_c, output_c = self._read_controls(test_id)
        cycles_json = self._read_cycles_json(
            test_id,
            planned_resource=_s(q.value(24)),
            input_status=_s(q.value(25)),
            resource_status=_s(q.value(26)),
            failure_node=_s(q.value(27)),
            failure_cycle=_s(q.value(28)),
        )
        equipment_json = json.dumps(self._read_equipment(test_id))
        torque_in, torque_out = self._read_torque(test_id)
        defects_json = json.dumps(self._read_defects(test_id), ensure_ascii=False)
        control_json = json.dumps(self._read_drive(test_id), ensure_ascii=False)
        constr_photos, analysis_photos = self._read_photos(test_id)
        media = self._read_media(test_id)             # 6-кортеж (в порядке MEDIA_MAP)

        return (
            test_id,                                  # 0
            _s(q.value(1)),                           # 1 test_number
            _s(q.value(2)) if q.value(2) is not None else "",  # 2 dn (→ строка)
            _s(q.value(3)) if q.value(3) is not None else "",  # 3 pn
            _s(q.value(4)),                           # 4 test_type
            _bool_ru(q.value(5)),                     # 5 resource
            _bool_ru(q.value(6)),                     # 6 heat
            _s(q.value(7)) if q.value(7) is not None else "",  # 7 temp
            _s(q.value(8)),                           # 8 test_name
            _date_str(q.value(9)),                    # 9 date_start
            _date_str(q.value(10)),                   # 10 date_end
            _s(q.value(11)),                          # 11 goal
            json.dumps(object_items),                 # 12 object_items
            _s(q.value(12)),                          # 13 construction_text
            constr_photos,                            # 14 construction_photos
            _s(q.value(13)),                          # 15 tasks
            input_c,                                  # 16 input_control
            inter_c,                                  # 17 intermediate_control
            output_c,                                 # 18 output_control
            cycles_json,                              # 19 cycles
            _s(q.value(14)),                          # 20 analysis_text
            analysis_photos,                          # 21 analysis_photos
            _s(q.value(15)),                          # 22 conclusion
            _datetime_str(q.value(22)),               # 23 last_modified
            _s(q.value(23)),                          # 24 modified_by
            _s(q.value(19)),                          # 25 issued_by
            _s(q.value(20)),                          # 26 conducted_by
            _s(q.value(16)),                          # 27 status
            _s(q.value(17)),                          # 28 load_method
            _s(q.value(18)),                          # 29 medium
            _s(q.value(29)),                          # 30 test_methodology
            equipment_json,                           # 31 equipment_json
            _bool_ru(q.value(21)),                    # 32 torque_test_enabled
            torque_in,                                # 33 torque_input_json
            torque_out,                               # 34 torque_output_json
            defects_json,                             # 35 defects
            control_json,                             # 36 control_json
            _s(q.value(30)),                          # 37 remarks
            *media,                                   # 38..43 среды (low/high × 3 этапа)
        )

    def _read_media(self, test_id: int) -> tuple:
        """6 значений среды в порядке MEDIA_MAP (low/high × input/intermediate/output)."""
        q = self._exec(
            "SELECT stage, level, medium FROM test_media WHERE test_id = ?", test_id)
        by_key = {}
        while q.next():
            by_key[(q.value(0), q.value(1))] = _s(q.value(2))
        return tuple(by_key.get((stage, level), "") for stage, level, _idx in MEDIA_MAP)

    def _read_objects(self, test_id: int) -> list:
        q = self._exec(
            "SELECT name, designation, code_1c FROM test_objects WHERE test_id = ? ORDER BY ordinal",
            test_id)
        rows = []
        while q.next():
            rows.append([_s(q.value(0)), _s(q.value(1)), _s(q.value(2))])
        return rows

    def _read_controls(self, test_id: int):
        q = self._exec(
            "SELECT stage, row_no, col_no, value FROM test_controls WHERE test_id = ? "
            "ORDER BY stage, row_no, col_no", test_id)
        grids = {"input": {}, "intermediate": {}, "output": {}}
        for stage in grids:
            grids[stage] = {}
        maxcol = {"input": 0, "intermediate": 0, "output": 0}
        maxrow = {"input": 0, "intermediate": 0, "output": 0}
        cells = {"input": {}, "intermediate": {}, "output": {}}
        while q.next():
            stage = q.value(0); r = int(q.value(1)); c = int(q.value(2)); val = _s(q.value(3))
            cells[stage][(r, c)] = val
            maxcol[stage] = max(maxcol[stage], c)
            maxrow[stage] = max(maxrow[stage], r)

        def build(stage):
            if not cells[stage]:
                return "[]"
            grid = []
            for r in range(maxrow[stage] + 1):
                grid.append([cells[stage].get((r, c), "") for c in range(maxcol[stage] + 1)])
            return json.dumps(grid)
        return build("input"), build("intermediate"), build("output")

    def _read_cycles_json(self, test_id, planned_resource, input_status,
                          resource_status, failure_node, failure_cycle) -> str:
        q = self._exec(
            "SELECT side, mode, diff_pressure, cycles_count FROM test_cycles WHERE test_id = ?",
            test_id)
        by_key = {}
        for side, mode, key in CYCLE_COMBOS:
            by_key[(side, mode)] = key
        cycles = {}
        diff = {}
        while q.next():
            side = q.value(0); mode = q.value(1)
            key = by_key.get((side, mode))
            if key:
                cycles[key] = _s(q.value(3))
                diff[key] = _s(q.value(2))
        cycles["diff_pressure"] = diff

        qs = self._exec(
            "SELECT stage, target, result FROM test_seal_status WHERE test_id = ?", test_id)
        seal = {s: {} for s in SEAL_STAGES}
        while qs.next():
            stage = qs.value(0); target = qs.value(1); result = qs.value(2)
            seal.setdefault(stage, {})[target] = result
        cycles["seal_status"] = seal
        cycles["failure_node"] = failure_node
        cycles["failure_cycle"] = failure_cycle
        cycles["planned_resource"] = planned_resource
        cycles["input_status"] = input_status
        cycles["resource_status"] = resource_status
        return json.dumps(cycles, ensure_ascii=False)

    def _read_equipment(self, test_id: int) -> list:
        q = self._exec(
            "SELECT designation, name, code_1c, location, quantity FROM test_equipment "
            "WHERE test_id = ? ORDER BY ordinal", test_id)
        rows = []
        while q.next():
            rows.append([_s(q.value(0)), _s(q.value(1)), _s(q.value(2)), _s(q.value(3)), _s(q.value(4))])
        return rows

    def _read_torque(self, test_id: int):
        qi = self._exec(
            "SELECT medium_feed, diff_pressure, calc_torque, actual_torque FROM test_torque "
            "WHERE test_id = ? AND kind = 'input' ORDER BY ordinal", test_id)
        inp = []
        while qi.next():
            inp.append([_s(qi.value(0)), _s(qi.value(1)), _s(qi.value(2)), _s(qi.value(3))])
        qo = self._exec(
            "SELECT medium_feed, calc_torque, actual_torque FROM test_torque "
            "WHERE test_id = ? AND kind = 'output' ORDER BY ordinal", test_id)
        out = []
        while qo.next():
            out.append([_s(qo.value(0)), _s(qo.value(1)), _s(qo.value(2))])
        return json.dumps(inp), json.dumps(out)

    def _read_defects(self, test_id: int) -> dict:
        q = self._exec(
            "SELECT slot, node, category FROM test_defects WHERE test_id = ?", test_id)
        result = {"node_1": "", "category_1": "", "node_2": "", "category_2": ""}
        while q.next():
            slot = int(q.value(0))
            result[f"node_{slot}"] = _s(q.value(1))
            result[f"category_{slot}"] = _s(q.value(2))
        return result

    def _read_drive(self, test_id: int) -> dict:
        q = self._exec(
            "SELECT type, model, force_move, force_break, open_time, close_time "
            "FROM test_drive WHERE test_id = ?", test_id)
        if q.next():
            return {
                "type": _s(q.value(0)), "model": _s(q.value(1)),
                "force_move": _s(q.value(2)), "force_break": _s(q.value(3)),
                "open_time": _s(q.value(4)), "close_time": _s(q.value(5)),
            }
        return {"type": "", "model": "", "force_move": "", "force_break": "",
                "open_time": "", "close_time": ""}

    def _read_photos(self, test_id: int):
        q = self._exec(
            "SELECT kind, path FROM test_photos WHERE test_id = ? ORDER BY kind, ordinal", test_id)
        constr, analysis = [], []
        while q.next():
            (constr if q.value(0) == "construction" else analysis).append(_s(q.value(1)))
        # Склейка через '\n' (см. пояснение в _insert_children / main.py).
        return "\n".join(constr), "\n".join(analysis)

    def delete_test(self, test_id: int):
        # Дочерние удалятся каскадом (ON DELETE CASCADE)
        self._exec("DELETE FROM tests WHERE id = ?", test_id)

    # ------------------------------------------------------------------
    #  Связи испытаний
    # ------------------------------------------------------------------
    def add_link(self, test_id1: int, test_id2: int):
        if test_id1 == test_id2:
            return
        q = QSqlQuery(self.db)
        q.prepare("INSERT INTO test_links (test_id1, test_id2) VALUES (?, ?) "
                  "ON CONFLICT DO NOTHING")
        q.bindValue(0, min(test_id1, test_id2))
        q.bindValue(1, max(test_id1, test_id2))
        q.exec()

    def remove_link(self, test_id1: int, test_id2: int):
        q = QSqlQuery(self.db)
        q.prepare("DELETE FROM test_links WHERE (test_id1 = ? AND test_id2 = ?) "
                  "OR (test_id1 = ? AND test_id2 = ?)")
        q.bindValue(0, test_id1)
        q.bindValue(1, test_id2)
        q.bindValue(2, test_id2)
        q.bindValue(3, test_id1)
        q.exec()

    def get_links(self, test_id: int) -> List[Tuple]:
        q = QSqlQuery(self.db)
        q.prepare("""
            SELECT t.id, t.test_number, t.test_name, t.date_start, t.dn, t.pn, t.date_end, t.status
            FROM test_links l
            JOIN tests t ON (l.test_id1 = t.id OR l.test_id2 = t.id)
            WHERE (l.test_id1 = ? OR l.test_id2 = ?) AND t.id != ?
            ORDER BY t.date_start ASC
        """)
        q.bindValue(0, test_id)
        q.bindValue(1, test_id)
        q.bindValue(2, test_id)
        q.exec()
        links = []
        while q.next():
            links.append((
                q.value(0), q.value(1), q.value(2), _date_str(q.value(3)),
                _s(q.value(4)), _s(q.value(5)), _date_str(q.value(6)), q.value(7),
            ))
        return links

    def get_all_links(self):
        q = QSqlQuery(self.db)
        q.exec("SELECT test_id1, test_id2 FROM test_links")
        results = []
        while q.next():
            results.append((q.value(0), q.value(1)))
        return results

    # ------------------------------------------------------------------
    #  Методики
    # ------------------------------------------------------------------
    def add_methodology(self, name: str, description: str = ""):
        q = QSqlQuery(self.db)
        q.prepare("INSERT INTO methodologies (name, description) VALUES (?, ?) "
                  "ON CONFLICT (name) DO NOTHING")
        q.bindValue(0, name.strip())
        q.bindValue(1, description.strip())
        q.exec()

    def get_all_methodologies(self) -> List[str]:
        q = QSqlQuery(self.db)
        q.exec("SELECT name FROM methodologies ORDER BY name")
        result = []
        while q.next():
            result.append(q.value(0))
        return result

    def remove_methodology(self, name: str):
        q = QSqlQuery(self.db)
        q.prepare("DELETE FROM methodologies WHERE name = ?")
        q.bindValue(0, name)
        q.exec()

    # ------------------------------------------------------------------
    #  Справочник оснастки предприятия
    # ------------------------------------------------------------------
    def add_equipment(self, designation: str, name: str, code_1c: str = "",
                      location: str = "", quantity: int = 0):
        q = QSqlQuery(self.db)
        q.prepare("INSERT INTO equipment_catalog (designation, name, code_1c, location, quantity) "
                  "VALUES (?, ?, ?, ?, ?)")
        q.bindValue(0, designation.strip())
        q.bindValue(1, name.strip())
        q.bindValue(2, code_1c.strip())
        q.bindValue(3, location.strip())
        q.bindValue(4, quantity)
        q.exec()

    def get_all_equipment(self) -> List[Tuple]:
        q = QSqlQuery(self.db)
        q.exec("SELECT designation, name, code_1c, location, quantity FROM equipment_catalog ORDER BY name")
        result = []
        while q.next():
            result.append((q.value(0), q.value(1), q.value(2), q.value(3), q.value(4)))
        return result

    # ------------------------------------------------------------------
    #  Карта испытаний
    # ------------------------------------------------------------------
    def get_all_tests_for_map(self):
        q = QSqlQuery(self.db)
        q.exec(
            "SELECT id, test_number, dn, pn, test_name, status, construction_text, date_end, conclusion, date_start "
            "FROM tests ORDER BY id"
        )
        results = []
        while q.next():
            results.append((
                q.value(0), q.value(1), _s(q.value(2)), _s(q.value(3)), q.value(4),
                q.value(5), q.value(6), _date_str(q.value(7)), q.value(8),
                _date_str(q.value(9)),
            ))
        return results

    # ------------------------------------------------------------------
    #  Настройки (settings)
    # ------------------------------------------------------------------
    def get_setting(self, key: str, default=None):
        q = QSqlQuery(self.db)
        q.prepare("SELECT value FROM settings WHERE key = ?")
        q.bindValue(0, key)
        if q.exec() and q.next():
            return q.value(0)
        return default

    def set_setting(self, key: str, value):
        q = QSqlQuery(self.db)
        q.prepare("INSERT INTO settings (key, value) VALUES (?, ?) "
                  "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value")
        q.bindValue(0, key)
        q.bindValue(1, str(value))
        q.exec()

    def get_map_layout(self):
        raw = self.get_setting("map_layout")
        try:
            return json.loads(raw) if raw else {}
        except Exception:
            return {}

    def save_map_layout(self, layout: dict):
        self.set_setting("map_layout", json.dumps(layout))

    # ------------------------------------------------------------------
    #  Группы испытаний
    # ------------------------------------------------------------------
    def get_or_create_group(self, group_name: Optional[str] = None) -> int:
        q = QSqlQuery(self.db)
        if group_name:
            q.prepare("SELECT id FROM test_groups WHERE name = ?")
            q.bindValue(0, group_name)
            if q.exec() and q.next():
                return q.value(0)
        import time
        auto_name = f"Group-{int(time.time() * 1000) % 1000000}"
        q.prepare("INSERT INTO test_groups (name) VALUES (?) RETURNING id")
        q.bindValue(0, group_name if group_name else auto_name)
        q.exec()
        q.next()
        return int(q.value(0))

    def get_group_id_for_test(self, test_id: int) -> Optional[int]:
        q = QSqlQuery(self.db)
        q.prepare("SELECT group_id FROM test_group_members WHERE test_id = ?")
        q.bindValue(0, test_id)
        if q.exec() and q.next():
            return q.value(0)
        return None

    def add_test_to_group(self, test_id: int, group_id: int) -> bool:
        q = QSqlQuery(self.db)
        q.prepare("INSERT INTO test_group_members (group_id, test_id) VALUES (?, ?) "
                  "ON CONFLICT DO NOTHING")
        q.bindValue(0, group_id)
        q.bindValue(1, test_id)
        return q.exec()

    def remove_test_from_group(self, test_id: int) -> bool:
        q = QSqlQuery(self.db)
        q.prepare("DELETE FROM test_group_members WHERE test_id = ?")
        q.bindValue(0, test_id)
        return q.exec()

    def get_group_members(self, group_id: int) -> List[int]:
        q = QSqlQuery(self.db)
        q.prepare("SELECT test_id FROM test_group_members WHERE group_id = ?")
        q.bindValue(0, group_id)
        result = []
        if q.exec():
            while q.next():
                result.append(q.value(0))
        return result

    def get_tests_for_series_report(self, ids: List[int]) -> List[dict]:
        if not ids:
            return []
        result = []
        for tid in ids:
            row = self.get_test_by_id(tid)
            if not row:
                continue
            # Индексы из legacy-кортежа (см. _assemble_tuple)
            result.append({
                "id":                row[0],
                "test_number":       row[1],
                "dn":                row[2],
                "pn":                row[3],
                "test_type":         row[4],
                "resource":          row[5],
                "heat":              row[6],
                "temp":              row[7],
                "test_name":         row[8],
                "date_start":        row[9],
                "date_end":          row[10],
                "construction_text": row[13],
                "analysis_text":     row[20],
                "conclusion":        row[22],
                "status":            row[27],
                "cycles":            row[19],
                "last_modified":     row[23],
                "modified_by":       row[24],
            })
        return result

    def build_series_signers(self, prepared_fio: str, date_str: str) -> list:
        """Подписанты для отчётов серии/линейки: Подготовил (последний редактор
        серии) и Утвердил (утверждающий). Оба с датой date_str. Должность и
        факсимиле подтягиваются из users."""
        prep = self.get_user_signature(prepared_fio) or {}
        appr = self.get_approver() or {}
        return [
            {"role": "Подготовил",
             "fio": prep.get("fio") or (prepared_fio or ""),
             "position": prep.get("position") or "",
             "facsimile": prep.get("facsimile"),
             "date": date_str or ""},
            {"role": "Утвердил",
             "fio": appr.get("fio") or "",
             "position": appr.get("position") or "",
             "facsimile": appr.get("facsimile"),
             "date": date_str or ""},
        ]

    def merge_groups(self, group_id_from: int, group_id_to: int) -> bool:
        series_to = self.get_series_number(group_id_to)
        series_from = self.get_series_number(group_id_from)
        if not series_to and series_from:
            q = QSqlQuery(self.db)
            q.prepare("SELECT series_year, series_seq FROM test_groups WHERE id = ?")
            q.bindValue(0, group_id_from)
            if q.exec() and q.next():
                yr, sq = q.value(0), q.value(1)
                q2 = QSqlQuery(self.db)
                q2.prepare("UPDATE test_groups SET series_number = ?, series_year = ?, series_seq = ? WHERE id = ?")
                q2.bindValue(0, series_from)
                q2.bindValue(1, yr)
                q2.bindValue(2, sq)
                q2.bindValue(3, group_id_to)
                q2.exec()
        # Переносим и линейку: если удаляемая группа состоит в линейке, а группа-
        # приёмник — нет, наследуем family_id. Иначе объединённая серия «выпала бы»
        # из линейки, т.к. family_id жил на удаляемой группе (group_id_from).
        family_to = self.get_family_id_for_group(group_id_to)
        family_from = self.get_family_id_for_group(group_id_from)
        if family_to is None and family_from is not None:
            self.set_group_family(group_id_to, family_from)
        q = QSqlQuery(self.db)
        q.prepare("UPDATE test_group_members SET group_id = ? WHERE group_id = ?")
        q.bindValue(0, group_id_to)
        q.bindValue(1, group_id_from)
        if not q.exec():
            return False
        q.prepare("DELETE FROM test_groups WHERE id = ?")
        q.bindValue(0, group_id_from)
        return q.exec()

    def delete_group(self, group_id: int) -> bool:
        q = QSqlQuery(self.db)
        q.prepare("DELETE FROM test_groups WHERE id = ?")
        q.bindValue(0, group_id)
        return q.exec()

    def __del__(self):
        try:
            self.db.close()
        except Exception:
            pass
