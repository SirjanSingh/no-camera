#!/usr/bin/env python3
"""Plot a camera track: top view of the path, speed, turn rate and screen speed (needs matplotlib).

Example:
    python plot_track.py move.track.json -o move.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_track  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("track")
    parser.add_argument("--output", "-o", required=True)
    args = parser.parse_args(argv)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("plot_track: needs matplotlib (python -m pip install matplotlib)", file=sys.stderr)
        return 2
    try:
        track = json.loads(Path(args.track).read_text(encoding="utf-8"))
        _, series = check_track.analyse(track)
        limit = check_track.load_limits()["max_frame_widths_per_s"]
    except (OSError, ValueError, KeyError) as problem:
        print(f"plot_track: {problem}", file=sys.stderr)
        return 2
    frames = track["frames"]
    t = [(a["t"] + b["t"]) / 2 for a, b in zip(frames, frames[1:])]
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 6), dpi=100)
    top = axes[0][0]
    xs, zs = [f["position"][0] for f in frames], [f["position"][2] for f in frames]
    top.plot(xs, zs, ".", markersize=3)
    top.plot(xs[0], zs[0], "go")
    for f in frames[:: max(1, len(frames) // 8)]:
        dx, dz = f["target"][0] - f["position"][0], f["target"][2] - f["position"][2]
        n = (dx * dx + dz * dz) ** 0.5 or 1
        top.plot([f["position"][0], f["position"][0] + 0.3 * dx / n],
                 [f["position"][2], f["position"][2] + 0.3 * dz / n], color="0.6", linewidth=1)
    top.set_title("top view (start in green, grey = aim)")
    top.set_xlabel("x (m)")
    top.set_ylabel("z (m)")
    top.invert_yaxis()
    top.set_aspect("equal", adjustable="datalim")
    axes[0][1].plot(t, series["speed"])
    axes[0][1].set_title("camera speed (m/s)")
    axes[1][0].plot(t, series["turn"])
    axes[1][0].set_title("pan and tilt rate (deg/s)")
    axes[1][1].plot(t, series["background_widths"], label="distant point")
    if any(series["point_widths"]):
        axes[1][1].plot(t, series["point_widths"], label="fastest check point")
    axes[1][1].axhline(limit, color="red", linestyle="--", label="1 width in 7 s")
    axes[1][1].set_title("screen speed (frame widths/s)")
    axes[1][1].legend(fontsize=8)
    for ax in (axes[0][1], axes[1][0], axes[1][1]):
        ax.set_xlabel("seconds")
        ax.set_ylim(bottom=0)
    fig.suptitle(track["name"])
    fig.tight_layout()
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output)
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
