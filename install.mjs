#!/usr/bin/env node
// Links every skill into ~/.claude/skills and installs what the quick skills render with.
//   node install.mjs            install, or update after a git pull
//   node install.mjs --remove   unlink the skills again
// Set CLAUDE_SKILLS_DIR to use another folder.
import { execSync } from "node:child_process";
import { existsSync, lstatSync, mkdirSync, readdirSync, realpathSync, rmSync, symlinkSync } from "node:fs";
import { homedir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = realpathSync(path.dirname(fileURLToPath(import.meta.url)));
const dest = process.env.CLAUDE_SKILLS_DIR ?? path.join(homedir(), ".claude", "skills");
const removing = process.argv.includes("--remove");

const works = (command) => {
  try { execSync(command, { stdio: "ignore" }); return true; } catch { return false; }
};
if (!removing) {
  if (!works("ffmpeg -version")) { console.error("ffmpeg is missing. Get it from https://ffmpeg.org (Mac: brew install ffmpeg)."); process.exit(1); }
  if (!works("python3 --version")) console.warn("note: no python3 command found. The quick skills need Python 3.9 or newer.");
}

const entry = (p) => lstatSync(p, { throwIfNoEntry: false });
const isOurs = (link, source) => entry(link)?.isSymbolicLink() && existsSync(link) && realpathSync(link) === source;

mkdirSync(dest, { recursive: true });
let skipped = 0;
for (const name of readdirSync(path.join(root, "skills"))) {
  const source = path.join(root, "skills", name);
  const link = path.join(dest, name);
  if (isOurs(link, source)) {
    if (removing) { rmSync(link); console.log(`removed /${name}`); } else console.log(`ready   /${name}`);
  } else if (!removing && entry(link)) {
    console.warn(`skipped /${name}: you already have ${link}`);
    skipped++;
  } else if (!removing) {
    symlinkSync(source, link, "junction");
    console.log(`linked  /${name}`);
  }
}

if (!removing) {
  console.log("\ninstalling the renderer (a few minutes the first time)");
  execSync("npm install --no-audit --no-fund", { cwd: path.join(root, "kit"), stdio: "inherit" });
  console.log(`\nDone. Start a new Claude Code session and type /pick-a-look with your idea.${skipped ? ` ${skipped} skipped, see above.` : ""}`);
}
