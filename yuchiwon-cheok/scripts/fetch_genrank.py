#!/usr/bin/env python3
"""유치원인 척 — GenRank.com API v2 수집.

'어린이집 및 유치원'(services-care-childcare) 카테고리의 질문 15개 응답을
GenRank.com API v2 에서 받아 다듬어 `data/fetched.json` 에 저장한다.

  GENRANK_API_KEY=... python3 scripts/fetch_genrank.py [--fresh]

- 인증: Authorization: Bearer $GENRANK_API_KEY — 키는 환경변수에서만 읽는다.
- 호출 경로: GET /runs · /models · /categories · /categories/{key}/questions ·
  /questions/results?slugs=…(50개씩)  → 5개 경로, 5회 호출
- 호출 간 2.15초, 429/503 은 Retry-After 로 최대 5회 재시도. 캐시는
  GENRANK_CACHE_DIR(기본 /tmp/genrank_yuchiwon_cache)에 sha1 파일명으로.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://www.genrank.com/api/v2"
LANGUAGE = "ko"
CATEGORY_KEY = "services-care-childcare"
# 교차 확인 — 같은 주 영어학원 카테고리(services-education-english) 질문 3개.
# slug 3개는 GET /categories/services-education-english/questions 목록에서 고른 값이다.
CROSSCHECK_SLUGS = [
    ("english-academies-young-children-ko", "아이들이 다니기 좋은 영어학원은?"),
    ("english-academies-highly-regarded-ko", "가장 좋은 영어학원은 어디인가요?"),
    ("education-english-best-secondary", "중학생 내신 영어학원 추천해 줘"),
]
CROSSCHECK_CATEGORY = {"key": "services-education-english", "name": "영어학원"}
CROSSCHECK_ALLOWED: set[str] = set()

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CACHE_DIR = os.environ.get("GENRANK_CACHE_DIR", "/tmp/genrank_yuchiwon_cache")

MODEL_KO = {
    "openai/gpt-6-luna": "GPT-6 Luna",
    "google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
    "serpapi/google-ai-overview": "Google AI 개요",
    "serpapi/naver-ai-mode": "네이버 AI탭",
    "serpapi/naver-ai-overview": "네이버 AI 브리핑",
}

ASK_RE = None  # 아래 _is_askback 에서 컴파일 (한글 정규식)


def _model_short(model_id: str) -> str:
    if model_id in MODEL_KO:
        return MODEL_KO[model_id]
    tail = model_id.split("/")[-1]
    return tail.replace("-", " ").title()


def _is_askback(text: str, n_entities: int) -> bool:
    """되묻기: 이름을 댄 곳 0 + 260자 미만 + 조건 요청 표현."""
    import re
    if n_entities > 0:
        return False
    t = (text or "").strip()
    if len(t) >= 260:
        return False
    return bool(re.search(r"(어느\s*(지역|동네|도시)|어디서|어디에|알려\s*주시|예산|차종|날짜\s*알려|분야|기준으로)", t))


def _clean(text: str, n: int = 96) -> str:
    t = " ".join((text or "").split())
    return t[:n] + ("…" if len(t) > n else "")


CALL_LOG: list[str] = []


def api_get(path: str, *, fresh: bool = False) -> dict:
    """GET $API_BASE<path>. JSON 캐시(sha1) + Retry-After 재시도."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    ck = hashlib.sha1(path.encode("utf-8")).hexdigest() + ".json"
    cp = os.path.join(CACHE_DIR, ck)
    if not fresh and os.path.exists(cp):
        with open(cp, "r", encoding="utf-8") as f:
            return json.load(f)
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경변수가 없습니다. 키는 환경변수로만 읽습니다.")
    url = API_BASE + path
    last_err = None
    for attempt in range(5):
        time.sleep(2.15)
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + key,
            "Accept": "application/json",
            "User-Agent": "yuchiwon-cheok/1.0 (GenRank API v2 client)",
        })
        try:
            with urllib.request.urlopen(req, timeout=40) as res:
                data = json.loads(res.read().decode("utf-8"))
            CALL_LOG.append(path.split("?")[0])
            with open(cp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            return data
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 503):
                ra = e.headers.get("Retry-After")
                wait = float(ra) if ra and ra.replace(".", "", 1).isdigit() else 5.0 * (attempt + 1)
                wait = max(1.0, min(wait, 60.0))
                print(f"  HTTP {e.code} — {wait:.0f}s 뒤 재시도 ({attempt + 1}/5)", file=sys.stderr)
                time.sleep(wait)
                continue
            raise SystemExit(f"API 오류 HTTP {e.code}: {path}")
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(2.0 * (attempt + 1))
    raise SystemExit(f"API 요청 실패(재시도 5회): {path} — {last_err}")


def trim_question(r: dict, models_allowed: set[str]) -> dict:
    q = r["question"]
    names = {e["id"]: e for e in r.get("entities", [])}
    agg = collections.defaultdict(lambda: {"mentions": 0, "mr": [], "models": []})
    for c in r.get("cells_4w", {}).get("cells", []):
        if c.get("model_id") not in models_allowed:
            continue
        if c.get("mentions", 0) > 0:
            a = agg[c["entity_id"]]
            a["mentions"] += c["mentions"]
            if c.get("mean_rank") is not None:
                a["mr"].append(c["mean_rank"])
            a["models"].append(c["model_id"])
    top = []
    for eid, a in agg.items():
        e = names.get(eid, {})
        top.append({
            "name": e.get("name", ""),
            "slug": e.get("slug", ""),
            "mentions": a["mentions"],
            "models": len(a["models"]),
            "mr": round(sum(a["mr"]) / len(a["mr"]), 1) if a["mr"] else None,
        })
    top.sort(key=lambda x: (-x["mentions"], x["mr"] if x["mr"] is not None else 99, x["name"]))
    responses = []
    for res in r.get("responses", []):
        if res["model_id"] not in models_allowed:
            continue
        t = res.get("response_text") or ""
        ents = res.get("entities") or []
        responses.append({
            "m": res["model_id"],
            "short": _model_short(res["model_id"]),
            "n": len(ents),
            "top": [e["name"] for e in ents[:3]],
            "quote": _clean(t, 120),
            "ask": _is_askback(t, len(ents)),
            "len": len(t),
        })
    return {
        "slug": q["slug"],
        "text": q["text"],
        "intent": q.get("intent"),
        "week_start": r.get("week_start"),
        "top": top,
        "responses": responses,
        "n_entities": len(agg),
        "n_answered": sum(1 for x in responses if x["n"] > 0),
        "n_ask": sum(1 for x in responses if x["ask"]),
    }


def trim_academy(raw: dict, text_fallback: str) -> dict:
    """영어학원 질문 하나 — 교차 확인용(같은 cells_4w·6개 모델 기준)."""
    q = raw["question"]
    ents = {e["id"]: e for e in raw.get("entities", [])}
    agg = collections.defaultdict(lambda: {"m": 0, "models": 0})
    for c in raw.get("cells_4w", {}).get("cells", []):
        if c.get("model_id") in CROSSCHECK_ALLOWED and c.get("mentions", 0) > 0:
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
        if r.get("model_id") not in CROSSCHECK_ALLOWED:
            continue
        responses.append({
            "m": r["model_id"], "n": len(r.get("entities") or []),
            "top": [e.get("name", "") for e in (r.get("entities") or [])[:3]],
        })
    return {
        "slug": q["slug"], "text": q["text"] or text_fallback, "week_start": raw.get("week_start"),
        "n_entities": len(top), "n_responses": len(responses),
        "n_answered": sum(1 for r in responses if r["n"] > 0),
        "top": top,
        "first_picks": [r["top"][0] for r in responses if r["top"]],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--out", default=os.path.join(APP_DIR, "data"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    runs = api_get(f"/runs?language={LANGUAGE}&weeks=4", fresh=args.fresh)
    latest = [r for r in runs.get("runs", runs.get("data", []))
              if r.get("status") == "completed" and r.get("language") in (LANGUAGE, None)][0]
    models_doc = api_get(f"/models?language={LANGUAGE}", fresh=args.fresh)
    models = []
    for m in models_doc.get("models", models_doc.get("data", [])):
        models.append({
            "id": m.get("model_id") or m.get("id"),
            "name": m.get("name"),
            "short": _model_short(m.get("model_id") or m.get("id")),
            "weight": m.get("weight"),
        })
    models.sort(key=lambda x: -(x.get("weight") or 0))
    allowed = {m["id"] for m in models}
    global CROSSCHECK_ALLOWED
    CROSSCHECK_ALLOWED = allowed

    cats = api_get(f"/categories?language={LANGUAGE}&limit=1000", fresh=args.fresh)
    cat_meta = None
    for c in cats.get("categories", cats.get("data", [])):
        if c.get("key") == CATEGORY_KEY:
            cat_meta = c
            break
    if not cat_meta:
        raise SystemExit(f"카테고리 {CATEGORY_KEY} 를 찾지 못했습니다.")

    qdoc = api_get(f"/categories/{CATEGORY_KEY}/questions?language={LANGUAGE}", fresh=args.fresh)
    qlist = qdoc.get("questions", qdoc.get("data", []))
    qmeta = {q["slug"]: {"score": q.get("score"), "intent": q.get("intent")} for q in qlist}
    slugs = [q["slug"] for q in qlist]

    results = {}
    for i in range(0, len(slugs), 50):
        chunk = slugs[i:i + 50]
        qs = urllib.parse.urlencode({"language": LANGUAGE, "slugs": ",".join(chunk)})
        res = api_get(f"/questions/results?{qs}", fresh=args.fresh)
        items = res.get("results", res.get("data", []))
        for it in items:
            results[it["question"]["slug"]] = it

    questions = []
    for sl in slugs:
        r = results.get(sl)
        if not r:
            continue
        t = trim_question(r, allowed)
        t["score"] = qmeta.get(sl, {}).get("score")
        if not t.get("intent"):
            t["intent"] = qmeta.get(sl, {}).get("intent")
        questions.append(t)

    # 교차 확인 — 같은 주 영어학원 질문 3개 (같은 /questions/results 경로, 1회 더 호출)
    cc_slugs = [sl for sl, _ in CROSSCHECK_SLUGS]
    cq = urllib.parse.urlencode({"language": LANGUAGE, "slugs": ",".join(cc_slugs)})
    cc_res = api_get(f"/questions/results?{cq}", fresh=args.fresh)
    cc_map = {it["question"]["slug"]: it for it in cc_res.get("results", cc_res.get("data", []))}
    cc_questions = []
    for sl, fallback in CROSSCHECK_SLUGS:
        raw = cc_map.get(sl)
        if raw and raw.get("week_start") == week_start:
            cc_questions.append(trim_academy(raw, fallback))
    crosscheck = {
        "source": "GenRank.com",
        "attribution": "출처: GenRank.com",
        "api_base": API_BASE,
        "week_start": week_start,
        "methodology_version": latest.get("methodology_version") or "7.2",
        "category": CROSSCHECK_CATEGORY,
        "route": "GET /questions/results?language=ko&slugs=…",
        "questions": cc_questions,
    }
    with open(os.path.join(args.out, "crosscheck.json"), "w", encoding="utf-8") as f:
        json.dump(crosscheck, f, ensure_ascii=False, separators=(",", ":"))

    week_start = latest["week_start"]
    fetched = {
        "meta": {
            "source": "GenRank.com",
            "attribution": "출처: GenRank.com",
            "api_base": API_BASE,
            "api_version": "v2",
            "language": LANGUAGE,
            "week_start": week_start,
            "methodology_version": latest.get("methodology_version") or "7.2",
            "run_id": latest.get("id") or latest.get("run_id"),
            "run_status": latest.get("status"),
            "run_completed_at": latest.get("completed_at"),
            "generated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds"),
            "next_week_start": (dt.date.fromisoformat(week_start) + dt.timedelta(days=7)).isoformat(),
            "endpoints": [
                {"method": "GET", "path": "/runs", "params": f"language={LANGUAGE}&weeks=4", "used_for": "최신 완료 한국어 에디션(측정 주·run 상태)"},
                {"method": "GET", "path": "/models", "params": f"language={LANGUAGE}", "used_for": "6개 AI 서비스·가중치"},
                {"method": "GET", "path": "/categories", "params": f"language={LANGUAGE}&limit=1000", "used_for": "카테고리 이름"},
                {"method": "GET", "path": f"/categories/{CATEGORY_KEY}/questions", "params": f"language={LANGUAGE}", "used_for": "‘어린이집 및 유치원’ 질문 15개 목록(질문 원문·검색 점수·의도)"},
                {"method": "GET", "path": "/questions/results", "params": f"language={LANGUAGE}&slugs=…(50개씩)", "used_for": "질문 15개의 응답 원문·이름 댄 엔티티·4주 셀 → ‘유치원 이름 vs 학원 이름’ 분류와 발견"},
            ],
            "api_calls": 5 + max(1, (len(slugs) + 49) // 50),
        },
        "models": models,
        "category": {"key": CATEGORY_KEY, "name": "어린이집 및 유치원", "genrank_name": cat_meta.get("name_ko") or cat_meta.get("name") or ""},
        "questions": questions,
    }
    out = os.path.join(args.out, "fetched.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(fetched, f, ensure_ascii=False, separators=(",", ":"))
    print(f"saved {out} — questions {len(questions)} · week {week_start}")


if __name__ == "__main__":
    main()
