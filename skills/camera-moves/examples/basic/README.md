# Basic: a push-in that lands

A 4 s push on a 50 mm lens: camera from 3.4 m to 2.5 m, apparent size of the product growing at a steady rate, short ease in, long ease out, half a second of hold.

Run from the repository root (Python only; the plot needs matplotlib):

```bash
python scripts/make_move.py examples/basic/push-in.json -o out/push-in.track.json
python scripts/check_track.py out/push-in.track.json
python scripts/plot_track.py out/push-in.track.json -o out/push-in-curves.png
```

Expected: 96 frames, 0.912 m of travel, peak speed 0.459 m/s, end speed 0, and `OK`.

![Top view, speed, turn rate and screen speed of the push-in](../../assets/previews/push-in-curves.png)

Try: set `ease_out` to 0.1 and run again to see the hard stop in the speed curve.

Status: Tested with Python 3.13 and matplotlib 3.11.2.
