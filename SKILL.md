---
name: gig-poster
description: Draw original game and city art in an Austin screen-printed gig-poster style, the look of the posters at a big Austin music festival, in five flat inks. Covers SVG sprites and icons that read at 32 px, sprites that change state on app events, matching city kits (buildings, road tiles and whole downtown layouts in isometric, top-down or side view), title-screen posters with lettering and print texture, and orthographic Three.js scenes built from the same layouts. Use this whenever someone asks for gig-poster, screen-print, flat-ink or limited-palette art; game sprites, tiles or maps that must fit together; downtown or city-block layouts; title screens or posters; or 2D and 3D art that should share one direction, even if they don't name the style.
---

# Gig Poster

This skill makes art that would hang comfortably beside the posters at an Austin music festival: cream stock with lots of bare paper, a big sun or moon, sunburst rays, a few flat inks, chunky condensed lettering, and one moment worth looking at. The same rules cover every deliverable, from a 32 px icon to a whole downtown.

Draw in the spirit of that tradition, never its property. Don't use any festival's name, logo or wordmark, any venue's or company's mark, or any artist's actual poster.

## 1. Write the brief

Answer in a sentence each. Every later choice tests against them.

- **What must the viewer recognize?** The subject and the one contour that names it in silhouette: a bat's scalloped wing, the Capitol's dome, a taco truck's roof sign.
- **What will it be?** Pick the mode below. A game in planning usually needs several: a kit for the map, sprites for things that move, a poster for the title screen.
- **What event must they see, if any?** The trigger, the states, and the part that moves: "order arrives: hatch closed → open".

If the request leaves these open, choose sensible answers and say which you chose rather than stopping to ask.

| Mode | Use it for | Start from |
|---|---|---|
| **Sprite** | A standalone subject or icon, 96-unit square, legible at 32 px | `assets/bat.svg`, `assets/fox.svg` |
| **Stateful sprite** | A sprite whose parts move on an event | `examples/taco-truck/` and [references/animation.md](references/animation.md) |
| **Cutout** | A sprite placed into a scene that supplies its light (birds over a city, a flag on a roof) | `assets/swift.svg`, `assets/pennant.svg` |
| **Kit** | Buildings, ground tiles and layouts that must fit on one grid | `scripts/kit.py` and [references/kit.md](references/kit.md) |
| **Poster** | Title screens, splash art, promo, a lettered piece | `scripts/poster.py`, `assets/sundown-poster.svg` |
| **3D scene** | Depth, a camera, a city you move through | `examples/downtown/scene.js` and [references/three-scene.md](references/three-scene.md) |

## 2. Use the five inks as a value ladder

| Ink | Hex | Value | Role |
|---|---|---|---|
| Paper | `#F5E8C8` | lightest | The stock. Big areas of it, plus every highlight. Paper is the absence of ink. |
| Gold | `#F2B33D` | light | Sun, moon, sunbursts, lit windows, dry grass. The light a subject carries. |
| Coral | `#E9624C` | middle | The focal accent and the warm subject: the sun disk, a sign, an orange fox. |
| Teal | `#2C6B66` | dark | Hills, water, roads, the lit walls of cool buildings. |
| Key | `#172840` | darkest | Shadows, the shaded walls, silhouettes, night, lettering. |

The inks are chosen so each step is clearly darker than the last. A screen print gets its punch from that light/dark pattern, not from hue, so the rules below are about value:

- **Every subject carries its own light.** Put a dark subject in front of its own gold sun, moon or big paper shape. The checker warns when a sprite has almost no light area. Cutouts are exempt, because the scene behind them is the light.
- **Paper vanishes against paper.** A paper roof, wall or tail tip on a paper background drops out of the outline. Give it a key rim or put it against a darker ink.
- **Light comes from the upper left.** The lower-right faces and undersides take key, the lit faces take the subject's color, and tops take paper. The kit enforces this.
- **Coral is the focus.** Use it where the eye should land: the sun, the sign, the thing that moves on the event. It can also describe (a fox is orange), but if coral covers everything, nothing is the focus.
- **States differ in shape, not only color.** An open hatch reveals a window and moves the flap, so the change still reads in grayscale.

If the host project already has a palette, map these five roles onto it and keep the ladder.

## 3. Art direction

Read [references/art-direction.md](references/art-direction.md) before your first poster or title screen, and whenever the art feels merely correct. In short:

- **One moment.** Every piece has one thing happening: bats pouring off a bridge, a hatch popping open, the sun going down behind the Capitol. Compose around it and let everything else support it.
- **Composition with intent.** Scale changes with distance, a strong diagonal runs through the picture, and big shapes get cropped by the frame. Leave large quiet areas of paper. Avoid centering everything upright and evenly spaced.
- **Austin motifs** carry the place: the sun on the horizon, the bats under the Congress Avenue bridge, hills, the river, the Capitol dome, live oaks, grackles, longhorn cattle, neon signs, live music. Use them as subjects, not as decoration on everything.
- **Lettering is drawn, not typed.** Use `scripts/letter.py` for condensed display type as paths, straight or arched. Keep lettering off anything that must read at 32 px.
- **Print character belongs at poster scale.** Slightly off-register color layers, halftone dots, overprinted hills and paper grain make it look pulled, not rendered. `scripts/poster.py` has all of them. Sprites and kit pieces stay clean so they hold up small.

## 4. Build sprites

- **Canvas:** `viewBox="0 0 96 96"`, transparent, with a few units of air around the contour.
- **Masses:** block the subject in three to five filled shapes. Contours come from where inks meet, never from strokes. Use curves where the subject is organic; hand-placed straight lines drift toward boxes.
- **One identifier:** add one detail that names the subject in silhouette, and check that it doesn't read as something else. In the worked example, an upright taco on two posts read as a bowl on a stem until it was flattened and tilted.
- **The 32 px budget:** one pixel is 3 units at 32 px, so keep essential gaps (wheel to arch, wing to body) about 6 units wide. Interior detail that would close those gaps goes.
- **Groups:** split the art at its hinges, name each group for its part (`id="hatch"`), and leave moving groups untransformed in the resting file. A patch of poster-only detail goes in a group named `halftone` so hosts can hide it small.
- **Kind:** mark a scene cutout with `data-gp-kind="cutout"` on the root so the checker skips the light-shape rule.

## 5. Lock the world before making pieces that fit together

Anything that will sit on one map (buildings, roads, parks, landmarks) must share a projection, a tile size, a floor height and a light direction, or the pieces won't line up. Before the first piece, write the spec into the game project:

```sh
python3 scripts/kit.py spec --projection iso --tile 64 -o art-spec.json   # or top, or side
```

Then generate pieces with the kit, which reads `art-spec.json` from the working folder:

```sh
python3 scripts/kit.py building --size 2x1 --floors 9 --roof stepped --face teal -o tower.svg
python3 scripts/kit.py tile --kind road --connect NES -o road-nes.svg
python3 scripts/kit.py layout downtown.json --view north -o map.svg          # a whole map
python3 scripts/kit.py layout downtown.json --view north --backdrop -o title.svg
```

A layout file describes the ground as rows of characters and lists the buildings; roads join up by themselves. The same layout renders isometric, top-down or as a side-view skyline, from any of four sides, and `examples/downtown/scene.js` builds it in 3D. So a concept can change projection late without redrawing anything. [references/kit.md](references/kit.md) covers the layout format, anchors for placing pieces in an engine, and how to hand-draw a landmark that matches the kit.

## 6. Animate a state change

Every event gets three beats: a **held pose**, one **decisive change** (a hinge swing, a pop, a dip), and a **settled pose** the app can leave on screen. Bind motion to the host's state, not a timer, and with `prefers-reduced-motion: reduce` show the settled state at once. Read [references/animation.md](references/animation.md) before writing motion code.

## 7. Check the result

Don't hand anything over until it passes these checks. Taste alone misses problems at 32 px.

1. **Lint:** `python3 scripts/check_svg.py <files>` checks the canvas, the five inks, banned elements and group names. For sprites it also renders the art and warns when there's no light shape or one ink takes over. Fix every error and read every warning.
2. **Proof:** `python3 scripts/render_proof.py <files> --references -o proof.png` shows each file at poster size, at 32 px and magnified at 32 px, beside the bundled references. Add `--gray` for a grayscale sheet: if the subject disappears in gray, the values are too close.
3. **Look at it, then ask:**
   - Can you tell what it is, which way it faces and which state it's in at 32 px?
   - What is the one moment, and does the composition point at it?
   - Does it carry its own light?
   - Would it hang beside the reference poster without looking like clip art?
   If the honest answer to the last one is no, push the composition, not the detail.
4. **Motion:** play the event with and without reduced motion.

The scripts need only Python 3 and work in sandboxes. The proof uses headless Chrome when it can start, and otherwise falls back by itself to `scripts/raster.py`, which matches Chrome for everything but filters. Don't write your own renderer. For a single file at one size: `python3 scripts/raster.py art.svg out.png 32`.

If you can't run a check here, still deliver the art, but say plainly which checks you skipped.

## 8. Deliver

Save files where the person asked, under the names they gave, and give them:

- **The editable SVG** in its resting state, with named groups.
- **One frame file per other state** (`<subject>-<state>.svg`) unless you know the host inlines SVG in a web page. Game engines, canvases, `<img>` tags and Three.js textures all need frames.
- **For kit work:** the `art-spec.json`, the layout file and the generated pieces, with each piece's `data-anchor` explained if they'll be placed in an engine.
- **The minimum host code** for any state change: a frame swap the app calls, or scoped CSS plus one function for inline SVG. No framework.
- **The proof PNG**, mentioning anything that's weaker at one size than the other.
