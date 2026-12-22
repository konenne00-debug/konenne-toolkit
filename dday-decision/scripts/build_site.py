#!/usr/bin/env python3
"""Build the static site into docs/ from data/snapshot.json.

Usage:
    python3 scripts/build_site.py [--base https://konenne00-debug.github.io/konenne-toolkit/dday-decision]
                                  [--out docs] [--today YYYY-MM-DD] [--no-og]

All facts shown on the site come from the GenRank.com snapshot
(data/snapshot.json) fetched by scripts/fetch_genrank.py. No API key is needed
here and none is read.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, select_autoescape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compute as C  # noqa: E402
from compute import item_main_question  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SNAPSHOT = os.path.join(APP_DIR, "data", "snapshot.json")
TEMPLATES = os.path.join(APP_DIR, "templates")
STATIC = os.path.join(APP_DIR, "static")
DOCS = os.path.join(APP_DIR, "docs")
KST = dt.timezone(dt.timedelta(hours=9))
WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]
DEFAULT_BASE = "https://konenne00-debug.github.io/konenne-toolkit/dday-decision"


# ------------------------------------------------------------------ filters
def f_score(v):
    if v is None:
        return "—"
    return f"{v:,.1f}"


def f_num(v):
    if v is None:
        return "—"
    return f"{v:,}"


def f_md_dot(d: dt.date):
    return f"{d.month}.{d.day}"


def f_md_date(d: dt.date):
    return f"{d.month}월 {d.day}일"


def f_full_date(d: dt.date):
    return f"{d.year}년 {d.month}월 {d.day}일 ({WEEKDAYS[d.weekday()]})"


def f_weekday(d: dt.date):
    return WEEKDAYS[d.weekday()]


def delta_of(r: dict):
    pr = r.get("previous_rank")
    if pr is None:
        return ("new", "신규")
    if pr == r["rank"]:
        return ("same", "—")
    if pr > r["rank"]:
        return ("up", f"▲{pr - r['rank']}")
    return ("down", f"▼{r['rank'] - pr}")


def next_edition(week_start: str) -> dt.date:
    return dt.date.fromisoformat(week_start) + dt.timedelta(days=7)


def _kst_short(iso: str | None, fmt: str) -> str:
    if not iso:
        return "—"
    try:
        d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(KST).strftime(fmt)
    except Exception:
        return iso


# -------------------------------------------------------------------- charts
def svg_escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def chart_svg(entities: list[dict], weeks: list[str]) -> str:
    if not weeks:
        return ""
    W, H = 760, 236
    L, R, T, B = 40, 186, 16, 40
    ranks_all = [r for e in entities for r in e["ranks"] if r]
    max_rank = max(6, min(10, max(ranks_all or [6])))
    n = len(weeks)

    def x(i):
        return L + (W - L - R) * (i / max(1, n - 1))

    def y(rank):
        return T + (H - T - B) * ((rank - 1) / max(1, max_rank - 1))

    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="최근 {n}주 상위 브랜드 순위 추이" preserveAspectRatio="xMidYMid meet">']
    labels: list[list] = []
    grid_ranks = sorted(set([1, 2, 3, 5, max_rank]))
    for r in grid_ranks:
        if r > max_rank:
            continue
        yy = y(r)
        parts.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W - R}" y2="{yy:.1f}" class="grid"/>')
        parts.append(f'<text x="{L - 8}" y="{yy + 4:.1f}" class="axis-y" text-anchor="end">{r}위</text>')
    for i, w in enumerate(weeks):
        parts.append(f'<text x="{x(i):.1f}" y="{H - 14}" class="axis-x" text-anchor="middle">{w[5:].replace("-", ".")}</text>')
    for idx, e in enumerate(entities):
        ranks = e["ranks"]
        cls = "s-lead" if idx == 0 else f"s-{idx + 1}"
        seg: list[str] = []
        for i, r in enumerate(ranks):
            if r is None or r > max_rank:
                if len(seg) > 1:
                    parts.append(f'<polyline points="{" ".join(seg)}" class="line {cls}"/>')
                seg = []
                continue
            seg.append(f"{x(i):.1f},{y(r):.1f}")
        if len(seg) > 1:
            parts.append(f'<polyline points="{" ".join(seg)}" class="line {cls}"/>')
        for i, r in enumerate(ranks):
            if r is None or r > max_rank:
                continue
            parts.append(f'<circle cx="{x(i):.1f}" cy="{y(r):.1f}" r="{3.4 if idx == 0 else 2.6}" class="dot {cls}"/>')
        last_i = None
        for i in range(n - 1, -1, -1):
            if ranks[i] is not None and ranks[i] <= max_rank:
                last_i = i
                break
        if last_i is not None:
            name = e["name"]
            if len(name) > 14:
                name = name[:13] + "…"
            labels.append([y(ranks[last_i]), f'{svg_escape(name)} · {ranks[last_i]}위', cls])
    # spread labels vertically so close ranks do not overlap
    labels.sort(key=lambda t: t[0])
    prev_y = None
    for lb in labels:
        ly = lb[0]
        if prev_y is not None and ly < prev_y + 13:
            ly = prev_y + 13
        if ly > H - B - 2:
            ly = H - B - 2
        prev_y = ly
        parts.append(f'<text x="{W - R + 10}" y="{ly + 4:.1f}" class="series-label {lb[2]}">{lb[1]}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------- view models
def build_item_views(snap: dict):
    meta = snap["meta"]
    cats = snap["cats"]
    cat_computed = {k: C.compute_category(c, meta["week_start"], meta["previous_week"]) for k, c in cats.items()}

    def enrich(rows):
        out = []
        for r in rows:
            d = dict(r)
            d["delta_dir"], d["delta_text"] = delta_of(r)
            d["entity_url"] = C.url_entity(r.get("slug", ""))
            out.append(d)
        return out

    for k, cc in cat_computed.items():
        if not cc.get("ok"):
            continue
        cc["rankings"] = enrich(cc["rankings"])
        cc["top3"] = enrich(cc["top3"])
        cc["leader"] = cc["rankings"][0]
        for row in cc["matrix_rows"]:
            row["entity_url"] = C.url_entity(row.get("slug", ""))
        for d in cc["citation_domains"]:
            d["type_label"] = C.SOURCE_TYPES.get(d["type"], d["type"])

    for slug, q in snap["questions"].items():
        q["url"] = C.url_question(slug)
        q["top"] = [dict(t, entity_url=C.url_entity(t.get("slug", ""))) for t in q.get("top", [])]
        q["pick"] = C.question_pick(q)

    item_views: dict[str, dict] = {}
    for sc in SCENARIOS:
        for it in sc["items"]:
            cat = cats[it["category"]]
            cc = cat_computed[it["category"]]
            if not cc.get("ok"):
                continue
            mq = it["main_q"]
            default_variant = {v["key"]: v["default"] for v in sc["variants"]}
            if isinstance(mq, dict):
                main_slug = item_main_question(it, default_variant)
                text_by_variant = {k: (snap["questions"].get(s, {}) or {}).get("text", "") for k, s in mq.items()}
            else:
                main_slug = mq
                text_by_variant = None
            main_q = snap["questions"].get(main_slug)
            value_q = snap["questions"].get(it["value_q"]) if it.get("value_q") else None

            top3 = [
                {
                    "rank": r["rank"],
                    "name": r["name"],
                    "slug": r.get("slug", ""),
                    "score": r["score"],
                    "previous_rank": r.get("previous_rank"),
                    "delta_dir": r["delta_dir"],
                    "delta_text": r["delta_text"],
                    "entity_url": r["entity_url"],
                }
                for r in cc["top3"]
            ]

            vp = None
            if value_q and value_q.get("pick"):
                pk = value_q["pick"]
                vp = {"name": pk["name"], "url": C.url_entity(pk["slug"]), "mentions": pk["mentions"], "trials": pk["trials"], "low_sample": pk["low_sample"]}

            cites = []
            seen = set()
            for c in (main_q.get("citations", []) if main_q else []):
                dom = c.get("domain") or ""
                if not dom or dom in seen or dom == "genrank.com":
                    continue
                seen.add(dom)
                cites.append({"domain": dom, "url": c["url"]})
                if len(cites) >= 3:
                    break
            if not cites:
                for d in cc["citation_domains"]:
                    if d["urls"]:
                        cites.append({"domain": d["domain"], "url": d["urls"][0]["url"]})
                    if len(cites) >= 3:
                        break

            week_code = meta["week_code"]
            item_views[it["id"]] = {
                "id": it["id"],
                "scenario_id": sc["id"],
                "name": it["name"],
                "kind": it["kind"],
                "offset": it["offset"],
                "dday": C.dday_text(it["offset"]),
                "cat_key": it["category"],
                "cat_name": cats[it["category"]]["name_ko"],
                "cat_url": C.url_category(it["category"]),
                "edition_url": C.url_edition(it["category"], week_code),
                "main_q_slug": main_slug,
                "q_by_variant": text_by_variant,
                "q_text": main_q["text"] if main_q else "",
                "q_url": C.url_question(main_slug),
                "value_q_slug": it.get("value_q"),
                "value_pick": vp,
                "top3": top3,
                "cites": cites,
                "verdict_code": cc["verdict_code"],
                "verdict_short": cc["verdict"]["short"],
                "verdict_label": cc["verdict"]["label"],
                "why": cc["reasons"][0]["text"] if cc["reasons"] else "",
                "action": it["action"],
                "note": it["note"],
                "item_url": f"/items/{it['id']}/",
                "variants": it.get("variants") or {},
                "leader": cc["leader"],
                "computed": cc,
                "signals": {
                    "consensus": {
                        "agree": cc["consensus"]["agree"],
                        "total": cc["consensus"]["total"],
                        "pct": cc["consensus"]["pct"],
                        "warning": cc["consensus"]["warning"],
                        "unanimous": cc["consensus"]["unanimous"],
                    },
                    "volatility": {
                        "level": cc["volatility"]["level"],
                        "level_label": cc["volatility"]["level_label"],
                        "signal": cc["volatility"]["signal"],
                        "leader_changes": cc["volatility"]["leader_changes"],
                        "weeks": cc["volatility"]["weeks"],
                    },
                    "sources": {
                        "top_domain": cc["sources"].get("top_domain"),
                        "top_share_pct": round(cc["sources"]["top_share"] * 100) if cc["sources"].get("top_share") is not None else None,
                        "top3_pct": round(cc["sources"]["top3_share"] * 100) if cc["sources"].get("top3_share") is not None else None,
                    },
                },
                "week_label": meta["week_label"],
            }
    return cat_computed, item_views


def item_is_allowed(item: dict, variants: dict) -> bool:
    v = item.get("variants") or {}
    for k, allowed in v.items():
        if k in variants and variants[k] not in allowed:
            return False
    return True


def make_plan_view(sc: dict, item_views: dict, today: dt.date, event_date: dt.date, variants: dict, meta: dict) -> dict:
    rows = []
    for item in sc["items"]:
        if not item_is_allowed(item, variants):
            continue
        info = item_views.get(item["id"])
        if not info:
            continue
        target = event_date + dt.timedelta(days=item["offset"])
        v = {
            "id": info["id"],
            "name": info["name"],
            "kind": info["kind"],
            "q_text": info["q_text"],
            "top3": info["top3"],
            "value_pick": info["value_pick"],
            "cites": info["cites"],
            "verdict_code": info["verdict_code"],
            "verdict_short": info["verdict_short"],
            "verdict_label": info["verdict_label"],
            "why": info["why"],
            "taste": variants.get("taste", "best"),
            "signals": info["signals"],
            "cat_url": info["cat_url"],
            "cat_name": info["cat_name"],
            "cat_key": info["cat_key"],
            "q_url": info["q_url"],
            "week_label": meta["week_label"],
        }
        rows.append(
            {
                "item": item,
                "info": info,
                "v": v,
                "offset": item["offset"],
                "d_day": item["offset"],
                "target": target,
                "is_late": target < today,
                "dday": C.dday_text(item["offset"]),
                "bucket": C.bucket_index(sc, item["offset"]),
            }
        )
    rows.sort(key=lambda r: (r["target"], r["item"]["id"]))
    buckets = []
    for i, b in enumerate(sc["bucket_labels"]):
        rs = [r for r in rows if r["bucket"] == i]
        if not rs:
            continue
        buckets.append(
            {
                "index": i,
                "label": b["label"],
                "note": b["note"],
                "from": min(r["target"] for r in rs),
                "to": max(r["target"] for r in rs),
                "rows": rs,
            }
        )
    counts = {"go": 0, "compare": 0, "wait": 0}
    for r in rows:
        counts[r["v"]["verdict_code"]] += 1

    labels = []
    for vdef in sc["variants"]:
        if vdef["key"] == "taste":
            continue
        for o in vdef["options"]:
            if o["value"] == variants.get(vdef["key"]):
                labels.append(o["label"])
    labels.append("제대로 기준" if variants.get("taste", "best") == "best" else "알뜰 기준")

    days_left = (event_date - today).days
    if days_left >= 0:
        dtext = f"오늘({f_full_date(today)})부터 {days_left}일 남았어요"
    else:
        dtext = f"오늘({f_full_date(today)}) 기준으로 {abs(days_left)}일 지났어요"
    summary = f"{dtext}  ·  항목 {len(rows)}개  ·  지금 결정 {counts['go']} · 비교 {counts['compare']} · 보류 {counts['wait']}"

    return {
        "scenario": sc,
        "event_date": event_date,
        "today": today,
        "variants": variants,
        "days_left": days_left,
        "rows": rows,
        "buckets": buckets,
        "counts": counts,
        "variant_label": " · ".join(labels),
        "summary_line": summary,
        "week_label": meta["week_label"],
        "week_start": meta["week_start"],
        "week_code": meta["week_code"],
        "methodology_version": meta["methodology_version"],
    }


# ----------------------------------------------------------------------- diag
def diag_category_view(key: str, snap: dict, cc: dict, item_views: dict, cat_item: dict, meta: dict) -> dict:
    """Everything the 3-second reversal/split diagnostic needs for one category."""
    cat = snap["cats"][key]
    item_id = cat_item.get(key)
    iv = item_views.get(item_id) if item_id else None
    if iv:
        q_url, q_text, item_url = iv["q_url"], iv["q_text"], iv["item_url"]
    else:
        qs = cat.get("questions") or []
        q_url = C.url_question(qs[0]["slug"]) if qs else ""
        q_text = qs[0]["text"] if qs else ""
        item_url = None
    leader = cc["leader"]
    second = cc.get("second")
    con = cc["consensus"]
    vol = cc["volatility"]
    src = cc["sources"]
    total_resp = src.get("total_responses") or 0
    types_all = sorted(cc.get("citation_types_all") or [], key=lambda t: -t["responses"])
    mw = cc.get("matrix_window") or {}
    # direct comparison / verification buttons (official GenRank links + open web searches)
    q_naver = f"{cat['name_ko']} {leader['name']}" + (f" vs {second['name']}" if second else "") + " 비교"
    q_google = f"{leader['name']} " + (f"{second['name']} " if second else "") + f"{cat['name_ko']} 비교 후기"
    q_danawa = f"{leader['name']}"
    search_links = [
        {"kind": "naver", "label": f"네이버에서 '{leader['name']}" + (f" vs {second['name']}" if second else "") + "' 검색 ↗", "url": "https://search.naver.com/search.naver?query=" + quote(q_naver)},
        {"kind": "danawa", "label": f"다나와에서 '{leader['name']}' 가격 확인 ↗", "url": "https://search.danawa.com/dsearch.php?query=" + quote(q_danawa)},
        {"kind": "google", "label": "Google에서 비교 후기 검색 ↗", "url": "https://www.google.com/search?q=" + quote(q_google)},
    ]
    top3_txt = " · ".join(f"{d['domain']} {round((d['responses'] / total_resp * 100) if total_resp else 0, 1)}%" for d in cc.get("citation_domains", [])[:3])
    types_txt = " · ".join(f"{t['label']} {round(t['share'] * 100, 1)}%" for t in types_all[:3] if t["responses"])
    sources_text = f"편항 체크 — 인용 {total_resp}건 중 상위 3개 도메인({top3_txt})이 {round((src.get('top3_share') or 0) * 100, 1)}% · 출처 유형 {types_txt}"
    if con["agree"] == 0:
        dc_title = f"AI {con['total']}곳 중 0곳만 '{leader['name']}'를 1위로 꼽았어요 — 지금 1위를 그대로 믿기엔 근거가 약해요."
    elif con["warning"]:
        sec_txt = f"2위 '{second['name']}'(과) " if second else ""
        dc_title = f"AI {con['total']}곳 중 {con['agree']}곳만 '{leader['name']}'를 1위로 꼽았어요 — {sec_txt}한 번 더 비교하세요."
    else:
        dc_title = f"AI {con['total']}곳 중 {con['agree']}곳이 '{leader['name']}'를 1위로 꼽았어요 — 10주간 1위 교체 {vol['leader_changes']}회."
    return {
        "key": key,
        "name": cat["name_ko"],
        "item_id": item_id,
        "item_url": item_url,
        "cat_url": C.url_category(key),
        "q_url": q_url,
        "q_text": q_text,
        "leader": {
            "name": leader["name"],
            "slug": leader.get("slug", ""),
            "score": leader["score"],
            "prev_rank": leader.get("previous_rank"),
            "entity_url": C.url_entity(leader.get("slug", "")),
        },
        "second": {"name": second["name"], "score": second["score"], "slug": second.get("slug", ""), "prev_rank": second.get("previous_rank")} if second else None,
        "gap_pct": round((cc.get("gap") or 0) * 100, 1),
        "gap_pts": round((leader["score"] - second["score"]), 2) if second else None,
        "verdict_code": cc["verdict_code"],
        "verdict_short": cc["verdict"]["short"],
        "verdict_label": cc["verdict"]["label"],
        "why": cc["reasons"][0]["text"] if cc.get("reasons") else "",
        "consensus": {
            "agree": con["agree"],
            "total": con["total"],
            "pct": con["pct"],
            "warning": con["warning"],
            "unanimous": con["unanimous"],
            "picks": [
                {
                    "model": p["model"],
                    "entity": p.get("entity"),
                    "entity_id": p.get("entity_id"),
                    "slug": p.get("slug") or "",
                    "mentions": p.get("mentions") or 0,
                    "leader_mentions": p.get("leader_mentions") or 0,
                    "is_leader": bool(p.get("is_leader")),
                    "entity_url": C.url_entity(p.get("slug") or "") if p.get("entity") else "",
                }
                for p in cc.get("picks", [])
            ],
        },
        "volatility": {
            "weeks": vol["weeks"],
            "leader_changes": vol["leader_changes"],
            "changed_weeks": vol.get("changed_weeks", []),
            "distinct_leaders": vol["distinct_leaders"],
            "top3_entries": vol["top3_entries"],
            "streak": cc["streak"],
            "level": vol["level"],
            "level_label": vol["level_label"],
            "signal": vol["signal"],
            "surge": vol.get("surge"),
            "drop": vol.get("drop"),
            "sequence": [{"week": s["week"], "week_start": s["week_start"], "leader": s.get("leader")} for s in cc.get("leader_sequence", [])],
        },
        "sources": {
            "total": total_resp,
            "top3_pct": round((src.get("top3_share") or 0) * 100, 1),
            "top_domain": src.get("top_domain"),
            "top_share_pct": round((src.get("top_share") or 0) * 100, 1),
            "top3": [
                {
                    "domain": d["domain"],
                    "responses": d["responses"],
                    "share_pct": round((d["responses"] / total_resp) * 100, 1) if total_resp else 0,
                    "type_label": C.SOURCE_TYPES.get(d.get("type"), d.get("type") or ""),
                }
                for d in cc.get("citation_domains", [])[:3]
            ],
            "types": [
                {"label": t["label"], "responses": t["responses"], "share_pct": round(t["share"] * 100, 1)}
                for t in types_all[:4]
                if t["responses"]
            ],
        },
        "matrix_window": f"{mw.get('from_week', '')}~{mw.get('to_week', '')}",
        "mention_rank": cc.get("mention_rank"),
        "leader_mentions": cc.get("leader_mentions"),
        "week_label": meta["week_label"],
        "search_links": search_links,
        "copy_query": q_naver,
        "sources_text": sources_text,
        "dc_title": dc_title,
    }


def build_diag_brands(snap: dict, cat_computed: dict, item_views: dict, cat_item: dict) -> list[dict]:
    """Brand index for the diagnostic search (official top 12 + matrix top 8 per category)."""
    models = snap.get("models", [])
    mids = [m["model_id"] for m in models]
    brands: list[dict] = []
    for key, cat in snap["cats"].items():
        cc = cat_computed.get(key)
        if not cc or not cc.get("ok"):
            continue
        item_id = cat_item.get(key)
        leader = cc["leader"]
        picks = cc.get("picks", [])
        rk = cat["rankings"]["rankings"]
        rk_by_id = {r["id"]: r for r in rk}
        mrows = {r["id"]: r for r in cat["matrix"].get("rows", [])}
        hist = cat.get("history", {})
        hist_pts = hist.get("points", {})
        hist_weeks = hist.get("weeks", [])
        seen = set()
        entries = []
        for r in rk[:5]:
            seen.add(r["id"])
            entries.append(r)
        for r in cat["matrix"].get("rows", []):
            if r["id"] not in seen:
                seen.add(r["id"])
                entries.append(rk_by_id.get(r["id"], {"id": r["id"], "name": r["name"], "slug": r.get("slug", ""), "rank": None, "score": None, "previous_rank": None}))
        for r in entries:
            mx = mrows.get(r["id"])
            mentions = [0] * len(mids)
            if mx:
                cellmap = {c["model_id"]: (c.get("mentions") or 0) for c in mx.get("cells", [])}
                mentions = [cellmap.get(mid, 0) for mid in mids]
            top_idx = max(range(len(mids)), key=lambda i: mentions[i]) if any(mentions) else None
            pts = {pt["week_start"]: pt.get("rank") for pt in hist_pts.get(r["id"], [])}
            trail = [{"week": w[5:].replace("-", "."), "rank": pts.get(w)} for w in hist_weeks[-6:] if pts.get(w) is not None]
            brands.append(
                {
                    "name": r["name"],
                    "slug": r.get("slug", ""),
                    "cat_key": key,
                    "cat_name": cat["name_ko"],
                    "item_id": item_id,
                    "item_url": f"/items/{item_id}/index.html" if item_id else None,
                    "rank": r.get("rank"),
                    "prev_rank": r.get("previous_rank"),
                    "score": r.get("score"),
                    "is_leader": r["id"] == leader["id"],
                    "entity_url": C.url_entity(r.get("slug", "")),
                    "mentions": mentions,
                    "total_mentions": sum(mentions),
                    "top_model": models[top_idx]["name"] if top_idx is not None else None,
                    "top_model_mentions": mentions[top_idx] if top_idx is not None else 0,
                    "brand_picks": sum(1 for p in picks if p.get("entity_id") == r["id"]),
                    "gap_pct": round((cc.get("gap") or 0) * 100, 1) if cc.get("gap") is not None else None,
                    "leader_name": leader["name"],
                    "trail": trail,
                }
            )
    return brands


def build_diag_data(snap: dict, cat_computed: dict, item_views: dict, cat_item: dict, meta: dict, default_key: str) -> dict:
    cats_view = {}
    for key in snap["cats"].keys():
        cc = cat_computed.get(key)
        if cc and cc.get("ok"):
            cats_view[key] = diag_category_view(key, snap, cc, item_views, cat_item, meta)
    return {
        "models": [{"id": m["model_id"], "name": m["name"], "provider": m.get("provider"), "weight": m.get("weight")} for m in snap.get("models", [])],
        "categories": cats_view,
        "brands": build_diag_brands(snap, cat_computed, item_views, cat_item),
        "default_key": default_key,
        "week_label": meta["week_label"],
        "week_code": meta["week_code"],
    }


# ----------------------------------------------------------------------- data.js
def build_data_js(snap: dict, item_views: dict, today: dt.date, diag: dict | None = None) -> str:
    meta = snap["meta"]
    next_ed = next_edition(meta["week_start"])
    data = {
        "meta": {
            "week_start": meta["week_start"],
            "week_label": meta["week_label"],
            "week_code": meta["week_code"],
            "methodology_version": meta["methodology_version"],
            "next_edition": next_ed.isoformat(),
            "next_edition_label": f"{next_ed.month}월 {next_ed.day}일 ({WEEKDAYS[next_ed.weekday()]})",
            "build_today": today.isoformat(),
            "fetched_at": meta.get("fetched_at"),
            "fetched_at_kst": _kst_short(meta.get("fetched_at"), "%Y-%m-%d %H:%M KST"),
            "run_completed_kst": _kst_short(meta.get("run_completed_at"), "%Y-%m-%d %H:%M KST"),
        },
        "scenarios": [],
        "items": {},
        "diag": diag or {},
    }
    for sc in SCENARIOS:
        data["scenarios"].append(
            {
                "id": sc["id"],
                "path": sc["path"],
                "nav": sc["nav"],
                "title": sc["title"],
                "event_label": sc["event_label"],
                "event_short": sc["event_short"],
                "default_offset_days": sc["default_offset_days"],
                "bucket_labels": sc["bucket_labels"],
                "variants": sc["variants"],
                "item_ids": [it["id"] for it in sc["items"]],
            }
        )
        for it in sc["items"]:
            view = item_views.get(it["id"])
            if not view:
                continue
            data["items"][it["id"]] = {
                "id": it["id"],
                "scenario": sc["id"],
                "name": it["name"],
                "kind": it["kind"],
                "offset": it["offset"],
                "variants": it.get("variants") or {},
                "q_by_variant": view.get("q_by_variant") or {},
                "q_text": view["q_text"],
                "q_url": view["q_url"],
                "cat_key": view["cat_key"],
                "cat_name": view["cat_name"],
                "cat_url": view["cat_url"],
                "top3": [
                    {"rank": t["rank"], "name": t["name"], "score": t["score"], "delta_dir": t["delta_dir"], "delta_text": t["delta_text"], "entity_url": t["entity_url"]}
                    for t in view["top3"]
                ],
                "value_pick": view["value_pick"],
                "cites": view["cites"],
                "verdict_code": view["verdict_code"],
                "verdict_short": view["verdict_short"],
                "verdict_label": view["verdict_label"],
                "why": view["why"],
                "action": view["action"],
                "note": view["note"],
                "item_url": view["item_url"],
                "signals": view["signals"],
            }
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return "/* Generated by scripts/build_site.py from data/snapshot.json (GenRank.com API v2). Do not edit by hand. */\nwindow.DDAY = " + payload + ";\n"


# ----------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE, help="public site base URL, no trailing slash")
    ap.add_argument("--today", default=None, help="override build date YYYY-MM-DD (default: KST today)")
    ap.add_argument("--no-og", action="store_true", help="skip OG image generation")
    ap.add_argument("--out", default=None, help="output directory (default: <app>/docs; use . to build in place)")
    args = ap.parse_args()
    site_base = args.base.rstrip("/")
    global DOCS
    out_dir = os.path.abspath(args.out) if args.out else DOCS
    DOCS = out_dir

    with open(SNAPSHOT, "r", encoding="utf-8") as fh:
        snap = json.load(fh)
    meta = snap["meta"]
    today = dt.date.fromisoformat(args.today) if args.today else dt.datetime.now(KST).date()
    next_ed = next_edition(meta["week_start"])
    next_edition_text = f"{next_ed.month}월 {next_ed.day}일 ({WEEKDAYS[next_ed.weekday()]})"
    next_week_label = f"{next_ed.year}년 {C.week_number(next_ed.isoformat())}주차"

    GENERATED = ["index.html", "404.html", "sitemap.xml", "robots.txt", ".nojekyll", "og", "assets", "move-in", "puppy-first-week", "items", "criteria"]
    if os.path.abspath(DOCS) == os.path.abspath(APP_DIR):
        # building in place (deployment folder dday-decision/): remove only generated outputs, keep scripts/templates/data/README/screenshots
        for name in GENERATED:
            target = os.path.join(DOCS, name)
            if os.path.isdir(target):
                shutil.rmtree(target)
            elif os.path.exists(target):
                os.remove(target)
    else:
        if os.path.isdir(DOCS):
            shutil.rmtree(DOCS)
    os.makedirs(DOCS, exist_ok=True)

    cat_computed, item_views = build_item_views(snap)
    cat_item = {it["category"]: it["id"] for sc in SCENARIOS for it in sc["items"]}
    cat_names = {k: v.get("name_ko") or k for k, v in snap["cats"].items()}
    summary = C.summarize_signals(cat_computed, cat_names, cat_item)
    findings = C.compute_findings(cat_computed, snap["cats"], cat_item, meta)
    diag_default_key = findings["items"][0]["cat_key"] if findings.get("items") else next(iter(cat_computed))
    diag = build_diag_data(snap, cat_computed, item_views, cat_item, meta, diag_default_key)
    diag_default = diag["categories"].get(diag_default_key)
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html", "xml"]), trim_blocks=True, lstrip_blocks=True)
    env.filters.update(score=f_score, num=f_num, md_dot=f_md_dot, md_date=f_md_date, full_date=f_full_date, weekday=f_weekday)

    # human-readable times (KST) for the "this week's GenRank run" badge
    def kst_text(iso: str | None) -> str:
        if not iso:
            return "—"
        try:
            d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d.astimezone(KST).strftime("%Y-%m-%d %H:%M KST")
        except Exception:
            return iso

    meta_view = {
        **meta,
        "fetched_at_kst": kst_text(meta.get("fetched_at")),
        "fetched_at_short": kst_text(meta.get("fetched_at"))[:16],
        "run_completed_kst": kst_text(meta.get("run_completed_at")),
        "run_started_kst": kst_text(meta.get("run_started_at")),
        "endpoints": meta.get("endpoints", []),
        "endpoint_paths": [e["path"] for e in meta.get("endpoints", [])],
        "total_api_calls": meta.get("total_api_calls"),
    }
    common = {"meta": meta_view, "site_base": site_base, "today": today, "next_edition_text": next_edition_text, "next_week_label": next_week_label, "total_items": len(item_views), "signals": summary, "findings": findings, "diag_default": diag_default, "diag_default_key": diag_default_key, "diag_brands_count": len(diag["brands"]), "diag_categories_count": len(diag["categories"])}

    def render(template_name: str, out_path: str, **ctx):
        html = env.get_template(template_name).render(**common, **ctx)
        full = os.path.join(DOCS, out_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(html)
        return full

    urls: list[tuple[str, str, str]] = []

    # ------------------------------------------------------------------ home
    sc_move = SCENARIOS[0]
    default_variants = {v["key"]: v["default"] for v in sc_move["variants"]}
    home_event = today + dt.timedelta(days=sc_move["default_offset_days"])
    home_plan = make_plan_view(sc_move, item_views, today, home_event, default_variants, meta)
    stats = {"items": len(item_views), "categories": len({it["category"] for sc in SCENARIOS for it in sc["items"]}), "questions": len(snap["questions"]), "api_calls": meta.get("total_api_calls"), "endpoints": len(meta.get("endpoints", []))}
    diag_options = []
    seen_opt = set()
    for o in [c["name"] for c in diag["categories"].values()] + [b["name"] for b in diag["brands"]]:
        if o not in seen_opt:
            seen_opt.add(o)
            diag_options.append(o)
    render("home.html", "index.html", root=".", canonical=f"{site_base}/", plan=home_plan, scenario=sc_move, stats=stats, all_items=[], diag_models=diag["models"], diag_options=diag_options)
    urls.append((f"{site_base}/", meta["week_start"], "1.0"))

    # -------------------------------------------------------------- scenarios
    for sc in SCENARIOS:
        vdef = {v["key"]: v["default"] for v in sc["variants"]}
        ev = today + dt.timedelta(days=sc["default_offset_days"])
        plan = make_plan_view(sc, item_views, today, ev, vdef, meta)
        all_items = []
        for it in sc["items"]:
            info = item_views.get(it["id"])
            if not info:
                continue
            all_items.append(
                {
                    "id": info["id"],
                    "name": info["name"],
                    "kind": info["kind"],
                    "dday": info["dday"],
                    "verdict_code": info["verdict_code"],
                    "verdict_short": info["verdict_short"],
                    "q_text": info["q_text"],
                    "cat_name": info["cat_name"],
                    "cat_url": info["cat_url"],
                    "leader_name": info["leader"]["name"],
                    "leader_score": f_score(info["leader"]["score"]),
                    "top3_names": ", ".join(t["name"] for t in info["top3"]),
                }
            )
        render("scenario.html", f"{sc['path']}/index.html", root="..", canonical=f"{site_base}/{sc['path']}/", scenario=sc, plan=plan, all_items=all_items)
        urls.append((f"{site_base}/{sc['path']}/", meta["week_start"], "0.9"))

    # ----------------------------------------------------------- item pages
    for sc in SCENARIOS:
        for it in sc["items"]:
            view = item_views.get(it["id"])
            if not view:
                continue
            cc = view["computed"]
            cat = snap["cats"][it["category"]]
            main_q = dict(snap["questions"].get(view["main_q_slug"]) or {})
            main_q["by_model"] = main_q.get("by_model", [])
            value_q = dict(snap["questions"].get(it["value_q"])) if it.get("value_q") and snap["questions"].get(it["value_q"]) else None
            if value_q:
                value_q["low_sample"] = bool(value_q.get("pick") and value_q["pick"]["low_sample"])
            ev = today + dt.timedelta(days=sc["default_offset_days"])
            it_ctx = {
                "item": it,
                "scenario": sc,
                "offset": it["offset"],
                "dday": C.dday_text(it["offset"]),
                "cat": cc,
                "cat_meta": {"questions": cat.get("questions"), "brands": cat.get("brands")},
                "cat_name": cat["name_ko"],
                "cat_key": it["category"],
                "cat_url": C.url_category(it["category"]),
                "edition_url": C.url_edition(it["category"], meta["week_code"]),
                "chart_svg": chart_svg(cc["chart_entities"], cc["weeks"]),
                "main_q": main_q,
                "value_q": value_q,
                "url_q_main": C.url_question(view["main_q_slug"]),
                "url_q_value": C.url_question(it["value_q"]) if it.get("value_q") else "",
                "top3_names": ", ".join(t["name"] for t in view["top3"]),
                "week_label": meta["week_label"],
                "week_start": meta["week_start"],
                "methodology": meta["methodology_version"],
                "default_event_date": ev.isoformat(),
            }
            render("item.html", f"items/{it['id']}/index.html", root="../..", canonical=f"{site_base}/items/{it['id']}/", noindex=False, it=it_ctx)
            urls.append((f"{site_base}/items/{it['id']}/", meta["week_start"], "0.8"))

    # ------------------------------------------------------------ items index
    groups = []
    for sc in SCENARIOS:
        entries = []
        for it in sc["items"]:
            info = item_views.get(it["id"])
            if not info:
                continue
            entries.append(
                {
                    "id": info["id"],
                    "name": info["name"],
                    "kind": info["kind"],
                    "dday": info["dday"],
                    "verdict_code": info["verdict_code"],
                    "verdict_short": info["verdict_short"],
                    "q_text": info["q_text"],
                    "cat_name": info["cat_name"],
                    "cat_url": info["cat_url"],
                    "top3_names": ", ".join(t["name"] for t in info["top3"]),
                }
            )
        groups.append({"scenario": sc, "entries": entries})
    render("items.html", "items/index.html", root="..", canonical=f"{site_base}/items/", groups=groups)
    urls.append((f"{site_base}/items/", meta["week_start"], "0.7"))

    # --------------------------------------------------------------- criteria
    render("criteria.html", "criteria/index.html", root="..", canonical=f"{site_base}/criteria/")
    urls.append((f"{site_base}/criteria/", meta["week_start"], "0.6"))

    # -------------------------------------------------------------------- 404
    render("404.html", "404.html", root=".", canonical=f"{site_base}/404.html", noindex=True)

    # ------------------------------------------------------------------ assets
    assets_out = os.path.join(DOCS, "assets")
    os.makedirs(assets_out, exist_ok=True)
    for name in os.listdir(STATIC):
        src = os.path.join(STATIC, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(assets_out, name))
    with open(os.path.join(assets_out, "data.js"), "w", encoding="utf-8") as fh:
        fh.write(build_data_js(snap, item_views, today, diag))

    # -------------------------------------------------------------- sitemap etc
    with open(os.path.join(DOCS, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        fh.write('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for loc, lastmod, prio in urls:
            fh.write(f"  <url><loc>{loc}</loc><lastmod>{lastmod}</lastmod><priority>{prio}</priority></url>\n")
        fh.write("</urlset>\n")
    with open(os.path.join(DOCS, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write("User-agent: *\nAllow: /\n\n")
        fh.write(f"Sitemap: {site_base}/sitemap.xml\n")
    with open(os.path.join(DOCS, ".nojekyll"), "w", encoding="utf-8") as fh:
        fh.write("")

    # ------------------------------------------------------------- OG images
    og_specs = [
        {"path": "og/home.png", "kicker": "AI 편향·역전 감시기 · 출처: GenRank.com", "title": "AI가 1위라고 말할 때,\n6곳 중 몇 곳이 정말 그랬나", "sub": f"{meta['week_label']} 원본 응답에서 찾은 사건 {findings['count']}건 · 3초 역전·분열 진단기 · D-day 결정표", "stamp": None, "week": meta["week_label"]},
        {"path": "og/move-in.png", "kicker": "이사·입주 D-day · 출처: GenRank.com", "title": "이사·입주 D-day 결정표", "sub": "16개 항목 · 입주 청소·인터넷·매트리스·침구·청소기·정수기…", "stamp": None, "week": meta["week_label"]},
        {"path": "og/puppy.png", "kicker": "강아지 첫 주 · 출처: GenRank.com", "title": "강아지 데려오는 날\n첫 주 결정표", "sub": "10개 항목 · 첫 사료·배변패드·장난감·하네스·영양제·동물병원…", "stamp": None, "week": meta["week_label"]},
        {"path": "og/items.png", "kicker": "품목 사전 · 출처: GenRank.com", "title": f"{len(item_views)}개 품목의 근거를\n한 곳에서", "sub": "공식 카테고리 순위 · 10주 흔들림 · AI별 답변 · 인용 원문", "stamp": None, "week": meta["week_label"]},
        {"path": "og/criteria.png", "kicker": "판정 기준 · 출처: GenRank.com", "title": "숫자는 어디서 왔고,\n판정은 어떻게 계산했나", "sub": "확정 · 비교 · 보류 — 규칙을 전부 공개합니다", "stamp": None, "week": meta["week_label"]},
    ]
    for sc in SCENARIOS:
        for it in sc["items"]:
            view = item_views.get(it["id"])
            if not view:
                continue
            og_specs.append(
                {
                    "path": f"og/items/{it['id']}.png",
                    "kicker": f"{sc['nav']} · {view['dday']} · AI 추천 1~3위 + 결정 판정",
                    "title": it["name"],
                    "sub": "1위 " + view["top3"][0]["name"] + "  ·  2위 " + view["top3"][1]["name"] + "  ·  3위 " + view["top3"][2]["name"],
                    "stamp": view["verdict_short"],
                    "stamp_code": view["verdict_code"],
                    "week": meta["week_label"],
                }
            )
    if not args.no_og:
        try:
            import make_og

            make_og.render_all(og_specs, DOCS, site_base.replace("https://", ""))
        except Exception as err:  # e.g. fonts missing on another machine
            print(f"[og] skipped: {err}", file=sys.stderr)

    print(f"built {len(urls)} pages + extras into {DOCS}", file=sys.stderr)
    print(f"home default plan: {home_event.isoformat()}, {len(home_plan['rows'])} items, counts {home_plan['counts']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
