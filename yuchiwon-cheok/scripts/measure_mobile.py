#!/usr/bin/env python3
"""유치원인 척 v8.2 — 휴대폰 실측 + 화면 한 장(docs/screens.png) + docs/phone.md.

  LD_LIBRARY_PATH=... python3 scripts/measure_mobile.py

재는 것: 문서 가로 넘침(px) · 누를 자리 높이(px, 버튼·입력·메뉴·칩) · 글자 크기 · 대비(WCAG 상대휘도).
"""
from __future__ import annotations

import functools
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SHOT_DIR = os.path.join(APP_DIR, "screenshots")
DOCS = os.path.join(APP_DIR, "docs")
PORT = 8793
BASE = f"http://127.0.0.1:{PORT}"


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP_DIR))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def lum(hexcol: str) -> float:
    r, g, b = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a: str, b: str) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


MEASURE_JS = r"""
() => {
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && e.offsetParent !== null; };
  const taps = Array.from(document.querySelectorAll('button, .btn, input:not([type=hidden]):not([type=radio]):not([type=checkbox]), .nav a, .chips li a')).filter(vis);
  const hs = taps.map(e => Math.round(e.getBoundingClientRect().height));
  const small = taps.filter(e => e.getBoundingClientRect().height < 44).map(e => (e.tagName + '.' + (e.className || '')).slice(0, 40));
  const fs = (sel) => { const e = document.querySelector(sel); return e ? getComputedStyle(e).fontSize : null; };
  return {
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    tapCount: hs.length, tapMin: hs.length ? Math.min(...hs) : null, tapSmall: small.length, tapSmallList: small.slice(0, 5),
    body: fs('body'), h1: fs('h1'), lead: fs('.lead'), receipt: fs('.receipt'),
    cols: getComputedStyle(document.querySelector('.whip-stats') || document.body).gridTemplateColumns,
  };
}
"""

PAGES = [
    ("index.html", "홈"),
    ("n/rise-영어유치원/index.html", "이름 페이지"),
    ("names/index.html", "이름 350"),
    ("q/care-childcare-transactional-english-kindergarten/index.html", "질문"),
    ("refund/index.html", "환불 계산기"),
    ("about/index.html", "근거"),
    ("pages/index.html", "주소 지도"),
]
VIEWPORTS = [(390, 844, "390×844 (iPhone 12~15)"), (360, 780, "360×780 (갤럭시)"), (320, 640, "320×640 (최소)"), (1280, 900, "1280×900 (PC)")]


def main() -> int:
    os.makedirs(DOCS, exist_ok=True)
    httpd = serve()
    rows = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h, label in VIEWPORTS:
            ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR", device_scale_factor=2 if w < 700 else 1)
            pg = ctx.new_page()
            for path, name in PAGES:
                pg.goto(BASE + "/" + path, wait_until="networkidle")
                pg.wait_for_timeout(120)
                m = pg.evaluate(MEASURE_JS)
                rows.setdefault((path, name), {})[label] = m
            ctx.close()

        # 영수증 상태도 잰다 (홈에서 폴리어학원 입력)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", device_scale_factor=2)
        pg = ctx.new_page()
        pg.goto(BASE + "/index.html", wait_until="networkidle")
        pg.fill("#name-input", "폴리어학원")
        pg.click("#check-form button[type=submit]")
        pg.wait_for_timeout(400)
        receipt_m = pg.evaluate(MEASURE_JS)
        pg.locator("#check-result .receipt").screenshot(path=os.path.join(SHOT_DIR, "mobile-receipt.png"))
        ctx.close()

        # 화면 한 장 (docs/screens.png) — 휴대폰 4 + PC 4
        from PIL import Image, ImageDraw, ImageFont
        tiles = [
            ("mobile-home.png", "390×844 · 홈 첫 화면"),
            ("mobile-check.png", "390×844 · 영유 판정 영수증"),
            ("mobile-name.png", "390×844 · 이름 페이지"),
            ("mobile-refund.png", "390×844 · 환불 계산기"),
            ("desktop-home.png", "1280×900 · 홈"),
            ("desktop-check-yuchiwon.png", "1280×900 · 판정 영수증"),
            ("desktop-name.png", "1280×900 · 이름 페이지"),
            ("desktop-findings.png", "1280×900 · 이번 주 발견"),
        ]
        tw, cap, pad = 330, 26, 14
        row_h = [715, 232]          # 1행: 휴대폰 4장(390×844) · 2행: PC 4장(1280×900)
        W = pad + 4 * (tw + pad)
        H = pad + sum(h + cap + pad for h in row_h)
        sheet = Image.new("RGB", (W, H), "#f3eee0")
        dr = ImageDraw.Draw(sheet)
        try:
            font = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 15)
        except Exception:
            try:
                font = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 15)
            except Exception:
                font = ImageFont.load_default()
        for i, (fn, label) in enumerate(tiles):
            fp = os.path.join(SHOT_DIR, fn)
            if not os.path.exists(fp):
                continue
            im = Image.open(fp).convert("RGB")
            col, row = i % 4, i // 4
            th = row_h[row]
            im.thumbnail((tw, th))
            y = pad + sum(h + cap + pad for h in row_h[:row])
            x = pad + col * (tw + pad) + (tw - im.width) // 2
            sheet.paste(im, (x, y))
            dr.rectangle([x - 1, y - 1, x + im.width, y + im.height], outline="#1b1a16")
            dr.text((pad + col * (tw + pad), y + th + 2), label, fill="#1b1a16", font=font)
        sheet.save(os.path.join(DOCS, "screens.png"), optimize=True)
        b.close()
    httpd.shutdown()

    # ---- docs/phone.md ----
    lines = []
    lines.append("# 유치원인 척 v8.2 — 휴대폰 실측 (`docs/phone.md`)\n")
    lines.append("`scripts/measure_mobile.py` 가 Playwright(Chromium)로 빌드한 정적 사이트를 열어 직접 잰 값입니다.")
    lines.append("화면 여덟 장은 [`docs/screens.png`](screens.png) 한 장에 모았습니다.\n")
    lines.append("## 가로 넘침 — `scrollWidth − clientWidth` (px, 0이면 옆으로 넘치지 않음)\n")
    lines.append("| 쪽 | " + " | ".join(v[2] for v in VIEWPORTS) + " |")
    lines.append("|---|" + "---|" * len(VIEWPORTS))
    for (path, name), d in rows.items():
        lines.append(f"| {name} (`/{'' if path == 'index.html' else path.replace('index.html', '')}`) | " + " | ".join(str(d[v[2]]["overflow"]) + "px" for v in VIEWPORTS) + " |")
    lines.append("\n## 누를 자리 높이 (버튼 · 입력 · 메뉴 · 칩) — 390×844\n")
    lines.append("| 쪽 | 잰 자리 수 | 가장 작은 높이 | 44px 미만 |")
    lines.append("|---|---|---|---|")
    for (path, name), d in rows.items():
        m = d["390×844 (iPhone 12~15)"]
        lines.append(f"| {name} | {m['tapCount']} | {m['tapMin']}px | {m['tapSmall']}개 |")
    lines.append(f"| 홈 · 영수증 결과 | {receipt_m['tapCount']} | {receipt_m['tapMin']}px | {receipt_m['tapSmall']}개 |")
    lines.append("\n- 주요 단추(`.btn`)·입력칸·메뉴(`.nav a`)·예시 칩(`.chips li a`)은 `min-height: 44px` 이상으로 정했습니다(`static/style.css` `:root{--tap:44px}`). 작은 것은 글 안의 인라인 링크·`copy-inline` 뿐입니다.")
    lines.append("\n## 글자 크기 (390×844, computed style)\n")
    m = rows[("index.html", "홈")]["390×844 (iPhone 12~15)"]
    lines.append(f"- 본문 `body` {m['body']} · 히어로 `h1` {m['h1']} · 리드 `.lead` {m['lead']} · 영수증 `.receipt` {receipt_m['receipt']} (영수증 결과를 띄운 뒤 잼)")
    lines.append(f"- 반전 지표 `.whip-stats` 열: `{m['cols']}` (2열)")
    lines.append("\n## 색 대비 (WCAG 2.x 상대휘도, 종이 `#f3eee0` 위)\n")
    lines.append("| 글자 | 값 | 대비 |")
    lines.append("|---|---|---|")
    for nm, col in [("먹", "#1b1a16"), ("잉크 회색", "#4a463b"), ("흐린 회색", "#6e6859"), ("도장 붉은색", "#b33a26"), ("확인 초록", "#3d5a3a")]:
        lines.append(f"| {nm} | `{col}` | **{contrast(col, '#f3eee0'):.2f} : 1** |")
    lines.append("\n## 반응형 규칙 (모바일 우선)\n")
    lines.append("- 기본 1열 → `@media (min-width: 720px)` 이름 그리드 2열 · `760px` 수치 4열 · `860px` 푸터 3열 · `880px` 대조 2열")
    lines.append("- `@media (max-width: 640px)`: 좌우 여백 16px · 입력칸과 [판정 영수증 받기] 세로 1열(단추 가로 꽉 · 52px) · 영수증 머리 줄바꿈 · 안쪽 여백 14px · 표만 `.table-scroll` 안에서 가로 스크롤 · `.whip-stats` 2열")
    lines.append("- `prefers-reduced-motion`: 도장·인장 회전과 부드러운 스크롤 끔 · `@media print`: 머리·꼬리·단추 숨김")
    with open(os.path.join(DOCS, "phone.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote docs/phone.md · docs/screens.png · screenshots/mobile-receipt.png")
    bad = [k for k, d in rows.items() if any(d[v[2]]["overflow"] > 0 for v in VIEWPORTS)]
    print("overflow pages:", bad, "| receipt overflow:", receipt_m["overflow"], "| tap small:", sum(d[v[2]]["tapSmall"] for d in rows.values() for v in VIEWPORTS))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
