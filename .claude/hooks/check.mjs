// Stop: run the checks for the layers Claude changed and send failures back, so it cannot
// finish a turn on broken code. Skips when nothing in backend/ or frontend/ changed, or
// when the same changes already passed. Gives up after MAX_BLOCKS refusals in a row.
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

const MAX_BLOCKS = 3;
const OUTPUT_LINES = 120;

const root = process.env.CLAUDE_PROJECT_DIR ?? process.cwd();
const input = JSON.parse(readFileSync(0, "utf8"));
const git = (...args) => execFileSync("git", args, { cwd: root, encoding: "utf8", maxBuffer: 1 << 28 });
const lines = (text) => text.split("\n").filter(Boolean);

const changed = [
  ...lines(git("diff", "HEAD", "--name-only")),
  ...lines(git("ls-files", "--others", "--exclude-standard")),
];
const targets = ["backend", "frontend"].filter((layer) => changed.some((f) => f.startsWith(`${layer}/`)));
if (targets.length === 0) process.exit(0);

// Fingerprint of the working tree, so unchanged code is not checked twice
const untracked = lines(git("ls-files", "--others", "--exclude-standard", "--", ...targets));
const fingerprint = createHash("sha256")
  .update(targets.join())
  .update(git("diff", "HEAD", "--binary", "--", ...targets))
  .update(untracked.length ? git("hash-object", "--", ...untracked) : "")
  .digest("hex");

const stateFile = path.resolve(root, git("rev-parse", "--git-dir").trim(), "claude-check.json");
let state = {};
try {
  state = JSON.parse(readFileSync(stateFile, "utf8"));
} catch {
  // first run
}
const save = (next) => writeFileSync(stateFile, JSON.stringify(next));

if (state.passed === fingerprint) process.exit(0);

// stop_hook_active: Claude is already continuing because this hook blocked the last stop
const blocks = input.stop_hook_active && state.session === input.session_id ? (state.blocks ?? 0) : 0;
if (blocks >= MAX_BLOCKS) {
  save({ session: input.session_id, blocks: 0 });
  console.log(JSON.stringify({ systemMessage: `Checks still failing after ${MAX_BLOCKS} attempts: stopped retrying. Run make check to see them.` }));
  process.exit(0);
}

const failures = [];
for (const layer of targets) {
  const run = spawnSync("make", [`check-${layer}`], { cwd: root, encoding: "utf8", maxBuffer: 1 << 28 });
  if (run.status !== 0) {
    const output = `${run.stdout ?? ""}${run.stderr ?? ""}`.replace(/\x1b\[[0-9;]*m/g, "");
    failures.push(`## make check-${layer} failed\n\n${output.split("\n").slice(-OUTPUT_LINES).join("\n")}`);
  }
}

if (failures.length === 0) {
  save({ passed: fingerprint });
  process.exit(0);
}

save({ session: input.session_id, blocks: blocks + 1 });
const reason = [
  `Checks failed for your changes (attempt ${blocks + 1} of ${MAX_BLOCKS}). Fix the code, not the tests or the checks.`,
  "If the failure is environmental (Docker or Postgres not running, missing dependencies), stop and tell the user instead.",
  ...failures,
].join("\n\n");
console.log(JSON.stringify({ decision: "block", reason }));
