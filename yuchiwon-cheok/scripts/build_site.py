#!/usr/bin/env python3
"""유치원인 척 — data/fetched.json 에서 발견·이름 분류를 계산하고 정적 사이트를 만든다.

  python3 scripts/build_site.py

출력: index.html, names/, n/<슬러그>/, q/, q/<슬러그>/, refund/, about/, 404.html,
      sitemap.xml, robots.txt, og/*.png, data/site.json, data/names_index.json
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.parse

from jinja2 import Environment, FileSystemLoader, select_autoescape

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA_DIR = os.path.join(APP_DIR, "data")
TPL_DIR = os.path.join(APP_DIR, "templates")

SITE_NAME = "유치원인 척"
SITE_BASE = "https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok"
SITE_SHORT = "konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok"
KST = dt.timezone(dt.timedelta(hours=9))

OFFICIAL = {
    "edu_card": "https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=340&boardSeq=93954&lev=0&m=020501&opType=N&page=81&s=moe",
    "edu_2019": "https://moe.go.kr/boardCnts/view.do?boardID=295&boardSeq=78261&lev=0&m=020401&opType=N&page=1&s=moe&searchType=null&statusYN=W",
    "edu_2026": "https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=294&boardSeq=105780&lev=0&m=020402",
    "edu_2017": "https://www.moe.go.kr/boardCnts/fileDown.do?fileSeq=b513aed1738cddc2cbb4b6338ce4ebe4&m=0501&s=moe",
    "law_child": "https://www.law.go.kr/법령/유아교육법",
    "law_hagwon": "https://www.law.go.kr/법령/학원의설립·운영및과외교습에관한법률시행령",
    "portal_child": "https://e-childschoolinfo.moe.go.kr/",
    "portal_hagwon": "https://hakwon.sen.go.kr/",
    "portal_care": "https://www.childcare.go.kr/",
}

# 질문 → 묶음
GROUPS = {
    "care-childcare-transactional-english-kindergarten": ("eng", "영어유치원"),
    "care-childcare-best-english-kindergarten": ("eng", "영어유치원"),
    "care-childcare-best-play-school": ("nori", "놀이학교"),
    "care-childcare-transactional-play-school": ("nori", "놀이학교"),
    "care-childcare-best-general-3": ("intl", "국제학교 유치부"),
    "care-childcare-best-forest-kindergarten": ("forest", "숲유치원·생태유치원"),
    "care-childcare-best-general": ("mont", "몬테소리·발도르프"),
    "daycare-preschool-brands-trusted": ("trust", "어린이집·유치원 브랜드"),
    "care-childcare-best-general-2": ("other", "직장어린이집 위탁"),
    "care-childcare-best-extended-care": ("other", "야간 연장 보육"),
}
GROUP_LABEL = {
    "eng": "영어유치원", "nori": "놀이학교", "intl": "국제학교 유치부",
    "forest": "숲유치원·생태유치원", "mont": "몬테소리·발도르프", "trust": "어린이집·유치원 브랜드",
    "other": "직장어린이집·야간 보육", "none": "응답 없음",
}
GROUP_NOTE = {
    "eng": "“원비 합리적인 영어유치원 브랜드 추천해 줘”, “커리큘럼 좋은 영어유치원 추천해 줘”",
    "nori": "“유명한 놀이학교 브랜드 추천해 줘”, “월 비용 괜찮은 놀이학교 추천해 줘”",
    "intl": "“국제학교 유치부 추천해 줘”",
    "forest": "“숲유치원이나 생태유치원 유명한 곳 추천해 줘”",
    "mont": "“몬테소리나 발도르프 교육하는 유치원 추천해 줘”",
    "trust": "“가장 믿을 만한 어린이집·유치원 브랜드는?”",
    "other": "“직장어린이집 위탁 운영 잘하는 곳 어디야?”, “야간 연장 보육 되는 어린이집 브랜드 추천해 줘”",
    "none": "현재 6개 모델 응답이 없는 질문",
}

PORTALS = {"유치원 알리미", "유치원알리미", "아이사랑보육포털", "유보통합포털", "어린이집정보공개포털"}

CLASS_LABEL = {
    "name_engyuchi": "‘영어유치원’이 들어간 이름 — 유치원이 아닙니다",
    "name_nori": "‘놀이학교’가 들어간 이름 — 유치원이 아닙니다",
    "hagwon": "이름에 ‘학원’ — 학원입니다",
    "intl": "국제학교·외국인학교 이름 — 유치원이 아닙니다",
    "yuchiwon_real": "‘유치원’ 이름 — 유치원알리미에서 확인",
    "brand": "브랜드 이름 — 등록 형태 확인 필요",
    "portal": "정부·공공 포털 이름 — 기관이 아님",
}
CLASS_ORDER = ["name_engyuchi", "name_nori", "hagwon", "intl", "yuchiwon_real", "brand", "portal"]


def urlq(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def genrank_q(slug: str) -> str:
    return "https://www.genrank.com/ko-kr/q/" + urlq(slug)


def genrank_c(key: str) -> str:
    return "https://www.genrank.com/ko-kr/c/" + urlq(key)


def genrank_e(slug: str) -> str:
    return "https://www.genrank.com/ko-kr/e/" + urlq(slug)


def naver_map(q: str) -> str:
    return "https://map.naver.com/p/search/" + urlq(q)


def kakao_map(q: str) -> str:
    return "https://map.kakao.com/?q=" + urllib.parse.quote_plus(q)


def classify(name: str, groups: set[str]) -> str:
    if name in PORTALS:
        return "portal"
    if "국제학교" in name or "외국인학교" in name or "국제학교" in name or re.search(r"(School|Academy)", name):
        return "intl"
    if "놀이학교" in name:
        return "name_nori"
    if "영어유치원" in name:
        return "name_engyuchi"
    if "유치원" in name:
        return "yuchiwon_real"
    if "학원" in name:
        return "hagwon"
    return "brand"


def main() -> None:
    with open(os.path.join(DATA_DIR, "fetched.json"), "r", encoding="utf-8") as f:
        fetched = json.load(f)
    meta = dict(fetched["meta"])
    try:
        done = dt.datetime.fromisoformat(meta["run_completed_at"].replace("Z", "+00:00")).astimezone(KST)
        meta["run_completed_kst"] = done.strftime("%Y-%m-%d %H:%M")
    except Exception:
        meta["run_completed_kst"] = meta.get("run_completed_at", "")
    d0 = dt.date.fromisoformat(meta["week_start"])
    jan1 = dt.date(d0.year, 1, 1)
    start = jan1 - dt.timedelta(days=(jan1.weekday() + 1) % 7)
    meta["week_number"] = (d0 - start).days // 7 + 1
    meta["week_label"] = f"{d0.year}년 {meta['week_number']}주차"
    meta["four_week_from"] = (d0 - dt.timedelta(days=21)).isoformat()
    _today = dt.datetime.now(KST).date()
    meta["dday"] = max(0, (dt.date.fromisoformat(meta["next_week_start"]) - _today).days)

    models = fetched["models"]
    category = fetched["category"]
    questions = fetched["questions"]
    for q in questions:
        g = GROUPS.get(q["slug"], ("other", q["text"]))
        q["group"] = g[0]
        q["group_label"] = GROUP_LABEL.get(g[0], g[1])
        q["score"] = q.get("score")

    # ---------- names index ------------------------------------------------
    names: dict[str, dict] = {}
    for q in questions:
        for t in q["top"]:
            nm = t["name"]
            if not nm:
                continue
            rec = names.setdefault(nm, {"name": nm, "slug": t.get("slug") or re.sub(r"\s+", "-", nm.strip().lower()),
                                        "mentions": 0, "models_max": 0, "qs": [], "groups": set()})
            rec["mentions"] += t["mentions"]
            rec["models_max"] = max(rec["models_max"], t["models"])
            rec["qs"].append({"slug": q["slug"], "text": q["text"], "mentions": t["mentions"], "models": t["models"], "mr": t["mr"], "group": q["group"]})
            rec["groups"].add(q["group"])
            if not rec.get("eslug"):
                rec["eslug"] = t.get("slug") or ""
    for rec in names.values():
        rec["class"] = classify(rec["name"], rec["groups"])
        rec["class_label"] = CLASS_LABEL[rec["class"]]
        rec["groups"] = sorted(rec["groups"])
        rec["qs"].sort(key=lambda x: -x["mentions"])
        rec["eng_word"] = "영어유치원" in rec["name"]
        if rec["class"] == "name_nori":
            rec["name_word"] = "놀이학교"
        elif rec["class"] == "name_engyuchi":
            rec["name_word"] = "영어유치원"
        else:
            rec["name_word"] = ""
    names_list = sorted(names.values(), key=lambda r: (-r["mentions"], r["name"]))
    by_class = {c: [r for r in names_list if r["class"] == c] for c in CLASS_ORDER}
    # slug uniqueness
    seen = {}
    for r in names_list:
        s = r["slug"]
        if s in seen:
            s = s + "-2"
            r["slug"] = s
        seen[s] = True

    # ---------- findings ---------------------------------------------------
    def qs_of(g):
        return [q for q in questions if q["group"] == g]

    def n_ent(qs):
        return sum(q["n_entities"] for q in qs)

    def n_resp(qs):
        return sum(len(q["responses"]) for q in qs)

    def n_ask(qs):
        return sum(q["n_ask"] for q in qs)

    def n_ans(qs):
        return sum(q["n_answered"] for q in qs)

    def class_count(g):
        c = {}
        for q in qs_of(g):
            for t in q["top"]:
                c[t["name"]] = classify(t["name"], {g})
        cnt = {}
        for nm, k in c.items():
            cnt[k] = cnt.get(k, 0) + 1
        return cnt, len(c)

    eng_c, eng_n = class_count("eng")
    nori_c, nori_n = class_count("nori")
    intl_c, intl_n = class_count("intl")
    forest_c, forest_n = class_count("forest")
    mont_c, mont_n = class_count("mont")

    zero_q = [q for q in questions if len(q["responses"]) == 0]
    zero_ans_q = [q for q in questions if len(q["responses"]) > 0 and q["n_answered"] == 0]
    trust = qs_of("trust")[0] if qs_of("trust") else None
    trust_names = [t["name"] for t in trust["top"]] if trust else []

    f = {
        "n_questions": len(questions),
        "n_responses": sum(len(q["responses"]) for q in questions),
        "n_ask": sum(q["n_ask"] for q in questions),
        "n_answered": sum(q["n_answered"] for q in questions),
        "n_names": len(names_list),
        "n_zero_q": len(zero_q),
        "zero_q": [q["text"] for q in zero_q],
        "eng_q": len(qs_of("eng")), "eng_names": eng_n, "eng_entities": n_ent(qs_of("eng")), "eng_resp": n_resp(qs_of("eng")),
        "eng_yuchiwon": len({t["name"] for q in qs_of("eng") for t in q["top"] if "유치원" in t["name"]}),
        "eng_engword": len({t["name"] for q in qs_of("eng") for t in q["top"] if "영어유치원" in t["name"]}),
        "eng_hagwon": eng_c.get("hagwon", 0), "eng_brand": eng_c.get("brand", 0), "eng_intl": eng_c.get("intl", 0),
        "eng_word_names": sorted([t["name"] for q in qs_of("eng") for t in q["top"] if "영어유치원" in t["name"]]),
        "nori_q": len(qs_of("nori")), "nori_names": nori_n, "nori_entities": n_ent(qs_of("nori")), "nori_resp": n_resp(qs_of("nori")),
        "nori_nori": nori_c.get("name_nori", 0), "nori_brand": nori_c.get("brand", 0),
        "intl_names": intl_n, "intl_entities": n_ent(qs_of("intl")), "intl_resp": n_resp(qs_of("intl")),
        "forest_names": forest_n, "forest_yuchiwon": forest_c.get("yuchiwon_real", 0) + forest_c.get("name_yuchiwon", 0), "forest_entities": n_ent(qs_of("forest")),
        "mont_names": mont_n, "mont_yuchiwon": mont_c.get("yuchiwon_real", 0) + mont_c.get("name_yuchiwon", 0), "mont_entities": n_ent(qs_of("mont")),
        "trust_resp": len(trust["responses"]) if trust else 0, "trust_answered": trust["n_answered"] if trust else 0,
        "trust_names": trust_names,
        "class_counts": {c: len(by_class[c]) for c in CLASS_ORDER},
        "eng_top": [t["name"] for t in qs_of("eng")[0]["top"][:4]] if qs_of("eng") else [],
        "forest_top": [t["name"] for t in qs_of("forest")[0]["top"][:3]] if qs_of("forest") else [],
    }
    f["eng_word_count"] = len(set(f["eng_word_names"]))

    groups_present = ["eng", "nori", "intl", "forest", "mont", "trust", "other", "none"]
    first_stats = {}
    for g in ["eng", "nori", "intl", "forest", "mont"]:
        ans = 0
        yuchi = nori = hagwon = 0
        fnames = []
        for q in qs_of(g):
            for r in q["responses"]:
                if r["n"] > 0 and r["top"]:
                    ans += 1
                    first = r["top"][0]
                    fnames.append(first)
                    if "유치원" in first:
                        yuchi += 1
                    if "놀이학교" in first:
                        nori += 1
                    if "학원" in first:
                        hagwon += 1
        first_stats[g] = {"answered": ans, "yuchi": yuchi, "nori": nori, "hagwon": hagwon, "names": fnames}
    f["first_stats"] = first_stats
    f["first_eng_nori_answered"] = first_stats["eng"]["answered"] + first_stats["nori"]["answered"]
    f["first_eng_nori_schoolname"] = first_stats["eng"]["yuchi"] + first_stats["nori"]["nori"]
    f["contrast"] = {"ink_paper": 15.02, "seal_paper": 5.1, "ink_soft_paper": 8.12, "muted_paper": 4.78}
    f["eng_pct"] = round(100 * f["eng_yuchiwon"] / f["eng_names"]) if f["eng_names"] else 0
    f["forest_pct"] = round(100 * f["forest_yuchiwon"] / f["forest_names"]) if f["forest_names"] else 0
    f["mont_pct"] = round(100 * f["mont_yuchiwon"] / f["mont_names"]) if f["mont_names"] else 0
    f["refund_year"] = 1545000 * 12  # 교육부 2024 유아 사교육비 시험조사 — 영어학원(영어유치원) 월평균 154만 5천원 × 12
    f["refund_year_label"] = f"{f['refund_year']:,}"

    for g in ["eng", "nori", "intl", "forest", "mont", "trust", "other"]:
        f[g + "_qs"] = [q["slug"] for q in qs_of(g)]
        f[g + "_qtext"] = [q["text"] for q in qs_of(g)]
    f["eng_top_recs"] = [names[t["name"]] for q in qs_of("eng") for t in q["top"][:4] if t["name"] in names][:4]
    f["forest_top_recs"] = [names[t["name"]] for q in qs_of("forest") for t in q["top"][:3] if t["name"] in names][:3]
    f["intl_top_recs"] = [names[t["name"]] for q in qs_of("intl") for t in q["top"][:4] if t["name"] in names][:4]
    f["nori_top_recs"] = [names[t["name"]] for q in qs_of("nori") for t in q["top"][:4] if t["name"] in names][:4]
    group_summary = []
    for g in groups_present:
        qs = qs_of(g) if g != "none" else zero_q
        if g == "none":
            continue
        cl, nn = class_count(g)
        group_summary.append({
            "key": g, "label": GROUP_LABEL[g], "note": GROUP_NOTE[g],
            "qs": [q["slug"] for q in qs], "n_q": len(qs), "n_resp": n_resp(qs), "n_ans": n_ans(qs), "n_ask": n_ask(qs),
            "n_names": nn, "n_entities": n_ent(qs), "classes": cl,
            "top_names": [t["name"] for q in qs for t in q["top"][:6]][:8],
        })

    # ---------- 영어학원 카테고리 교차 확인 (같은 주) ----------
    with open(os.path.join(DATA_DIR, "crosscheck.json"), "r", encoding="utf-8") as fh:
        xraw = json.load(fh)
    xqs = xraw["questions"]
    nymap = {r["name"].lower(): r for r in names_list}
    union: dict[str, dict] = {}
    for qi, q in enumerate(xqs):
        for t in q["top"]:
            r = nymap.get(t["name"].lower())
            if r is not None:
                union.setdefault(r["name"], {})[qi] = [t["mentions"], t["models"]]
    for nm, d in union.items():
        nymap[nm.lower()]["x"] = {"yc": d.get(0), "hr": d.get(1), "sc": d.get(2)}
    young = xqs[0]
    overlap_young = []
    for t in young["top"]:
        r = nymap.get(t["name"].lower())
        if r is not None:
            overlap_young.append({"name": r["name"], "slug": r["slug"], "mentions": t["mentions"], "models": t["models"],
                                  "our_mentions": r["mentions"], "our_class": r["class_label"]})
    eng_first = [r["top"][0] for q in qs_of("eng") for r in q["responses"] if r["top"]]
    top3 = [r["name"] for r in f["eng_top_recs"][:3]]
    top3_hits = sum(1 for n in eng_first if any(t.lower() in n.lower() for t in top3))
    acad_names = [t["name"] for q in xqs for t in q["top"]]
    x = {
        "week": xraw["week_start"],
        "category": xraw["category"],
        "route": xraw["route"],
        "questions": xqs,
        "q_young": {"slug": young["slug"], "text": young["text"], "n_entities": young["n_entities"]},
        "q_high": {"slug": xqs[1]["slug"], "text": xqs[1]["text"], "n_entities": xqs[1]["n_entities"]},
        "q_mid": {"slug": xqs[2]["slug"], "text": xqs[2]["text"], "n_entities": xqs[2]["n_entities"]},
        "acad_entities": [q["n_entities"] for q in xqs],
        "acad_answered": [q["n_answered"] for q in xqs],
        "overlap_young": overlap_young,
        "overlap_young_n": len(overlap_young),
        "overlap_young_names": ", ".join(o["name"] for o in overlap_young),
        "union_n": len(union),
        "union_names": sorted(union.keys()),
        "yuchi_word_count": len({n for n in acad_names if ("유치원" in n or "놀이학교" in n)}),
        "eng_first_n": len(eng_first),
        "eng_top3": top3,
        "eng_top3_hits": top3_hits,
        "eng_top3_in_academy": [t for t in top3 if any(t.lower() in u.lower() for u in union)],
    }
    x_slugs = {"yc": young["slug"], "hr": xqs[1]["slug"], "sc": xqs[2]["slug"]}
    x_texts = {"yc": young["text"], "hr": xqs[1]["text"], "sc": xqs[2]["text"]}


    # ---------- Jinja ------------------------------------------------------
    env = Environment(loader=FileSystemLoader(TPL_DIR), autoescape=select_autoescape(["html", "xml"]),
                      trim_blocks=True, lstrip_blocks=True)
    with open(os.path.join(APP_DIR, "static", "style.css"), "r", encoding="utf-8") as fh:
        CSS_TEXT = fh.read()
    N_PAGES = 1 + 1 + len(names_list) + 1 + len(questions) + 1 + 1 + 1  # 홈·이름 목록·이름·질문 목록·질문·환불·근거·주소 지도
    env.globals.update({
        "site_base": SITE_BASE, "site_short": SITE_SHORT, "genrank_q": genrank_q, "genrank_c": genrank_c,
        "genrank_e": genrank_e, "naver_map": naver_map, "kakao_map": kakao_map, "official": OFFICIAL,
        "CLASS_LABEL": CLASS_LABEL, "GROUP_LABEL": GROUP_LABEL,
        "css": CSS_TEXT, "x": x, "x_slugs": x_slugs, "x_texts": x_texts,
        "n_pages": N_PAGES, "dday": meta["dday"],
    })

    import make_og  # noqa: E402
    og_dir = os.path.join(APP_DIR, "og")
    os.makedirs(og_dir, exist_ok=True)
    og_files = set()
    og_urls = {}
    wno = str(meta["week_number"])
    wk = meta["week_label"]

    def og(name: str, **kw):
        path = os.path.join(og_dir, name + ".png")
        if not os.path.exists(path):
            make_og.make_og(path, seal=wno, **kw)
        og_files.add(name + ".png")
        og_urls[name] = f"{SITE_BASE}/og/{name}.png"
        return og_urls[name]

    og("home", kicker=f"GenRank.com {wk} · 어린이집 및 유치원 15개 질문", title="유치원인 척", sub="AI가 추천한 ‘영어유치원’은 유치원이 아닙니다 — 원비 내기 전 법적 이름부터", footer="출처: GenRank.com · " + SITE_SHORT + "/")
    og("names", kicker="AI 6곳이 이름 댄 곳 350", title="이름 350개 — 유치원인지 학원인지", sub="이름에 ‘유치원’·‘놀이학교’가 들어가도 유치원이 아닙니다", footer=f"GenRank.com {wk} · {SITE_SHORT}/names/")
    og("qs", kicker="어린이집 및 유치원 질문 15개", title="AI 6곳에 이렇게 물었습니다", sub="영어유치원·놀이학교·국제학교 유치부·숲유치원·몬테소리", footer=f"GenRank.com {wk} · {SITE_SHORT}/q/")
    og("refund", kicker="학원법 시행령 제18조 · 별표 4", title="원비 환불, 얼마 돌려받나", sub="교습 시작 전 전액 · 1/3 전 2/3 · 1/2 전 1/2 · 1/2 후 없음", footer="학원의 설립·운영 및 과외교습에 관한 법률 시행령 · " + SITE_SHORT + "/refund/")
    og("about", kicker="계산법 · 공식 자료 · 한계", title="이 판정의 근거", sub="유아교육법 제28조의2 · 교육부 카드뉴스 · 유치원알리미", footer=f"출처: GenRank.com · {SITE_SHORT}/about/")

    pages = []
    page_rows = []
    import html as _htmlmod

    def render(tpl, ctx, out_path, canonical_path, og_name, index=True):
        out_file = os.path.join(APP_DIR, out_path)
        os.makedirs(os.path.dirname(out_file), exist_ok=True)
        depth = out_path.count("/")
        rel = "../" * depth if depth else "./"
        ctx = dict(ctx)
        ctx.update({"meta": meta, "rel": rel, "canonical": SITE_BASE + canonical_path,
                    "og_image_url": og_urls.get(og_name, og_urls["home"])})
        html = env.get_template(tpl).render(**ctx)
        with open(out_file, "w", encoding="utf-8") as fh:
            fh.write(html)
        pages.append(canonical_path)
        if index:
            mt = re.search(r"<title>(.*?)</title>", html, re.S)
            md = re.search(r'<meta name="description" content="([^"]*)"', html)
            mo = re.search(r'<meta property="og:image" content="([^"]*)"', html)
            page_rows.append({
                "path": canonical_path,
                "href": canonical_path.lstrip("/") + ("index.html" if canonical_path.endswith("/") else ""),
                "title": _htmlmod.unescape(mt.group(1)).strip() if mt else "",
                "desc": _htmlmod.unescape(md.group(1)).strip() if md else "",
                "og": (mo.group(1) if mo else "").replace(SITE_BASE + "/", ""),
            })

    # names list
    render("names.html", {"f": f, "by_class": by_class, "names_list": names_list, "classes": CLASS_ORDER},
           "names/index.html", "/names/", "names")

    # name pages
    for r in names_list:
        ogn = "n-" + r["slug"]
        og(ogn, kicker=r["class_label"], title=r["name"], sub=f"AI 6곳이 이 이름을 {r['mentions']}번 불렀습니다",
           footer=f"GenRank.com {wk} · {SITE_SHORT}/n/{r['slug']}/", big=64)
        others = [x for x in by_class[r["class"]] if x["name"] != r["name"]][:8]
        render("name.html", {"r": r, "f": f, "others": others, "q_by_slug": {q["slug"]: q for q in questions}},
               f"n/{r['slug']}/index.html", f"/n/{r['slug']}/", ogn)

    # questions index
    render("questions.html", {"questions": questions, "f": f, "group_summary": group_summary, "category": category},
           "q/index.html", "/q/", "qs")

    # question pages
    for q in questions:
        ogn = "q-" + q["slug"]
        og(ogn, kicker=f"{q['group_label']} · GenRank.com {wk}", title=q["text"],
           sub=(f"되묻기 {q['n_ask']}곳 · 가게 이름 {q['n_entities']}곳" if q["n_ask"] else f"AI 6곳 중 {q['n_answered']}곳이 이름을 댐 · {q['n_entities']}곳"),
           footer=f"출처: GenRank.com · {SITE_SHORT}/q/{q['slug']}/", big=62)
        qnames = []
        for t in q["top"]:
            if t["name"] in names:
                rr = dict(names[t["name"]])
                rr["q_mentions"] = t["mentions"]
                rr["q_models"] = t["models"]
                rr["q_mr"] = t["mr"]
                qnames.append(rr)
        render("question.html", {"q": q, "qnames": qnames, "f": f, "questions": questions},
               f"q/{q['slug']}/index.html", f"/q/{q['slug']}/", ogn)

    # refund
    render("refund.html", {"f": f}, "refund/index.html", "/refund/", "refund")

    # about
    render("about.html", {"f": f, "models": models, "category": category, "questions": questions},
           "about/index.html", "/about/", "about")

    # home — 쪽별 제목·공유 그림 표본(검색 노출 근거)을 넣어 마지막에 만든다
    def _find(path_prefix):
        return next((p for p in page_rows if p["path"].startswith(path_prefix)), None)

    sample_prefixes = ["/names/", "/n/rise-영어유치원/", "/n/폴리어학원/", "/n/서강-slp/", "/q/care-childcare-transactional-english-kindergarten/", "/refund/", "/about/"]
    page_samples = [p for p in (_find(pre) for pre in sample_prefixes) if p]
    render("home.html", {"f": f, "groups": group_summary, "names_top": names_list[:24], "questions": questions,
                         "category": category, "q_by_slug": {q["slug"]: q for q in questions},
                         "page_samples": page_samples},
           "index.html", "/", "home")
    page_rows.sort(key=lambda p: p["path"])
    render("pages.html", {"f": f, "page_rows": page_rows}, "pages/index.html", "/pages/", "about")

    # 404
    with open(os.path.join(APP_DIR, "404.html"), "w", encoding="utf-8") as fh:
        fh.write(f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>찾을 수 없어요 — 유치원인 척</title><meta name="robots" content="noindex"><link rel="canonical" href="{SITE_BASE}/">
<link rel="stylesheet" href="/konenne-toolkit/yuchiwon-cheok/static/style.css"></head>
<body data-page="404" data-root="/konenne-toolkit/yuchiwon-cheok/">
<main id="main"><section class="wrap page"><p class="kicker">404</p><h1>그 이름은 이번 호에 없어요</h1>
<p class="lead-in">첫 화면에서 이름을 넣어 확인하거나 <a href="/konenne-toolkit/yuchiwon-cheok/names/">AI가 댄 이름 350개</a>에서 찾아보세요.</p></section></main></body></html>""")

    # sitemap / robots
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in sorted(pages):
        sm.append(f"  <url><loc>{SITE_BASE}{u}</loc><lastmod>{meta['week_start']}</lastmod></url>")
    sm.append("</urlset>")
    with open(os.path.join(APP_DIR, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(sm))
    with open(os.path.join(APP_DIR, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_BASE}/sitemap.xml\n")

    # prune og / stale files not needed
    for fn in os.listdir(og_dir):
        if fn not in og_files:
            os.remove(os.path.join(og_dir, fn))

    # browser index (names + questions)
    idx = [{"n": r["name"], "s": r["slug"], "c": r["class"], "l": r["class_label"], "m": r["mentions"], "e": r.get("eslug", ""),
            "a": r.get("x"), "w": meta["week_start"],
            "q": [{"s": x["slug"], "t": x["text"], "m": x["mentions"], "d": x["models"]} for x in r["qs"]]} for r in names_list]
    with open(os.path.join(DATA_DIR, "names_index.json"), "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, separators=(",", ":"))
    site = {"meta": meta, "findings": f, "groups": group_summary, "category": category, "crosscheck": x,
            "questions": [{"slug": q["slug"], "text": q["text"], "group": q["group"], "group_label": q["group_label"],
                           "n_answered": q["n_answered"], "n_ask": q["n_ask"], "n_entities": q["n_entities"]} for q in questions]}
    with open(os.path.join(DATA_DIR, "site.json"), "w", encoding="utf-8") as fh:
        json.dump(site, fh, ensure_ascii=False, separators=(",", ":"))

    print("pages:", len(pages), "| og:", len(og_files), "| names:", len(names_list))
    print("findings:", json.dumps({k: f[k] for k in ("n_questions", "n_responses", "n_ask", "n_answered", "n_names", "eng_names", "eng_yuchiwon", "eng_hagwon", "eng_word_count", "nori_names", "nori_nori", "intl_names", "forest_names", "forest_yuchiwon", "mont_names", "mont_yuchiwon", "n_zero_q")}, ensure_ascii=False))
    print("class counts:", f["class_counts"])


if __name__ == "__main__":
    main()
