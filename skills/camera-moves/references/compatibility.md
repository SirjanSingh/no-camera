# Compatibility

Statuses: `Tested` (run for this release), `Documented, not tested`, `Conceptual`.

| Item | Version | Status | Notes |
|---|---|---|---|
| Python planners, checks, tests | 3.13 on Windows 11 | Tested | standard library only for planners |
| Python 3.10 to 3.12 | | Conceptual | no newer syntax knowingly used |
| Linux and macOS | | Conceptual | paths through `pathlib`; CI workflow targets Ubuntu but had not run when this was written |
| Three.js | 0.188.0 (r188) | Tested | replay, spline parity, rendering |
| playwright-core with installed Chrome, headless, SwiftShader | 1.66.1 | Tested | |
| Microsoft Edge channel | | Documented, not tested | playwright channel `msedge` |
| Node.js | 26 | Tested | older releases with `util.parseArgs` not run |
| Blender, Cycles CPU | 5.3.1 | Tested | scene build, keying, render, `--keep-scene`, `--save-blend` |
| Blender 4.2 LTS | | Documented, not tested | `sensor_fit` and `world_to_camera_view` are in the 4.2 API docs; the script sets `use_nodes` only below 5.0 |
| Remotion with `@remotion/three` | | Conceptual | `applyTrackFrame(camera, track, frame)` |
| GPU rendering (WebGL or Cycles) | | Conceptual | only CPU paths were run |
| Matplotlib, Pillow previews | 3.11.2, 13.0.0 | Tested | |

## Blender 4.x to 5.x

Blender 5.x removed `Action.fcurves`; scripts that edit interpolation through it must use layered actions. `keyframe_insert`, used here, works on both designs. `Material.use_nodes` and `World.use_nodes` are deprecated in 5.x.

## Three.js

`CatmullRomCurve3` defaults, the 200 default for `arcLengthDivisions`, and the vertical `fov` were read in the r188 source and docs. Releases change often; re-run `tests/` after upgrading.
