// PostToolUse: format the file Claude just edited. Best-effort, never blocks.
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";

const root = process.env.CLAUDE_PROJECT_DIR ?? process.cwd();
const file = JSON.parse(readFileSync(0, "utf8")).tool_input?.file_path ?? "";
const rel = path.relative(root, file).replaceAll("\\", "/");
const run = (cwd, cmd) => spawnSync(cmd, { cwd, shell: true, stdio: "ignore" });

if (rel.startsWith("backend/") && rel.endsWith(".py")) {
  const cwd = path.join(root, "backend");
  run(cwd, `uv run ruff format "${file}"`);
  run(cwd, `uv run ruff check --fix "${file}"`);
} else if (rel.startsWith("frontend/") && /\.(tsx?|css|json|md|html)$/.test(rel)) {
  run(path.join(root, "frontend"), `pnpm exec prettier --write --ignore-unknown "${file}"`);
}
