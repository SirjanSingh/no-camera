// Measure how even THREE.CatmullRomCurve3.getPointAt really is, before and after prepareConstantSpeed.
// Run from the repository root after `npm install` in examples/:  node examples/speed-check.mjs
import { CatmullRomCurve3, Vector3 } from "three";
import { prepareConstantSpeed, speedVariation } from "../scripts/camera-path.mjs";

// 25 control points with very uneven spacing: a long fly-through
const points = Array.from({ length: 25 }, (_, i) =>
  new Vector3(i * i * 0.08, Math.sin(i * 1.3) * 0.6, Math.cos(i * 0.9) * 1.5));
const raw = new CatmullRomCurve3(points);
const steps = [];
for (let i = 0; i < 480; i += 1) steps.push(raw.getPoint((i + 1) / 480).distanceTo(raw.getPoint(i / 480)));
const mean = steps.reduce((a, b) => a + b, 0) / steps.length;
const percent = (x) => `${(100 * x).toFixed(2)} %`;
console.log("getPoint          worst step deviation", percent(Math.max(...steps.map((s) => Math.abs(s - mean))) / mean));
console.log("getPointAt 200    worst step deviation", percent(speedVariation(new CatmullRomCurve3(points), 480)));
console.log("getPointAt 12000  worst step deviation", percent(speedVariation(prepareConstantSpeed(new CatmullRomCurve3(points)), 480)));
