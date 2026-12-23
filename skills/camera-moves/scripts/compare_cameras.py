#!/usr/bin/env python3
"""Check that two renderers saw the same camera: compare projected landmark pixels.

Each input is the --landmarks file written by render_threejs.mjs or blender_render_track.py. With
--track and --scene the analytic pinhole projection is compared as well. Exit 1 when the largest
error exceeds --tolerance pixels.

Example:
    python compare_cameras.py three.landmarks.json blender.landmarks.json --track t.json --scene s.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_math as cm  # noqa: E402


def analytic(track, scene, frames, width, height):
    out = {}
    for key in frames:
        f = track["frames"][int(key)]
        out[key] = [cm.project(p, f["position"], f["quaternion"], f["focal_mm"], track["sensor_width_mm"],
                               width, height) for p in scene["landmarks"]]
    return out


def max_error(a, b):
    """Largest distance over shared frames; points behind either camera are ignored."""
    worst, count = 0.0, 0
    for key in sorted(set(a) & set(b), key=int):
        for p, q in zip(a[key], b[key]):
            if p is None or q is None:
                continue
            worst, count = max(worst, math.dist(p, q)), count + 1
    if not count:
        raise ValueError("the two files share no comparable points")
    return worst, count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first")
    parser.add_argument("second")
    parser.add_argument("--track")
    parser.add_argument("--scene")
    parser.add_argument("--tolerance", type=float, default=0.5, help="pixels")
    args = parser.parse_args(argv)
    try:
        a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (args.first, args.second))
        if (a["width"], a["height"]) != (b["width"], b["height"]):
            raise ValueError("the two files were made at different resolutions")
        sets = {a["renderer"]: a["frames"], b["renderer"]: b["frames"]}
        if len(sets) < 2:
            sets = {"first": a["frames"], "second": b["frames"]}
        if args.track and args.scene:
            track = json.loads(Path(args.track).read_text(encoding="utf-8"))
            scene = json.loads(Path(args.scene).read_text(encoding="utf-8"))
            sets["analytic"] = analytic(track, scene, a["frames"], a["width"], a["height"])
        names = list(sets)
        worst = 0.0
        for i, first in enumerate(names):
            for second in names[i + 1:]:
                error, count = max_error(sets[first], sets[second])
                worst = max(worst, error)
                print(f"{first} vs {second}: max {error:.4f} px over {count} points")
    except (OSError, ValueError, KeyError) as problem:
        print(f"compare_cameras: {problem}", file=sys.stderr)
        return 2
    ok = worst <= args.tolerance
    print(f"{'OK' if ok else 'FAIL'}: largest error {worst:.4f} px, tolerance {args.tolerance} px")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
