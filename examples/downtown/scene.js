// Downtown in 3D, built from the same downtown.json the 2D kit renders.
// Flat inks only: every surface is one of the five inks, picked by which
// way it faces, so the scene prints like the SVG maps.
import * as THREE from '../../node_modules/three/build/three.module.js';

const INK = { paper: '#F5E8C8', gold: '#F2B33D', coral: '#E9624C', teal: '#2C6B66', key: '#172840' };
const FLOOR = 0.2;                                     // one floor, in tiles (matches the kit's spec)
const LIGHT = new THREE.Vector3(-0.35, 1, 0.9).normalize();  // upper left, toward the viewer

const stage = document.querySelector('#downtown');
const button = document.querySelector('#dusk');
const status = document.querySelector('#status');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');

// ---------------------------------------------------------------- inks
const basic = color => new THREE.MeshBasicMaterial({ color });

/** Two-tone any geometry: faces turned toward the light get `lit`, the rest `shade`. */
function toneByNormal(geometry, lit, shade) {
  const g = geometry.toNonIndexed();
  g.computeVertexNormals();
  const normals = g.attributes.normal, colors = [];
  const a = new THREE.Color(lit), b = new THREE.Color(shade), n = new THREE.Vector3();
  for (let i = 0; i < normals.count; i += 3) {
    // one ink per triangle, decided by the triangle's average normal
    n.set(0, 0, 0);
    for (let k = 0; k < 3; k++) n.add(new THREE.Vector3().fromBufferAttribute(normals, i + k));
    const c = n.normalize().dot(LIGHT) > 0.15 ? a : b;
    for (let k = 0; k < 3; k++) colors.push(c.r, c.g, c.b);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true }));
}

/** A face texture with lit windows, drawn once per wall. */
function windowTexture(cols, floors, wall, windowInk, lights, seed) {
  let s = seed * 9301 + 49297;
  const rand = () => ((s = (s * 9301 + 49297) % 233280) / 233280);
  const cw = 24, fh = 24;
  const canvas = Object.assign(document.createElement('canvas'), { width: cols * cw, height: floors * fh });
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = wall;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = windowInk;
  for (let f = 0; f < floors; f++)
    for (let c = 0; c < cols; c++)
      if (rand() < lights) ctx.fillRect(c * cw + cw * .2, f * fh + fh * .22, cw * .6, fh * .52);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.magFilter = THREE.NearestFilter;
  return new THREE.MeshBasicMaterial({ map: tex });
}

// ---------------------------------------------------------------- ground
function ground(layout, root) {
  const rows = layout.ground, kinds = { R: 'road', '.': 'plaza', P: 'park', W: 'water', B: 'bridge', '#': 'lot' };
  const isRoad = (x, y) => ['R', 'B'].includes(rows[y]?.[x]);
  const tile = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  rows.forEach((row, y) => [...row].forEach((ch, x) => {
    const kind = kinds[ch] ?? 'plaza';
    const base = { plaza: INK.paper, lot: INK.paper, park: INK.gold, water: INK.key, road: INK.paper, bridge: INK.key }[kind];
    const cell = new THREE.Mesh(tile, basic(base));
    cell.position.set(x + .5, 0, y + .5);
    root.add(cell);
    if (kind === 'road' || kind === 'bridge') {
      const lane = (w, d, px, pz) => {
        const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), basic(INK.teal));
        m.position.set(x + px, .005, y + pz);
        root.add(m);
      };
      lane(.68, .68, .5, .5);
      if (isRoad(x, y - 1)) lane(.68, .5, .5, .25);
      if (isRoad(x, y + 1)) lane(.68, .5, .5, .75);
      if (isRoad(x - 1, y)) lane(.5, .68, .25, .5);
      if (isRoad(x + 1, y)) lane(.5, .68, .75, .5);
    }
    if (kind === 'park') for (let k = 0; k < 2; k++) {
      const tree = toneByNormal(new THREE.IcosahedronGeometry(.13, 0), INK.teal, INK.key);
      tree.position.set(x + .3 + k * .4, .13, y + .35 + k * .3);
      root.add(tree);
    }
  }));
}

// ---------------------------------------------------------------- buildings
function building(b, root) {
  const [x, y] = b.at, [w, d] = b.size ?? [1, 1];
  const floors = b.floors ?? 4, face = INK[b.face ?? 'teal'], lights = b.lights ?? .5, seed = b.seed ?? 1;
  const winOn = [INK.paper, INK.gold].includes(face) ? INK.key : INK.gold;
  const addBox = (x0, z0, bw, bd, y0, h, fl) => {
    // BoxGeometry material order: +x, -x, +y, -y, +z, -z. The camera sees +x (shade), +z (lit) and +y (roof).
    const mats = [
      windowTexture(Math.max(1, Math.round(bd * 2)), fl, INK.key, INK.gold, lights, seed + 1),
      basic(INK.key), basic(INK.paper), basic(INK.key),
      windowTexture(Math.max(1, Math.round(bw * 2)), fl, face, winOn, lights, seed),
      basic(INK.key)];
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(bw, h, bd), mats);
    mesh.position.set(x0 + bw / 2, y0 + h / 2, z0 + bd / 2);
    root.add(mesh);
  };
  const h = floors * FLOOR;
  addBox(x + .04, y + .04, w - .08, d - .08, 0, h, floors);
  const cx = x + w / 2, cz = y + d / 2;
  if (b.roof === 'stepped') {
    let z = h, inset = .2;
    for (let k = 0; k < 2; k++) {
      const iw = w * (1 - inset * (k + 1)), id = d * (1 - inset * (k + 1));
      const fl = Math.max(2, Math.floor(floors / 3) - k);
      addBox(cx - iw / 2, cz - id / 2, iw, id, z, fl * FLOOR, fl);
      z += fl * FLOOR;
    }
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(.012, .012, .35), basic(INK.key));
    mast.position.set(cx, z + .17, cz);
    root.add(mast);
  } else if (b.roof === 'spire') {
    const spire = toneByNormal(new THREE.ConeGeometry(Math.min(w, d) * .68, .6 + .15 * Math.min(w, d), 4, 1).rotateY(Math.PI / 4), face, INK.key);
    spire.position.set(cx, h + (.6 + .15 * Math.min(w, d)) / 2, cz);
    root.add(spire);
  } else if (b.roof === 'dome') {
    const r = Math.min(w, d) * .3;
    const drum = toneByNormal(new THREE.CylinderGeometry(r, r, FLOOR * 1.4, 24), face, INK.key);
    drum.position.set(cx, h + FLOOR * .7, cz);
    const dome = toneByNormal(new THREE.SphereGeometry(r, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), INK.gold, INK.key);
    dome.position.set(cx, h + FLOOR * 1.4, cz);
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(.015, .015, .25), basic(INK.key));
    mast.position.set(cx, h + FLOOR * 1.4 + r + .12, cz);
    root.add(drum, dome, mast);
  } else if (b.roof === 'sign') {
    const sign = new THREE.Mesh(new THREE.BoxGeometry(w * .8, FLOOR * 2, .04), basic(INK.coral));
    sign.position.set(cx, h + FLOOR * 2, y + d * .45);
    const bar = new THREE.Mesh(new THREE.BoxGeometry(w * .6, FLOOR * .25, .05), basic(INK.paper));
    bar.position.copy(sign.position);
    root.add(sign, bar);
  }
}

// ---------------------------------------------------------------- sky and bats
function skyTexture(width, height) {
  const c = Object.assign(document.createElement('canvas'), { width, height });
  const ctx = c.getContext('2d');
  const cx = width / 2, cy = height * .48, R = Math.hypot(width, height);
  ctx.fillStyle = INK.paper; ctx.fillRect(0, 0, width, height);
  ctx.fillStyle = INK.gold;
  for (let i = 0; i < 18; i++) {
    const a0 = Math.PI + i * Math.PI / 18, a1 = a0 + Math.PI / 36;
    ctx.beginPath(); ctx.moveTo(cx, cy);
    ctx.lineTo(cx + R * Math.cos(a0), cy + R * Math.sin(a0)); ctx.lineTo(cx + R * Math.cos(a1), cy + R * Math.sin(a1));
    ctx.fill();
  }
  const r = Math.min(width, height) * .26;
  ctx.fillStyle = INK.coral; ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = INK.paper;
  for (const [dy, hh] of [[-.38, .025], [-.24, .04], [-.1, .06]]) ctx.fillRect(cx - r, cy + r * dy, 2 * r, r * hh);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function batTexture() {
  const c = Object.assign(document.createElement('canvas'), { width: 64, height: 32 });
  const ctx = c.getContext('2d');
  ctx.translate(32, 14); ctx.scale(3, 3);
  ctx.fillStyle = INK.key;
  ctx.fill(new Path2D('M0 -2.2c1.2 0 1.6 1 1.6 1l.9-1.4.3 1.8C4 -1.2 7 -3.2 10 -2.4c-1.6.6-2 2.2-2 2.2-1.2-.6-2.6.2-2.6.2-1-.6-2.4.4-2.4.4C2.2 .4 1 2.4 0 3.2-1 2.4-2.2 .4-3 .4c0 0-1.4-1-2.4-.4 0 0-1.4-.8-2.6-.2 0 0-.4-1.6-2-2.2 3-.8 6 1.2 7.2 .6l.3-1.8.9 1.4s.4-1 1.6-1z'));
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// ---------------------------------------------------------------- views
/** Turn the map so the camera looks from `view`, exactly like kit.py --view. */
function rotateLayout(layout, view) {
  const turns = { south: 0, west: 1, north: 2, east: 3 }[view] ?? 0;
  const width = Math.max(...layout.ground.map(r => r.length));
  let ground = layout.ground.map(r => r.padEnd(width, '.').split(''));
  let buildings = (layout.buildings ?? []).map(b => ({ ...b, size: b.size ?? [1, 1] }));
  for (let k = 0; k < turns; k++) {
    const rows = ground.length;
    ground = ground[0].map((_, x) => ground.map((_, y) => ground[rows - 1 - y][x]));
    buildings = buildings.map(b => ({ ...b, at: [rows - b.at[1] - b.size[1], b.at[0]], size: [b.size[1], b.size[0]] }));
  }
  return { ...layout, ground: ground.map(r => r.join('')), buildings };
}

// ---------------------------------------------------------------- scene
async function mount() {
  const view = new URLSearchParams(location.search).get('view') ?? 'north';
  const layout = rotateLayout(await (await fetch('downtown.json')).json(), view);
  const cols = Math.max(...layout.ground.map(r => r.length)), rows = layout.ground.length;
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  stage.append(renderer.domElement);
  const scene = new THREE.Scene();
  const root = new THREE.Group();
  root.position.set(-cols / 2, 0, -rows / 2);      // centre the map on the origin
  scene.add(root);
  root.updateMatrixWorld();
  ground(layout, root);
  for (const b of layout.buildings ?? []) building(b, root);

  // The camera always looks from the "south" of the rotated layout, so lit walls (+z) face it.
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, .1, 200);
  camera.position.set(14, 16, 14);
  camera.lookAt(0, 1.2, 0);

  // A bat stream that leaves from under the bridge when the button is pressed.
  const by = layout.ground.findIndex(r => r.includes('B'));
  const start = root.localToWorld(new THREE.Vector3((layout.ground[by]?.indexOf('B') ?? 0) + .5, .2, by + .5));
  // The stream's path: up from the bridge, across the face of the sun (above the
  // middle of the map), then fanning out toward the upper left of the frame.
  const via = new THREE.Vector3(0, 4.2, 0);
  const end = new THREE.Vector3(-6.5, 6.2, 2.5);
  const curve = new THREE.QuadraticBezierCurve3(start, via, end);
  const batMat = new THREE.SpriteMaterial({ map: batTexture(), alphaTest: .5, transparent: false });
  const bats = Array.from({ length: 70 }, (_, i) => {
    const s = new THREE.Sprite(batMat);
    const t = i / 69;
    s.userData = { t: .08 + .92 * t ** .8, a: (i * 2.399) % (Math.PI * 2), spread: .15 + 1.6 * t };
    s.scale.set(.35 + .55 * t, .18 + .28 * t, 1);
    s.visible = false;
    scene.add(s);
    return s;
  });
  function placeBats(progress) {
    const p = new THREE.Vector3();
    for (const s of bats) {
      const { t, a, spread } = s.userData;
      // each bat travels to its own point along the stream; later bats go further
      const k = Math.min(t, progress * 1.15);
      s.visible = progress > 0;
      curve.getPoint(k, p);
      s.position.set(p.x + Math.cos(a) * spread * .45, p.y + Math.sin(a * 1.7) * spread * .3, p.z + Math.sin(a) * spread * .45);
    }
  }

  function frame() {
    const { width, height } = stage.getBoundingClientRect();
    renderer.setSize(width, height);
    const aspect = width / height, half = Math.max(7.2, 9.5 / aspect);
    Object.assign(camera, { left: -half * aspect, right: half * aspect, top: half, bottom: -half });
    camera.updateProjectionMatrix();
    scene.background = skyTexture(Math.round(width), Math.round(height));
    renderer.render(scene, camera);
  }
  new ResizeObserver(frame).observe(stage);

  let raf = 0;
  button.disabled = false;
  button.onclick = () => {
    cancelAnimationFrame(raf);
    status.textContent = 'The bats are out.';
    if (reduced.matches) { placeBats(1); renderer.render(scene, camera); return; }
    const t0 = performance.now();
    const tick = now => {
      const p = Math.min(1, (now - t0) / 4000);
      placeBats(p);
      renderer.render(scene, camera);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
  };
  status.textContent = 'Downtown at sundown. Press Dusk to let the bats out.';
  if (new URLSearchParams(location.search).has('dusk')) button.click();
}

mount().catch(err => { status.textContent = `Couldn't load the scene: ${err.message}. Run "npm run preview" and open this page through it.`; });
