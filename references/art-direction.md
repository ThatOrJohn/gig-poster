# Art direction: the Austin gig poster

Read this before a poster, a title screen, or any piece that feels merely correct. The target is art that would hang comfortably beside the screen-printed posters at a big Austin music festival. Correct is the floor; the goal is a piece someone would want on their wall.

## Contents

1. What the tradition looks like
2. Composition
3. Motifs, and what to leave alone
4. Lettering
5. Print character
6. A worked example: SUNDOWN
7. Common ways to land at "ok"

## 1. What the tradition looks like

Austin's gig-poster scene runs from the hand-drawn psychedelic western posters of the 1970s through today's screen printers. The shared grammar:

- **Cream stock showing through.** Paper is the biggest color on the page. Inks sit on it rather than covering it.
- **A few spot colors**, often warm (gold, coral, red) against one deep blue or black, overprinting where they meet.
- **A big light source**: a sun on the horizon, a moon, a spotlight, often with radiating rays.
- **Flat shapes with confident edges**, not outlines, and no gradients except printed ones (halftone dots).
- **Hand-made lettering**: tall, condensed, heavy, often arched or stacked, part of the picture rather than laid on top.
- **A sense of place and occasion**: this town, this night, this show.

## 2. Composition

- **One moment.** Decide the single thing happening and compose around it. In SUNDOWN it's the bats leaving the bridge; everything else (sun, hills, bridge) frames that stream.
- **Big, medium, small.** One dominant shape (usually the light source), a few medium ones, many small ones. Evenly sized shapes look like clip art.
- **Scale with depth.** Things get bigger as they come toward the viewer: the bats are specks at the bridge and wing-sized at the top of the poster.
- **A strong diagonal.** The eye should travel. A stream, a road, a ray or a leaning tower gives it a path. Centered, upright, symmetric subjects sit still.
- **Crop with confidence.** Let rays, hills and the swarm run off the edge. A frame that contains everything looks timid.
- **Quiet areas.** Leave large areas of plain paper or flat ink. They make the busy part read.
- **For sprites:** the same ideas at small scale. A banking bat beats a spread-eagle bat; a fox turning its head beats a fox facing forward. One asymmetric gesture is enough.

## 3. Motifs, and what to leave alone

Use these as subjects, the way a poster would:

- The sun sitting on the horizon, sunbursts, a moon.
- The bats that stream out from under the Congress Avenue bridge at dusk.
- Hills, live oaks, the river, limestone, dry gold grass.
- The Capitol dome and Congress Avenue, generic downtown towers, bridges.
- Grackles, longhorn cattle, armadillos.
- Neon signs, marquees, food trucks, guitars, amps, a crowd on a lawn.

Leave alone: festival names, logos and wordmarks; venue, brand and team marks (including any university's longhorn logo); real bands and artists; and any specific existing poster. Real public landmarks like the Capitol are fine to draw as generic shapes.

## 4. Lettering

`scripts/letter.py` sets the bundled condensed display face as SVG paths, so it looks the same everywhere and survives rasterizing.

```sh
python3 scripts/letter.py "SUNDOWN" --fit 320 -o title.svg                    # fill a width
python3 scripts/letter.py "LIVE ON CONGRESS" --size 26 --arc 220 --fill coral -o arch.svg
```

From Python, `from letter import letter` returns the paths to drop into a poster.

- One big word carries the poster. Supporting lines are much smaller and widely tracked.
- Put the title in its own band of paper or ink rather than over the busiest part of the picture.
- Arch a line over a sun or a dome; it's the classic gig-poster headline.
- Lettering never goes on anything that must read at 32 px; it turns to noise.

## 5. Print character

These make art look pulled from a screen rather than exported from software. `scripts/poster.py` has each one.

- **Off-register.** Shift the color layers a pixel or two from the key layer (`misregister()`), leaving slivers of paper and overlap.
- **Overprint.** Let a translucent layer darken what it crosses, like far hills over the sun.
- **Halftone.** Replace a gradient with dot rows that shrink with distance (`halftone()`): a reflection, a glow, a sky.
- **Grain.** A light paper-grain overlay (`grain()`; Chrome draws it, the Python rasterizer skips it).

Use them at poster scale only. A sprite with grain and misregistration falls apart at 32 px.

## 6. A worked example: SUNDOWN

`assets/sundown-poster.svg` is built by `python3 scripts/poster.py sundown`. Read `sundown()` in `scripts/poster.py` to see the parts assembled:

- The light source dominates: a striped coral sun with gold rays fills the middle.
- One moment: about a hundred bats rise from the bridge, cross the face of the sun and fan out toward the viewer, growing as they come.
- Place: hills, the Capitol dome on the horizon, lamp posts on the bridge, the river.
- Value: the key-ink bats cross the coral sun, the strongest contrast in the piece exactly where the eye should go.
- Print: color layers off register, a halftone reflection, grain, and lettering as paths in a paper header band.

## 7. Common ways to land at "ok"

These are the failures that made the first version of this skill produce correct but forgettable art:

- **Mid-tones everywhere.** Teal and coral at the same value read as one gray. Use the ladder: a gold or paper light shape behind a dark subject.
- **Icon-on-blank.** A centered subject floating on nothing. Give it a light shape, a ground, or a crop.
- **Boxes.** Hand-placed coordinates drift toward rectangles. Use curves for organic subjects, and vary the masses.
- **Even everything.** Same size, same spacing, same weight. Pick a dominant shape.
- **Polish without a moment.** If you can't say what's happening in one sentence, the piece doesn't know either.
