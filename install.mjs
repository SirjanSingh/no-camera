#!/usr/bin/env node
// Links every skill into ~/.claude/skills and installs what they render with.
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
const missing = [];
if (!removing) {
  if (!works("ffmpeg -version")) missing.push("ffmpeg (https://ffmpeg.org)");
  if (!["python3", "python", "py"].some((python) => works(`${python} -c "import sys; sys.exit(sys.version_info < (3, 9))"`))) missing.push("Python 3.9 or newer (https://python.org)");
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
  console.log("\ninstalling the renderers (up to 10 minutes the first time, with no progress shown)");
  for (const folder of ["kit", "skills/animation-styles"]) execSync("npm ci --no-audit --no-fund --loglevel=error", { cwd: path.join(root, folder), stdio: "inherit" });
  if (skipped) console.log(`\n${skipped} skipped, see above.`);
  if (missing.length) console.log(`\n/animation-styles is ready. The other video skills also need:\n  ${missing.join("\n  ")}`);
  console.log("\nDone. Start a new Claude Code session and type /pick-a-look with your idea.");
}
