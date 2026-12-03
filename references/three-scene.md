# Orthographic Three.js scenes

Read this when the request needs depth: a street corner, a diorama, a game board, or a city you move through. There are two working references: [examples/corner.js](../examples/corner.js), a single street corner with a cutout bird, and [examples/downtown/scene.js](../examples/downtown/scene.js), a whole downtown built from a kit layout. Run it with `npm install && npm run preview`, then open <http://127.0.0.1:4173>.

## Camera

An orthographic camera keeps parallel edges parallel, so the scene reads like a printed isometric drawing rather than a photograph.

```js
const camera = new THREE.OrthographicCamera(-6, 6, 4, -4, 0.1, 80);
camera.position.set(6, 6, 11);     // high and to the right: the lower-right faces take key ink
camera.lookAt(0, 1.8, 0);          // aim at the subject's middle, not the ground
```

Keep the angle fixed and change only the frustum when the viewport changes. Choose the half-height so that the whole subject fits whether the viewport is narrow or wide:

```js
const aspect = width / height;
const halfHeight = Math.max(3.4, 5.3 / aspect);   // tune both numbers to the scene's footprint
Object.assign(camera, { left: -halfHeight * aspect, right: halfHeight * aspect,
                        top: halfHeight, bottom: -halfHeight });
camera.updateProjectionMatrix();
```

Use a `ResizeObserver` on the container, not `window.onresize`, so the scene also reframes inside resizable panels.

## Inks on faces

Use `MeshBasicMaterial` everywhere. Lighting would add gradients the press can't print. A `BoxGeometry` takes six materials in the order +x, −x, +y, −y, +z, −z:

```js
const ink = color => new THREE.MeshBasicMaterial({ color });
const faces = [dark, teal, paper, dark, teal, dark].map(ink);
//            right  left  top   bottom front back
```

From the camera above, this shows a paper roof, a teal front and a key-ink right side, which matches the 2D sprites. Set `scene.background` to paper.

Give each part its own explicit inks. A ground slab in key ink with a teal pavement inset gives the subject a printed plinth. Coral goes where the eye should land, such as the marquee or the sun.

### Two-tone any shape

Boxes get their inks per face. Domes, spires, cones and trees need the same two-tone look without lights. `toneByNormal()` in `examples/downtown/scene.js` colors each triangle by whether it faces the light (upper left, toward the viewer): lit triangles get the subject's ink, the rest get key.

```js
const dome = toneByNormal(new THREE.SphereGeometry(r, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), INK.gold, INK.key);
const spire = toneByNormal(new THREE.ConeGeometry(r, h, 4).rotateY(Math.PI / 4), INK.teal, INK.key);
```

### Windows and painted walls

Draw wall detail into a `CanvasTexture` with flat fills (lit windows in gold on dark walls, key on light walls) and use it as the face's `map` with `NearestFilter`, so windows stay crisp. `windowTexture()` in the downtown scene does this per wall.

### The sky

For a title-screen or poster look, draw the sunburst and striped sun into a canvas the size of the viewport and set it as `scene.background`, redrawing it on resize. Leave it off for gameplay views.

## Meshes or cutouts

- **Use meshes** for subjects whose side faces explain their shape: buildings, kiosks, vehicles the camera sees from two sides.
- **Use alpha-cutout sprites** for subjects that only need one view: birds, flags, people, signage. Load the sprite's SVG as a texture:

```js
const texture = await new THREE.TextureLoader().loadAsync(new URL('../assets/swift.svg', import.meta.url).href);
texture.colorSpace = THREE.SRGBColorSpace;
const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, alphaTest: 0.45, transparent: false }));
sprite.center.set(0.5, 0.28);   // pivot at the physical attachment point (the bird's feet), as a fraction of the 96-unit art
sprite.scale.setScalar(1.3);     // size in scene units, chosen against the building, not by pixels
```

`alphaTest` with `transparent: false` keeps the edges crisp and lets the depth buffer sort cutouts against meshes correctly, which makes the pass-behind moment work.

- If a camera orbits freely, model any subject whose changing profile matters. A flat cutout would turn edge-on.
- For an event-driven sprite, load each frame file as a texture and swap `sprite.material.map` on the event. Keep the same `center`, so the pivot doesn't jump.

## Staging the overlap

Each scene gets one moment of depth: a moving cutout passes behind a building and comes out the other side. In `corner.js`, a `CatmullRomCurve3` sends the swift behind the cinema, up over the roof, and down to a perch. Give the resting position clear paper or teal space around it, so the settled pose reads at a glance.

Drive the move from the event (the replay button in the example), animate it once, and with reduced motion draw the final point straight away:

```js
if (matchMedia('(prefers-reduced-motion: reduce)').matches) draw(1);
else requestAnimationFrame(tick);
```

## A city from a kit layout

`examples/downtown/scene.js` reads the same `downtown.json` that `scripts/kit.py` renders in 2D:

- Ground cells become flat planes in their ink: paper plazas, gold parks with two-tone trees, key water, teal roads that join their neighbors.
- Each building is a box with window textures on the two lit walls and a key wall in shade, plus its roof (stepped boxes, a two-tone cone, a dome on a drum, or a sign).
- `rotateLayout()` turns the data, not the model, to look from another side, so lit walls always face the camera. Rotating the meshes instead would turn the shaded walls toward the viewer.
- A bat stream leaves the bridge when the Dusk button is pressed, following a curve across the sun. With reduced motion the bats appear already in place.

Keep the 2D kit and the 3D scene in step: a new roof type in `kit.py` needs a matching branch in `building()`.

## Dependencies

The example imports Three.js from `node_modules`, so `npm install` must run once. To ship a scene without a bundler, use an import map that points to a pinned copy you host. Don't hot-link a CDN in an asset meant to work offline.
