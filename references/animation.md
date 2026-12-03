# Animating gig-poster sprites

Read this before writing any motion for a sprite. Every pattern here is used in [examples/taco-truck/index.html](../examples/taco-truck/index.html).

## Contents

1. Choose how the sprite is embedded
2. Pivot at the hinge
3. The three beats in CSS
4. Trigger from host state
5. Reduced motion and accessibility
6. Several inline copies on one page
7. Frame files for images and textures

## 1. Choose how the sprite is embedded

| Host embeds the sprite as | Animate with |
|---|---|
| Inline `<svg>` in HTML | CSS transitions and keyframes on the named groups, toggled by a class on the root `<svg>` |
| `<img>`, CSS background or `<canvas>` | Swap between frame files (`truck.svg` → `truck-open.svg`). Images can't be animated from outside. |
| Three.js sprite texture | Load each frame as a texture and swap `sprite.material.map` on the event, or tween the sprite's position or scale for whole-body moves |

Inline SVG gives the best motion. Use frame files when the host can't inline.

## 2. Pivot at the hinge

Moving groups rotate or scale about a physical point: an axle, a hinge or a shoulder. In CSS, measure that point in the SVG's own 96-unit coordinates and use the view box as the reference frame:

```css
.taco-truck .hatch {
  transform-box: view-box;          /* origin is in viewBox units, not the group's bbox */
  transform-origin: 63px 38px;      /* the hatch's top hinge, in SVG units */
}
```

Without `transform-box: view-box`, CSS measures `transform-origin` against the group's bounding box. The pivot then shifts whenever the art is edited.

Useful moves:

- **Flap swinging toward the viewer** (hatch, lid, awning): `scale(1.12, -.5)` about the hinge flips the flap over and foreshortens it. Because the y scale passes through zero, the swing reads as a turn.
- **Wing beat**: two frames, open and swept back, each a rotation about the shoulder. Don't use a smooth loop.
- **Flag unfurl**: `scaleX` from 0 to 1 with the origin at the pole.
- **Vehicle arrival**: compress the body about its axles (`translateY(3px) scaleY(.97)`), rebound slightly, then settle. The wheels stay in the stationary group.

## 3. The three beats in CSS

```css
/* decisive change with a small overshoot, then the settled state stays applied */
.taco-truck .hatch { transition: transform .28s cubic-bezier(.25, 1.7, .5, 1) .14s; }
.taco-truck.open .hatch { transform: scale(1.12, -.5); }

/* one-shot body move, played once per event */
.taco-truck .chassis { transform-box: view-box; transform-origin: 48px 78px; }
.taco-truck.arriving .chassis { animation: taco-dip .52s ease-out; }
@keyframes taco-dip {
  0%   { transform: none; }
  30%  { transform: translateY(3px) scaleY(.97); }
  65%  { transform: translateY(-.8px); }
  100% { transform: none; }
}
```

- The **held pose** is the class-free state.
- The **decisive change** is a transition into the state class. Keep it under about 300 ms. An easing with a y value above 1 gives the overshoot.
- The **settled pose** is the state class left applied. Never rely on `animation-fill-mode` to hold a state.
- Stagger the beats so they read as cause and effect: the body dips first, then the hatch pops (the 140 ms delay above).

## 4. Trigger from host state

Keep the host API to one or two functions that take the `<svg>` element:

```js
function orderArrived(svg) {
  svg.classList.remove('arriving');
  void svg.getBoundingClientRect();        // force a reflow so the one-shot animation restarts
  svg.classList.add('arriving', 'open');
  svg.setAttribute('aria-label', 'Taco truck, hatch open: order up');
}
function closeHatch(svg) {
  svg.classList.remove('arriving', 'open');
  svg.setAttribute('aria-label', 'Taco truck, hatch closed');
}
```

Call these from the real event: a websocket message, a Supabase Realtime insert, a game-loop callback. Don't call them from a timer. Leave state persistence to the host. The sprite only shows the state it's given.

## 5. Reduced motion and accessibility

```css
@media (prefers-reduced-motion: reduce) {
  .taco-truck .hatch { transition: none; }
  .taco-truck.arriving .chassis { animation: none; }
}
```

Because the state lives in a class, reduced motion jumps straight to the settled pose with no extra code. In a canvas or Three.js host, check `matchMedia('(prefers-reduced-motion: reduce)').matches` and draw the final frame directly, as `examples/corner.js` does.

Give the root `<svg>` `role="img"` and an `aria-label` that names the subject and its current state, and update the label on every state change. When the state matters to the user, as with an order being ready, also announce it in an `aria-live` region.

## 6. Several inline copies on one page

Inline copies share one document, so:

- Use `class` rather than `id` for the parts in inline markup (`class="hatch"`), and scope every selector under the sprite's root class (`.taco-truck .hatch`).
- If the art needs ids (gradients, clip paths, `<use>`), prefix them per instance, for example `truck1-clip`.
- To hide poster-only detail in a small copy, use a parent class: `.small .halftone { display: none; }`.

## 7. Frame files for images and textures

Export one SVG per state, named `<subject>-<state>.svg`. In each frame, bake the state's transform into the moving group as an SVG `transform` attribute, using the same pivot as the CSS:

```xml
<g id="hatch" transform="translate(63 38) scale(1.12 -.5) translate(-63 -38)">
```

Run `scripts/check_svg.py` on every frame. The settled pose in the inline animation and the frame file must look the same.
