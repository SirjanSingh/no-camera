---
name: pick-a-look
description: Turns a rough video idea into the right animation style and a ready prompt, choosing between the skills in this collection. Use when the user wants an animation or Reel but has not named a style, asks "which style should I use?", or wants a better animation prompt.
---

# /pick-a-look

## 1. Find what the idea is really about

| The idea is about | Use | Why it fits |
|---|---|---|
| a number that grew or fell | `graph` | one line and one number read in a second |
| getting from A to B | `map-route` | the route is the story |
| what is inside a thing | `breakdown` | parts come apart and get names |
| something being built, step by step | `voxel-build` | every block that lands is a small reward |
| a feeling, a memory, a small sad or funny scene | `low-poly` | old game graphics carry nostalgia |
| habits, patience, slow progress | `minimalistic-graphics` | empty space makes it calm |
| one short action that needs a strong art style | `animation-styles` | 39 looks, from chalkboard to stained glass |

If the idea needs the camera to do the work, add `camera-moves` to whichever you picked.

## 2. Offer two, recommend one
Give the best fit and one surprising choice, with one sentence each on how the first second would look. Then recommend one. Show both even when one is clearly better, and carry on with your pick unless the user objects. Don't list all the skills.

`animation-styles` films are 4:5. For a full-screen Reel, Story or Short, set `width: 1080, height: 1920` where the film is registered in `src/films/index.ts`, and lay the picture out for the taller frame.

## 3. Fill the prompt
Good animation prompts name five things. Fill the gaps yourself and say what you assumed.

> **Hero:** one thing the eye follows
> **Change:** what is different at the end
> **First frame:** what is already moving at 0 seconds
> **Payoff:** the moment people replay
> **Look:** the style, three to five colours, the light

**Weak:** "make a cool animation about saving money"
**Better:** "A clay piggy bank on a wooden table. Coins drop in one at a time, each making it a bit fatter. At 0 seconds the first coin is already falling. On the last coin it hiccups. Warm lamp light; pink, brown and gold."

## 4. Hand over
Run the chosen skill with the filled prompt. When the video is done, run `frame-check` on it.
