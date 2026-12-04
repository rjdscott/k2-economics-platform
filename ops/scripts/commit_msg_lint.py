"""Conventional Commits lint, stdlib only (M0.2a, review R-04).

Usage: commit_msg_lint.py FILE | --title TEXT | --range REV_RANGE
Checks the first line only. A range skips merge commits. Side effects: runs `git log`
for --range. Exit status 1 when any subject fails.
"""

import argparse
import re
import subprocess
import sys

TYPES = "feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert"
PATTERN = re.compile(rf"^(?:{TYPES})(?:\([a-z0-9._/-]+\))?!?: \S.*$")


def check(subject: str) -> bool:
    ok = bool(PATTERN.match(subject)) and len(subject) <= 100
    if not ok:
        print(f"not a Conventional Commit (type(scope)?: subject, max 100): {subject!r}")
    return ok


def range_subjects(rev_range: str) -> list[str]:
    out = subprocess.run(
        ["git", "log", "--no-merges", "--format=%s", rev_range],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return out.stdout.splitlines()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("file", nargs="?")
    p.add_argument("--title")
    p.add_argument("--range", dest="rev_range")
    a = p.parse_args()
    if a.rev_range:
        subjects = range_subjects(a.rev_range)
    elif a.title is not None:
        subjects = [a.title]
    elif a.file:
        with open(a.file, encoding="utf-8") as f:
            subjects = f.read().splitlines()[:1]
    else:
        p.error("give FILE, --title or --range")
    failed = [s for s in subjects if not check(s)]  # check every subject, report all
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
