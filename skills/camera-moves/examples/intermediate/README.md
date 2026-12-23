# Intermediate: one orbit, two renderers

A 4 s product orbit of 25 degrees on 40 mm with a falling camera height, rendered from the same track in Three.js and Blender, then verified to be the same camera.

From the repository root:

```bash
cd examples
npm install
cd ..
python scripts/make_move.py examples/intermediate/orbit-hero.json -o out/orbit.track.json
python scripts/check_track.py out/orbit.track.json
node scripts/render_threejs.mjs --modules examples --track out/orbit.track.json --scene templates/product-set.scene.json --out out/orbit-three --step 2 --width 640 --landmarks out/orbit-three.json
blender -b -t 4 --python-exit-code 1 --python scripts/blender_render_track.py -- --track out/orbit.track.json --scene templates/product-set.scene.json --out out/orbit-blender --step 2 --width 640 --samples 24 --landmarks out/orbit-blender.json
python scripts/compare_cameras.py out/orbit-three.json out/orbit-blender.json --track out/orbit.track.json --scene templates/product-set.scene.json
python scripts/make_preview.py gif out/orbit-three out/orbit-blender --labels Three.js Blender --width 640 --fps 12 -o out/orbit.gif
```

Result obtained: largest landmark difference between Three.js, Blender and the analytic projection 0.0002 px. `check_track.py` reports a distant-point speed of 0.20 frame widths per second, which no object in this set has: the spec sets `sharp_background` false because the backdrop is close, and lists points across the wall battens and on both foreground posts. The fastest of them moves at 0.12, inside the 0.143 guideline. Widen the arc to 32 degrees and the battens near the frame edge break it.

The Blender pass is 48 frames and took about 7 minutes here on four CPU threads; use `--step 12 --width 320` for a quick check.

![Three.js frames above, Blender frames below](../../assets/previews/orbit-sheet.jpg)

Shading differs between the renderers (rasteriser against path tracer); geometry and framing do not.

Status: Tested with three 0.188.0, playwright-core 1.66.1, Chrome headless, Blender 5.3.1 Cycles CPU.
