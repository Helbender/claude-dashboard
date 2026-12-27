---
name: feature
description: Build a feature end to end in a loop. Plan it, write the tests first, implement, pass the checks, then run the readability, performance and practices reviewers and fix their findings until they pass or 3 rounds are used. Use when the user types /feature with a description of what to build.
argument-hint: <what to build>
disable-model-invocation: true
---

# /feature

Build this feature: **$ARGUMENTS**

You are the orchestrator *and* the implementer. The reviewers are separate agents that judge your work with fresh context. Their verdicts decide when you are done, not your own opinion of the code.

Done means all of these hold:
1. `make check` passes.
2. The acceptance criteria from the plan are covered by passing tests, or checked in the browser if they are UI behaviour.
3. Every reviewer's verdict is `pass`, or the remaining `blocker`/`major` findings were declined with a reason you report.

If that isn't reached after **3 review rounds**, stop and hand what's left to the user.

## Rules for the whole run

- Follow the root `CLAUDE.md` and the `CLAUDE.md` of each layer you touch. They override anything here that conflicts.
- **Do not end your turn between writing the tests and finishing.** The Stop hook runs `make check` whenever you stop, and it fails while the tests are red. Ask the user things with `AskUserQuestion`, which keeps the turn going, never in a plain reply mid-run.
- Do not commit. At the end, suggest a Conventional Commit message. The user commits.
- Keep a **findings ledger** as you go: every finding, its round, and what you did with it (fixed, declined with a reason, or left as minor). The final report is built from it.

## 1. Understand

1. Check the working tree with `git status --short`. If there are uncommitted changes unrelated to this feature, ask the user whether to continue anyway, since the reviewers and the Stop hook will see them too, or to stop so they can commit or stash first.
2. Record the base: `BASE=$(git rev-parse HEAD)`. Every reviewer reviews `git diff $BASE` plus untracked files.
3. If `graphify-out/` exists, query the graph first. Then read the code the feature touches: the nearest existing feature in `backend/app/features/` or `frontend/src/features/` is the pattern to copy.
4. If the request is ambiguous in a way that changes the design (who can see the data, what happens on conflict, which screen it lives on), ask once with `AskUserQuestion`, with at most 4 questions and a recommended option for each. Decide the rest yourself and note each decision in the plan.

## 2. Plan

Write a short plan:

- **Acceptance criteria**: a numbered list of observable behaviours, including the failure cases (not found, someone else's row, invalid input, empty state). These become the tests.
- **Backend**: models and migration, schemas, service functions, routes, dependencies.
- **Frontend**: route, page, components, `services.ts` queries and mutations, states (loading, empty, error).
- **Decisions** you made, and anything left out on purpose.

Show it with `AskUserQuestion`: approve, approve with changes (the user writes them in "Other"), or stop. This is the one checkpoint before code exists. Do not skip it.

## 3. Tests first

1. Write the backend tests for every acceptance criterion: `tests/features/<domain>/test_router.py` through HTTP and `test_service.py` for logic, following `backend/CLAUDE.md` and the `python-testing-patterns` skill. Every endpoint that lists rows or loads related rows also gets a query-count test: seed several rows, then `with max_queries(n):` around the request, with `n` the fixed number of queries it should need.
2. Run them (`make test t="tests/features/<domain>"`). They must **fail for the right reason**, meaning the behaviour is missing, not that an import or fixture is broken. Fix the tests until they do.
3. Record the test files and their content hash (`git hash-object <files>`). From now on, **the tests are frozen**. Change a test only if it is wrong: it contradicts the plan or tests an implementation detail. Each change goes in the ledger with its reason. Never weaken a test to make the code pass.

The frontend has no test runner. Its acceptance criteria are checked in the browser in step 5.

## 4. Implement

- Backend in the order data → schema → service → route: model, `make migration m="..."` (read the generated file and check that downgrade works), `make migrate`, then schemas, service, dependencies, router, and include the router in `app/api.py`.
- If schemas or routes changed: start the API in the background (`make api`), run `make gen-api`, then stop the API you started. Never hand-write the frontend types.
- Frontend: for screens and components, follow the `impeccable` skill as the `CLAUDE.md` tooling table says. Chakra components and semantic tokens only.
- Run the tests until they are green.

## 5. Verify

1. `make format && make check`. Fix until it passes.
2. If the feature has UI: start the app if it isn't running (`make api` and `make web`, in the background), and use the `playwright-cli` skill to walk through every UI acceptance criterion. Take screenshots at mobile and desktop width, and check that the console has no errors. Stop the processes you started when you are done.

## 6. Review loop

Run at most 3 rounds. In each round:

**a. Run the reviewers in parallel.** Send one message with three `Agent` calls: `review-readability`, `review-performance`, `review-practices`. In round 2 and later, run only the reviewers whose last verdict was `changes_needed`, plus all three if your fixes added new functions or files. Give each the same prompt:

```
Review the change against base <BASE> (git diff <BASE> plus untracked files).
Feature: <one line>. Acceptance criteria: <the list>.
Round <n> of 3.
Declined earlier (do not raise again unless the reason is wrong):
- <file:line> <rule>: <reason>
```

In round 1 only, also run the `code-review` skill at `medium` for logic bugs. Treat its findings as `blocker`.

**b. Merge** the JSON reports. Drop duplicates (same file, same problem). When reviewers conflict, decide in this order: the plan, then `CLAUDE.md`, then correctness, then measured performance, then readability. Note the decision in the ledger.

**c. Act on each finding:**
- `blocker` / `major`: fix it. Decline only when the finding is wrong for this codebase, contradicts the plan, or contradicts a `CLAUDE.md` rule, and write down why.
- `minor`: fix it if the fix is small and safe. Otherwise, leave it for the report.

**d. Re-verify:** `make format && make check`, and the browser check again if UI changed.

**e. Decide:**
- All reviewers `pass` → go to step 7.
- **Oscillation:** a finding asks to undo an earlier fix, or the same finding comes back after you fixed it. Stop the loop and report both sides; don't pick a winner by rewriting again.
- Round 3 done with `blocker`/`major` findings left → go to step 7 and list them as unresolved.
- Otherwise, start the next round.

## 7. Report

End the turn with this report. Make sure `make check` passed last, or say plainly that it did not.

- **Built**: what the feature does, in two or three lines.
- **Files**: new and changed, grouped by layer.
- **Acceptance criteria**: each one, with the test that covers it or "checked in browser", and the screenshot paths.
- **Checks**: the result of the last `make check`.
- **Review**: one row per round with findings per reviewer (`blocker/major/minor`) and the verdicts.
- **Declined findings**, each with its reason.
- **Unresolved findings**, if the loop stopped early, with why.
- **Minor findings left**, kept short.
- **Test changes after step 3**, if any, each with its reason.
- **Suggested commit message**: `feat(<scope>): ...`
