"""The commit-message linter: ranges skip merge commits, PR titles are checked (review R-04)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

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


def test_git_generated_subjects_pass_locally_not_as_titles(tmp_path: Path) -> None:
    # Review R-012: `git revert` and `git commit --fixup` write these; the squash merge drops
    # them, so they pass locally, while the title, which reaches main, stays strict.
    msg = tmp_path / "MSG"
    for subject in [
        'Revert "feat(core): add a thing"',
        "fixup! fix(core): on topic",
        "squash! docs: a note",
        "amend! feat: a thing",
    ]:
        msg.write_text(subject + "\n")
        assert lint(str(msg)).returncode == 0, subject
        assert lint("--title", subject).returncode != 0, subject
    for subject in ['Revert "not conventional"', "fixup! not conventional"]:
        msg.write_text(subject + "\n")
        assert lint(str(msg)).returncode != 0, subject


@pytest.mark.xfail(strict=True, reason="review R-028, fixed in the next commit")
def test_reapply_subject_passes_locally_not_as_a_title(tmp_path: Path) -> None:
    # Review R-028 (R-012 note): git 2.43 names a revert of a revert `Reapply "..."`.
    msg = tmp_path / "MSG"
    subject = 'Reapply "feat(core): add a thing"'
    msg.write_text(subject + "\n")
    assert lint(str(msg)).returncode == 0
    assert lint("--title", subject).returncode != 0
    msg.write_text('Reapply "not conventional"\n')
    assert lint(str(msg)).returncode != 0


@pytest.mark.xfail(strict=True, reason="review R-028, fixed in the next commit")
def test_message_file_skipped_while_a_merge_is_in_progress(tmp_path: Path) -> None:
    # Review R-028: git writes MERGE_HEAD beside the message file during `git merge`.
    msg = tmp_path / "MERGE_MSG"
    msg.write_text("Merge branch 'main' into feat/x\n")
    assert lint(str(msg)).returncode != 0
    (tmp_path / "MERGE_HEAD").write_text("0" * 40 + "\n")
    assert lint(str(msg)).returncode == 0


# Titles written by fork authors (review R-002). None is a valid title, so make stops there.
HOSTILE_TITLES = [
    'x"; touch {canary}; "',  # closes the recipe's double quotes
    "x`touch {canary}`",  # backtick substitution
    "x$(touch {canary})",  # shell substitution
    "x $(shell touch {canary})",  # make function, expanded when make exports a variable
]


@pytest.mark.parametrize("via", ["argument", "environment"])
@pytest.mark.parametrize("template", HOSTILE_TITLES)
def test_make_ci_pr_title_executes_nothing(tmp_path: Path, template: str, via: str) -> None:
    canary = tmp_path / "pwned"
    title = template.format(canary=canary)
    # -o skips the lint and test prerequisites; UV_OFFLINE keeps `uv` off the network.
    cmd = ["make", "--no-print-directory", "-C", str(ROOT), "-o", "lint", "-o", "test", "ci"]
    drop = {"MAKEFLAGS", "MFLAGS", "MAKELEVEL", "PR_TITLE"}
    env = {k: v for k, v in os.environ.items() if k not in drop} | {"UV_OFFLINE": "1"}
    if via == "argument":
        cmd.append(f"PR_TITLE={title}")
    else:
        env["PR_TITLE"] = title
    r = subprocess.run(cmd, env=env, check=False, capture_output=True, text=True)
    print(r.stdout, r.stderr)
    assert not canary.exists()
    # The linter saw the title verbatim and refused it.
    assert r.returncode != 0 and repr(title) in r.stdout
