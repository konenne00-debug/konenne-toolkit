#!/usr/bin/env python3
"""동네 한 마디 — 정적 사이트 생성기.

data/snapshot.json·data/regional.json 을 읽어
  index.html, d/*, c/*, q/*, about/, districts, sitemap.xml, robots.txt, og/*.png
를 만든다. 템플릿은 templates/*.html (Jinja2).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import urllib.parse

from jinja2 import Environment, FileSystemLoader, select_autoescape

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA_DIR = os.path.join(APP_DIR, "data")
TPL_DIR = os.path.join(APP_DIR, "templates")

SITE_NAME = "동네 한 마디"
SITE_BASE = "https://konenne00-debug.github.io/konenne-toolkit/dongne-hanmadi"
SITE_SHORT = "konenne00-debug.github.io/konenne-toolkit/dongne-hanmadi"

KST = dt.timezone(dt.timedelta(hours=9))


def urlq(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def urlqp(s: str) -> str:
    return urllib.parse.quote_plus(s)


def genrank_q(slug: str) -> str:
    return "https://www.genrank.com/ko-kr/q/" + urlq(slug)


def genrank_c(key: str) -> str:
    return "https://www.genrank.com/ko-kr/c/" + urlq(key)


def genrank_e(slug: str) -> str:
    return "https://www.genrank.com/ko-kr/e/" + urlq(slug)


def naver_map(q: str) -> str:
    return "https://map.naver.com/p/search/" + urlq(q)


def kakao_map(q: str) -> str:
    return "https://map.kakao.com/?q=" + urlqp(q)


def main() -> None:
    with open(os.path.join(DATA_DIR, "snapshot.json"), "r", encoding="utf-8") as f:
        snap = json.load(f)
    with open(os.path.join(DATA_DIR, "regional.json"), "r", encoding="utf-8") as f:
        regional = json.load(f)

    meta = dict(snap["meta"])
    # KST display helpers
    try:
        done = dt.datetime.fromisoformat(meta["run_completed_at"].replace("Z", "+00:00")).astimezone(KST)
        meta["run_completed_kst"] = done.strftime("%Y-%m-%d %H:%M")
    except Exception:
        meta["run_completed_kst"] = meta.get("run_completed_at", "")

    models = snap["models"]
    cats = snap["categories"]
    regions = snap["regions"]
    national = snap["national"]
    findings = dict(snap["findings"])
    kw_map = {x["term"]: x["responses"] for x in findings["kw_district"]}

    cats_by_key = {c["key"]: c for c in cats}
    local_cats = [c for c in cats if c["is_local"]]
    other_cats = [c for c in cats if not c["is_local"]]
    hair = cats_by_key["services-beauty-hair"]

    # ---- districts ---------------------------------------------------------
    districts = []
    for r in regions:
        rec = regional[f"{r['slug']}|services-beauty-hair"]
        top1 = rec["top"][0] if rec["top"] else None
        districts.append({
            "slug": r["slug"],
            "name": r["name"],
            "spoken": r["spoken"],
            "alias_diff": r["alias_diff"],
            "parent_name": r.get("parent_name"),
            "lat": r.get("lat"),
            "lng": r.get("lng"),
            "top1": top1["name"] if top1 else None,
            "top1_m": top1["mentions"] if top1 else 0,
            "top1_models": top1["models"] if top1 else 0,
            "n_entities": rec["n_entities"],
            "n_answered": rec["n_answered"],
            "qslug": rec["slug"],
        })
    byslug = {d["slug"]: d for d in districts}
    districts_sorted = sorted(districts, key=lambda d: (not d["alias_diff"], d["parent_name"] != "서울특별시", d["name"]))
    districts_by_name = sorted(districts, key=lambda d: (d["parent_name"] != "서울특별시", d["name"]))

    # groups for /d/ : 서울특별시 → 부산광역시 → 경기도
    group_order = ["서울특별시", "부산광역시", "경기도"]
    groups = []
    for g in group_order:
        rows = [d for d in districts_by_name if d["parent_name"] == g]
        if rows:
            groups.append((g, rows))

    # ---- questions ---------------------------------------------------------
    qrows_by_cat = {}
    total_q = 0
    total_resp = 0
    for c in cats:
        rows = []
        for s in c["question_slugs"]:
            rec = national.get(s)
            if not rec:
                continue
            rows.append({
                "slug": s, "text": rec["text"], "n_ask": rec["n_ask"],
                "n_answered": rec["n_answered"], "n_entities": rec["n_entities"],
            })
        rows.sort(key=lambda x: (-x["n_ask"], -x["n_entities"], x["text"]))
        qrows_by_cat[c["key"]] = rows
        total_q += len(rows)
        total_resp += c["n_responses"]

    canon_hair = national[hair["canonical_question"]]
    findings["hair_no_name"] = len(canon_hair["responses"]) - canon_hair["n_answered"]
    gangnam = regional["seoul-gangnam|services-beauty-hair"]

    # ---- Jinja env ---------------------------------------------------------
    env = Environment(
        loader=FileSystemLoader(TPL_DIR),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals.update({
        "site_base": SITE_BASE,
        "site_short": SITE_SHORT,
        "genrank_q": genrank_q,
        "genrank_c": genrank_c,
        "genrank_e": genrank_e,
        "naver_map": naver_map,
        "kakao_map": kakao_map,
    })

    # ---- OG images ---------------------------------------------------------
    import make_og  # noqa: E402

    og_dir = os.path.join(APP_DIR, "og")
    os.makedirs(og_dir, exist_ok=True)
    week_label = meta["week_label"]
    wno = str(meta["week_number"])
    og_files = set()

    def og(name: str, **kw):
        path = os.path.join(og_dir, name + ".png")
        if not os.path.exists(path):
            make_og.make_og(path, seal=wno, **kw)
        og_files.add(name + ".png")
        return f"{SITE_BASE}/og/{name}.png"

    og_urls = {}
    og_urls["home"] = og("home", kicker=f"GenRank.com {week_label} · 미용실 25개 동네", title="AI는 동네를 말해야 가게를 말한다", sub="동네 이름 한 마디를 붙이면 6곳이 그 동네 미용실을 부릅니다", footer="출처: GenRank.com  ·  " + SITE_SHORT + "/")
    og_urls["districts"] = og("districts", kicker="이번 호에 측정한 25개 동네", title="동네 25곳", sub="서울 23개 구 · 부산 해운대 · 성남 분당", footer=f"GenRank.com {week_label}  ·  {SITE_SHORT}/d/")
    og_urls["questions"] = og("questions", kicker="전국 질문 대장", title=f"질문 {total_q}개 — AI 6곳의 답", sub="되묻기 표시가 붙은 질문은 동네를 말하지 않아 되물은 질문", footer=f"GenRank.com {week_label}  ·  {SITE_SHORT}/q/")
    og_urls["categories"] = og("categories", kicker="업종 24곳", title="동네가 필요한 업종, 아닌 업종", sub="동네를 말하지 않으면 AI 6곳 중 2곳이 '어느 지역?'이라고 되묻는다", footer=f"GenRank.com {week_label}  ·  {SITE_SHORT}/c/")
    og_urls["about"] = og("about", kicker="계산법 · 출처 · 한계", title="이 숫자들은 어디서 왔나", sub=f"GenRank.com API v2 · {week_label} · {meta['week_start']} 측정", footer=f"출처: GenRank.com  ·  {SITE_SHORT}/about/")

    # ---- render helpers ----------------------------------------------------
    pages = {}  # rel_path -> html

    def render(tpl, ctx, out_path, canonical_path, og_image_path, og_name, og_kw):
        out_file = os.path.join(APP_DIR, out_path)
        os.makedirs(os.path.dirname(out_file), exist_ok=True)
        depth = out_path.count("/")
        rel = "../" * depth if depth else "./"
        if og_name not in og_urls and og_name is not None:
            og_urls[og_name] = og(og_name, **og_kw)
        ctx = dict(ctx)
        ctx.update({
            "meta": meta,
            "rel": rel,
            "canonical": SITE_BASE + canonical_path,
            "og_image_url": og_urls[og_name] if og_name else SITE_BASE + "/og/home.png",
        })
        html = env.get_template(tpl).render(**ctx)
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(html)
        pages[canonical_path] = out_path

    # home
    render("home.html", {
        "f": findings, "districts": districts, "districts_sorted": districts_sorted, "byslug": byslug,
        "canon": canon_hair, "gangnam": gangnam, "hair": hair, "local_cats": local_cats, "other_cats": other_cats,
        "kw_map": kw_map,
    }, "index.html", "/", None, "home", {})

    # districts list
    render("districts.html", {"groups": groups, "districts": districts}, "d/index.html", "/d/", None, "districts", {})

    # questions list
    qgroups = [{"cat": c, "qrows": qrows_by_cat[c["key"]]} for c in cats]
    render("questions.html", {"groups": qgroups, "total_q": total_q, "ask_total": findings["ask_local"]}, "q/index.html", "/q/", None, "questions", {})

    # categories list
    render("categories.html", {"local_cats": local_cats, "other_cats": other_cats, "f": findings, "total_q": total_q}, "c/index.html", "/c/", None, "categories", {})

    # about
    render("about.html", {"models": models, "f": findings, "total_q": total_q, "total_resp": total_resp, "canon": canon_hair, "gangnam": gangnam, "hair": hair}, "about/index.html", "/about/", None, "about", {})

    # district pages
    for d in districts:
        r = next(x for x in regions if x["slug"] == d["slug"])
        rec = regional[f"{d['slug']}|services-beauty-hair"]
        others = [x for x in districts_by_name if x["slug"] != d["slug"]]
        og_name = "d-" + d["slug"]
        og_kw = dict(
            kicker=f"{d['parent_name']} {d['name']} · 미용실",
            title=rec["text"],
            sub=f"6곳 모두 답함 · {rec['n_entities']}곳 · 가장 많이 불린 곳 {rec['top'][0]['name']}",
            footer=f"GenRank.com {week_label} · {SITE_SHORT}/d/{d['slug']}/",
            big=72,
        )
        render("region.html", {
            "r": r, "rec": rec, "top": rec["top"], "other_districts": others, "hair": hair,
            "districts": districts, "byslug": byslug, "f": findings, "kw_map": kw_map,
        }, f"d/{d['slug']}/index.html", f"/d/{d['slug']}/", None, og_name, og_kw)

    # category pages
    for c in cats:
        canon = national.get(c["canonical_question"]) if c["canonical_question"] else None
        og_name = "c-" + c["key"]
        og_kw = dict(
            kicker=f"{c['genrank_name']} · 질문 {c['n_questions']}개 · 되묻기 {c['n_ask']}번",
            title=f"{c['name']}{' — 동네가 필요한 업종' if c['is_local'] else ' — 되묻기 0번'}",
            sub="동네 이름을 붙이면 6곳 모두 가게 이름을 말한다" if c["n_districts"] else (c["desc"] or ""),
            footer=f"GenRank.com {week_label} · {SITE_SHORT}/c/{c['key']}/",
            big=72,
        )
        render("category.html", {
            "cat": c, "canon": canon, "qrows": qrows_by_cat[c["key"]], "districts": districts,
        }, f"c/{c['key']}/index.html", f"/c/{c['key']}/", None, og_name, og_kw)

    # question pages
    for c in cats:
        for s in c["question_slugs"]:
            rec = national.get(s)
            if not rec:
                continue
            og_name = "q-" + s
            og_kw = dict(
                kicker=f"{c['name']} · GenRank.com {week_label}",
                title=rec["text"],
                sub=(f"되묻기 {rec['n_ask']}곳 · 가게 이름 0곳 {len(rec['responses']) - rec['n_answered']}곳 · AI 6곳 응답" if rec["n_ask"] else f"AI 6곳 중 {rec['n_answered']}곳이 가게 이름을 댐 · {rec['n_entities']}곳"),
                footer=f"출처: GenRank.com · {SITE_SHORT}/q/{s}/",
                big=64,
            )
            render("question.html", {
                "rec": rec, "cat": c, "intent": rec.get("intent"),
                "intent_label": {"best": "추천", "compare": "비교", "choose": "선택", "transactional": "예약·거래"}.get(rec.get("intent"), ""),
            }, f"q/{s}/index.html", f"/q/{s}/", None, og_name, og_kw)

    # ---- 404 (standalone) --------------------------------------------------
    districts_404 = " ".join(f'<li><a href="/konenne-toolkit/dongne-hanmadi/d/{d["slug"]}/">{d["spoken"]}</a></li>' for d in districts_by_name)
    html404 = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>동네를 찾을 수 없어요 — 동네 한 마디</title>
<meta name="robots" content="noindex"><link rel="canonical" href="{SITE_BASE}/">
<link rel="stylesheet" href="/konenne-toolkit/dongne-hanmadi/static/style.css"></head>
<body data-page="404" data-root="/konenne-toolkit/dongne-hanmadi/">
<main id="main"><section class="wrap page"><p class="kicker">404</p><h1>그 동네는 이번 호에 없어요</h1>
<p class="lead-in">이번 호에 측정한 동네는 서울 23개 구 · 부산 해운대 · 성남 분당, 25곳입니다. 아래에서 고르거나 <a href="/konenne-toolkit/dongne-hanmadi/">첫 화면</a>에서 동네 이름을 넣어 보세요.</p>
<ul class="chips">{districts_404}</ul></section></main></body></html>
"""
    with open(os.path.join(APP_DIR, "404.html"), "w", encoding="utf-8") as f:
        f.write(html404)

    # ---- sitemap / robots --------------------------------------------------
    urls = sorted(pages.keys())
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"  <url><loc>{SITE_BASE}{u}</loc><lastmod>{meta['week_start']}</lastmod></url>")
    sm.append("</urlset>")
    with open(os.path.join(APP_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm))
    with open(os.path.join(APP_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_BASE}/sitemap.xml\n")

    # prune unused og
    for fn in os.listdir(og_dir):
        if fn not in og_files:
            os.remove(os.path.join(og_dir, fn))

    print("pages:", len(pages), "| og:", len(og_files), "| sitemap urls:", len(urls))
    print("districts:", len(districts), "| categories:", len(cats), "| questions:", total_q)


if __name__ == "__main__":
    main()
