# City kit: buildings, tiles and layouts that fit together

Read this when pieces must sit on one map: a city builder, a downtown level, a board, a minimap. `scripts/kit.py` generates them all from one art spec, so pieces made weeks apart still line up.

## Contents

1. The art spec
2. Projections and views
3. Layout files
4. Commands
5. Placing pieces in an engine
6. Hand-drawing a landmark that matches
7. Extending the kit

## 1. The art spec

Write it once per game, in the game's folder. Every kit command reads `art-spec.json` from the working folder (or `--spec path`).

```json
{
  "projection": "iso",
  "tile": 64,
  "floor": 0.2,
  "light": "upper-left"
}
```

- `projection`: `iso` (2:1 isometric), `top` (plan view, height shown as shadows to the lower right) or `side` (elevation, for skylines and side-scrollers).
- `tile`: pixels per ground tile at 1×. In `iso` it's the diamond's width; in `top` the square's side; in `side` one column's width.
- `floor`: one storey's height as a fraction of `tile`.
- `light` is fixed at upper left; the kit always puts key ink on the lower-right faces.

Changing the projection later is fine: the same layout renders in any of them. Changing `tile` or `floor` means regenerating every piece, so settle those before you make many.

## 2. Projections and views

| | iso | top | side |
|---|---|---|---|
| Good for | city builders, tactics, cozy sims | strategy, minimaps, board games | platformers, runners, skyline title screens |
| Height shown by | walls and roofs | shadows to the lower right | building height |
| Ground tiles | yes | yes | a street strip |

`--view south|west|north|east` turns the map before drawing, so you can pick the side you look from. The default looks from the south (row 0 at the back). In the downtown example, `--view north` puts the Capitol in front of the towers.

## 3. Layout files

```json
{
  "name": "Downtown",
  "ground": [
    "PPP###PPP",
    "RRRRRRRRR",
    "####R####",
    "WWWWBWWWW"
  ],
  "buildings": [
    {"at": [3, 0], "size": [3, 1], "floors": 5, "roof": "dome", "face": "coral", "lights": 0.35, "seed": 1}
  ]
}
```

- Ground characters: `R` road, `.` plaza or sidewalk, `P` park, `W` water, `B` bridge (road over water), `#` lot (the ground under a building). Rows run north to south, columns west to east.
- Roads connect to neighboring `R` and `B` cells automatically, so corners, T-junctions and crossings come out right.
- Buildings: `at` is the north-west cell, `size` is `[columns, rows]`, `roof` is `flat`, `stepped`, `dome`, `spire` or `sign`, and `face` is the ink of the lit walls: `teal`, `coral`, `paper` or `gold`. `lights` is the fraction of lit windows, and `seed` fixes which ones.
- Footprints must not overlap. Draw order is worked out from the footprints, so taller buildings never paint over nearer ones.

`examples/downtown/downtown.json` is a complete layout: Congress Avenue from the Capitol to the bridge.

## 4. Commands

```sh
python3 scripts/kit.py spec --projection iso --tile 64 -o art-spec.json
python3 scripts/kit.py building --size 2x2 --floors 14 --roof stepped --face teal --lights .5 --seed 3 -o tower.svg
python3 scripts/kit.py tile --kind road --connect NS -o road-ns.svg
python3 scripts/kit.py tile --kind park -o park.svg
python3 scripts/kit.py layout downtown.json -o map.svg
python3 scripts/kit.py layout downtown.json --projection side --backdrop -o skyline.svg
```

`--backdrop` adds the sun and rays behind the map: for title screens and posters, not gameplay. Run `scripts/check_svg.py` on the output and proof it like any other art.

## 5. Placing pieces in an engine

Each building and tile file has `data-anchor="x y"` on its root: the pixel, in the SVG's own coordinates, that sits on the grid point.

- iso: the footprint's front (bottom) corner.
- top: the footprint's lower-left corner.
- side: the ground point at the building's left edge.

In an engine, set the sprite's origin to that point and place it at the grid position's screen coordinates (iso: `x = (col - row) * tile / 2`, `y = (col + row) * tile / 4`). Draw sprites in order of `col + row + size`, smallest first, or let the engine sort by the anchor's y.

For a static map, render the whole layout instead and skip placement.

## 6. Hand-drawing a landmark that matches

When a subject needs more character than the kit's roofs (a particular tower, a bandshell, a food-truck court), draw it by hand to the spec:

1. Generate a kit building with the same footprint and roughly the same height, and use it as a template: it gives you the exact projection, wall angles and anchor.
2. Keep the face rules: lit walls in the subject's ink, the lower-right wall in key, roofs in paper with a key rim.
3. Keep `data-anchor` and `data-gp-kind="building"` on the root so it places like the generated pieces.
4. Proof it inside the layout: render the map with the template, then swap your drawing in.

## 7. Extending the kit

New roof types and ground kinds go in `scripts/kit.py`: add a branch to `iso_building`, `top_building` and `side_building` (or to `tile_svg`), keep to the five inks and the light direction, and add an example to the downtown layout so the proof page shows it. Mirror any new roof in `examples/downtown/scene.js` so 2D and 3D stay in step.
