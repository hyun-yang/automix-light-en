"""test_testlock.py — checks for testlock.py (lock bookkeeping for /aml:test), standard library only.

Usage (from the repository root): python3 <edition>/tests/test_testlock.py
Builds temporary git repositories and actually runs state detection, locking, comparison, approval
history, mutation restore, and unlocking. This file is identical in all three editions (claude-code, codex, copilot).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "aml" / "scripts" / "testlock.py"
REPO = HERE.parent.parent

TASKS = """# Tasks — calculator

## 1. Add and subtract

- [ ] 1.1 add
- [ ] 1.2 subtract
- [ ] 1.3 change screen colors
"""


class Project:
    """One temporary aml project (git repository + spec.md · task.md)."""

    def __init__(self, git=True):
        self.dir = Path(tempfile.mkdtemp(prefix="testlock-"))
        self.home = Path(tempfile.mkdtemp(prefix="testlock-home-"))
        self.env = dict(os.environ)
        self.env.update({
            "HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8",
        })
        self.env.pop("GIT_CONFIG_GLOBAL", None)
        self.write("spec.md", "# Calculator\n")
        self.write("task.md", TASKS)
        self.write("progress.md", "# Progress\n")
        self.write("src/calc.py", "def add(a, b):\n    raise NotImplementedError\n")
        if git:
            self.git("init", "-q")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "plan")

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)
        shutil.rmtree(self.home, ignore_errors=True)

    def path(self, rel):
        return self.dir / rel

    def write(self, rel, text):
        p = self.path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def read(self, rel):
        return self.path(rel).read_text(encoding="utf-8")

    def git(self, *args):
        r = subprocess.run(["git", *args], cwd=self.dir, env=self.env,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            raise AssertionError("git %s failed: %s" % (" ".join(args), r.stderr))
        return r.stdout

    def tl(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.dir, env=self.env,
                           capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def head_subject(self):
        return self.git("log", "-1", "--format=%s").strip()

    def head_files(self):
        out = self.git("-c", "core.quotepath=false", "show", "--name-only", "--format=", "HEAD")
        return set(out.split())

    def check_task(self, tid):
        text = self.read("task.md").replace("- [ ] %s " % tid, "- [x] %s " % tid)
        self.write("task.md", text)
        self.git("commit", "-q", "-am", "feat: %s" % tid)

    def lock(self, extra=()):
        """Normal test-first path: start → write tests → lock."""
        code, out = self.tl("start")
        assert code == 0, out
        self.write("tests/test_calc.py", "def test_add():\n    assert add(2, 3) == 5\n")
        self.write("tests/test_sub.py", "def test_sub():\n    assert sub(5, 3) == 2\n")
        self.write("pytest.ini", "[pytest]\n")
        self.write("src/calc.py", "def add(a, b):\n    raise NotImplementedError\n\n"
                                  "def sub(a, b):\n    raise NotImplementedError\n")
        args = ["lock", "--feature", "calculator", "--task", "1.1", "--task", "1.2",
                "--test", "1.1=tests/test_calc.py::test_add",
                "--test", "1.2=tests/test_sub.py::test_sub",
                "--command", "python3 -m pytest -q",
                "--file", "tests/test_calc.py", "--file", "tests/test_sub.py",
                "--file", "pytest.ini", "--also", "src/calc.py", *extra]
        return self.tl(*args)


class TestLockFlow(unittest.TestCase):
    def setUp(self):
        self.p = Project()

    def tearDown(self):
        self.p.close()

    # ── State ──────────────────────────────────────────────────────────────

    def test_status_new_then_none(self):
        code, out = self.p.tl("status")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("state: new round"), out)
        for tid in ("1.1", "1.2", "1.3"):
            self.p.check_task(tid)
        code, out = self.p.tl("status")
        self.assertTrue(out.startswith("state: no targets"), out)

    def test_status_lists_uncommitted_changes(self):
        self.p.write("notes.txt", "user notes\n")
        code, out = self.p.tl("status")
        self.assertIn("notes.txt", out)

    # ── Lock ──────────────────────────────────────────────────────────────

    def test_lock_commits_only_listed_files(self):
        self.p.write("draft.txt", "a user file that must not be committed\n")
        code, out = self.p.lock()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.p.head_subject(), "test: lock — calculator")
        files = self.p.head_files()
        self.assertEqual(files, {"tests/test_calc.py", "tests/test_sub.py", "pytest.ini",
                                 "src/calc.py", ".aml/LOCKED"})
        self.assertTrue(self.p.path("draft.txt").exists())
        lock = json.loads(self.p.read(".aml/LOCKED"))
        self.assertEqual(sorted(lock["files"]), ["pytest.ini", "tests/test_calc.py", "tests/test_sub.py"])
        self.assertNotIn("src/calc.py", lock["files"])   # stubs are committed only, not protected
        code, out = self.p.tl("status")
        self.assertTrue(out.startswith("state: go in progress"), out)
        self.assertIn("1.1", out)
        self.assertIn("1.2", out)

    def test_lock_refuses_without_git(self):
        q = Project(git=False)
        try:
            code, out = q.tl("start")
            self.assertEqual(code, 1, out)
            self.assertIn("git", out)
        finally:
            q.close()

    def test_lock_refuses_file_dirty_at_start(self):
        self.p.write("src/calc.py", "# half-written user code\n")
        code, out = self.p.lock()
        self.assertEqual(code, 1, out)
        self.assertIn("src/calc.py", out)
        self.assertFalse(self.p.path(".aml/LOCKED").exists())

    def test_lock_refuses_other_staged_file(self):
        self.p.write("other.txt", "x\n")
        self.p.git("add", "other.txt")
        code, out = self.p.lock()
        self.assertEqual(code, 1, out)
        self.assertIn("other.txt", out)
        self.assertFalse(self.p.path(".aml/LOCKED").exists())

    def test_lock_refuses_unknown_or_done_task(self):
        self.p.check_task("1.1")
        code, out = self.p.lock()
        self.assertEqual(code, 1, out)
        self.assertIn("1.1", out)

    def test_lock_refuses_second_round(self):
        self.assertEqual(self.p.lock()[0], 0)
        code, out = self.p.tl("start")
        self.assertEqual(code, 1, out)

    # ── Compare ──────────────────────────────────────────────────────────────

    def test_check_lists_tests_for_current_task(self):
        self.p.lock()
        code, out = self.p.tl("check", "--task", "1.1")
        self.assertEqual(code, 0, out)
        must, may = out.split("tests that may still fail:")
        self.assertIn("tests/test_calc.py::test_add", must)
        self.assertNotIn("tests/test_sub.py::test_sub", must)
        self.assertIn("tests/test_sub.py::test_sub", may)
        self.p.check_task("1.1")
        code, out = self.p.tl("check", "--task", "1.2")
        must, may = out.split("tests that may still fail:")
        self.assertIn("tests/test_calc.py::test_add", must)
        self.assertIn("tests/test_sub.py::test_sub", must)

    def test_check_catches_shell_edit_and_delete(self):
        self.p.lock()
        self.p.write("tests/test_calc.py", "def test_add():\n    assert True\n")
        code, out = self.p.tl("check")
        self.assertEqual(code, 1, out)
        self.assertIn("modified: tests/test_calc.py", out)
        self.p.path("tests/test_sub.py").unlink()
        code, out = self.p.tl("check")
        self.assertIn("deleted: tests/test_sub.py", out)

    def test_check_catches_staged_change(self):
        self.p.lock()
        self.p.write("pytest.ini", "[pytest]\naddopts = -k 'not add'\n")
        self.p.git("add", "pytest.ini")
        code, out = self.p.tl("check")
        self.assertEqual(code, 1, out)
        self.assertIn("modified: pytest.ini (working tree, staged)", out)

    def test_new_test_file_is_listed_not_blocked(self):
        self.p.lock()
        self.p.write("tests/test_bug_12.py", "def test_bug():\n    assert add(0, 0) == 0\n")
        code, out = self.p.tl("check")
        self.assertEqual(code, 0, out)
        self.assertIn("new test file: tests/test_bug_12.py", out)

    # ── Approval history ─────────────────────────────────────────────────────────

    def test_open_close_with_approval_record(self):
        self.p.lock()
        code, out = self.p.tl("open", "--file", "tests/test_calc.py", "--reason", "3+4 is 7")
        self.assertEqual(code, 0, out)
        self.p.write("tests/test_calc.py", "def test_add():\n    assert add(3, 4) == 7\n")
        code, out = self.p.tl("close", "--file", "tests/test_calc.py")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.p.head_subject(), "test: expected value change — 3+4 is 7")
        self.assertEqual(self.p.head_files(), {"tests/test_calc.py", ".aml/LOCKED"})
        self.assertEqual(self.p.tl("check")[0], 0)
        code, out = self.p.tl("report")             # no approval record in progress.md yet
        self.assertEqual(code, 1, out)
        self.assertIn("approval unverified: 1", out)
        self.p.write("progress.md", "# Progress\n\n- Approved: 3+4 is 7 (user)\n")
        code, out = self.p.tl("report")
        self.assertEqual(code, 0, out)
        self.assertIn("approval recorded: 1", out)

    def test_reason_must_appear_as_approval_line(self):
        self.p.lock()
        self.p.tl("open", "--file", "tests/test_calc.py", "--reason", "fix")
        self.p.write("tests/test_calc.py", "def test_add():\n    assert add(1, 1) == 2\n")
        self.p.tl("close", "--file", "tests/test_calc.py")
        self.p.write("progress.md", "# Progress\n\n- Done: screen fix\n")   # 'fix' appears only by coincidence
        code, out = self.p.tl("report")
        self.assertEqual(code, 1, out)
        self.p.write("progress.md", "# Progress\n\n- Approved: fix (user)\n")
        self.assertEqual(self.p.tl("report")[0], 0)

    def test_report_flags_commit_outside_lock(self):
        self.p.lock()
        self.p.write("tests/test_calc.py", "def test_add():\n    assert True\n")
        self.p.git("commit", "-q", "-am", "feat: 1.1 add")
        code, out = self.p.tl("report")
        self.assertEqual(code, 1, out)
        self.assertIn("a commit outside the lock", out)
        self.assertIn("fingerprint differs: 1", out)

    def test_report_flags_forged_fingerprint(self):
        self.p.lock()
        self.p.write("tests/test_calc.py", "def test_add():\n    assert True\n")
        lock = json.loads(self.p.read(".aml/LOCKED"))
        lock["files"]["tests/test_calc.py"] = self.p.git("hash-object", "tests/test_calc.py").strip()
        self.p.write(".aml/LOCKED", json.dumps(lock))
        self.assertEqual(self.p.tl("check")[0], 1)   # differs from staged/committed, so check catches it
        self.p.git("commit", "-q", "-am", "commit with the fingerprint changed too")
        self.assertEqual(self.p.tl("check")[0], 0)   # once committed, check is fooled — report must catch it
        code, out = self.p.tl("report")
        self.assertEqual(code, 1, out)
        self.assertIn("without history", out)

    # ── Mutation check ─────────────────────────────────────────────────────

    def test_mutate_restores_exact_bytes_and_survives_interrupt(self):
        self.p.lock()
        original = "def add(a, b):\n    return a + b\n"
        self.p.write("src/calc.py", original)   # must come back exactly even with uncommitted edits
        code, out = self.p.tl("mutate-start", "--file", "src/calc.py")
        self.assertEqual(code, 0, out)
        self.p.write("src/calc.py", "def add(a, b):\n    return a - b\n")
        code, out = self.p.tl("status")          # suppose it stopped here
        self.assertTrue(out.startswith("state: restore pending"), out)
        code, out = self.p.tl("mutate-end")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.p.read("src/calc.py"), original)
        self.assertTrue(self.p.tl("status")[1].startswith("state: go in progress"))

    def test_mutate_refuses_locked_test_and_double_start(self):
        self.p.lock()
        code, out = self.p.tl("mutate-start", "--file", "tests/test_calc.py")
        self.assertEqual(code, 1, out)
        self.assertEqual(self.p.tl("mutate-start", "--file", "src/calc.py")[0], 0)
        code, out = self.p.tl("mutate-start", "--file", "src/calc.py")
        self.assertEqual(code, 1, out)
        self.p.tl("mutate-end")

    # ── Needs check ─────────────────────────────────────────────────────────

    def test_broken_or_missing_lock_needs_check(self):
        self.p.lock()
        self.p.write(".aml/LOCKED", "{broken JSON")
        code, out = self.p.tl("status")
        self.assertTrue(out.startswith("state: needs check"), out)
        self.p.path(".aml/LOCKED").unlink()
        code, out = self.p.tl("status")
        self.assertTrue(out.startswith("state: needs check"), out)
        self.assertIn("is gone", out)

    # ── Unlock and next round ─────────────────────────────────────────────

    def test_unlock_refuses_while_targets_remain(self):
        self.p.lock()
        code, out = self.p.tl("unlock")
        self.assertEqual(code, 1, out)
        self.assertIn("1.1", out)

    def test_unlock_refuses_report_problem_unless_accepted(self):
        self.p.lock()
        self.p.check_task("1.1")
        self.p.check_task("1.2")
        self.p.write("tests/test_calc.py", "def test_add():\n    assert True\n")
        self.p.git("commit", "-q", "-am", "changed secretly")
        self.assertEqual(self.p.tl("unlock")[0], 1)
        code, out = self.p.tl("unlock", "--accept", "the user reviewed and accepted it")
        self.assertEqual(code, 0, out)
        self.assertIn("the user reviewed and accepted it", self.p.git("log", "-1", "--format=%B"))

    def test_full_round_then_next_round(self):
        self.p.lock()
        self.p.check_task("1.1")
        self.assertTrue(self.p.tl("status")[1].startswith("state: go in progress"))
        self.p.check_task("1.2")
        code, out = self.p.tl("status")          # 1.3 (screen colors) remains even though it is not a target
        self.assertTrue(out.startswith("state: ready to finish"), out)
        code, out = self.p.tl("unlock")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.p.head_subject(), "test: unlock — calculator")
        self.assertFalse(self.p.path(".aml/LOCKED").exists())
        self.assertTrue(self.p.path("tests/test_calc.py").exists())   # the tests stay
        code, out = self.p.tl("status")
        self.assertTrue(out.startswith("state: new round"), out)        # 1.3 remains
        self.assertIn("last round", out)
        self.p.check_task("1.3")
        self.assertTrue(self.p.tl("status")[1].startswith("state: no targets"))
        self.p.write("task.md", self.p.read("task.md") + "- [ ] 2.1 multiply\n")
        self.assertTrue(self.p.tl("status")[1].startswith("state: new round"))

    # ── Paths ──────────────────────────────────────────────────────────────

    def test_paths_with_backslash_korean_and_space(self):
        self.p.tl("start")
        self.p.write("tests/café test.py", "def test_x():\n    assert 1 + 1 == 2\n")
        absolute = str(self.p.path("tests/café test.py"))
        code, out = self.p.tl("lock", "--feature", "calculator", "--task", "1.1",
                              "--test", "1.1=tests/café test.py::test_x",
                              "--command", "pytest", "--file", "tests\\café test.py")
        self.assertEqual(code, 0, out)
        lock = json.loads(self.p.read(".aml/LOCKED"))
        self.assertEqual(list(lock["files"]), ["tests/café test.py"])
        code, out = self.p.tl("open", "--file", absolute, "--reason", "path check")
        self.assertEqual(code, 0, out)


    def test_crlf_setting_does_not_look_like_a_change(self):
        self.p.git("config", "core.autocrlf", "true")
        self.p.tl("start")
        self.p.path("tests").mkdir()
        self.p.path("tests/test_crlf.py").write_bytes(b"def test_x():\r\n    assert 1 == 1\r\n")
        code, out = self.p.tl("lock", "--feature", "line endings", "--task", "1.1", "--test", "1.1=t",
                              "--command", "pytest", "--file", "tests/test_crlf.py")
        self.assertEqual(code, 0, out)
        code, out = self.p.tl("check")
        self.assertEqual(code, 0, out)


class TestSubfolderProject(unittest.TestCase):
    """When the aml project is a subfolder of a larger git repository (/aml:new does not create a new one inside an existing repository)."""

    def setUp(self):
        self.outer = Project()                      # outer repository
        sub = self.outer.dir / "apps" / "cart"
        sub.mkdir(parents=True)
        for name in ("spec.md", "task.md", "progress.md"):
            shutil.move(str(self.outer.dir / name), str(sub / name))
        shutil.move(str(self.outer.dir / "src"), str(sub / "src"))
        self.outer.git("add", "-A")
        self.outer.git("commit", "-q", "-m", "move into subfolder")
        self.p = Project.__new__(Project)           # same git and environment, only the root is the subfolder
        self.p.dir, self.p.home, self.p.env = sub, self.outer.home, self.outer.env

    def tearDown(self):
        self.outer.close()

    def test_full_round_in_subfolder(self):
        self.p.write("notes.txt", "user notes\n")
        code, out = self.p.lock()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.p.head_files(), {"apps/cart/tests/test_calc.py", "apps/cart/tests/test_sub.py",
                                               "apps/cart/pytest.ini", "apps/cart/src/calc.py",
                                               "apps/cart/.aml/LOCKED"})
        self.assertTrue(self.p.tl("status")[1].startswith("state: go in progress"))
        self.assertEqual(self.p.tl("check")[0], 0)
        self.p.write("tests/test_bug.py", "def test_b():\n    assert True\n")
        self.assertIn("new test file: tests/test_bug.py", self.p.tl("check")[1])
        self.p.write("tests/test_calc.py", "def test_add():\n    assert True\n")
        code, out = self.p.tl("check")
        self.assertEqual(code, 1, out)
        self.assertIn("modified: tests/test_calc.py", out)
        self.p.git("checkout", "--", "tests/test_calc.py")
        self.assertEqual(self.p.tl("report")[0], 0)
        self.p.check_task("1.1")
        self.p.check_task("1.2")
        code, out = self.p.tl("unlock")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.p.tl("status")[1].startswith("state: new round"))

    def test_dirty_file_at_start_is_refused_in_subfolder(self):
        self.p.write("src/calc.py", "# half-written user code\n")
        code, out = self.p.lock()
        self.assertEqual(code, 1, out)
        self.assertIn("src/calc.py", out)


class TestMutatePath(unittest.TestCase):
    def test_mutate_end_refuses_record_outside_project(self):
        p = Project()
        try:
            p.write("src/calc.py", "x = 1\n")
            self.assertEqual(p.tl("mutate-start", "--file", "src/calc.py")[0], 0)
            rec = json.loads(p.read(".aml/mutate/record.json"))
            outside = "outside-%s.py" % p.dir.name      # a name that cannot clash with leftovers from other runs
            rec["file"] = "../" + outside
            p.write(".aml/mutate/record.json", json.dumps(rec))
            code, out = p.tl("mutate-end")
            self.assertEqual(code, 1, out)
            self.assertFalse((p.dir.parent / outside).exists())
        finally:
            p.close()


class TestCopies(unittest.TestCase):
    def test_three_copies_are_identical(self):
        copies = [REPO / d / "aml" / "scripts" / "testlock.py" for d in ("claude-code", "codex", "copilot")]
        present = [c for c in copies if c.exists()]
        if len(present) < 2:
            self.skipTest("no copies from other editions (standalone install)")
        first = present[0].read_bytes()
        for c in present[1:]:
            self.assertEqual(c.read_bytes(), first, "%s differs from %s" % (c, present[0]))


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    if result.wasSuccessful():
        print("OK: test_testlock passed (%d checks)" % result.testsRun)
        sys.exit(0)
    sys.exit(1)
