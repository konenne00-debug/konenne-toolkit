#!/usr/bin/env python3
"""동네 한 마디 — Playwright 로컬 QA + 스크린샷.

1) 127.0.0.1 에 정적 서버를 띄우고
2) 데스크톱(1280×900)·모바일(390×844)에서 첫 화면·동네·질문·업종·계산법 페이지의
   콘솔 오류 / 가로 넘침을 재고
3) 동네 검색·0건 안내·위치로 찾기·복사·찜·저장·공유 카드 PNG·캘린더(.ics)를 눌러 본다.
"""
from __future__ import annotations

import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SHOT_DIR = os.path.join(APP_DIR, "screenshots")
PORT = 8771
BASE = f"http://127.0.0.1:{PORT}"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=APP_DIR)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def main() -> int:
    os.makedirs(SHOT_DIR, exist_ok=True)
    httpd = serve()
    failures = []
    console_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ---------- desktop ----------
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", accept_downloads=True)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = ctx.new_page()
        pg.on("console", lambda m: console_errors.append("console:" + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: console_errors.append("pageerror:" + str(e)))

        pg.goto(BASE + "/index.html", wait_until="networkidle")
        pg.wait_for_timeout(300)
        print("home title:", pg.title())
        print("h1:", pg.locator("h1").inner_text().replace("\n", " "))
        print("counts: findings", pg.locator(".findings li").count(), "| dict rows", pg.locator(".dict-table tbody tr").count(),
              "| tally rows", pg.locator(".tally-table tbody tr").count(), "| ba cols", pg.locator(".ba-col").count())
        ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print("desktop home overflow:", ov)
        if ov > 0:
            failures.append(f"desktop home overflow {ov}")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-home.png"))
        pg.locator(".ba").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-beforeafter.png"))
        pg.locator("#findings-title").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-findings.png"))
        pg.locator("#dict").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-dict.png"))
        pg.locator("#cat-title").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-tally.png"))

        # search: 청량리 → seoul-dongdaemun
        pg.goto(BASE + "/index.html", wait_until="networkidle")
        pg.fill("#region-input", "청량리")
        pg.locator("#pick-form button[type=submit]").click()
        pg.wait_for_url("**/d/seoul-dongdaemun/index.html", timeout=5000)
        pg.wait_for_load_state("networkidle")
        print("search 청량리 →", pg.url.split("/dongne-hanmadi")[-1], "| h1:", pg.locator("h1").inner_text())
        if pg.locator("h1").inner_text() != "청량리 미용실 추천해 줘":
            failures.append("region h1 mismatch after search")
        pg.wait_for_timeout(200)
        print("call30 steps:", pg.locator(".call30 .steps li").count(), "| copy-inline:", pg.locator(".copy-inline").count())
        pg.locator(".copy-inline").first.click()
        pg.wait_for_timeout(300)
        print("copy-inline status:", pg.locator("#page-status").inner_text()[:50])
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-region.png"))
        ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print("desktop region overflow:", ov)
        if ov > 0:
            failures.append(f"desktop region overflow {ov}")
        # region interactions
        pg.locator(".pick-btn").first.click()
        pressed = pg.locator(".pick-btn").first.get_attribute("aria-pressed")
        print("pick toggle aria-pressed:", pressed)
        if pressed != "true":
            failures.append("pick toggle failed")
        pg.locator(".save-btn").click()
        saved = pg.evaluate("localStorage.getItem('dongne.region')")
        print("saved region:", saved)
        if saved != "seoul-dongdaemun":
            failures.append("save region failed")
        pg.locator(".copy-btn").click()
        pg.wait_for_timeout(300)
        st = pg.locator("#page-status").inner_text()
        print("copy status:", st[:60])
        # share card download
        try:
            with pg.expect_download(timeout=5000) as dl:
                pg.locator(".card-btn").click()
            d = dl.value
            card_path = os.path.join(SHOT_DIR, "card-sample.png")
            d.save_as(card_path)
            print("card download:", d.suggested_filename, os.path.getsize(card_path), "bytes")
        except Exception as e:
            failures.append(f"card download failed: {e}")
        # ics download
        try:
            with pg.expect_download(timeout=5000) as dl:
                pg.locator("#ics-btn").click()
            print("ics download:", dl.value.suggested_filename)
        except Exception as e:
            failures.append(f"ics download failed: {e}")

        # 0건 search
        pg.goto(BASE + "/index.html", wait_until="networkidle")
        pg.fill("#region-input", "없는동네xyz")
        pg.locator("#pick-form button[type=submit]").click()
        pg.wait_for_timeout(300)
        st = pg.locator("#pick-status").inner_text()
        print("empty search status:", st[:80])
        if "이번 호에 없어요" not in st:
            failures.append("empty search message missing")

        # saved line visible on home (after save)
        pg.wait_for_timeout(300)
        saved_visible = pg.locator("#saved-line").is_visible()
        print("saved-line visible on home:", saved_visible)
        if not saved_visible:
            failures.append("saved-line not visible after saving")

        # sim states: datafail / empty / slow
        pg.goto(BASE + "/index.html?sim=datafail", wait_until="networkidle")
        pg.wait_for_timeout(200)
        st_df = pg.locator("#pick-status").inner_text()
        print("sim=datafail:", st_df[:60])
        if "불러오지 못했어요" not in st_df:
            failures.append("sim=datafail message missing")
        pg.goto(BASE + "/index.html?sim=empty", wait_until="networkidle")
        pg.wait_for_timeout(400)
        st_em = pg.locator("#pick-status").inner_text()
        print("sim=empty:", st_em[:50])
        if "이번 호에 없어요" not in st_em:
            failures.append("sim=empty message missing")
        pg.goto(BASE + "/index.html?sim=slow", wait_until="networkidle")
        pg.click("#geo-btn")
        st_sl1 = pg.locator("#pick-status").inner_text()
        pg.wait_for_timeout(4300)
        st_sl2 = pg.locator("#pick-status").inner_text()
        print("sim=slow:", st_sl1[:20], "→", st_sl2[:40])
        if "늦어요" not in st_sl2:
            failures.append("sim=slow message missing")
        cd = pg.locator("#countdown").inner_text()
        print("countdown:", cd[:50])

        # other pages desktop
        for path, shot in [
            ("d/index.html", "desktop-districts.png"),
            ("c/services-beauty-hair/index.html", "desktop-category.png"),
            ("c/services-events-florists/index.html", "desktop-category-florist.png"),
            ("q/beauty-hair-best-barber-shop/index.html", "desktop-question.png"),
            ("q/events-florists-best-wreath/index.html", "desktop-question-florist.png"),
            ("about/index.html", "desktop-about.png"),
        ]:
            pg.goto(BASE + "/" + path, wait_until="networkidle")
            pg.wait_for_timeout(200)
            ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if ov > 0:
                failures.append(f"desktop {path} overflow {ov}")
            pg.screenshot(path=os.path.join(SHOT_DIR, shot))
        ctx.close()

        # ---------- geolocation context (Busan Haeundae) ----------
        gctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", geolocation={"latitude": 35.1631, "longitude": 129.1636}, permissions=["geolocation"])
        gp = gctx.new_page()
        gp.on("console", lambda m: console_errors.append("console(geo):" + m.text) if m.type == "error" else None)
        gp.goto(BASE + "/index.html", wait_until="networkidle")
        gp.click("#geo-btn")
        try:
            gp.wait_for_url("**/d/busan-haeundae/index.html", timeout=6000)
            print("geo → ", gp.url.split("/dongne-hanmadi")[-1])
        except Exception as e:
            failures.append(f"geolocation nearest failed: {e} | status={gp.locator('#pick-status').inner_text()}")
        gctx.close()

        # ---------- mobile 390 ----------
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", device_scale_factor=2)
        mp = mctx.new_page()
        mp.on("console", lambda m: console_errors.append("console(m):" + m.text) if m.type == "error" else None)
        mp.on("pageerror", lambda e: console_errors.append("pageerror(m):" + str(e)))

        mobiles = [
            ("index.html", "mobile-home.png"),
            ("d/seoul-dongdaemun/index.html", "mobile-region.png"),
            ("c/services-beauty-hair/index.html", "mobile-category.png"),
            ("q/beauty-hair-best-barber-shop/index.html", "mobile-question.png"),
            ("d/index.html", "mobile-districts.png"),
            ("about/index.html", "mobile-about.png"),
            ("c/index.html", "mobile-categories.png"),
            ("q/index.html", "mobile-questions.png"),
        ]
        for path, shot in mobiles:
            mp.goto(BASE + "/" + path, wait_until="networkidle")
            mp.wait_for_timeout(250)
            ov = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            # find offending elements (if any)
            if ov > 0:
                offenders = mp.evaluate("""() => Array.from(document.querySelectorAll('body *')).filter(e => e.getBoundingClientRect().right > window.innerWidth + 1).slice(0,5).map(e => e.tagName + '.' + (e.className||'').toString().slice(0,40))""")
                failures.append(f"mobile {path} overflow {ov} {offenders}")
            mp.screenshot(path=os.path.join(SHOT_DIR, shot))
        # mobile home: before/after shot
        mp.goto(BASE + "/index.html", wait_until="networkidle")
        mp.locator(".ba").scroll_into_view_if_needed(); mp.wait_for_timeout(200)
        mp.screenshot(path=os.path.join(SHOT_DIR, "mobile-beforeafter.png"))
        # mobile 360 check
        mp.set_viewport_size({"width": 360, "height": 780})
        for path in ["index.html", "d/seoul-dongdaemun/index.html", "q/beauty-hair-best-barber-shop/index.html"]:
            mp.goto(BASE + "/" + path, wait_until="networkidle")
            ov = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            print(f"360px {path} overflow:", ov)
            if ov > 0:
                failures.append(f"360px {path} overflow {ov}")
        mctx.close()
        browser.close()

    httpd.shutdown()
    if console_errors:
        print("CONSOLE ERRORS:", console_errors[:10])
        failures.extend(console_errors[:5])
    if failures:
        print("FAILURES:")
        for f in failures:
            print("  -", f)
        return 1
    print("QA OK — console errors 0, no horizontal overflow, interactions pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
