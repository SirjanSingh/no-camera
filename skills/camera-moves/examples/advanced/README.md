# Advanced: hero reveal

A 6 s commercial arrival that layers five things:

- a centripetal spline from above and left to a low front position, at arc-length speed;
- an aim that travels up from the pedestal to the label along its own spline, trailed by a critically damped spring;
- a logarithmic zoom from 35 to 42 mm;
- a trapezoid with a long ease out and 1 s of hold for the packshot;
- `tripod-micro` shake, seeded, so the hold is not mathematically frozen.

From the repository root, after `npm install` in `examples/`:

```bash
python scripts/make_move.py examples/advanced/hero-reveal.json -o out/hero.track.json
python scripts/check_track.py out/hero.track.json
node scripts/render_threejs.mjs --modules examples --track out/hero.track.json --scene templates/product-set.scene.json --out out/hero-three --step 3 --width 640
blender -b -t 4 --python-exit-code 1 --python scripts/blender_render_track.py -- --track out/hero.track.json --scene templates/product-set.scene.json --out out/hero-blender --step 20 --width 640 --samples 48
python scripts/make_preview.py gif out/hero-three --width 480 --fps 8 -o out/hero.gif
python scripts/make_preview.py sheet out/hero-blender --width 960 --labels Blender -o out/hero.jpg
```

Expected: 144 frames, about 1.79 m of travel, and `OK`. The distant-point speed is 0.16 widths per second, over the 0.143 guideline, but the set has a wall 2.25 m behind the product, so the spec turns that test off and lists points across the wall battens instead: the fastest moves at 0.11. The blue post in the foreground is not in that list. Its top edge peaks at 0.21 as the camera passes, a brief foreground wipe that is accepted on purpose; defocus it in a finished shot.

![Hero reveal, Three.js](../../assets/previews/hero-reveal.gif)

![Hero reveal, Blender Cycles frames](../../assets/previews/hero-reveal-blender.jpg)

Status: Tested with three 0.188.0, Chrome headless, Blender 5.3.1 Cycles CPU.
