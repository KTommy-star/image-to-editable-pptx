#!/usr/bin/env python3
"""Compose the 1280 x 640 social card from the dark README hero.

    python3 site/src/make_og.py

Writes a temporary SVG (next to this script) and rasterises it with rsvg-convert
to site/og-cover.png. The hero keeps its own rounded card; this script only
centres it on the dark page colour.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SRC = ROOT / "docs" / "hero-dark.svg"
OUT = HERE.parent / "og-cover.png"
TMP = HERE / "og-cover.tmp.svg"

BG = "#0d1117"
W, H = 1280, 640
INNER_W = 1080


def main() -> int:
    svg = SRC.read_text(encoding="utf-8")
    m = re.search(r"<svg[^>]*viewBox=\"0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)\"[^>]*>(.*)</svg>\s*$", svg, re.S)
    if not m:
        raise SystemExit("cannot parse hero viewBox")
    bw, bh = float(m.group(1)), float(m.group(2))
    inner = m.group(3)
    scale = INNER_W / bw
    ih = bh * scale
    x = (W - INNER_W) / 2
    y = (H - ih) / 2
    composed = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
        f'<rect width="{W}" height="{H}" fill="{BG}"/>'
        f'<g transform="translate({x:.2f} {y:.2f}) scale({scale:.5f})">{inner}</g>'
        f"</svg>"
    )
    TMP.write_text(composed, encoding="utf-8")
    subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), str(TMP), "-o", str(OUT)], check=True)
    TMP.unlink()
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
