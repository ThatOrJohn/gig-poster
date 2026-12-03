# Changelog

## 0.3.0: Austin direction and the city kit

The art moved from "correct" to the Austin gig-poster tradition, and the skill grew a kit layer so pieces fit together across a whole game.

- **Five inks as a value ladder.** Added gold (`#F2B33D`) and deepened teal (`#2C6B66`, was `#45968D`), so paper, gold, coral, teal and key each step clearly darker. The old teal matched coral in value (1.05:1) and the art read as one gray.
- **New rules:** every subject carries its own light; coral marks the focus rather than exactly one group; print character (off-register, overprint, halftone, grain) is allowed at poster scale only.
- **`references/art-direction.md`:** composition, Austin motifs, lettering and print character, with a worked poster and a list of the ways art lands at "ok".
- **City kit (`scripts/kit.py`, `references/kit.md`):** an `art-spec.json` locks projection, tile size and floor height; buildings (flat, stepped, dome, spire, sign), auto-connecting road tiles, parks, water and bridges; whole layouts rendered isometric, top-down or as a side-view skyline, from any of four sides, with an optional sunburst backdrop for title screens. Pieces carry `data-anchor` for engine placement.
- **`examples/downtown/`:** one layout of Congress Avenue rendered every way, plus a Three.js scene from the same file with two-tone shading (`toneByNormal`), lit-window textures and a bat stream on the Dusk button.
- **Lettering (`scripts/letter.py`):** condensed display type as SVG paths from bundled Anton outlines (SIL OFL), straight, fitted or arched.
- **Print effects (`scripts/poster.py`):** sunburst, striped sun, halftone, swarm, misregistration and grain, and the SUNDOWN reference poster built from them.
- **New references:** bat on a moon, fox before the sun, the SUNDOWN poster; the taco truck now carries a sun. The swift and pennant are marked as scene cutouts.
- **Checker:** five inks; renders sprites to warn when there's no light shape or one ink takes over; understands `data-gp-kind` (sprite, cutout, map, building, tile, lettering, poster).
- **Proofs:** `render_proof.py --gray` for a value check; the rasterizer now supports convex clip paths and skips filtered shapes instead of painting them raw.
- **Evals:** a fourth case, an isometric downtown tile set judged on whether the pieces fit one grid; ink graders updated to the five inks.

## 0.2.0

- Added `evals/gallery.py` (`npm run gallery`): builds an HTML gallery from kept eval transcripts (images the agent viewed, plus SVGs replayed from its writes) or from any folder of SVGs. `npm run eval` now keeps transcripts and skips publishing.
- Added `scripts/raster.py`, a standard-library SVG rasterizer. `render_proof.py` falls back to it automatically when Chrome can't start, which is the case in the `claude plugin eval` sandbox, where agents had been writing their own rasterizers mid-task. It matches Chrome to within 0.5% RMSE on the bundled art.
- Rewrote the eval suite after the first run. Prompts no longer name the skill, cases save named files, most graders are free file checks, a judge looks at each run's own 32 px preview, and process checks are indicators instead of scores. Fixed the `--allow-tools` syntax in the README and added `npm run eval` and `npm run eval:smoke`.
- SKILL.md: export frame files by default unless the host inlines SVG, save files under the names the person gives, and say which checks were skipped when a script can't run.
- `render_proof.py`: run Chrome with a throwaway profile so it works in sandboxes, and fail clearly when it can't render.
- Rewrote SKILL.md as a staged workflow: brief, inks, silhouette, animation, scene, checks, deliverables.
- Added `references/animation.md` (hinge pivots, state classes, reduced motion, frame files) and `references/three-scene.md`.
- Added `scripts/check_svg.py` (house-style lint) and `scripts/render_proof.py` (poster, 32 px, and magnified 32 px proof sheet).
- Added the taco truck worked example: an event-driven sprite with an order-arrives animation.
- Added eval cases under `evals/`.
- Added npm `check` and `proof` scripts, CONTRIBUTING.md, and this changelog.

## 0.1.0

- First version: SKILL.md, the marquee, swift and pennant references, SVG proofs, and the Three.js street corner.
