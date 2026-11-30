#!/usr/bin/env python3
"""Generate the k0zer0 Unleashed32 logo (assets/logo.svg) and the README ASCII banner.

Uses the same 5x7 pixel font as the installer (tools/installer/tembed_installer.py), so the
logo, the README banner and the installer title all match.

usage: python tools/branding/make_logo.py   (writes assets/logo.svg, prints the banner)
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "tools", "installer", "tembed_installer.py")

RED = "#ff3131"
SHADOW = "#5c0d0d"
DIM = "#b33232"
GRID = "#2a0707"
BG = "#0a0000"


def load_font():
    text = open(SRC, encoding="utf-8").read()
    block = re.search(r'_GLYPHS = """(.*?)"""', text, re.S).group(1)
    font = {}
    for line in block.strip().splitlines():
        ch, *rows = line.split()
        font[ch] = rows
    font[" "] = ["....."] * 7
    return font


FONT = load_font()


def pixels(text):
    """(x, y) pixel cells of text, 6 cells per character."""
    out = []
    for i, ch in enumerate(text.upper()):
        for r, row in enumerate(FONT.get(ch, FONT[" "])):
            for c, bit in enumerate(row):
                if bit == "1":
                    out.append((i * 6 + c, r))
    return out


def width(text):
    return len(text) * 6 - 1


def svg_text(text, x, y, px, color, shadow=None):
    parts = []
    for cx, cy in pixels(text):
        if shadow:
            parts.append(f'<rect x="{x + cx * px + px * 0.5:g}" y="{y + cy * px + px * 0.5:g}" '
                         f'width="{px}" height="{px}" fill="{shadow}"/>')
    for cx, cy in pixels(text):
        parts.append(f'<rect x="{x + cx * px}" y="{y + cy * px}" width="{px}" height="{px}" '
                     f'fill="{color}"/>')
    return "\n".join(parts)


def make_svg():
    W, H = 960, 300
    title, sub, tag = "K0ZER0", "UNLEASHED32", "UNLEASHED FIRMWARE FOR THE LILYGO T-EMBED CC1101"
    p1, p2, p3 = 18, 7, 3
    t1x = (W - width(title) * p1) // 2
    t2x = (W - width(sub) * p2) // 2
    t3x = (W - width(tag) * p3) // 2
    grid = "\n".join(
        [f'<line x1="{x}" y1="0" x2="{x}" y2="{H}"/>' for x in range(0, W, 24)]
        + [f'<line x1="0" y1="{y}" x2="{W}" y2="{y}"/>' for y in range(0, H, 24)])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges" role="img" aria-label="k0zer0 Unleashed32">
<title>k0zer0 Unleashed32</title>
<rect width="{W}" height="{H}" rx="18" fill="{BG}"/>
<g stroke="{GRID}" stroke-width="1">
{grid}
</g>
<rect x="6" y="6" width="{W - 12}" height="{H - 12}" rx="14" fill="none" stroke="{RED}" stroke-width="4"/>
{svg_text(title, t1x, 40, p1, RED, SHADOW)}
{svg_text(sub, t2x, 190, p2, RED, SHADOW)}
{svg_text(tag, t3x, 255, p3, DIM)}
</svg>
'''


def ascii_banner(text, on="█", off=" "):
    rows = []
    for r in range(7):
        line = ""
        for ch in text.upper():
            glyph = FONT.get(ch, FONT[" "])[r]
            line += "".join(on * 2 if b == "1" else off * 2 for b in glyph) + off * 2
        rows.append(line.rstrip())
    return "\n".join(rows)


def main():
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "logo.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(make_svg())
    print(ascii_banner("K0ZER0"))
    print()
    print(ascii_banner("UNLEASHED32", on="▓"))


if __name__ == "__main__":
    main()
