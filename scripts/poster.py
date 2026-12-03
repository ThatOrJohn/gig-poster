#!/usr/bin/env python3
"""Print effects for poster-scale gig-poster art, as SVG snippets.

Import these and assemble a poster in Python, or run the bundled example:

  python3 scripts/poster.py sundown -o sundown.svg

Pieces (each returns an SVG string in the five inks):

  sunburst(cx, cy, rays=18, spread=180, reach=600, ink="gold")
      Alternating rays fanning up from a point.
  striped_sun(cx, cy, r, ink="coral", stripes=3)
      A sun disk with paper bands cut across its lower half.
  halftone(cx, top, rows, pitch, r0, r1, half0, half1, ink="coral")
      Dot rows whose dots shrink (r0 to r1) and whose band widens (half0 to
      half1) row by row: reflections, skies, shadows.
  swarm(path_d, points, ink="key")
      Copies of one small shape along (x, y, scale, rotation, flap) points.
  stream(start, via, end, count, seed)
      Points for swarm(): a flock that grows toward the viewer.
  misregister(svg, dx=1.6, dy=1.1)
      Shift a color layer slightly off register, like a real pull.
  grain(width, height, opacity=.35)
      A paper-grain overlay (Chrome only; the Python rasterizer skips filters).

Print character belongs at poster scale. Sprites meant for 32 px stay clean.
Only the standard library is required.
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from letter import INK, letter  # noqa: E402

BAT = ("M0 -2.2c1.2 0 1.6 1 1.6 1l.9-1.4.3 1.8C4 -1.2 7 -3.2 10 -2.4c-1.6.6-2 2.2-2 2.2"
       "-1.2-.6-2.6.2-2.6.2-1-.6-2.4.4-2.4.4C2.2 .4 1 2.4 0 3.2-1 2.4-2.2 .4-3 .4"
       "c0 0-1.4-1-2.4-.4 0 0-1.4-.8-2.6-.2 0 0-.4-1.6-2-2.2 3-.8 6 1.2 7.2 .6l.3-1.8.9 1.4s.4-1 1.6-1z")


def f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def sunburst(cx, cy, rays=18, spread=180, reach=600, ink="gold") -> str:
    step = spread / rays
    out = []
    for i in range(rays):
        a0 = math.radians(180 + (180 - spread) / 2 + i * step)
        a1 = a0 + math.radians(step / 2)
        out.append(f"M{f(cx)} {f(cy)}L{f(cx + reach * math.cos(a0))} {f(cy + reach * math.sin(a0))}"
                   f"L{f(cx + reach * math.cos(a1))} {f(cy + reach * math.sin(a1))}Z")
    return f'<path fill="{INK[ink]}" d="{"".join(out)}"/>'


def striped_sun(cx, cy, r, ink="coral", stripes=3) -> str:
    out = [f'<circle fill="{INK[ink]}" cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"/>']
    for k in range(stripes):
        y = cy - r * (.42 - k * .14)
        h = r * (.025 + k * .018)
        out.append(f'<rect fill="{INK["paper"]}" x="{f(cx - r)}" y="{f(y)}" width="{f(2 * r)}" height="{f(h)}"/>')
    return "".join(out)


def halftone(cx, top, rows, pitch, r0, r1, half0, half1, ink="coral") -> str:
    dots = []
    for row in range(rows):
        t = row / max(1, rows - 1)
        y = top + row * pitch
        r = r0 + (r1 - r0) * t
        half = half0 + (half1 - half0) * t
        span = int(half // pitch) + 1
        for col in range(-span, span + 1):
            x = cx + col * pitch + (pitch / 2 if row % 2 else 0)
            if abs(x - cx) < half and r > .2:
                dots.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r:.2f}"/>')
    return f'<g fill="{INK[ink]}">{"".join(dots)}</g>'


def stream(start, via, end, count=90, seed=7, size=(0.45, 2.3)):
    """Points along a quadratic curve that spread and grow as they come closer."""
    rng = random.Random(seed)
    pts = []
    for k in range(count):
        t = (k / max(1, count - 1)) ** .8
        x = (1 - t) ** 2 * start[0] + 2 * (1 - t) * t * via[0] + t * t * end[0]
        y = (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * via[1] + t * t * end[1]
        spread = 6 + 46 * t
        x += rng.gauss(0, spread * .55)
        y += rng.gauss(0, spread * .45)
        s = size[0] + (size[1] - size[0]) * t ** 1.3 + rng.uniform(-.1, .15)
        pts.append((x, y, s, rng.uniform(-30, 30), rng.choice((1, 1, .75, -.55))))
    return pts


def swarm(path_d, points, ink="key") -> str:
    shapes = "".join(f'<path transform="translate({f(x)} {f(y)}) rotate({r:.0f}) scale({s:.2f} {s * flap:.2f})" d="{path_d}"/>'
                     for x, y, s, r, flap in points)
    return f'<g fill="{INK[ink]}">{shapes}</g>'


def misregister(svg: str, dx=1.6, dy=1.1) -> str:
    return f'<g transform="translate({dx} {dy})">{svg}</g>'


def grain(width, height, opacity=.35, uid="grain") -> str:
    return (f'<filter id="{uid}" x="0" y="0" width="100%" height="100%">'
            f'<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3"/>'
            f'<feColorMatrix values="0 0 0 0 .09  0 0 0 0 .16  0 0 0 0 .25  0 0 0 -1.6 .9"/>'
            f'<feComposite operator="in" in2="SourceGraphic"/></filter>'
            f'<rect width="{width}" height="{height}" filter="url(#{uid})" opacity="{opacity}" style="mix-blend-mode:multiply"/>')


def sundown() -> str:
    """The reference poster: bats leave the bridge at sundown."""
    W, H = 360, 480
    cx, cy, R = 182, 302, 92
    hills = "M0 312C40 296 70 300 104 292S170 270 214 284 290 300 360 288V336H0Z"
    far = "M0 300C30 290 60 280 96 286S150 296 190 282 260 270 300 278 340 290 360 284V330H0Z"
    capitol = "M290 282v-9h3v-4c0-4 3-7 6-8v-3h1v-3h1v3h1v3c3 1 6 4 6 8v4h3v9z"
    arches = "".join(f'<path d="M{x} 360v-12a14 14 0 0 1 28 0v12z"/>' for x in range(6, 360, 40))
    lamps = "".join(f'<rect x="{x}" y="312" width="1.6" height="10"/><circle cx="{x + .8}" cy="311" r="2"/>' for x in range(24, 360, 48))
    title, _ = letter("SUNDOWN", 20, 80, 62, "key", tracking=.03)
    sub, _ = letter("BATS · BRIDGE · BAND — LIVE AT DUSK", 22, 92, 8.2, "coral", tracking=.12)
    date, _ = letter("AUG 14 · DUSK", 180, 455, 21, "paper", tracking=.12, anchor="middle")
    foot, _ = letter("FREE · ALL AGES · BRING A BLANKET", 180, 469, 6.5, "gold", tracking=.16, anchor="middle")
    color_layer = (f'<clipPath id="sky"><rect x="0" y="96" width="{W}" height="{H - 96}"/></clipPath>'
                   f'<g clip-path="url(#sky)">{sunburst(cx, cy)}</g>'
                   + striped_sun(cx, cy, R)
                   + f'<path fill="{INK["teal"]}" d="{far}" opacity=".55"/><path fill="{INK["teal"]}" d="{hills}"/>'
                   + f'<rect fill="{INK["gold"]}" x="0" y="336" width="{W}" height="26"/>')
    key_layer = (f'<g fill="{INK["key"]}"><path d="{capitol}"/><rect x="0" y="322" width="{W}" height="2"/>'
                 f'<rect x="0" y="326" width="{W}" height="10"/><rect x="0" y="336" width="{W}" height="{H - 336}"/>{lamps}</g>'
                 f'<g fill="{INK["gold"]}">{arches}</g>')
    bats = swarm(BAT, stream((222, 334), (182, 230), (12, 90), count=110))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 2}" height="{H * 2}" '
            f'data-gp-kind="poster" role="img" aria-label="Sundown: bats leave the bridge at dusk">\n'
            f'<rect width="{W}" height="{H}" fill="{INK["paper"]}"/>\n'
            + misregister(color_layer) + "\n" + key_layer + "\n"
            + misregister(halftone(cx, 370, 15, 7.2, 3.2, .6, 14, 86)) + "\n" + bats + "\n"
            + f'<rect width="{W}" height="96" fill="{INK["paper"]}"/>' + title + misregister(sub) + date + foot + "\n"
            + grain(W, H) + "\n</svg>\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("example", choices=("sundown",))
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args(argv)
    Path(args.output).write_text(sundown())
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
