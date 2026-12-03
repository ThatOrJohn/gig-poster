#!/usr/bin/env python3
"""Rasterize gig-poster SVG sprites to PNG with only the Python standard library.

Usage:
    python3 scripts/raster.py art.svg out.png [size]

This is the fallback renderer for render_proof.py when Chrome can't run (agent
sandboxes, CI, machines without a browser). It covers what the house style
uses: filled <path>, <rect>, <circle>, <ellipse>, <polygon> and <polyline>,
every path command (including arcs), nested group transforms, fill
inheritance, `style="fill:..."`, fill-rule, opacity and convex clip paths. Strokes, gradients,
<use>, text and filters are not drawn (shapes that carry a filter are skipped); the style is built from flat fills, so
the checker flags those anyway.
"""
from __future__ import annotations

import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

Point = tuple[float, float]
Matrix = tuple[float, float, float, float, float, float]
IDENTITY: Matrix = (1, 0, 0, 1, 0, 0)
NAMED = {"black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0), "green": (0, 128, 0),
         "blue": (0, 0, 255), "gray": (128, 128, 128), "grey": (128, 128, 128)}
NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


# ---------------------------------------------------------------- transforms
def multiply(m: Matrix, n: Matrix) -> Matrix:
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return (a * a2 + c * b2, b * a2 + d * b2, a * c2 + c * d2, b * c2 + d * d2,
            a * e2 + c * f2 + e, b * e2 + d * f2 + f)


def apply(m: Matrix, p: Point) -> Point:
    a, b, c, d, e, f = m
    return (a * p[0] + c * p[1] + e, b * p[0] + d * p[1] + f)


def parse_transform(text: str | None) -> Matrix:
    m = IDENTITY
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(x) for x in NUM.findall(args)]
        if name == "matrix" and len(v) == 6:
            t = tuple(v)
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0])
            t = (math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0)
            if len(v) == 3:
                t = multiply(multiply((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "skewX":
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewY":
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = multiply(m, t)
    return m


# ---------------------------------------------------------------- geometry
def cubic(p0, p1, p2, p3, steps=16):
    for i in range(1, steps + 1):
        t = i / steps
        u = 1 - t
        yield (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
               u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


def quad(p0, p1, p2, steps=12):
    for i in range(1, steps + 1):
        t = i / steps
        u = 1 - t
        yield (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
               u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def arc(p0, rx, ry, phi, large, sweep, p1):
    """Endpoint-parameterized elliptical arc (SVG spec F.6) as points."""
    if p0 == p1:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return [p1]
    cos_p, sin_p = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1 = cos_p * dx + sin_p * dy
    y1 = -sin_p * dx + cos_p * dy
    scale = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if scale > 1:
        rx, ry = rx * math.sqrt(scale), ry * math.sqrt(scale)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        co = -co
    cx1, cy1 = co * rx * y1 / ry, -co * ry * x1 / rx
    cx = cos_p * cx1 - sin_p * cy1 + (p0[0] + p1[0]) / 2
    cy = sin_p * cx1 + cos_p * cy1 + (p0[1] + p1[1]) / 2

    def angle(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = angle(1, 0, (x1 - cx1) / rx, (y1 - cy1) / ry)
    dt = angle((x1 - cx1) / rx, (y1 - cy1) / ry, (-x1 - cx1) / rx, (-y1 - cy1) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    steps = max(4, int(abs(dt) / (math.pi / 24)))
    pts = []
    for i in range(1, steps + 1):
        t = t1 + dt * i / steps
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cos_p * x - sin_p * y + cx, sin_p * x + cos_p * y + cy))
    pts[-1] = p1
    return pts


def path_polygons(d: str) -> list[list[Point]]:
    tokens = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|" + NUM.pattern, d)
    polys: list[list[Point]] = []
    cur: list[Point] = []
    x = y = sx = sy = 0.0
    last_ctrl = None
    cmd = None
    i = 0

    def num():
        nonlocal i
        v = float(tokens[i])
        i += 1
        return v

    def flag():
        # Arc flags may be packed ("011"), so read one digit at a time.
        nonlocal i
        t = tokens[i]
        if len(t) > 1 and t[0] in "01" and t[1] in "01.":
            tokens[i] = t[1:]
            return int(t[0])
        i += 1
        return int(float(t))

    # Like a browser, draw everything up to a malformed command and stop there.
    try:
        while i < len(tokens):
            t = tokens[i]
            if t.isalpha():
                cmd = t
                i += 1
                if cmd in "Zz":
                    if cur:
                        polys.append(cur)
                    cur = []
                    x, y = sx, sy
                    last_ctrl = None
                    continue
            elif cmd is None:
                i += 1
                continue
            rel = cmd.islower()
            c = cmd.upper()
            ox, oy = (x, y) if rel else (0.0, 0.0)
            if c == "M":
                if cur:
                    polys.append(cur)
                x, y = num() + ox, num() + oy
                sx, sy = x, y
                cur = [(x, y)]
                cmd = "l" if rel else "L"
                last_ctrl = None
            elif c == "L":
                x, y = num() + ox, num() + oy
                cur.append((x, y))
                last_ctrl = None
            elif c == "H":
                x = num() + (x if rel else 0)
                cur.append((x, y))
                last_ctrl = None
            elif c == "V":
                y = num() + (y if rel else 0)
                cur.append((x, y))
                last_ctrl = None
            elif c in "CS":
                if c == "C":
                    c1 = (num() + ox, num() + oy)
                else:
                    c1 = (2 * x - last_ctrl[0], 2 * y - last_ctrl[1]) if last_ctrl and last_ctrl[2] == "C" else (x, y)
                c2 = (num() + ox, num() + oy)
                end = (num() + ox, num() + oy)
                cur.extend(cubic((x, y), c1, c2, end))
                last_ctrl = (c2[0], c2[1], "C")
                x, y = end
            elif c in "QT":
                if c == "Q":
                    c1 = (num() + ox, num() + oy)
                else:
                    c1 = (2 * x - last_ctrl[0], 2 * y - last_ctrl[1]) if last_ctrl and last_ctrl[2] == "Q" else (x, y)
                end = (num() + ox, num() + oy)
                cur.extend(quad((x, y), c1, end))
                last_ctrl = (c1[0], c1[1], "Q")
                x, y = end
            elif c == "A":
                rx, ry, phi = num(), num(), num()
                large, sweep = flag(), flag()
                end = (num() + ox, num() + oy)
                cur.extend(arc((x, y), rx, ry, phi, large, sweep, end))
                x, y = end
                last_ctrl = None
            if not cur:
                cur = [(x, y)]
    except (IndexError, ValueError):
        pass
    if cur:
        polys.append(cur)
    return [p for p in polys if len(p) >= 3]


def ellipse(cx, cy, rx, ry, steps=48):
    return [[(cx + rx * math.cos(2 * math.pi * k / steps), cy + ry * math.sin(2 * math.pi * k / steps))
             for k in range(steps)]]


# ---------------------------------------------------------------- clipping
def clip_polygon(subject: list[Point], clip: list[Point]) -> list[Point]:
    """Sutherland-Hodgman: clip a polygon to a convex polygon."""
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0

    def cross(p, q, a, b):
        x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
        x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if den == 0:
            return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

    # make the clip polygon counter-clockwise in screen space so inside() holds
    area = sum(clip[i][0] * clip[(i + 1) % len(clip)][1] - clip[(i + 1) % len(clip)][0] * clip[i][1] for i in range(len(clip)))
    if area < 0:
        clip = clip[::-1]
    out = subject
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        src, out = out, []
        for j in range(len(src)):
            p, q = src[j - 1], src[j]
            if inside(q, a, b):
                if not inside(p, a, b):
                    out.append(cross(p, q, a, b))
                out.append(q)
            elif inside(p, a, b):
                out.append(cross(p, q, a, b))
        if not out:
            break
    return out


# ---------------------------------------------------------------- style
def parse_color(value: str | None):
    if value is None:
        return None
    v = value.strip().lower()
    if v in ("none", "transparent"):
        return "none"
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        if len(h) == 6:
            return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))
    m = re.match(r"rgb\(\s*(\d+)\D+(\d+)\D+(\d+)", v)
    if m:
        return tuple(int(g) for g in m.groups())
    return NAMED.get(v, (0, 0, 0))


def style_of(el) -> dict[str, str]:
    out = {k: el.get(k) for k in ("fill", "fill-rule", "opacity", "fill-opacity", "display") if el.get(k) is not None}
    for decl in (el.get("style") or "").split(";"):
        if ":" in decl:
            k, v = (s.strip() for s in decl.split(":", 1))
            out[k] = v
    return out


def local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def shape_polygons(el) -> list[list[Point]] | None:
    tag = local(el.tag)
    f = lambda k, d=0.0: float(NUM.findall(el.get(k, str(d)))[0]) if el.get(k) else d
    if tag == "path":
        return path_polygons(el.get("d", ""))
    if tag == "rect":
        x, y, w, h = f("x"), f("y"), f("width"), f("height")
        return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)]]
    if tag == "circle":
        return ellipse(f("cx"), f("cy"), f("r"), f("r"))
    if tag == "ellipse":
        return ellipse(f("cx"), f("cy"), f("rx"), f("ry"))
    if tag in ("polygon", "polyline"):
        v = [float(n) for n in NUM.findall(el.get("points", ""))]
        return [list(zip(v[0::2], v[1::2]))]
    return None


SKIP = ("defs", "metadata", "title", "desc", "style", "clipPath", "mask", "linearGradient",
        "radialGradient", "pattern", "symbol", "text")


def collect(el, m: Matrix, inherited: dict, out: list, clips: dict | None = None, clip=None) -> None:
    if clips is None:  # first call: index every <clipPath> by id
        clips = {c.get("id"): c for c in el.iter() if local(c.tag) == "clipPath" and c.get("id")}
    st = {**inherited, **style_of(el)}
    if st.get("display") == "none":
        return
    m = multiply(m, parse_transform(el.get("transform")))
    tag = local(el.tag)
    if tag in SKIP:
        return
    ref = re.match(r"url\(#([^)]+)\)", el.get("clip-path") or st.get("clip-path", ""))
    if ref and ref.group(1) in clips:
        # convex clip shapes only (rects, circles, convex paths): enough for skies and windows
        regions = []
        for child in clips[ref.group(1)]:
            for p in shape_polygons(child) or []:
                regions.append([apply(multiply(m, parse_transform(child.get("transform"))), pt) for pt in p])
        clip = regions[0] if regions else clip
    if el.get("filter") or "filter:" in (el.get("style") or ""):
        return  # filter effects (grain, blur) can't be reproduced; skip rather than paint them raw
    polys = shape_polygons(el)
    if polys:
        color = parse_color(st.get("fill", "#000"))
        if color != "none":
            alpha = float(st.get("opacity", 1)) * float(st.get("fill-opacity", 1))
            shaped = [[apply(m, p) for p in poly] for poly in polys]
            if clip:
                shaped = [c for c in (clip_polygon(p, clip) for p in shaped) if len(c) >= 3]
            if shaped:
                out.append((color, alpha, st.get("fill-rule", "nonzero"), shaped))
    # group opacity is applied per shape, which is exact when children don't overlap
    child_style = {k: v for k, v in st.items() if k not in ("opacity", "clip-path")}
    if "opacity" in st:
        child_style["fill-opacity"] = str(float(st.get("fill-opacity", 1)) * float(st["opacity"]))
    for child in el:
        collect(child, m, child_style, out, clips, clip)


# ---------------------------------------------------------------- raster
def render(svg_path: str, size: int, background=None, ss: int = 4) -> list[bytearray]:
    """Return `size` rows of RGBA bytes for the SVG drawn into a size x size square."""
    root = ET.parse(svg_path).getroot()
    vb = [float(v) for v in NUM.findall(root.get("viewBox", "0 0 96 96"))] or [0, 0, 96, 96]
    big = size * ss
    scale = big / max(vb[2], vb[3])
    m = (scale, 0, 0, scale, -vb[0] * scale, -vb[1] * scale)
    shapes: list = []
    collect(root, m, {}, shapes)

    # accumulate per output pixel: premultiplied RGB + alpha, in floats
    acc = [[0.0] * (size * 4) for _ in range(size)]
    inv = 1.0 / (ss * ss)
    for color, alpha, rule, polys in shapes:
        edges = []
        for poly in polys:
            for k in range(len(poly)):
                (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % len(poly)]
                if y0 != y1:
                    edges.append((x0, y0, x1, y1, 1 if y1 > y0 else -1))
        if not edges:
            continue
        ymin = max(0, int(min(min(e[1], e[3]) for e in edges)))
        ymax = min(big, int(math.ceil(max(max(e[1], e[3]) for e in edges))))
        cov: dict[int, list[float]] = {}
        for sy in range(ymin, ymax):
            yc = sy + 0.5
            xs = []
            for x0, y0, x1, y1, w in edges:
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    xs.append((x0 + (yc - y0) * (x1 - x0) / (y1 - y0), w))
            if not xs:
                continue
            xs.sort()
            wind = 0
            row = cov.setdefault(sy // ss, [0.0] * size)
            for k in range(len(xs) - 1):
                wind += xs[k][1]
                inside = (wind % 2 == 1) if rule == "evenodd" else wind != 0
                if not inside:
                    continue
                a = max(0.0, min(float(big), xs[k][0]))
                b = max(0.0, min(float(big), xs[k + 1][0]))
                if b <= a:
                    continue
                # fractional coverage across sub-pixel columns, folded into output pixels
                sa, sb = a, b
                start, end = int(sa), int(math.ceil(sb))
                for sx in range(start, end):
                    lo, hi = max(sa, sx), min(sb, sx + 1)
                    if hi > lo:
                        row[sx // ss] += (hi - lo) * inv
        r, g, bl = color
        for py, row in cov.items():
            out = acc[py]
            for px, c in enumerate(row):
                if c <= 0:
                    continue
                c = min(1.0, c) * alpha
                k = px * 4
                out[k] = out[k] * (1 - c) + r * c
                out[k + 1] = out[k + 1] * (1 - c) + g * c
                out[k + 2] = out[k + 2] * (1 - c) + bl * c
                out[k + 3] = out[k + 3] * (1 - c) + c
    rows = []
    for out in acc:
        row = bytearray(size * 4)
        for px in range(size):
            k = px * 4
            a = out[k + 3]
            if background is not None:
                for ch in range(3):
                    row[k + ch] = int(round(out[k + ch] + background[ch] * (1 - a)))
                row[k + 3] = 255
            else:
                for ch in range(3):
                    row[k + ch] = int(round(out[k + ch] / a)) if a > 0 else 0
                row[k + 3] = int(round(a * 255))
        rows.append(row)
    return rows


def write_png(path: str, rows: list[bytearray]) -> None:
    h, w = len(rows), len(rows[0]) // 4
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


class Canvas:
    """An RGBA sheet to paste rendered tiles onto."""

    def __init__(self, width: int, height: int, color):
        px = bytes(color) + b"\xff"
        self.w, self.h = width, height
        self.rows = [bytearray(px * width) for _ in range(height)]

    def paste(self, tile: list[bytearray], x: int, y: int, zoom: int = 1) -> None:
        for ty, src in enumerate(tile):
            for zy in range(zoom):
                dst = self.rows[y + ty * zoom + zy]
                for tx in range(len(src) // 4):
                    a = src[tx * 4 + 3] / 255
                    if a == 0:
                        continue
                    for zx in range(zoom):
                        k = (x + tx * zoom + zx) * 4
                        for ch in range(3):
                            dst[k + ch] = int(round(src[tx * 4 + ch] * a + dst[k + ch] * (1 - a)))

    def frame(self, x: int, y: int, w: int, h: int, color) -> None:
        for xx in range(x, x + w):
            for yy in (y, y + h - 1):
                self.rows[yy][xx * 4:xx * 4 + 3] = bytes(color)
        for yy in range(y, y + h):
            for xx in (x, x + w - 1):
                self.rows[yy][xx * 4:xx * 4 + 3] = bytes(color)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    size = int(argv[2]) if len(argv) > 2 else 96
    write_png(argv[1], render(argv[0], size))
    print(f"Wrote {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
