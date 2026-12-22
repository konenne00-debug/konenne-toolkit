#!/usr/bin/env python3
"""Fetch every GenRank.com API v2 response this service uses and write data/snapshot.json.

This is the real API v2 caller of D-day 결정표. The static site (docs) reads the
snapshot this script writes; run it again each week when a new Korean edition is
completed (the included GitHub Actions workflow `.github/workflows/update-dday-genrank.yml`
does that every Monday 07:00 KST).

Usage:
    GENRANK_API_KEY=... python3 scripts/fetch_genrank.py [--fresh]

- Auth: `Authorization: Bearer $GENRANK_API_KEY` — the key is read from the
  environment only and is never written to the snapshot, logs, or the site.
- Step 1: GET /runs?language=ko&weeks=4 → latest `status=completed` national edition.
- Step 2: GET /models, GET /categories (names, question/brand counts).
- Step 3: for each of the 26 categories in scripts/scenarios.py:
      GET /categories/{key}/rankings?language=ko&limit=12
      GET /categories/{key}/history?language=ko&weeks=12&top=10
      GET /categories/{key}/matrix?language=ko&limit=8
      GET /categories/{key}/citations?language=ko&limit=8&urls=2
      GET /categories/{key}/questions?language=ko&limit=20
- Step 4: for each of the 47 question slugs used by the items:
      GET /questions/{slug}/results?language=ko
- Output: data/snapshot.json (public index data + meta.endpoints ledger with the
  edition week, run status, generation time and every endpoint path called).

Calls are spaced 2.05 s apart (hackathon key: 30/min) and cached on disk
(GENRANK_CACHE_DIR, default: system temp dir) so a rebuild does not spend quota.
429/503 responses are retried with Retry-After up to 4 times.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from genrank_client import GenRankClient  # noqa: E402
from scenarios import LANGUAGE, all_categories, all_questions  # noqa: E402

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_PATH = os.path.join(APP_DIR, "data", "snapshot.json")
KST = dt.timezone(dt.timedelta(hours=9))


def week_number(week_start: str) -> int:
    """GenRank.com edition week number (2026-12-20 -> 2026-52, 2025-12-28 -> 2026-01)."""
    d = dt.date.fromisoformat(week_start)
    jan1 = dt.date(d.year, 1, 1)
    # the Sunday on or before Jan 1 starts week 1 of that year
    start = jan1 - dt.timedelta(days=(jan1.weekday() + 1) % 7)
    return (d - start).days // 7 + 1


def week_label(week_start: str) -> str:
    n = week_number(week_start)
    return f"{week_start[:4]}년 {n}주차"


def week_code(week_start: str) -> str:
    return f"{week_start[:4]}-{week_number(week_start):02d}"


def trim_rankings(data: dict, limit: int = 12) -> dict:
    rows = [
        {
            "id": r["id"],
            "slug": r["slug"],
            "name": r["name"],
            "rank": r["rank"],
            "score": r["score"],
            "previous_rank": r.get("previous_rank"),
        }
        for r in data.get("rankings", [])[:limit]
    ]
    return {
        "week_start": data.get("week_start"),
        "previous_week": data.get("previous_week"),
        "methodology_version": data.get("methodology_version"),
        "total": data.get("total"),
        "rankings": rows,
    }


def trim_history(data: dict, top: int = 10) -> dict:
    weeks = [w["week_start"] for w in data.get("weeks", [])]
    entities = [
        {"id": e["id"], "slug": e["slug"], "name": e["name"], "current_rank": e["current_rank"]}
        for e in data.get("entities", [])[:top]
    ]
    keep = {e["id"] for e in entities}
    points: dict[str, list] = {}
    for p in data.get("points", []):
        if p["entity_id"] in keep:
            points.setdefault(p["entity_id"], []).append(
                {"week_start": p["week_start"], "rank": p["rank"], "score": p["score"]}
            )
    return {"weeks": weeks, "entities": entities, "points": points}


def trim_matrix(data: dict, limit: int = 8) -> dict:
    surfaces = [
        {"model_id": s["model_id"], "name": s["name"], "role": s.get("role"), "weight": s.get("weight")}
        for s in data.get("surfaces", [])
    ]
    rows = []
    for r in data.get("rows", [])[:limit]:
        rows.append(
            {
                "id": r["id"],
                "slug": r["slug"],
                "name": r["name"],
                "rank": r.get("rank"),
                "cells": [{"model_id": c["model_id"], "trials": c["trials"], "mentions": c["mentions"]} for c in r.get("cells", [])],
                "total": r.get("total"),
            }
        )
    return {"window": data.get("window"), "surfaces": surfaces, "rows": rows}


def trim_citations(data: dict, urls: int = 2) -> dict:
    domains = []
    for d in data.get("domains", [])[:8]:
        domains.append(
            {
                "domain": d["domain"],
                "type": d["type"],
                "responses": d["responses"],
                "questions": d["questions"],
                "models": d["models"],
                "urls": [
                    {"url": u["url"], "title": (u.get("title") or "")[:140], "responses": u["responses"]}
                    for u in (d.get("urls") or [])[:urls]
                ],
            }
        )
    types = []
    for t in data.get("types", []):
        types.append(
            {
                "type": t["type"],
                "responses": sum(b.get("responses", 0) for b in t.get("by_model", [])),
            }
        )
    types.sort(key=lambda x: -x["responses"])
    return {
        "week_start": data.get("week_start"),
        "weeks": data.get("weeks", [])[:4],
        "domains": domains,
        "types": types,
    }


def trim_questions(data: dict, limit: int = 12) -> list[dict]:
    """Questions the API lists for a category (slug, text, intent, topic, rank score)."""
    out = []
    for q in (data.get("questions") or [])[:limit]:
        out.append(
            {
                "slug": q.get("slug"),
                "text": q.get("text"),
                "intent": q.get("intent"),
                "topic": q.get("topic"),
                "score": (q.get("rank") or {}).get("score"),
            }
        )
    return out


def trim_question_results(data: dict) -> dict:
    q = data.get("question", {})
    models = [
        {
            "model_id": m["model_id"],
            "name": m["name"],
            "provider": m.get("provider"),
            "weight": m.get("weight"),
            "web_search": m.get("web_search"),
        }
        for m in data.get("models", [])
    ]
    names = {e["id"]: e["name"] for e in data.get("entities", [])}
    slugs = {e["id"]: e["slug"] for e in data.get("entities", [])}

    # 4-week cells: raw mention counts from the API (never re-weighted)
    agg: dict[str, dict] = {}
    trials_by_model: dict[str, int] = {}
    for c in data.get("cells_4w", {}).get("cells", []):
        eid = c["entity_id"]
        a = agg.setdefault(eid, {"mentions": 0, "by_model": {}, "rank_sum": 0.0, "rank_mentions": 0})
        m = c.get("mentions") or 0
        a["mentions"] += m
        a["by_model"][c["model_id"]] = m
        if m:
            mr = c.get("mean_rank")
            if mr is not None:
                a["rank_sum"] += mr * m
                a["rank_mentions"] += m
        trials_by_model[c["model_id"]] = max(trials_by_model.get(c["model_id"], 0), c.get("trials") or 0)
    total_trials = sum(trials_by_model.values())

    rows = []
    for eid, a in agg.items():
        if a["mentions"] <= 0:
            continue
        rows.append(
            {
                "id": eid,
                "slug": slugs.get(eid, ""),
                "name": names.get(eid, ""),
                "mentions": a["mentions"],
                "models_mentioned": sum(1 for v in a["by_model"].values() if v > 0),
                "mean_rank": round(a["rank_sum"] / a["rank_mentions"], 1) if a["rank_mentions"] else None,
            }
        )
    rows.sort(key=lambda r: (-r["mentions"], r["mean_rank"] if r["mean_rank"] is not None else 999, r["name"]))

    by_model = []
    responses = {r["model_id"]: r for r in data.get("responses", [])}
    for m in models:
        r = responses.get(m["model_id"], {})
        cit_count: dict[str, int] = {}
        cit_domains = []
        for c in r.get("citations") or []:
            d = c.get("domain") or ""
            if d and d not in cit_count:
                cit_count[d] = 0
                cit_domains.append(d)
            if d:
                cit_count[d] += 1
        by_model.append(
            {
                "model_id": m["model_id"],
                "name": m["name"],
                "provider": m["provider"],
                "weight": m["weight"],
                "status": r.get("status"),
                "entities": [
                    {"name": e["name"], "slug": e.get("slug"), "rank": e.get("rank")}
                    for e in (r.get("entities") or [])[:5]
                ],
                "citation_domains": cit_domains[:4],
                "citation_count": len(r.get("citations") or []),
            }
        )

    # citations aggregated across this week's answers
    cit_map: dict[str, dict] = {}
    for m in models:
        r = responses.get(m["model_id"], {})
        for c in r.get("citations") or []:
            url = c.get("url") or ""
            if not url:
                continue
            item = cit_map.setdefault(
                url,
                {
                    "url": url,
                    "domain": c.get("domain") or "",
                    "title": (c.get("title") or "")[:140],
                    "count": 0,
                    "models": [],
                },
            )
            item["count"] += 1
            if m["name"] not in item["models"]:
                item["models"].append(m["name"])
    citations = sorted(cit_map.values(), key=lambda x: (-x["count"], x["domain"]))[:10]

    return {
        "slug": q.get("slug"),
        "text": q.get("text"),
        "intent": q.get("intent"),
        "week_start": data.get("week_start"),
        "methodology_version": data.get("methodology_version"),
        "window": data.get("cells_4w", {}).get("from_week"),
        "total_trials": total_trials,
        "top": rows[:10],
        "by_model": by_model,
        "citations": citations,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="ignore the on-disk cache and call the API again")
    args = ap.parse_args()

    client = GenRankClient(fresh=args.fresh)
    started = time.time()

    runs = client.get("/runs", {"language": LANGUAGE, "weeks": 4})
    completed = [r for r in runs.get("runs", []) if r.get("status") == "completed" and r.get("scope") == "national"]
    if not completed:
        raise SystemExit("No completed national run found in /runs")
    latest = completed[0]
    week_start = latest["week_start"]
    prev_week = completed[1]["week_start"] if len(completed) > 1 else None

    models_resp = client.get("/models", {"language": LANGUAGE})
    models = [
        {"model_id": m["model_id"], "name": m["name"], "provider": m.get("provider"), "weight": m.get("weight"), "web_search": m.get("web_search"), "collection": m.get("collection")}
        for m in models_resp.get("models", [])
    ]

    cat_resp = client.get("/categories", {"language": LANGUAGE, "limit": 1000})
    cat_index = {
        c["key"]: {
            "key": c["key"],
            "name_ko": c["name_ko"],
            "name_en": c.get("name_en"),
            "parent_key": c.get("parent_key"),
            "level": c.get("level"),
            "questions": c.get("questions"),
            "brands": c.get("brands"),
        }
        for c in cat_resp.get("categories", [])
    }

    cats: dict[str, dict] = {}
    for i, key in enumerate(all_categories(), 1):
        print(f"[{i}/{len(all_categories())}] category {key}", file=sys.stderr)
        rankings = client.get(f"/categories/{key}/rankings", {"language": LANGUAGE, "limit": 12})
        history = client.get(f"/categories/{key}/history", {"language": LANGUAGE, "weeks": 12, "top": 10})
        matrix = client.get(f"/categories/{key}/matrix", {"language": LANGUAGE, "limit": 8})
        citations = client.get(f"/categories/{key}/citations", {"language": LANGUAGE, "limit": 8, "urls": 2})
        questions_cat = client.get(f"/categories/{key}/questions", {"language": LANGUAGE, "limit": 20})
        meta_ = cat_index.get(key) or {
            "key": key,
            "name_ko": rankings.get("category", {}).get("name_ko"),
            "name_en": rankings.get("category", {}).get("name_en"),
            "parent_key": None,
            "level": rankings.get("category", {}).get("level"),
            "questions": None,
            "brands": None,
        }
        cats[key] = {
            **meta_,
            "week_start": rankings.get("week_start"),
            "previous_week": rankings.get("previous_week"),
            "methodology_version": rankings.get("methodology_version"),
            "rankings_total": rankings.get("total"),
            "rankings": trim_rankings(rankings, 12),
            "history": trim_history(history, 10),
            "matrix": trim_matrix(matrix, 8),
            "citations": trim_citations(citations, 2),
            "questions": trim_questions(questions_cat, 12),
            "questions_total": questions_cat.get("total"),
        }

    qres: dict[str, dict] = {}
    slugs = all_questions()
    for i, slug in enumerate(slugs, 1):
        print(f"[{i}/{len(slugs)}] question {slug}", file=sys.stderr)
        data = client.get(f"/questions/{slug}/results", {"language": LANGUAGE})
        qres[slug] = trim_question_results(data)

    # endpoint ledger for the meta block: template -> number of requests made
    endpoint_calls: dict[str, int] = {}
    for path, n in client.calls.items():
        if path.startswith("/categories/") and path.count("/") == 3:
            parts = path.split("/")  # ['', 'categories', key, action]
            tpl = f"/categories/{{key}}/{parts[3]}"
        elif path.startswith("/questions/") and path.endswith("/results"):
            tpl = "/questions/{slug}/results"
        else:
            tpl = path
        endpoint_calls[tpl] = endpoint_calls.get(tpl, 0) + n
    endpoint_order = [
        ("/runs", "language=ko&weeks=4", "latest completed Korean edition + run status"),
        ("/models", "language=ko", "6 AI services, providers, weights"),
        ("/categories", "language=ko&limit=1000", "category names, question/brand counts"),
        ("/categories/{key}/rankings", "language=ko&limit=12", "official category ranking, score, previous_rank"),
        ("/categories/{key}/history", "language=ko&weeks=12&top=10", "weekly rank history → streak, volatility, risers"),
        ("/categories/{key}/matrix", "language=ko&limit=8", "4-week mentions for each of the 6 AI services → consensus"),
        ("/categories/{key}/citations", "language=ko&limit=8&urls=2", "cited domains/urls/types → source concentration"),
        ("/categories/{key}/questions", "language=ko&limit=20", "question list for the category"),
        ("/questions/{slug}/results", "language=ko", "this week's answers per service, cells_4w, citations"),
    ]
    endpoints = [
        {"method": "GET", "path": path, "params": params, "calls": endpoint_calls.get(path, 0), "used_for": used}
        for path, params, used in endpoint_order
    ]

    snapshot = {
        "meta": {
            "source": "GenRank.com",
            "attribution": "출처: GenRank.com",
            "api_base": "https://www.genrank.com/api/v2",
            "api_version": runs.get("meta", {}).get("api_version", "v2"),
            "generated_by": "dday-decision/scripts/fetch_genrank.py",
            "run_id": latest.get("id"),
            "run_status": latest.get("status"),
            "run_started_at": latest.get("started_at"),
            "endpoints": endpoints,
            "total_api_calls": sum(endpoint_calls.values()),
            "language": LANGUAGE,
            "week_start": week_start,
            "week_label": week_label(week_start),
            "week_code": week_code(week_start),
            "previous_week": prev_week,
            "methodology_version": runs.get("meta", {}).get("methodology_version") or latest.get("methodology_version"),
            "fetched_at": dt.datetime.now(KST).isoformat(timespec="seconds"),
            "run_completed_at": latest.get("completed_at"),
            "questions_total": latest.get("questions_total"),
            "runs": [
                {
                    "week_start": r["week_start"],
                    "week_label": week_label(r["week_start"]),
                    "status": r["status"],
                    "questions_total": r.get("questions_total"),
                    "completed_at": r.get("completed_at"),
                }
                for r in runs.get("runs", [])[:4]
            ],
        },
        "models": models,
        "categories": cat_index,
        "cats": cats,
        "questions": qres,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(snapshot, fh, ensure_ascii=False, separators=(",", ":"))
    size_kb = os.path.getsize(OUT_PATH) / 1024
    print(f"snapshot written: {OUT_PATH} ({size_kb:.0f} KB) in {time.time() - started:.0f}s; {client.stats()}", file=sys.stderr)
    print(f"week: {snapshot['meta']['week_label']} ({week_start}), methodology {snapshot['meta']['methodology_version']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
