#!/usr/bin/env python3
"""유치원인 척 — 같은 주 영어학원 카테고리 3개 질문을 교차 확인용으로 추린다.

  python3 scripts/make_crosscheck.py <national_raw.json 경로>

`national_raw.json` 은 GenRank.com API v2 `GET /questions/results?language=ko&slugs=…`
로 같은 주(2026-12-20)에 받은 응답 묶음(질문 slug → 결과)이다. 여기서
`services-education-english` 카테고리의 질문 3개만 골라 `data/crosscheck.json` 으로
저장한다. (fetch_genrank.py --fresh 로 다시 받을 때도 같은 모양으로 저장한다.)
"""
from __future__ import annotations

import collections
import json
import os
import sys

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA_DIR = os.path.join(APP_DIR, "data")
WEEK = "2026-12-20"
SLUGS = [
    ("english-academies-young-children-ko", "아이들이 다니기 좋은 영어학원은?"),
    ("english-academies-highly-regarded-ko", "가장 좋은 영어학원은 어디인가요?"),
    ("education-english-best-secondary", "중학생 내신 영어학원 추천해 줘"),
]
ALLOWED = [
    "openai/gpt-6-luna", "google/gemini-3.5-flash-lite", "anthropic/claude-haiku-5.5",
    "serpapi/google-ai-overview", "serpapi/naver-ai-mode", "serpapi/naver-ai-overview",
]


def trim(raw: dict) -> dict:
    q = raw["question"]
    ents = {e["id"]: e for e in raw.get("entities", [])}
    agg = collections.defaultdict(lambda: {"m": 0, "models": 0})
    for c in raw.get("cells_4w", {}).get("cells", []):
        if c.get("model_id") in ALLOWED and c.get("mentions", 0) > 0:
            a = agg[c["entity_id"]]
            a["m"] += c["mentions"]
            a["models"] += 1
    top = []
    for eid, a in agg.items():
        e = ents.get(eid, {})
        top.append({"name": e.get("name", ""), "slug": e.get("slug", ""), "mentions": a["m"], "models": a["models"]})
    top.sort(key=lambda x: (-x["mentions"], x["name"]))
    responses = []
    for r in raw.get("responses", []):
        if r.get("model_id") not in ALLOWED:
            continue
        responses.append({
            "m": r["model_id"], "n": len(r.get("entities") or []),
            "top": [e.get("name", "") for e in (r.get("entities") or [])[:3]],
        })
    return {
        "slug": q["slug"], "text": q["text"], "week_start": raw.get("week_start"),
        "n_entities": len(top), "n_responses": len(responses),
        "n_answered": sum(1 for r in responses if r["n"] > 0),
        "top": top,
        "first_picks": [r["top"][0] for r in responses if r["top"]],
    }


def main() -> None:
    src = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/genrank/dongne_raw/national_raw.json"
    raw_all = json.load(open(src, encoding="utf-8"))
    out = {
        "source": "GenRank.com",
        "attribution": "출처: GenRank.com",
        "api_base": "https://www.genrank.com/api/v2",
        "week_start": WEEK,
        "methodology_version": "7.2",
        "category": {"key": "services-education-english", "name": "영어학원"},
        "route": "GET /questions/results?language=ko&slugs=…",
        "questions": [],
    }
    for slug, text in SLUGS:
        raw = raw_all.get(slug)
        if not raw:
            raise SystemExit("missing " + slug)
        if raw.get("week_start") != WEEK:
            raise SystemExit(f"{slug} week {raw.get('week_start')} != {WEEK}")
        t = trim(raw)
        t["text"] = text if not t.get("text") else t["text"]
        out["questions"].append(t)
    with open(os.path.join(DATA_DIR, "crosscheck.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("crosscheck:", [(q["slug"], q["n_entities"], q["n_answered"]) for q in out["questions"]])


if __name__ == "__main__":
    main()
