# ═══════════════════════════════════════════════════════════════════════════
# report_data.py
#
# Задача этого файла — ОДНА: взять открытое окно DetailWindow (все данные
# испытания уже загружены в его виджеты) и превратить их в простой словарь
# Python, понятный report.py. report.py про Qt ничего не знает и не должен —
# он получает готовые строки/списки/числа и просто рисует PDF.
#
# Если в detail_window.py добавится новое поле — его нужно дописать здесь,
# в DataCollector.collect_from_window(), а не в report.py.
# ═══════════════════════════════════════════════════════════════════════════

from PySide6.QtCore import Qt, QFile, QIODevice
from PySide6.QtWidgets import QTableWidgetItem


def _load_logo_bytes():
    """Логотип компании из встроенного ресурса (:/logo.png) байтами — для строгой
    шапки протокола. None, если ресурс недоступен (report.py тогда падает на диск)."""
    try:
        f = QFile(":/logo.png")
        if f.open(QIODevice.OpenModeFlag.ReadOnly):
            raw = bytes(f.readAll().data())
            f.close()
            return raw or None
    except Exception:
        pass
    return None


# Название испытательного центра — фиксированный текст шапки протокола.
# Не хранится в БД (это не данные испытания, а реквизиты бланка), поэтому
# просто константа. Если понадобится другое название — меняем в одном месте.
ORG_NAME = "Испытательный центр ООО «ИК Энерпред-Ярдос»"

# Порядок направлений нагружения одинаков во всех таблицах отчёта
# (герметичность, ресурс, момент кручения). Коды ЛП/ЛР/ПП/ПР — как в образце PDF.
DIRECTIONS = [
    ("left_pipe",       "ЛП", "Левый прямой"),
    ("left_with_body",  "ЛР", "Левый реверс"),
    ("right_pipe",      "ПП", "Правый прямой"),
    ("right_with_body", "ПР", "Правый реверс"),
]

# Человекочитаемый текст статуса герметичности по "сырому" значению радиокнопки
# (тем же трём словам, что уже используются в labelInputStatus и т.п.)
_SEAL_TEXT = {
    'passed': 'Пройдено',
    'failed': 'Не пройдено',
    'not_tested': 'Не проводилось',
}


def _text(widget) -> str:
    """Безопасно достаёт .text() у QLineEdit/QLabel — с проверкой на None."""
    return widget.text().strip() if widget else ""


def _plain(widget) -> str:
    """Безопасно достаёт .toPlainText() у QTextEdit."""
    return widget.toPlainText().strip() if widget else ""


def _combo(widget) -> str:
    """Безопасно достаёт .currentText() у QComboBox."""
    return widget.currentText().strip() if widget else ""


def _cell(table, row: int, col: int) -> str:
    """Текст ячейки таблицы, или '' если ячейки/таблицы не существует."""
    if not table or row >= table.rowCount() or col >= table.columnCount():
        return ""
    item = table.item(row, col)
    return item.text().strip() if item else ""


def _table_rows(table, col_count: int | None = None) -> list:
    """Дамп всей таблицы построчно в список списков строк."""
    if not table:
        return []
    cols = col_count if col_count is not None else table.columnCount()
    return [
        [_cell(table, r, c) for c in range(cols)]
        for r in range(table.rowCount())
    ]


def _photo_paths(list_widget) -> list:
    """Список абсолютных путей к файлам из QListWidget с миниатюрами фото."""
    if not list_widget:
        return []
    paths = []
    for i in range(list_widget.count()):
        path = list_widget.item(i).data(Qt.ItemDataRole.UserRole)
        if path:
            paths.append(path)
    return paths


def _captioned_photos(paths: list, prefix: str) -> list:
    """Превращает список путей в список (путь, подпись) для отчёта — просто
    "Фото конструкции 1", "Фото конструкции 2" и т.д., без уточнений в скобках."""
    result = []
    for idx, path in enumerate(paths, start=1):
        result.append((path, f"{prefix} {idx}"))
    return result


def _raw_seal_state(window, group: str, suffix: str) -> str:
    """Сырой статус одной группы радиокнопок (Closure/External) одного этапа
    (_input/_intermediate/_output): 'passed' | 'failed' | 'not_tested'.

    Дублирует логику MainWindow._get_seal_status() — вынести в общий модуль
    нельзя без циклического импорта (main.py уже импортирует detail_window,
    а report_data не должен зависеть от main.py), поэтому здесь она короткая
    самостоятельная копия.
    """
    failed = getattr(window, f'radioButton{group}Failed_{suffix}', None)
    passed = getattr(window, f'radioButton{group}Passed_{suffix}', None)
    if failed and failed.isChecked():
        return 'failed'
    if passed and passed.isChecked():
        return 'passed'
    return 'not_tested'


def _risp_label(raw: str) -> str:
    """Подпись давления замера над таблицей герметичности — берётся из строки 0
    таблицы КАК ЕСТЬ, без каких-либо добавлений. Пользователь сам вписывает туда
    готовую подпись целиком (например "Рисп = 0,6 МПа") — report.py раньше сам
    ещё приписывал "РИСП = " спереди, из-за чего в отчёте получалось задвоение
    ("РИСП = Рисп = 0,6 МПа")."""
    raw = (raw or "").strip()
    return raw if raw else "—"


def _collect_seal_stage(window, suffix: str, table) -> dict:
    """Собирает всё по одному этапу проверки герметичности (входной /
    промежуточный / выходной контроль): подписи давлений, среду сверху/снизу,
    строки по направлениям и раздельные статусы "затвор"/"внешняя среда"."""

    # Строка 0 таблицы — давления замера (низкое / высокое), см. _risp_label().
    pressure_low = _risp_label(_cell(table, 0, 0))
    pressure_high = _risp_label(_cell(table, 0, 1))

    rows = []
    has_data = bool(_cell(table, 0, 0)) or bool(_cell(table, 0, 1))
    for i, (_key, code, name) in enumerate(DIRECTIONS):
        table_row = i + 1  # строки 1..4 в таблице — направления, строка 0 — давления
        low_val = _cell(table, table_row, 0)
        high_val = _cell(table, table_row, 1)
        if low_val or high_val:
            has_data = True
        rows.append({
            "code": code,
            "name": name,
            "low": low_val or "—",
            "high": high_val or "—",
        })

    closure = _raw_seal_state(window, 'Closure', suffix)
    external = _raw_seal_state(window, 'External', suffix)
    if closure != 'not_tested' or external != 'not_tested':
        has_data = True

    medium_low = _combo(getattr(window, f'comboBoxMediumLow_{suffix}', None)) or "вода"
    medium_high = _combo(getattr(window, f'comboBoxMediumHigh_{suffix}', None)) or "вода"

    return {
        "has_data": has_data,
        "pressure_low": pressure_low,
        "pressure_high": pressure_high,
        "medium_low": medium_low,
        "medium_high": medium_high,
        "rows": rows,
        "closure_text": _SEAL_TEXT[closure],
        "external_text": _SEAL_TEXT[external],
    }


def _inherit_pressures(src: dict, dst: dict) -> None:
    """Если у этапа dst подпись давления пустая ("—"), но сам этап проводился
    (has_data), берём подпись из src (входного контроля) — давления замера у
    всех этапов одни и те же, дублировать их вручную незачем."""
    if not dst.get("has_data"):
        return
    for key in ("pressure_low", "pressure_high"):
        if (dst.get(key) or "—") in ("", "—"):
            dst[key] = src.get(key, "—")


def _collect_resource_test(window) -> dict:
    """Ресурсное испытание: строки "Перепад давления"/"Количество циклов" по
    4 направлениям (tableWidget_4) + итог/узел отказа/цикл отказа."""
    table = getattr(window, 'tableWidget_4', None)
    rows = []
    has_data = False
    for i, (_key, code, name) in enumerate(DIRECTIONS):
        diff_pressure = _cell(table, 0, i)
        cycle_count = _cell(table, 1, i)
        if diff_pressure or cycle_count:
            has_data = True
        rows.append({
            "code": code,
            "name": name,
            "diff_pressure": diff_pressure or "—",
            "cycles": cycle_count or "—",
        })

    # 5-й столбец — одновременное нагружение (ЛП + ПП), хранится в tableWidget_4 col=4
    both_diff = _cell(table, 0, 4)
    both_cyc = _cell(table, 1, 4)
    if both_diff or both_cyc:
        has_data = True
    rows.append({
        "code": "ЛП+ПП",
        "name": "Одновр. (ЛП+ПП)",
        "diff_pressure": both_diff or "—",
        "cycles": both_cyc or "—",
    })

    summary = _text(getattr(window, 'labelResourceStatus', None)) or "Не проводилось"
    if summary != "Не проводилось":
        has_data = True

    return {
        "has_data": has_data,
        "rows": rows,
        "summary": summary,
        "failure_node": _combo(getattr(window, 'comboBoxFailureNode', None)) or "—",
        "failure_cycle": _text(getattr(window, 'lineEditFailureCycle', None)) or "—",
    }


def _collect_functioning_test(window) -> dict:
    """Испытание на функционирование (момент кручения).

    В программе это ДВЕ отдельные, свободно редактируемые таблицы —
    tableWidgetTorqueInput (подача, перепад давления, расчётный момент,
    факт.момент ВХОДНОГО контроля) и tableWidgetTorqueOutput (подача,
    расчётный момент, факт.момент ПОСЛЕ испытания). Строки сопоставляются по
    названию "подача среды" (регистр/пробелы не важны), чтобы получить одну
    сводную таблицу, как в образце отчёта.
    """
    enabled = getattr(window, 'checkBoxTorqueTest', None)
    enabled = bool(enabled and enabled.isChecked())

    input_rows = _table_rows(getattr(window, 'tableWidgetTorqueInput', None), col_count=4)
    output_rows = _table_rows(getattr(window, 'tableWidgetTorqueOutput', None), col_count=3)

    # На случай, если у пользователя уже стоят фиксированные направления —
    # ключ сравнения нормализуем (убираем регистр/лишние пробелы).
    output_by_key = {
        (row[0] or "").strip().lower(): row for row in output_rows if row[0]
    }

    merged = []
    used_output_keys = set()
    for row in input_rows:
        feed, diff_pressure, calc_moment, actual_input = (row + ["", "", "", ""])[:4]
        key = feed.strip().lower()
        out_row = output_by_key.get(key)
        actual_output = ""
        if out_row:
            used_output_keys.add(key)
            # tableWidgetTorqueOutput: [подача, расчётный момент, факт.момент после]
            actual_output = out_row[2] if len(out_row) > 2 else ""
            # Если во входной таблице расчётный момент не указан — берём из выходной.
            if not calc_moment and len(out_row) > 1:
                calc_moment = out_row[1]
        if feed or diff_pressure or calc_moment or actual_input or actual_output:
            merged.append({
                "feed": feed or "—",
                "diff_pressure": diff_pressure or "—",
                "calc_moment": calc_moment or "—",
                "actual_input": actual_input or "—",
                "actual_output": actual_output or "—",
            })

    # Строки, которые есть только в "выходной" таблице (без пары во входной) —
    # не теряем их, добавляем отдельно с прочерками там, где данных нет.
    for row in output_rows:
        key = (row[0] or "").strip().lower()
        if not key or key in used_output_keys:
            continue
        feed = row[0]
        calc_moment = row[1] if len(row) > 1 else ""
        actual_output = row[2] if len(row) > 2 else ""
        merged.append({
            "feed": feed or "—",
            "diff_pressure": "—",
            "calc_moment": calc_moment or "—",
            "actual_input": "—",
            "actual_output": actual_output or "—",
        })

    return {
        "enabled": enabled,
        "rows": merged,
        # "Проводилось"/"Не проводилось" — без критерия пройдено/не пройдено:
        # для момента кручения в программе нет отдельных радиокнопок статуса.
        "status_text": "Проводилось" if (enabled and merged) else "Не проводилось",
    }


def _collect_control_type(window) -> dict:
    """Тип управления/привода (вкладка «Оснастка и др.»).

    Рукоятка — доп. параметры не нужны. Редуктор — важны усилие И время
    открытия/закрытия. Электро-/пневмопривод — только время открытия/закрытия
    (усилие не измеряется). Модель привода нужна ДВАЖДЫ: в карточках
    "Параметры и условия" на 1-й странице и в подписи под таблицей
    "Испытание на функционирование".
    """
    control_type = ""
    if getattr(window, 'radioGearbox', None) and window.radioGearbox.isChecked():
        control_type = "Редуктор"
    elif getattr(window, 'radioElectric', None) and window.radioElectric.isChecked():
        control_type = "Электропривод"
    elif getattr(window, 'radioPneumatic', None) and window.radioPneumatic.isChecked():
        control_type = "Пневмопривод"
    elif getattr(window, 'radioHandle', None) and window.radioHandle.isChecked():
        control_type = "Рукоятка"

    return {
        "type": control_type or "—",
        "model": _text(getattr(window, 'lineEditControlModel', None)),
        "force_move": _text(getattr(window, 'lineEditForceMove', None)),
        "force_break": _text(getattr(window, 'lineEditForceBreak', None)),
        "open_time": _text(getattr(window, 'lineEditOpenTime', None)),
        "close_time": _text(getattr(window, 'lineEditCloseTime', None)),
    }


def _collect_defects(window) -> list:
    """Две пары "узел дефекта / категория дефекта" — пустые пары пропускаем."""
    defects = []
    for i in (1, 2):
        node = _combo(getattr(window, f'comboBoxDefectNode_{i}', None))
        category = _combo(getattr(window, f'comboBoxDefectCategory_{i}', None))
        if node or category:
            defects.append({"node": node or "—", "category": category or "—"})
    return defects


def _collect_series_number(window) -> str:
    """Номер серии испытаний из карты испытаний (test_groups), если испытание
    входит в какую-либо группу. Если нет — просто "—" (как в образце)."""
    db = getattr(getattr(window, '_parent', None), 'db', None)
    test_id = getattr(window, 'test_id', None)
    if not db or not test_id:
        return "—"
    try:
        group_id = db.get_group_id_for_test(test_id)
        if not group_id:
            return "—"
        return db.get_series_number(group_id) or "—"
    except Exception:
        return "—"


def _build_signers(window, conducted_by, modified_by, date_end, date_modified) -> list:
    """Готовые подписанты протокола (роль/ФИО/должность/факсимиле/дата).
    Проводил → conducted_by @ date_end; Подготовил → modified_by @ date_modified;
    Утвердил → пользователь с can_approve @ date_modified. Должность и факсимиле
    подтягиваются из users по ФИО."""
    db = getattr(getattr(window, '_parent', None), 'db', None)

    def sig(role, fio, date):
        info = db.get_user_signature(fio) if (db and fio) else None
        info = info or {}
        return {
            "role": role,
            "fio": info.get("fio") or (fio or ""),
            "position": info.get("position") or "",
            "facsimile": info.get("facsimile"),
            "date": date or "",
        }

    signers = [
        sig("Испытание проводил", conducted_by, date_end),
        sig("Протокол подготовил", modified_by, date_modified),
    ]
    approver = (db.get_approver() if db else None) or {}
    signers.append({
        "role": "Утвердил",
        "fio": approver.get("fio") or "",
        "position": approver.get("position") or "",
        "facsimile": approver.get("facsimile"),
        "date": date_modified or "",
    })
    return signers


class DataCollector:
    """Единственная точка входа для сбора данных отчёта из окна DetailWindow."""

    @staticmethod
    def collect_from_window(window) -> dict:
        # === ШАПКА / ОСНОВНЫЕ ПАРАМЕТРЫ ===
        heat_on = bool(getattr(window, 'checkBoxHeat', None) and window.checkBoxHeat.isChecked())
        resource_on = bool(getattr(window, 'checkBoxResource', None) and window.checkBoxResource.isChecked())

        protocol_num = (
            window.label_num_exp.text().replace("Испытание № ", "")
            if hasattr(window, 'label_num_exp') else getattr(window, 'formatted_num', '')
        )

        header = {
            "org_name": ORG_NAME,
            "status": _combo(getattr(window, 'comboBoxStatus', None)) or "Запланировано",
            "test_name": _text(getattr(window, 'lineEditTestName', None)),
            "protocol_num": protocol_num or "—",
            "series_num": _collect_series_number(window),
            "date_start": window.dateEditStart.date().toString("dd.MM.yyyy") if getattr(window, 'dateEditStart', None) else "",
            "date_end": window.dateEditEnd.date().toString("dd.MM.yyyy") if getattr(window, 'dateEditEnd', None) else "",
            "dn": _text(getattr(window, 'lineEditDN', None)),
            "pn": _text(getattr(window, 'lineEditPN', None)),
            "test_type": _combo(getattr(window, 'comboBoxTestType', None)),
            "heat_label": f"+{window.spinBoxTemp.value()} °C" if heat_on else "Не проводился",
            "resource_label": (
                f"{_text(getattr(window, 'lineEditResource', None)) or '—'} циклов"
                if resource_on else "Не проводился"
            ),
        }

        # === ВЕРХНИЕ КАРТОЧКИ-СТАТУСЫ (готовые итоговые label'ы — уже учитывают
        # худший из "затвор"/"внешняя среда" для каждого этапа герметичности) ===
        functioning = _collect_functioning_test(window)
        status_cards = {
            "input": _text(getattr(window, 'labelInputStatus', None)) or "Не проводилось",
            "intermediate": _text(getattr(window, 'labelIntermediateStatus', None)) or "Не проводилось",
            "output": _text(getattr(window, 'labelOutputStatus', None)) or "Не проводилось",
            "resource": _text(getattr(window, 'labelResourceStatus', None)) or "Не проводилось",
            "functioning": functioning["status_text"],
        }

        # === ЦЕЛЬ ИСПЫТАНИЯ ===
        goal = _plain(getattr(window, 'textEditGoal', None))

        # === ПАРАМЕТРЫ И УСЛОВИЯ ===
        control_type = _collect_control_type(window)
        params = {
            "control_method": _combo(getattr(window, 'comboBoxLoadMethod', None)) or "—",
            "medium": _text(getattr(window, 'lineEditMedium', None)) or "—",
            "pressure": f"{header['pn']} атм" if header['pn'] else "—",
            "heat": header["heat_label"],
            "resource_cycles": header["resource_label"],
            "control_type": control_type,
            "methodology": _combo(getattr(window, 'comboBoxTestMethodology', None)) or "—",
            "test_type": header["test_type"] or "—",
            "tech_task": _plain(getattr(window, 'textEditTasks', None)),
        }

        # === ОБЪЕКТ ИСПЫТАНИЯ ===
        objects = [
            row for row in _table_rows(getattr(window, 'tableWidgetSpec', None), col_count=3)
            if any(cell.strip() for cell in row)
        ]

        # === КОНСТРУКТИВНЫЕ ОСОБЕННОСТИ ===
        construction_photos = _photo_paths(getattr(window, 'listWidgetPhotos', None))
        construction = {
            "text": _plain(getattr(window, 'textEditConstruction', None)),
            "photos": _captioned_photos(construction_photos, "Фото конструкции"),
        }

        # === ИСПЫТАНИЯ НА ГЕРМЕТИЧНОСТЬ (3 этапа) ===
        seal_tests = {
            "input": _collect_seal_stage(window, "input", getattr(window, 'tableWidget', None)),
            "intermediate": _collect_seal_stage(window, "intermediate", getattr(window, 'tableWidget_2', None)),
            "output": _collect_seal_stage(window, "output", getattr(window, 'tableWidget_3', None)),
        }
        # Давления замера у всех этапов одинаковы; если пользователь заполнил их
        # только на входном контроле, промежуточный/выходной наследуют подписи
        # давлений оттуда (иначе в шапке таблицы висит пустое "Рисп =").
        _inherit_pressures(seal_tests["input"], seal_tests["intermediate"])
        _inherit_pressures(seal_tests["input"], seal_tests["output"])

        # === РЕСУРСНОЕ ИСПЫТАНИЕ ===
        resource_test = _collect_resource_test(window)

        # === АНАЛИЗ / РАЗБОРКА И ДЕФЕКТАЦИЯ ===
        analysis_photos = _photo_paths(getattr(window, 'listWidgetPhotos_2', None))
        analysis = {
            "text": _plain(getattr(window, 'textEditAnalysis', None)),
            "defects": _collect_defects(window),
            "photos": _captioned_photos(analysis_photos, "Фото результата"),
        }

        # === ЗАКЛЮЧЕНИЕ ===
        conclusion = {
            "text": _plain(getattr(window, 'textEditConclusion', None)),
            "conducted_by": _combo(getattr(window, 'comboBoxConductedBy', None)),
            "issued_by": _combo(getattr(window, 'comboBoxIssuedBy', None)),
            # «Протокол подготовил» — тот, кто последним изменял документ.
            "modified_by": _text(getattr(window, 'lineEditModifiedBy', None)),
        }
        # Подписанты (роль/ФИО/должность/факсимиле/дата) — готовыми для отчёта.
        date_modified = (window.dateEditLastModified.date().toString("dd.MM.yyyy")
                         if getattr(window, 'dateEditLastModified', None) else "")
        conclusion["signers"] = _build_signers(
            window, conclusion["conducted_by"], conclusion["modified_by"],
            header["date_end"], date_modified)

        return {
            "logo_bytes": _load_logo_bytes(),
            "header": header,
            "status_cards": status_cards,
            "goal": goal,
            "params": params,
            "objects": objects,
            "construction": construction,
            "seal_tests": seal_tests,
            "resource_test": resource_test,
            "functioning": functioning,
            "analysis": analysis,
            "conclusion": conclusion,
        }
