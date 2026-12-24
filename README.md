# no-camera

**Make videos without a camera, editing or an AI video tool.** You describe the idea. Claude writes code, and the code draws every frame on your computer.

**[Hinglish mein padho](README.hinglish.md)**

![One cup of chai being poured while the art style keeps changing](docs/chai.webp)

This is one chai video in 15 of the 39 art styles you get. It's a free kit of ten skills for [Claude Code](https://claude.com/claude-code).

> **On your phone?** Save this page and open it on a laptop. The kit doesn't run on a phone.

## Get it

You need a Windows, Mac or Linux computer and Claude Code. The kit is free, but Claude Code needs a paid Claude plan.

Open Claude Code and paste this:

```text
Install this kit for me and check that it works: https://github.com/SirjanSingh/no-camera
Follow the "For Claude" steps in its README.
```

When it's done, start a new Claude Code session.

## Try these first

**1. The chai from the picture, in toy bricks:**

```text
/animation-styles show me the chai video in toy bricks
```

**2. Change one thing.** Paste this next:

```text
Make only the kettle pink. Keep everything else exactly the same.
```

**3. Now your own idea:**

```text
/pick-a-look a 5 second video for my bakery's Instagram
```

You can also say "now make it look like an old film", "a video game" or "stained glass".

**More to try:**

```text
/voxel-build show me the chai stall building itself
```

```text
/graph my followers going from 0 to 10,000
```

## Change one thing, and the rest stays

![The same frame twice. Only the kettle has changed, from yellow to pink](docs/one-change.jpg)

The picture is made of code, so the kettle's colour is just a value. Change it, and the cup, the chai and the background stay where they were.

## All ten skills

| Skill | What it does |
|---|---|
| `/pick-a-look` | **Start here.** Turns a rough idea into a style and a proper prompt |
| `/animation-styles` | Tells a short story in any of 39 art styles |
| `/voxel-build` | A blocky cottage or chai stall that builds itself |
| `/low-poly` | Old video game 3D with chunky pixels |
| `/map-route` | A 3D city map with a route that draws itself |
| `/breakdown` | A phone that comes apart, every part labelled |
| `/graph` | One line and one number that counts up |
| `/minimalistic-graphics` | Thin white lines and one moving dot |
| `/camera-moves` | Smooth camera moves for 3D scenes (advanced) |
| `/frame-check` | Checks a finished video before you post it |

![A blocky chai stall, a low-poly dog at a station, a phone coming apart and a map route](docs/preview.webp)

<details>
<summary><b>See all 39 art styles</b></summary>

![The same chai in all 39 art styles](docs/styles.jpg)

</details>

## Good to know

- Videos are about 4 to 5 seconds long and have no sound. Add music in Instagram or your editor.
- `/animation-styles` makes 4:5 videos. The others are full-screen 9:16.
- Flat styles take seconds to a minute. 3D ones can take a few minutes.
- The first install can take up to 10 minutes. Keep about 3 GB of disk space free.
- Your own story takes Claude a few rounds, because it draws new shapes for it.

## Install it yourself

1. Install [Node.js 22 or newer](https://nodejs.org) and [Git](https://git-scm.com/downloads). `/animation-styles` needs nothing else. The other video skills also need [Python 3.9+](https://python.org) and [ffmpeg](https://ffmpeg.org).
2. Run this in a terminal:

   ```bash
   git clone https://github.com/SirjanSingh/no-camera.git
   cd no-camera
   node install.mjs
   ```

3. Start a new Claude Code session. Keep the `no-camera` folder, because the skills run from it.

To update, run `git pull` and `node install.mjs` in that folder. To remove the skills, run `node install.mjs --remove`.

## If something goes wrong

| Problem | Fix |
|---|---|
| Claude doesn't know `/pick-a-look` | Close Claude Code and start a new session |
| `node` or `git` is not found | Install it, then open a new terminal |
| `Failed to fetch` while rendering | Your network blocks Google Fonts. Try another network |
| Something else | Paste the error to Claude, or [open an issue](https://github.com/SirjanSingh/no-camera/issues) |

Tested on Linux and Windows. Mac should work but has not been tried yet.

## For Claude

If someone asked you to install this kit:

1. Check `node -v` (22 or newer) and `git --version`. Then check `ffmpeg -version` and Python 3.9 or newer.
2. If any are missing, list them and ask before installing. Windows: `winget install OpenJS.NodeJS.LTS Git.Git Gyan.FFmpeg Python.Python.3.13`. Mac: `brew install node git ffmpeg python`. A new terminal may be needed before they are found.
3. Clone into the home folder: `git clone https://github.com/SirjanSingh/no-camera.git`. If the folder is already there, run `git pull` in it instead.
4. Run `node install.mjs` in that folder. If it skips a skill because one with that name exists, tell the user and leave theirs alone.
5. Check it: in `skills/animation-styles`, run `npm run render -- 58 --still 75`, look at the picture it saves in `out/` and show the user where it is.
6. Tell the user to start a new session and try `/pick-a-look` with an idea.

## Who made what

This is a collection. Other people made most of these skills and shared them under the MIT licence. Please star their repos too.

| Skills | Made by | Changed here |
|---|---|---|
| `animation-styles`, including the chai story and all 39 styles | [Deenu Khan](https://github.com/deenukhan/animation-styles) | steps for changing one thing; preview videos left out |
| `voxel-build`, `low-poly`, `map-route`, `breakdown`, `graph`, `minimalistic-graphics` and the shared `kit` | [Artem Novitckii](https://github.com/artemnovitckii/claude-animation-skills) | `voxel-build` was called `minecraft` and has a new chai stall scene; simpler setup |
| `camera-moves` | [cbevss](https://github.com/cbevss/claude-cinematic-camera-movement) | renamed |
| `pick-a-look`, `frame-check` | [Sirjan Singh](https://github.com/SirjanSingh) | new in this repo |

The original licences are in [`licenses/`](licenses), and everything new here is [MIT](LICENSE) too. The fonts in `kit/fonts` use the SIL Open Font License.

The videos are drawn with [HyperFrames](https://github.com/heygen-com/hyperframes), [three.js](https://threejs.org), [GSAP](https://gsap.com) and [Remotion](https://remotion.dev). They are downloaded when you install and keep their own licences. Remotion is free for individuals and companies of up to 3 people. Bigger companies need a [paid licence](https://remotion.dev/license).

Not affiliated with Mojang, Microsoft, Instagram or Anthropic.
