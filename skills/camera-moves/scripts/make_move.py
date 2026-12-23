#!/usr/bin/env python3
"""Turn a move specification (JSON) into a per-frame camera track both renderers can replay.

A track lists position, quaternion, look-at target and focal length for every frame, in a Y-up
world. render_threejs.mjs and blender_render_track.py replay it without re-deriving anything, so the
two renders share one camera.

Examples:
    python make_move.py templates/moves/push-in.json --output push-in.track.json
    python make_move.py spec.json --output spec.track.json --fps 30
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_math as cm  # noqa: E402
import handheld  # noqa: E402

SPEC_KEYS = {"$schema", "name", "intent", "fps", "duration_s", "hold_start_s", "hold_end_s", "resolution",
             "sensor_width_mm", "lens", "profile", "move", "look", "look_spring", "roll_deg", "dolly_zoom",
             "handheld", "sharp_background", "check_points"}
MOVE_KEYS = {
    "static": ({"position"}, set()),
    "line": ({"start", "end"}, {"constant_growth_about"}),
    "orbit": ({"center", "radius", "azimuth_deg"}, {"radius_end", "height"}),
    "crane": ({"pivot", "arm_length", "boom_deg"}, {"swing_deg"}),
    "spline": ({"points"}, {"curve", "closed"}),
}
LOOK_KEYS = {
    "point": ({"target"}, set()),
    "line": ({"start", "end"}, set()),
    "spline": ({"points"}, {"curve"}),
    "direction": ({"direction"}, set()),
    "pan": ({"yaw_deg"}, {"pitch_deg"}),
    "tangent": (set(), set()),
}
RELATIVE_LOOKS = {"direction", "pan", "tangent"}


def _check_keys(block, table, what):
    kind = block.get("type")
    if kind not in table:
        raise ValueError(f"{what}.type must be one of {sorted(table)}, not {kind!r}")
    required, optional = table[kind]
    missing = required - set(block)
    unknown = set(block) - required - optional - {"type"}
    if missing or unknown:
        raise ValueError(f"{what} '{kind}': missing {sorted(missing)}, unknown {sorted(unknown)}")
    return kind


def _pair(value):
    if isinstance(value, (int, float)):
        return (float(value), float(value))
    return (float(value[0]), float(value[1]))


def position_function(move):
    """Return f(u) giving the camera position at fraction u of the move."""
    kind = _check_keys(move, MOVE_KEYS, "move")
    if kind == "static":
        p = tuple(move["position"])
        return lambda u: p
    if kind == "line":
        start, end = tuple(move["start"]), tuple(move["end"])
        about = move.get("constant_growth_about")
        if about is None:
            return lambda u: cm.lerp3(start, end, u)
        d0, d1 = cm.length(cm.sub(start, about)), cm.length(cm.sub(end, about))
        if abs(d1 - d0) < 1e-9:
            raise ValueError("constant_growth_about needs start and end at different distances")
        # distance to the subject changes geometrically, so its apparent size grows at a steady rate
        return lambda u: cm.lerp3(start, end, (cm.log_lerp(d0, d1, u) - d0) / (d1 - d0))
    if kind == "orbit":
        a0, a1 = _pair(move["azimuth_deg"])
        h0, h1 = _pair(move.get("height", 0.0))
        r0, r1 = float(move["radius"]), float(move.get("radius_end", move["radius"]))
        return lambda u: cm.orbit_point(move["center"], cm.lerp(r0, r1, u), cm.lerp(a0, a1, u), cm.lerp(h0, h1, u))
    if kind == "crane":
        s0, s1 = _pair(move.get("swing_deg", 0.0))
        b0, b1 = _pair(move["boom_deg"])
        return lambda u: cm.crane_point(move["pivot"], float(move["arm_length"]), cm.lerp(s0, s1, u),
                                        cm.lerp(b0, b1, u))
    curve = cm.CatmullRom(move["points"], move.get("curve", "centripetal"), bool(move.get("closed", False)))
    return cm.ArcLength(curve.point).point_at


def target_function(look, position_at):
    kind = _check_keys(look, LOOK_KEYS, "look")
    if kind == "point":
        t = tuple(look["target"])
        return lambda u: t
    if kind == "line":
        return lambda u: cm.lerp3(look["start"], look["end"], u)
    if kind == "spline":
        return cm.ArcLength(cm.CatmullRom(look["points"], look.get("curve", "centripetal")).point).point_at
    if kind == "direction":
        d = cm.norm(look["direction"])
        return lambda u: cm.add(position_at(u), d)
    if kind == "pan":
        y0, y1 = _pair(look["yaw_deg"])
        p0, p1 = _pair(look.get("pitch_deg", 0.0))

        def aim(u):
            yaw, pitch = math.radians(cm.lerp(y0, y1, u)), math.radians(cm.lerp(p0, p1, u))
            # yaw 0 looks along -Z, positive yaw turns left (anticlockwise seen from above)
            d = (-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))
            return cm.add(position_at(u), d)

        return aim

    def along(u, e=1e-3):
        a, b = position_at(max(0.0, u - e)), position_at(min(1.0, u + e))
        return cm.add(position_at(u), cm.norm(cm.sub(b, a)))

    return along


def build_track(spec, fps=None):
    unknown = set(spec) - SPEC_KEYS
    if unknown:
        raise ValueError(f"unknown keys in spec: {sorted(unknown)}")
    for key in ("duration_s", "move", "look"):
        if key not in spec:
            raise ValueError(f"spec needs '{key}'")
    fps = float(fps or spec.get("fps", 24))
    duration = float(spec["duration_s"])
    head, tail = float(spec.get("hold_start_s", 0.0)), float(spec.get("hold_end_s", 0.0))
    if fps <= 0 or duration <= 0 or head < 0 or tail < 0:
        raise ValueError("fps and duration_s must be positive; holds must not be negative")
    travel = duration - head - tail
    if travel <= 0:
        raise ValueError("hold_start_s + hold_end_s must be shorter than duration_s")
    width, height = spec.get("resolution", [1920, 1080])
    sensor = float(spec.get("sensor_width_mm", 36.0))
    lens = spec.get("lens", {"focal_mm": 35})
    f0 = float(lens["focal_mm"])
    f1 = float(lens.get("focal_end_mm", f0))
    profile = spec.get("profile", {"type": "minjerk"})
    position_at = position_function(spec["move"])
    target_at = target_function(spec["look"], position_at)
    roll0, roll1 = _pair(spec.get("roll_deg", 0.0))
    zoom = spec.get("dolly_zoom")
    spring = spec.get("look_spring")
    shake = None
    if spec.get("handheld"):
        shake = handheld.shake_from_spec(spec["handheld"], fps, f0)

    frames, state, previous_goal = [], None, None
    count = int(round(duration * fps))  # frame 0 .. count-1; duration_s * fps frames
    if count < 2:
        raise ValueError("the move is shorter than two frames")
    last_time = (count - 1) / fps
    for i in range(count):
        t = i / fps
        span = last_time - head - tail
        u = cm.profile_position((t - head) / span if span > 0 else 1.0, profile)
        position = position_at(u)
        goal = target_at(u)
        target = goal
        if spring:
            omega, zeta = float(spring["omega"]), float(spring.get("zeta", 1.0))
            # direction, pan and tangent aim relative to the camera: spring the direction, not a world
            # point that travels with it, or a truck with a fixed axis would be made to turn
            origin = position if spec["look"]["type"] in RELATIVE_LOOKS else (0.0, 0.0, 0.0)
            goal = cm.sub(goal, origin)
            if state is None:
                state = [(c, 0.0) for c in goal]
            else:
                # sub-step and interpolate the goal so the result does not depend much on fps
                steps = max(1, int(math.ceil(240.0 / fps)))
                for k in range(1, steps + 1):
                    between = cm.lerp3(previous_goal, goal, (k - 0.5) / steps)
                    state = [cm.spring_step(x, v, g, omega, zeta, 1.0 / fps / steps)
                             for (x, v), g in zip(state, between)]
            previous_goal = goal
            target = cm.add(tuple(x for x, _ in state), origin)
        focal = cm.log_lerp(f0, f1, u)
        if zoom:
            subject = zoom["subject"]
            focal = cm.dolly_zoom_focal(f0, cm.length(cm.sub(position_at(0.0), subject)),
                                        cm.length(cm.sub(position, subject)))
        quaternion = cm.quat_from_basis(*cm.look_basis(position, target, cm.lerp(roll0, roll1, u)))
        if shake:
            position, quaternion = handheld.apply_to_pose(position, quaternion, shake.at(t))
        # q and -q are the same rotation; keep one sign so sub-frame interpolation takes the short way
        if frames and sum(a * b for a, b in zip(quaternion, frames[-1]["quaternion"])) < 0:
            quaternion = tuple(-c for c in quaternion)
        frames.append({
            "frame": i, "t": round(t, 6),
            "position": [round(c, 6) for c in position],
            "quaternion": [round(c, 8) for c in quaternion],
            "target": [round(c, 6) for c in target],
            "focal_mm": round(focal, 5),
        })
    track = {
        "format": "camera-track/1", "name": spec.get("name", "move"), "intent": spec.get("intent", ""),
        "fps": fps, "resolution": [width, height], "sensor_width_mm": sensor,
        "up_axis": "Y", "sharp_background": bool(spec.get("sharp_background", True)),
        "check_points": spec.get("check_points", []), "handheld": bool(shake), "dolly_zoom": bool(zoom), "frames": frames,
    }
    return track


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spec", help="move specification JSON (see templates/moves/)")
    parser.add_argument("--output", "-o", help="track JSON to write; default prints a summary only")
    parser.add_argument("--fps", type=float, help="override the spec frame rate")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        track = build_track(spec, args.fps)
    except (OSError, ValueError, KeyError, TypeError) as problem:
        print(f"make_move: {args.spec}: {problem}", file=sys.stderr)
        return 2
    frames = track["frames"]
    travel = sum(math.dist(a["position"], b["position"]) for a, b in zip(frames, frames[1:]))
    print(f"{track['name']}: {len(frames)} frames at {track['fps']:g} fps, camera travels {travel:.3f} m, "
          f"lens {frames[0]['focal_mm']:.1f} to {frames[-1]['focal_mm']:.1f} mm")
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(track, separators=(",", ":")), encoding="utf-8")
        print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
