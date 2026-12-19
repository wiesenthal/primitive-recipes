import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import beacon from "./examples/beacon.json";
import orrery from "./examples/orrery.json";

const $ = (id) => document.getElementById(id);
const stage = $("stage"),
  input = $("source"),
  status = $("status");
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(39, 1, 0.001, 100);
const renderer = new T.WebGLRenderer({
  antialias: true,
  alpha: true,
  preserveDrawingBuffer: true,
});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
stage.appendChild(renderer.domElement);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enablePan = false;
const sun = new T.DirectionalLight(0xffeed4, 3);
sun.position.set(3, 5, 4);
const edge = new T.DirectionalLight(0x6799ff, 3);
edge.position.set(-3, 2, -3);
scene.add(sun, edge, new T.HemisphereLight(0xffffff, 0xa0c8ff, 1.5));
let model = null,
  radius = 1;
function draw() {
  renderer.render(scene, camera);
}
function fit() {
  const distance =
    (radius * 1.26) /
    Math.sin(
      Math.atan(
        Math.tan((camera.fov * Math.PI) / 360) * Math.min(1, camera.aspect),
      ),
    );
  controls.target.set(0, 0, 0);
  camera.position.set(0.55, 0.34, 1).normalize().multiplyScalar(distance);
  controls.minDistance = radius * 0.2;
  controls.maxDistance = distance * 4;
  camera.near = radius * 0.005;
  camera.far = distance * 6;
  camera.updateProjectionMatrix();
  controls.update();
  draw();
}
function resize() {
  const w = stage.clientWidth,
    h = stage.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  fit();
}
controls.addEventListener("change", draw);
new ResizeObserver(resize).observe(stage);
const geometry = {
  box: [3, (x, y, z) => new T.BoxGeometry(x, y, z)],
  sphere: [1, (r) => new T.SphereGeometry(r, 48, 32)],
  cylinder: [3, (a, b, h) => new T.CylinderGeometry(a, b, h, 64)],
  cone: [3, (a, b, h) => new T.CylinderGeometry(a, b, h, 64)],
  torus: [2, (a, b) => new T.TorusGeometry(a, b, 24, 96)],
  ring: [2, (a, b) => new T.RingGeometry(a, b, 64)],
  plane: [2, (a, b) => new T.PlaneGeometry(a, b)],
  capsule: [2, (a, b) => new T.CapsuleGeometry(a, b, 12, 32)],
};
function vector(a, n, max) {
  if (
    !Array.isArray(a) ||
    a.length !== n ||
    a.some((v) => !Number.isFinite(v) || Math.abs(v) > max)
  )
    throw Error("Invalid vector");
  return a;
}
function dispose(g) {
  for (const m of g.children) {
    m.material.dispose();
    m.geometry.dispose();
  }
}
function show() {
  const group = new T.Group();
  try {
    if (input.value.length > 128000) throw Error("Input too long");
    const data = JSON.parse(input.value);
    if (
      !Array.isArray(data.parts) ||
      !data.parts.length ||
      data.parts.length > 24
    )
      throw Error("Part count");
    for (const p of data.parts) {
      if (typeof p.shape !== "string" || !Object.hasOwn(geometry, p.shape))
        throw Error("Unknown shape");
      const [n, build] = geometry[p.shape];
      const sizes = vector(p.size, n, 1);
      if (
        sizes.some(
          (v, i) =>
            v < 0.00001 &&
            !(i === 0 && v === 0 && ["cylinder", "cone"].includes(p.shape)),
        )
      )
        throw Error("Invalid dimension");
      const pos = vector(p.pos ?? [0, 0, 0], 3, 10),
        rot = vector(p.rot ?? [0, 0, 0], 3, 2 * Math.PI);
      if (typeof p.color !== "string" || !/^#[a-f0-9]{6}$/i.test(p.color))
        throw Error("Invalid color");
      const unit = (v, d) =>
        Number.isFinite(v) ? T.MathUtils.clamp(v, 0, 1) : d;
      const opacity = unit(p.opacity, 1);
      const material = new T.MeshStandardMaterial({
        color: p.color,
        roughness: unit(p.rough, 0.52),
        metalness: unit(p.metal, 0.1),
        emissive: /^#[a-f0-9]{6}$/i.test(p.emissive) ? p.emissive : 0,
        opacity,
        transparent: opacity < 1,
        side: T.DoubleSide,
      });
      const m = new T.Mesh(build(...sizes), material);
      m.position.fromArray(pos);
      m.rotation.set(...rot);
      group.add(m);
    }
    const box = new T.Box3().setFromObject(group);
    group.position.sub(box.getCenter(new T.Vector3()));
    radius = box.getSize(new T.Vector3()).length() * 0.5;
    if (model) {
      scene.remove(model);
      dispose(model);
    }
    model = group;
    scene.add(group);
    fit();
    const label =
      typeof data.name === "string" ? data.name.slice(0, 40) : "Scene";
    status.textContent =
      label +
      " · " +
      data.parts.length +
      (data.parts.length === 1 ? " part" : " parts");
  } catch {
    if (group !== model) dispose(group);
    status.textContent =
      "Invalid scene. Use 1–24 supported parts with numeric sizes and six-digit hex colors.";
  }
}
function load() {
  const sceneData = $("example").value === "beacon" ? beacon : orrery;
  input.value = JSON.stringify(sceneData, null, 2).replace(
    /\[\s*([-\d.]+(?:,\s*[-\d.]+)*)\s*\]/g,
    (_, list) => "[" + list.replace(/\s+/g, " ") + "]",
  );
  show();
}
$("example").onchange = load;
$("render").onclick = show;
$("reset").onclick = fit;
resize();
load();
