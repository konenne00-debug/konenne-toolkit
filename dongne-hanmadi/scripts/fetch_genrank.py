#!/usr/bin/env python3
"""동네 한 마디 — GenRank.com API v2 실제 호출 스크립트.

이 스크립트가 GenRank.com API v2 에 실제로 요청을 보내고, 받은 응답을 다듬어
`data/fetched.json` 에 저장한다. 이어서 `scripts/compute.py` 가 그 파일에서
`data/snapshot.json`·`data/regional.json`·`data/regions_index.json` 을 만든다.
정적 사이트는 그 파일들만 읽는다 (브라우저는 GenRank API 를 부르지 않는다).

Usage:
    GENRANK_API_KEY=... python3 scripts/fetch_genrank.py [--fresh]

- 인증: `Authorization: Bearer $GENRANK_API_KEY` — 키는 환경변수에서만 읽고
  스냅샷·로그·화면 어디에도 쓰지 않는다.
- 호출(엔드포인트 6종):
    1. GET /runs?language=ko&weeks=4                    → 완료된 최신 한국어 에디션
    2. GET /models?language=ko                          → 6개 AI 서비스·가중치
    3. GET /regions?language=ko                         → 84개 지역
    4. GET /categories?language=ko&limit=1000           → 카테고리 이름
    5. GET /categories/{key}/questions?language=ko      → 업종별 전국 질문 목록(32회)
    6. GET /questions/results?language=ko&slugs=...     → 질문별 응답·엔티티·4주 셀
       (전국 질문 266개 + 동네 미용실 질문 25개, 50개씩 묶음 호출)
- 호출 간격 2.15초 (분당 30건 한도), 캐시는 GENRANK_CACHE_DIR(기본: /tmp/genrank_dongne_cache)
  에 sha1 파일명으로 저장. 429/503 은 Retry-After 로 최대 5회 재시도.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from categories import CATEGORIES, KEYS, LANGUAGE  # noqa: E402

API_BASE = "https://www.genrank.com/api/v2"
APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA_DIR = os.path.join(APP_DIR, "data")
CACHE_DIR = os.environ.get("GENRANK_CACHE_DIR", "/tmp/genrank_dongne_cache")
KST = dt.timezone(dt.timedelta(hours=9))
MIN_INTERVAL = 2.15

# API의 model_id → 화면에 쓸 이름. models 응답의 name/provider/weight 도 함께 저장한다.
MODEL_KO = {
    "openai/gpt-6-luna": {"short": "GPT-6 Luna", "ko": "GPT-6 Luna"},
    "serpapi/naver-ai-overview": {"short": "네이버 AI 브리핑", "ko": "네이버 AI 브리핑"},
    "anthropic/claude-haiku-5.5": {"short": "Claude Haiku 5.5", "ko": "Claude Haiku 5.5"},
    "google/gemini-3.5-flash-lite": {"short": "Gemini 3.5 Flash-Lite", "ko": "Gemini 3.5 Flash-Lite"},
    "serpapi/google-ai-overview": {"short": "Google AI 개요", "ko": "Google AI 개요"},
    "serpapi/naver-ai-mode": {"short": "네이버 AI탭", "ko": "네이버 AI탭"},
}
# 질문에 '지역이 없어' 되묻는 것으로 관찰된 응답을 고르는 기준:
# 260자 미만 + 엔티티 0개 + 물음표/지역·예산 등 요청 표현.
ASK_RE = re.compile(
    r"(어느\s*(지역|동네|도시|시|구)|어디(서|인가요|세요)|알려\s*(주시|주세요|주시면)|"
    r"지역을?\s*알려|말씀해\s*주|어떤\s*(지역|제품|상황|용도)|예산|차종|날짜.*알려)"
)

# 이번 호(제52호)에 동네별 페이지로 여는 25개 동네 — 서울 23개 구 · 부산 해운대 · 성남 분당
REGION_SLUGS = [
    "seoul-dobong", "seoul-dongdaemun", "seoul-dongjak", "seoul-gangbuk", "seoul-gangdong",
    "seoul-gangnam", "seoul-gangseo", "seoul-geumcheon", "seoul-guro", "seoul-gwanak",
    "seoul-gwangjin", "seoul-jongno", "seoul-jung", "seoul-jungnang", "seoul-mapo",
    "seoul-nowon", "seoul-seocho", "seoul-seodaemun", "seoul-seongdong", "seoul-songpa",
    "seoul-yangcheon", "seoul-yeongdeungpo", "seoul-yongsan", "busan-haeundae", "gg-bundang",
]

_LAST_CALL = [0.0]

# 응답 원문에 이 말이 나왔는지 세는 낱말 (지역 미용실 답변 150개에서 무엇을 말했나)
KW_TERMS = ["영업시간", "전화", "주차", "가격", "예약", "할인", "후기", "리뷰", "환불", "취소"]


def _now_iso() -> str:
    return dt.datetime.now(KST).isoformat(timespec="seconds")


def _cache_path(path: str) -> str:
    return os.path.join(CACHE_DIR, hashlib.sha1(path.encode("utf-8")).hexdigest() + ".json")


def api_get(path: str, ledger: list, *, fresh: bool = False, bump: bool = True) -> dict:
    """GET {API_BASE}{path} with Bearer key from env, disk cache, 429/503 retry."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    fn = _cache_path(path)
    if not fresh and os.path.exists(fn):
        try:
            with open(fn, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경변수가 없습니다. 키는 환경변수로만 읽습니다.")
    last_err = None
    for attempt in range(5):
        wait = MIN_INTERVAL - (time.time() - _LAST_CALL[0])
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(
            API_BASE + path,
            headers={
                "Authorization": "Bearer " + key,
                "User-Agent": "dongne-hanmadi/1.0 (GenRank contest entry 0382)",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.load(r)
            _LAST_CALL[0] = time.time()
            if bump:
                ledger.append(path.split("?")[0])
            with open(fn, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            _LAST_CALL[0] = time.time()
            return data
        except urllib.error.HTTPError as e:
            _LAST_CALL[0] = time.time()
            last_err = e
            if e.code in (429, 503):
                ra = e.headers.get("Retry-After")
                wait_s = int(ra) if ra and str(ra).isdigit() else (12 * (attempt + 1))
                time.sleep(min(wait_s, 60))
                continue
            body = ""
            try:
                body = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                pass
            raise RuntimeError(f"HTTP {e.code} on {path}: {body}") from e
        except Exception as e:  # network errors
            _LAST_CALL[0] = time.time()
            last_err = e
            time.sleep(4 * (attempt + 1))
    raise RuntimeError(f"API call failed after retries: {path} ({last_err})")


# ----------------------------------------------------------------------------
# trimming helpers
# ----------------------------------------------------------------------------

def _clean(text: str, limit: int = 120) -> str:
    t = re.sub(r"\s+", " ", (text or "")).strip()
    t = re.sub(r"[*#`>_]+", "", t).strip()
    if len(t) > limit:
        t = t[: limit - 1].rstrip() + "…"
    return t


def _model_short(model_id: str) -> str:
    return MODEL_KO.get(model_id, {}).get("short", model_id.split("/")[-1])


def _is_askback(text: str, n_entities: int) -> bool:
    t = (text or "").strip()
    if n_entities > 0:
        return False
    if len(t) == 0:
        return False
    return len(t) < 260 and bool(ASK_RE.search(t))


def _trim_national(r: dict, allowed=None) -> dict:
    """One /questions/results item → compact national-question record."""
    q = r["question"]
    names = {e["id"]: e["name"] for e in r.get("entities", [])}
    slug_by_id = {e["id"]: e.get("slug", "") for e in r.get("entities", [])}
    agg = collections.defaultdict(lambda: {"mentions": 0, "mr": [], "models": []})
    for c in r.get("cells_4w", {}).get("cells", []):
        if allowed and c.get("model_id") not in allowed:
            continue
        if c.get("mentions", 0) > 0:
            a = agg[c["entity_id"]]
            a["mentions"] += c["mentions"]
            if c.get("mean_rank") is not None:
                a["mr"].append(c["mean_rank"])
            a["models"].append(c["model_id"])
    top = []
    for eid, a in agg.items():
        top.append({
            "name": names.get(eid, ""),
            "slug": slug_by_id.get(eid, ""),
            "mentions": a["mentions"],
            "models": len(a["models"]),
            "mr": round(sum(a["mr"]) / len(a["mr"]), 1) if a["mr"] else None,
        })
    top.sort(key=lambda x: (-x["mentions"], x["mr"] if x["mr"] is not None else 99, x["name"]))
    responses = []
    for res in r.get("responses", []):
        if allowed and res["model_id"] not in allowed:
            continue
        t = res.get("response_text") or ""
        ents = res.get("entities") or []
        responses.append({
            "m": res["model_id"],
            "short": _model_short(res["model_id"]),
            "status": res.get("status", "ok"),
            "n": len(ents),
            "top": [e["name"] for e in ents[:3]],
            "quote": _clean(t, 96),
            "ask": _is_askback(t, len(ents)),
            "len": len(t),
            "kw": [1 if k in t else 0 for k in KW_TERMS],
        })
    return {
        "slug": q["slug"],
        "text": q["text"],
        "intent": q.get("intent"),
        "week_start": r.get("week_start"),
        "top": top[:12],
        "responses": responses,
        "n_entities": len(agg),
        "n_answered": sum(1 for x in responses if x["n"] > 0),
        "n_ask": sum(1 for x in responses if x["ask"]),
    }


def _trim_regional(r: dict, allowed=None) -> dict:
    """One /questions/results item for a region×category question → compact record."""
    q = r["question"]
    names = {e["id"]: e["name"] for e in r.get("entities", [])}
    slug_by_id = {e["id"]: e.get("slug", "") for e in r.get("entities", [])}
    agg = collections.defaultdict(lambda: {"mentions": 0, "mr": [], "models": []})
    for c in r.get("cells_4w", {}).get("cells", []):
        if allowed and c.get("model_id") not in allowed:
            continue
        if c.get("mentions", 0) > 0:
            a = agg[c["entity_id"]]
            a["mentions"] += c["mentions"]
            if c.get("mean_rank") is not None:
                a["mr"].append(c["mean_rank"])
            a["models"].append(c["model_id"])
    top = []
    for eid, a in agg.items():
        top.append({
            "name": names.get(eid, ""),
            "slug": slug_by_id.get(eid, ""),
            "mentions": a["mentions"],
            "models": len(a["models"]),
            "mr": round(sum(a["mr"]) / len(a["mr"]), 1) if a["mr"] else None,
        })
    top.sort(key=lambda x: (-x["mentions"], x["mr"] if x["mr"] is not None else 99, x["name"]))
    responses = []
    for res in r.get("responses", []):
        if allowed and res["model_id"] not in allowed:
            continue
        t = res.get("response_text") or ""
        ents = res.get("entities") or []
        responses.append({
            "m": res["model_id"],
            "short": _model_short(res["model_id"]),
            "status": res.get("status", "ok"),
            "n": len(ents),
            "top": [e["name"] for e in ents[:2]],
            "quote": _clean(t, 80),
            "ask": _is_askback(t, len(ents)),
            "len": len(t),
            "kw": [1 if k in t else 0 for k in KW_TERMS],
        })
    return {
        "slug": q["slug"],
        "text": q["text"],
        "top": top[:12],
        "responses": responses,
        "n_entities": len(agg),
        "n_answered": sum(1 for x in responses if x["n"] > 0),
        "n_ask": sum(1 for x in responses if x["ask"]),
    }


def _bulk(api_get_fn, slugs: list, ledger: list, fresh: bool) -> dict:
    """GET /questions/results?slugs=... in chunks of 50."""
    out = {}
    missing = []
    for i in range(0, len(slugs), 50):
        chunk = slugs[i: i + 50]
        qs = urllib.parse.quote(",".join(chunk), safe="")
        d = api_get_fn(f"/questions/results?language={LANGUAGE}&slugs={qs}", ledger, fresh=fresh)
        for r in d.get("results", []):
            out[r["question"]["slug"]] = r
        missing.extend(d.get("missing", []))
    return out, missing


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="ignore disk cache")
    ap.add_argument("--out", default=DATA_DIR)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    ledger: list = []

    # 1. latest completed Korean edition
    runs = api_get(f"/runs?language={LANGUAGE}&weeks=4", ledger, fresh=args.fresh)
    done = [r for r in runs.get("runs", []) if r.get("status") == "completed" and r.get("language") in (LANGUAGE, None)]
    latest = done[0]
    week_start = latest["week_start"]
    run_id = latest["id"]

    # 2. models
    models_doc = api_get(f"/models?language={LANGUAGE}", ledger, fresh=args.fresh)
    models = []
    for m in models_doc.get("models", []):
        ko = MODEL_KO.get(m["model_id"], {})
        models.append({
            "id": m["model_id"],
            "name": m.get("name"),
            "short": ko.get("short", m.get("name")),
            "provider": m.get("provider"),
            "weight": m.get("weight"),
        })
    # order: display order by weight desc
    models.sort(key=lambda x: -(x.get("weight") or 0))

    # 3. regions
    regions_doc = api_get(f"/regions?language={LANGUAGE}", ledger, fresh=args.fresh)
    regions_raw = regions_doc.get("regions", [])
    id_to_slug = {r["id"]: r["slug"] for r in regions_raw}
    regions = []
    for r in regions_raw:
        pub = [l["key"] for l in r.get("leaves", []) if l.get("published")]
        leaves = {l["key"]: bool(l.get("published")) for l in r.get("leaves", [])}
        regions.append({
            "slug": r["slug"],
            "name": r["name_ko"],
            "level": r.get("level"),
            "parent": id_to_slug.get(r.get("parent_id")),
            "aliases": r.get("aliases") or [],
            "leaves": leaves,
            "n_pub": len(pub),
        })
    regions_by_slug = {r["slug"]: r for r in regions}

    # 4. categories (names)
    cats_doc = api_get(f"/categories?language={LANGUAGE}&limit=1000", ledger, fresh=args.fresh)
    cat_meta = {c["key"]: c for c in cats_doc.get("categories", [])}

    # 5. national questions per category
    nat_questions = {}
    all_nat_slugs = []
    for key in KEYS:
        d = api_get(f"/categories/{key}/questions?language={LANGUAGE}&limit=50", ledger, fresh=args.fresh)
        qs = []
        for q in d.get("questions", []):
            qs.append({
                "slug": q["slug"],
                "text": q["text"],
                "intent": q.get("intent"),
                "score": (q.get("rank") or {}).get("score"),
                "published": (q.get("gate") or {}).get("published"),
            })
        nat_questions[key] = qs
        all_nat_slugs.extend([q["slug"] for q in qs])
    all_nat_slugs = list(dict.fromkeys(all_nat_slugs))
    print(f"national questions: {len(all_nat_slugs)}")

    allowed = {m["id"] for m in models}

    # 6. national results (bulk)
    nat_raw, nat_missing = _bulk(api_get, all_nat_slugs, ledger, args.fresh)
    national = {s: _trim_national(r, allowed) for s, r in nat_raw.items()}
    print(f"national results: {len(national)} (missing {len(nat_missing)})")

    # 7. regional questions: {category}--{region} for published leaves in our 32 categories
    pairs = []
    for r in regions:
        if r["slug"] not in REGION_SLUGS:
            continue
        key = "services-beauty-hair"
        if r["leaves"].get(key):
            pairs.append((r["slug"], key, f"{key}--{r['slug']}"))
    reg_slugs = [p[2] for p in pairs]
    print(f"regional questions: {len(reg_slugs)}")
    reg_raw, reg_missing = _bulk(api_get, reg_slugs, ledger, args.fresh)
    regional_trim = {}
    for rslug, key, qslug in pairs:
        if qslug in reg_raw:
            regional_trim[f"{rslug}|{key}"] = _trim_regional(reg_raw[qslug], allowed)
    print(f"regional results: {len(regional_trim)} (missing {len(reg_missing)})")

    # 8. spoken names from regional question text ("강남 미용실 추천해 줘" → "강남")
    spoken = {}
    for r in regions:
        for key in KEYS:
            rec = regional_trim.get(f"{r['slug']}|{key}")
            if rec:
                first = rec["text"].strip().split(" ")[0]
                if first:
                    spoken[r["slug"]] = first
                break

    # geo centroids (scripts/geo.json — OpenStreetMap Nominatim 으로 만든 참고용 중심 좌표)
    geo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "geo.json")
    geo = {}
    if os.path.exists(geo_path):
        with open(geo_path, "r", encoding="utf-8") as f:
            geo = json.load(f)

    for r in regions:
        g = geo.get(r["slug"]) or {}
        r["spoken"] = spoken.get(r["slug"], re.sub(r"(특별시|광역시|특별자치시|특별자치도|도|시|구)$", "", r["name"]) or r["name"])
        r["lat"] = g.get("lat")
        r["lng"] = g.get("lng")
        # count our categories available in this region
        r["cats"] = [k for k in KEYS if f"{r['slug']}|{k}" in regional_trim]
        r["n_cats"] = len(r["cats"])

    # categories summary
    cats_out = []
    for c in CATEGORIES:
        key = c["key"]
        qlist = nat_questions.get(key, [])
        # canonical national question: highest search score, fallback first best
        scored = [q for q in qlist if q.get("score") is not None]
        scored.sort(key=lambda q: -(q["score"] or 0))
        canon = scored[0] if scored else (qlist[0] if qlist else None)
        n_regions = sum(1 for r in regions if f"{r['slug']}|{key}" in regional_trim)
        cats_out.append({
            "key": key,
            "name": c["name"],
            "query": c["query"],
            "desc": c["desc"],
            "genrank_name": (cat_meta.get(key) or {}).get("name_ko"),
            "n_questions": len(qlist),
            "canonical_question": canon["slug"] if canon else None,
            "n_regions": n_regions,
        })

    # ledger / meta
    calls_by_path = collections.Counter(ledger)
    endpoint_ledger = [
        {"method": "GET", "path": "/runs", "params": f"language={LANGUAGE}&weeks=4", "calls": calls_by_path.get("/runs", 0),
         "used_for": "최신 완료 한국어 에디션(측정 주·run 상태)"},
        {"method": "GET", "path": "/models", "params": f"language={LANGUAGE}", "calls": calls_by_path.get("/models", 0),
         "used_for": "6개 AI 서비스·가중치"},
        {"method": "GET", "path": "/regions", "params": f"language={LANGUAGE}", "calls": calls_by_path.get("/regions", 0),
         "used_for": "지역 이름·지역별 공개 업종"},
        {"method": "GET", "path": "/categories", "params": f"language={LANGUAGE}&limit=1000", "calls": calls_by_path.get("/categories", 0),
         "used_for": "카테고리 이름"},
        {"method": "GET", "path": "/categories/{key}/questions", "params": f"language={LANGUAGE}", "calls": sum(v for k, v in calls_by_path.items() if k.startswith("/categories/") and k.endswith("/questions")),
         "used_for": "32개 업종의 전국 질문 목록(질문 원문·검색 점수)"},
        {"method": "GET", "path": "/questions/results", "params": f"language={LANGUAGE}&slugs=…(50개씩)", "calls": calls_by_path.get("/questions/results", 0),
         "used_for": "전국 질문 266개 + 동네 미용실 질문 25개 응답 원문·엔티티·4주 셀 → 동네별 집계와 '되묻기' 판정"},
    ]

    fetched = {
        "meta": {
            "source": "GenRank.com",
            "attribution": "출처: GenRank.com",
            "api_base": API_BASE,
            "api_version": "v2",
            "language": LANGUAGE,
            "week_start": week_start,
            "methodology_version": latest.get("methodology_version") or "7.2",
            "run_id": run_id,
            "run_status": latest.get("status"),
            "run_completed_at": latest.get("completed_at"),
            "generated_at": _now_iso(),
            "next_week_start": (dt.date.fromisoformat(week_start) + dt.timedelta(days=7)).isoformat(),
            "endpoints": endpoint_ledger,
            "api_calls": len(ledger),
            "generated_by": "dongne-hanmadi/scripts/fetch_genrank.py",
        },
        "models": models,
        "regions": regions,                 # 84개 지역(공개 업종 leaves 포함)
        "categories_meta": {k: {"name_ko": v.get("name_ko")} for k, v in cat_meta.items()},
        "national_questions": {k: nat_questions[k] for k in KEYS},
        "national_cats": {s: (r["question"].get("categories") or ["?"])[0] for s, r in nat_raw.items()},
        "national": national,               # 전국 질문 266개(다듬은 응답)
        "regional": regional_trim,          # 동네 미용실 질문 25개(다듬은 응답)
        "geo": geo,
    }
    out_path = os.path.join(args.out, "fetched.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(fetched, f, ensure_ascii=False, separators=(",", ":"))
    print("saved:", out_path)
    print("national:", len(national), "| regional:", len(regional_trim), "| regions:", len(regions), "| models:", len(models))
    print("api calls this run:", len(ledger))


if __name__ == "__main__":
    main()
