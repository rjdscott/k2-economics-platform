"""The commit-message linter: ranges skip merge commits, PR titles are checked (review R-04)."""

import subprocess
import sys
from pathlib import Path

from .conftest import ROOT, run

SCRIPT = ROOT / "ops" / "scripts" / "commit_msg_lint.py"


def lint(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], check=False, capture_output=True, text=True
    )


def git(repo: Path, *args: str) -> str:
    r = run(["git", *args], repo)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def commit(repo: Path, message: str, name: str) -> None:
    (repo / name).write_text(name)
    git(repo, "add", name)
    git(repo, "commit", "-q", "--allow-empty-message", "-m", message)


def test_range_skips_merge_commits(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, "feat: base", "base")
    base = git(tmp_path, "rev-parse", "HEAD")
    git(tmp_path, "switch", "-q", "-c", "topic")
    commit(tmp_path, "fix(core): on topic", "topic")
    git(tmp_path, "switch", "-q", "main")
    commit(tmp_path, "docs: on main", "main-file")
    # GitHub style merge message: not a Conventional Commit, and must be skipped.
    git(tmp_path, "merge", "-q", "--no-ff", "-m", "Merge branch 'topic'", "topic")
    rng = f"{base}..HEAD"
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--range", rng],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    commit(tmp_path, "oops not conventional", "bad")
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--range", rng],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert r.returncode != 0


def test_pr_title_checked() -> None:
    assert lint("--title", "feat(adapters): add the rba_table archetype").returncode == 0
    assert lint("--title", "fix!: drop the old key").returncode == 0
    assert lint("--title", "Add a thing").returncode != 0
    assert lint("--title", "feat:missing space").returncode != 0
    assert lint("--title", "wip(core): not a type").returncode != 0
