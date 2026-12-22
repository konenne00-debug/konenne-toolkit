#!/usr/bin/env python3
"""Render 1200x630 OG images with PIL using a warm paper / ink palette."""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFont

PAPER = (244, 239, 229)
INK = (28, 27, 23)
MUTED = (95, 91, 82)
HAIR = (216, 208, 192)
ACCENT = (200, 69, 44)

FONT_DIRS = [
    "/usr/share/fonts/pickle-hwp",
    "/usr/share/fonts/truetype/noto",
    "/usr/share/fonts/noto-cjk",
]


def _font(name: str, size: int):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise RuntimeError(f"font not found: {name}")


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        cur = ""
        for w in words:
            trial = (cur + " " + w).strip()
            if draw.textlength(trial, font=font) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    # break overlong lines character by character
    out: list[str] = []
    for ln in lines:
        while draw.textlength(ln, font=font) > max_w and len(ln) > 1:
            cut = len(ln)
            while cut > 1 and draw.textlength(ln[:cut], font=font) > max_w:
                cut -= 1
            out.append(ln[:cut])
            ln = ln[cut:]
        out.append(ln)
    return out


def render_one(spec: dict, docs_dir: str, host: str):
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    serif = lambda s: _font("NotoSerifCJKkr-Regular.ttf", s)
    sans = lambda s: _font("NotoSansCJKkr-Regular.ttf", s)
    mono = lambda s: _font("NotoSansMonoCJKkr-Regular.ttf", s)

    # frame hairline
    d.rectangle([28, 28, W - 28, H - 28], outline=HAIR, width=2)
    # header
    d.text((64, 52), "D-DAY 결정표", font=sans(24), fill=INK, stroke_width=1, stroke_fill=INK)
    wk = f"{spec.get('week', '')} · 출처: GenRank.com"
    d.text((W - 64 - d.textlength(wk, font=sans(22)), 54), wk, font=sans(22), fill=MUTED)
    d.line([64, 96, W - 64, 96], fill=INK, width=2)

    # kicker
    d.text((64, 122), spec.get("kicker", ""), font=sans(24), fill=ACCENT if spec.get("stamp") else MUTED)

    # title
    title_font = serif(68 if "\n" in spec["title"] or len(spec["title"]) > 14 else 84)
    lines = wrap(d, spec["title"], title_font, W - 128 - (170 if spec.get("stamp") else 0))
    y = 172
    for ln in lines[:3]:
        d.text((64, y), ln, font=title_font, fill=INK, stroke_width=2, stroke_fill=INK)
        y += int(title_font.size * 1.22)

    # sub
    sub_font = sans(27)
    sy = H - 132
    for ln in wrap(d, spec.get("sub", ""), sub_font, W - 128 - (170 if spec.get("stamp") else 0))[:2]:
        d.text((64, sy), ln, font=sub_font, fill=MUTED)
        sy += 38

    # stamp
    if spec.get("stamp"):
        code = spec.get("stamp_code", "go")
        color = ACCENT if code in ("wait", "go") else INK
        if code == "compare":
            color = INK
        size = 132
        x0, y0 = W - 64 - size, 150
        d.rectangle([x0, y0, x0 + size, y0 + size], outline=color, width=6)
        tf = serif(46)
        tw = d.textlength(spec["stamp"], font=tf)
        d.text((x0 + (size - tw) / 2, y0 + 38), spec["stamp"], font=tf, fill=color, stroke_width=1, stroke_fill=color)

    # footer
    d.line([64, H - 74, W - 64, H - 74], fill=HAIR, width=2)
    d.text((64, H - 58), host, font=mono(20), fill=MUTED)
    tail = "AI 추천 1~3위 · 결정 판정 · 인용 원문"
    d.text((W - 64 - d.textlength(tail, font=sans(20)), H - 58), tail, font=sans(20), fill=MUTED)

    out = os.path.join(docs_dir, spec["path"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, "PNG", optimize=True)
    return out


def render_all(specs: list[dict], docs_dir: str, host: str):
    for spec in specs:
        render_one(spec, docs_dir, host)
