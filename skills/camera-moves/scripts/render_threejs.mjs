#!/usr/bin/env node
// Render a camera track over a simple scene with Three.js in headless Chrome.
// Run from a folder whose node_modules contains three and playwright-core (or pass --modules).
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";

const HELP = `Usage: node render_threejs.mjs --track T.json --scene S.json --out DIR [options]
  --step N          render every Nth frame (default 1)
  --width PX        output width; height follows the track aspect (default 640)
  --landmarks FILE  also write projected landmark pixels for compare_cameras.py
  --modules DIR     folder containing node_modules (default: current directory)
  --channel NAME    browser channel for playwright-core (default chrome)`;

const { values: args } = parseArgs({
  options: {
    track: { type: "string" }, scene: { type: "string" }, out: { type: "string" },
    step: { type: "string", default: "1" }, width: { type: "string", default: "640" },
    landmarks: { type: "string" }, modules: { type: "string", default: "." },
    channel: { type: "string", default: "chrome" }, help: { type: "boolean", short: "h" },
  },
});

if (args.help) {
  console.log(HELP);
  process.exit(0);
}
if (!args.track || !args.scene || !args.out) {
  console.error(HELP);
  process.exit(2);
}

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(pathToFileURL(resolve(args.modules, "package.json")));
let chromium;
let threeBuild;
try {
  ({ chromium } = require("playwright-core"));
  threeBuild = dirname(require.resolve("three"));
} catch {
  console.error("render_threejs: install the dependencies first: npm install three playwright-core");
  process.exit(2);
}

const track = JSON.parse(readFileSync(args.track, "utf8"));
const scene = JSON.parse(readFileSync(args.scene, "utf8"));
const step = Math.max(1, Number(args.step) | 0);
const width = Number(args.width) | 0;
const height = Math.round((width * track.resolution[1]) / track.resolution[0]);

const PAGE = `<!doctype html><meta charset="utf-8"><style>body{margin:0}</style>
<script type="module">
import * as THREE from "/three/three.module.js";
import { applyTrackFrame } from "/camera-path.mjs";
window.setup = (spec, track, width, height) => {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(width, height);
  renderer.shadowMap.enabled = true;
  document.body.append(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(spec.background);
  for (const o of spec.objects) {
    const geometry = o.type === "box" ? new THREE.BoxGeometry(...o.size)
      : o.type === "sphere" ? new THREE.SphereGeometry(o.radius, 48, 24)
      : new THREE.CylinderGeometry(o.radius, o.radius, o.height, 64);
    const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: o.color, roughness: 0.6 }));
    mesh.position.set(...o.position);
    mesh.rotation.y = ((o.rotation_y_deg || 0) * Math.PI) / 180;
    mesh.castShadow = mesh.receiveShadow = true;
    scene.add(mesh);
  }
  scene.add(new THREE.AmbientLight(0xffffff, spec.ambient ?? 0.6));
  const sun = new THREE.DirectionalLight(0xffffff, spec.sun?.strength ?? 2.2);
  sun.position.set(...(spec.sun?.from ?? [2, 4, 3]));
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 5, bottom: -5 });
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0005;
  scene.add(sun);
  const camera = new THREE.PerspectiveCamera(40, width / height, 0.05, 100);
  window.renderFrame = (i) => {
    applyTrackFrame(camera, track, i);
    renderer.render(scene, camera);
    const pixels = (spec.landmarks || []).map((p) => {
      const v = new THREE.Vector3(...p).project(camera);
      return [((v.x + 1) / 2) * width, ((1 - v.y) / 2) * height];
    });
    return { png: renderer.domElement.toDataURL("image/png"), pixels };
  };
  return THREE.REVISION;
};
window.ready = true;
</script>`;

const browser = await chromium.launch({
  channel: args.channel,
  headless: true,
  // SwiftShader renders on the CPU: slower, but the same pixels on every machine of one build
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route("http://render.invalid/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/") return route.fulfill({ contentType: "text/html", body: PAGE });
    const file = path === "/camera-path.mjs" ? join(here, "camera-path.mjs")
      : /^\/three\/[\w.-]+\.js$/.test(path) ? join(threeBuild, path.slice(7)) : null;
    if (!file) return route.fulfill({ status: 404, body: "" });
    return route.fulfill({ contentType: "text/javascript", body: readFileSync(file, "utf8") });
  });
  await page.goto("http://render.invalid/");
  await page.waitForFunction(() => window.ready === true, null, { timeout: 15000 });
  const revision = await page.evaluate(([s, t, w, h]) => window.setup(s, t, w, h), [scene, track, width, height]);
  mkdirSync(args.out, { recursive: true });
  const landmarks = {};
  let count = 0;
  for (let i = 0; i < track.frames.length; i += step) {
    const { png, pixels } = await page.evaluate((n) => window.renderFrame(n), i);
    writeFileSync(join(args.out, `frame_${String(i).padStart(4, "0")}.png`), Buffer.from(png.split(",")[1], "base64"));
    landmarks[i] = pixels;
    count += 1;
  }
  if (errors.length) throw new Error(errors.join("; "));
  if (args.landmarks) {
    mkdirSync(dirname(resolve(args.landmarks)), { recursive: true });
    writeFileSync(args.landmarks, JSON.stringify({ renderer: `three r${revision}`, width, height, frames: landmarks }));
  }
  console.log(`rendered ${count} frames at ${width}x${height} with three r${revision}`);
} finally {
  await browser.close();
}
