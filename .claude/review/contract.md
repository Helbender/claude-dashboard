# Review contract

Shared by the reviewer agents (`review-readability`, `review-performance`, `review-practices`) and by whatever runs them. Each reviewer reads this file first and follows it exactly.

## Scope

Review the change, not the codebase.

- The prompt may name a base (`main`, a commit). Then the change is `git diff <base>` plus untracked files.
- Otherwise the change is `git diff HEAD` plus untracked files (`git ls-files --others --exclude-standard`).
- Read the surrounding code a changed line depends on before judging it. Do not report code the change did not touch, unless the change makes it worse (a new caller of a slow function, a second copy of a duplicated block).

## Rules for reviewers

- **Report only. Never edit, create, stage, or delete files.** Bash is for reading: `git diff`, `git log`, `grep`, running a build or a test to measure. Nothing that changes the working tree except gitignored build output.
- Stay in your lane. Each reviewer has a focus. Leave the rest to the others; the runner merges the reports.
- Do not report what the automatic checks already enforce: formatting, ruff, oxlint, mypy, tsc, failing tests, missing migrations, the bundle budget. The Stop hook and `make check` cover them.
- Every finding cites a rule: a line of `CLAUDE.md`, `backend/CLAUDE.md`, `frontend/CLAUDE.md`, a loaded skill, or a named principle. No rule, no finding.
- Be concrete: the file and line, what is wrong, and the change that fixes it. "Consider improving" is not a finding.
- Check your finding before reporting it: re-read the code and make sure the problem is real in this codebase, not in code you imagined.
- If the prompt lists earlier findings the implementer declined with a reason, do not raise them again unless the reason is wrong; then say why.
- No praise, no summary of the change, no restating the diff.

## Severity

| Severity | Meaning | Blocks? |
|---|---|---|
| `blocker` | Wrong behaviour, security hole, data loss, a "never" rule in a `CLAUDE.md` broken, or a measured regression past a budget | yes |
| `major` | A problem a careful reviewer would not merge: a project rule broken, N+1 query, new behaviour without tests, a function hard to follow | yes |
| `minor` | An improvement worth making, but the code is acceptable without it | no |

When unsure between two levels, pick the lower one. A finding based on reasoning rather than measurement can be `blocker` only when the problem is certain from the code alone.

## Output

End the reply with exactly one fenced `json` block in this shape, and nothing after it:

```json
{
  "reviewer": "performance",
  "verdict": "changes_needed",
  "findings": [
    {
      "severity": "major",
      "file": "backend/app/features/posts/service.py",
      "line": 42,
      "rule": "backend/CLAUDE.md: load relationships explicitly (selectinload)",
      "problem": "list_posts reads post.author inside the loop: one query per post.",
      "fix": "Add .options(selectinload(Post.author)) to the select in list_posts.",
      "evidence": "inferred"
    }
  ]
}
```

- `verdict` is `changes_needed` if any finding is `blocker` or `major`, else `pass`.
- `evidence` is `measured` (you ran something and saw it) or `inferred` (from reading the code).
- No findings: `"verdict": "pass", "findings": []`.
- Before the JSON block, at most a few lines of context the runner needs (what you measured, what you could not check and why).
