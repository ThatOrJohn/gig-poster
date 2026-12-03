# Gig Poster

An agent skill for drawing original game art in the spirit of Austin's screen-printed gig posters: cream paper, five flat inks, a big sun, condensed lettering, and one moment worth looking at. It works from a 32 px icon up to a whole downtown.

It teaches a coding agent to produce:

- **SVG sprites** that are hand-editable and legible at 32 px and at poster size
- **Event-driven sprites** whose parts move between states when your app fires an event, with reduced-motion support and frame files for image or texture hosts
- **City kits**: buildings, road tiles and whole layouts that fit one grid, rendered isometric, top-down or as a side-view skyline from any of four sides
- **Posters and title screens** with lettering as paths and real print character: off-register layers, halftone, grain
- **Orthographic Three.js scenes**, including a downtown built from the same layout file as the 2D maps

![A poster, a title screen and maps from one layout, and sprites at poster size and 32 px](docs/proof.png)

## Install

The skill is the folder itself. [SKILL.md](SKILL.md) holds the instructions, and it loads the files in `references/`, `assets/`, `examples/` and `scripts/` by relative path, so keep them together.

**Claude Code.** Clone into your personal skills folder, or into `.claude/skills/` inside a project to share it with that project's collaborators:

```sh
git clone <repo-url> ~/.claude/skills/gig-poster
```

**Claude apps.** Zip the folder and upload it as a custom skill from Claude's settings.

**Other agents.** Any agent that can read files can use it. Point it at `SKILL.md`.

Then ask for art. For example:

> Use gig-poster to draw a ramen vending machine whose ticket slot spits out a ticket when the player pays. Show it at 32 px and poster size.

> I'm prototyping an isometric game set in downtown Austin. Lay out six blocks around Congress Avenue with a park and the river, and give me a title screen from the same map.

## What the agent delivers

For a sprite:

- an editable SVG on a 96-unit square, with groups named for their parts
- one frame SVG per extra state, for hosts that embed the sprite as an image or texture
- the minimum host code to trigger the state change (a function and scoped CSS, with no framework)
- a proof PNG showing the art at poster size, at 32 px, and magnified at 32 px, beside the bundled references

[examples/taco-truck/](examples/taco-truck/) is a complete example: a truck whose serving hatch pops open when an order arrives.

For a city or map: an `art-spec.json` that locks the projection, tile size and floor height, a layout file, and the generated pieces, each marked with the anchor point an engine places it by. [examples/downtown/](examples/downtown/) renders one layout of Congress Avenue every way the kit can, plus a Three.js version where the bats leave the bridge at dusk.

## The five inks

| Ink | Hex | Role |
|---|---|---|
| Paper | `#F5E8C8` | the stock: big areas of it, and every highlight |
| Gold | `#F2B33D` | sun, moon, rays, lit windows: the light a subject carries |
| Coral | `#E9624C` | the focus: the sun disk, a sign, the part that moves |
| Teal | `#2C6B66` | hills, water, roads, cool walls |
| Key | `#172840` | shadows, shaded walls, silhouettes, lettering |

Each ink is clearly darker than the one above it, so the art holds together in grayscale and at 32 px.

## Tools in this repo

Every script needs only Python 3, so the skill works in any agent sandbox.

```sh
python3 scripts/check_svg.py art.svg                         # lint: canvas, inks, groups; light-shape and value warnings
python3 scripts/render_proof.py art.svg --references -o proof.png   # proof sheet; add --gray to check values
python3 scripts/raster.py art.svg art-32.png 32              # one file at one size, no browser needed
python3 scripts/kit.py layout downtown.json --view north -o map.svg  # city kit (also: spec, building, tile)
python3 scripts/letter.py "SUNDOWN" --fit 320 -o title.svg   # lettering as paths, straight or arched
python3 scripts/poster.py sundown -o poster.svg              # print effects library and the reference poster
```

`npm run check` lints every bundled SVG, `npm run proof` renders a proof of the bundled set, and `npm run kit` regenerates the downtown maps.

## Preview the bundled art

Open `index.html` directly to see the proofs, the poster, the city kit and the taco truck example. The 3D scenes (the street corner and the downtown) need Three.js installed locally and a local server:

```sh
npm install        # once; installs three@0.182.0
npm run preview    # serves this folder at http://127.0.0.1:4173 (needs Python 3)
```

In the street corner, "Replay flight" sends the swift behind the cinema and back to the roof. In the downtown, "Dusk" sends the bats from the bridge across the sun. With reduced motion turned on, both scenes show the end state without animating.

## Repository layout

```
SKILL.md                  instructions the agent follows
references/
  art-direction.md        the Austin gig-poster look: composition, motifs, lettering, print character
  kit.md                  art spec, layout format, anchors, matching hand-drawn landmarks
  animation.md            hinge pivots, state classes, reduced motion, frame files
  three-scene.md          orthographic camera, two-tone shading, window textures, city from a layout
assets/                   reference art: bat, fox, marquee, swift, pennant, the SUNDOWN poster
  fonts/                  Anton glyph outlines and their open font license
examples/
  corner.js               Three.js street corner (used by index.html)
  taco-truck/             worked event-driven sprite with demo page
  downtown/               one layout as iso, top-down, side and 3D
scripts/                  check_svg, render_proof, raster, kit, letter, poster
evals/                    test prompts and graders (Claude Code plugin eval format)
index.html                print proofs and 3D preview
```

## Evaluating changes to the skill

`evals/` holds four realistic requests that don't name the skill: a stateful game sprite, a set of map-pin icons, a Three.js scene, and an isometric city tile set. Each case runs with and without the skill. Most graders are free, deterministic checks on the files the agent saves. A judge model then looks at the agent's own `preview.png` to decide whether the art reads at 32 px. Whether the skill was invoked, and whether it ran the lint, are reported as indicators and not scored.

The cases need to save files and run scripts, so grant those tools. The tool names are separated by spaces:

```sh
npm run eval:smoke    # one case, one run, no baseline, keeps the run's files for inspection (about $1)
npm run eval          # the full suite: 4 cases × 3 runs × 2 arms (roughly $15–25 and over an hour), keeps transcripts
npm run gallery       # build an image gallery from the newest run
```

These run `claude plugin eval . --allow-tools Write Edit Bash` with the options shown in `package.json`. Each run works in a temporary folder that is deleted afterward, so the SVGs and `preview.png` an agent made are gone unless you add `--keep-temp`; the smoke script does, and prints where the folder is. If the progress output says `not granted`, the cases ran without file or shell access, and their scores are meaningless.

To see the art, run `npm run gallery` after any eval run. It builds `evals/gallery/<run>/index.html` from the kept transcripts. Each run's working folder is deleted even with `--keep-temp`, so the gallery shows the images the agent opened (exact) and SVGs replayed from its file writes (best effort). Agents with the skill almost always look at their own proof; baseline agents often don't, so their runs may show little.

To try your own prompts, point the gallery at a folder of SVGs: `python3 evals/gallery.py ~/gig-poster-play`.

Read the scores with two caveats:

- **House-style graders favor the skill by design.** A baseline can't guess the five exact inks or the 96-unit canvas, so those graders measure whether the skill applies its house style, not whether the art is better.
- **The 32 px preview graders are the real quality signal**, and they're judged from a single image. Open the report and look at the previews yourself before trusting any number.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New reference art is especially welcome: a new construction pattern (a creature, a machine, a sign) teaches the agent more than another variation of an existing one.

## License

MIT. See [LICENSE](LICENSE). The code, instructions and artwork are all original. The bundled lettering outlines come from Anton, licensed under the SIL Open Font License; see `assets/fonts/Anton-OFL.txt`.

The art is made in the spirit of Austin's gig-poster tradition. It uses no festival, venue or brand names or marks, and the skill tells agents not to either.
