// PreToolUse: block edits that are dangerous in this repo. Exit 2 blocks and feeds stderr to Claude.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

const file = (JSON.parse(readFileSync(0, "utf8")).tool_input?.file_path ?? "").replaceAll("\\", "/");
const block = (msg) => {
  process.stderr.write(msg);
  process.exit(2);
};

if (/(^|\/)\.env(\.[\w-]+)?$/.test(file) && !/\.env\.example$/.test(file)) {
  block(`Blocked: '${file}' holds secrets. Edit .env.example or ask the user to change it.`);
}

// A committed migration may already have run in production: add a new one instead
if (/\/backend\/migrations\/versions\/[^/]+\.py$/.test(file)) {
  try {
    execFileSync("git", ["ls-files", "--error-unmatch", file], { stdio: "ignore" });
    block(`Blocked: '${file}' is a committed migration. Generate a new one with 'uv run alembic revision --autogenerate -m "..."'.`);
  } catch {
    // untracked: a brand-new migration, editing is fine
  }
}
