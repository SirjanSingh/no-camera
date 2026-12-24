#!/usr/bin/env python3
"""Checks a finished 9:16 or 4:5 video and makes a contact sheet of it. Needs ffmpeg and Python 3.9+, nothing else.

    python3 check.py <video> [--sheet out.jpg] [--frames 8] [--loop]

Prints one line per check. Exits 1 if anything FAILs, 2 if the video can't be read.
"""
import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

# The part of a 1080x1920 frame that Instagram's own buttons and text leave uncovered (approximate).
SAFE = {'top': 220, 'bottom': 1500, 'side': 100}
FROZEN_SECONDS = 1.0
BLACK_SECONDS = 0.1
LOOP_SSIM = 0.90


def ffmpeg_log(*args):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *map(str, args)], capture_output=True, text=True, errors='replace')
    if r.returncode:
        sys.exit(f'ffmpeg failed:\n{r.stderr[-1500:]}')
    return r.stderr


def probe(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video)],
                       capture_output=True, text=True)
    if r.returncode:
        print(f'cannot read {video}: {r.stderr.strip()}')
        sys.exit(2)
    data = json.loads(r.stdout)
    picture = next((s for s in data['streams'] if s['codec_type'] == 'video'), None)
    if not picture:
        print(f'{video} has no picture')
        sys.exit(2)
    return picture, any(s['codec_type'] == 'audio' for s in data['streams']), float(data['format']['duration'])


def still_stretches(video, seconds):
    """(start, end) of every stretch where the picture stops moving; end is None if it runs to the last frame"""
    log = ffmpeg_log('-i', video, '-vf', f'freezedetect=n=-60dB:d={seconds}', '-an', '-f', 'null', '-')
    starts = [float(x) for x in re.findall(r'freeze_start: ([\d.]+)', log)]
    ends = [float(x) for x in re.findall(r'freeze_end: ([\d.]+)', log)]
    return [(s, ends[i] if i < len(ends) else None) for i, s in enumerate(starts)]


def black_stretches(video, seconds):
    log = ffmpeg_log('-i', video, '-vf', f'blackdetect=d={seconds}:pix_th=0.08:pic_th=0.9999', '-an', '-f', 'null', '-')
    return [(float(a), float(b)) for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', log)]


def loudness(video):
    log = ffmpeg_log('-i', video, '-vn', '-af', 'loudnorm=print_format=json', '-f', 'null', '-')
    stats = json.loads(log[log.rindex('{'):log.rindex('}') + 1])
    return float(stats['input_i']), float(stats['input_tp'])


def loop_similarity(video):
    """SSIM between the first and the last frame, 1.0 = identical"""
    graph = '[0:v]trim=end_frame=1,setpts=0[a];[1:v]reverse,trim=end_frame=1,setpts=0[b];[a][b]ssim'
    log = ffmpeg_log('-i', video, '-sseof', '-0.5', '-i', video, '-filter_complex', graph, '-an', '-f', 'null', '-')
    return float(re.search(r'All:([\d.]+)', log).group(1))


def sheet(video, out, duration, count, mark_safe):
    """mark_safe draws the safe area, which only means something on a 9:16 video"""
    k = 270 / 1080
    safe = (f'drawbox=x={SAFE["side"] * k:.0f}:y={SAFE["top"] * k:.0f}:w={(1080 - 2 * SAFE["side"]) * k:.0f}:'
            f'h={(SAFE["bottom"] - SAFE["top"]) * k:.0f}:color=red@0.8:t=2')
    fit = 'scale=270:480:force_original_aspect_ratio=decrease,pad=270:480:(ow-iw)/2:(oh-ih)/2'
    ffmpeg_log('-y', '-i', video, '-vf', f'fps={count / duration:.6f},{fit},{safe if mark_safe else "null"},tile={count}x1', '-frames:v', '1', out)


def main():
    ap = argparse.ArgumentParser(description='Check a finished vertical video.')
    ap.add_argument('video', type=Path)
    ap.add_argument('--sheet', type=Path, help='contact sheet path (default: next to the video)')
    ap.add_argument('--frames', type=int, default=8, help='frames on the contact sheet')
    ap.add_argument('--loop', action='store_true', help='also check that the last frame meets the first')
    a = ap.parse_args()

    failed = False

    def say(level, text):
        nonlocal failed
        failed |= level == 'FAIL'
        print(f'{level:<4}  {text}')

    picture, has_sound, duration = probe(a.video)
    w, h = picture['width'], picture['height']
    shape = {(9, 16): '9:16, for Reels and Shorts', (4, 5): '4:5, for the feed'}.get((w // math.gcd(w, h), h // math.gcd(w, h)))
    say('ok' if shape and w >= 1080 else 'FAIL', f'size {w}x{h} ({shape or "neither 9:16 nor 4:5"}), want at least 1080 wide')
    reel = w * 16 == h * 9
    say('ok' if picture.get('pix_fmt') == 'yuv420p' else 'FAIL', f'pixel format {picture.get("pix_fmt")}, want yuv420p so every phone plays it')

    black = black_stretches(a.video, BLACK_SECONDS)
    for start, end in black:
        say('FAIL' if start < 0.05 else 'look', f'black from {start:.2f}s to {end:.2f}s' + (' (this is the opening frame)' if start < 0.05 else ''))
    if not black:
        say('ok', 'no black frames')

    still = still_stretches(a.video, FROZEN_SECONDS)
    for start, end in still:
        say('look', f'nothing moves from {start:.2f}s to {f"{end:.2f}s" if end else "the end"}')
    if not still:
        say('ok', f'something moves in every {FROZEN_SECONDS:g}s stretch')

    if has_sound:
        level, peak = loudness(a.video)
        say('ok' if -16 <= level <= -12 and peak <= -1 else 'look', f'loudness {level:.1f} LUFS, peak {peak:.1f} dBTP; -14 and under -1 is a safe target')
    else:
        say('look', 'no sound track')

    if a.loop:
        score = loop_similarity(a.video)
        say('ok' if score >= LOOP_SSIM else 'look', f'first and last frame are {score:.0%} alike')

    out = a.sheet or a.video.with_suffix('.sheet.jpg')
    sheet(a.video, out, duration, a.frames, reel)
    print(f'\ncontact sheet: {out}\nnow open it and look' + (': the red box is what Instagram leaves uncovered' if reel else ''))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
