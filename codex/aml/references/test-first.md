# Test-first — writing tests without looking at the implementation

$aml:test follows this guide when writing tests. Tests are the **grading criteria**. Tests written by looking at the implementation copy "what the code does right now" and treat bugs as correct behavior. So write from the requirements only, without looking at the implementation.

## Who writes them

- **A separate helper (a subagent, etc.)** — hand it over only when one is available and the user or project instructions allow it. Pass only this document and the "What you receive" items below, not the contents of implementation files. Record `Written by: separate helper (<who/how>)` only when you actually handed it over and got the result back.
- **The same session** — if no helper is available, write them in the same session, **before** writing the implementation, following this document. Record `Written by: same session, before implementation`. Don't claim work you didn't do.

## Rules for whoever writes the tests


Whoever writes the tests **creates test files only.** Do not create or change implementation files, empty stubs, or config files. If a config change is truly needed, say so in your report and leave it to $aml:test.

## What you receive

- The project location
- The must-pass examples (number · situation · what you do · what should come out) — chosen by the user
- The related done criteria, the task line in task.md, and the `Interface:` line under it (file location · function name · input/output)
- The test tool and the test command
- (Only when strengthening at the finish) a description of the behavior the tests missed — in words, not code

## Do not read

- The body (implementation) of the files named in the interface. You don't need to open even an empty stub — the `Interface:` line is all you need.
- The implementation of existing features. Confirm existing behavior that must not change by **running it** (put values in and look at the result), not by reading the code.
- You may read spec.md, task.md, the test tool configuration, existing test files (to match their style), and test results.

No tool can enforce this promise. Keeping it is what makes this step worth doing.

## Writing rules

1. **Write expected values as concrete values you worked out by hand.** Don't recompute the implementation's formula inside the test.
   - Wrong: `assert price(100) == 100 * 1.1` (copies the formula — passes even if the formula is wrong)
   - Right: `assert price(100) == 110`
2. **Use mocks only for the outside world** (network · time · external services · randomness). Don't write tests that only check "the mock was called" — check the resulting values.
3. **Don't write weak checks.** Don't settle for `not null`, `toBeDefined`, or a truthy or falsy result. Checking only that no exception was raised, checking only the type, or counting items without checking their contents is also too weak.
4. **Don't use skip, only, or xfail, and don't comment out tests.**
5. **For each behavior, add at least one check beyond the examples the user chose** — either another example or a property check. This keeps a fake implementation that only handles the example inputs from passing.
   - Examples of property checks: undoing a change restores the original value · a sorted result is in ascending order · a total equals the sum of its items.
   - Stay within the test tool already in use. Don't bring in a new library.
6. **If the task changes existing behavior, also write tests that pin down the behavior that must not change** (regression protection).
7. **Make the task number recognizable from the test name or file name** (e.g. `test_t1_2_subtract_negative`). Follow the usual conventions for test locations and names (`tests/`, `test_*.py`, `*.test.ts`, etc.).
8. **When strengthening tests at the end, write only in new files.** Don't change existing test files.

## Self-check before you finish

1. Actually run the tests.
   - For test-first: new-behavior tests **should fail** (there is no implementation yet). Check that they fail because of "not implemented yet" or "wrong value". If they fail with import or syntax errors, fix the tests. Tests for existing behavior that must not change should pass now.
   - When strengthening tests at the end: they should pass against the current implementation.
2. Go over writing rules 1–4 once more for every test.
3. Think it through by hand: could "a fake implementation that always returns the same value" or "a fake implementation that only handles the inputs in the table" pass these tests? If so, add examples.

## Report format

In English. Write "what you put in · what should come out" in words and values a beginner can read, not code. In exactly this order:

```
Written: N tests (M files) · Written by: <separate helper (who/how) | same session, before implementation>

Task → test names
- 1.1: tests/test_calc.py::test_t1_1_add_basic, tests/test_calc.py::test_t1_1_add_negative
- 1.2: tests/test_calc.py::test_t1_2_subtract_basic

Example table
| No. | Task | Test name | What you put in | What should come out | Source |
|---|---|---|---|---|---|
| 1 | 1.1 | test_t1_1_add_basic | 2 and 3 | 5 | user-chosen example 1 |
| 2 | 1.1 | test_t1_1_add_negative | -2 and -3 | -5 | example added by the AI |

Run results
- New behavior: N failing — not implemented yet a / wrong value b
- Existing behavior that must not change: K passing
- Import or syntax errors: 0

Protected files: tests/test_calc.py
Left to $aml:test: none
```
