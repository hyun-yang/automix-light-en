# automix-light (aml) — English edition

> A Claude Code · Codex · Copilot CLI plugin for people building their first app. A light, English version of automix that guides you from planning through building, checking, and improving after use.
>
> The Korean version is available at [hyun-yang/automix-light](https://github.com/hyun-yang/automix-light).

After installing AML, start with the **[beginner-friendly visual guide](manual/automix-light-manual-en.html)**. It explains planning with `new`, building with `go`, and KK, UK, KU, and UU through one example. Open the HTML file in your browser; on GitHub, download it first. The guide works offline.

Based on Anthropic's [AI-Native SDLC playbook](https://claude.com/blog/the-ai-native-sdlc-playbook), **with the development process simplified so someone building an app alone can follow it.** The core idea is to write down the result of each step as a document, and to work from that document in the next step.

You shape the idea, plan the build, build the app, and check it. Problems and wanted features you find while using the finished app go into the next round of work.

| Step | What gets recorded |
|---|---|
| Planning (`intent.md`) | Why the app is being built and the problem it solves |
| Requirements (`spec.md`) | Features needed and the done criteria |
| Task plan (`task.md`) | Order of work, files to change, expected risks, how to check |
| Build and check (code + `progress.md`) | What was built, check results, time taken and cost |
| Code review | Bugs, security problems, whether requirements are met |
| Improving after use | Small fixes go into `task.md`; new features or changes of direction go into `intent.md` |

Command definitions, templates, and work results are all markdown files. The only running code is the usage-recording script (`observe.py`) and the test-lock script (`testlock.py`) (both Python standard library only), and the blocking hook of the Claude Code and Copilot CLI editions (`aml-guard.sh`, plus the Copilot edition's `aml-guard.ps1` and shared `aml-guard.py`).

## Which tool do you use?

The same workflow works in all three tools. Follow the instructions for your operating system below, then see the README for your tool for more detail.

| Tool | Install guide |
|---|---|
| Claude Code | [`claude-code/README.md`](claude-code/README.md) |
| Codex | [`codex/README.md`](codex/README.md) |
| GitHub Copilot CLI | [`copilot/README.md`](copilot/README.md) |

## Install on Windows 11

Enter these commands in **Windows Terminal (PowerShell)**. You do not need to open Git Bash to install the plugin.

**1. Install the prerequisites.**

- [Git for Windows](https://git-scm.com/download/win) provides `git clone` and the `bash` used internally by the Claude Code safety-net hook. The Copilot Windows hook uses PowerShell and Python instead. Keep the default installer settings.
- [Python 3](https://www.python.org/downloads/windows/) is needed for usage records and the safety-net hooks. Select **"Add python.exe to PATH"** during installation. The plugins can install without Python, but those features will not work.

**2. Open Windows Terminal** from the Start menu and select a PowerShell tab. If you just installed the prerequisites, open a new terminal so it can find `git` and `python`.

**3. Download the repository.**

```powershell
git clone https://github.com/hyun-yang/automix-light-en.git
cd automix-light-en
```

**4. Run the commands for your tool.**

| Tool | Run in PowerShell |
|---|---|
| Claude Code | `powershell -ExecutionPolicy Bypass -File claude-code\install.ps1` → copy the printed `/plugin marketplace add C:/Users/.../.claude-marketplaces/automix-light-en` command into Claude Code, then run `/plugin install aml@automix-light-en` |
| Codex | `codex plugin marketplace add "$PWD\codex"` → `codex plugin add aml@automix-light-en` |
| GitHub Copilot CLI | `copilot plugin marketplace add "$PWD\copilot"` → `copilot plugin install aml@automix-light-en` |

In PowerShell, `$PWD` is the current folder, such as `C:\Users\...\automix-light-en`.

**If a command is blocked:**

- The Claude Code command uses `-ExecutionPolicy Bypass` for that invocation only. It does not change your computer's execution policy. Run the command as shown instead of launching `install.ps1` directly.
- If PowerShell blocks `codex.ps1`, follow [the execution-policy steps below](#codex-execution-policy-errors-on-windows), then retry the install. You can also use `codex.cmd` instead of `codex` without changing the policy.
- Windows may provide a Microsoft Store shortcut named `python3` that is not a working Python installation. The install scripts, hooks, and aml command instructions test `python3`, then `python`, then `py -3`, and use the first one that works. Use `python` when entering Python commands yourself if `python3` opens the Store.
- Keep Git for Windows installed: the Claude Code hook uses its `bash` internally. The Copilot Windows hook uses PowerShell and Python, so it does not require Bash on PATH. Git is still needed for repository work.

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

## Install on Ubuntu or macOS

Run these commands in a terminal. Git is required; `python3` is also needed for usage records and the safety-net hooks.

```bash
git clone https://github.com/hyun-yang/automix-light-en.git
cd automix-light-en
```

| Tool | Run in the terminal |
|---|---|
| Claude Code | `bash claude-code/install.sh` → enter the printed `/plugin marketplace add ...` command in Claude Code, then `/plugin install aml@automix-light-en` |
| Codex | `codex plugin marketplace add "$PWD/codex"` → `codex plugin add aml@automix-light-en` |
| GitHub Copilot CLI | `copilot plugin marketplace add "$PWD/copilot"` → `copilot plugin install aml@automix-light-en` |

**Install either this English edition or the Korean edition, not both, in the same tool.** They use the same command names (`/aml:go`, `$aml:go`), so it would be hard to tell which one runs.

## Commands

| What it does | Claude Code | Codex | Copilot CLI |
|---|---|---|---|
| Shapes the idea through questions and answers and creates `intent.md`, `spec.md`, `task.md`, `progress.md` | `/aml:new "one-line idea"` | `$aml:new` | `/aml:new` |
| Builds and checks the tasks in `task.md` in order, records the results, and commits per task | `/aml:go` | `$aml:go` | `/aml:go` |
| Checks bugs, security problems, and whether requirements are met before committing (doesn't change code) | `/aml:review` | `$aml:review` | `/aml:review` |
| Turns problems and wanted features found while using the app into next tasks or a new plan | `/aml:next` | `$aml:next` | `/aml:next` |
| Writes development rules that prevent repeated mistakes | `/aml:rule` | `$aml:rule` | `/aml:rule` |
| Shows progress, done-criteria pass rate, and total time and cost | `/aml:status` | `$aml:status` | `/aml:status` |
| Checks you're ready to start work (doesn't change files) | `/aml:doctor` | `$aml:doctor` | `/aml:doctor` |
| Before building, a helper that doesn't look at the implementation writes tests first and locks them; after building, it checks that the tests catch problems and releases the lock (optional, usually recommended) — once before and once after `/aml:go` | `/aml:test` | `$aml:test` | `/aml:test` |

The plan and record files (`intent.md`·`spec.md`·`task.md`·`progress.md`·`REVIEW.md`) have the same format in all three tools, so you can move a project in progress to another tool and carry on. Only the project guide file (`CLAUDE.md` ↔ `AGENTS.md`) and the rule card location (`.claude/skills/` ↔ `.agents/skills/`) differ, and Codex and Copilot CLI both use `AGENTS.md` and `.agents/skills/`. The switching steps are in each folder's README. Use one tool at a time.

## Commands and the software development life cycle (SDLC)

The software development life cycle (SDLC) covers planning an idea, building it, checking it, and improving it through use. AML commands support these stages and leave the following results.

The commands below use Codex syntax. In Claude Code and Copilot CLI, use `/aml:` instead of `$aml:` (for example, `/aml:new`).

| SDLC phase | AML command | Output | What it holds |
|---|---|---|---|
| Planning | `$aml:new` | `intent.md` | Why you are building it and your original request, in your own words |
| Requirements | `$aml:new` | `spec.md` | Features, decisions, references, concerns, and done criteria |
| Design / Task planning | `$aml:new` | `task.md`, mockups when needed, project guide file | Work order with Files / Risk / Proof; project guidance and rules |
| Implementation | `$aml:go` | Code, per-task commits, `progress.md` | Tasks built in order, with notes on what changed and why |
| Testing / Verification | `$aml:go` | Checked done criteria in `spec.md`, check results in `progress.md` | Checks by actually running things, including notes on anything that could not be checked |
| Test-first (optional stage) | `$aml:test` | Locked tests, must-pass examples in `spec.md`, the example table and mutation-check results in `progress.md` | Fixes the grading criteria first with examples chosen before building, then checks after building that the tests are real |
| Review | `$aml:go`, `$aml:review` | Review results in `progress.md`, using `REVIEW.md` as the checklist | Bugs, safety, and promises kept |
| Maintenance / Next iteration | `$aml:next`, `$aml:rule` | Next tasks or a new `intent.md` entry; rules in the project guide or rule cards | Feedback from use and rules that prevent repeated mistakes |
| Readiness check (across stages) | `$aml:doctor` | Readiness results shown in the conversation | Checks plan and guide files, available tools, and other prerequisites without changing files |
| Progress check (across stages) | `$aml:status` | Progress summary shown in the conversation | Available progress, done-criteria, time, token, and cost information without changing files |

The project guide file is `CLAUDE.md` for Claude Code and `AGENTS.md` for Codex and Copilot CLI. Planning creates the guide if it is missing and leaves an existing guide intact. Mockups are created when needed.

Claude Code uses a separate checking agent (`verifier`). Codex uses a self-check by default and records an independent check only when the work was actually checked by a separate agent. Copilot CLI also records an independent check only when `verifier` was actually called. See [Differences between editions](#differences-between-editions) below for details.

## Good planning starts with finding the missing questions

Asking “What would you like to build?” once does not reveal every requirement. **AML organizes clear requirements, makes hard-to-express criteria concrete, and helps you find answers you do not yet know and things you have not thought of.**

The example below shows how this works when planning a small to-do app.

| Area of thought | What you might think | How AML helps | What goes into the plan |
|---|---|---|---|
| **✓ KK — I can clearly say what I want**<br>Known Knowns | “I want to write down tasks and mark them as done.” | Records clear requirements without asking you to repeat them | **Required features** |
| **◉ UK — It is hard to explain, but I know it when I see it**<br>Unknown Knowns | “Of course it should be easy to use… I like this screen.” | Checks criteria you took for granted and left unsaid; if they are hard to describe, compares 3–4 different screen mockups | **Chosen screen and criteria** |
| **? KU — I know what I do not know, but I do not have an answer yet**<br>Known Unknowns | “I do not know how to save the tasks.” | Asks one question at a time with plain choices, such as “Will you use this only on this device, or on other devices too?” | **Choices and reasons** |
| **✦ UU — I do not yet know what I have missed**<br>Unknown Unknowns | “I had not thought about what happens after closing the app.” | Shows what people usually decide for this kind of app and helps uncover missing questions | **New questions to answer** |

### From why to build it to how to build it

```mermaid
flowchart TD
    KK["✓ KK<br/>I can clearly say<br/>what I want"] --> RECORD["Record the requirements"]
    UK["◉ UK<br/>Hard to explain,<br/>but I know it when I see it"] --> COMPARE["Compare mockups to discover<br/>preferences and criteria"]
    KU["? KU<br/>I know what I do not know,<br/>but have no answer yet"] --> OPTIONS["Consider choices one at a time;<br/>ask for a recommendation if unsure"]
    UU["✦ UU<br/>I do not yet know<br/>what I have missed"] --> DISCOVER["Look at common decisions<br/>to uncover missing questions"]
    DISCOVER --> KU
    COMPARE --> CHOICE["Record choices and reasons"]
    OPTIONS --> CHOICE
    RECORD --> PLAN["Record required features,<br/>choices, and done criteria"]
    CHOICE --> PLAN
    PLAN --> BUILD["Build"]
    BUILD --> CHECK["Run it and check<br/>that it works as agreed"]
```

> **If something is hard to explain, compare examples. If you do not know the answer, ask for a recommendation.**<br>
> “I am not sure — please recommend an option” is a valid answer. AML explains its recommendation and the reason for it.<br>
> UK brings out preferences and criteria you already have; KU helps you decide on an answer you do not yet have.

**Discover → Choose → Check**

`UU: I had not thought about reopening the app` → `KU: Should the list be saved?` → `Decision: Please save it` → `Check: Reopen the app and see whether the list is still there`

These four areas are not types of people. All four can be present in the same person's idea. **Once a missing question is found, decide on an answer and check the result in the working app.**

## Differences between editions

| | Claude Code edition | Codex edition | Copilot CLI edition |
|---|---|---|---|
| Blocking risky actions | The AML hook blocks committing `.env`, changing test files while fixing a bug, and force push · hard reset | This version has no AML-specific blocking hook. Codex's permission, sandbox, and approval settings apply depending on your environment, and don't guarantee the same blocking as the Claude edition's AML hook | The AML hook blocks the same three kinds of actions as the Claude Code edition and shows why. If the hook runs past its time limit (10 seconds), Copilot doesn't block the action |
| Final check | A separate checking agent (`verifier`) runs things itself to check | Self-check by default. Recorded as "independent check" only when the check was actually handed to a separate agent | Calls the checking agent (`verifier`), and records "independent check" only when it was actually called |
| Test-first (`test`, optional) | The `test-writer` agent writes them without looking at the implementation, and the AML hook blocks edits to locked tests | Handed to a separate agent only when allowed; otherwise written in the same session before the implementation. Edits to locked tests are not blocked automatically; the pre-commit check and the finish check compare file fingerprints to reveal changes | The `test-writer` agent writes them, and the AML hook blocks edits to locked tests |
| Usage numbers | Model, time taken, tokens, est. cost. Sending to [Langfuse](https://langfuse.com) is optional and **off by default** | Model, time taken, tokens. Shows `Usage: no record` when the numbers can't be confirmed. Models without a confirmed price show "cost unknown". No Langfuse sending | Model, time taken, tokens, and the AI credits Copilot recorded. `Usage: no record` when the numbers can't be confirmed. Dollar cost shows "cost unknown". No Langfuse sending |

## Repository layout

```text
README.md                           this document — pick a tool
manual/automix-light-manual-en.html  beginner-friendly visual guide after installation
claude-code/                        Claude Code edition
  .claude-plugin/marketplace.json   marketplace settings
  aml/                              plugin (commands · agents · hooks · scripts · templates · references)
  install.sh                        marketplace install script (Ubuntu and macOS)
  install.ps1                       marketplace install script (Windows PowerShell)
  tests/                            basic behavior tests
codex/                              Codex edition
  .agents/plugins/marketplace.json  marketplace settings
  aml/                              plugin (skills · scripts · templates · references)
  tests/                            template match · measuring · package structure checks
copilot/                            GitHub Copilot CLI edition
  .github/plugin/marketplace.json   marketplace settings
  aml/                              plugin (skills · agents · hooks · scripts · templates · references)
  tests/                            template match · safety net · measuring · package structure checks
```

The three `aml/` folders don't refer to each other. The 5 common templates (spec · task · progress · intent · review) are included with identical content in all three editions, and `codex/tests/test-templates.sh` and `copilot/tests/test-templates.sh` check that they match.

## Tests

```bash
bash claude-code/tests/e2e-smoke-guard.sh     # blocking risky actions: 6 groups of cases
bash claude-code/tests/e2e-smoke-observe.sh   # usage records and install result
bash codex/tests/test-templates.sh            # whether the common templates match across two editions
python3 codex/tests/test_observe.py           # Codex measuring and summary numbers
bash codex/tests/test-package.sh              # Codex package structure (with the codex command, also an isolated install)
bash copilot/tests/test-templates.sh          # whether the common templates match across three editions
bash copilot/tests/test-guard.sh              # Copilot edition blocking of risky actions
python3 copilot/tests/test_observe.py         # Copilot measuring and summary numbers
bash copilot/tests/test-package.sh            # Copilot package structure (with the copilot command, also an isolated install)
```

These tests are written for Ubuntu. On Windows, run the bash tests in Git Bash; some assume Linux paths or call `python3` internally and may fail there. In Git Bash, use `PYTHONUTF8=1 python` for a Python test if `python3` opens the Microsoft Store (for example, `PYTHONUTF8=1 python codex/tests/test_observe.py`). Run tests that require Linux paths in Ubuntu or WSL.

## More

- [`claude-code/aml/README.md`](claude-code/aml/README.md) — what each command does, how planning questions work, Langfuse setup
- [`claude-code/aml/Example.md`](claude-code/aml/Example.md) — a full walkthrough from planning through building, checking, and improving
- [`claude-code/aml/references/`](claude-code/aml/references/) — how the documents connect step to step, adding blocking rules, growing the project
- [`codex/aml/references/`](codex/aml/references/) — the Codex edition's switch prep, checking the done criteria, measuring rules
- [`copilot/aml/references/`](copilot/aml/references/) — the Copilot CLI edition's switch prep, checking the done criteria, measuring rules

## License

[MIT](LICENSE)
