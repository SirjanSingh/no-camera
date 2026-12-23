# Workflows

Commands are run from the skill root; replace paths as needed.

## A. Push-in on a product

1. End frame first: subject fills 50 to 70 % of frame height, camera height at or slightly below the subject's centre if it should feel important.
2. Start 1.2 to 1.5 times the end distance. Below about 1.15 the move reads as drift; above 2 it becomes a travel shot and needs more time.
3. Budget: `move_calc.py push --start 3.4 --end 2.5 --duration 4` gives the size ratio per second and peak speed. Under 1.05 per second is barely perceptible; 1.08 to 1.15 is a clear, calm push (house values).
4. Spec: `line`, `constant_growth_about` set to the subject, trapezoid `0.3 / 0.45`, `hold_end_s` 0.5.
5. Decision: if the background must stay the same size while the subject grows, you want a zoom, not a dolly.

## B. Orbit around a product

1. Measure the distance from the subject to what is behind it.
2. `move_calc.py orbit --duration 4 --focal 40 --radius 3 --background 2` gives the largest arc whose background stays inside the pan limit.
3. If the arc is too small to show the form, in this order: lengthen the shot, shorten the lens, bring the backdrop closer, defocus it. For a finite backdrop set `sharp_background` false and list `check_points` along its sharp detail across the whole frame: the calculator works at the frame centre, and edges run faster.
4. Keep the arc on one side of the hero face. Crossing the label's normal by 10 to 20 degrees shows volume and keeps it readable.
5. Change height by a few centimetres over the arc so the move does not feel like a turntable.

## C. Truck with parallax

1. Place three depths: foreground occluder, subject, background detail. Parallax ratio foreground to background of 4 or more.
2. `move_calc.py truck --travel 0.7 --focal 35 --near 2 --far 5` gives the shortest moving time (add the holds) for the foreground; it is the layer that strobes first.
3. `look` type `direction` keeps the optical axis fixed, which gives pure parallax. Aiming at the subject instead turns it into a shallow arc.
4. Start with the foreground piece partly covering the subject and uncover it: the move then reveals something.

## D. Crane reveal

1. Choose pivot and arm length so the arc stays clear of set geometry at both ends.
2. Boom from near subject height to 25 to 40 degrees. Aim at a target that sinks slightly (`look` `line`), so the subject drifts down the frame as the set opens.
3. `look_spring` omega 6 so the aim trails the arm a little; add 0.6 s hold.

## E. Dolly zoom

1. Decide the subject plane and keep the subject on it for the whole shot.
2. `move_calc.py dollyzoom --focal 24 --start 1.5 --end 3` gives the end lens. The background must have depth cues (verticals, floor lines) or nothing appears to happen.
3. `check_track.py` skips its zoom-rate limit for dolly zooms; judge the effect by eye.

## F. Whip pan as a transition

1. 6 to 12 frames at 24 fps, 60 to 120 degrees.
2. Cut on the fastest frame and match direction and speed on the incoming shot.
3. Render with motion blur (see `cinematic-motion-blur`); without it the frames are just jumps.
4. Check with `--allow-fast-pan --no-settle`.

## G. Adding handheld

1. Build and approve the clean move first.
2. Add `handheld` with a preset, a fixed `seed` and `reference_focal_mm` 35.
3. Run `handheld.py --preset steady --focal <lens> --width <output width>` to see the shift in pixels before rendering.
4. Keep titles and UI out of the shake: composite them after, or render them in a second pass with the clean track.

## H. Into Three.js

Replaying a track (recommended: one source of truth):

```js
import { applyTrackFrame, frameAtTime } from "./camera-path.mjs";
const track = await (await fetch("move.track.json")).json();
renderer.setAnimationLoop((ms) => {
  applyTrackFrame(camera, track, frameAtTime(track, ms / 1000));
  renderer.render(scene, camera);
});
```

A live spline, when the path depends on runtime objects:

```js
const path = prepareConstantSpeed(new THREE.CatmullRomCurve3(points));
camera.position.copy(path.getPointAt(progress));   // progress already eased, 0..1
camera.lookAt(target);                             // after position
```

For frame capture (video export) call `applyTrackFrame(camera, track, n)` with the frame number. In Remotion with `@remotion/three`, pass `useCurrentFrame()` to it; this follows from the API but was not run here.

`aspect` must match the track's `resolution`, or the horizontal framing changes.

## I. Into Blender

```bash
blender -b scene.blend -t 4 --python-exit-code 1 --python scripts/blender_render_track.py -- --track move.track.json --keep-scene --save-blend scene_with_camera.blend
```

This adds a camera keyed on every frame (location, quaternion, lens), sets the scene frame range and rate, makes it the active camera and draws the path as a curve for inspection. Edit the JSON and rebuild rather than hand-editing keys.

If the move has to stay adjustable inside Blender, build a rig instead (curve plus Follow Path constraint with `use_fixed_location` and an animated `offset_factor`); that is `blender-camera-rigging`'s subject. Blender 5.x actions have no `action.fcurves`; keys live in layered, slotted actions.

## J. Parity check between renderers

Render both with `--landmarks`, then `compare_cameras.py a.json b.json --track T --scene S`. Above 0.5 px, check in order: aspect ratio, vertical versus horizontal FOV, sensor fit, axis conversion, frame offset (Blender frame = track frame + 1).
