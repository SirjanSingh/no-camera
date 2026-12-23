# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `make_move: unknown keys in spec` | typo in a field name | compare with `templates/move-spec.schema.json` |
| `camera looks straight along the up vector` | target directly above or below | move the target off the vertical or use `look` type `pan` |
| Speed changes along a Three.js curve | `getPoint` used, or 200-entry length table | `getPointAt` plus `prepareConstantSpeed` |
| Changed curve points but speed is still wrong | cached lengths | `curve.updateArcLengths()` |
| `camera.fov` change has no effect | projection not rebuilt | `updateProjectionMatrix()` |
| Framing differs between Blender and browser | FOV axis or sensor fit | `sensor_fit='HORIZONTAL'`; vertical fov in Three.js from the formula |
| Blender script fails but the command exits 0 | Python errors do not set the exit code by default | `--python-exit-code 1` |
| Blender renders from the old camera | another camera is active or markers bind cameras | set `scene.camera`; remove marker bindings |
| `render_threejs: install the dependencies first` | run from a folder without `node_modules` | `npm install three playwright-core` there, or `--modules DIR` |
| `browserType.launch: Chromium distribution 'chrome' is not found` | Chrome missing | install Chrome or pass `--channel msedge` (Edge path not tested here) |
| Handheld buzzes | high band at high amplitude, or noise added per frame | use a preset; do not add random values per frame |
| `layers_dropped_above_fps_limit` lists tremor | layers starting at `fps/3` (8 Hz at 24 fps) or higher have three samples or fewer per cycle and are dropped by design | expected |
| Check fails on an orbit although the subject is steady | distant background rotates fast | close or soften the backdrop, then `sharp_background` false with `check_points` |
| `NOTE screen speed was not checked` | `sharp_background` false and no check point moving in frame | list points on background detail and the nearest foreground edge |
| Vertical video looks far too wide for the lens | 36 mm fitted to the short side | `sensor_width_mm` 20.25 (see fundamentals, section 2) |
| Handheld track fails the pan limit | shake moves a sharp background quickly | lower `scale`, or accept and record it |
| Stutter only in the browser preview | animation tied to callback count or dropped frames | `frameAtTime`; judge motion from an exported video |
