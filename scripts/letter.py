#!/usr/bin/env python3
"""Set display lettering as SVG paths, using the bundled Anton outlines.

Usage:
  letter.py "SUNDOWN" --size 72 -o title.svg
  letter.py "SUNDOWN" --fit 320 --fill coral -o title.svg      # scale to a width
  letter.py "LIVE ON CONGRESS" --size 28 --arc 180 -o arch.svg   # set on an arch

  --size      cap height in px (the height of a capital letter)
  --fit       scale the line to exactly this width instead of using --size
  --tracking  extra letter spacing, as a fraction of the size (default .04)
  --arc       radius of an arch to set the line on; negative bows downward
  --fill      paper, gold, coral, teal or key (default key)

The output is paths, not text, so it looks identical everywhere and survives
rasterizing and texture loading. Import `letter()` to drop lettering into a
poster or sign you're assembling in Python. Only the standard library is
required. Anton is licensed under the SIL Open Font License (assets/fonts).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

FONT = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "anton-glyphs.json"
INK = {"paper": "#F5E8C8", "gold": "#F2B33D", "coral": "#E9624C", "teal": "#2C6B66", "key": "#172840"}
_font = None


def font():
    global _font
    if _font is None:
        _font = json.loads(FONT.read_text())
    return _font


def measure(text: str, size: float, tracking: float = .04) -> float:
    f = font()
    s = size / f["capHeight"]
    advances = [f["glyphs"].get(ch, f["glyphs"]["?"])["adv"] * s for ch in text]
    return sum(advances) + tracking * size * max(0, len(text) - 1)


def letter(text: str, x: float = 0, y: float = 0, size: float = 48, fill: str = "key",
           tracking: float = .04, arc: float | None = None, anchor: str = "start") -> tuple[str, float]:
    """Return (svg, width): the line as <path>s with its baseline starting at x, y.

    anchor: start, middle or end, like SVG text-anchor.
    arc: set the line on a circle of this radius (centred above the line when
    positive, so the words arch up), measured along the baseline.
    """
    f = font()
    s = size / f["capHeight"]
    ink = INK.get(fill, fill)
    width = measure(text, size, tracking)
    start = {"start": 0, "middle": -width / 2, "end": -width}[anchor]
    parts, pen = [], start
    for ch in text:
        g = f["glyphs"].get(ch, f["glyphs"]["?"])
        adv = g["adv"] * s
        if g["d"]:
            if arc:
                # place the glyph's centre on the arc and turn it to follow the curve
                mid = pen + adv / 2
                theta = mid / arc
                cx = x + arc * math.sin(theta)
                cy = y + arc - arc * math.cos(theta)
                transform = f"translate({cx:.2f} {cy:.2f}) rotate({math.degrees(theta):.2f}) translate({-adv / 2:.2f} 0) scale({s:.5f})"
            else:
                transform = f"translate({x + pen:.2f} {y:.2f}) scale({s:.5f})"
            parts.append(f'<path fill="{ink}" transform="{transform}" d="{g["d"]}"/>')
        pen += adv + tracking * size
    return "".join(parts), width


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text")
    ap.add_argument("--size", type=float, default=72)
    ap.add_argument("--fit", type=float)
    ap.add_argument("--tracking", type=float, default=.04)
    ap.add_argument("--arc", type=float)
    ap.add_argument("--fill", default="key")
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args(argv)
    size = args.size
    if args.fit:
        size = size * args.fit / measure(args.text, size, args.tracking)
    pad = size * .25
    if args.arc:
        width = measure(args.text, size, args.tracking)
        body, _ = letter(args.text, 0, 0, size, args.fill, args.tracking, arc=args.arc, anchor="middle")
        half = abs(args.arc) * math.sin(min(math.pi / 2, width / 2 / abs(args.arc)))
        sag = abs(args.arc) - abs(args.arc) * math.cos(min(math.pi / 2, width / 2 / abs(args.arc)))
        top = -size - pad - (sag if args.arc < 0 else 0)
        bottom = size * .25 + pad + (sag if args.arc > 0 else 0)
        box = (-half - size - pad, top, 2 * (half + size + pad), bottom - top)
    else:
        body, width = letter(args.text, 0, 0, size, args.fill, args.tracking)
        box = (-pad, -size - pad, width + 2 * pad, size * 1.25 + 2 * pad)
    x0, y0, w, h = box
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}" width="{w:.0f}" height="{h:.0f}" '
           f'data-gp-kind="lettering" role="img" aria-label="{args.text}">\n{body}\n</svg>\n')
    Path(args.output).write_text(svg)
    print(f"Wrote {args.output} (cap height {size:.1f}px)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
