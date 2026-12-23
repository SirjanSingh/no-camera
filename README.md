# no-camera

**Ten Claude Code skills for making videos without filming anything.** Every frame is drawn by code on your own computer. No AI video model, no stock footage.

Tell Claude your idea and it helps you pick a look, makes the video, then checks it before you post.

![Four of the looks: a blocky chai stall, a low-poly dog at a station, a phone coming apart and a map route](docs/preview.gif)

| Skill | What it does | Try |
|---|---|---|
| `/pick-a-look` | Turns a rough idea into a style and a proper prompt | `something about saving money` |
| `/voxel-build` | A blocky cottage or chai stall that builds itself | `the chai stall` |
| `/low-poly` | Old-console 3D with chunky pixels | `a dog waiting at a station` |
| `/map-route` | A 3D city map with a route that draws itself | `home to the gym, 2.8 km` |
| `/breakdown` | A phone that comes apart, every part labelled | `what is inside my phone` |
| `/graph` | One line and one number that counts up | `0 to 10K followers` |
| `/minimalistic-graphics` | Thin white lines and one moving dot | `small steps add up` |
| `/animation-styles` | One short story in any of 39 art styles | `rain on a pond as a woodblock print` |
| `/camera-moves` | Smooth, planned camera moves for Three.js and Blender | `slow push-in on the product` |
| `/frame-check` | Finds black openings, frozen parts, bad sound and unsafe text | `is this ready to post?` |

The 39 styles in `/animation-styles`, one frame each:

![All 39 art styles telling the same chai story](docs/styles.jpg)

## Install

You need [Claude Code](https://claude.com/claude-code), [Node.js 22+](https://nodejs.org), [Python 3.9+](https://python.org) and [ffmpeg](https://ffmpeg.org).

```bash
git clone https://github.com/SirjanSingh/no-camera.git
cd no-camera
node install.mjs
```

Start a new Claude Code session and type `/pick-a-look` with your idea. Keep the folder where it is, because the skills run from it.

- **Update:** `git pull && node install.mjs`
- **Remove:** `node install.mjs --remove`

Most videos are vertical (1080x1920), about 4 seconds long and silent. The 2D ones take seconds. The 3D ones take a few minutes, and a graphics card helps. `/animation-styles` makes 4:5 videos and downloads its own renderer the first time you use it. `/camera-moves` also needs three.js and Chrome, or Blender.

Tested on Linux. macOS and Windows should work but haven't been tried yet, so please open an issue if something breaks.

## Who made what

This is a collection. Most of the skills were made by other people, who shared them under the MIT licence. Star their repos too.

| Skills | Made by | Changed here |
|---|---|---|
| `voxel-build`, `low-poly`, `map-route`, `breakdown`, `graph`, `minimalistic-graphics` and the shared `kit` | [Artem Novitckii](https://github.com/artemnovitckii/claude-animation-skills) | `voxel-build` was called `minecraft` and has a new chai stall scene; simpler setup |
| `animation-styles` | [Deenu Khan](https://github.com/deenukhan/animation-styles) | preview videos left out to keep the download small |
| `camera-moves` | [cbevss](https://github.com/cbevss/claude-cinematic-camera-movement) | renamed |
| `pick-a-look`, `frame-check` | [Sirjan Singh](https://github.com/SirjanSingh) | new in this repo |

The original licences are in [`licenses/`](licenses). Everything new here is MIT too.

The videos are drawn with [HyperFrames](https://github.com/heygen-com/hyperframes), [three.js](https://threejs.org), [GSAP](https://gsap.com) and [Remotion](https://remotion.dev). They are downloaded when you install and keep their own licences. Remotion is free for individuals and small teams; bigger companies need a [paid licence](https://remotion.dev/license).

Not affiliated with Mojang, Microsoft, Instagram or Anthropic.
