#!/usr/bin/env python3
"""Check gig-poster SVG sprites against the print rules.

Usage:
    python3 scripts/check_svg.py path/to/art.svg [more.svg ...]

A root data-gp-kind attribute says what a file is: sprite (the default; a
standalone icon), cutout (a sprite placed into a scene that supplies its own
light), or map, building, tile, lettering or poster (sized by the kit).

Errors (exit status 1) break the house style or the build:
  * a sprite's root viewBox is not "0 0 96 96" (kit pieces and posters, marked
    with data-gp-kind on the root, size themselves)
  * a fill, stroke or stop color is not one of the five inks
  * the file embeds scripts, raster images, foreignObject or external links
  * a top-level group has no id, or two elements share an id

Warnings (printed, exit status 0) need a human look:
  * the rendered sprite has no light shape: paper and gold together cover
    under 12% of it, so it will read as a dark smudge at 32 px
  * one ink covers more than 70% of the sprite, so it will read as a blob
  * strokes are used (the style is built from filled shapes)
  * the drawing (excluding <metadata>) is larger than 8 KB
  * there is no group at all to animate or align against

Only the Python standard library is required.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

INKS = {
    "#f5e8c8": "paper",
    "#f2b33d": "gold",
    "#e9624c": "coral",
    "#2c6b66": "teal",
    "#172840": "key",
}
ALLOWED_KEYWORDS = {"none", "currentcolor", "transparent", "inherit"}
BANNED_TAGS = {"script", "image", "foreignObject", "iframe", "audio", "video"}
SVG_NS = "{http://www.w3.org/2000/svg}"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
COLOR_ATTRS = ("fill", "stroke", "stop-color", "color")
SIZE_BUDGET = 8 * 1024


def local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def colors_in_style(style: str) -> dict[str, str]:
    found = {}
    for decl in style.split(";"):
        if ":" in decl:
            key, value = (part.strip() for part in decl.split(":", 1))
            if key in COLOR_ATTRS:
                found[key] = value
    return found


def normalise(value: str) -> str | None:
    """Return the ink name for a color value, or None if it is off-palette."""
    v = value.strip().lower()
    if v in ALLOWED_KEYWORDS or v.startswith("url("):
        return v
    if re.fullmatch(r"#[0-9a-f]{3}", v):
        v = "#" + "".join(ch * 2 for ch in v[1:])
    return INKS.get(v)


def value_warnings(path: Path) -> list[str]:
    """Render the sprite small and measure how much of it each ink covers."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import raster
        rows = raster.render(str(path), 48, ss=2)
    except Exception as exc:  # rendering is advisory; never block the lint on it
        return [f"could not render to measure inks ({exc})"]
    inks = {name: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h, name in INKS.items()}
    counts = dict.fromkeys(inks, 0)
    total = 0
    for row in rows:
        for x in range(0, len(row), 4):
            if row[x + 3] < 128:
                continue
            px = tuple(row[x:x + 3])
            name = min(inks, key=lambda n: sum((a - b) ** 2 for a, b in zip(px, inks[n])))
            counts[name] += 1
            total += 1
    if not total:
        return ["nothing visible was drawn"]
    share = {n: c / total for n, c in counts.items()}
    out = []
    if share["paper"] + share["gold"] < 0.12:
        out.append("no light shape: paper and gold cover only "
                   f"{(share['paper'] + share['gold']):.0%}; put the subject against its own sun, moon or paper shape")
    # A big paper or gold backdrop is the light shape doing its job; only
    # a mid or dark ink taking over makes the subject a blob.
    top = max(("coral", "teal", "key"), key=share.get)
    if share[top] > 0.70:
        out.append(f"{top} covers {share[top]:.0%} of the sprite; break it up so it doesn't read as a blob")
    return out


def check(path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return [f"not well-formed XML: {exc}"], warnings

    if local(root.tag) != "svg":
        return ["root element is not <svg>"], warnings
    viewbox = " ".join(root.get("viewBox", "").replace(",", " ").split())
    kind = root.get("data-gp-kind", "sprite")  # kit pieces and posters size themselves
    if kind in ("sprite", "cutout") and viewbox != "0 0 96 96":
        errors.append(f'viewBox is "{viewbox or "missing"}"; use "0 0 96 96"')
    if not root.get("aria-label") and root.find(f"{SVG_NS}title") is None:
        warnings.append("no aria-label or <title>; give the sprite an accessible name")

    ids: dict[str, int] = {}
    uses_stroke = False
    for el in root.iter():
        tag = local(el.tag)
        if tag in BANNED_TAGS:
            errors.append(f"<{tag}> is not allowed; sprites must be self-contained vector art")
        href = el.get("href") or el.get(XLINK_HREF)
        if href and not href.startswith("#"):
            errors.append(f'external reference "{href}" on <{tag}>')
        if el.get("id"):
            ids[el.get("id")] = ids.get(el.get("id"), 0) + 1
        colors = {a: el.get(a) for a in COLOR_ATTRS if el.get(a)}
        colors.update(colors_in_style(el.get("style", "")))
        for attr, value in colors.items():
            if normalise(value) is None:
                errors.append(f'<{tag}> {attr}="{value}" is not one of the five inks')
            if attr == "stroke" and value.strip().lower() != "none":
                uses_stroke = True
    for style_el in root.iter(f"{SVG_NS}style"):
        for value in re.findall(r"#[0-9a-fA-F]{3,6}\b", style_el.text or ""):
            if normalise(value) is None:
                errors.append(f"<style> uses {value}, which is not one of the five inks")

    for name, count in ids.items():
        if count > 1:
            errors.append(f'id "{name}" is used {count} times')

    groups = [child for child in root if local(child.tag) == "g"]
    if not groups and kind in ("sprite", "cutout"):
        warnings.append("no <g> groups; group parts by hinge so they can move and align")
    for group in groups if kind in ("sprite", "cutout") else []:
        if not group.get("id") and not group.get("class"):
            errors.append("a top-level <g> has no id; name each group for its part")

    if not errors and kind == "sprite":
        warnings.extend(value_warnings(path))
    if uses_stroke:
        warnings.append("strokes found; the print style builds contours from filled shapes")
    # Measure the drawing, not <metadata> (provenance or editor data some tools embed).
    text = path.read_text(encoding="utf-8", errors="replace")
    size = len(re.sub(r"<metadata\b.*?</metadata>", "", text, flags=re.S).encode())
    if size > SIZE_BUDGET and kind in ("sprite", "cutout"):
        warnings.append(f"drawing is {size} bytes; keep sprites under {SIZE_BUDGET} bytes")
    return errors, warnings


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv else 2
    failed = False
    for arg in argv:
        path = Path(arg)
        errors, warnings = check(path)
        status = "FAIL" if errors else "ok"
        print(f"{status:4}  {path}")
        for message in errors:
            print(f"      error: {message}")
        for message in warnings:
            print(f"      warn:  {message}")
        failed = failed or bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
