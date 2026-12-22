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
def matrix_picks(matrix: dict, leader_row: dict | None = None) -> list[dict]:
    """For each AI surface (in matrix.surfaces order) return the brand it mentioned most.

    Reads only `matrix.rows[].cells[].mentions` from the GenRank.com API v2 response.
    Ties keep the matrix rank order (rows are already ranked), same rule as
    compute_consensus(). `leader_mentions` is how often the official #1 appeared on
    that same surface, so the two numbers can be shown side by side.
    """
    surfaces = matrix.get("surfaces", [])
    rows = matrix.get("rows", [])
    leader_cells = {}
    if leader_row:
        for c in leader_row.get("cells", []):
            leader_cells[c.get("model_id")] = c.get("mentions") or 0
    out: list[dict] = []
    for s in surfaces:
        mid = s["model_id"]
        best = None
        for r in rows:
            for c in r.get("cells", []):
                if c.get("model_id") == mid:
                    m = c.get("mentions") or 0
                    if best is None or m > best["mentions"]:
                        best = {
                            "model_id": mid,
                            "model": s["name"],
                            "entity_id": r["id"],
                            "entity": r["name"],
                            "slug": r.get("slug") or "",
                            "mentions": m,
                        }
        if best is None:
            best = {"model_id": mid, "model": s["name"], "entity_id": None, "entity": None, "slug": "", "mentions": 0}
        best["leader_mentions"] = leader_cells.get(mid, 0)
        out.append(best)
    return out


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

    # per-surface picks (who each AI mentioned most) + how the leader ranks by total mentions
    picks = matrix_picks(matrix, leader_row)
    leader_id_for_picks = leader["id"]
    for p in picks:
        p["is_leader"] = p.get("entity_id") == leader_id_for_picks
    mention_totals = sorted(
        [{"id": r["id"], "name": r["name"], "mentions": (r.get("total") or {}).get("mentions") or 0} for r in matrix.get("rows", [])],
        key=lambda x: -x["mentions"],
    )
    leader_mentions = (leader_row.get("total") or {}).get("mentions") if leader_row else None
    mention_rank = next((i + 1 for i, m in enumerate(mention_totals) if m["id"] == leader_id_for_picks), None)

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
    type_rows_all = [
        {
            "type": t["type"],
            "label": SOURCE_TYPES.get(t["type"], t["type"]),
            "responses": t["responses"],
            "share": (t["responses"] / total_types) if total_types else 0,
        }
        for t in types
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
        "citation_types_all": type_rows_all,
        "picks": picks,
        "leader_mentions": leader_mentions,
        "mention_rank": mention_rank,
        "mention_totals": mention_totals,
        "leader_id": leader_id_for_picks,
        "matrix_window_text": matrix.get("window"),
        "citation_week": citations.get("week_start"),
        "history_weeks": len(weeks),
        "leader_sequence": history_leader_sequence(hist),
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


# =========================================================== v5: NEWS FINDINGS
# Five fact-checked "news" findings computed ONLY from the GenRank.com API v2
# responses already stored in snapshot.json (rankings, history, matrix, citations).
# Every number in a headline is derived here at build time, so a new weekly
# edition produces new findings without editing copy by hand.

def history_leader_sequence(history: dict) -> list[dict]:
    """Who was #1 in each of the weekly editions kept in `history` (oldest first)."""
    weeks = history.get("weeks", [])
    ents = history.get("entities", [])
    pts = history.get("points", {})
    by_week: dict[str, str] = {}
    for e in ents:
        for pt in pts.get(e.get("id"), []):
            if pt.get("rank") == 1:
                by_week[pt["week_start"]] = e.get("name") or ""
    return [{"week_start": w, "week": w[5:].replace("-", "."), "leader": by_week.get(w)} for w in weeks]


def _pct(x: float | None, digits: int = 1) -> str:
    if x is None:
        return "—"
    return f"{x * 100:.{digits}f}%"


def _alts_from_picks(picks: list[dict]) -> list[dict]:
    counts: dict[str, dict] = {}
    for p in picks:
        if p.get("is_leader") or not p.get("entity"):
            continue
        a = counts.setdefault(p["entity"], {"name": p["entity"], "slug": p.get("slug") or "", "models": 0, "mentions": 0})
        a["models"] += 1
        a["mentions"] += p.get("mentions") or 0
    return sorted(counts.values(), key=lambda x: (-x["models"], -x["mentions"], x["name"]))


def _entity_hist_trail(cat: dict, entity_id: str | None, last_n: int = 6) -> list[dict]:
    """Rank trail of one brand across the weekly history points (oldest → newest)."""
    hist = cat.get("history", {})
    weeks = hist.get("weeks", [])
    pts = {p["week_start"]: p.get("rank") for p in hist.get("points", {}).get(entity_id or "", [])}
    trail = []
    for w in weeks[-last_n:]:
        trail.append({"week": w[5:].replace("-", "."), "week_start": w, "rank": pts.get(w)})
    return trail


def compute_findings(cat_computed: dict, cats: dict, cat_item: dict, meta: dict) -> dict:
    ok = [(k, cc) for k, cc in cat_computed.items() if cc.get("ok")]
    names = {k: (cats[k].get("name_ko") or k) for k in cats}
    item_of = lambda k: cat_item.get(k)  # noqa: E731
    findings: list[dict] = []

    # ---------------------------------------------------------------- 01 split
    k_split, cc_split = min(ok, key=lambda kv: (kv[1]["consensus"]["agree"], kv[1]["consensus"]["pct"] or 0))
    con = cc_split["consensus"]
    leader = cc_split["leader"]
    picks = cc_split.get("picks", [])
    alts = _alts_from_picks(picks)
    agree, total = con["agree"], con["total"]
    alt = alts[0] if alts else None
    if agree == 0:
        head = f"AI {total}곳 중 0곳이 '{leader['name']}'를 1위로 꼽았다"
        tag = "완전 분열 0/" + str(total)
    elif con["warning"]:
        head = f"AI {total}곳 중 {agree}곳만 '{leader['name']}'를 1위로 꼽았다"
        tag = f"이견 경고 {agree}/{total}"
    else:
        head = f"AI {total}곳 중 {agree}곳이 '{leader['name']}'를 1위로 꼽았다"
        tag = f"합의 {agree}/{total}"
    deck_bits = [f"'{names[k_split]}' 카테고리 GenRank 공식 1위는 '{leader['name']}'({leader['score']:.1f}점)."]
    if agree == 0:
        deck_bits.append(f"그런데 최근 4주 응답에서 {total}개 AI 서비스 모두 다른 브랜드를 더 많이 불렀다.")
    else:
        deck_bits.append(f"최근 4주 응답에서 {total}개 AI 서비스 중 {agree}곳만 '{leader['name']}'를 가장 많이 불렀다.")
    if alt:
        deck_bits.append(f"가장 많이 꼽힌 대안은 '{alt['name']}'({alt['models']}곳).")
    facts1 = []
    if cc_split.get("second"):
        facts1.append(f"공식 순위: 1위 '{leader['name']}' {leader['score']:.1f}점 · 2위 '{cc_split['second']['name']}' {cc_split['second']['score']:.1f}점 — 차 {_pct(cc_split.get('gap'))}")
    facts1.append(f"6개 AI 최다 언급 일치: {agree}/{total}" + (" — 단 한 곳도 같은 브랜드를 1위로 꼽지 않았다" if agree == 0 else ""))
    if cc_split.get("mention_rank") is not None and cc_split.get("leader_mentions") is not None:
        mr = cc_split["mention_rank"]
        facts1.append(
            f"최근 4주 언급 합계: '{leader['name']}' {cc_split['leader_mentions']}회 — 매트릭스 {len(cc_split.get('mention_totals', []))}개 브랜드 중 {mr}위"
            + (" (공식 1위인데 언급 총량은 상위 3개보다 적음)" if mr >= 2 else "")
        )
    if alts:
        facts1.append("대안 분포: " + " · ".join(f"{a['name']} {a['models']}곳" for a in alts[:4]))
    table1 = {
        "caption": f"누가 누구를 1위로 꼽았나 — 6개 AI 서비스 × 최다 언급 브랜드 (matrix, 최근 4주 창 {cc_split.get('matrix_window', {}).get('from_week', '')}~{cc_split.get('matrix_window', {}).get('to_week', '')})",
        "head": ["AI 서비스", "최다 언급 브랜드", "언급", f"'{leader['name']}' 언급"],
        "rows": [
            {
                "model": p["model"],
                "pick": p.get("entity") or "—",
                "pick_slug": p.get("slug") or "",
                "pick_url": url_entity(p.get("slug") or "") if p.get("entity") else "",
                "pick_mentions": p.get("mentions") or 0,
                "leader_mentions": p.get("leader_mentions") or 0,
                "same": bool(p.get("is_leader")),
            }
            for p in picks
        ],
    }
    findings.append(
        {
            "id": "split",
            "no": "01",
            "tag": tag,
            "tag_kind": "split" if agree == 0 else "warn",
            "metric_big": f"{agree}/{total}",
            "metric_label": "6개 AI 합의",
            "kicker": f"{names[k_split]} · 공식 1위 '{leader['name']}'",
            "headline": head,
            "deck": " ".join(deck_bits),
            "facts": facts1,
            "table": table1,
            "trail": None,
            "item_id": item_of(k_split),
            "cat_key": k_split,
            "cat_name": names[k_split],
            "cat_url": url_category(k_split),
            "entity_url": url_entity(leader.get("slug", "")),
            "entity_name": leader["name"],
            "alt_links": [{"name": a["name"], "url": url_entity(a["slug"])} for a in alts[:3]],
            "question_url": None,
            "source_note": "근거 필드: rankings.rankings[] · matrix.rows[].cells[].mentions · matrix.rows[].total.mentions",
        }
    )

    # ---------------------------------------------------------------- 02 surge
    surges = [(cc["volatility"]["surge"]["delta"], k, cc) for k, cc in ok if cc["volatility"].get("surge")]
    if surges:
        delta, k_surge, cc_s = max(surges, key=lambda x: x[0])
        s = cc_s["volatility"]["surge"]
        con_s = cc_s["consensus"]
        lead_s = cc_s["leader"]
        sec_s = cc_s["second"]
        alts_s = _alts_from_picks(cc_s.get("picks", []))
        gap_pts = (lead_s["score"] - sec_s["score"]) if sec_s else None
        gap_pct = _pct(cc_s.get("gap"))
        before_txt = f"{s['rank_before']}위" if (s.get("rank_before") and s["rank_before"] <= 20) else "10위권 밖"
        head2 = f"'{s['name']}' 4주 만에 {before_txt} → {s['rank_now']}위 (+{delta}계단)"
        if sec_s and lead_s and s["rank_now"] <= 2:
            head2 += f" — 1위와 {gap_pts:.2f}점 차, AI 합의는 {con_s['agree']}/{con_s['total']}"
        facts2 = []
        trail_s = _entity_hist_trail(cats[k_surge], s.get("id"), 6)
        trail_txt = " → ".join(f"{t['week']} " + (f"{t['rank']}위" if t["rank"] else "10위권 밖") for t in trail_s if t.get("week_start"))
        if trail_txt:
            facts2.append("주별 순위: " + trail_txt)
        if sec_s and lead_s:
            facts2.append(f"1위 '{lead_s['name']}' {lead_s['score']:.1f}점 vs {s['rank_now']}위 '{s['name']}' {sec_s['score']:.1f}점 — {gap_pts:.2f}점({gap_pct}) 차")
        facts2.append(f"1위 '{lead_s['name']}'를 최다 언급한 AI: {con_s['agree']}/{con_s['total']}" + (" — " + " · ".join(f"{a['name']} {a['models']}곳" for a in alts_s[:3]) if alts_s else ""))
        facts2.append(f"'{lead_s['name']}' 1위 연속 {cc_s['streak']}주 · 10주간 1위 교체 {cc_s['volatility']['leader_changes']}회")
        findings.append(
            {
                "id": "surge",
                "no": "02",
                "tag": f"4주 역전 +{delta}계단",
                "tag_kind": "surge",
                "metric_big": f"+{delta}",
                "metric_label": "4주 순위 상승",
                "kicker": f"{names[k_surge]} · {before_txt} → {s['rank_now']}위",
                "headline": head2,
                "deck": f"'{names[k_surge]}' 카테고리에서 '{s['name']}'가 4주 전 {before_txt}에서 이번 주 {s['rank_now']}위까지 올라왔다. 그런데 1위와 점수 차는 {gap_pts:.2f}점({gap_pct})뿐이고, 6개 AI 중 1위 '{lead_s['name']}'를 최다 언급한 곳은 {con_s['agree']}곳이다.",
                "facts": facts2,
                "table": None,
                "trail": trail_s,
                "item_id": item_of(k_surge),
                "cat_key": k_surge,
                "cat_name": names[k_surge],
                "cat_url": url_category(k_surge),
                "entity_url": url_entity(s.get("slug", "")),
                "entity_name": s["name"],
                "leader_url": url_entity(lead_s.get("slug", "")),
                "leader_name": lead_s["name"],
                "alt_links": [{"name": a["name"], "url": url_entity(a["slug"])} for a in alts_s[:3]],
                "source_note": "근거 필드: history.points[].rank · rankings.rankings[].score · matrix.rows[].cells[].mentions",
            }
        )

    # ------------------------------------------------------------ 03 flips now
    changed = [(k, cc) for k, cc in ok if cc.get("changed_this_week")]
    if changed:
        rows3 = []
        for k, cc in changed:
            lead = cc["leader"]
            seq = cc.get("leader_sequence", [])
            prev = None
            for i, w in enumerate(seq):
                if w["week_start"] == meta.get("previous_week") and i >= 0:
                    prev = w.get("leader")
            # this week's runner-up (= the brand that lost #1) score — same-edition comparison
            second = cc.get("second")
            prev_score = second["score"] if second else 0.0
            rows3.append(
                {
                    "key": k,
                    "name": names[k],
                    "item_id": item_of(k),
                    "cat_url": url_category(k),
                    "new_leader": lead["name"],
                    "new_slug": lead.get("slug", ""),
                    "new_score": lead["score"],
                    "prev_leader": prev or cc.get("prev_leader_name") or "지난주 1위",
                    "prev_slug": next((e.get("slug", "") for e in cats[k].get("history", {}).get("entities", []) if e.get("name") == prev), ""),
                    "prev_score": prev_score,
                    "gap_pct": cc.get("gap") or 0,
                    "agree": cc["consensus"]["agree"],
                    "total": cc["consensus"]["total"],
                    "leader_changes": cc["volatility"]["leader_changes"],
                    "same_brand": bool(prev and (prev.startswith(lead["name"]) or lead["name"].startswith(prev))),
                }
            )
        names_new = "·".join(d["new_leader"] for d in rows3[:3])
        facts3 = []
        for d in rows3:
            t = f"'{d['name']}': '{d['prev_leader']}'({d['prev_score']:.1f}) → '{d['new_leader']}'({d['new_score']:.1f}) — 점수 차 {_pct(d['gap_pct'])} · AI 합의 {d['agree']}/{d['total']}"
            if d["same_brand"]:
                t += " · 1·2위가 같은 회사 제품"
            facts3.append(t)
        findings.append(
            {
                "id": "flips",
                "no": "03",
                "tag": f"1위 교체 {len(rows3)}건",
                "tag_kind": "flip",
                "metric_big": f"{len(rows3)}건",
                "metric_label": "이번 주 1위 교체",
                "kicker": "이번 주 새 1위 — 지난주 1위를 꺾은 브랜드",
                "headline": f"이번 주 1위 교체 {len(rows3)}건 — {names_new}가 자리를 빼앗았다",
                "deck": "지난주 1위와 이번 주 1위가 바뀐 카테고리입니다. 새 1위가 지난주 1위를 몇 점 차로 꺾었는지, 6개 AI는 어느 쪽을 더 많이 불렀는지 나란히 봅니다.",
                "facts": facts3,
                "table": {
                    "caption": "지난주 1위 → 이번 주 1위 (rankings.previous_rank · history). 점수는 이번 주 에디션의 1위 vs 2위 차이",
                    "head": ["카테고리", "새 1위 (이번 주)", "꺾인 지난주 1위 (이번 주 2위)", "점수 차", "AI 합의"],
                    "rows": [
                        {
                            "cat": d["name"],
                            "item_id": d["item_id"],
                            "new_leader": d["new_leader"],
                            "new_slug": d["new_slug"],
                            "new_url": url_entity(d["new_slug"]),
                            "new_score": d["new_score"],
                            "prev_leader": d["prev_leader"],
                            "prev_url": url_entity(d["prev_slug"]) if d["prev_slug"] else "",
                            "prev_score": d["prev_score"],
                            "gap_pct": d["gap_pct"],
                            "agree": d["agree"],
                            "total": d["total"],
                        }
                        for d in rows3
                    ],
                },
                "trail": None,
                "item_id": rows3[0]["item_id"],
                "cat_key": rows3[0]["key"],
                "cat_name": names[rows3[0]["key"]],
                "cat_url": url_category(rows3[0]["key"]),
                "entity_url": url_entity(rows3[0]["new_slug"]),
                "entity_name": rows3[0]["new_leader"],
                "alt_links": [],
                "source_note": "근거 필드: rankings.rankings[].previous_rank · history.points[].rank/score",
            }
        )

    # ----------------------------------------------------------------- 04 bias
    k_src, cc_src = max(ok, key=lambda kv: (kv[1]["sources"].get("top3_share") or 0))
    src = cc_src["sources"]
    doms = cc_src["citation_domains"][:3]
    total_resp = src.get("total_responses") or 0
    top3_resp = sum(d.get("responses") or 0 for d in doms)
    top3_share = (top3_resp / total_resp) if total_resp else (src.get("top3_share") or 0)
    shares3 = [cc["sources"]["top3_share"] for _, cc in ok if cc["sources"].get("top3_share") is not None]
    avg_top3 = (sum(shares3) / len(shares3)) if shares3 else 0
    dom_txt = "·".join(d["domain"] for d in doms)
    types_all = sorted(cc_src.get("citation_types_all") or [], key=lambda t: -t["responses"])
    type_txt = " · ".join(f"{t['label']} {t['responses']}건({_pct(t['share'])})" for t in types_all[:4] if t["responses"])
    facts4 = [
        f"상위 3개 도메인: " + " · ".join(f"{d['domain']} {d['responses']}건({_pct(d['responses']/total_resp if total_resp else 0)})" for d in doms),
        f"인용 응답 {total_resp}건 중 {top3_resp}건({_pct(top3_share)})이 {dom_txt} 3곳에서 나옴",
        f"26개 카테고리 평균 상위 3개 집중도 {_pct(avg_top3, 0)} — '{names[k_src]}'는 {(top3_share / avg_top3 if avg_top3 else 0):.1f}배",
        "출처 유형: " + (type_txt or "—"),
    ]
    findings.append(
        {
            "id": "bias",
            "no": "04",
            "tag": f"출처 쏠림 {_pct(top3_share, 0)}",
            "tag_kind": "bias",
            "metric_big": _pct(top3_share, 0),
            "metric_label": "상위 3개 도메인 인용 비중",
            "kicker": f"{names[k_src]} · 인용 {total_resp}건 중 {top3_resp}건",
            "headline": f"'{names[k_src]}' 추천 근거의 {top3_share * 100:.0f}%가 딱 3개 사이트에서 나왔다",
            "deck": f"'{names[k_src]}' 카테고리 답변이 인용한 출처 {total_resp}건 중 {top3_resp}건({_pct(top3_share)})이 {dom_txt} 세 도메인에 집중됐다. 26개 카테고리 평균({_pct(avg_top3, 0)})의 {'%.1f' % (top3_share / avg_top3 if avg_top3 else 0)}배다.",
            "facts": facts4,
            "table": {
                "caption": "인용 상위 3개 도메인 (citations.domains[])",
                "head": ["도메인", "유형", "인용 응답", "비중"],
                "rows": [
                    {
                        "domain": d["domain"],
                        "type_label": SOURCE_TYPES.get(d.get("type"), d.get("type") or ""),
                        "responses": d["responses"],
                        "share": (d["responses"] / total_resp) if total_resp else 0,
                    }
                    for d in doms
                ],
            },
            "trail": None,
            "item_id": item_of(k_src),
            "cat_key": k_src,
            "cat_name": names[k_src],
            "cat_url": url_category(k_src),
            "entity_url": url_entity(cc_src["leader"].get("slug", "")),
            "entity_name": cc_src["leader"]["name"],
            "alt_links": [],
            "source_note": "근거 필드: citations.domains[].responses · citations.types[].responses",
        }
    )

    # ------------------------------------------------------- 05 photo finish
    cands = [(cc["gap"], k, cc) for k, cc in ok if cc.get("gap") is not None and cc.get("second")]
    if cands:
        gap_pf, k_pf, cc_pf = min(cands, key=lambda x: x[0])
        lead_pf, sec_pf = cc_pf["leader"], cc_pf["second"]
        con_pf = cc_pf["consensus"]
        alts_pf = _alts_from_picks(cc_pf.get("picks", []))
        gap_pts_pf = lead_pf["score"] - sec_pf["score"]
        vol_pf = cc_pf["volatility"]
        surge_pf = vol_pf.get("surge")
        facts5 = [
            f"1위 '{lead_pf['name']}' {lead_pf['score']:.1f}점 vs 2위 '{sec_pf['name']}' {sec_pf['score']:.1f}점 — {gap_pts_pf:.2f}점({_pct(gap_pf)}) 차",
            f"AI 합의: {con_pf['agree']}/{con_pf['total']}" + (" — " + " · ".join(f"{a['name']} {a['models']}곳" for a in alts_pf[:3]) if alts_pf else ""),
            f"10주간 1위 교체 {vol_pf['leader_changes']}회 · 현재 1위 '{lead_pf['name']}' 연속 {cc_pf['streak']}주",
        ]
        if surge_pf:
            sb = f"{surge_pf['rank_before']}위" if (surge_pf.get("rank_before") and surge_pf["rank_before"] <= 20) else "10위권 밖"
            facts5.append(f"4주 새 급상승: '{surge_pf['name']}' {sb} → {surge_pf['rank_now']}위 (+{surge_pf['delta']}계단)")
        findings.append(
            {
                "id": "photo",
                "no": "05",
                "tag": f"초박빙 {_pct(gap_pf)}",
                "tag_kind": "photo",
                "metric_big": _pct(gap_pf),
                "metric_label": "1·2위 점수 차",
                "kicker": f"{names[k_pf]} · 1위 '{lead_pf['name']}' vs 2위 '{sec_pf['name']}'",
                "headline": f"'{names[k_pf]}' 1·2위 차 {_pct(gap_pf)} — '{lead_pf['name']}' {lead_pf['score']:.1f} vs '{sec_pf['name']}' {sec_pf['score']:.1f}, AI 합의 {con_pf['agree']}/{con_pf['total']}",
                "deck": f"점수로는 '{lead_pf['name']}'가 1위지만 {gap_pts_pf:.2f}점 차다. 최근 10주 동안 이 자리는 {vol_pf['leader_changes']}번 뒤집혔고, 6개 AI 중 1위를 최다 언급한 곳은 {con_pf['agree']}곳뿐이다.",
                "facts": facts5,
                "table": None,
                "trail": _entity_hist_trail(cats[k_pf], lead_pf.get("id"), 6),
                "item_id": item_of(k_pf),
                "cat_key": k_pf,
                "cat_name": names[k_pf],
                "cat_url": url_category(k_pf),
                "entity_url": url_entity(lead_pf.get("slug", "")),
                "entity_name": lead_pf["name"],
                "alt_links": [{"name": a["name"], "url": url_entity(a["slug"])} for a in alts_pf[:3]],
                "source_note": "근거 필드: rankings.rankings[].score · history.points[].rank · matrix.rows[].cells[].mentions",
            }
        )

    # --------------------------------------------------- extras (one-line notes)
    max_flips_n = max((cc["volatility"]["leader_changes"] for _, cc in ok), default=0)
    max_flips = [{"key": k, "name": names[k], "item_id": item_of(k), "count": cc["volatility"]["leader_changes"], "leader": cc["leader"]["name"]} for k, cc in ok if cc["volatility"]["leader_changes"] == max_flips_n]

    return {
        "items": findings,
        "count": len(findings),
        "avg_top3_pct": round(avg_top3 * 100) if shares3 else None,
        "categories": len(ok),
        "max_flips": {"count": max_flips_n, "cats": max_flips},
        "total_consensus_avg": round(sum(cc["consensus"]["pct"] for _, cc in ok if cc["consensus"]["pct"] is not None) / max(1, len(ok))),
    }
