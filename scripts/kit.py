#!/usr/bin/env python3
"""Generate matching city pieces in the gig-poster style: buildings, ground
tiles and whole layouts, in isometric, top-down or side view.

Every piece reads the same art spec, so pieces made in different sessions
still fit together. Only the Python standard library is required.

Commands:
  kit.py spec [--projection iso|top|side] [--tile 64] [-o art-spec.json]
      Write an art spec. Do this once per game; everything else reads it.

  kit.py building --size 2x1 --floors 8 [--roof flat|stepped|dome|spire|sign]
                  [--face teal|coral|paper|gold] [--lights 0.5] [--seed 3]
                  [--spec art-spec.json] [--projection ...] -o tower.svg
      One building on its own canvas. The root <svg> carries
      data-anchor="x y": the pixel under the footprint's front corner
      (iso), lower-left corner (top) or ground-left point (side), so a
      game can place it on a grid.

  kit.py tile --kind road|plaza|park|water|bridge [--connect NESW]
              [--spec ...] [--projection ...] -o tile.svg
      One ground tile. --connect lists which edges a road leaves by.

  kit.py layout downtown.json [--projection ...] [--view south|west|north|east]
                [--backdrop] -o map.svg
      A whole layout, seen from the given side. --backdrop adds the sun disk and rays for title
      screens and posters; leave it off for gameplay maps.

Layout files are JSON:
  {
    "ground": ["RRRRR", "R.#.R", ...],   # R road, . plaza, P park, W water,
                                         # B bridge, # lot (under a building)
    "buildings": [
      {"at": [1, 1], "size": [2, 1], "floors": 9, "roof": "stepped",
       "face": "teal", "lights": 0.6, "seed": 4}
    ]
  }
Rows run north to south and columns west to east. Roads connect to
neighboring R and B cells automatically.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

INK = {"paper": "#F5E8C8", "gold": "#F2B33D", "coral": "#E9624C", "teal": "#2C6B66", "key": "#172840"}
DEFAULT_SPEC = {
    "projection": "iso",
    "tile": 64,          # iso: diamond width; top: square side; side: column width (px)
    "floor": 0.2,        # height of one floor as a fraction of the tile width
    "light": "upper-left",
    "inks": INK,
}
ROOFS = ("flat", "stepped", "dome", "spire", "sign")
FACES = ("teal", "coral", "paper", "gold")


def fmt(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def poly(points, fill) -> str:
    return f'<path fill="{fill}" d="M{"L".join(f"{fmt(x)} {fmt(y)}" for x, y in points)}Z"/>'


# ================================================================ projections
class Iso:
    """2:1 isometric. x runs to the lower right, y to the lower left, z up."""
    name = "iso"

    def __init__(self, spec):
        self.t = spec["tile"]
        self.fh = spec["tile"] * spec["floor"]

    def p(self, x, y, z=0.0):
        return ((x - y) * self.t / 2, (x + y) * self.t / 4 - z)


class Top:
    """Plan view. Heights become shadows cast to the lower right."""
    name = "top"

    def __init__(self, spec):
        self.t = spec["tile"]
        self.fh = spec["tile"] * spec["floor"]

    def p(self, x, y, z=0.0):
        return (x * self.t, y * self.t)


class Side:
    """Elevation. Columns become x; rows become depth layers."""
    name = "side"

    def __init__(self, spec):
        self.t = spec["tile"]
        self.fh = spec["tile"] * spec["floor"]

    def p(self, x, y, z=0.0):
        return (x * self.t, -z)


def projection(spec):
    return {"iso": Iso, "top": Top, "side": Side}[spec["projection"]](spec)


# ================================================================ ground
def tile_svg(proj, x, y, kind, connect="") -> list[str]:
    """Shapes for one ground cell at grid x, y."""
    out = []
    if proj.name == "side":
        return out
    corners = [proj.p(x, y), proj.p(x + 1, y), proj.p(x + 1, y + 1), proj.p(x, y + 1)]
    base = {"plaza": INK["paper"], "lot": INK["paper"], "park": INK["gold"], "water": INK["key"],
            "road": INK["paper"], "bridge": INK["key"]}[kind]
    out.append(poly(corners, base))
    at = lambda u, v: proj.p(x + u, y + v)
    if kind == "park":
        rng = random.Random(x * 31 + y * 17)
        for _ in range(3):
            u, v = rng.uniform(.25, .75), rng.uniform(.25, .75)
            r = proj.t * .09
            cx, cy = at(u, v)
            out.append(f'<ellipse fill="{INK["key"]}" cx="{fmt(cx + r * .35)}" cy="{fmt(cy + r * .35)}" rx="{fmt(r)}" ry="{fmt(r * (.6 if proj.name == "iso" else 1))}"/>')
            out.append(f'<circle fill="{INK["teal"]}" cx="{fmt(cx)}" cy="{fmt(cy - r * .5)}" r="{fmt(r)}"/>')
    if kind in ("water", "bridge"):
        rng = random.Random(x * 13 + y * 7)
        for _ in range(2):
            u, v = rng.uniform(.2, .6), rng.uniform(.25, .8)
            a, b = at(u, v), at(u + .22, v)
            out.append(poly([a, b, (b[0], b[1] + 1.6), (a[0], a[1] + 1.6)], INK["gold"]))
    if kind in ("road", "bridge"):
        w = .34  # half-width of the carriageway
        arms = {"N": [(.5 - w, 0), (.5 + w, 0), (.5 + w, .5), (.5 - w, .5)],
                "S": [(.5 - w, .5), (.5 + w, .5), (.5 + w, 1), (.5 - w, 1)],
                "W": [(0, .5 - w), (.5, .5 - w), (.5, .5 + w), (0, .5 + w)],
                "E": [(.5, .5 - w), (1, .5 - w), (1, .5 + w), (.5, .5 + w)]}
        hub = [(.5 - w, .5 - w), (.5 + w, .5 - w), (.5 + w, .5 + w), (.5 - w, .5 + w)]
        road = INK["teal"]
        out.append(poly([at(u, v) for u, v in hub], road))
        for d in connect:
            out.append(poly([at(u, v) for u, v in arms[d]], road))
        dash = {"N": [(.5, .06), (.5, .3)], "S": [(.5, .7), (.5, .94)], "W": [(.06, .5), (.3, .5)], "E": [(.7, .5), (.94, .5)]}
        for d in connect:
            (u0, v0), (u1, v1) = dash[d]
            du, dv = (.025, 0) if u0 == u1 else (0, .025)
            out.append(poly([at(u0 - du, v0 - dv), at(u1 - du, v1 - dv), at(u1 + du, v1 + dv), at(u0 + du, v0 + dv)], INK["paper"]))
    return out


# ================================================================ buildings
def building_svg(proj, b) -> list[str]:
    x, y = b["at"]
    w, d = b.get("size", [1, 1])
    floors = max(1, int(b.get("floors", 4)))
    face = INK[b.get("face", "teal")]
    roof = b.get("roof", "flat")
    lights = float(b.get("lights", 0.5))
    rng = random.Random(b.get("seed", x * 7 + y * 13 + floors))
    h = floors * proj.fh
    if proj.name == "iso":
        return iso_building(proj, x, y, w, d, h, floors, face, roof, lights, rng)
    if proj.name == "top":
        return top_building(proj, x, y, w, d, h, face, roof)
    return side_building(proj, x, w, h, floors, face, roof, lights, rng, layer=b.get("_layer", 0))


def iso_box(proj, x0, y0, x1, y1, z0, z1, face, top=INK["paper"]):
    P = proj.p
    left = [P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)]
    right = [P(x1, y1, z0), P(x1, y0, z0), P(x1, y0, z1), P(x1, y1, z1)]
    roof = [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)]
    # a key parapet rim so a paper roof never vanishes against paper ground or sky
    rim = min(.08, (x1 - x0) * .15, (y1 - y0) * .15)
    inner = [P(x0 + rim, y0 + rim, z1), P(x1 - rim, y0 + rim, z1), P(x1 - rim, y1 - rim, z1), P(x0 + rim, y1 - rim, z1)]
    parts = [poly(left, face), poly(right, INK["key"]), poly(roof, INK["key"]), poly(inner, top)]
    if face in (INK["paper"], INK["gold"]):
        # light walls get a key edge on their open side and base so they never melt into the ground
        a, b = P(x0, y1, z0), P(x0, y1, z1)
        parts.append(poly([(a[0], a[1]), (a[0] + 1.6, a[1] + .8), (b[0] + 1.6, b[1] + .8), (b[0], b[1])], INK["key"]))
        c, d = P(x1, y1, z0), P(x0, y1, z0)
        parts.append(poly([(d[0], d[1] - 1.4), (c[0], c[1] - 1.4), (c[0], c[1]), (d[0], d[1])], INK["key"]))
    return parts


def window_ink(face_hex):
    """Lit windows: gold on dark or mid faces, key on light faces."""
    return INK["key"] if face_hex in (INK["paper"], INK["gold"]) else INK["gold"]


def iso_windows(proj, x0, y0, x1, y1, floors, lights, face, rng, z_base=0.0):
    """Lit windows only, two per tile per floor: bold enough to survive a print."""
    out = []
    P = proj.p
    fh = proj.fh
    for f in range(floors):
        z0, z1 = z_base + f * fh + fh * .28, z_base + f * fh + fh * .8
        cols = max(1, round((x1 - x0) * 2))
        for c in range(cols):
            if rng.random() < lights:
                u0 = x0 + (c + .2) * (x1 - x0) / cols
                u1 = x0 + (c + .8) * (x1 - x0) / cols
                out.append(poly([P(u0, y1, z0), P(u1, y1, z0), P(u1, y1, z1), P(u0, y1, z1)], window_ink(face)))
        cols = max(1, round((y1 - y0) * 2))
        for c in range(cols):
            if rng.random() < lights:
                v0 = y1 - (c + .2) * (y1 - y0) / cols
                v1 = y1 - (c + .8) * (y1 - y0) / cols
                out.append(poly([P(x1, v0, z0), P(x1, v1, z0), P(x1, v1, z1), P(x1, v0, z1)], INK["gold"]))
    return out


def iso_building(proj, x, y, w, d, h, floors, face, roof, lights, rng):
    out = iso_box(proj, x, y, x + w, y + d, 0, h, face)
    out += iso_windows(proj, x, y, x + w, y + d, floors, lights, face, rng)
    P = proj.p
    cx, cy = x + w / 2, y + d / 2
    if roof == "stepped":
        z = h
        inset, step = .2, max(2, floors // 3)
        for k in range(2):
            x0, y0, x1, y1 = x + inset * (k + 1) * w / 2, y + inset * (k + 1) * d / 2, x + w - inset * (k + 1) * w / 2, y + d - inset * (k + 1) * d / 2
            hz = step * proj.fh * (1 - k * .35)
            out += iso_box(proj, x0, y0, x1, y1, z, z + hz, face)
            out += iso_windows(proj, x0, y0, x1, y1, max(1, round(hz / proj.fh)), lights, face, rng, z_base=z)
            z += hz
        sx, sy = P(cx, cy, z)
        out.append(poly([(sx - 1.2, sy), (sx + 1.2, sy), (sx, sy - proj.t * .35)], INK["key"]))
    elif roof == "dome":
        r = min(w, d) * .34
        drum_h = proj.fh * 1.4
        sx, sy = P(cx, cy, h)
        rx, ry = r * proj.t / math.sqrt(2) * 1.0, r * proj.t / math.sqrt(2) * .5
        out.append(f'<path fill="{INK["key"]}" d="M{fmt(sx - rx)} {fmt(sy)}v{fmt(-drum_h)}a{fmt(rx)} {fmt(ry)} 0 0 0 {fmt(2 * rx)} 0v{fmt(drum_h)}a{fmt(rx)} {fmt(ry)} 0 0 1 {fmt(-2 * rx)} 0z"/>')
        out.append(f'<path fill="{face}" d="M{fmt(sx - rx)} {fmt(sy)}v{fmt(-drum_h)}a{fmt(rx)} {fmt(ry)} 0 0 0 {fmt(rx)} {fmt(ry)}v{fmt(drum_h)}a{fmt(rx)} {fmt(ry)} 0 0 1 {fmt(-rx)} {fmt(-ry)}z"/>')
        for k in range(5):
            px = sx - rx * .85 + k * rx * .4
            out.append(f'<rect fill="{INK["key"]}" x="{fmt(px)}" y="{fmt(sy - drum_h * .8 + ry * .55 * (1 - abs(k - 2) / 2.5))}" width="{fmt(rx * .12)}" height="{fmt(drum_h * .55)}"/>')
        top = sy - drum_h
        out.append(f'<path fill="{INK["gold"]}" d="M{fmt(sx - rx)} {fmt(top)}a{fmt(rx)} {fmt(rx * 1.05)} 0 0 1 {fmt(2 * rx)} 0a{fmt(rx)} {fmt(ry)} 0 0 1 {fmt(-2 * rx)} 0z"/>')
        out.append(f'<path fill="{INK["key"]}" d="M{fmt(sx)} {fmt(top - rx * 1.05)}a{fmt(rx)} {fmt(rx * 1.05)} 0 0 1 {fmt(rx)} {fmt(rx * 1.05)}a{fmt(rx)} {fmt(ry)} 0 0 1 {fmt(-rx)} {fmt(ry)}z"/>')
        out.append(f'<rect fill="{INK["key"]}" x="{fmt(sx - 1.3)}" y="{fmt(top - rx * 1.05 - proj.t * .2)}" width="2.6" height="{fmt(proj.t * .2)}"/>')
    elif roof == "spire":
        sh = proj.t * (.6 + .15 * min(w, d))
        apex = P(cx, cy, h + sh)
        out.append(poly([P(x, y + d, h), P(x + w, y + d, h), apex], face))
        out.append(poly([P(x + w, y + d, h), P(x + w, y, h), apex], INK["key"]))
    elif roof == "sign":
        y0 = y + d * .45
        z0, z1 = h + proj.fh * .9, h + proj.fh * 3
        for u in (x + w * .25, x + w * .75):
            a, b = P(u, y0, h), P(u, y0, z0)
            out.append(poly([(a[0] - 1, a[1]), (a[0] + 1, a[1]), (b[0] + 1, b[1]), (b[0] - 1, b[1])], INK["key"]))
        out.append(poly([P(x + w * .1, y0, z0), P(x + w * .9, y0, z0), P(x + w * .9, y0, z1), P(x + w * .1, y0, z1)], INK["coral"]))
        a, b = P(x + w * .18, y0, (z0 + z1) / 2), P(x + w * .82, y0, (z0 + z1) / 2)
        out.append(poly([(a[0], a[1] - 1.2), (b[0], b[1] - 1.2), (b[0], b[1] + 1.2), (a[0], a[1] + 1.2)], INK["paper"]))
    return out


def top_building(proj, x, y, w, d, h, face, roof):
    t = proj.t
    x0, y0, x1, y1 = x * t + 2, y * t + 2, (x + w) * t - 2, (y + d) * t - 2
    s = min(h * .16, t * .55)  # shadow length to the lower right
    out = [poly([(x1, y0), (x1 + s, y0 + s), (x1 + s, y1 + s), (x0 + s, y1 + s), (x0, y1), (x1, y1)], INK["key"])]
    out.append(poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], face))
    m = t * .12
    out.append(poly([(x0 + m - 1.5, y0 + m - 1.5), (x1 - m + 1.5, y0 + m - 1.5), (x1 - m + 1.5, y1 - m + 1.5), (x0 + m - 1.5, y1 - m + 1.5)], INK["key"]))
    out.append(poly([(x0 + m, y0 + m), (x1 - m, y0 + m), (x1 - m, y1 - m), (x0 + m, y1 - m)], INK["paper"]))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if roof == "stepped":
        for k, ink in ((1, face), (2, INK["paper"])):
            i = m + k * t * .14
            out.append(poly([(x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i)], ink))
    elif roof == "dome":
        r = min(x1 - x0, y1 - y0) * .32
        out.append(f'<circle fill="{face}" cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(r * 1.25)}"/>')
        out.append(f'<circle fill="{INK["gold"]}" cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(r)}"/>')
        out.append(f'<path fill="{INK["key"]}" d="M{fmt(cx)} {fmt(cy - r)}a{fmt(r)} {fmt(r)} 0 0 1 0 {fmt(2 * r)}z"/>')
    elif roof == "spire":
        out.append(poly([(x0 + m, y0 + m), (x1 - m, y0 + m), (cx, cy)], face))
        out.append(poly([(x1 - m, y0 + m), (x1 - m, y1 - m), (cx, cy)], INK["key"]))
        out.append(poly([(x0 + m, y1 - m), (x1 - m, y1 - m), (cx, cy)], INK["key"]))
    elif roof == "sign":
        out.append(poly([(x0 + m * 1.5, cy - t * .06), (x1 - m * 1.5, cy - t * .06), (x1 - m * 1.5, cy + t * .06), (x0 + m * 1.5, cy + t * .06)], INK["coral"]))
    return out


def side_building(proj, x, w, h, floors, face, roof, lights, rng, layer=0):
    t = proj.t
    x0, x1 = x * t + 1, (x + w) * t - 1
    body = face if layer == 0 else (INK["teal"] if face != INK["teal"] else INK["key"])
    out = [poly([(x0, 0), (x1, 0), (x1, -h), (x0, -h)], body)]
    cols = max(1, round(w * 2))
    for f in range(floors):
        for c in range(cols):
            if rng.random() >= lights:
                continue
            u0 = x0 + (c + .2) * (x1 - x0) / cols
            u1 = x0 + (c + .8) * (x1 - x0) / cols
            z0, z1 = f * proj.fh + proj.fh * .28, f * proj.fh + proj.fh * .8
            out.append(poly([(u0, -z0), (u1, -z0), (u1, -z1), (u0, -z1)], window_ink(body)))
    cx = (x0 + x1) / 2
    if roof == "stepped":
        z = h
        for k in range(2):
            i = (x1 - x0) * .18 * (k + 1)
            hz = proj.fh * max(2, floors // 3) * (1 - k * .35)
            out.append(poly([(x0 + i, -z), (x1 - i, -z), (x1 - i, -z - hz), (x0 + i, -z - hz)], body))
            z += hz
        out.append(poly([(cx - 1.2, -z), (cx + 1.2, -z), (cx, -z - t * .35)], INK["key"]))
    elif roof == "dome":
        r = (x1 - x0) * .3
        dh = proj.fh * 1.4
        out.append(poly([(cx - r, -h), (cx + r, -h), (cx + r, -h - dh), (cx - r, -h - dh)], INK["key"]))
        out.append(f'<path fill="{INK["gold"]}" d="M{fmt(cx - r)} {fmt(-h - dh)}a{fmt(r)} {fmt(r * 1.05)} 0 0 1 {fmt(2 * r)} 0z"/>')
        out.append(f'<path fill="{INK["key"]}" d="M{fmt(cx)} {fmt(-h - dh - r * 1.05)}a{fmt(r)} {fmt(r * 1.05)} 0 0 1 {fmt(r)} {fmt(r * 1.05)}h{fmt(-r)}z"/>')
        out.append(f'<rect fill="{INK["key"]}" x="{fmt(cx - 1.3)}" y="{fmt(-h - dh - r * 1.05 - t * .2)}" width="2.6" height="{fmt(t * .2)}"/>')
    elif roof == "spire":
        out.append(poly([(x0, -h), (x1, -h), (cx, -h - t * (.6 + .15 * w))], body))
        out.append(poly([(cx, -h), (x1, -h), (cx, -h - t * (.6 + .15 * w))], INK["key"]))
    elif roof == "sign":
        z0, z1 = h + proj.fh * .9, h + proj.fh * 3
        for u in (x0 + (x1 - x0) * .25, x0 + (x1 - x0) * .75):
            out.append(poly([(u - 1, -h), (u + 1, -h), (u + 1, -z0), (u - 1, -z0)], INK["key"]))
        out.append(poly([(x0 + 3, -z0), (x1 - 3, -z0), (x1 - 3, -z1), (x0 + 3, -z1)], INK["coral"]))
    return out


# ================================================================ layouts
def parse_ground(rows):
    kinds = {"R": "road", ".": "plaza", "P": "park", "W": "water", "B": "bridge", "#": "lot"}
    grid = [[kinds.get(ch, "plaza") for ch in row] for row in rows]
    def roadish(xx, yy):
        return 0 <= yy < len(grid) and 0 <= xx < len(grid[yy]) and grid[yy][xx] in ("road", "bridge")
    cells = []
    for yy, row in enumerate(grid):
        for xx, kind in enumerate(row):
            connect = ""
            if kind in ("road", "bridge"):
                connect = "".join(d for d, (dx, dy) in {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}.items() if roadish(xx + dx, yy + dy))
            cells.append((xx, yy, kind, connect))
    return cells


def iso_order(buildings):
    """Painter's order for non-overlapping footprints: draw A before B when A is behind."""
    def behind(a, b):
        ax0, ay0 = a["at"]; aw, ad = a.get("size", [1, 1])
        bx0, by0 = b["at"]; bw, bd = b.get("size", [1, 1])
        return ax0 + aw <= bx0 or ay0 + ad <= by0
    remaining, ordered = list(buildings), []
    while remaining:
        for cand in remaining:
            if not any(behind(o, cand) for o in remaining if o is not cand):
                ordered.append(cand)
                remaining.remove(cand)
                break
        else:  # cycle (shouldn't happen on a grid); fall back to depth sort
            remaining.sort(key=lambda b: sum(b["at"]) + sum(b.get("size", [1, 1])))
            ordered += remaining
            break
    return ordered


def backdrop(bounds, proj) -> list[str]:
    x0, y0, x1, y1 = bounds
    cx = (x0 + x1) / 2
    # side view: the sun sits on the street line, behind the skyline
    horizon = y0 + (y1 - y0) * .42 if proj.name != "side" else 0.0
    r = (x1 - x0) * (.2 if proj.name != "side" else .3)
    out = []
    for i in range(18):
        a0 = math.radians(180 + i * 10)
        a1 = a0 + math.radians(5)
        R = (x1 - x0) * 1.2
        out.append(poly([(cx, horizon), (cx + R * math.cos(a0), horizon + R * math.sin(a0)), (cx + R * math.cos(a1), horizon + R * math.sin(a1))], INK["gold"]))
    out.append(f'<circle fill="{INK["coral"]}" cx="{fmt(cx)}" cy="{fmt(horizon)}" r="{fmt(r)}"/>')
    for k, (dy, hh) in enumerate(((-.38, .025), (-.24, .04), (-.1, .06))):
        out.append(f'<rect fill="{INK["paper"]}" x="{fmt(cx - r)}" y="{fmt(horizon + r * dy)}" width="{fmt(2 * r)}" height="{fmt(r * hh)}"/>')
    return out


def bounds_of(parts, pad=8.0):
    """Exact bounds of the drawn shapes, measured with the rasterizer's parser."""
    import xml.etree.ElementTree as ET
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import raster
    root = ET.fromstring('<svg xmlns="http://www.w3.org/2000/svg">' + "".join(parts) + "</svg>")
    shapes = []
    raster.collect(root, raster.IDENTITY, {}, shapes)
    pts = [pt for _, _, _, polys in shapes for poly_ in polys for pt in poly_]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def wrap(parts, kind, bounds, extra="", label=""):
    x0, y0, x1, y1 = bounds
    w, h = x1 - x0, y1 - y0
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(x0)} {fmt(y0)} {fmt(w)} {fmt(h)}" '
            f'width="{fmt(w)}" height="{fmt(h)}" data-gp-kind="{kind}" role="img" aria-label="{label}"{extra}>\n'
            + "\n".join(parts) + "\n</svg>\n")


def rotate_layout(layout, view):
    """Turn the map so the camera looks from `view` (default south)."""
    turns = {"south": 0, "west": 1, "north": 2, "east": 3}[view]
    ground = [list(r) for r in layout.get("ground", [])]
    width = max((len(r) for r in ground), default=0)
    ground = [r + ["."] * (width - len(r)) for r in ground]
    buildings = [dict(b) for b in layout.get("buildings", [])]
    for _ in range(turns):
        rows = len(ground)
        ground = [[ground[rows - 1 - y][x] for y in range(rows)] for x in range(len(ground[0]))]
        for b in buildings:
            (x, y), (w, d) = b["at"], b.get("size", [1, 1])
            b["at"], b["size"] = [rows - y - d, x], [d, w]
    return {**layout, "ground": ["".join(r) for r in ground], "buildings": buildings}


def render_layout(layout, spec, with_backdrop=False, view="south"):
    layout = rotate_layout(layout, view)
    proj = projection(spec)
    ground, blds = [], []
    for x, y, kind, connect in parse_ground(layout.get("ground", [])):
        ground += tile_svg(proj, x, y, kind, connect)
    buildings = layout.get("buildings", [])
    if proj.name == "iso":
        for b in iso_order(buildings):
            blds += building_svg(proj, b)
    elif proj.name == "top":
        for b in sorted(buildings, key=lambda b: (b["at"][1], b["at"][0])):
            blds += building_svg(proj, b)
    else:
        depth = max((b["at"][1] for b in buildings), default=0)
        # back rows first, as darker silhouettes; front row in full color
        for b in sorted(buildings, key=lambda b: (b["at"][1], b["at"][0])):
            layer = 0 if b["at"][1] >= depth else 1
            blds += building_svg(proj, {**b, "_layer": layer})
        width = max((len(r) for r in layout.get("ground", [])), default=8) * proj.t
        ground.append(poly([(0, 0), (width, 0), (width, proj.t * .5), (0, proj.t * .5)], INK["key"]))
        for k in range(int(width // (proj.t * .5))):
            u = k * proj.t * .5 + proj.t * .12
            ground.append(poly([(u, proj.t * .22), (u + proj.t * .22, proj.t * .22), (u + proj.t * .22, proj.t * .28), (u, proj.t * .28)], INK["paper"]))
    parts = ground + blds
    b = bounds_of(parts, pad=proj.t * .3)
    back = []
    if with_backdrop:
        b = (b[0] - proj.t, b[1] - proj.t * 2.5, b[2] + proj.t, b[3] + proj.t * .3)
        sky_bottom = 0.0 if proj.name == "side" else b[3]  # side view: no sky below the street
        back = [f'<rect fill="{INK["paper"]}" x="{fmt(b[0])}" y="{fmt(b[1])}" width="{fmt(b[2] - b[0])}" height="{fmt(b[3] - b[1])}"/>',
                f'<clipPath id="gp-sky"><rect x="{fmt(b[0])}" y="{fmt(b[1])}" width="{fmt(b[2] - b[0])}" height="{fmt(sky_bottom - b[1])}"/></clipPath>',
                '<g id="sky" clip-path="url(#gp-sky)">'] + backdrop(b, proj) + ["</g>"]
    return wrap(back + parts, "map", b, label=layout.get("name", "City layout"))


def anchor_for(proj, x, y, w, d):
    if proj.name == "iso":
        return proj.p(x + w, y + d)
    if proj.name == "top":
        return proj.p(x, y + d)
    return proj.p(x, 0)


# ================================================================ CLI
def load_spec(args):
    spec = dict(DEFAULT_SPEC)
    path = Path(getattr(args, "spec", None) or "art-spec.json")
    if path.exists():
        spec.update(json.loads(path.read_text()))
    if getattr(args, "projection", None):
        spec["projection"] = args.projection
    if getattr(args, "tile", None):
        spec["tile"] = args.tile
    return spec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--spec")
    common.add_argument("--projection", choices=("iso", "top", "side"))
    common.add_argument("--tile", type=int)
    common.add_argument("-o", "--output", required=True)

    s = sub.add_parser("spec", help="write an art spec")
    s.add_argument("--projection", choices=("iso", "top", "side"), default="iso")
    s.add_argument("--tile", type=int, default=64)
    s.add_argument("-o", "--output", default="art-spec.json")

    bp = sub.add_parser("building", parents=[common])
    bp.add_argument("--size", default="1x1")
    bp.add_argument("--floors", type=int, default=4)
    bp.add_argument("--roof", choices=ROOFS, default="flat")
    bp.add_argument("--face", choices=FACES, default="teal")
    bp.add_argument("--lights", type=float, default=.5)
    bp.add_argument("--seed", type=int, default=1)

    tp = sub.add_parser("tile", parents=[common])
    tp.add_argument("--kind", choices=("road", "plaza", "park", "water", "bridge"), default="plaza")
    tp.add_argument("--connect", default="")

    lp = sub.add_parser("layout", parents=[common])
    lp.add_argument("layout")
    lp.add_argument("--backdrop", action="store_true")
    lp.add_argument("--view", choices=("south", "west", "north", "east"), default="south",
                    help="which side the camera looks from")
    args = ap.parse_args(argv)

    if args.cmd == "spec":
        spec = {**DEFAULT_SPEC, "projection": args.projection, "tile": args.tile}
        Path(args.output).write_text(json.dumps(spec, indent=2) + "\n")
        print(f"Wrote {args.output}")
        return 0
    spec = load_spec(args)
    proj = projection(spec)
    if args.cmd == "building":
        w, d = (int(v) for v in args.size.lower().split("x"))
        b = {"at": [0, 0], "size": [w, d], "floors": args.floors, "roof": args.roof, "face": args.face,
             "lights": args.lights, "seed": args.seed}
        parts = building_svg(proj, b)
        ax, ay = anchor_for(proj, 0, 0, w, d)
        svg = wrap(parts, "building", bounds_of(parts, pad=4), extra=f' data-anchor="{fmt(ax)} {fmt(ay)}"',
                   label=f"{args.floors}-floor {args.roof} building")
    elif args.cmd == "tile":
        parts = tile_svg(proj, 0, 0, args.kind, args.connect.upper())
        if not parts:
            print("Side view has no ground tiles; the layout draws a street strip instead.", file=sys.stderr)
            return 1
        ax, ay = anchor_for(proj, 0, 0, 1, 1)
        svg = wrap(parts, "tile", bounds_of(parts, pad=0), extra=f' data-anchor="{fmt(ax)} {fmt(ay)}"', label=f"{args.kind} tile")
    else:
        layout = json.loads(Path(args.layout).read_text())
        svg = render_layout(layout, spec, args.backdrop, args.view)
    Path(args.output).write_text(svg)
    print(f"Wrote {args.output} ({spec['projection']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
