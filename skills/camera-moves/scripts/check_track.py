#!/usr/bin/env python3
"""Measure a camera track and compare it with limits: screen speed, roll, settle, judder risks.

Exit code 0 when every limit holds, 1 when any is exceeded, 2 on bad input.

Examples:
    python check_track.py push-in.track.json
    python check_track.py orbit.track.json --soft-background --json
    python check_track.py whip.track.json --allow-fast-pan --no-settle
    python check_track.py web-60fps.track.json --seconds-per-width 4
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_math as cm  # noqa: E402

LIMIT_FILE = Path(__file__).resolve().parent.parent / "templates" / "comfort-limits.json"


def load_limits(path=LIMIT_FILE):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {key: entry["value"] for key, entry in data["limits"].items()}


def horizon_roll(quaternion):
    """Tilt of the horizon in the picture, degrees. A level pan or tilt leaves it at zero."""
    right = cm.quat_rotate(quaternion, (1.0, 0.0, 0.0))
    upward = cm.quat_rotate(quaternion, (0.0, 1.0, 0.0))
    return math.degrees(math.atan2(right[1], upward[1]))


def analyse(track, points=None):
    """Return per-frame series and peak values for a camera-track/1 document."""
    if track.get("format") != "camera-track/1":
        raise ValueError("not a camera-track/1 file (make one with make_move.py)")
    frames, fps = track["frames"], float(track["fps"])
    if len(frames) < 3:
        raise ValueError("need at least three frames")
    width, height = track["resolution"]
    sensor = track["sensor_width_mm"]
    points = points if points is not None else track.get("check_points", [])
    speed, turn, roll_rate, pan_widths, point_widths, zoom_rate = [], [], [], [], [], []
    for a, b in zip(frames, frames[1:]):
        speed.append(math.dist(a["position"], b["position"]) * fps)
        pitch, yaw, _ = cm.rotation_between(a["quaternion"], b["quaternion"])
        rate = math.hypot(pitch, yaw) * fps
        turn.append(rate)
        change = (horizon_roll(b["quaternion"]) - horizon_roll(a["quaternion"]) + 180) % 360 - 180
        roll_rate.append(abs(change) * fps)
        f_px = cm.focal_pixels((a["focal_mm"] + b["focal_mm"]) / 2, width, sensor)
        # image speed of an infinitely distant point at the frame centre, caused by rotation alone
        pan_widths.append(f_px * math.tan(math.radians(rate / fps)) * fps / width)
        worst = 0.0
        for p in points:
            pa = cm.project(p, a["position"], a["quaternion"], a["focal_mm"], sensor, width, height)
            pb = cm.project(p, b["position"], b["quaternion"], b["focal_mm"], sensor, width, height)
            if pa and pb and all(0 <= q[0] <= width and 0 <= q[1] <= height for q in (pa, pb)):
                worst = max(worst, math.dist(pa, pb) * fps / width)
        point_widths.append(worst)
        zoom_rate.append(abs(math.log(b["focal_mm"] / a["focal_mm"])) * fps)
    accel = [abs(b - a) * fps for a, b in zip(speed, speed[1:])]
    jerk = [abs(b - a) * fps for a, b in zip(accel, accel[1:])]
    seconds = len(frames) / fps
    metrics = {
        "duration_s": round(seconds, 3),
        "path_length_m": round(sum(speed) / fps, 4),
        "peak_speed_m_s": round(max(speed), 4),
        "peak_accel_m_s2": round(max(accel), 4),
        "peak_jerk_m_s3": round(max(jerk, default=0.0), 4),
        "peak_pan_tilt_deg_s": round(max(turn), 3),
        "peak_roll_deg_s": round(max(roll_rate), 3),
        "peak_background_widths_s": round(max(pan_widths), 4),
        "peak_point_widths_s": round(max(point_widths), 4),
        "peak_zoom_ratio_per_s": round(math.exp(max(zoom_rate)), 4),
        "start_speed_m_s": round(speed[0], 4),
        "end_speed_m_s": round(speed[-1], 4),
        "end_turn_deg_s": round(turn[-1], 3),
    }
    series = {"speed": speed, "turn": turn, "background_widths": pan_widths, "point_widths": point_widths}
    return metrics, series


def judge(metrics, limits, sharp_background=True, allow_fast_pan=False, require_settle=True, check_zoom=True):
    """Return a list of human readable violations."""
    found = []

    def over(key, limit_key, advice):
        if metrics[key] > limits[limit_key]:
            found.append(f"{key} = {metrics[key]} exceeds {limits[limit_key]:.4g}: {advice}")

    if not allow_fast_pan:
        if sharp_background:
            over("peak_background_widths_s", "max_frame_widths_per_s",
                 "slow the turn, lengthen the shot, use a wider lens or soften the background")
        over("peak_point_widths_s", "max_frame_widths_per_s",
             "a tracked point crosses the frame too fast; reduce travel or move it farther away")
    over("peak_roll_deg_s", "max_roll_deg_per_s", "reduce roll unless disorientation is the point")
    if check_zoom:
        over("peak_zoom_ratio_per_s", "max_zoom_ratio_per_s", "zoom over a longer time")
    if require_settle:
        over("end_speed_m_s", "max_end_speed_m_s", "add ease_out or hold_end_s so the camera arrives")
        over("end_turn_deg_s", "max_end_turn_deg_per_s", "let the aim settle before the cut")
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("track", help="camera-track/1 JSON from make_move.py")
    parser.add_argument("--limits", default=str(LIMIT_FILE), help="limits JSON")
    parser.add_argument("--seconds-per-width", type=float,
                        help="replace the 7 s per frame width limit, which assumes 24 fps and a 180 degree shutter")
    parser.add_argument("--soft-background", action="store_true",
                        help="background is defocused or featureless: skip the distant-point pan limit")
    parser.add_argument("--allow-fast-pan", action="store_true", help="for whip pans; skip screen speed limits")
    parser.add_argument("--no-settle", action="store_true", help="the shot cuts while still moving")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        track = json.loads(Path(args.track).read_text(encoding="utf-8"))
        limits = load_limits(args.limits)
        if args.seconds_per_width is not None:
            if not args.seconds_per_width > 0:
                raise ValueError("--seconds-per-width must be positive")
            limits["max_frame_widths_per_s"] = 1.0 / args.seconds_per_width
        metrics, _ = analyse(track)
    except (OSError, ValueError, KeyError) as problem:
        print(f"check_track: {problem}", file=sys.stderr)
        return 2
    sharp = track.get("sharp_background", True) and not args.soft_background
    # shake never comes to rest, and a dolly zoom is meant to zoom fast: skip those two limits for them
    settle = not args.no_settle and not track.get("handheld")
    violations = judge(metrics, limits, sharp, args.allow_fast_pan, settle, not track.get("dolly_zoom"))
    notes = []
    if not args.allow_fast_pan and not sharp and metrics["peak_point_widths_s"] == 0:
        notes.append("screen speed was not checked: the distant-point limit is off and no check point moved in "
                     "frame; add check_points on background and foreground detail")
    if args.json:
        print(json.dumps({"metrics": metrics, "violations": violations, "notes": notes, "ok": not violations},
                         indent=2))
    else:
        for key, value in metrics.items():
            print(f"{key:28s} {value}")
        for line in violations:
            print(f"FAIL {line}")
        for line in notes:
            print(f"NOTE {line}")
        print("OK" if not violations else f"{len(violations)} limit(s) exceeded")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
