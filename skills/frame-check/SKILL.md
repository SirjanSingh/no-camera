---
name: frame-check
description: Checks a finished vertical video before it is posted. Finds black opening frames, stretches where nothing moves, wrong size or pixel format, sound that is too loud or quiet and a loop that jumps, and makes a contact sheet with Instagram's safe area marked. Use after rendering any Reel, Short or TikTok, or when the user asks "is this ready to post?".
---

# /frame-check

The script finds what can be measured. You find the rest by looking.

## Steps
1. Run it. Add `--loop` if the video is meant to loop. On Windows, if `python3` is missing or opens the Microsoft Store, use `python` or `py`.
   ```bash
   python3 "<base directory of this skill>/check.py" video.mp4
   ```
2. **Open the contact sheet and look at every frame.** Never report on a video you have not looked at.
3. Answer these from the pictures:
   - Would the first frame make someone stop, with the sound off?
   - Is all text inside the red box (9:16 videos only), spelled right and readable at phone size?
   - Does anything overlap, get cut off, float or poke through something else?
   - Is the last frame the best one, or does the video just run out?
4. Fix every `FAIL`. For each `look`, decide whether it is on purpose (a held ending often is) and say so.
5. Name the **three weakest things**, fix them, render again and run this again. Stop when a round finds nothing worth fixing.

## Report
Two lines: whether it is ready, and what is still weak. Don't paste the whole log.
