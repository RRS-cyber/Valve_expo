-- ============================================================
--  Valve_expo — схема PostgreSQL (нормализованная), версия 1
--  Кодировка БД: UTF8
--  Применение:  psql -U valve_app -d valve_expo -f schema.sql
--  (или автоматически из database.py при первом старте)
--
--  Файл идемпотентный: сначала DROP ... CASCADE, затем CREATE,
--  поэтому его можно прогонять повторно для чистого пересоздания.
--  Всё завёрнуто в транзакцию (DDL в PostgreSQL транзакционный) —
--  при ошибке база останется в прежнем состоянии.
-- ============================================================

BEGIN;

-- ---------- ЧИСТКА (в порядке, не важном благодаря CASCADE) ----------
DROP TABLE IF EXISTS test_links          CASCADE;
DROP TABLE IF EXISTS test_locks          CASCADE;
DROP TABLE IF EXISTS test_group_members  CASCADE;
DROP TABLE IF EXISTS test_groups         CASCADE;
DROP TABLE IF EXISTS test_families        CASCADE;
DROP TABLE IF EXISTS test_media          CASCADE;
DROP TABLE IF EXISTS test_photos         CASCADE;
DROP TABLE IF EXISTS test_defects        CASCADE;
DROP TABLE IF EXISTS test_torque         CASCADE;
DROP TABLE IF EXISTS test_equipment      CASCADE;
DROP TABLE IF EXISTS test_seal_status    CASCADE;
DROP TABLE IF EXISTS test_cycles         CASCADE;
DROP TABLE IF EXISTS test_controls       CASCADE;
DROP TABLE IF EXISTS test_objects        CASCADE;
DROP TABLE IF EXISTS test_drive          CASCADE;
DROP TABLE IF EXISTS tests               CASCADE;
DROP TABLE IF EXISTS settings            CASCADE;
DROP TABLE IF EXISTS combobox_options    CASCADE;
DROP TABLE IF EXISTS equipment_catalog   CASCADE;
DROP TABLE IF EXISTS methodologies       CASCADE;
DROP TABLE IF EXISTS defect_catalog      CASCADE;
DROP TABLE IF EXISTS users               CASCADE;
DROP TABLE IF EXISTS schema_version      CASCADE;

-- ---------- ВЕРСИОНИРОВАНИЕ СХЕМЫ ----------
CREATE TABLE schema_version (
    version    INTEGER   NOT NULL,
    applied_at TIMESTAMP NOT NULL DEFAULT now()
);

-- ============================================================
--  СПРАВОЧНИКИ
-- ============================================================

CREATE TABLE users (
    id          SERIAL PRIMARY KEY,
    fio         TEXT NOT NULL UNIQUE,
    password    TEXT NOT NULL,                    -- bcrypt-хеш, не открытый пароль
    role        TEXT NOT NULL DEFAULT 'viewer'
                CHECK (role IN ('admin','user','viewer')),
    position    TEXT,                             -- должность (для подписантов в отчётах)
    can_approve BOOLEAN NOT NULL DEFAULT FALSE,   -- «может утверждать» (утверждающий)
    facsimile   BYTEA,                            -- факсимиле (подпись), PNG в БД
    active      BOOLEAN NOT NULL DEFAULT TRUE     -- FALSE = архивный (скрыт из выбора,
                                                  -- но данные сохраняются для старых отчётов)
);

CREATE TABLE defect_catalog (
    id       SERIAL PRIMARY KEY,
    node     TEXT NOT NULL,                       -- узел
    category TEXT NOT NULL,                       -- категория дефекта
    UNIQUE (node, category)
);

CREATE TABLE methodologies (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE equipment_catalog (
    id          SERIAL PRIMARY KEY,
    designation TEXT NOT NULL,                    -- обозначение
    name        TEXT NOT NULL,                    -- наименование
    code_1c     TEXT,                             -- код 1С
    location    TEXT,                             -- местоположение
    quantity    INTEGER NOT NULL DEFAULT 0        -- количество на складе
);

CREATE TABLE combobox_options (
    id            SERIAL PRIMARY KEY,
    combobox_name TEXT NOT NULL,                  -- какой выпадающий список
    value         TEXT NOT NULL,                  -- значение
    UNIQUE (combobox_name, value)
);

CREATE TABLE settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

-- ============================================================
--  ЯДРО: ИСПЫТАНИЯ
-- ============================================================

CREATE TABLE tests (
    id                  SERIAL PRIMARY KEY,
    test_number         TEXT,                     -- "25-001"
    dn                  INTEGER,                  -- было TEXT → число
    pn                  INTEGER,                  -- было TEXT → число
    test_type           TEXT,
    resource            BOOLEAN NOT NULL DEFAULT FALSE,   -- было 'Да'/'Нет'
    heat                BOOLEAN NOT NULL DEFAULT FALSE,   -- было 'Да'/'Нет'
    temp                INTEGER,                  -- температура нагрева, NULL если без нагрева
    test_name           TEXT,
    date_start          DATE,                     -- было TEXT ISO → DATE
    date_end            DATE,
    goal                TEXT,
    tasks               TEXT,
    construction_text   TEXT,
    analysis_text       TEXT,
    conclusion          TEXT,
    remarks             TEXT,                     -- замечания к проведению испытания (textEditRemarks)
    status              TEXT NOT NULL DEFAULT 'Запланировано',
    load_method         TEXT,
    medium              TEXT,
    methodology_id      INTEGER REFERENCES methodologies(id) ON DELETE SET NULL,
    issued_by           TEXT,                     -- кто выдал (свободный текст, не FK)
    conducted_by        TEXT,                     -- кто провёл (свободный текст, не FK)
    torque_test_enabled BOOLEAN NOT NULL DEFAULT FALSE,   -- чинит битый default '???'
    planned_resource    TEXT,                     -- плановый ресурс (текст — не всегда число)
    input_status        TEXT,                     -- итоговый статус входного контроля
    resource_status     TEXT,                     -- статус ресурсных испытаний
    failure_node        TEXT,                     -- узел отказа
    failure_cycle       TEXT,                     -- цикл отказа
    modified_by         TEXT,
    last_modified       TIMESTAMP,
    created_at          TIMESTAMP NOT NULL DEFAULT now()
);

-- Тип управления (1:1 с tests) — было control_json
CREATE TABLE test_drive (
    test_id     INTEGER PRIMARY KEY REFERENCES tests(id) ON DELETE CASCADE,
    type        TEXT,          -- Рукоятка / Редуктор / Электропривод / Пневмопривод
    model       TEXT,
    force_move  TEXT,          -- усилие страгивания
    force_break TEXT,          -- усилие срыва
    open_time   TEXT,          -- время открытия
    close_time  TEXT           -- время закрытия
);

-- ============================================================
--  ДОЧЕРНИЕ ТАБЛИЦЫ (1:N) — вместо JSON-блобов
-- ============================================================

-- Объекты испытания — было object_items (сетка 3 колонки)
CREATE TABLE test_objects (
    id          SERIAL PRIMARY KEY,
    test_id     INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    ordinal     INTEGER NOT NULL,          -- порядок строки
    name        TEXT,                      -- Наименование
    designation TEXT,                      -- Обозначение
    code_1c     TEXT                       -- Код 1С
);

-- Контроль (входной/промежуточный/выходной) — было *_control JSON.
-- Длинный формат: сетка 2 колонки × 5 строк, значения замеров.
CREATE TABLE test_controls (
    id      SERIAL PRIMARY KEY,
    test_id INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    stage   TEXT NOT NULL CHECK (stage IN ('input','intermediate','output')),
    row_no  INTEGER NOT NULL,
    col_no  INTEGER NOT NULL,
    value   TEXT,
    UNIQUE (test_id, stage, row_no, col_no)
);

-- Циклы — было cycles (левый/правый × прямой/реверс), 4 комбинации
CREATE TABLE test_cycles (
    id            SERIAL PRIMARY KEY,
    test_id       INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    side          TEXT NOT NULL CHECK (side IN ('left','right')),
    mode          TEXT NOT NULL CHECK (mode IN ('direct','reverse')),
    diff_pressure TEXT,          -- перепад давления
    cycles_count  TEXT,          -- количество циклов
    UNIQUE (test_id, side, mode)
);

-- Статусы герметичности — было cycles.seal_status.
-- 3 этапа × 2 цели (затвор / внешняя среда).
CREATE TABLE test_seal_status (
    id      SERIAL PRIMARY KEY,
    test_id INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    stage   TEXT NOT NULL CHECK (stage IN ('input','intermediate','output')),
    target  TEXT NOT NULL CHECK (target IN ('closure','external')),
    result  TEXT NOT NULL DEFAULT 'not_tested'
            CHECK (result IN ('passed','failed','not_tested')),
    UNIQUE (test_id, stage, target)
);

-- Оснастка испытания — было equipment_json (сетка 5 колонок).
-- quantity здесь TEXT: в ячейку могли вписать не только число.
CREATE TABLE test_equipment (
    id          SERIAL PRIMARY KEY,
    test_id     INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    ordinal     INTEGER NOT NULL,
    designation TEXT,          -- Обозначение
    name        TEXT,          -- Наименование
    code_1c     TEXT,          -- Код 1С
    location    TEXT,          -- Местоположение
    quantity    TEXT           -- Количество
);

-- Замер момента кручения — было torque_input/output_json.
-- kind='input' имеет diff_pressure; kind='output' — нет (NULL).
CREATE TABLE test_torque (
    id            SERIAL PRIMARY KEY,
    test_id       INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    kind          TEXT NOT NULL CHECK (kind IN ('input','output')),
    ordinal       INTEGER NOT NULL,
    medium_feed   TEXT,        -- Подача среды
    diff_pressure TEXT,        -- Перепад давления, МПа (только input)
    calc_torque   TEXT,        -- Расчётный момент кручения, Н·м
    actual_torque TEXT         -- Фактический момент кручения, Н·м
);

-- Дефекты — было defects (2 пары узел+категория)
CREATE TABLE test_defects (
    id       SERIAL PRIMARY KEY,
    test_id  INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    slot     INTEGER NOT NULL CHECK (slot IN (1,2)),
    node     TEXT,
    category TEXT,
    UNIQUE (test_id, slot)
);

-- Фото — было construction_photos / analysis_photos (пути через запятую)
CREATE TABLE test_photos (
    id      SERIAL PRIMARY KEY,
    test_id INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    kind    TEXT NOT NULL CHECK (kind IN ('construction','analysis')),
    path    TEXT NOT NULL,
    ordinal INTEGER NOT NULL DEFAULT 0
);

-- Рабочая среда по этапам — было comboBoxMedium{High,Low}_{input/intermediate/output}.
-- 3 этапа × 2 уровня (low = низкое давление, high = высокое) = до 6 строк на тест.
CREATE TABLE test_media (
    id      SERIAL PRIMARY KEY,
    test_id INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    stage   TEXT NOT NULL CHECK (stage IN ('input','intermediate','output')),
    level   TEXT NOT NULL CHECK (level IN ('low','high')),
    medium  TEXT,
    UNIQUE (test_id, stage, level)
);

-- ============================================================
--  ГРУППИРОВКА И СВЯЗИ
-- ============================================================

-- «Линейка» — объединение серий (test_groups). Номер вида «Л 2026-001».
-- name — необязательное человекочитаемое название (редактируется на карте линейки).
CREATE TABLE test_families (
    id            SERIAL PRIMARY KEY,
    family_number TEXT UNIQUE,
    family_year   INTEGER,
    family_seq    INTEGER,
    name          TEXT,
    created_at    TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE test_groups (
    id            SERIAL PRIMARY KEY,
    name          TEXT UNIQUE,
    series_number TEXT,
    series_year   INTEGER,
    series_seq    INTEGER,
    -- Серия входит максимум в одну линейку (NULL = без линейки)
    family_id     INTEGER REFERENCES test_families(id) ON DELETE SET NULL,
    -- Характеристика серии — свободный текст (зачем серия начата)
    characteristic TEXT,
    created_at    TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE test_group_members (
    group_id INTEGER NOT NULL REFERENCES test_groups(id) ON DELETE CASCADE,
    test_id  INTEGER NOT NULL REFERENCES tests(id)       ON DELETE CASCADE,
    PRIMARY KEY (group_id, test_id)
);

CREATE TABLE test_links (
    test_id1 INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    test_id2 INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    PRIMARY KEY (test_id1, test_id2)
);

-- ============================================================
--  ИНДЕКСЫ (фильтры/сортировки главной таблицы + FK дочерних)
-- ============================================================

CREATE INDEX idx_tests_status      ON tests(status);
CREATE INDEX idx_tests_test_number ON tests(test_number);
CREATE INDEX idx_tests_dn          ON tests(dn);
CREATE INDEX idx_tests_pn          ON tests(pn);
CREATE INDEX idx_tests_test_type   ON tests(test_type);
CREATE INDEX idx_tests_date_start  ON tests(date_start);

CREATE INDEX idx_objects_test   ON test_objects(test_id);
CREATE INDEX idx_controls_test  ON test_controls(test_id);
CREATE INDEX idx_cycles_test    ON test_cycles(test_id);
CREATE INDEX idx_seal_test      ON test_seal_status(test_id);
CREATE INDEX idx_equipment_test ON test_equipment(test_id);
CREATE INDEX idx_torque_test    ON test_torque(test_id);
CREATE INDEX idx_defects_test   ON test_defects(test_id);
CREATE INDEX idx_photos_test    ON test_photos(test_id);
CREATE INDEX idx_media_test     ON test_media(test_id);
CREATE INDEX idx_gm_test        ON test_group_members(test_id);
CREATE INDEX idx_groups_family  ON test_groups(family_id);

-- ---------- Блокировка одновременного редактирования испытания ----------
-- Одна строка = один занятый тест. heartbeat обновляется, пока окно открыто;
-- протухшие замки (старый heartbeat) считаются снятыми.
CREATE TABLE test_locks (
    test_id   INTEGER PRIMARY KEY REFERENCES tests(id) ON DELETE CASCADE,
    fio       TEXT NOT NULL,
    opened_at TIMESTAMP NOT NULL DEFAULT now(),
    heartbeat TIMESTAMP NOT NULL DEFAULT now()
);

-- ---------- Отметка версии схемы ----------
INSERT INTO schema_version (version) VALUES (4);

COMMIT;
