#!/usr/bin/env python3
"""Build a browsable gallery of gig-poster art.

Two modes:

  From eval runs kept with --keep-temp:
      python3 evals/gallery.py                      # newest run in evals/results/
      python3 evals/gallery.py evals/results/<timestamp>

  From a folder of SVGs you made yourself:
      python3 evals/gallery.py ~/gig-poster-play

Writes evals/gallery/<name>/index.html (open it in a browser) plus the images.

For eval runs, the agent's working folder is deleted after each run, even with
--keep-temp. The gallery recovers what it can from the kept transcripts:

  * viewed  - every image the agent opened, such as its own 32 px proof. These
              are exact. Agents using the skill almost always have some;
              baseline agents often have none.
  * rebuilt - the agent's SVG files, replayed from its Write and Edit calls and
              from `cat > file.svg <<EOF` commands, then rendered with
              scripts/raster.py. Changes made in other ways (sed, scripts) are
              missed, so a rebuilt file can lag behind what the agent delivered.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import raster  # noqa: E402

PAPER = (0xF5, 0xE8, 0xC8)
HEREDOC = re.compile(r"cat\s*>\s*(['\"]?)([^\s'\"<>|;&]+\.svg)\1\s*<<-?\s*(['\"]?)(\w+)\3\n(.*?)\n\4(?:\n|$)", re.S)


# ---------------------------------------------------------------- transcripts
def transcript_for(trace_path: str) -> Path | None:
    """The full session log has the image data; the trace file is the fallback."""
    root = Path(trace_path).parent.parent  # .../e-XXXX
    sessions = sorted((root / "config" / "projects").glob("*/*.jsonl"), key=lambda p: p.stat().st_size, reverse=True)
    if sessions:
        return sessions[0]
    return Path(trace_path) if Path(trace_path).exists() else None


def blocks(path: Path):
    for line in path.read_text(errors="replace").splitlines():
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        content = (msg.get("message") or {}).get("content")
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict):
                    yield block


def harvest(path: Path, out: Path) -> tuple[list[Path], list[Path]]:
    """Save viewed images and rebuilt SVG renders from one transcript."""
    out.mkdir(parents=True, exist_ok=True)
    reads: dict[str, str] = {}
    svgs: dict[str, str] = {}
    viewed: list[Path] = []
    seen: set[str] = set()
    for b in blocks(path):
        if b.get("type") == "tool_use":
            name, inp = b.get("name"), b.get("input") or {}
            if name == "Read":
                reads[b.get("id")] = Path(inp.get("file_path", "image")).stem
            elif name == "Write" and str(inp.get("file_path", "")).endswith(".svg"):
                svgs[Path(inp["file_path"]).name] = inp.get("content", "")
            elif name == "Edit" and str(inp.get("file_path", "")).endswith(".svg"):
                key = Path(inp["file_path"]).name
                if key in svgs and inp.get("old_string"):
                    count = -1 if inp.get("replace_all") else 1
                    svgs[key] = svgs[key].replace(inp["old_string"], inp.get("new_string", ""), count)
            elif name == "Bash":
                for _, fname, quote, _, body in HEREDOC.findall(inp.get("command", "")):
                    if quote or "$" not in body:  # an unquoted heredoc with $vars can't be replayed
                        svgs[Path(fname).name] = body
        elif b.get("type") == "tool_result" and isinstance(b.get("content"), list):
            for item in b["content"]:
                if item.get("type") != "image":
                    continue
                data = base64.b64decode(item.get("source", {}).get("data", ""))
                digest = hashlib.sha1(data).hexdigest()
                if not data or digest in seen:
                    continue
                seen.add(digest)
                ext = "jpg" if "jpeg" in item["source"].get("media_type", "") else "png"
                target = out / f"viewed-{len(viewed) + 1:02d}-{reads.get(b.get('tool_use_id'), 'image')}.{ext}"
                target.write_bytes(data)
                viewed.append(target)
    rebuilt = []
    for name, text in svgs.items():
        if "<svg" not in text:
            continue
        src = out / f"rebuilt-{name}"
        src.write_text(text)
        rebuilt.append(src)
    return viewed, rebuilt


# ---------------------------------------------------------------- rendering
def render_tiles(svg: Path) -> tuple[str, str]:
    """Write poster and 32 px PNGs next to the SVG; return their names."""
    big, small = svg.with_suffix(".288.png"), svg.with_suffix(".32.png")
    raster.write_png(str(big), raster.render(str(svg), 288, background=PAPER))
    raster.write_png(str(small), raster.render(str(svg), 32, background=PAPER))
    return big.name, small.name


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>
body{{margin:0 auto;max-width:80rem;padding:2rem;background:#F5E8C8;color:#172840;font:15px system-ui,sans-serif}}
h1{{font:700 2.4rem Georgia,serif;letter-spacing:-.03em}}h2{{font:700 1.5rem Georgia,serif;border-top:4px solid;padding-top:.6rem;margin-top:2.5rem}}
h3{{margin:1.5rem 0 .5rem}}.grid{{display:flex;flex-wrap:wrap;gap:1.25rem;align-items:flex-end}}
figure{{margin:0}}figcaption{{font-size:.8rem;margin-top:.3rem;max-width:300px;word-break:break-all}}
img.view{{max-width:520px;max-height:360px;outline:1px solid #17284022;background:#fff}}
img.px32{{width:32px;height:32px}}img.px32z{{width:128px;height:128px;image-rendering:pixelated;outline:1px solid #17284022}}
.note{{max-width:52rem}}.empty{{opacity:.6;font-style:italic}}
</style></head><body><h1>{title}</h1><p class="note">{note}</p>{body}</body></html>"""


def svg_figures(svgs: list[Path], base: Path) -> str:
    parts = []
    for svg in svgs:
        try:
            big, small = render_tiles(svg)
        except Exception as exc:  # a broken file shouldn't stop the gallery
            parts.append(f'<figure class="empty">{html.escape(svg.name)}: could not render ({html.escape(str(exc)[:80])})</figure>')
            continue
        rel = svg.parent.relative_to(base).as_posix()
        parts.append(f'<figure><img src="{rel}/{big}" width="288" height="288" alt=""><br>'
                     f'<img class="px32" src="{rel}/{small}" alt=""> <img class="px32z" src="{rel}/{small}" alt="">'
                     f'<figcaption>{html.escape(svg.name.replace("rebuilt-", ""))} · poster, 32 px, 32 px ×4</figcaption></figure>')
    return "".join(parts)


def from_run(run_dir: Path) -> Path:
    data = json.loads((run_dir / "aggregate-result.json").read_text())
    out = REPO / "evals" / "gallery" / run_dir.name
    body, missing = [], 0
    for case in data["cases"]:
        body.append(f"<h2>{html.escape(case['name'])}</h2>")
        for arm, runs in case["arms"].items():
            for n, run in enumerate(runs, 1):
                label = f"{arm} skill, run {n} — score {run.get('score', 0):.2f}"
                transcript = transcript_for(run.get("tracePath") or "")
                if not transcript:
                    missing += 1
                    body.append(f"<h3>{label}</h3><p class='empty'>Transcript not found (run without --keep-temp, or /private/tmp was cleared).</p>")
                    continue
                folder = out / case["name"] / f"{arm}-run{n}"
                viewed, rebuilt = harvest(transcript, folder)
                body.append(f"<h3>{label}</h3>")
                if viewed:
                    body.append("<p>Viewed by the agent:</p><div class='grid'>" + "".join(
                        f'<figure><img class="view" src="{p.relative_to(out).as_posix()}" alt=""><figcaption>{html.escape(p.name)}</figcaption></figure>'
                        for p in viewed) + "</div>")
                if rebuilt:
                    body.append("<p>Rebuilt from the transcript:</p><div class='grid'>" + svg_figures(rebuilt, out) + "</div>")
                if not viewed and not rebuilt:
                    body.append("<p class='empty'>No images or SVG files could be recovered from this run.</p>")
    note = ("<b>Viewed</b> images are exactly what the agent looked at. <b>Rebuilt</b> art is replayed from the agent's file writes and "
            "rendered here, so edits made with sed or scripts may be missing.")
    if missing:
        note += f" {missing} run(s) had no transcript; re-run with <code>--keep-temp</code>."
    (out / "index.html").write_text(PAGE.format(title=f"Eval gallery · {run_dir.name}", note=note, body="".join(body)))
    return out / "index.html"


def from_folder(folder: Path) -> Path:
    out = REPO / "evals" / "gallery" / (folder.resolve().name or "art")
    out.mkdir(parents=True, exist_ok=True)
    svgs = sorted(p for p in folder.rglob("*.svg") if "gallery" not in p.parts and "node_modules" not in p.parts)
    copies = []
    for svg in svgs:
        dest = out / svg.relative_to(folder).parent
        dest.mkdir(parents=True, exist_ok=True)
        copy = dest / svg.name
        copy.write_bytes(svg.read_bytes())
        copies.append(copy)
    body = ("<div class='grid'>" + svg_figures(copies, out) + "</div>") if copies else "<p class='empty'>No .svg files found.</p>"
    (out / "index.html").write_text(PAGE.format(title=f"Gallery · {folder.name}", note=f"{len(copies)} SVG file(s) from {html.escape(str(folder))}.", body=body))
    return out / "index.html"


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if argv:
        target = Path(argv[0]).expanduser()
    else:
        runs = sorted((REPO / "evals" / "results").glob("*/aggregate-result.json"))
        if not runs:
            print("No eval results found. Pass a results folder or a folder of SVGs.", file=sys.stderr)
            return 1
        target = runs[-1].parent
    if not target.is_dir():
        print(f"Not a folder: {target}", file=sys.stderr)
        return 1
    page = from_run(target) if (target / "aggregate-result.json").exists() else from_folder(target)
    print(f"Gallery: {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
