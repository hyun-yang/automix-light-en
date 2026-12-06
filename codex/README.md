# automix-light — Codex edition

This is aml for Codex. Its 8 skills follow the same steps as the Claude Code edition (plan → build → check → record → improve after use). All conversations and documents are in English.

## Install

You need the [Codex CLI](https://developers.openai.com/codex) and Git. To record usage you also need a working Python 3 command (`python3`, `python`, or `py -3`), but the work carries on without it.

```bash
git clone https://github.com/hyun-yang/automix-light-en.git
cd automix-light-en
codex plugin marketplace add "$PWD/codex"
codex plugin add aml@automix-light-en
codex plugin list            # check that aml@automix-light-en shows installed, enabled
```

On **Windows 11**, run the commands in Windows Terminal (PowerShell), using `"$PWD\codex"` instead of `"$PWD/codex"`. PowerShell expands `$PWD` to a path such as `C:\Users\...\automix-light-en`. If it blocks `codex.ps1`, use `codex.cmd` instead of `codex`. See the [Windows 11 guide](../README.md#install-on-windows-11) for prerequisites and Python troubleshooting.

### Codex execution-policy errors on Windows

If an install command reports the following error, PowerShell is blocking `codex.ps1`:

```text
codex.ps1 cannot be loaded because running scripts is disabled on this system.
PSSecurityException / UnauthorizedAccess
```

Run this command in PowerShell. If a confirmation prompt appears, read it and enter `Y` to continue.

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

`CurrentUser` is a **persistent setting for your current Windows user**; administrator privileges are normally not required. `RemoteSigned` allows local scripts and requires a trusted signature for scripts downloaded from the internet. A company or school Group Policy can override this setting. See [Microsoft's execution-policy documentation](https://learn.microsoft.com/powershell/module/microsoft.powershell.security/set-executionpolicy?view=powershell-5.1).

Then retry the install commands from the `automix-light-en` folder. In the list, check that `aml@automix-light-en` is `installed` and `enabled`.

```powershell
codex plugin marketplace add "$PWD\codex"
codex plugin add aml@automix-light-en
codex plugin list
```

If you prefer not to change the execution policy, use `codex.cmd` instead:

```powershell
codex.cmd plugin marketplace add "$PWD\codex"
codex.cmd plugin add aml@automix-light-en
codex.cmd plugin list
```

### Usage and installation checks

Start a new Codex session and type `$aml`. Installation is complete if you see 8 skills prefixed with the plugin name, such as `aml:new`. You can run a skill by typing its name, such as `$aml:go`, or by asking in plain English, for example "carry on with the remaining tasks". Codex has its own built-in commands such as `/new`·`/status`·`/review`, so use `$` when running aml skills, like `$aml:status`. The marketplace points to the folder you downloaded, so don't delete or move that folder.

### If the Korean edition is installed

The Korean edition (`aml@automix-light`) uses the same skill names (`aml:go` etc.), so it's hard to tell which one runs. Install only one of them. To remove the Korean edition first:

```bash
codex plugin list                              # check for aml@automix-light
codex plugin remove aml@automix-light          # remove the Korean edition
codex plugin marketplace remove automix-light  # remove its marketplace entry too, then follow the install steps above
```

These commands change `~/.codex/config.toml`, so check your existing settings before running them.

## Skills

| Skill | What it does | Claude Code edition |
|---|---|---|
| `$aml:new` | Writes `intent.md`·`spec.md`·`task.md`·`progress.md` through questions and answers (doesn't build) | `/aml:new` |
| `$aml:go` | Builds and checks the tasks in `task.md` in order, records the results, and commits per task | `/aml:go` |
| `$aml:review` | Checks bugs, security problems, and whether requirements are met before committing (doesn't change code) | `/aml:review` |
| `$aml:next` | Turns problems and wanted features found while using it into next tasks or a new plan | `/aml:next` |
| `$aml:rule` | When the same mistake happens twice, writes a prevention rule into `AGENTS.md` or a rule card (`.agents/skills/`) | `/aml:rule` |
| `$aml:status` | Summarizes progress and time · tokens · cost | `/aml:status` |
| `$aml:doctor` | Checks readiness before starting work (doesn't change files) | `/aml:doctor` |
| `$aml:test` | Before building, a helper writes and locks tests without looking at the implementation. After building, it checks that the tests catch problems and releases the lock (optional, usually recommended) | `/aml:test` |

The project guide file is `AGENTS.md`. Codex reads it automatically every session.

## How it differs from the Claude Code edition (please read)

- **Blocking risky actions** — This version has no AML-specific blocking hook. Codex's permission, sandbox, and approval settings apply depending on your environment, and don't guarantee the same blocking as the Claude edition's AML hook. For committing a `.env` file with secret keys, changing test files while fixing a bug, and force push · hard reset, the skills only give a warning, so check these yourself before they run. Edits to tests locked by `$aml:test` aren't blocked automatically either; the pre-commit check and the finish check compare file fingerprints to reveal changes.
- **Independent check** — the default is a **self-check** done within the same session. "Independent check" is written in `progress.md` only when the check was actually handed to a separate agent.
- **Usage measuring** — it reads the tokens used for the current task from Codex's session logs (`~/.codex/sessions/`) and records usage. If it can't find the current session for sure, or there's no record from when the task started, it shows `Usage: no record`. It never fills in values from another session instead. Cost is calculated only for models whose prices are confirmed; the rest show "cost unknown". For the detailed rules, see the [usage measuring rules](aml/references/telemetry.md).
- **Sending to Langfuse** — not supported in the first Codex edition.

## Moving a project from Claude Code to Codex

Keep using the existing plan and record files, and prepare the Codex project guide file.

1. Check that the project folder has `spec.md`·`task.md`·`progress.md`, and that "How to check" in `CLAUDE.md` has the run and test commands.
2. **Only if there is no** `AGENTS.md`, ask Codex: "Leave spec.md·task.md·progress.md as they are, and create only AGENTS.md in aml's AGENTS template format, carrying over what's in CLAUDE.md (especially How to check). Don't change any other file."
3. Check with `$aml:doctor`.
4. Carry on with `$aml:go`.

If `AGENTS.md` already exists, leave it; if it differs from `CLAUDE.md`, check which is right and fix it yourself. `REVIEW.md` is shared by both tools. Codex doesn't read rule cards in `.claude/skills/`, so rewrite only the rules you want to keep applying with `$aml:rule`. Use one tool at a time, and commit before switching. For details, see the [switch guide](aml/references/switching.md).

For the other direction (Codex → Claude Code), see the [Claude Code edition guide](../claude-code/README.md#moving-a-project-from-codex-to-claude-code).

## Tests (when changing the repository)

```bash
bash codex/tests/test-templates.sh   # whether the 5 common templates match across editions
python3 codex/tests/test_observe.py  # measuring and summary numbers
bash codex/tests/test-package.sh     # package structure (with the codex command, also an isolated install and the skill list)
```

These tests are for repository contributors. On Windows, use Git Bash for the bash tests and `PYTHONUTF8=1 python` for the Python test if `python3` opens the Microsoft Store. Some tests assume Linux paths; see the [test notes](../README.md#tests).
