"""Derive plan-level facts from the GenRank.com snapshot.

Everything numeric shown on the site comes straight from the snapshot
(GenRank.com API v2 responses). The only derived values are:
- a rank-1 streak counted from the weekly history points,
- the share of AI surfaces that mentioned the leader (count of cells > 0),
- the score gap between rank 1 and rank 2,
- the "결정 판정" (decision verdict), a transparent rule over those facts,
- question-level mention counts (sum of the API's cells_4w mentions).
No score is re-weighted and no GenRank.com score is altered.
"""
from __future__ import annotations

import datetime as dt
from urllib.parse import quote

SOURCE_TYPES = {
    "portal": "포털·블로그",
    "social": "소셜·영상",
    "community": "커뮤니티",
    "directory": "디렉터리·예약",
    "shopping": "쇼핑",
    "media": "언론·매체",
    "reference": "백과·참고",
    "public": "공공",
    "other": "기타",
}

VERDICTS = {
    "go": {
        "code": "go",
        "short": "확정",
        "label": "지금 정해도 돼요",
        "meaning": "1위가 3주 이상 자리를 지키고, 상위 3개가 지난주와 같고, 6개 AI 서비스 중 4곳 이상이 언급했습니다.",
        "next_step": "후보를 1순위로 좁히고, 아래 ‘할 일’부터 하세요.",
    },
    "compare": {
        "code": "compare",
        "short": "비교",
        "label": "후보 2개로 좁혀 두세요",
        "meaning": "1위는 굳건하지만 상위 3위 안에 새 얼굴이 들어오거나 언급한 AI 서비스가 적어, 2순위와 함께 적어 두는 편이 안전합니다.",
        "next_step": "1·2순위를 메모하고 가격·배송·후기를 한 번만 비교하세요.",
    },
    "wait": {
        "code": "wait",
        "short": "보류",
        "label": "한 에디션 더 보고 정하세요",
        "meaning": "이번 주에 1위가 바뀌었거나 1·2위 점수 차가 3% 안쪽, 또는 언급한 AI 서비스가 3곳 이하입니다.",
        "next_step": "급하면 1·2순위를 같이 적어 두고, 시간이 되면 다음 에디션(일요일) 뒤에 다시 확인하세요.",
    },
}


# --------------------------------------------------------------------------- urls
def week_number(week_start: str) -> int:
    """GenRank.com edition week number (2026-12-20 -> 52, 2025-12-28 -> 1)."""
    d = dt.date.fromisoformat(week_start)
    jan1 = dt.date(d.year, 1, 1)
    start = jan1 - dt.timedelta(days=(jan1.weekday() + 1) % 7)  # Sunday on or before Jan 1
    return (d - start).days // 7 + 1


def url_category(key: str) -> str:
    return f"https://www.genrank.com/ko-kr/c/{key}"


def url_edition(key: str, week_code: str) -> str:
    return f"https://www.genrank.com/ko-kr/w/{week_code}/c/{key}"


def url_entity(slug: str) -> str:
    return f"https://www.genrank.com/ko-kr/e/{quote(slug or '', safe='')}"


def url_question(slug: str) -> str:
    return f"https://www.genrank.com/ko-kr/q/{slug}"


def url_methodology() -> str:
    return "https://www.genrank.com/methodology"


# ------------------------------------------------------------------- compute cat
def compute_category(cat: dict, week_start: str, prev_week: str | None) -> dict:
    rk = cat.get("rankings", {}).get("rankings", [])
    hist = cat.get("history", {})
    matrix = cat.get("matrix", {})
    citations = cat.get("citations", {})
    weeks = hist.get("weeks", [])
    entities = hist.get("entities", [])
    points = hist.get("points", {})

    if not rk:
        return {"ok": False}

    leader = rk[0]
    second = rk[1] if len(rk) > 1 else None

    # rank-1 streak of the current leader (consecutive kept editions, newest first)
    leader_pts = {p["week_start"]: p["rank"] for p in points.get(leader["id"], [])}
    streak = 0
    for w in reversed(weeks):
        if leader_pts.get(w) == 1:
            streak += 1
        else:
            break

    # who was #1 the previous week (from history points)
    prev_leader_name = None
    for e in entities:
        for p in points.get(e["id"], []):
            if p["week_start"] == prev_week and p["rank"] == 1:
                prev_leader_name = e["name"]
    # fall back: leader.previous_rank tells us whether it was #1
    if prev_leader_name is None and leader.get("previous_rank") != 1:
        prev_leader_name = "다른 브랜드"

    top3 = rk[:3]
    retained = sum(1 for r in top3 if r.get("previous_rank") is not None and r["previous_rank"] <= 3)
    newcomers = [r for r in top3 if r.get("previous_rank") is None or r["previous_rank"] > 3]

    # matrix rows (4-week mentions per surface)
    m_rows = {r["id"]: r for r in matrix.get("rows", [])}
    surfaces = matrix.get("surfaces", [])
    n_surfaces = len(surfaces) or 6
    leader_row = m_rows.get(leader["id"])
    coverage = None
    if leader_row:
        coverage = sum(1 for c in leader_row.get("cells", []) if (c.get("mentions") or 0) > 0)
    mentions_total = leader_row.get("total") if leader_row else None

    gap = None
    if second and leader.get("score"):
        gap = (leader["score"] - second["score"]) / leader["score"]

    changed_this_week = leader.get("previous_rank") != 1

    # ---------------------------------------------------------------- verdict
    # Decide first from the four signals, then write the reasons in plain Korean.
    if changed_this_week:
        code = "wait"
    elif gap is not None and gap < 0.03:
        code = "wait"
    elif streak < 2:
        code = "wait"
    elif coverage is not None and coverage <= 3:
        code = "wait"
    elif streak >= 3 and retained == 3 and (coverage is None or coverage >= 4):
        code = "go"
    else:
        code = "compare"

    reasons: list[dict] = []
    if changed_this_week:
        reasons.append({"kind": "warn", "text": f"이번 주 1위가 바뀌었어요 — 지난주 {prev_leader_name} → 이번 주 {leader['name']}"})
        if gap is not None:
            reasons.append({"kind": "info", "text": f"1위와 2위({second['name']}) 점수 차 {gap * 100:.1f}%"})
    elif gap is not None and gap < 0.03:
        reasons.append({"kind": "warn", "text": f"1위와 2위({second['name']}) 점수 차가 {gap * 100:.1f}% — 사실상 동점"})
    elif streak < 2:
        reasons.append({"kind": "warn", "text": f"{leader['name']}가 1위에 오른 지 {streak}주째 — 아직 자리를 굳히지 않았어요"})
    elif coverage is not None and coverage <= 3:
        reasons.append({"kind": "warn", "text": f"최근 4주 동안 {n_surfaces}개 AI 서비스 중 {coverage}곳만 {leader['name']}를 언급했어요"})

    if code == "go":
        reasons.append({"kind": "good", "text": f"{leader['name']}, {streak}주 연속 1위 · 상위 3개가 지난주와 같은 자리 · {n_surfaces}곳 중 {coverage if coverage is not None else '-'}곳이 언급"})
        if gap is not None:
            reasons.append({"kind": "info", "text": f"1·2위 점수 차 {gap * 100:.1f}% ({leader['name']} {leader['score']:.1f} vs {second['name']} {second['score']:.1f})"})
    elif code == "compare":
        if retained < 3 and newcomers:
            names = ", ".join(r["name"] for r in newcomers[:2])
            reasons.append({"kind": "mid", "text": f"1위 {leader['name']} — {streak}주 연속이지만, 상위 3위에 {names} 새로 진입"})
        elif streak < 3:
            reasons.append({"kind": "mid", "text": f"이번 주 1위 {leader['name']} — 1위에 오른 지 {streak}주째, 3주를 채우지 않았어요"})
        elif coverage is not None and coverage < 4:
            reasons.append({"kind": "mid", "text": f"1위 브랜드를 언급한 AI 서비스 {coverage}곳 — 4곳 이상이 안 됐어요"})
        else:
            reasons.append({"kind": "mid", "text": f"{leader['name']}, {streak}주 연속 1위 · 상위 3개 중 {retained}개가 지난주와 같은 자리"})
        reasons.append({"kind": "info", "text": f"상위 3개 중 지난주와 같은 자리 {retained}개 · 최근 4주 언급한 AI 서비스 {coverage if coverage is not None else '-'}/{n_surfaces}곳"})
        if gap is not None:
            reasons.append({"kind": "info", "text": f"1·2위 점수 차 {gap * 100:.1f}% ({leader['name']} {leader['score']:.1f} vs {second['name']} {second['score']:.1f})"})
    else:  # wait
        if not changed_this_week:
            reasons.append({"kind": "info", "text": f"{leader['name']}, {streak}주 연속 1위 · 상위 3개 중 {retained}개가 지난주와 같은 자리"})
        if coverage is not None:
            reasons.append({"kind": "good" if coverage >= 4 else "mid", "text": f"최근 4주 동안 {n_surfaces}개 AI 서비스 중 {coverage}곳이 {leader['name']}를 언급"})
        if gap is not None and not (changed_this_week or gap < 0.03):
            reasons.append({"kind": "info", "text": f"1·2위 점수 차 {gap * 100:.1f}%"})

    if mentions_total and leader_row:
        reasons.append({"kind": "info", "text": f"이 카테고리 4주 답변 {mentions_total.get('trials'):,}개 중 {mentions_total.get('mentions'):,}개에서 1위 브랜드 언급"})

    # ------------------------------------------------------------- chart series
    chart_entities = []
    for e in entities[:4]:
        pts = {p["week_start"]: p["rank"] for p in points.get(e["id"], [])}
        chart_entities.append(
            {
                "id": e["id"],
                "name": e["name"],
                "slug": e["slug"],
                "current_rank": e["current_rank"],
                "ranks": [pts.get(w) for w in weeks],
            }
        )

    # citation types (folded to shares)
    types = citations.get("types", [])
    total_types = sum(t["responses"] for t in types) or 0
    type_rows = [
        {
            "type": t["type"],
            "label": SOURCE_TYPES.get(t["type"], t["type"]),
            "responses": t["responses"],
            "share": (t["responses"] / total_types) if total_types else 0,
        }
        for t in types[:4]
    ]

    return {
        "ok": True,
        "leader": leader,
        "second": second,
        "top3": top3,
        "rankings": rk,
        "streak": streak,
        "retained": retained,
        "newcomers": newcomers,
        "coverage": coverage,
        "n_surfaces": n_surfaces,
        "mentions_total": mentions_total,
        "gap": gap,
        "changed_this_week": changed_this_week,
        "prev_leader_name": prev_leader_name,
        "verdict": VERDICTS[code],
        "verdict_code": code,
        "reasons": reasons,
        "weeks": weeks,
        "chart_entities": chart_entities,
        "matrix_rows": [m_rows[r["id"]] for r in top3 if r["id"] in m_rows],
        "surfaces": surfaces,
        "matrix_window": matrix.get("window"),
        "citation_domains": citations.get("domains", [])[:6],
        "citation_types": type_rows,
        "citation_week": citations.get("week_start"),
        "history_weeks": len(weeks),
        "rankings_total": cat.get("rankings_total"),
        "consensus": compute_consensus(matrix, leader["id"], n_surfaces),
        "volatility": compute_volatility(hist, rk, changed_this_week),
        "sources": compute_source_concentration(citations),
    }


# ------------------------------------------------------- three unique signals
# Everything below is derived ONLY from the GenRank.com API v2 responses already
# stored in snapshot.json (matrix / history / citations). No score is re-weighted.

def compute_consensus(matrix: dict, leader_id: str, n_surfaces: int | None = None) -> dict:
    """① 6 AI services' agreement: how many of the 6 surfaces rank the same brand #1.

    For each surface we look at the `matrix` cells (4-week mention counts) and say
    the surface "agrees" when the brand it mentioned most often is the category's
    official #1. Ties are broken by the matrix rank order (rows are ranked).
    """
    surfaces = matrix.get("surfaces", [])
    rows = matrix.get("rows", [])
    model_ids = [s["model_id"] for s in surfaces]
    total = len(model_ids) or n_surfaces or 6
    picks: list[dict] = []
    for s in surfaces:
        mid = s["model_id"]
        best = None
        for r in rows:
            for c in r.get("cells", []):
                if c["model_id"] == mid:
                    m = c.get("mentions") or 0
                    if best is None or m > best[1]:
                        best = (r["id"], m, r["name"], r.get("slug") or "")
        if best and best[1] > 0:
            picks.append({"model": s["name"], "entity_id": best[0], "entity": best[2], "slug": best[3], "mentions": best[1]})
    agree = [p for p in picks if p["entity_id"] == leader_id]
    dissent = sorted(
        [{"model": p["model"], "entity": p["entity"], "slug": p.get("slug", ""), "mentions": p["mentions"]} for p in picks if p["entity_id"] != leader_id],
        key=lambda x: (-x["mentions"], x["model"]),
    )
    n_agree = len(agree)
    return {
        "agree": n_agree,
        "total": total,
        "pct": round(n_agree / total * 100) if total else None,
        "unanimous": n_agree == total,
        "warning": n_agree <= 3,
        "dissent": dissent[:6],
        "answered": len(picks),
    }


def compute_volatility(history: dict, rankings: list[dict], changed_this_week: bool) -> dict:
    """② Last-10-week volatility and surge/drop signal from `history` points."""
    weeks = history.get("weeks", [])
    ents = history.get("entities", [])
    points = history.get("points", {})
    rl = {e["id"]: {p["week_start"]: p["rank"] for p in points.get(e["id"], [])} for e in ents}
    names = {e["id"]: e["name"] for e in ents}
    ids = [e["id"] for e in ents]

    def leader_of(w):
        for eid in ids:
            if rl[eid].get(w) == 1:
                return eid
        return None

    def top3_of(w):
        return {eid for eid in ids if rl[eid].get(w) is not None and rl[eid].get(w) <= 3}

    leaders = [leader_of(w) for w in weeks]
    transitions = list(range(1, len(weeks)))
    leader_changes = sum(1 for i in transitions if leaders[i] != leaders[i - 1])
    distinct_leaders = len({l for l in leaders if l})
    top3_entries = sum(len(top3_of(weeks[i]) - top3_of(weeks[i - 1])) for i in transitions)
    changed_weeks = [weeks[i] for i in transitions if leaders[i] != leaders[i - 1]]

    # 4-week momentum of the current top-3 (rank 11 = "10위권 밖")
    n = len(weeks)
    lookback = 4
    base_w = weeks[n - 1 - lookback] if n > lookback else weeks[0]
    now_w = weeks[-1] if weeks else None
    movers = []
    for r in rankings[:3]:
        eid = r["id"]
        r4 = rl.get(eid, {}).get(base_w)
        rnow = rl.get(eid, {}).get(now_w)
        if rnow is None:
            rnow = r["rank"]
        r4_eff = r4 if (r4 is not None and r4 <= 10) else 11
        movers.append(
            {
                "id": eid,
                "name": r["name"],
                "slug": r.get("slug", ""),
                "rank_before": r4,
                "rank_now": rnow,
                "delta": r4_eff - rnow,  # positive = climbed
            }
        )
    riser = max(movers, key=lambda m: m["delta"]) if movers else None
    faller = min(movers, key=lambda m: m["delta"]) if movers else None
    surge = riser if riser and riser["delta"] >= 3 else None
    drop = faller if faller and faller["delta"] <= -3 else None

    if changed_this_week:
        level, level_label = "high", "흔들림"
        signal = "이번 주 1위 교체 — 한 에디션 더 지켜보세요"
    elif surge:
        level, level_label = "mid", "보통"
        signal = f"{surge['name']} 4주 새 급상승 (+{surge['delta']}칸) — 새 강자 등장"
    elif drop:
        level, level_label = "mid", "보통"
        signal = f"{drop['name']} 4주 새 하락 ({drop['delta']}칸)"
    elif leader_changes == 0 and top3_entries <= 4:
        level, level_label = "low", "안정"
        signal = f"{n}주 동안 1위 교체 0회 — 자리가 굳어 있음"
    elif leader_changes >= 3 or top3_entries >= 7:
        level, level_label = "high", "흔들림"
        signal = f"{n}주 동안 1위 교체 {leader_changes}회 · 3위권 새 진입 {top3_entries}회"
    else:
        level, level_label = "mid", "보통"
        signal = f"{n}주 동안 1위 교체 {leader_changes}회 · 3위권 새 진입 {top3_entries}회"

    return {
        "weeks": n,
        "leader_changes": leader_changes,
        "changed_weeks": changed_weeks[-4:],
        "distinct_leaders": distinct_leaders,
        "top3_entries": top3_entries,
        "surge": surge,
        "drop": drop,
        "movers": movers,
        "level": level,
        "level_label": level_label,
        "signal": signal,
        "base_week": base_w,
    }


def compute_source_concentration(citations: dict) -> dict:
    """③ How concentrated the cited sources are, from `citations` domains/types."""
    domains = citations.get("domains", [])
    types = citations.get("types", [])
    total = sum(t.get("responses", 0) for t in types)
    if not total:
        total = sum(d.get("responses", 0) for d in domains)
    top = domains[0] if domains else None
    top_share = (top["responses"] / total) if (top and total) else None
    top3 = domains[:3]
    top3_share = (sum(d["responses"] for d in top3) / total) if (top3 and total) else None
    return {
        "total_responses": total,
        "top_domain": top["domain"] if top else None,
        "top_type": top.get("type") if top else None,
        "top_responses": top["responses"] if top else None,
        "top_share": top_share,
        "top3_share": top3_share,
        "top3": [{"domain": d["domain"], "responses": d["responses"], "share": d["responses"] / total if total else 0} for d in top3],
        "domains_counted": len(domains),
    }


# ------------------------------------------------------------------ question pick
def question_pick(q: dict | None) -> dict | None:
    if not q or not q.get("top"):
        return None
    top = q["top"][0]
    trials = q.get("total_trials") or 0
    return {
        "name": top["name"],
        "slug": top.get("slug") or "",
        "mentions": top["mentions"],
        "models_mentioned": top["models_mentioned"],
        "mean_rank": top.get("mean_rank"),
        "trials": trials,
        "low_sample": trials < 12,
        "text": q.get("text"),
        "slug_q": q.get("slug"),
    }


# -------------------------------------------------------------------- plan build
def bucket_index(scenario: dict, offset: int) -> int:
    for i, b in enumerate(scenario["bucket_labels"]):
        if offset <= b["max"]:
            return i
    return len(scenario["bucket_labels"]) - 1


def item_variants_ok(item: dict, variants: dict) -> bool:
    v = item.get("variants") or {}
    for k, allowed in v.items():
        if k in variants and variants[k] not in allowed:
            return False
    return True


def item_main_question(item: dict, variants: dict) -> str:
    mq = item["main_q"]
    if isinstance(mq, dict):
        for k, v in variants.items():
            if v in mq:
                return mq[v]
        return next(iter(mq.values()))
    return mq


def build_plan(scenario: dict, items_lookup: dict, event_date: dt.date, variants: dict, today: dt.date, week_label: str, week_code: str) -> dict:
    """Build the D-day plan for one scenario/date/variant choice (server side pre-render)."""
    rows = []
    for item in scenario["items"]:
        if not item_variants_ok(item, variants):
            continue
        info = items_lookup.get(item["id"])
        if not info:
            continue
        offset = item["offset"]
        target = event_date + dt.timedelta(days=offset)
        d_day = offset  # negative = before the day
        row = {
            "item": item,
            "info": info,
            "offset": offset,
            "target": target,
            "d_day": d_day,
            "is_late": target < today,
            "bucket": bucket_index(scenario, offset),
        }
        rows.append(row)
    rows.sort(key=lambda r: (r["target"], r["item"]["id"]))

    buckets = []
    for i, b in enumerate(scenario["bucket_labels"]):
        items = [r for r in rows if r["bucket"] == i]
        if not items:
            continue
        buckets.append(
            {
                "index": i,
                "label": b["label"],
                "note": b["note"],
                "from": min(r["target"] for r in items),
                "to": max(r["target"] for r in items),
                "rows": items,
            }
        )
    counts = {"go": 0, "compare": 0, "wait": 0}
    for r in rows:
        counts[r["info"]["verdict_code"]] += 1
    return {
        "scenario": scenario,
        "event_date": event_date,
        "today": today,
        "variants": variants,
        "days_left": (event_date - today).days,
        "rows": rows,
        "buckets": buckets,
        "counts": counts,
        "week_label": week_label,
        "week_code": week_code,
    }


def dday_text(offset: int) -> str:
    if offset == 0:
        return "D-day"
    if offset < 0:
        return f"D-{abs(offset)}"
    return f"D+{offset}"


# ------------------------------------------------------------ home summary
def summarize_signals(cat_computed: dict, cat_names: dict, cat_item: dict | None = None) -> dict:
    """Aggregate the three derived signals across all item categories (home page)."""
    from collections import defaultdict

    ok = [(k, cc) for k, cc in cat_computed.items() if cc.get("ok")]
    n = len(ok)
    cat_item = cat_item or {}

    def item_of(k):
        return cat_item.get(k)

    # ① consensus
    pcts = [cc["consensus"]["pct"] for _, cc in ok if cc["consensus"]["pct"] is not None]
    avg_pct = round(sum(pcts) / len(pcts)) if pcts else None
    unanimous = [k for k, cc in ok if cc["consensus"]["unanimous"]]
    warned = [(k, cc) for k, cc in ok if cc["consensus"]["warning"]]
    split = sorted(ok, key=lambda kv: (kv[1]["consensus"]["agree"], kv[1]["consensus"]["pct"] or 0))[:3]
    most_split = None
    if split:
        k, cc = split[0]
        dis = cc["consensus"]["dissent"]
        alt = None
        if dis:
            counts = {}
            for d in dis:
                counts[d["entity"]] = counts.get(d["entity"], 0) + 1
            alt_name, alt_n = sorted(counts.items(), key=lambda kv: -kv[1])[0]
            alt_slug = next((d.get("slug", "") for d in dis if d["entity"] == alt_name), "")
            alt = {"name": alt_name, "models": alt_n, "slug": alt_slug}
        most_split = {
            "key": k,
            "name": cat_names.get(k, k),
            "item_id": item_of(k),
            "agree": cc["consensus"]["agree"],
            "total": cc["consensus"]["total"],
            "leader": cc["leader"]["name"],
            "leader_slug": cc["leader"].get("slug", ""),
            "alt": alt,
        }

    # ② volatility
    low = [k for k, cc in ok if cc["volatility"]["level"] == "low"]
    high = [k for k, cc in ok if cc["volatility"]["level"] == "high"]
    changed_now = [(k, cc) for k, cc in ok if cc["changed_this_week"]]
    surges = []
    drops = []
    for k, cc in ok:
        v = cc["volatility"]
        if v.get("surge"):
            surges.append((v["surge"]["delta"], k, v["surge"]))
        if v.get("drop"):
            drops.append((v["drop"]["delta"], k, v["drop"]))
    surges.sort(key=lambda x: -x[0])
    drops.sort(key=lambda x: x[0])
    top_surge = None
    if surges:
        dlt, k, s = surges[0]
        top_surge = {"key": k, "cat": cat_names.get(k, k), "item_id": item_of(k), "name": s["name"], "slug": s.get("slug", ""), "delta": dlt, "before": s["rank_before"], "now": s["rank_now"]}
    top_drop = None
    if drops:
        dlt, k, s = drops[0]
        top_drop = {"key": k, "cat": cat_names.get(k, k), "item_id": item_of(k), "name": s["name"], "delta": dlt, "before": s["rank_before"], "now": s["rank_now"]}

    # ③ source concentration
    agg = defaultdict(int)
    agg_type = {}
    total_resp = 0
    for k, cc in ok:
        src = cc["sources"]
        total_resp += src.get("total_responses") or 0
        for d in cc.get("citation_domains", []):
            agg[d["domain"]] += d.get("responses") or 0
            agg_type[d["domain"]] = d.get("type")
    top_domains = sorted(agg.items(), key=lambda kv: -kv[1])[:5]
    top_domain = None
    if top_domains:
        dom, resp = top_domains[0]
        top_domain = {
            "domain": dom,
            "type": agg_type.get(dom),
            "responses": resp,
            "share": (resp / total_resp) if total_resp else None,
        }
    by_top3 = sorted(ok, key=lambda kv: -(kv[1]["sources"].get("top3_share") or 0))
    most_concentrated = None
    if by_top3:
        k, cc = by_top3[0]
        src = cc["sources"]
        most_concentrated = {
            "key": k,
            "name": cat_names.get(k, k),
            "item_id": item_of(k),
            "top_domain": src.get("top_domain"),
            "top_share": src.get("top_share"),
            "top3_share": src.get("top3_share"),
        }
    shares3 = [cc["sources"]["top3_share"] for _, cc in ok if cc["sources"].get("top3_share") is not None]
    avg_top3 = round(sum(shares3) / len(shares3) * 100) if shares3 else None

    return {
        "categories": n,
        "consensus": {
            "avg_pct": avg_pct,
            "unanimous_count": len(unanimous),
            "unanimous": [{"key": k, "name": cat_names.get(k, k), "item_id": item_of(k)} for k in unanimous],
            "warning_count": len(warned),
            "warning": [{"key": k, "name": cat_names.get(k, k), "item_id": item_of(k), "agree": cc["consensus"]["agree"]} for k, cc in warned],
            "most_split": most_split,
        },
        "volatility": {
            "stable_count": len(low),
            "high_count": len(high),
            "changed_now_count": len(changed_now),
            "changed_now": [{"key": k, "name": cat_names.get(k, k), "item_id": item_of(k), "prev_leader": cc.get("prev_leader_name") or "다른 브랜드", "leader": cc["leader"]["name"]} for k, cc in changed_now],
            "top_surge": top_surge,
            "top_drop": top_drop,
        },
        "sources": {
            "total_responses": total_resp,
            "top_domain": top_domain,
            "top_domains": top_domains[:5],
            "most_concentrated": most_concentrated,
            "avg_top3_pct": avg_top3,
        },
    }
