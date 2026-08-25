# ═══════════════════════════════════════════════════════════════════════════
# line_report_data.py
#
# Сбор данных для «Отчёта по линейке испытаний» — объединения серий.
#
# Переиспользует series_report_data.collect_series() для каждой серии линейки
# (в порядке прогрессии — год/номер серии, как get_family_members), добавляя к
# каждой её «характеристику» (test_groups.characteristic). Общий период линейки
# агрегируется как min(начало) … max(окончание) по всем сериям. «Итог линейки» —
# статус финального испытания ПОСЛЕДНЕЙ (по прогрессии) серии.
# ═══════════════════════════════════════════════════════════════════════════

from datetime import date

from series_report_data import collect_series, ORG_NAME


def _period_key(d: str):
    """'dd.mm.yyyy' → сортируемый ключ ('yyyy','mm','dd')."""
    return (d[6:10], d[3:5], d[0:2])


def collect_line(db, family_id: int) -> dict:
    """Единая точка входа: словарь данных «Отчёта по линейке» для
    line_report.generate_line_pdf(). Возвращает None, если линейка пуста."""
    group_ids = db.get_family_members(family_id)  # серии в порядке прогрессии
    if not group_ids:
        return None

    series_blocks = []
    all_from, all_to = [], []
    total_tests = 0
    dn = pn = ""
    last_s = None   # последняя непустая серия — для подписанта «Подготовил» линейки

    for gid in group_ids:
        s = collect_series(db, gid)
        if not s:
            continue
        last_s = s
        rows = s["rows"]
        # Итог серии = статус финального (последнего в прогрессии) испытания.
        last_status = rows[-1]["conclusion_status"] if rows else "—"
        series_blocks.append({
            "series_number": s["series_number"],
            "period": s["period"],
            "count": s["count"],
            "verdict_status": last_status,
            "characteristic": (db.get_series_characteristic(gid) or "").strip(),
            "rows": rows,
        })
        total_tests += s["count"]
        if not dn:
            dn = s["dn"]
        if not pn:
            pn = s["pn"]
        if s.get("period_from"):
            all_from.append(s["period_from"])
        if s.get("period_to"):
            all_to.append(s["period_to"])

    if not series_blocks:
        return None

    period_from = min(all_from, key=_period_key) if all_from else ""
    period_to = max(all_to, key=_period_key) if all_to else ""
    if period_from and period_to:
        line_period = f"{period_from} – {period_to}"
    elif period_from:
        line_period = f"{period_from} – …"
    else:
        line_period = "—"

    family_number = db.get_family_number(family_id) or "—"
    # Номер документа: «Л-26-001» → «ОЛ-26-001» (Отчёт по Линейке).
    doc_number = "ОЛ-" + family_number[2:] if family_number.startswith("Л-") else f"ОЛ-{family_number}"

    return {
        "org_name": ORG_NAME,
        "family_number": family_number,
        "family_name": (db.get_family_name(family_id) or "").strip(),
        "doc_number": doc_number,
        "date_made": date.today().strftime("%d.%m.%Y"),
        "dn": dn,
        "pn": pn,
        #   (неразрывный пробел) между DN.. и PN.. — чтобы «DN200 PN160» не рвался
        # на две строки в узкой ячейке.
        "product": f"Кран шаровой DN{dn} PN{pn}",
        "series_count": len(series_blocks),
        "test_count": total_tests,
        "period": line_period,
        # Итог линейки — статус последней (по прогрессии) серии.
        "verdict_status": series_blocks[-1]["verdict_status"],
        "series": series_blocks,
        # Подписанты линейки: «Подготовил» = последний редактор последней серии,
        # «Утвердил» = утверждающий; дата — дата изменения того же испытания.
        "signers": db.build_series_signers(
            (last_s or {}).get("prepared_by", ""), (last_s or {}).get("sign_date", "")),
        # logo_bytes добавляет вызывающая сторона (Qt) — байты :/logo.png.
        "logo_bytes": None,
    }
