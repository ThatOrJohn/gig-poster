import * as THREE from '../node_modules/three/build/three.module.js';

const stage = document.querySelector('#corner');
const replay = document.querySelector('#replay');
const status = document.querySelector('#status');
const paper = '#F5E8C8', dark = '#172840', teal = '#45968D', coral = '#E9624C';

async function mount() {
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  stage.append(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(paper);
  const camera = new THREE.OrthographicCamera(-6, 6, 4, -4, 0.1, 80);
  camera.position.set(6, 6, 11);
  camera.lookAt(0, 1.8, 0);
  const ink = color => new THREE.MeshBasicMaterial({ color });
  const faces = [dark, teal, paper, dark, teal, dark].map(ink);
  function box(x, y, z, width, height, depth, material) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(width, height, depth), material);
    mesh.position.set(x, y, z);
    scene.add(mesh);
  }
  box(0, -0.19, 0, 9, 0.28, 5, ink(dark));
  box(0, -0.04, 0, 7.2, 0.15, 3.6, ink(teal));
  box(0, 1.3, 0, 3.2, 2.6, 2.2, faces);
  box(0, 2.63, 0, 3.4, 0.15, 2.4, faces);
  box(0, 1.6, 1.24, 3.5, 0.36, 0.5, ink(coral));
  for (const x of [-1, -0.42, 0.42, 1]) {
    box(x, 0.74, 1.11, 0.4, 0.95, 0.04, ink(dark));
  }
  const texture = await new THREE.TextureLoader().loadAsync(new URL('../assets/swift.svg', import.meta.url).href);
  texture.colorSpace = THREE.SRGBColorSpace;
  const bird = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, alphaTest: 0.45, transparent: false }));
  bird.center.set(0.5, 0.28);
  bird.scale.setScalar(1.3);
  scene.add(bird);

  const path = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-4, 1, -1.8), new THREE.Vector3(0, 1, -1.8),
    new THREE.Vector3(2.5, 2.1, -1), new THREE.Vector3(2.4, 3.5, 0),
    new THREE.Vector3(0.75, 2.74, 0.4)
  ]);
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let frame, start;
  function draw(progress) {
    bird.position.copy(path.getPointAt(progress));
    renderer.render(scene, camera);
  }
  function tick(time) {
    const progress = Math.min((time - start) / 3600, 1);
    draw(progress);
    if (progress < 1) frame = requestAnimationFrame(tick);
  }
  function play() {
    cancelAnimationFrame(frame);
    start = performance.now();
    if (motion.matches) draw(1);
    else frame = requestAnimationFrame(tick);
  }
  new ResizeObserver(() => {
    const { width, height } = stage.getBoundingClientRect();
    const aspect = width / height;
    const halfHeight = Math.max(3.4, 5.3 / aspect);
    Object.assign(camera, { left: -halfHeight * aspect, right: halfHeight * aspect, top: halfHeight, bottom: -halfHeight });
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    renderer.render(scene, camera);
  }).observe(stage);
  replay.disabled = false;
  status.hidden = true;
  replay.addEventListener('click', play);
  motion.addEventListener('change', play);
  play();
}
mount().catch(() => { status.textContent = '3D preview needs WebGL and the local Three.js dependency.'; });
