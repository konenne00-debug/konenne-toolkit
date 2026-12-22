#!/usr/bin/env python3
"""동네 한 마디 — data/fetched.json(GenRank.com API v2 응답을 다듬은 것)에서
화면 데이터와 '이번 주 발견'을 계산한다.

입력: data/fetched.json  (scripts/fetch_genrank.py 가 API 응답에서 만든 파일)
  - national          : 전국 질문 266개 — 응답 원문 앞부분·이름을 댄 곳·되묻기 판정
  - regional          : 동네 미용실 질문 25개 — '미용실--동네' 질문의 4주 집계·응답
  - national_questions: 업종별 전국 질문 목록(질문 원문·검색 점수)
  - regions / models / categories_meta / national_cats / geo

출력(data/):
  - snapshot.json       : 메타·모델·업종 24·지역 25·전국 질문·발견
  - regional.json       : 동네×미용실 집계
  - regions_index.json  : 브라우저가 읽는 동네 색인(좌표 포함)

Usage:
    python3 scripts/compute.py [--fetched data/fetched.json] [--out data]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from categories import CATEGORIES, BY_KEY, LANGUAGE  # noqa: E402

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
KST = dt.timezone(dt.timedelta(hours=9))

# categories.py 의 32개 외에 전국 질문 데이터에 함께 들어 있는 업종
EXTRA_CATS = {
    "services-financial-creditcards": {"name": "신용카드", "query": "신용카드", "desc": "혜택·실적을 따지는 신용카드 질문."},
    "content-film-korean": {"name": "한국 영화", "query": "한국 영화", "desc": "역대·화제작 한국 영화."},
    "content-tv-kdramas": {"name": "K-드라마", "query": "드라마", "desc": "요즘 방영 중인 드라마."},
    "content-music-kpop": {"name": "K-Pop", "query": "걸그룹", "desc": "요즘 인기 있는 걸그룹·K-Pop."},
    "products-baby-strollers": {"name": "유모차·카시트", "query": "유모차", "desc": "절충형 유모차·카시트."},
    "products-fashion-shoes": {"name": "신발·스니커즈", "query": "운동화", "desc": "발볼 넓은 사람의 운동화."},
    "products-home-furniture": {"name": "가구", "query": "의자", "desc": "허리에 좋은 사무용 의자."},
    "products-food-snacks": {"name": "스낵·과자", "query": "과자", "desc": "요즘 인기 신상 과자."},
    "products-health-otc": {"name": "일반의약품·상비약", "query": "진통제", "desc": "두통약·상비약."},
    "products-food-coffee": {"name": "커피", "query": "커피", "desc": "캡슐커피·커피."},
    "services-professional-consulting": {"name": "컨설팅 회사", "query": "컨설팅", "desc": "ESG 경영 컨설팅."},
    "products-home-appliances-major": {"name": "대형 가전", "query": "에어컨", "desc": "가성비 벽걸이 에어컨."},
    "services-legal-personal-injury": {"name": "교통사고 변호사", "query": "변호사", "desc": "교통사고 합의·배상 변호사."},
}

# 동네가 필요한(지역을 안 말하면 되묻는) 업종 — 되묻기 2건 이상
LOCAL_CATS = [
    "services-events-florists",
    "services-beauty-hair",
    "services-auto-repair",
    "services-fitness-gyms",
    "services-care-childcare",
    "services-events-wedding",
    "services-logistics-moving",
    "places-accommodations",
    "services-education-english",
    "services-care-funeral",
    "services-realestate-agents",
]

SIDO_NAMES = {
    "seoul": "서울특별시",
}


def week_number(week_start: str) -> int:
    d = dt.date.fromisoformat(week_start)
    jan1 = dt.date(d.year, 1, 1)
    start = jan1 - dt.timedelta(days=(jan1.weekday() + 1) % 7)
    return (d - start).days // 7 + 1


def load(raw_dir: str, name: str):
    with open(os.path.join(raw_dir, name), "r", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched", default=os.path.join(APP_DIR, "data", "fetched.json"))
    ap.add_argument("--out", default=os.path.join(APP_DIR, "data"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    with open(args.fetched, "r", encoding="utf-8") as f:
        fetched = json.load(f)
    meta_in = fetched["meta"]
    models = fetched["models"]
    regions_doc = {"regions": fetched["regions"]}
    nat_q = fetched["national_questions"]
    national = fetched["national"]
    regional = fetched["regional"]
    cats_doc = {"categories": [{"key": k, "name_ko": v.get("name_ko")} for k, v in fetched["categories_meta"].items()]}

    week_start = meta_in["week_start"]
    wno = week_number(week_start)
    allowed = {m["id"] for m in models}

    # ---- regions actually measured (hair districts) ------------------------
    regions_raw = {r["slug"]: r for r in regions_doc.get("regions", [])}
    measured = sorted({k.split("|")[0] for k in regional})
    regions = []
    for slug in measured:
        rr = regions_raw[slug]
        spoken = regional[f"{slug}|services-beauty-hair"]["text"].split(" ")[0]
        parent = regions_raw.get(rr.get("parent") or "")
        regions.append({
            "slug": slug,
            "name": rr["name"],
            "level": rr.get("level"),
            "aliases": rr.get("aliases") or [],
            "spoken": spoken,
            "lat": rr.get("lat"),
            "lng": rr.get("lng"),
            "parent": parent["slug"] if parent else None,
            "parent_name": parent["name"] if parent else None,
            "n_district_questions": sum(1 for k in regional if k.startswith(slug + "|")),
        })
    # "동네 이름" 이 행정구역 이름과 다른 곳 (구/시 접미사 제거 후 비교)
    def bare(n):
        return re.sub(r"(특별시|광역시|특별자치시|특별자치도|도|시|구)$", "", n) or n
    for r in regions:
        r["name_bare"] = bare(r["name"])
        r["alias_diff"] = (r["spoken"] != r["name_bare"])

    # ---- categories -------------------------------------------------------
    cat_names = {c["key"]: c for c in cats_doc.get("categories", [])}
    # map question → category from national_questions lists
    q2cat = {}
    for ck, v in nat_q.items():
        for q in v.get("questions", []):
            q2cat[q["slug"]] = ck
    for s, ck in (fetched.get("national_cats") or {}).items():
        q2cat.setdefault(s, ck)
    by_cat = collections.defaultdict(list)
    for s, rec in national.items():
        by_cat[q2cat.get(s, "?")].append(s)

    cats = []
    for ck, slugs in by_cat.items():
        base = BY_KEY.get(ck) or EXTRA_CATS.get(ck) or {"name": cat_names.get(ck, {}).get("name_ko", ck), "query": "", "desc": ""}
        qlist = nat_q.get(ck, {}).get("questions", [])
        # canonical national question: highest score (fallback first)
        scored = [q for q in qlist if q.get("score") is not None]
        scored.sort(key=lambda q: -(q["score"] or 0))
        canon = scored[0]["slug"] if scored else (slugs[0] if slugs else None)
        ask = collections.Counter()
        noent = collections.Counter()
        resp_total = 0
        for s in slugs:
            for res in national[s]["responses"]:
                resp_total += 1
                if res["ask"]:
                    ask[res["m"]] += 1
                if res["n"] == 0:
                    noent[res["m"]] += 1
        cats.append({
            "key": ck,
            "name": base["name"],
            "query": base["query"],
            "desc": base["desc"],
            "genrank_name": cat_names.get(ck, {}).get("name_ko", base["name"]),
            "n_questions": len(slugs),
            "n_responses": resp_total,
            "n_ask": sum(ask.values()),
            "ask_by_model": {k: v for k, v in ask.items() if v},
            "n_no_name": sum(noent.values()),
            "canonical_question": canon,
            "canonical_text": (national.get(canon) or {}).get("text") if canon else None,
            "is_local": ck in LOCAL_CATS,
            "n_districts": sum(1 for k in regional if k.endswith("|" + ck)),
            "question_slugs": slugs,
        })
    cats.sort(key=lambda c: (not c["is_local"], -c["n_ask"], c["name"]))
    cats_by_key = {c["key"]: c for c in cats}

    # ---- findings ---------------------------------------------------------
    local = [c for c in cats if c["is_local"]]
    nonlocal_ = [c for c in cats if not c["is_local"]]
    ask_local = sum(c["n_ask"] for c in local)
    q_local = sum(c["n_questions"] for c in local)
    resp_local = sum(c["n_responses"] for c in local)
    nonent_local = sum(c["n_no_name"] for c in local)
    ask_other = sum(c["n_ask"] for c in nonlocal_)
    q_other = sum(c["n_questions"] for c in nonlocal_)

    district_tops = {}
    for r in regions:
        rec = regional[f"{r['slug']}|services-beauty-hair"]
        if rec["top"]:
            district_tops[r["slug"]] = rec["top"][0]
    distinct_tops = len({v["name"] for v in district_tops.values()})
    top_brand_counts = collections.Counter()
    for v in district_tops.values():
        top_brand_counts[v["name"]] += 1
    # same franchise brand (준오헤어) branches at #1
    juno_branches = [v["name"] for v in district_tops.values() if v["name"].startswith("준오헤어")]
    n_models_answer = 0
    n_models_total = 0
    for k, rec in regional.items():
        for res in rec["responses"]:
            n_models_total += 1
            if res["n"] > 0:
                n_models_answer += 1
    avg_entities = round(sum(regional[k]["n_entities"] for k in regional) / max(1, len(regional)), 1)
    min_entities = min(regional[k]["n_entities"] for k in regional)
    max_entities = max(regional[k]["n_entities"] for k in regional)

    alias_diff = [{"slug": r["slug"], "name": r["name"], "spoken": r["spoken"]} for r in regions if r["alias_diff"]]

    # 동네 미용실 답변 150개에서 무엇을 말했나 (응답 단위 낱말 포함 횟수) — fetch_genrank.KW_TERMS 순서
    kw_terms = ["영업시간", "전화", "주차", "가격", "예약", "할인", "후기", "리뷰", "환불", "취소"]
    kw_resp = [0] * len(kw_terms)
    kw_dist = [0] * len(kw_terms)
    for k, rec in regional.items():
        hit = [False] * len(kw_terms)
        for res in rec["responses"]:
            kw = res.get("kw") or []
            for i in range(len(kw_terms)):
                if i < len(kw) and kw[i]:
                    kw_resp[i] += 1
                    hit[i] = True
        for i in range(len(kw_terms)):
            if hit[i]:
                kw_dist[i] += 1
    kw_district = [{"term": kw_terms[i], "responses": kw_resp[i], "districts": kw_dist[i]} for i in range(len(kw_terms))]

    # ask-back quote examples (canonical question of each local category)
    askback_quotes = []
    for c in local:
        rec = national.get(c["canonical_question"]) if c["canonical_question"] else None
        if not rec:
            continue
        for res in rec["responses"]:
            if res["ask"]:
                askback_quotes.append({
                    "cat": c["key"], "cat_name": c["name"], "q": rec["text"],
                    "model": res["short"], "quote": res["quote"],
                })

    findings = {
        "ask_local": ask_local,
        "q_local": q_local,
        "resp_local": resp_local,
        "nonent_local": nonent_local,
        "ask_other": ask_other,
        "q_other": q_other,
        "n_local_cats": len(local),
        "n_other_cats": len(nonlocal_),
        "district_count": len(regions),
        "district_top_distinct": distinct_tops,
        "district_models_answered": n_models_answer,
        "district_models_total": n_models_total,
        "district_avg_entities": avg_entities,
        "district_min_entities": min_entities,
        "district_max_entities": max_entities,
        "juno_top_branches": len(juno_branches),
        "juno_branch_names": juno_branches,
        "alias_diff": alias_diff,
        "alias_diff_count": len(alias_diff),
        "ask_by_model": {
            m["short"]: sum(c["ask_by_model"].get(m["id"], 0) for c in local)
            for m in models if m["short"] in ("GPT-6 Luna", "네이버 AI탭")
        },
        "askback_quotes": askback_quotes,
        "kw_district": kw_district,
        "kw_total_responses": n_models_total,
    }

    endpoints = [
        {"method": "GET", "path": "/runs", "params": f"language={LANGUAGE}&weeks=4", "used_for": "최신 완료 한국어 에디션(측정 주·run 상태)"},
        {"method": "GET", "path": "/models", "params": f"language={LANGUAGE}", "used_for": "6개 AI 서비스·가중치"},
        {"method": "GET", "path": "/regions", "params": f"language={LANGUAGE}", "used_for": "지역 이름·지역별 공개 업종"},
        {"method": "GET", "path": "/categories", "params": f"language={LANGUAGE}&limit=1000", "used_for": "카테고리 이름"},
        {"method": "GET", "path": "/categories/{key}/questions", "params": f"language={LANGUAGE}", "used_for": "업종별 전국 질문 목록(질문 원문·검색 점수)"},
        {"method": "GET", "path": "/questions/results", "params": f"language={LANGUAGE}&slugs=…(50개씩)", "used_for": "전국 질문 266개 + 동네 미용실 질문 25개 응답 원문·엔티티·4주 셀"},
    ]

    snapshot = {
        "meta": {
            "source": "GenRank.com",
            "attribution": "출처: GenRank.com",
            "api_base": "https://www.genrank.com/api/v2",
            "api_version": "v2",
            "language": LANGUAGE,
            "week_start": week_start,
            "week_number": wno,
            "week_label": f"{week_start[:4]}년 {wno}주차",
            "methodology_version": meta_in.get("methodology_version") or "7.2",
            "run_id": meta_in.get("run_id"),
            "run_status": meta_in.get("run_status"),
            "run_completed_at": meta_in.get("run_completed_at"),
            "generated_at": dt.datetime.now(KST).isoformat(timespec="seconds"),
            "next_week_start": meta_in.get("next_week_start"),
            "endpoints": meta_in.get("endpoints", []),
            "generated_by": "dongne-hanmadi/scripts/fetch_genrank.py + compute.py",
        },
        "models": models,
        "categories": cats,
        "regions": regions,
        "national": national,
        "findings": findings,
    }

    with open(os.path.join(args.out, "snapshot.json"), "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(args.out, "regional.json"), "w", encoding="utf-8") as f:
        json.dump(regional, f, ensure_ascii=False, separators=(",", ":"))
    idx = [{"s": r["slug"], "n": r["name"], "w": r["spoken"], "y": r["lat"], "x": r["lng"], "a": r["aliases"]} for r in regions]
    with open(os.path.join(args.out, "regions_index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))

    print("national:", len(national), "regional:", len(regional), "cats:", len(cats), "districts:", len(regions))
    print("ask local:", ask_local, "/ resp", resp_local, "| Q", q_local, "| other ask:", ask_other, "of", q_other)
    print("districts top distinct:", distinct_tops, "| models answered:", n_models_answer, "/", n_models_total, "| avg entities:", avg_entities)
    print("juno top branches:", len(juno_branches), "| alias diff:", len(alias_diff))
    print("files:", [os.path.join(args.out, x) for x in ("snapshot.json", "regional.json", "regions_index.json")])


if __name__ == "__main__":
    main()
