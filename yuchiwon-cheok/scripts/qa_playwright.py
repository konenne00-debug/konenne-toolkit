#!/usr/bin/env python3
"""유치원인 척 — Playwright 로컬 QA + 스크린샷."""
from __future__ import annotations

import functools
import http.server
import json
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SHOT_DIR = os.path.join(APP_DIR, "screenshots")
PORT = 8781
BASE = f"http://127.0.0.1:{PORT}"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=APP_DIR)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main() -> int:
    os.makedirs(SHOT_DIR, exist_ok=True)
    httpd = serve()
    failures = []
    console_errors = []
    with open(os.path.join(APP_DIR, "data", "names_index.json"), encoding="utf-8") as f:
        names = json.load(f)
    ex_name = next(n for n in names if n["n"] == "RISE 영어유치원")
    ex_hagwon = next(n for n in names if n["c"] == "hagwon")
    ex_intl = next(n for n in names if n["c"] == "intl")
    print("examples:", ex_name["s"], "|", ex_hagwon["n"], "|", ex_intl["n"])

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", accept_downloads=True)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = ctx.new_page()
        pg.on("console", lambda m: console_errors.append("console:" + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: console_errors.append("pageerror:" + str(e)))

        # home
        pg.goto(BASE + "/index.html", wait_until="networkidle")
        pg.wait_for_timeout(300)
        print("home h1:", pg.locator("h1").inner_text(), "| sub:", pg.locator(".hero-sub").inner_text())
        ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print("home overflow:", ov)
        if ov > 0:
            failures.append(f"home overflow {ov}")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-home.png"))
        pg.locator("#check").scroll_into_view_if_needed(); pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-check.png"))
        # check: 폴리어학원
        pg.fill("#name-input", "폴리어학원")
        pg.locator("#check-form button[type=submit]").click()
        pg.wait_for_timeout(400)
        v = pg.locator("#check-result").inner_text()
        print("check 폴리어학원:", v.replace("\n", " | ")[:120])
        if "학원입니다" not in v:
            failures.append("check 폴리어학원 verdict")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-check-hagwon.png"))
        # check: RISE 영어유치원
        pg.fill("#name-input", "RISE 영어유치원")
        pg.locator("#check-form button[type=submit]").click()
        pg.wait_for_timeout(300)
        v = pg.locator("#check-result").inner_text()
        print("check RISE:", v.replace("\n", " | ")[:120])
        if "유치원이 아닙니다" not in v:
            failures.append("check RISE verdict")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-check-yuchiwon.png"))
        # check: unknown
        pg.fill("#name-input", "없는이름xyz")
        pg.locator("#check-form button[type=submit]").click()
        pg.wait_for_timeout(300)
        v = pg.locator("#check-result").inner_text()
        print("check unknown:", v.replace("\n", " | ")[:100])
        if "확인 필요" not in v:
            failures.append("check unknown verdict")
        # check: empty -> status
        pg.fill("#name-input", "")
        pg.locator("#check-form button[type=submit]").click()
        pg.wait_for_timeout(200)
        st = pg.locator("#check-status").inner_text()
        print("check empty status:", st)
        if "이름을 넣어" not in st:
            failures.append("check empty message")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-ba.png"), clip={"x": 0, "y": 0, "width": 1280, "height": 900}) if False else None
        pg.locator(".ba").scroll_into_view_if_needed(); pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-contrast.png"))
        pg.locator("#findings-title").scroll_into_view_if_needed(); pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-findings.png"))

        # name page (RISE 영어유치원)
        pg.goto(BASE + "/n/" + ex_name["s"] + "/index.html", wait_until="networkidle")
        pg.wait_for_timeout(250)
        print("name page h1:", pg.locator("h1").inner_text(), "| verdict:", pg.locator(".stamp").first.inner_text())
        ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        if ov > 0:
            failures.append(f"name overflow {ov}")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-name.png"))
        pg.locator(".copy-btn, [data-copy]").first.click()
        pg.wait_for_timeout(300)
        print("copy status:", pg.locator("#page-status").inner_text()[:60])
        # 내 목록에 담기
        pg.locator("#save-name-btn").click()
        pg.wait_for_timeout(200)
        print("save btn:", pg.locator("#save-name-btn").inner_text(), "| pressed:", pg.locator("#save-name-btn").get_attribute("aria-pressed"))
        if pg.locator("#save-name-btn").get_attribute("aria-pressed") != "true":
            failures.append("save name toggle failed")
        # ics from name page
        try:
            with pg.expect_download(timeout=5000) as dl:
                pg.locator("#ics-btn").click()
            print("ics download:", dl.value.suggested_filename)
        except Exception as e:
            failures.append(f"ics download failed: {e}")
        # home mylist shows saved name
        pg.goto(BASE + "/index.html", wait_until="networkidle")
        pg.wait_for_timeout(250)
        ml = pg.locator("#mylist-body").inner_text()
        print("mylist on home:", ml.replace("\n", " | ")[:90])
        if "RISE 영어유치원" not in ml:
            failures.append("mylist not rendered on home")
        pg.locator("#mylist").scroll_into_view_if_needed(); pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-mylist.png"))
        try:
            with pg.expect_download(timeout=5000) as dl:
                pg.locator("#ics-home").click()
            print("ics home download:", dl.value.suggested_filename)
        except Exception as e:
            failures.append(f"ics-home download failed: {e}")
        pg.goto(BASE + "/n/" + ex_name["s"] + "/index.html", wait_until="networkidle")
        pg.wait_for_timeout(200)
        # share card etc not in v8

        # names list + filter
        pg.goto(BASE + "/names/index.html", wait_until="networkidle")
        pg.wait_for_timeout(250)
        total_vis = pg.locator(".name-grid li:not([hidden])").count()
        pg.fill("#name-filter", "영어유치원")
        pg.wait_for_timeout(250)
        filtered = pg.locator(".name-grid li:not([hidden])").count()
        print("names total:", total_vis, "| filtered(영어유치원):", filtered, "| count text:", pg.locator("#filter-count").inner_text())
        if not (0 < filtered < total_vis):
            failures.append("name filter broken")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-names.png"))
        pg.fill("#name-filter", "")

        # question page
        pg.goto(BASE + "/q/care-childcare-transactional-english-kindergarten/index.html", wait_until="networkidle")
        pg.wait_for_timeout(250)
        print("question h1:", pg.locator("h1").inner_text()[:60], "| rows:", pg.locator(".dist-table tbody tr").count())
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-question.png"))
        pg.goto(BASE + "/q/index.html", wait_until="networkidle")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-questions.png"))
        pg.goto(BASE + "/about/index.html", wait_until="networkidle")
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-about.png"))

        # refund calculator
        pg.goto(BASE + "/refund/index.html", wait_until="networkidle")
        pg.wait_for_timeout(300)
        a = pg.locator("#rr-amount").inner_text()
        d = pg.locator("#rr-detail").inner_text()
        print("refund default:", a, "|", d[:90])
        if "4,000,000원" not in a:
            failures.append(f"refund default expected 4,000,000원 got {a}")
        pg.fill("#ratio", "60")
        pg.locator("#refund-form button[type=submit]").click()
        pg.wait_for_timeout(200)
        a2 = pg.locator("#rr-amount").inner_text()
        print("refund ratio 60:", a2)
        if "0원" != a2:
            failures.append(f"refund ratio60 expected 0원 got {a2}")
        pg.check('input[name="mode"][value="multi"]')
        pg.wait_for_timeout(200)
        a3 = pg.locator("#rr-amount").inner_text()
        d3 = pg.locator("#rr-detail").inner_text()
        print("refund multi:", a3, "|", d3[:100])
        if "3,150,000원" not in a3:
            failures.append(f"refund multi expected 3,150,000원 got {a3}")
        pg.fill("#monthly", "0")
        pg.locator("#refund-form button[type=submit]").click()
        pg.wait_for_timeout(200)
        st_r = pg.locator("#refund-status").inner_text()
        print("refund invalid status:", st_r[:60])
        if not st_r:
            failures.append("refund invalid message missing")
        pg.locator("#refund-reset").click()
        pg.locator("#refund-form").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOT_DIR, "desktop-refund.png"))

        # sim=slow: 1.2s 뒤 느린 응답 안내
        pg.goto(BASE + "/index.html?sim=slow", wait_until="domcontentloaded")
        pg.wait_for_timeout(1600)
        st_slow = pg.locator("#check-status").inner_text()
        print("sim=slow status:", st_slow[:50])
        if "오래 걸리고" not in st_slow:
            failures.append(f"sim=slow message missing: {st_slow}")
        pg.wait_for_timeout(2600)
        v_slow = pg.locator("#check-result").inner_text()
        print("sim=slow result:", v_slow.replace("\n", " | ")[:70])
        if "폴리어학원" not in v_slow:
            failures.append("sim=slow did not resolve")
        # sim states
        pg.goto(BASE + "/index.html?sim=datafail", wait_until="networkidle")
        pg.wait_for_timeout(200)
        st_df = pg.locator("#check-status").inner_text()
        print("sim=datafail:", st_df[:60])
        if "불러오지 못했어요" not in st_df:
            failures.append("sim=datafail message missing")
        pg.goto(BASE + "/index.html?sim=empty", wait_until="networkidle")
        pg.wait_for_timeout(500)
        v_em = pg.locator("#check-result").inner_text()
        print("sim=empty verdict:", v_em.replace("\n", " | ")[:90])
        if "없는이름xyz" not in v_em:
            failures.append("sim=empty failed")
        ctx.close()

        # mobile 390
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", device_scale_factor=2)
        mp = mctx.new_page()
        mp.on("console", lambda m: console_errors.append("console(m):" + m.text) if m.type == "error" else None)
        mp.on("pageerror", lambda e: console_errors.append("pageerror(m):" + str(e)))
        mobiles = [
            ("index.html", "mobile-home.png"),
            ("n/" + ex_name["s"] + "/index.html", "mobile-name.png"),
            ("refund/index.html", "mobile-refund.png"),
            ("names/index.html", "mobile-names.png"),
            ("q/care-childcare-transactional-english-kindergarten/index.html", "mobile-question.png"),
            ("about/index.html", "mobile-about.png"),
        ]
        for path, shot in mobiles:
            mp.goto(BASE + "/" + path, wait_until="networkidle")
            mp.wait_for_timeout(250)
            ov = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if ov > 0:
                off = mp.evaluate("""() => Array.from(document.querySelectorAll('body *')).filter(e => e.getBoundingClientRect().right > window.innerWidth + 1).slice(0,5).map(e => e.tagName + '.' + (e.className||'').toString().slice(0,40))""")
                failures.append(f"mobile {path} overflow {ov} {off}")
            mp.screenshot(path=os.path.join(SHOT_DIR, shot))
        # mobile check interaction
        mp.goto(BASE + "/index.html", wait_until="networkidle")
        mp.fill("#name-input", "위즈아일랜드")
        mp.locator("#check-form button[type=submit]").click()
        mp.wait_for_timeout(400)
        mp.locator("#check").scroll_into_view_if_needed(); mp.wait_for_timeout(200)
        mp.screenshot(path=os.path.join(SHOT_DIR, "mobile-check.png"))
        # 360
        mp.set_viewport_size({"width": 360, "height": 780})
        for path in ["index.html", "n/" + ex_name["s"] + "/index.html", "refund/index.html", "names/index.html", "q/index.html"]:
            mp.goto(BASE + "/" + path, wait_until="networkidle")
            ov = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            print(f"360 {path} overflow:", ov)
            if ov > 0:
                failures.append(f"360 {path} overflow {ov}")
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
