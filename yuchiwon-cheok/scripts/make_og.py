#!/usr/bin/env python3
"""동네 한 마디 — 페이지별 OG 이미지(1200×630 PNG) 생성.

PIL과 시스템 Noto CJK 글꼴로 종이·먹·붉은 도장 색의 공유 그림을 만든다.
"""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFont

SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
MONO = "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf"

PAPER = (243, 238, 224)
INK = (27, 26, 22)
RULE = (207, 198, 175)
RED = (179, 58, 38)
MUTED = (110, 104, 90)

W, H = 1200, 630


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _wrap(draw, text, font, max_w):
    """Wrap Korean/space text to max_w (character-level fallback)."""
    lines = []
    for para in text.split("\n"):
        cur = ""
        for ch in para:
            test = cur + ch
            if draw.textlength(test, font=font) <= max_w or not cur:
                cur = test
            else:
                # prefer breaking at last space
                sp = cur.rfind(" ")
                if sp > 0 and len(cur) - sp < 14:
                    lines.append(cur[:sp])
                    cur = cur[sp + 1:] + ch
                else:
                    lines.append(cur)
                    cur = ch
        lines.append(cur)
    return lines


def make_og(path: str, *, kicker: str, title: str, sub: str = "", footer: str = "", seal: str = "52", big: int = 78):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    # outer rule frame
    d.rectangle([28, 28, W - 29, H - 29], outline=RULE, width=2)
    # top brand
    f_brand = _font(SERIF, 34)
    f_kick = _font(SANS, 24)
    f_title = _font(SERIF, big)
    f_sub = _font(SANS, 30)
    f_foot = _font(MONO, 22)
    d.text((66, 58), "동네 한 마디", font=f_brand, fill=INK)
    d.text((66, 108), kicker, font=f_kick, fill=MUTED)
    # seal
    sx, sy, ss = W - 66 - 74, 56, 74
    d.rectangle([sx, sy, sx + ss, sy + ss], outline=RED, width=4)
    f_seal = _font(SERIF, 36)
    tw = d.textlength(seal, font=f_seal)
    d.text((sx + (ss - tw) / 2, sy + 16), seal, font=f_seal, fill=RED)
    # title (wrap up to 3 lines, shrink if needed)
    y = 186
    lines = _wrap(d, title, f_title, W - 132)
    if len(lines) > 3:
        f_title = _font(SERIF, 62)
        lines = _wrap(d, title, f_title, W - 132)[:3]
    for ln in lines:
        d.text((66, y), ln, font=f_title, fill=INK)
        y += int(big * 1.22)
    # red rule
    d.line([(66, y + 12), (W - 66, y + 12)], fill=RED, width=3)
    y += 34
    if sub:
        for ln in _wrap(d, sub, f_sub, W - 132)[:2]:
            d.text((66, y), ln, font=f_sub, fill=INK)
            y += 42
    # footer
    if footer:
        d.text((66, H - 78), footer, font=f_foot, fill=MUTED)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)
    return path
