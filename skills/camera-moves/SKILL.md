---
name: camera-moves
description: "Designs and builds camera moves in code: push-in, pull-out, dolly, truck, crane, orbit, parallax, dolly zoom, whip pan, handheld, with eased constant-speed paths, look-at and settle, in Three.js and Blender. Use for robotic, floaty, jittery, strobing or unmotivated camera motion, or pan speed and judder limits. Not for Blender constraint rigs (blender-camera-rigging), focus (cinematic-depth-of-field) or blur (cinematic-motion-blur)."
license: MIT
compatibility: "Planners and checks need Python 3 (tested on 3.13), standard library only. Rendering needs Node.js with three and playwright-core plus Chrome, or Blender (tested on 5.3.1). Previews need Pillow or matplotlib."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: animation
---

# Cinematic Camera Movement

Choose a move because of what it does to the viewer, then build it as a camera with mass: it starts from rest, has one peak, arrives and holds. Every number (duration, degrees per second, screen speed, settle time) is computed and checked before rendering. A move that cannot say why it happens should be a static shot.

## Settle first

Read from the project before asking: frame rate, resolution and aspect ratio, shot duration, lens and sensor, scene units and subject size, what renders it (Three.js, Blender, Remotion), and whether the background is sharp.

Ask only if it cannot be inferred:
- What should the viewer understand or feel at the end of this shot?
- Where does the move land (the final framing is the frame people remember)?
- Does it cut while moving, or settle first?

## Choose the move

| Intent | Move | Spec | Avoid when |
|---|---|---|---|
| Attention, realisation, intimacy | push-in | `line` + `constant_growth_about` | nothing new is learnt by getting closer |
| Context, isolation, ending | pull-out | `line`, `look` type `line` | the wider frame has nothing to show |
| Show form, "this object matters" | orbit or arc | `orbit` | sharp busy background and a long lens |
| Lay out a space, depth | truck with parallax | `line`, `look` type `direction` | all objects at one distance (no parallax) |
| Scale, arrival, establish | crane or jib | `crane` | ceiling height or set edges would show |
| Travel through a set | spline | `spline` (centripetal) | a straight line would say the same |
| Ground shifts under the character | dolly zoom | `line` + `dolly_zoom` | more than once in a film |
| Hide a cut, jump attention | whip pan | `look` type `pan`, under 0.5 s | the viewer must read something |
| Presence, urgency, honesty | handheld | `handheld` preset on any move | precise packshots, long lenses, small text |
| Let the content act | static | `static` | |

Zoom is not a dolly: a zoom magnifies without parallax and reads as observation; a dolly changes perspective and reads as entering the space.

## Workflow

1. **Name the intent** in one sentence and pick the move from the table. Exit: the sentence is in the spec's `intent`.
2. **Budget the move** with `move_calc.py`: duration for the angle or distance at this lens, against screen speed. Exit: peak screen speed is within limits, or the breach is deliberate and written down.
3. **Write the spec** (start from `templates/moves/`): end frame first, then the start. Use a trapezoid profile with `ease_out` longer than `ease_in`, plus `hold_end_s` of at least 0.4 s for a landing shot.
4. **Build the track** with `make_move.py`. Exit: it runs, and travel distance and lens range are what you meant.
5. **Check** with `check_track.py`. Exit: `OK`, or each failure explained. Put `check_points` on every sharp layer (background detail across the full frame width, nearest foreground edge): with `sharp_background` false they are the only thing measured, and a `NOTE` means nothing was. At 48 or 60 fps delivery pass `--seconds-per-width`.
6. **Render stills first** (`--step 12`), look at start, fastest and end frames. Exit: no clipping, no set edge, subject stays framed.
7. **Render the move** in the target renderer from the same track. If two renderers are involved, run `compare_cameras.py`. Exit: under 0.5 px.
8. **Watch at full frame rate** on the final shot length. Exit: you can state where the eye is at the first, fastest and last frame.

## Rules and reasons

- One move per shot, one idea per move. Two simultaneous ideas (orbit plus crane plus zoom) read as drifting.
- Never ease with linear starts and stops: an instant change of velocity reads as software. Minimum jerk `10t^3-15t^4+6t^5` is the default for a move that starts and ends at rest; its peak speed is 1.875 times the average, so budget on the peak.
- Constant speed along a curve needs arc-length reparameterisation. Three.js `getPointAt` uses a 200-entry table for the whole curve; on a 25-point path that left 8.6 % speed ripple here, 0.43 % after raising it (`prepareConstantSpeed`).
- Use centripetal Catmull-Rom for camera paths: it cannot form cusps or self-intersections within a segment; uniform can.
- Pan limit, static sharp background, 24 fps, 180 degree shutter: one frame width in no less than 7 s (RED's guideline). That is 8.4 deg/s on 35 mm, 5.9 on 50 mm, 3.5 on 85 mm (36 mm sensor). Tracking a subject, soft backgrounds, a foreground object sweeping briefly past and intentional whips are exceptions; motion blur hides judder only partly.
- Orbit speed depends on the background: a point `d` metres behind the subject turns at `d/(R+d)` of the orbit rate. A close backdrop allows a far bigger arc than an open horizon.
- Truck image speed is `v*f/(Z*sensor_width)` frame widths per second. Parallax ratio is `Z_far/Z_near`; 4 or more reads clearly (house default).
- A push at constant speed grows the subject faster and faster (size goes as 1/distance). Interpolate distance geometrically (`constant_growth_about`) and zoom focal length logarithmically.
- Aim with mass: let the look-at target follow through a critically damped spring (`look_spring`, omega 5 to 8 rad/s settles within 2 % in 1.17 to 0.73 s). Never `lerp(current, goal, 0.1)` per frame: it changes with frame rate.
- Handheld is band-limited rotation first, translation second. No random jitter per frame. Keep energy out of 0.2 to 0.4 Hz (worst band for visually induced sickness in fore-aft flow) and below a third of the frame rate. Scale angles down as the lens gets longer.
- Vertical delivery: the planner fits `sensor_width_mm` to frame **width**. For 9:16 matching a 36 mm camera turned on its side use 20.25, not 36, or a "50 mm" shot becomes a wide one. Cropping 9:16 out of a 16:9 frame is 11.39.
- Drive the camera from time or frame number, never from accumulated per-callback deltas, so renders are repeatable.
- Keep the horizon level unless tilt is the message.
- On the web, honour `prefers-reduced-motion`: give a static or cross-fade alternative to large camera travel.

## Failure, cause, fix

| Symptom | Cause | Fix |
|---|---|---|
| Looks robotic | linear ramps, identical ease in and out | trapezoid with longer `ease_out`, hold at end |
| Floaty, never arrives | ease covers the whole shot, spring too soft | add cruise, raise `omega`, add hold |
| Speeds up and slows down mid-path | raw spline parameter or short length table | arc length; raise `arcLengthDivisions` |
| Kink or loop near close points | uniform Catmull-Rom | centripetal |
| Background strobes in a pan | screen speed too high | slower, wider, longer, or soften background |
| Camera flips or rolls suddenly | look-at passes near straight down or up; quaternion sign jump | keep aim 5 degrees off the pole; keep sign continuity |
| Shake looks like an earthquake or buzz | translation-heavy or white noise | rotation-led bands from a preset, `reference_focal_mm` |
| Blender render differs from web | vertical vs horizontal FOV, Y-up vs Z-up | replay the track with both renderer scripts |
| Nauseating | roll, long 0.2 to 0.4 Hz sway, reversing moves | level horizon, one direction, higher sway band |

## Acceptance criteria

- `check_track.py` exits 0, or each exceeded limit is named with its reason.
- Landing shots: camera speed below 0.02 m/s and aim below 1 deg/s on the last frame; hold of 0.4 s or more (handheld excepted).
- Constant-speed segments vary by less than 0.5 % step to step.
- Subject stays inside the central 90 % of the frame unless it enters or leaves on purpose.
- No geometry passes through the near plane; no set edge is visible.
- Same inputs give the same track (seeded shake).

## Scripts

Planners need Python only. Output of one feeds the next.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/move_calc.py" pan --angle 40 --focal 50
python "${CLAUDE_SKILL_DIR}/scripts/make_move.py" spec.json -o move.track.json
python "${CLAUDE_SKILL_DIR}/scripts/check_track.py" move.track.json
python "${CLAUDE_SKILL_DIR}/scripts/handheld.py" --preset steady --fps 24 --duration 4 --focal 35
python "${CLAUDE_SKILL_DIR}/scripts/plot_track.py" move.track.json -o curves.png
node "${CLAUDE_SKILL_DIR}/scripts/render_threejs.mjs" --track move.track.json --scene scene.json --out frames --landmarks three.json
blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/blender_render_track.py" -- --track move.track.json --scene scene.json --out frames_blender --landmarks blender.json
python "${CLAUDE_SKILL_DIR}/scripts/compare_cameras.py" three.json blender.json --track move.track.json --scene scene.json
python "${CLAUDE_SKILL_DIR}/scripts/make_preview.py" gif frames frames_blender -o move.gif
```

`render_threejs.mjs` needs `three` and `playwright-core` installed in the current folder (or `--modules DIR`). `scripts/camera-path.mjs` replays a track inside your own Three.js app (`applyTrackFrame(camera, track, frameAtTime(track, seconds))`). To add the camera to an existing `.blend`: `blender -b scene.blend ... -- --track move.track.json --keep-scene --save-blend out.blend`.

## Read when

| File | Open when |
|---|---|
| `references/fundamentals.md` | you need a formula: lens, screen speed, easing, splines, look-at, springs, coordinates, spec fields |
| `references/workflows.md` | building a specific move, or putting it into Three.js, Blender or Remotion |
| `references/advanced-techniques.md` | the move is correct but not yet convincing: meaning, weight, parallax design, cutting on motion |
| `references/quality-control.md` | before delivering a shot |
| `references/troubleshooting.md` | something looks or behaves wrong |
| `references/compatibility.md` | checking versions, platforms and what was actually tested |
| `references/sources.md` | checking where a number comes from |
| `templates/moves/`, `templates/move-spec.schema.json` | writing a spec |
| `templates/handheld-presets.json`, `templates/comfort-limits.json` | tuning shake or limits |
| `examples/basic/`, `examples/intermediate/`, `examples/advanced/` | you want a worked, runnable case |

## Related skills

- `blender-camera-rigging`: constraint rigs, follow-path setups, F-curve noise in the Blender UI.
- `cinematic-depth-of-field`: focus, aperture, rack focus.
- `cinematic-motion-blur`: shutter angle and blur.
- `advanced-animation-easing`: springs and Bezier curves across tools.
- `cinematic-storyboarding`: which shots exist and in what order.

If one is not installed, say where the boundary is, apply the basics (180 degree shutter, focus on the subject, one move per shot) and carry on.
