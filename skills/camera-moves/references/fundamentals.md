# Fundamentals

## Contents

1. Coordinates and the track format
2. Lens and field of view
3. Screen speed
4. What each move does to the picture
5. Speed profiles
6. Paths: splines and arc length
7. Look-at and springs
8. Handheld
9. Move specification fields

## 1. Coordinates and the track format

World space is right handed with Y up (Three.js, glTF). A camera looks down its local -Z with +Y up, in Blender too. Blender's world is Z up, so a position `(x, y, z)` becomes `(x, -z, y)` and the orientation is pre-rotated +90 degrees about X. Quaternions are `(x, y, z, w)` in the track; Blender's `mathutils.Quaternion` takes `(w, x, y, z)`.

`camera-track/1`: `fps`, `resolution`, `sensor_width_mm`, flags, and one entry per frame with `position`, `quaternion`, `target` and `focal_mm`. `duration_s * fps` frames, numbered from 0; Blender keys them from frame 1.

## 2. Lens and field of view

```text
horizontal_fov = 2 atan(sensor_width / (2 f))
vertical_fov   = 2 atan(sensor_width / aspect / (2 f))     sensor width fitted to frame width
focal_px       = image_width_px * f / sensor_width
```

Three.js `PerspectiveCamera.fov` is **vertical**, in degrees. Blender's `lens` with `sensor_fit = 'HORIZONTAL'` fits the width. Copying a horizontal angle into `camera.fov` is the commonest mismatch between the two. Three.js `setFocalLength` works against `filmGauge` (35 mm by default), not the 36 mm used here, so set `fov` from the formula.

Vertical frames: `sensor_width_mm` is still the frame width. The same formulas hold with these widths:

| Delivery from a 36 mm wide sensor | `sensor_width_mm` | Horizontal and vertical FOV at 50 mm |
|---|---|---|
| 16:9 | 36 | 39.6 x 22.9 |
| 9:16, camera turned on its side | 20.25 | 22.9 x 39.6 |
| 9:16 cropped from the centre of 16:9 | 11.39 | 13.0 x 22.9 |

Pan limits in degrees per second scale with that width, so the turned camera has 56 % of the landscape limit.

Landscape limits, 16:9 on 36 mm:

| Focal (mm) | Horizontal FOV | Vertical FOV | Pan limit, deg/s (1 width in 7 s) |
|---|---|---|---|
| 14 | 104.3 | 71.7 | 21.1 |
| 24 | 73.7 | 45.7 | 12.3 |
| 35 | 54.4 | 32.3 | 8.4 |
| 50 | 39.6 | 22.9 | 5.9 |
| 85 | 23.9 | 13.6 | 3.5 |
| 135 | 15.2 | 8.6 | 2.2 |

The last column is the speed of detail at the centre of the frame: `degrees(sensor_width / (f * 7))`. Toward the edges a pan moves the image faster (by `1 + tan^2` of the field angle), so wide lenses deserve margin.

## 3. Screen speed

Viewers see image motion, not metres per second. Express every move in frame widths per second.

| Motion | Image speed (frame widths/s), near centre |
|---|---|
| Pan or tilt at `w` rad/s | `w * f / sensor_width` |
| Truck or pedestal at `v` m/s, point at distance `Z` | `v * f / (Z * sensor_width)` |
| Orbit at `w` rad/s about a subject at `R`, point `d` behind it, aim on centre | `w * d / (R + d) * f / sensor_width` |
| Push at `v` m/s, point at distance `Z`, offset `x` widths from centre | `v * x / Z` (radial, grows toward edges) |

The orbit subject itself stays still; the background turns. With `d` going to infinity the factor tends to 1, which is a plain pan.

The 7 s figure is a published guideline for 24 fps with a 180 degree shutter and continuous camera motion, not a perceptual threshold. A larger shutter angle or a higher delivery frame rate tolerates more; a small shutter angle and high-contrast verticals tolerate less. No published figure was found for 48 or 60 fps delivery. As a starting point only, equal displacement per frame gives `7 * 24 / fps`: 3.5 s at 48, 2.8 s at 60; stay slower than that (4 s at 60 is a house value) and judge by viewing. Pass it with `--seconds-per-width`.

## 4. What each move does to the picture

| Move | Geometry | Perspective change | Typical reading |
|---|---|---|---|
| Pan, tilt | rotation at the lens | none, no parallax | looking around from where we stand |
| Zoom | focal length | none, flat magnification | observation, sometimes unease |
| Push, pull | translate along the view | near grows faster than far | entering or leaving |
| Truck, pedestal | translate across the view | parallax | travelling past, laying out |
| Orbit, arc | translate on a circle, keep aim | parallax about the subject | the subject is solid and central |
| Crane | translate on an arm's arc | height and horizon change | scale, arrival, departure |
| Dolly zoom | translate and zoom opposed | background scales, subject holds | the world changes around a person |
| Handheld | small rotation and translation | slight | a person is holding this |

A crane arm moves the camera on a sphere about its pivot: `pivot + arm * (cos(boom) sin(swing), sin(boom), cos(boom) cos(swing))`. Orbit azimuth 0 is in front (+Z), 90 is +X.

## 5. Speed profiles

`t` is the fraction of time, the result the fraction of distance.

| Profile | Position | Peak / average speed | Use |
|---|---|---|---|
| linear | `t` | 1.0 | middle of a move that cuts in and out while moving |
| smoothstep | `3t^2 - 2t^3` | 1.5 | short moves; acceleration jumps at both ends |
| sine | `0.5 - 0.5 cos(pi t)` | 1.571 | soft drift |
| minjerk | `10t^3 - 15t^4 + 6t^5` | 1.875 | rest to rest, the default |
| trapezoid | ramp, cruise, ramp | `1 / (1 - (in + out)/2)` | commercial moves: short attack, long landing |

`minjerk` is the minimum-jerk solution for a point-to-point movement (the model Flash and Hogan fitted to human arm paths) and the same polynomial as Perlin's quintic fade: zero velocity and acceleration at both ends. The trapezoid here ramps velocity with that quintic, so acceleration is continuous; with `ease_in` 0.25 and `ease_out` 0.45 the peak is only 1.54 times the average.

## 6. Paths: splines and arc length

Catmull-Rom passes through its points. Knot spacing is `distance^alpha`: 0 uniform, 0.5 centripetal, 1 chordal. Centripetal is the only member of this family guaranteed to have no cusps or self-intersections within a segment (Yuksel, Schaefer, Keyser). Three.js `CatmullRomCurve3` defaults to `centripetal`; `tension` applies only to its `catmullrom` (uniform) type. `camera_math.CatmullRom` reproduces all three, including the mirrored end points, to 1e-9.

A spline's parameter is not distance. To move at a chosen speed, sample densely, accumulate chord lengths, and invert the table (`ArcLength`). Measured on a 25-point path with very uneven spacing, 480 equal steps:

| Method | Worst step deviation from mean |
|---|---|
| `getPoint` (raw parameter) | 74.7 % |
| `getPointAt`, default `arcLengthDivisions` 200 | 8.6 % |
| `getPointAt`, 12000 divisions | 0.43 % |

Reproduce with `examples/speed-check.mjs`. The residual is the chord across a tight bend being shorter than the arc. Tolerance this skill holds itself to: under 0.5 %.

Then apply the profile to distance: `position = curve.point_at(profile(t))`.

## 7. Look-at and springs

Look-at builds a basis: `back = normalise(position - target)`, `right = normalise(up x back)`, `upward = back x right`. It is undefined when the camera looks along `up`; keep the aim at least 5 degrees off the pole or animate yaw and pitch directly (`look` type `pan`).

Choose the target deliberately: a fixed point (`point`), a slow travel from one detail to another (`line`, `spline`), a fixed direction (`direction`, for a truck that must not turn), angles (`pan`) or the path tangent (`tangent`).

A damped spring `x'' = -w^2 (x - goal) - 2 z w x'` gives the aim inertia. `spring_step` solves it exactly per step.

| Damping ratio z | Overshoot | 2 % settle time |
|---|---|---|
| 1.0 (critical) | 0 | 5.83 / w |
| 0.8 | 1.5 % | about 3.8 / w |
| below 0.6 | above 9 % | reads as a bounce; rarely right for a camera |

Overshoot is `exp(-pi z / sqrt(1 - z^2))`. A spring also lags its goal, so add hold time at the end.

## 8. Handheld

Model each degree of freedom as noise limited to a frequency band, then sum layers.

| Layer | Band (Hz) | Source of the motion |
|---|---|---|
| sway | 0.5 to 1.2 | body balance; most sway power is slow |
| correction | 1.5 to 4 | the operator re-aiming |
| steps | 1.7 to 2.0 | footfalls when walking (vertical), half that sideways |
| tremor | 8 to 12 | physiological hand tremor |

Bands and amplitudes in the presets are starting points tuned by eye. Two facts constrain them: a signal above `fps/2` cannot be represented (at 24 fps, 12 Hz is exactly half the frame rate), so layers starting at or above `fps/3` are dropped and reported; and rotation matters far more on screen than translation, since `shift_px = focal_px * tan(angle)` is independent of distance. 0.1 degrees of yaw on 35 mm at 1920 wide is 3.3 px.

Measured output of the presets at 35 mm, 24 fps, 1920 wide, 20 s, seed 1 (rotation only):

| Preset | RMS shift (px) | Largest step (px/frame) |
|---|---|---|
| tripod-micro | 0.7 | 0.4 |
| steady | 5.9 | 5.0 |
| walking | 13.6 | 13.8 |
| documentary | 17.9 | 17.1 |

## 9. Move specification fields

| Field | Meaning |
|---|---|
| `duration_s`, `fps`, `hold_start_s`, `hold_end_s` | shot length and stillness at either end |
| `lens` | `focal_mm`, optional `focal_end_mm` (interpolated logarithmically) |
| `profile` | `type`, and `ease_in` / `ease_out` for trapezoid |
| `move` | `static`, `line`, `orbit`, `crane`, `spline` |
| `look` | `point`, `line`, `spline`, `direction`, `pan`, `tangent` |
| `look_spring` | `omega` rad/s, `zeta`; smooths the target point, or the aim direction for `direction`, `pan` and `tangent` |
| `roll_deg` | number or `[start, end]` |
| `dolly_zoom` | `subject` point; overrides `lens` after frame 0 |
| `handheld` | `preset` or `layers`, `seed`, `scale`, `reference_focal_mm` |
| `sharp_background` | false skips the distant-point pan limit; list `check_points` or nothing is measured |
| `check_points` | world points whose screen speed is measured |

Yaw 0 in a `pan` looks along -Z; positive yaw turns left.
