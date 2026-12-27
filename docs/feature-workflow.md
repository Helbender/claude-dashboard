# Feature workflow with Claude Code

Claude builds a feature, tests it, has it reviewed for readability, performance and best practices, and rewrites it until the reviewers pass it, all in one run.

## The pieces

| Piece | File | What it does |
|---|---|---|
| `/feature` skill | `.claude/skills/feature/SKILL.md` | Runs the whole loop: plan, tests first, implement, verify, review, report |
| Stop hook | `.claude/hooks/check.mjs` | Whenever Claude stops, runs `make check-backend` / `make check-frontend` for the layers it changed. On failure, sends the errors back and Claude keeps working. Skips turns with no code changes and changes that already passed. Gives up after 3 tries |
| Reviewer agents | `.claude/agents/review-readability.md`, `review-performance.md`, `review-practices.md` | Read-only reviewers. Each has its own focus and returns findings rated `blocker`, `major` or `minor` |
| Review contract | `.claude/review/contract.md` | Shared reviewer rules: scope, severity levels, JSON output format |

The loop:

```
plan (you approve) → tests first → implement → make check + browser check
        ┌──────────────────────────────────────────────┘
        ▼
  reviewers in parallel ──► fix blocker/major ──► make check ──► next round
        │                                                          (max 3)
        ▼ all pass, or round 3 done
     report → you read the diff and commit
```

## Daily use

1. **Start from a clean tree.** Commit or stash first, so the reviewers and the Stop hook only see the new feature.
2. **Run `/feature`** with what users should be able to do, not how to build it:
   ```
   /feature notes: logged-in users can create, list, edit and delete their own notes; list is paginated
   ```
3. **Answer its questions**, if it asks any (up to 4, each with a recommended option).
4. **Review the plan carefully.** It's your one checkpoint, and fixing the plan is cheaper than fixing code. Check the acceptance criteria above all: they become the tests, and the tests decide what "working" means.
5. **Let it run.** Tests, code, checks and review rounds happen without you. Expect several minutes to much longer for a bigger feature.
6. **Read the report**, mainly these sections:
   - **Declined findings:** do you agree with each reason?
   - **Test changes after step 3:** any change here means a test was edited after it was locked, so make sure it wasn't weakened.
   - **Unresolved findings**, if it stopped early.
7. **Look at the diff yourself** (`git diff`), then commit using the suggested message.

## Using the pieces on their own

- **The Stop hook is always on.** Any session that edits `backend/` or `frontend/` can't finish with failing checks. This doesn't depend on `/feature`.
- **Reviewers for your own code:** ask "run review-performance on my changes", or all three against a base:
  ```
  run the three reviewers in parallel against base main~3
  ```
- **Smaller jobs:** for bug fixes or small tweaks, skip `/feature`. Just ask, and let the Stop hook guard it. Then ask for one reviewer if you want a second opinion.

## When something goes wrong

- **"Checks still failing after 3 attempts":** usually the environment, not the code. Check that Docker is running (`make db`). Run `make check` yourself to see the failure.
- **The hook is slow on backend turns:** it starts Postgres and runs pytest. Keep `make db` running so it doesn't wait for Postgres to boot.
- **It stopped because of back-and-forth:** two reviewers want opposite things. Pick one, add the decision to the relevant `CLAUDE.md`, and it won't come up again.
- **A reviewer keeps raising something you disagree with:** fix the rule, not the review. Edit the `CLAUDE.md` line it cites, or the agent file in `.claude/agents/`.
- **`/feature` or a reviewer isn't found:** skills and agents load when a session starts. Open a new session after adding or renaming one.

## Performance measurements

- **Query counts (backend):** the `max_queries` fixture fails a test when a block runs more SQL statements than allowed, and lists every statement it saw:
  ```python
  async def test_list_posts(client: AsyncClient, max_queries: MaxQueries) -> None:
      ...  # seed several posts, each with an author
      with max_queries(2):
          res = await client.get("/api/posts")
  ```
  Seed more than one row, or an N+1 query won't show. `/feature` writes these tests for list endpoints, and the performance reviewer flags them when they're missing.
- **Bundle budget (frontend):** see the last item under Tuning.

## Tuning it over time

- **Stricter or looser:** change the severity table in `.claude/review/contract.md`, or the 3-round cap in the skill.
- **Cost:** the reviewers use your session's model (`model: inherit`). Set `model: sonnet` in an agent's frontmatter to make it cheaper.
- **Every rule you add to `CLAUDE.md` becomes something the reviewers check.** Over time, that's how you teach the workflow your standards.
- **Bundle budget:** `frontend/bundle-budget.json` sets gzipped limits for the entry chunk, each lazy chunk and the total. `pnpm size` checks them after the build, as part of `make check` (and so the Stop hook) and CI. The limits sit just above today's sizes, so any growth shows up. When it fails, shrink the bundle, or raise the limit on purpose and say why in the commit.
