#!/usr/bin/env python3
"""동네 한 마디 — 배포 전 점검.

- 모든 정적 HTML의 내부 링크(href/src)가 실제 파일을 가리키는가
- 페이지마다 title·meta description·canonical·og:image 가 있는가, og 이미지가 존재하는가
- sitemap.xml 의 모든 URL 에 대응하는 index.html 이 있는가
- 첫 HTML에 본문이 들어 있는가(정적 생성)
- noindex·차단이 없는가 (404 제외)
- API 키가 저장소 파일에 들어 있지 않은가
"""
from __future__ import annotations

import os
import re
import sys
import urllib.parse

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SITE_BASE = "https://konenne00-debug.github.io/konenne-toolkit/dongne-hanmadi"

HREF_RE = re.compile(r'(?:href|src)="([^"]+)"')
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)
DESC_RE = re.compile(r'<meta name="description" content="([^"]*)"')
CANON_RE = re.compile(r'<link rel="canonical" href="([^"]*)"')
OG_RE = re.compile(r'<meta property="og:image" content="([^"]*)"')


def main() -> int:
    errors = []
    warnings = []
    htmls = []
    for root, dirs, files in os.walk(APP_DIR):
        dirs[:] = [d for d in dirs if d not in ("scripts", "templates", "screenshots", ".git")]
        for fn in files:
            if fn.endswith(".html"):
                htmls.append(os.path.join(root, fn))
    htmls.sort()
    print("html files:", len(htmls))

    checked_links = 0
    missing_meta = 0
    for path in htmls:
        relp = os.path.relpath(path, APP_DIR)
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()
        is_404 = relp == "404.html"
        # required meta
        if not is_404:
            for name, rx in (("title", TITLE_RE), ("desc", DESC_RE), ("canonical", CANON_RE), ("og:image", OG_RE)):
                m = rx.search(html)
                if not m or not m.group(1).strip():
                    errors.append(f"{relp}: missing {name}")
                    missing_meta += 1
            m = OG_RE.search(html)
            if m:
                ogp = m.group(1).replace(SITE_BASE + "/", "")
                if not os.path.exists(os.path.join(APP_DIR, ogp)):
                    errors.append(f"{relp}: og image missing {ogp}")
            if 'content="noindex"' in html:
                errors.append(f"{relp}: noindex present")
            # first-HTML body content
            body = re.sub(r"<script.*?</script>", "", html, flags=re.S)
            body = re.sub(r"<style.*?</style>", "", body, flags=re.S)
            text = re.sub(r"<[^>]+>", " ", body)
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) < 400:
                errors.append(f"{relp}: first HTML text too short ({len(text)})")
            if "출처" not in html and "GenRank.com" not in html:
                errors.append(f"{relp}: no GenRank source text")
        # internal links
        for m in HREF_RE.finditer(html):
            href = m.group(1).strip()
            if not href or href.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "#")):
                continue
            target = href.split("#")[0].split("?")[0]
            if not target:
                continue
            base = os.path.dirname(path)
            if target.startswith("/konenne-toolkit/dongne-hanmadi/"):
                full = os.path.normpath(os.path.join(APP_DIR, target[len("/konenne-toolkit/dongne-hanmadi/"):]))
            else:
                full = os.path.normpath(os.path.join(base, target))
            checked_links += 1
            if not os.path.exists(full):
                errors.append(f"{relp}: broken link {href}")

    # sitemap
    sm_path = os.path.join(APP_DIR, "sitemap.xml")
    with open(sm_path, "r", encoding="utf-8") as f:
        sm = f.read()
    locs = re.findall(r"<loc>([^<]+)</loc>", sm)
    print("sitemap urls:", len(locs))
    for loc in locs:
        p = loc.replace(SITE_BASE, "").strip("/")
        f1 = os.path.join(APP_DIR, p, "index.html") if p else os.path.join(APP_DIR, "index.html")
        if not os.path.exists(f1):
            errors.append(f"sitemap: missing file for {loc}")

    # robots
    with open(os.path.join(APP_DIR, "robots.txt"), "r", encoding="utf-8") as f:
        robots = f.read()
    if "Disallow: /\n" in robots or "Disallow: / " in robots:
        errors.append("robots.txt disallows all")

    # key leak scan (source files only)
    key_like = re.compile(r"(grk_[A-Za-z0-9_\-]{10,}|GENRANK_API_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{12,})")
    for root, dirs, files in os.walk(APP_DIR):
        dirs[:] = [d for d in dirs if d not in (".git", "og", "screenshots")]
        for fn in files:
            if fn.endswith((".py", ".js", ".html", ".json", ".md", ".yml", ".yaml", ".txt", ".sh", ".xml")):
                fp = os.path.join(root, fn)
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    t = f.read()
                if key_like.search(t):
                    errors.append(f"possible API key in {os.path.relpath(fp, APP_DIR)}")

    print("internal links checked:", checked_links, "| missing meta:", missing_meta)
    if warnings:
        print("WARNINGS:")
        for w in warnings[:20]:
            print("  -", w)
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors[:40]:
            print("  -", e)
        return 1
    print("OK — no errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
