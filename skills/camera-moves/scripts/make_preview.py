#!/usr/bin/env python3
"""Turn rendered frame folders into a contact sheet or an animated GIF (needs Pillow).

Several folders are shown side by side (GIF) or as rows (sheet), matched by file name.

Examples:
    python make_preview.py sheet out/three out/blender --labels "Three.js" "Blender" -o sheet.jpg
    python make_preview.py gif out/three out/blender --fps 12 --width 480 -o move.gif
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def shared_frames(folders):
    names = None
    for folder in folders:
        found = {p.name for p in Path(folder).glob("*.png")}
        names = found if names is None else names & found
    if not names:
        raise ValueError(f"no PNG frames shared by {', '.join(map(str, folders))}")
    return sorted(names)


def pick(names, count):
    if count >= len(names):
        return names
    return [names[round(i * (len(names) - 1) / (count - 1))] for i in range(count)]


def label(draw_module, image, text):
    draw = draw_module.Draw(image)
    box = draw.textbbox((6, 4), text)
    draw.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill=(0, 0, 0))
    draw.text((6, 4), text, fill=(255, 255, 255))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["sheet", "gif"])
    parser.add_argument("folders", nargs="+")
    parser.add_argument("--labels", nargs="*", default=[])
    parser.add_argument("--width", type=int, default=480, help="GIF total width, or sheet width")
    parser.add_argument("--columns", type=int, default=4, help="frames per row in a sheet")
    parser.add_argument("--fps", type=float, default=12.0, help="GIF playback rate")
    parser.add_argument("--output", "-o", required=True)
    args = parser.parse_args(argv)
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("make_preview: needs Pillow (python -m pip install pillow)", file=sys.stderr)
        return 2
    try:
        names = shared_frames(args.folders)
    except ValueError as problem:
        print(f"make_preview: {problem}", file=sys.stderr)
        return 2
    labels = args.labels + [""] * len(args.folders)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    def load(folder, name, width):
        image = Image.open(Path(folder) / name).convert("RGB")
        return image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)

    if args.mode == "sheet":
        columns = max(2, args.columns)
        chosen = pick(names, columns)
        cell = args.width // columns
        rows = []
        for folder, text in zip(args.folders, labels):
            row = Image.new("RGB", (cell * len(chosen), load(folder, chosen[0], cell).height), "black")
            for x, name in enumerate(chosen):
                tile = load(folder, name, cell - 2)
                label(ImageDraw, tile, (text + "  " if x == 0 and text else "") + f"f{int(name[6:-4])}")
                row.paste(tile, (x * cell, 0))
            rows.append(row)
        sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows) + 2 * (len(rows) - 1)), "white")
        y = 0
        for row in rows:
            sheet.paste(row, (0, y))
            y += row.height + 2
        sheet.save(args.output, quality=88)
    else:
        cell = args.width // len(args.folders)
        images = []
        for name in names:
            tiles = [load(folder, name, cell) for folder in args.folders]
            canvas = Image.new("RGB", (cell * len(tiles), tiles[0].height), "black")
            for x, (tile, text) in enumerate(zip(tiles, labels)):
                if text:
                    label(ImageDraw, tile, text)
                canvas.paste(tile, (x * cell, 0))
            images.append(canvas.quantize(colors=96, method=Image.MEDIANCUT, dither=Image.NONE))
        images[0].save(args.output, save_all=True, append_images=images[1:], loop=0,
                       duration=round(1000 / args.fps), optimize=True)
    print(f"wrote {args.output} ({Path(args.output).stat().st_size // 1024} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
