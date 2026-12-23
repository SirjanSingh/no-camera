# Advanced techniques

## Motivation

A move is motivated when something in the frame or the story asks for it: a subject moves (follow), attention shifts (reframe), information is withheld then given (reveal), or a change of state needs weight (push on a decision, pull at a loss). The test: describe the shot locked off. If nothing is lost, lock it off. When unmotivated movement is the style, keep it slow and constant so the viewer can ignore it.

## Weight

- Heavy rigs start slowly, overshoot nothing and stop late: long `ease_out`, critical damping.
- Light, human rigs react: `zeta` 0.8 gives about 1.5 % overshoot, which reads as an operator correcting.
- Aim lags position. A `look_spring` on the target makes a crane or follow feel operated; on a packshot push it only delays the landing.
- Avoid starting every axis on the same frame. The planner drives all components of a move from one progress value, so get the offset from `look_spring` (aim starts and lands after the body) or draw the crane path as a `spline` that rises first and swings later.

## Designing the end frame

Set the final framing as a still with full art direction, then move away from it to find the start. The viewer's memory of a commercial shot is mostly the landing; holds of 0.5 to 1.5 s also give the editor handles. In the trapezoid, `ease_out` of 0.4 to 0.5 with `hold_end_s` produces the arrive-and-settle feel.

## Cutting on motion

- Cut at matching screen velocity, not matching metres per second. Read `peak_background_widths_s` and the direction of both shots.
- Shots joined mid-move need `linear` ends on the cut side. Build the move longer than the slot and trim, so the eased parts fall outside the edit.
- Alternate directions between consecutive moves only on a beat you want felt.

## Parallax design

Parallax is the only depth cue a flat screen gets from motion. Give the camera something to slide past: put one soft foreground element at a third of the subject distance. Check it with `check_points`; it is usually the fastest thing in the frame.

## Compound moves

Two components can share one intention (rise and push to arrive; arc and zoom out to isolate). Keep one dominant: the secondary should move the image less than half as fast. Three or more components are a fly-through, which needs its own justification.

## Lens choice with movement

Wide lenses exaggerate depth change during a push and tolerate faster pans in degrees; long lenses flatten, shrink parallax and magnify every shake. For handheld on long lenses reduce angles by the focal ratio (`reference_focal_mm`), or the shot is unwatchable at 85 mm with a preset tuned at 35.

## Frame rate

At 24 fps fast lateral motion strobes; 30 and 60 fps tolerate more. If delivering 30 and 24 from one scene, rebuild the track at each rate (`make_move.py --fps 30`); do not drop frames. Springs and shake are defined in seconds so the motion is the same, except that a shake layer the lower rate cannot show is removed.

## Comfort

- Roll is the axis to spend most carefully.
- Slow oscillating motion is the risk, not one-way travel: fore-aft optical flow oscillating at 0.2 to 0.4 Hz produced the most sickness in laboratory tests (Diels and Howarth). Avoid breathing zooms and ping-pong dollies with periods of 2.5 to 5 s in looping web backgrounds.
- On the web, WCAG 2.3.3 (AAA) asks that interaction-triggered motion can be disabled, and names parallax; read `prefers-reduced-motion` and offer a still or a cross-fade. The same respect is good practice for scroll-driven camera paths.
- Large screens fill more of the visual field: for cinema or installation delivery, slow everything down again.
