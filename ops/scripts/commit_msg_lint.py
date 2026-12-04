"""Conventional Commits lint, stdlib only (M0.2a, review R-04).

Usage: commit_msg_lint.py FILE | --title TEXT | --range REV_RANGE
Checks the first line only. A range skips merge commits, and so does a message file while
a merge is in progress (`MERGE_HEAD` beside the file, as git writes it during `git merge`,
`git pull` or the commit that concludes them; review R-028). A message file or range also
accepts git's own `Revert "<subject>"`, `Reapply "<subject>"` and `fixup!`, `squash!` or
`amend!` subjects when the wrapped subject passes; a squash merge drops them, so a --title,
which reaches main, does not (review R-012). Side effects: runs `git log` for --range.
Exit status 1 when any subject fails.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

TYPES = "feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert"
PATTERN = re.compile(rf"^(?:{TYPES})(?:\([a-z0-9._/-]+\))?!?: \S.*$")


def unwrap(subject: str) -> str:
    subject = re.sub(r"^(?:(?:fixup|squash|amend)! )+", "", subject)
    m = re.fullmatch(r'(?:Revert|Reapply) "(.+)"', subject)
    return m[1] if m else subject


def check(subject: str, title: bool = False) -> bool:
    inner = subject if title else unwrap(subject)
    ok = bool(PATTERN.match(inner)) and len(inner) <= 100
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
        if (Path(a.file).parent / "MERGE_HEAD").exists():
            return 0
        with open(a.file, encoding="utf-8") as f:
            subjects = f.read().splitlines()[:1]
    else:
        p.error("give FILE, --title or --range")
    # Check every subject, report all.
    failed = [s for s in subjects if not check(s, title=a.title is not None)]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
