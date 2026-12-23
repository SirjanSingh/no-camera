#!/usr/bin/env python3
"""Calculators for planning a camera move before building it.

Subcommands:
    pan       how long a pan or tilt must be, or how fast a given one is
    orbit     largest arc for a duration, or duration for an arc, given background depth
    truck     screen speed and parallax of near and far layers during a lateral move
    push      apparent size change of a subject over a push-in or pull-out
    dollyzoom focal length that holds the subject while the camera moves
    spring    settle time and overshoot of a damped follow

Examples:
    python move_calc.py pan --angle 40 --focal 50
    python move_calc.py orbit --duration 4 --focal 50 --radius 3 --background 1
    python move_calc.py truck --speed 0.3 --focal 35 --near 1 --far 8
    python move_calc.py truck --travel 0.7 --duration 5 --focal 35 --near 2 --far 5
    python move_calc.py push --start 3 --end 2 --duration 4
    python move_calc.py dollyzoom --focal 24 --start 2 --end 4
    python move_calc.py spring --omega 6 --zeta 0.8
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_math as cm  # noqa: E402

SECONDS_PER_FRAME_WIDTH = 7.0  # RED's guideline for 24 fps with a 180 degree shutter


def pan_rate_limit(focal_mm, sensor_mm=36.0, seconds_per_width=SECONDS_PER_FRAME_WIDTH):
    """Degrees per second that moves distant detail one frame width in `seconds_per_width`."""
    # the frame-centre image speed in pixels is f_px * omega (radians), so omega = width / (f_px * s)
    return math.degrees(sensor_mm / (focal_mm * seconds_per_width))


def pan_duration(angle_deg, focal_mm, sensor_mm=36.0, profile=None, seconds_per_width=SECONDS_PER_FRAME_WIDTH):
    """Shortest duration for which the peak rate of an eased pan stays inside the limit."""
    return abs(angle_deg) * cm.profile_peak_factor(profile) / pan_rate_limit(focal_mm, sensor_mm, seconds_per_width)


def orbit_background_factor(radius, background):
    """Image rotation of a point `background` metres behind the orbit centre, per unit of orbit angle."""
    if math.isinf(background):
        return 1.0
    return background / (radius + background)


def truck_widths_per_s(speed, distance, focal_mm, sensor_mm=36.0):
    """Lateral camera speed to image speed, for a static point at `distance` near the frame centre."""
    return speed * focal_mm / (distance * sensor_mm)


def _profile(args):
    if args.profile == "trapezoid":
        return {"type": "trapezoid", "ease_in": args.ease_in, "ease_out": args.ease_out}
    return {"type": args.profile}


def run(args):
    if args.command == "pan":
        profile = _profile(args)
        out = {"limit_deg_per_s": pan_rate_limit(args.focal, args.sensor, args.seconds_per_width),
               "peak_over_average": cm.profile_peak_factor(profile),
               "min_duration_s": pan_duration(args.angle, args.focal, args.sensor, profile, args.seconds_per_width)}
        if args.duration:
            peak = abs(args.angle) / args.duration * cm.profile_peak_factor(profile)
            out["peak_deg_per_s"] = peak
            out["peak_seconds_per_frame_width"] = math.degrees(args.sensor / (args.focal * peak))
    elif args.command == "orbit":
        profile = _profile(args)
        factor = orbit_background_factor(args.radius, args.background)
        limit = pan_rate_limit(args.focal, args.sensor, args.seconds_per_width)
        out = {"background_factor": factor, "max_orbit_deg_per_s": limit / factor}
        if args.duration:
            out["max_arc_deg"] = limit / factor * args.duration / cm.profile_peak_factor(profile)
        if args.angle:
            out["min_duration_s"] = abs(args.angle) * cm.profile_peak_factor(profile) * factor / limit
    elif args.command == "truck":
        limit = args.near * args.sensor / (args.focal * args.seconds_per_width)
        if args.travel:
            factor = cm.profile_peak_factor(_profile(args))
            minimum = args.travel * factor / limit
            speed = args.travel * factor / (args.duration or minimum)
        elif args.speed:
            speed = args.speed
        else:
            raise ValueError("truck needs --speed (peak) or --travel")
        near = truck_widths_per_s(speed, args.near, args.focal, args.sensor)
        far = truck_widths_per_s(speed, args.far, args.focal, args.sensor)
        out = {"peak_speed_m_s": speed, "near_widths_per_s": near, "far_widths_per_s": far, "parallax_ratio": args.far / args.near,
               "near_seconds_per_width": 1 / near, "far_seconds_per_width": 1 / far,
               "max_speed_m_s_for_near": limit}
        if args.travel:
            out["min_duration_s_for_near"] = minimum
    elif args.command == "push":
        ratio = args.start / args.end
        out = {"size_change_ratio": ratio, "travel_m": args.start - args.end,
               "average_ratio_per_s": ratio ** (1 / args.duration),
               "average_speed_m_s": abs(args.start - args.end) / args.duration,
               "peak_speed_m_s": abs(args.start - args.end) / args.duration * cm.profile_peak_factor(_profile(args))}
    elif args.command == "dollyzoom":
        end = cm.dolly_zoom_focal(args.focal, args.start, args.end)
        out = {"focal_start_mm": args.focal, "focal_end_mm": end,
               "horizontal_fov_start_deg": cm.horizontal_fov(args.focal, args.sensor),
               "horizontal_fov_end_deg": cm.horizontal_fov(end, args.sensor),
               "subject_plane_width_m": args.sensor / args.focal * args.start}
    else:
        out = {"settle_2pct_s": cm.settle_time(args.omega, args.zeta, 0.02),
               "settle_5pct_s": cm.settle_time(args.omega, args.zeta, 0.05),
               "overshoot_percent": 100 * cm.overshoot_fraction(args.zeta)}
    return {key: round(value, 4) for key, value in out.items()}


def positive(text):
    value = float(text)
    if not value > 0:
        raise argparse.ArgumentTypeError(f"must be positive, got {text}")
    return value


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest="command", required=True)

    def common(p, lens=True):
        if lens:
            p.add_argument("--focal", type=positive, required=True, help="mm")
            p.add_argument("--sensor", type=positive, default=36.0, help="sensor width, mm")
            p.add_argument("--seconds-per-width", type=positive, default=SECONDS_PER_FRAME_WIDTH)

    def eased(p):
        p.add_argument("--profile", default="minjerk",
                       choices=["linear", "smoothstep", "minjerk", "sine", "trapezoid"])
        p.add_argument("--ease-in", type=float, default=0.25)
        p.add_argument("--ease-out", type=float, default=0.35)

    p = subs.add_parser("pan")
    common(p)
    eased(p)
    p.add_argument("--angle", type=float, required=True, help="degrees")
    p.add_argument("--duration", type=positive, help="seconds, to report the resulting rate")
    p = subs.add_parser("orbit")
    common(p)
    eased(p)
    p.add_argument("--radius", type=positive, required=True, help="camera to subject, m")
    p.add_argument("--background", type=positive, default=math.inf, help="metres behind the subject")
    p.add_argument("--duration", type=positive)
    p.add_argument("--angle", type=float)
    p = subs.add_parser("truck")
    common(p)
    eased(p)
    p.add_argument("--speed", type=positive, help="peak speed, m/s")
    p.add_argument("--travel", type=positive, help="distance, m, instead of --speed: reports the shortest duration")
    p.add_argument("--duration", type=positive, help="moving time in seconds, with --travel")
    p.add_argument("--near", type=positive, required=True, help="near layer distance, m")
    p.add_argument("--far", type=positive, required=True, help="far layer distance, m")
    p = subs.add_parser("push")
    eased(p)
    p.add_argument("--start", type=positive, required=True, help="start distance to subject, m")
    p.add_argument("--end", type=positive, required=True, help="end distance, m")
    p.add_argument("--duration", type=positive, required=True)
    p = subs.add_parser("dollyzoom")
    common(p)
    p.add_argument("--start", type=positive, required=True)
    p.add_argument("--end", type=positive, required=True)
    p = subs.add_parser("spring")
    p.add_argument("--omega", type=positive, required=True, help="natural frequency, rad/s")
    p.add_argument("--zeta", type=positive, default=1.0, help="damping ratio")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        print(json.dumps(run(args), indent=2))
    except ValueError as problem:
        print(f"move_calc: {problem}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
