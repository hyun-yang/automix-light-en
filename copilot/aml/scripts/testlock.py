#!/usr/bin/env python3
"""testlock.py — lock bookkeeping for /aml:test (standard library only).

/aml:test and /aml:go hand fixed calculations to this script instead of to instructions.
Run it from the project root (where spec.md and task.md live).

  status                         report the current state (first line: "state: …")
  start                          begin test-first — check git, remember files with uncommitted changes
  lock --feature F --task N … --test N=name … --command C --file P … [--also P …]
                                 commit tests (--file, protected) and empty stubs/plan docs (--also,
                                 committed only) together with .aml/LOCKED as "test: lock — F"
  check [--task N]               did a locked file change, and which tests must pass now
  open --file P --reason R       briefly open one file for a single expected-value change the user approved
  close --file P                 lock it again and commit as "test: expected value change — R"
  mutate-start --file P          keep the original before breaking code on purpose
  mutate-end                     restore the original and confirm the fingerprint matches
  report                         changes since the round began: approval recorded / unverified / fingerprint differs
  unlock [--accept reason]       release the lock and commit as "test: unlock — F"

Exit codes: 0 = fine, 1 = refused or problems found, 2 = usage error.
The lock makes secret changes visible; it cannot make them impossible. report reveals what it cannot block.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

LOCK = ".aml/LOCKED"
START = ".aml/test-start.json"
MUT_DIR = ".aml/mutate"
MUT_REC = MUT_DIR + "/record.json"
MUT_COPY = MUT_DIR + "/original"

TASK_RE = re.compile(r"^\s*[-*]\s+\[( |x|X)\]\s+(\d+(?:\.\d+)*)(?=[\s:.)]|$)")

# Common test file locations and names (same as the safety net's FIXING list) — used only to report new test files.
TEST_PATTERNS = (
    "*/tests/*", "*/test/*", "*/__tests__/*", "tests/*", "test/*", "__tests__/*",
    "*test_*.py", "*_test.py", "*_test.go", "*_test.rb", "*_spec.rb", "*_test.dart",
    "*.test.js", "*.test.jsx", "*.test.ts", "*.test.tsx",
    "*.spec.js", "*.spec.jsx", "*.spec.ts", "*.spec.tsx", "*.spec.dart", "*Test.java", "*Tests.cs",
)


class Refuse(Exception):
    """Tell the user why and exit with code 1."""


# ── Basic helpers ──────────────────────────────────────────────────────────

def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    try:
        return sha_bytes(Path(path).read_bytes())
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        return None


def _run(root, args):
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True)
    except FileNotFoundError:
        return 127, b"", "git command not found"
    return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")


def git(root, *args):
    code, out, err = _run(root, args)
    return code, out.decode("utf-8", "replace"), err


def git_bytes(root, *args):
    return _run(root, args)


def is_repo(root):
    return git(root, "rev-parse", "--is-inside-work-tree")[0] == 0


def has_head(root):
    return git(root, "rev-parse", "--verify", "-q", "HEAD")[0] == 0


def zlist(root, *args):
    code, out, _ = git(root, *args)
    if code != 0:
        return []
    return [p for p in out.split("\0") if p]


def norm(root, p):
    """Turn a path from a tool (absolute, backslashes, ./) into a root-relative '/' path."""
    p = p.strip().replace("\\", "/")
    if os.path.isabs(p) or re.match(r"^[A-Za-z]:/", p):
        try:
            p = os.path.relpath(os.path.realpath(p), os.path.realpath(root)).replace("\\", "/")
        except ValueError:
            raise Refuse("file is outside the project: %s" % p)
    while p.startswith("./"):
        p = p[2:]
    p = re.sub(r"/+", "/", p)
    if not p or p == "." or p.startswith("../") or p == "..":
        raise Refuse("file is outside the project: %s" % p)
    return p


def is_test_path(p):
    return any(fnmatch.fnmatchcase(p, pat) for pat in TEST_PATTERNS)


def read_tasks(root):
    """task.md task number → done or not. If a number appears more than once, all must be checked."""
    path = Path(root) / "task.md"
    if not path.is_file():
        raise Refuse("task.md not found — start with /aml:new.")
    done = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = TASK_RE.match(line)
        if m:
            tid, ok = m.group(2), m.group(1) != " "
            done[tid] = done.get(tid, True) and ok
    return done


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_json(root, rel, obj):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(dump(obj), encoding="utf-8", newline="\n")


def load_lock_text(text):
    d = json.loads(text)
    ok = (isinstance(d, dict) and d.get("version") == 1
          and isinstance(d.get("tasks"), list) and d["tasks"]
          and isinstance(d.get("tests"), dict) and isinstance(d.get("files"), dict)
          and isinstance(d.get("open"), dict) and isinstance(d.get("history"), list)
          and isinstance(d.get("command"), str) and isinstance(d.get("feature"), str))
    if not ok:
        raise ValueError("unexpected format")
    return d


def lock_commit(root):
    """This round's lock commit (the commit that most recently added .aml/LOCKED)."""
    code, out, _ = git(root, "log", "-1", "--format=%H", "--diff-filter=A", "--", LOCK)
    return out.strip() if code == 0 and out.strip() else None


def lock_in_head(root):
    return has_head(root) and git(root, "cat-file", "-e", "HEAD:./" + LOCK)[0] == 0


def inspect_lock(root):
    """(state, lock, problem sentence). state: none / ok / broken."""
    path = Path(root) / LOCK
    if not path.exists():
        if is_repo(root) and lock_in_head(root):
            return "broken", None, "The lock file is gone (without an unlock commit). The git history still has the lock."
        return "none", None, ""
    try:
        lock = load_lock_text(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return "broken", None, "The lock file (.aml/LOCKED) is broken."
    if not is_repo(root):
        return "broken", lock, "There is a lock file but this is not a git repository."
    if not lock_in_head(root):
        return "broken", lock, "The lock file was not committed (the lock commit may not have finished)."
    return "ok", lock, ""


def require_lock(root):
    state, lock, why = inspect_lock(root)
    if state == "none":
        raise Refuse("There are no locked tests (no .aml/LOCKED).")
    if state == "broken":
        raise Refuse(why + " → check the state with /aml:test.")
    return lock


def dirty_files(root):
    """Files with uncommitted changes (new files included, .aml/ excluded). Paths are project-relative."""
    # porcelain output is relative to the repository top, so strip the prefix when the project is a subfolder.
    prefix = git(root, "rev-parse", "--show-prefix")[1].strip()
    out = zlist(root, "status", "--porcelain", "-z", "-uall", "--", ".")
    files, skip = [], False
    for entry in out:
        if skip:
            skip = False
            continue
        code, path = entry[:2], entry[3:]
        if code[0] in "RC":
            skip = True   # for a rename, the next entry is the old name
        if prefix:
            if not path.startswith(prefix):
                continue
            path = path[len(prefix):]
        if not path.startswith(".aml/"):
            files.append(path)
    return files


def fingerprint(root, p):
    """Working-file fingerprint = the blob id git would store (stable under automatic line-ending conversion)."""
    if not (Path(root) / p).is_file():
        return None
    code, out, _ = git(root, "hash-object", "--", p)
    return out.strip() if code == 0 else None


def blob_id(root, ref):
    """Fingerprint of the content at a git point (":path" = staged, "HEAD:path" = committed). None if absent."""
    code, out, _ = git(root, "rev-parse", "-q", "--verify", ref)
    return out.strip() if code == 0 else None


def file_changes(root, lock):
    """Locked files that changed: [(kind, path, places)]. One line per file."""
    changes = []
    for p, want in sorted(lock["files"].items()):
        if p in lock["open"]:
            continue
        cur = fingerprint(root, p)
        places = []
        if cur != want:
            places.append("working tree")
        if blob_id(root, ":./" + p) != want:
            places.append("staged")
        if blob_id(root, "HEAD:./" + p) != want:
            places.append("committed")
        if places:
            changes.append(("deleted" if cur is None else "modified", p, places))
    return changes


def new_test_files(root, lock):
    found = set()
    lc = lock_commit(root)
    if lc:
        found.update(zlist(root, "diff", "--relative", "--name-only", "-z", "--diff-filter=A", lc, "HEAD"))
    found.update(zlist(root, "diff", "--cached", "--relative", "--name-only", "-z", "--diff-filter=A"))
    found.update(zlist(root, "ls-files", "--others", "--exclude-standard", "-z"))
    return sorted(p for p in found if is_test_path(p) and p not in lock["files"])


def commit(root, paths, *messages):
    args = ["commit", "-q"]
    for m in messages:
        args += ["-m", m]
    code, _, err = git(root, *args, "--", *paths)
    if code != 0:
        raise Refuse("could not commit: " + err.strip())
    return git(root, "rev-parse", "--short", "HEAD")[1].strip()


def last_round(root):
    code, out, _ = git(root, "log", "-1", "--format=%s%n%b", "--grep=^test: unlock", "--", ".")
    return [l for l in out.strip().splitlines() if l.strip()][:3] if code == 0 else []


# ── Commands ───────────────────────────────────────────────────────────────

def cmd_status(root, a):
    tasks = read_tasks(root)
    if (Path(root) / MUT_REC).exists():
        rec = json.loads((Path(root) / MUT_REC).read_text(encoding="utf-8"))
        print("state: restore pending")
        print("A mutation check stopped partway: %s" % rec.get("file"))
        print("→ restore the original with mutate-end first, then run the tests again.")
        return 0
    state, lock, why = inspect_lock(root)
    if state == "broken":
        print("state: needs check")
        print(why)
        print("→ show the user what does not match and ask what to do. Do not start a new round.")
        return 0
    if state == "ok" and lock is not None:
        missing = [t for t in lock["tasks"] if t not in tasks]
        if missing:
            print("state: needs check")
            print("Locked tasks are missing from task.md: %s" % ", ".join(missing))
            return 0
        left = [t for t in lock["tasks"] if not tasks[t]]
        if left:
            print("state: go in progress")
            print("feature: %s" % lock["feature"])
            print("remaining target tasks: %s" % ", ".join(left))
        else:
            print("state: ready to finish")
            print("feature: %s" % lock["feature"])
            print("all target tasks are done: %s" % ", ".join(lock["tasks"]))
        return 0
    remaining = [t for t, ok in tasks.items() if not ok]
    print("state: new round" if remaining else "state: no targets")
    if remaining:
        print("remaining tasks: %s" % ", ".join(remaining))
        if is_repo(root):
            dirty = dirty_files(root)
            if dirty:
                print("uncommitted changes: %d" % len(dirty))
                for p in dirty:
                    print("- %s" % p)
        else:
            print("not a git repository.")
    for i, line in enumerate(last_round(root) if is_repo(root) else []):
        print(("last round: " if i == 0 else "  ") + line)
    return 0


def cmd_start(root, a):
    read_tasks(root)
    if not is_repo(root):
        raise Refuse("not a git repository — set one up first, the same way /aml:new does.")
    state, _, why = inspect_lock(root)
    if state != "none":
        raise Refuse("a lock round already exists. " + why)
    head = git(root, "rev-parse", "HEAD")[1].strip() if has_head(root) else None
    dirty = dirty_files(root)
    write_json(root, START, {"head": head, "dirty": dirty, "at": now()})
    print("start recorded: %d uncommitted changes" % len(dirty))
    for p in dirty:
        print("- %s (cannot be locked — if it must be, ask the user whether to commit it first)" % p)
    return 0


def cmd_lock(root, a):
    tasks = read_tasks(root)
    if not is_repo(root):
        raise Refuse("not a git repository.")
    if inspect_lock(root)[0] != "none":
        raise Refuse("a lock round already exists.")
    sp = Path(root) / START
    if not sp.exists():
        raise Refuse("run start first.")
    start = json.loads(sp.read_text(encoding="utf-8"))
    if not a.command.strip():
        raise Refuse("--command (the test command) is empty.")
    for t in a.task:
        if t not in tasks:
            raise Refuse("task not in task.md: %s" % t)
        if tasks[t]:
            raise Refuse("task is already done: %s" % t)
    tests = {t: [] for t in a.task}
    for item in a.test:
        if "=" not in item:
            raise Refuse("--test must look like 'task=test name': %s" % item)
        t, name = item.split("=", 1)
        if t.strip() not in tests:
            raise Refuse("test for a task not given with --task: %s" % item)
        tests[t.strip()].append(name.strip())
    empty = [t for t, names in tests.items() if not names]
    if empty:
        raise Refuse("some tasks have no tests: %s" % ", ".join(empty))
    files = sorted({norm(root, p) for p in a.file})
    also = sorted({norm(root, p) for p in a.also} - set(files))
    for p in files + also:
        if p.startswith(".aml/"):
            raise Refuse("files inside .aml/ cannot be included: %s" % p)
        if not (Path(root) / p).is_file():
            raise Refuse("file not found: %s" % p)
    mixed = sorted(set(files + also) & set(start.get("dirty", [])))
    if mixed:
        raise Refuse("these files had uncommitted user edits before start — they could get mixed in, so nothing was locked: "
                     + ", ".join(mixed))
    staged = sorted(set(zlist(root, "diff", "--cached", "--relative", "--name-only", "-z")) - set(files + also))
    if staged:
        raise Refuse("other files are already staged — they could be committed too, so nothing was locked: "
                     + ", ".join(staged))
    lock = {"version": 1, "feature": a.feature, "round": now(), "tasks": list(a.task),
            "tests": tests, "command": a.command, "open": {},
            "files": {p: fingerprint(root, p) for p in files},
            "history": [{"event": "lock", "at": now()}]}
    write_json(root, LOCK, lock)
    paths = files + also + [LOCK]
    code, _, err = git(root, "add", "-f", "--", *paths)
    try:
        if code != 0:
            raise Refuse("git add failed: " + err.strip())
        short = commit(root, paths, "test: lock — %s" % a.feature)
    except Refuse:
        if has_head(root):
            git(root, "reset", "-q", "--", *paths)
        else:
            git(root, "rm", "-q", "--cached", "--", *paths)
        (Path(root) / LOCK).unlink()
        raise
    sp.unlink()
    print("locked: commit %s · %d protected files · target tasks %s" % (short, len(files), ", ".join(a.task)))
    return 0


def cmd_check(root, a):
    lock = require_lock(root)
    tasks = read_tasks(root)
    changes = file_changes(root, lock)
    print("lock check: clean" if not changes else "lock check: %d changed" % len(changes))
    for kind, p, places in changes:
        print("- %s: %s (%s)" % (kind, p, ", ".join(places)))
    for p, info in sorted(lock["open"].items()):
        print("- open: %s (%s)" % (p, info.get("reason", "")))
    for p in new_test_files(root, lock):
        print("- new test file: %s" % p)
    current = norm_task(a.task)
    must = [t for t in lock["tasks"] if tasks.get(t) or t == current]
    may = [t for t in lock["tasks"] if t not in must]
    print("tests that must pass now:")
    for t in must:
        print("  %s: %s" % (t, ", ".join(lock["tests"].get(t, []))))
    print("tests that may still fail:")
    for t in may:
        print("  %s: %s" % (t, ", ".join(lock["tests"].get(t, []))))
    print("test command: %s" % lock["command"])
    if changes:
        print("→ a locked file changed. Do not commit; stop and tell the user.")
    return 1 if changes else 0


def norm_task(t):
    return t.strip() if t else None


def cmd_open(root, a):
    lock = require_lock(root)
    p = norm(root, a.file)
    if p not in lock["files"]:
        raise Refuse("not a locked file: %s" % p)
    if p in lock["open"]:
        raise Refuse("already open: %s" % p)
    if not a.reason.strip():
        raise Refuse("--reason (why the user approved it) is empty.")
    lock["open"][p] = {"reason": a.reason.strip(), "at": now()}
    write_json(root, LOCK, lock)
    print("open: %s — make only the approved change, then run close." % p)
    return 0


def cmd_close(root, a):
    lock = require_lock(root)
    p = norm(root, a.file)
    if p not in lock["open"]:
        raise Refuse("not open: %s" % p)
    before_text = (Path(root) / LOCK).read_text(encoding="utf-8")
    cur = fingerprint(root, p)
    if cur is None:
        raise Refuse("file not found: %s — deleting a test is not handled by close." % p)
    info = lock["open"].pop(p)
    if cur == lock["files"][p]:
        write_json(root, LOCK, lock)
        print("no change — locked again: %s" % p)
        return 0
    lock["history"].append({"event": "change", "file": p, "reason": info["reason"],
                            "before": lock["files"][p], "after": cur, "at": now()})
    lock["files"][p] = cur
    write_json(root, LOCK, lock)
    try:
        if git(root, "add", "-f", "--", p, LOCK)[0] != 0:
            raise Refuse("git add failed")
        short = commit(root, [p, LOCK], "test: expected value change — %s" % info["reason"])
    except Refuse:
        (Path(root) / LOCK).write_text(before_text, encoding="utf-8", newline="\n")
        raise
    print("locked again: %s · commit %s · record the approval in progress.md." % (p, short))
    return 0


def cmd_mutate_start(root, a):
    if (Path(root) / MUT_REC).exists():
        raise Refuse("a mutation check is already running — run mutate-end first.")
    p = norm(root, a.file)
    src = Path(root) / p
    if not src.is_file():
        raise Refuse("file not found: %s" % p)
    state, lock, _ = inspect_lock(root)
    if lock and p in lock["files"]:
        raise Refuse("locked tests are not mutation targets — pick an implementation file: %s" % p)
    (Path(root) / MUT_DIR).mkdir(parents=True, exist_ok=True)
    data = src.read_bytes()
    (Path(root) / MUT_COPY).write_bytes(data)
    write_json(root, MUT_REC, {"file": p, "sha": sha_bytes(data), "at": now()})
    print("kept: %s — change it on purpose, run the tests, then run mutate-end." % p)
    return 0


def cmd_mutate_end(root, a):
    rec_path = Path(root) / MUT_REC
    if not rec_path.exists():
        raise Refuse("no mutation check is running.")
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    target = norm(root, rec.get("file", ""))   # refuse if the record points outside the project
    data = (Path(root) / MUT_COPY).read_bytes()
    if sha_bytes(data) != rec["sha"]:
        raise Refuse("the kept original is damaged — leave the record in place and tell the user: %s" % MUT_COPY)
    dst = Path(root) / target
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    if sha_file(dst) != rec["sha"]:
        raise Refuse("the restored file's fingerprint differs: %s" % rec["file"])
    shutil.rmtree(Path(root) / MUT_DIR)
    print("restored: %s (fingerprint matches) — run the tests again to see them pass." % rec["file"])
    return 0


def audit(root, lock):
    """Audit used by report and unlock: lists of (approval recorded, unverified, fingerprint differs)."""
    ok, doubt, differ = [], [], []
    lc = lock_commit(root)
    original = None
    if lc:
        code, text, _ = git(root, "show", "%s:./%s" % (lc, LOCK))  # fingerprints at the original lock
        try:
            original = load_lock_text(text) if code == 0 else None
        except ValueError:
            original = None
    if original is None:
        doubt.append("the original lock record cannot be found in git.")
        expected = dict(lock["files"])
    else:
        expected = dict(original["files"])
        if set(expected) != set(lock["files"]):
            doubt.append("the protected file list differs from the original: original %s / now %s"
                         % (", ".join(sorted(expected)), ", ".join(sorted(lock["files"]))))
    progress = Path(root) / "progress.md"
    ptext = progress.read_text(encoding="utf-8") if progress.is_file() else ""
    for h in lock["history"]:
        if h.get("event") != "change":
            continue
        f, reason = h.get("file"), h.get("reason", "")
        if f not in expected or h.get("before") != expected[f]:
            doubt.append("%s — the history does not connect (%s)" % (f, reason))
        else:
            expected[f] = h.get("after")
            if reason and ("Approved: " + reason) in ptext:   # the "- Approved: <reason> (user)" line written by go
                ok.append("%s — %s" % (f, reason))
            else:
                doubt.append("%s — no approval record in progress.md (%s)" % (f, reason))
    for f in sorted(set(expected) & set(lock["files"])):
        if expected[f] != lock["files"][f]:
            doubt.append("%s — the lock file's fingerprint changed without history" % f)
    if lc:
        code, out, _ = git(root, "log", "--format=%h %s", "%s..HEAD" % lc, "--", *sorted(lock["files"]))
        for line in out.strip().splitlines():
            short = line.split(" ", 1)[0]
            touched = zlist(root, "show", "--relative", "--name-only", "-z", "--format=", short)
            if not (line.split(" ", 1)[1:] and line.split(" ", 1)[1].startswith("test: expected value change")
                    and LOCK in touched):
                doubt.append("a commit outside the lock changed a locked file: %s" % line)
    for p in sorted(lock["open"]):
        doubt.append("%s — still left open" % p)
    for kind, p, places in file_changes(root, lock):
        differ.append("%s: %s (%s)" % (kind, p, ", ".join(places)))
    return ok, doubt, differ


def cmd_report(root, a):
    lock = require_lock(root)
    ok, doubt, differ = audit(root, lock)
    problems = len(doubt) + len(differ)
    print("lock history: no problems" if not problems else "lock history: %d problems" % problems)
    for title, items in (("approval recorded", ok), ("approval unverified", doubt), ("fingerprint differs", differ)):
        print("%s: %d" % (title, len(items)))
        for it in items:
            print("  - %s" % it)
    if problems:
        print("→ stop and show the user the above in plain words.")
    return 1 if problems else 0


def cmd_unlock(root, a):
    lock = require_lock(root)
    if (Path(root) / MUT_REC).exists():
        raise Refuse("a mutation check was not restored — run mutate-end first.")
    tasks = read_tasks(root)
    left = [t for t in lock["tasks"] if not tasks.get(t)]
    if left:
        raise Refuse("some target tasks are not done yet: %s" % ", ".join(left))
    ok, doubt, differ = audit(root, lock)
    if (doubt or differ) and not (a.accept or "").strip():
        raise Refuse("the lock history has problems (see report). If the user reviews and accepts them, run again with --accept \"reason\".")
    changes = sum(1 for h in lock["history"] if h.get("event") == "change")
    summary = "%d target tasks · %d protected files · %d expected-value changes (approval recorded %d / unverified %d)" % (
        len(lock["tasks"]), len(lock["files"]), changes, len(ok), len(doubt))
    msgs = ["test: unlock — %s" % lock["feature"], summary]
    if doubt or differ:
        msgs.append("accepted problems: %s" % a.accept.strip())
    if git(root, "rm", "-q", "-f", "--", LOCK)[0] != 0:
        raise Refuse("could not remove the lock file.")
    try:
        short = commit(root, [LOCK], *msgs)
    except Refuse:
        git(root, "reset", "-q", "--", LOCK)
        git(root, "checkout", "--", LOCK)
        raise
    print("unlocked: commit %s" % short)
    print(summary)
    return 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="testlock.py", description="lock bookkeeping for /aml:test")
    ap.add_argument("--root", default=".", help="project root (default: current folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("start")
    p = sub.add_parser("lock")
    p.add_argument("--feature", required=True)
    p.add_argument("--task", action="append", required=True)
    p.add_argument("--test", action="append", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--file", action="append", required=True)
    p.add_argument("--also", action="append", default=[])
    p = sub.add_parser("check")
    p.add_argument("--task")
    p = sub.add_parser("open")
    p.add_argument("--file", required=True)
    p.add_argument("--reason", required=True)
    p = sub.add_parser("close")
    p.add_argument("--file", required=True)
    p = sub.add_parser("mutate-start")
    p.add_argument("--file", required=True)
    sub.add_parser("mutate-end")
    sub.add_parser("report")
    p = sub.add_parser("unlock")
    p.add_argument("--accept", default="")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    handler = {"status": cmd_status, "start": cmd_start, "lock": cmd_lock, "check": cmd_check,
               "open": cmd_open, "close": cmd_close, "mutate-start": cmd_mutate_start,
               "mutate-end": cmd_mutate_end, "report": cmd_report, "unlock": cmd_unlock}[a.cmd]
    try:
        return handler(root, a)
    except Refuse as e:
        print("refused: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
