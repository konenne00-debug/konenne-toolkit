#!/usr/bin/env python3
"""Pre-publish checks for the built site (docs/) and repository.

- no API key pattern (grk_...) in the repository or built files
- every page has a title, description, canonical, og:image and "출처: GenRank.com"
- every og:image points at a file that exists in docs/
- sitemap.xml URLs map to files in docs/, and every page is listed
- only 404.html carries noindex
Exit code 0 when everything passes.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

APP = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS = os.path.join(APP, "docs")
BASE_URL = "https://konenne00-debug.github.io/konenne-toolkit/dday-decision"
BASE_MARK = "/dday-decision"


def main() -> int:
    global DOCS
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None, help="built site directory (default: <app>/docs)")
    args = ap.parse_args()
    if args.out:
        DOCS = os.path.abspath(args.out)

    errors: list[str] = []
    warnings: list[str] = []

    # 1) key pattern scan across the repo (skip .git)
    key_re = re.compile(r"grk_[A-Za-z0-9]{8,}")
    for root, dirs, files in os.walk(APP):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for f in files:
            if f.endswith((".png", ".jpg", ".ico")):
                continue
            p = os.path.join(root, f)
            try:
                text = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            if key_re.search(text):
                errors.append(f"key-like pattern found in {os.path.relpath(p, APP)}")
            if "GENRANK_API_KEY=" in text and not f.endswith((".md", ".py", ".yml")):
                warnings.append(f"GENRANK_API_KEY= mention in {os.path.relpath(p, APP)}")

    # 2) page checks
    html_files = []
    SKIP_DIRS = {"templates", "static", "scripts", "screenshots", "data", "og", ".git", "__pycache__"}
    for root, dirs, files in os.walk(DOCS):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".html"):
                html_files.append(os.path.join(root, f))
    pages = 0
    for p in sorted(html_files):
        s = open(p, encoding="utf-8").read()
        rel = os.path.relpath(p, DOCS)
        if "<title>" not in s or len(re.search(r"<title>(.*?)</title>", s, re.S).group(1).strip()) < 8:
            errors.append(f"{rel}: missing/too short <title>")
        if 'name="description"' not in s:
            errors.append(f"{rel}: missing meta description")
        if 'rel="canonical"' not in s:
            errors.append(f"{rel}: missing canonical")
        mc = re.search(r'rel="canonical" href="([^"]+)"', s)
        if not mc or not mc.group(1).startswith(BASE_URL + "/"):
            errors.append(f"{rel}: canonical not under {BASE_URL}/: {mc.group(1) if mc else '?'}")
        if re.search(r'(?:href|src)="/', s):
            errors.append(f"{rel}: root-absolute href/src would break under subpath")
        if "github.io/dday-decision" in s:
            errors.append(f"{rel}: stale base URL (github.io/dday-decision without konenne-toolkit)")
        m = re.search(r'property="og:image" content="([^"]+)"', s)
        if not m:
            errors.append(f"{rel}: missing og:image")
        else:
            og = m.group(1)
            local = og[len(BASE_URL):] if og.startswith(BASE_URL) else None
            if not local or not os.path.exists(os.path.join(DOCS, local.lstrip("/"))):
                errors.append(f"{rel}: og:image file missing or wrong base: {og}")
        if rel != "404.html":
            if 'name="robots" content="noindex"' in s:
                errors.append(f"{rel}: unexpected noindex")
            if "출처: GenRank.com" not in s:
                errors.append(f"{rel}: missing '출처: GenRank.com'")
            pages += 1
        if rel.startswith("items/") and rel != "items/index.html":
            if "genrank.com/ko-kr/c/" not in s or "genrank.com/ko-kr/q/" not in s or "genrank.com/ko-kr/e/" not in s:
                errors.append(f"{rel}: missing GenRank.com links (category/question/entity)")

    # 3) sitemap
    sm = open(os.path.join(DOCS, "sitemap.xml"), encoding="utf-8").read()
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    listed = set()
    for loc in locs:
        if not loc.startswith(BASE_URL + "/"):
            errors.append(f"sitemap: loc not under {BASE_URL}/: {loc}")
            continue
        local = loc[len(BASE_URL):].lstrip("/")
        target = os.path.join(DOCS, local, "index.html") if not local.endswith(".html") else os.path.join(DOCS, local)
        if not os.path.exists(target):
            errors.append(f"sitemap: {loc} has no file {os.path.relpath(target, DOCS)}")
        listed.add(os.path.relpath(target, DOCS))
    for p in html_files:
        rel = os.path.relpath(p, DOCS)
        if rel == "404.html":
            continue
        if rel not in listed:
            errors.append(f"sitemap: {rel} is not listed")
    if len(locs) != pages:
        errors.append(f"sitemap: {len(locs)} urls vs {pages} indexable pages")

    # 4) robots + nojekyll
    robots = open(os.path.join(DOCS, "robots.txt"), encoding="utf-8").read()
    if "Disallow: /" in robots:
        errors.append("robots.txt disallows crawling")
    if f"Sitemap: {BASE_URL}/sitemap.xml" not in robots:
        errors.append("robots.txt sitemap line does not match base URL")
    if not os.path.exists(os.path.join(DOCS, ".nojekyll")):
        errors.append(".nojekyll missing in docs/")
    if not os.path.exists(os.path.join(DOCS, "assets", "data.js")):
        errors.append("assets/data.js missing")

    # 5) snapshot meta
    snap = json.load(open(os.path.join(APP, "data", "snapshot.json"), encoding="utf-8"))
    meta = snap.get("meta", {})
    for k in ("week_start", "week_label", "week_code", "methodology_version", "fetched_at", "generated_by", "endpoints", "run_status"):
        if not meta.get(k):
            errors.append(f"snapshot meta missing {k}")
    if not os.path.exists(os.path.join(APP, "scripts", "fetch_genrank.py")):
        errors.append("scripts/fetch_genrank.py (API v2 caller) is missing")
    wf_root = os.path.join(APP, "..", ".github", "workflows", "update-dday-genrank.yml")
    wf_nested = os.path.join(APP, ".github", "workflows", "update-dday-genrank.yml")
    if not (os.path.exists(wf_root) or os.path.exists(wf_nested)):
        warnings.append("weekly workflow update-dday-genrank.yml not found (.github/workflows next to the app or inside it)")

    print(f"pages checked: {pages} (+404), sitemap urls: {len(locs)}, html files: {len(html_files)}")
    print(f"snapshot week: {meta.get('week_label')} ({meta.get('week_start')}), fetched {meta.get('fetched_at')}")
    for w in warnings:
        print("WARN", w)
    if errors:
        print(f"FAILED with {len(errors)} problem(s):")
        for e in errors:
            print(" -", e)
        return 1
    print("OK: all checks passed (no key pattern, metadata, og images, sitemap, attribution, GenRank links)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
