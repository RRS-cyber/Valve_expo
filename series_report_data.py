# ═══════════════════════════════════════════════════════════════════════════
# series_report_data.py
#
# Сбор данных для «Отчёта по серии испытаний» (хронология событий серии).
#
# В отличие от report_data.py (который читает ОДНО открытое окно DetailWindow),
# здесь данные берутся напрямую из БД по всей группе (test_group) — потому что
# в серию входит много испытаний, и открывать окно каждого не нужно.
#
# Направление связей в БД не хранится: test_links всегда пишет пару
# (min(id), max(id)). Поскольку id автоинкрементны, меньший id = более раннее
# испытание, поэтому пара (a, b) с a<b трактуется как «a повлекло b» — ровно
# так же, как это делает карта испытаний (_hlayout в test_map_window.py).
# ═══════════════════════════════════════════════════════════════════════════

import json


ORG_NAME = "Испытательный центр ООО «ИК Энерпред-Ярдос»"

# Направления нагружения (ключ в cycles → подпись как в шапке tableWidget_4
# окна детали испытания).
CYCLE_DIRECTIONS = [
    ("left_pipe",       "Прямой левый"),
    ("left_with_body",  "Реверс левый"),
    ("right_pipe",      "Прямой правый"),
    ("right_with_body", "Реверс правый"),
]

# Сырое состояние радиокнопки герметичности → человекочитаемый статус.
_SEAL_TEXT = {
    "passed": "пройден",
    "failed": "не пройден",
    "not_tested": "—",
}


def _fmt_date(iso: str) -> str:
    """'2026-01-10' → '10.01.2026'. Пустое/некорректное → ''."""
    iso = (iso or "").strip()
    if not iso or len(iso) < 10:
        return ""
    y, m, d = iso[:4], iso[5:7], iso[8:10]
    if not (y.isdigit() and m.isdigit() and d.isdigit()):
        return ""
    return f"{d}.{m}.{y}"


def _period(date_start: str, date_end: str) -> str:
    """Период вида '10.01.2026 - 15.01.2026'. Если конца нет — '10.01.2026 - …'."""
    ds = _fmt_date(date_start)
    de = _fmt_date(date_end)
    if not ds and not de:
        return "—"
    if ds and de:
        return f"{ds} - {de}"
    if ds:
        return f"{ds} - …"
    return de


def _parse_cycles(raw) -> dict:
    """cycles хранится как JSON-строка; безопасно превращаем в dict."""
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        obj = json.loads(raw)
        return obj if isinstance(obj, dict) else {}
    except (ValueError, TypeError):
        return {}


def _seal_stage_status(cycles: dict, suffix: str) -> str:
    """Итоговый статус одного этапа герметичности (худший из «затвор»/«внешняя
    среда»): любой failed → 'не пройден'; иначе любой passed → 'пройден';
    иначе '—'."""
    seal = (cycles.get("seal_status") or {}).get(suffix) or {}
    closure = seal.get("closure", "not_tested")
    external = seal.get("external", "not_tested")
    if "failed" in (closure, external):
        return _SEAL_TEXT["failed"]
    if "passed" in (closure, external):
        return _SEAL_TEXT["passed"]
    return _SEAL_TEXT["not_tested"]


def _resource_status(cycles: dict, test_status: str) -> str:
    """Статус ресурсного испытания — из сохранённого label'а resource_status
    (если пуст, откатываемся к общему статусу записи). Приводим к тому же виду,
    что и остальные контроли: «пройден» / «не пройден» / «не проводился».
    В UI labelResourceStatus хранит «Пройдено» / «Не пройдено» / «Не проводилось»."""
    raw = (cycles.get("resource_status") or "").strip() or (test_status or "").strip()
    low = raw.lower()
    if "не пройд" in low:
        return _SEAL_TEXT["failed"]      # «не пройден»
    if "пройд" in low:
        return _SEAL_TEXT["passed"]      # «пройден»
    return "не проводился"


def _params(test: dict, cycles: dict) -> list:
    """Список строк графы «Параметры испытания» (каждый параметр — отдельная
    строка): Ресурс / Кол-во циклов: N / Температура: +T °C."""
    lines = []
    if (test.get("resource") or "").strip() == "Да":
        lines.append("Ресурс")
    planned = (cycles.get("planned_resource") or "").strip()
    if planned:
        lines.append(f"Кол-во циклов: {planned}")
    if (test.get("heat") or "").strip() == "Да":
        temp = (test.get("temp") or "").strip()
        lines.append(f"Температура: +{temp} °C" if temp else "Температура: с нагревом")
    if not lines:
        lines.append(test.get("test_type") or "—")
    return lines


def _cycles_passed(cycles: dict) -> list:
    """Список (направление, кол-во) пройденных циклов при ресурсе — из
    строки «Количество циклов» таблицы Циклы (сохранена в cycles по ключам
    направлений)."""
    out = []
    for key, label in CYCLE_DIRECTIONS:
        val = str(cycles.get(key, "") or "").strip()
        out.append((label, val if val else "—"))
    return out


def _basis(test_id: int, parents: dict, num_by_id: dict) -> str:
    """Текст графы «Основание»: из каких испытаний вытекло данное. Корень
    серии (нет предшественников) → '— (корень серии)'."""
    pids = parents.get(test_id, [])
    if not pids:
        return "— (корень серии)"
    nums = ", ".join(f"№{num_by_id.get(p, '?')}" for p in sorted(pids))
    return f"← из {nums}"


def _order_and_levels(ids, links):
    """Раскладка серии по «этапам» (levels), как на карте (_hlayout):
    корни — испытания без предшественников, дальше BFS по цепочке.
    Возвращает (parents, level) — направление пары (a,b) с a<b: a → b."""
    idset = set(ids)
    children = {i: set() for i in ids}
    parents = {i: set() for i in ids}
    for a, b in links:
        if a in idset and b in idset:
            lo, hi = (a, b) if a < b else (b, a)
            children[lo].add(hi)
            parents[hi].add(lo)

    roots = [i for i in ids if not parents[i]] or list(ids)
    level = {r: 0 for r in roots}
    queue = list(roots)
    while queue:
        cur = queue.pop(0)
        for ch in children[cur]:
            if ch not in level:
                level[ch] = level[cur] + 1
                queue.append(ch)
    for i in ids:
        level.setdefault(i, 0)
    return {i: list(parents[i]) for i in ids}, level


def collect_series(db, group_id: int) -> dict:
    """Единая точка входа: собирает словарь данных «Отчёта по серии» для
    series_report.generate_series_pdf(). Возвращает None, если серия пуста."""
    member_ids = db.get_group_members(group_id)
    tests = {t["id"]: t for t in db.get_tests_for_series_report(member_ids)}
    if not tests:
        return None

    ids = [i for i in member_ids if i in tests]
    all_links = db.get_all_links()
    links = [(a, b) for a, b in all_links if a in tests and b in tests]

    parents, level = _order_and_levels(ids, links)
    num_by_id = {i: tests[i]["test_number"] for i in ids}

    # Порядок строк: по этапу (level), затем по дате начала, затем по id.
    ordered = sorted(ids, key=lambda i: (level[i], tests[i].get("date_start") or "", i))

    rows = []
    all_starts, all_ends = [], []
    failed_count = 0
    for stage_no, tid in enumerate(ordered, start=1):
        t = tests[tid]
        cycles = _parse_cycles(t.get("cycles"))
        if _fmt_date(t.get("date_start")):
            all_starts.append(_fmt_date(t.get("date_start")))
        if _fmt_date(t.get("date_end")):
            all_ends.append(_fmt_date(t.get("date_end")))
        if (t.get("status") or "") == "Не пройдено":
            failed_count += 1

        rows.append({
            "stage": stage_no,
            "number": t.get("test_number") or "—",
            "basis": _basis(tid, parents, num_by_id),
            "period": _period(t.get("date_start"), t.get("date_end")),
            "params": _params(t, cycles),
            "construction": (t.get("construction_text") or "").strip() or "—",
            "status": [
                ("Вх. контроль", _seal_stage_status(cycles, "input")),
                ("Промежуточный контроль", _seal_stage_status(cycles, "intermediate")),
                ("Контроль после испытания", _seal_stage_status(cycles, "output")),
                ("Ресурс", _resource_status(cycles, t.get("status"))),
            ],
            "cycles_passed": _cycles_passed(cycles),
            "analysis": (t.get("analysis_text") or "").strip() or "—",
            "conclusion_text": (t.get("conclusion") or "").strip() or "—",
            "conclusion_status": t.get("status") or "—",
        })

    # Изделие / шапка (DN/PN берём из первого испытания серии — типоразмер общий).
    first = tests[ordered[0]]
    dn = str(first.get("dn") or "").strip()
    pn = str(first.get("pn") or "").strip()

    # Период серии: от самой ранней даты начала до самой поздней даты окончания.

    def _key(d):
        return (d[6:10], d[3:5], d[0:2])  # dd.mm.yyyy → сортируемый ключ
    period_from = min(all_starts, key=_key) if all_starts else ""
    period_to = max(all_ends, key=_key) if all_ends else ""
    if period_from and period_to:
        series_period = f"{period_from} – {period_to}"
    elif period_from:
        series_period = f"{period_from} – …"
    else:
        series_period = "—"

    statuses = [tests[i].get("status") for i in ordered]
    in_progress = any(s in ("В работе", "Запланировано", "Приостановлено") for s in statuses)
    last_status = tests[ordered[-1]].get("status")
    if in_progress:
        verdict = f"В работе — идёт {len(ordered)}-я итерация"
    elif last_status == "Пройдено":
        verdict = "Изделие доведено — финальное испытание пройдено"
    elif last_status == "Не пройдено":
        verdict = "Требуется доработка — последнее испытание не пройдено"
    else:
        verdict = last_status or "—"

    # Подписант «Подготовил» = последний редактор серии (последнее по прогрессии
    # испытание), дата = его дата изменения. «Утвердил» — утверждающий (can_approve).
    last_test = tests[ordered[-1]]
    prepared_by = last_test.get("modified_by") or ""
    sign_date = _fmt_date((last_test.get("last_modified") or "")[:10])

    return {
        "org_name": ORG_NAME,
        "series_number": db.get_series_number(group_id) or "—",
        "characteristic": (db.get_series_characteristic(group_id) or "").strip(),
        "dn": dn,
        "pn": pn,
        "product": f"Кран шаровой DN{dn} PN{pn}",
        "count": len(ordered),
        "period": series_period,
        "period_from": period_from,   # 'dd.mm.yyyy' или '' — для агрегации периода линейки
        "period_to": period_to,       # 'dd.mm.yyyy' или ''
        "iterations": max(len(ordered) - 1, 0),
        "failed_count": failed_count,
        "verdict": verdict,
        "rows": rows,
        "prepared_by": prepared_by,   # для отчёта линейки (последняя серия)
        "sign_date": sign_date,
        "signers": db.build_series_signers(prepared_by, sign_date),
    }
