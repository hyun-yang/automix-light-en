---
name: test
description: Optional. Before go, write tests without looking at the implementation and lock them. After go, deliberately change the code to check that the tests catch problems, then release the lock. Use this to set the grading criteria before building, for requests like "write the tests first" or "$aml:test".
---

# $aml:test — write and lock tests separately from the implementation

Before calling `testlock.py`, find a working Python command: try `python3 -c "import sys"`, then `python -c "import sys"`, then `py -3 -c "import sys"`. Use the first command that succeeds. Finding a command on PATH is not enough. If none works, say "This feature needs Python" and stop — the other commands still work as before.

`<package>` is two levels up (`../../`) from the folder this SKILL.md is in.

This is an **optional feature**. Without it, $aml:go works just as before. With it, you set the grading criteria (tests) before building, separately from the implementation. When an AI uses its own code to write tests, the tests copy what the code currently does and treat its bugs as correct behavior.

The person you are working with is a beginner. Write all questions, reports, and records in **English**, using words and values like "what you put in → what should come out" instead of code.

Below, `testlock` is short for `python3 "<package>/scripts/testlock.py"`, with `python3` replaced by the Python command you found. This script checks the current state and handles locking, comparing, and restoring files. Follow the steps its results call for. Don't skip any on your own.

Read spec.md, task.md, progress.md (latest entries), and AGENTS.md in the project root. If spec.md or task.md is missing, tell the user to start with $aml:new and stop.

**If there's no AGENTS.md and only CLAUDE.md**, the project was started in Claude Code. Don't write a new plan; first follow [switch prep](../../references/switching.md) — tell the user in one line "I'll create only the Codex guide file (AGENTS.md) and leave everything else as it is", then create AGENTS.md carrying over How to check (run and test commands) from CLAUDE.md, and carry on. Don't change CLAUDE.md.

## 0. Check the current state

Run `testlock status` and use the state on the first line to choose the next step.

| State | What to do |
|---|---|
| new round | **1. Write first** |
| go in progress | Don't write again. Tell the user the remaining target task numbers and say "Run $aml:go" |
| ready to finish | **2. Finish check** |
| no targets | Say there are no remaining tasks and stop. If there is a "last round" line, show that result too |
| needs check · restore pending | **3. Interruptions and recovery** |

## 1. Write first (before go)

On the normal path, ask the user only three things: **the test tool (only if there isn't one) · must-pass examples · approval of the example table.** Otherwise, stop only if something goes wrong.

1. **Pick the targets** — look at the remaining tasks in task.md one by one. Don't change any files in this step.
   - Tasks that add or change behavior → targets.
   - Tasks that are hard to test automatically, like screen appearance, documents, or settings → not targets. Screen behavior is still a target if it can be checked automatically, as with entering or saving data.
   - If there are 0 targets, say "There are no tasks to check with automatic tests — <reason>" and stop. Don't install a tool, commit, or lock.
   - Show the result in one line. For example: "Writing tests first for: 1.1 add, 1.2 subtract · skipped: 1.3 screen colors — checked by eye".
2. **Prepare** — if this is not a git repository, set one up the same way $aml:new does.

   ```bash
   git rev-parse --is-inside-work-tree >/dev/null 2>&1 \
     || git init -b main 2>/dev/null \
     || { git init && git symbolic-ref HEAD refs/heads/main; }
   ```

   Then run `testlock start`. If "uncommitted changes" includes files you will touch this time (spec.md · task.md · progress.md · the file that will hold the interface), ask the user whether to commit them first so they don't get mixed in. If they were committed, run `testlock start` again.
3. **Test tool** — if the project already uses a test tool, keep using it (check the test config files, existing tests, and the test line in AGENTS.md).
   - If there is none, recommend one common tool for the language and ask the user to choose in a single question. Include an "I'm not sure — go with your recommendation" option.
   - Install it with the project's package manager. Don't turn off or work around install limits such as a minimum release age — if blocked, choose a slightly older version.
   - After installation, confirm that the tool finds (collects) tests and choose the command to run them.
   - Only if the test line in AGENTS.md is empty or "not known yet", fill in that one line with the test command and what it looks like when it works, and tell the user. Don't change other lines.
4. **Must-pass examples** — for each target feature, show 2–3 candidate boundary examples that are easy to get wrong, and let the user pick or edit them. Ask about one feature at a time and offer choices.
   - Example candidates: "an empty cart → total 0", "a coupon bigger than the amount → 0 (not negative)".
   - Write the result as a table **inside the current plan section** of spec.md (below the done criteria of the most recent plan).

     ```
     ### Must-pass examples (test round 2026-12-06)

     | No. | Task | Situation | What you do | What should come out |
     |---|---|---|---|---|
     | ex1 | 1.1 | adding two numbers | add 2 and 3 | 5 |
     ```

   - If you reopened the same round, rewrite that table. Leave tables from earlier rounds and any tables the user wrote unchanged.
5. **Document the interface and explain which tasks you skipped** — for each target task, add one line right below that task in task.md. For example: `  Interface: add(a, b) in src/calc.py → the sum of two numbers (a number)`.
   - For existing features, list the existing entry point.
   - Create empty stubs with no body **only for new entry points** the tests will call. Make them raise a "not implemented yet" error when called (in Python `raise NotImplementedError("not implemented yet")`, in JavaScript `throw new Error("not implemented yet")`). That way the tests fail with "not implemented yet" or "wrong value" instead of "import failed".
   - For tasks you left out, add `No automatic tests — <reason>` to that section's Proof line.
6. **Write the tests — without looking at the implementation** — follow the [test-first guide](../../references/test-first.md).
   - Hand it to a separate helper (a subagent, etc.) only when one is available and the user or project instructions allow it. Pass: the project location, that guide, the must-pass example table, the done criteria · task.md line · interface line of each target task, and the test tool and command. Don't pass the contents of implementation files. Record `Written by: separate helper (<who/how>)` only when you actually handed it over and got the result back.
   - If you can't delegate test writing, write the tests in the same session using that guide, without opening implementation files. Record `Written by: same session, before implementation`. Don't claim work you didn't do.
7. **Run them and check why they fail** — run the tests yourself before locking. Don't just trust the writer's report.
   - New-behavior tests should fail. Count the reasons as "not implemented yet" / "wrong value". If a new-behavior test passes from the start, it is testing behavior that already exists — look at the example again.
   - Tests for existing behavior that must not change should pass now.
   - Send import or syntax errors back to the writer (or fix them yourself in the same session), then run again.
   - Go over the tests with the **weak-check list**: copying the implementation's formula · only checking that a mock was called · only checking that a value exists · only checking that no exception was raised · skip/only. Fix any you find.
8. **Approve the example table** — show the example table from the test writer's report all at once, grouped by task (No. · test name · what you put in · what should come out · source: user-chosen example N / example added by the AI). Explain "If we lock this table, the implementation counts as done only when it passes everything in it," and get approval. If the user asks for changes, make them and show it again.
   - Show the **whole** table in the conversation **before** asking for approval. Include both the user-chosen examples and the examples the AI added, without dropping a single row. In the approval question, write only "Lock it as in the table above?" — don't put a summary of the table there.
9. **Lock** — first add an entry at the top of progress.md: the **whole** approved example table (exactly the table from step 8 — No. · task · test name · what you put in · what should come out · source columns, including the examples the AI added, as a markdown table), the target tasks, the tasks left out and why, `Written by: <separate helper | same session, before implementation>`, and the failure-reason counts. Then:

   ```
   testlock lock --feature "<current plan title in spec.md>" --task 1.1 --task 1.2 \
     --test "1.1=<test name>" --test "1.2=<test name>" --command "<test command>" \
     --file <test file> [--file <test config file>] \
     --also <file holding the empty stubs> --also spec.md --also task.md --also progress.md [--also <files changed by installing the tool>]
   ```

   - `--file` is for protected files (tests · test config). `--also` is for files that are only committed along with them (empty stubs · plan documents · files changed by installing the tool). Empty stubs are not protected, because go has to fill them in.
   - If the lock fails, explain why in plain language and address the cause. For example: other files are already staged → ask the user what to do.
   - Closing message: "Locked N tests. Now run $aml:go — it will build the implementation so these tests pass. When it's done, run $aml:test once more to check that the tests really catch problems and to release the lock."

## 2. Finish check (after go)

1. **Change report** — `testlock report`. Show it in three groups: **approval recorded / approval unverified / fingerprint differs.** If there is even one unverified approval or differing fingerprint, stop, explain in plain words what changed and when, and ask what to do (revert or accept). If the user accepts, use that reason for `--accept` in step 6.
2. **Full test run** — run the whole test suite with the test command. Everything must pass. Use the names or count in the output to confirm that every locked test listed by `testlock check` ran. If anything fails, stop and tell the user — don't change the tests. Fixing belongs to $aml:go.
3. **Weak-check pass** — go over the tests with the weak-check list from 1-7, including the "new test file" entries from check. Record anything you find and tell the user.
4. **Mutation check** — for each target feature, take 2–3 key spots (places that change the result, like a calculation, a condition, or a boundary comparison), one at a time:
   1. `testlock mutate-start --file <implementation file>`
   2. Change just that one spot on purpose. For example: `+` → `-`, `>=` → `>`, return a fixed value instead of the calculation.
   3. Run the tests.
   4. `testlock mutate-end` — restore the original and confirm the fingerprint. Do this **every time**, whatever the result.
   - Record the result as one of three: **caught** (a related test failed with a wrong value) / **missed** (everything passed) / **run error** (syntax or import error — doesn't count as caught).
   - After checking all the changes, run the whole suite again and confirm it passes.
5. **Strengthen** — if anything was missed, pass it to whoever writes the tests (the same way as step 6) as **a description of the behavior**, not the changed code. For example: "No test fails when the discount rate changes from 10% — we need an example that checks the discounted amount." Tests are written **only in new files**.
   - Check that the added tests pass against the current implementation and fail when you reapply the missed change with mutate.
   - Show the added example table, get approval, then commit only those files: `git add -- <new file>` → `git commit -m "test: strengthen — <feature>" -- <new file>`.
6. **Release the lock** — add an entry and one line at the top of progress.md and commit it (`git commit -m "test: finish record" -- progress.md`):

   `Tests: locked N · strengthened M · Written by: <separate helper|same session, before implementation> · expected-value changes: K (approval recorded K / unverified 0) · mutation check: b of a caught (run errors c)`

   Then `testlock unlock` (with `--accept "<the reason the user accepted>"` if the user accepted problems in step 1). The tests stay in place after the round ends to catch regressions.
   - Final report: show in a table which test checked each must-pass example number. If anything was missed or unverified, don't hide it — say it first.
   - Next step: "Try it yourself, and when you run $aml:next, I'll turn what you noticed into the next tasks."

## 3. Interruptions and recovery

- **restore pending** — a mutation check stopped partway. Restore the original first with `testlock mutate-end`, run the tests again, then check `testlock status` again.
- **needs check** — show the problem the script reported (the lock file is broken · gone · not committed, or a locked task is missing from task.md) in plain words and ask what to do. Show what changed and when with `git log --oneline -- .aml/LOCKED`. Don't quietly start a new round or edit the lock file by hand.

## Rules

- Don't change locked tests in this command either. If an expected value has to change, follow $aml:go's approval steps (user approval → record in progress.md → `testlock open` → only that change → `testlock close`).
- The lock reveals hidden changes but can't prevent them. **The Codex edition has no AML-specific hook that automatically blocks edits to locked files.** Follow this rule yourself, and don't hide any changes that check or report reveals by comparing fingerprints.
- Restore mutations only with `testlock mutate-end`. Don't use git commands that revert the whole working folder.
