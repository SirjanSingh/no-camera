# Quality control

## Before rendering

- [ ] `intent` states what the move does for the viewer.
- [ ] Duration matches the edit slot, plus handles where the shot cuts in motion.
- [ ] `check_track.py` exits 0, or each failure is justified in writing.
- [ ] `check_track.py` prints no `NOTE` about unmeasured screen speed.
- [ ] `check_points` cover the fastest foreground element and any sharp background detail.
- [ ] Holds: 0.4 s or more on a landing shot.

## Numeric thresholds

| Measure | Limit | Basis |
|---|---|---|
| Sharp detail crossing speed, 24 fps 180 degrees | 1 frame width in no less than 7 s | RED guideline |
| Roll rate | 5 deg/s | house default |
| Zoom rate (not dolly zoom) | 1.25x per second | house default |
| End speed, landing shot | below 0.02 m/s and 1 deg/s | house default |
| Constant-speed variation | below 0.5 % | this skill's test |
| Renderer parity | below 0.5 px | house default; measured 0.0002 px |

## Stills pass

Render the first, fastest, and last frames and the closest approach.

- [ ] Nothing clips the near plane; the camera is never inside geometry.
- [ ] No set edge, floor edge or empty world is visible at any sampled frame.
- [ ] Horizon level unless tilted on purpose.
- [ ] Subject within the central 90 %, with headroom consistent start to end.
- [ ] Label or face readable at the landing frame.

## Motion pass (full frame rate, final size)

- [ ] No visible start or stop jolt.
- [ ] No speed ripple along a spline.
- [ ] No strobing on verticals or bright edges at the fastest point.
- [ ] Shake reads as a person, not vibration; text and UI are not shaking.
- [ ] Focus stays on the subject for the whole travel (see `cinematic-depth-of-field`).
- [ ] Watch once while looking at the background only, once at the frame edges.

## Delivery

- [ ] Spec, seed and track are saved with the project so the shot can be rebuilt.
- [ ] Crops for other aspect ratios rechecked: a narrower frame raises screen speed in frame widths.
