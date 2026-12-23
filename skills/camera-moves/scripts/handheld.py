#!/usr/bin/env python3
"""Layered, band-limited camera shake: seeded, deterministic, frame rate aware.

Each layer is a sum of sinusoids with random frequencies inside its band and random phases, scaled so
that the layer's RMS over a long take equals the requested value. Unlike raw random jitter it has no
energy outside the band, so nothing strobes at half the frame rate.

Examples:
    python handheld.py --preset steady --fps 24 --duration 4 --focal 35 --width 1920
    python handheld.py --preset walking --fps 24 --duration 3 --seed 4 --output shake.json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_math as cm  # noqa: E402

PRESET_FILE = Path(__file__).resolve().parent.parent / "templates" / "handheld-presets.json"
CHANNELS = ("pitch_deg", "yaw_deg", "roll_deg", "x_mm", "y_mm", "z_mm")
SINES_PER_LAYER = 12


def load_presets(path=PRESET_FILE):
    return json.loads(Path(path).read_text(encoding="utf-8"))["presets"]


class Shake:
    """Evaluate shake offsets at any time t (seconds). Same seed, same motion."""

    def __init__(self, layers, fps, seed=1, scale=1.0, max_fraction_of_fps=1 / 3):
        limit = fps * max_fraction_of_fps
        self.skipped = []
        self.parts = {c: [] for c in CHANNELS}
        rng = random.Random(seed)
        for layer in layers:
            low, high = float(layer["band_hz"][0]), float(layer["band_hz"][1])
            if not 0 < low <= high:
                raise ValueError(f"layer {layer.get('name')}: band_hz must be [low, high] with 0 < low <= high")
            unknown = set(layer.get("rms", {})) - set(CHANNELS)
            if unknown:
                raise ValueError(f"layer {layer.get('name')}: unknown channels {sorted(unknown)}")
            usable = min(high, limit)
            if low >= limit:
                self.skipped.append(layer.get("name", "layer"))
            for channel in CHANNELS:
                rms = float(layer.get("rms", {}).get(channel, 0.0)) * scale
                # Draw the random numbers even when skipped, so other layers do not change with fps.
                draws = [(rng.random(), rng.random()) for _ in range(SINES_PER_LAYER)]
                if rms == 0.0 or low >= limit:
                    continue
                amplitude = rms * math.sqrt(2.0 / SINES_PER_LAYER)
                for k, (jitter, phase) in enumerate(draws):
                    # one sinusoid per equal slice of the band, so the spectrum has no large gaps
                    hz = low + (usable - low) * (k + jitter) / SINES_PER_LAYER
                    self.parts[channel].append((amplitude, 2 * math.pi * hz, 2 * math.pi * phase))

    def at(self, t):
        return {c: sum(a * math.sin(w * t + p) for a, w, p in self.parts[c]) for c in CHANNELS}


def shake_from_spec(spec, fps, focal_mm=None):
    """Build a Shake from {"preset": name} or {"layers": [...]} plus seed, scale, reference_focal_mm."""
    if "layers" in spec:
        layers, reference = spec["layers"], spec.get("reference_focal_mm")
    else:
        presets = load_presets()
        name = spec.get("preset")
        if name not in presets:
            raise ValueError(f"unknown handheld preset {name!r}; choose from {sorted(presets)}")
        layers, reference = presets[name]["layers"], spec.get("reference_focal_mm")
    scale = float(spec.get("scale", 1.0))
    if reference and focal_mm:
        # keep the on-screen shake of the reference lens on a longer or shorter one
        rotation = float(reference) / focal_mm
        layers = [dict(layer, rms={c: v * (rotation if c.endswith("_deg") else 1.0)
                                   for c, v in layer.get("rms", {}).items()}) for layer in layers]
    return Shake(layers, fps, seed=int(spec.get("seed", 1)), scale=scale)


def apply_to_pose(position, quaternion, offsets):
    """Apply shake in camera space: translation in mm along camera axes, then pitch, yaw, roll."""
    move = (offsets["x_mm"] / 1000.0, offsets["y_mm"] / 1000.0, offsets["z_mm"] / 1000.0)
    position = cm.add(position, cm.quat_rotate(quaternion, move))
    for axis, key in (((1, 0, 0), "pitch_deg"), ((0, 1, 0), "yaw_deg"), ((0, 0, 1), "roll_deg")):
        quaternion = cm.quat_mul(quaternion, cm.quat_axis_angle(axis, offsets[key]))
    return position, quaternion


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--preset", default="steady", help="name in templates/handheld-presets.json")
    parser.add_argument("--list", action="store_true", help="list presets and exit")
    parser.add_argument("--fps", type=float, default=24.0)
    parser.add_argument("--duration", type=float, default=4.0, help="seconds")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--scale", type=float, default=1.0, help="multiplies every amplitude")
    parser.add_argument("--focal", type=float, default=35.0, help="mm, for the on-screen estimate")
    parser.add_argument("--sensor-width", type=float, default=36.0)
    parser.add_argument("--width", type=int, default=1920, help="output width in pixels")
    parser.add_argument("--output", "-o", help="write per-frame offsets as JSON")
    args = parser.parse_args(argv)
    try:
        if args.list:
            for name, preset in load_presets().items():
                print(f"{name:16s} {preset['use']}")
            return 0
        if args.fps <= 0 or args.duration <= 0:
            raise ValueError("--fps and --duration must be positive")
        shake = shake_from_spec({"preset": args.preset, "seed": args.seed, "scale": args.scale}, args.fps)
    except (ValueError, OSError) as problem:
        print(f"handheld: {problem}", file=sys.stderr)
        return 2
    frames = [shake.at(i / args.fps) for i in range(int(round(args.duration * args.fps)) + 1)]
    f_px = cm.focal_pixels(args.focal, args.width, args.sensor_width)
    px = [(f_px * math.tan(math.radians(o["yaw_deg"])), f_px * math.tan(math.radians(o["pitch_deg"])))
          for o in frames]
    steps = [math.dist(a, b) for a, b in zip(px, px[1:])]
    summary = {
        "preset": args.preset, "seed": args.seed, "frames": len(frames),
        "rotation_screen_rms_px": round(math.sqrt(sum(x * x + y * y for x, y in px) / len(px)), 2),
        "rotation_screen_max_px": round(max(math.hypot(x, y) for x, y in px), 2),
        "max_px_per_frame": round(max(steps, default=0.0), 2),
        "layers_dropped_above_fps_limit": shake.skipped,
    }
    print(json.dumps(summary, indent=2))
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(
            json.dumps({"fps": args.fps, "seed": args.seed, "frames": frames}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
