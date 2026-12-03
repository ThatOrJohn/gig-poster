#!/usr/bin/env python3
"""Render a print proof sheet: each sprite at poster size, at 32 px, and the
32 px raster magnified so every pixel can be inspected.

Usage:
    python3 scripts/render_proof.py art.svg [art-open.svg ...] [-o proof.png]
                                    [--references] [--poster 288]

  --references  add the bundled reference sprites for comparison
  --gray        render in grayscale, to check that the inks separate in value
  -o            output PNG (default: proof.png beside the first input)

  --engine      auto (default): headless Chrome or Chromium if it runs, else the
                built-in Python rasterizer; or force `chrome` or `python`

Chrome draws everything a browser can. The Python rasterizer (scripts/raster.py)
needs nothing installed and works inside agent sandboxes where Chrome can't
start; it draws filled shapes only, which is all the house style uses. Set
CHROME=/path/to/binary if Chrome is not found automatically.
Only the Python standard library is required.
"""
from __future__ import annotations

import argparse
import base64
import html
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import raster  # noqa: E402  (bundled, stdlib-only)

SKILL_DIR = Path(__file__).resolve().parent.parent
REFERENCES = [SKILL_DIR / "assets" / name for name in ("bat.svg", "fox.svg", "marquee.svg")]
CANDIDATES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]


def find_chrome() -> str | None:
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for candidate in CANDIDATES:
        found = shutil.which(candidate) or (candidate if Path(candidate).exists() else None)
        if found:
            return found
    return None


def data_uri(path: Path) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()


def build_html(paths: list[Path], poster: int, gray: bool = False) -> str:
    cells = []
    for i, path in enumerate(paths):
        uri = data_uri(path)
        cells.append(f"""
<figure>
  <img class="poster" src="{uri}" width="{poster}" height="{poster}" alt="">
  <div class="row">
    <img src="{uri}" width="32" height="32" alt="">
    <canvas id="c{i}" width="32" height="32" data-src="{uri}"></canvas>
  </div>
  <figcaption>{html.escape(path.name)}</figcaption>
</figure>""")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;padding:24px;background:#F5E8C8;color:#172840;font:14px system-ui,sans-serif{";filter:grayscale(1)" if gray else ""}}}
main{{display:flex;flex-wrap:wrap;gap:28px;align-items:flex-start}}
figure{{margin:0;display:flex;flex-direction:column;gap:12px}}
.poster{{outline:1px dashed #17284033}}
.row{{display:flex;gap:16px;align-items:flex-end}}
canvas{{width:192px;height:192px;image-rendering:pixelated;outline:1px solid #17284033}}
</style></head><body><main>{''.join(cells)}</main><script>
for (const c of document.querySelectorAll('canvas')) {{
  const img = new Image();
  img.onload = () => c.getContext('2d').drawImage(img, 0, 0, 32, 32);
  img.src = c.dataset.src;
}}
</script></body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("svgs", nargs="+", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--references", action="store_true")
    parser.add_argument("--poster", type=int, default=288)
    parser.add_argument("--engine", choices=("auto", "chrome", "python"), default="auto")
    parser.add_argument("--gray", action="store_true", help="render the sheet in grayscale to check values")
    args = parser.parse_args()

    paths = [p.resolve() for p in args.svgs]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        parser.error("not found: " + ", ".join(missing))
    if args.references:
        paths += [p for p in REFERENCES if p.exists()]
    output = (args.output or paths[0].with_name("proof.png")).resolve()
    page = build_html(paths, args.poster, args.gray)

    chrome = find_chrome() if args.engine != "python" else None
    if not chrome:
        if args.engine == "chrome":
            print("No Chrome or Chromium found; set CHROME=/path/to/binary.", file=sys.stderr)
            return 1
        return python_sheet(paths, args.poster, output, args.gray)

    column = args.poster + 28
    per_row = max(1, min(len(paths), 1400 // column))
    rows = -(-len(paths) // per_row)
    width = 48 + per_row * column
    height = 48 + rows * (args.poster + 260)
    # A throwaway profile keeps Chrome out of the user's own profile and lets it
    # start inside sandboxes where the home folder is not writable.
    with tempfile.TemporaryDirectory() as tmp:
        page_path = Path(tmp) / "proof.html"
        page_path.write_text(page)
        result = subprocess.run([
            chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
            "--no-first-run", "--disable-extensions", f"--user-data-dir={Path(tmp) / 'profile'}",
            "--force-device-scale-factor=1", f"--window-size={width},{height}",
            "--virtual-time-budget=2000", f"--screenshot={output}", page_path.as_uri(),
        ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=120)
    if result.returncode != 0 or not output.exists():
        reason = (result.stderr or "").strip().splitlines()[-1:] or ["no error output"]
        if args.engine == "chrome":
            print(f"Chrome could not render the proof ({reason[0][:200]}).", file=sys.stderr)
            return 1
        print("Chrome could not start here; using the built-in Python rasterizer.", file=sys.stderr)
        return python_sheet(paths, args.poster, output, args.gray)
    print(f"Wrote {output} (Chrome)")
    return 0


def python_sheet(paths: list[Path], poster: int, output: Path, gray: bool = False) -> int:
    """Same layout as the Chrome sheet, drawn with scripts/raster.py."""
    paper, rule = (0xF5, 0xE8, 0xC8), (0xD9, 0xCC, 0xAE)
    zoom, gap, pad = 6, 28, 24
    column = max(poster, 32 + 16 + 32 * zoom)
    per_row = max(1, min(len(paths), 1400 // (column + gap)))
    rows = -(-len(paths) // per_row)
    cell_h = poster + 12 + 32 * zoom
    sheet = raster.Canvas(pad * 2 + per_row * column + (per_row - 1) * gap,
                          pad * 2 + rows * cell_h + (rows - 1) * gap, paper)
    for i, path in enumerate(paths):
        x = pad + (i % per_row) * (column + gap)
        y = pad + (i // per_row) * (cell_h + gap)
        sheet.paste(raster.render(str(path), poster), x, y)
        sheet.frame(x, y, poster, poster, rule)
        small = raster.render(str(path), 32)
        base = y + poster + 12
        sheet.paste(small, x, base + 32 * zoom - 32)
        sheet.paste(small, x + 48, base, zoom=zoom)
        sheet.frame(x + 48, base, 32 * zoom, 32 * zoom, rule)
    if gray:  # luminance only, to check that the inks separate in value
        for row in sheet.rows:
            for k in range(0, len(row), 4):
                v = int(round(.2126 * row[k] + .7152 * row[k + 1] + .0722 * row[k + 2]))
                row[k] = row[k + 1] = row[k + 2] = v
    raster.write_png(str(output), sheet.rows)
    order = ", ".join(p.name for p in paths)
    print(f"Wrote {output} (Python rasterizer). Left to right, top to bottom: {order}. "
          "Each column: poster size, then 32 px actual size and magnified x6.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
