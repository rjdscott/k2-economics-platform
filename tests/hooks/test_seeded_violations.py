"""Each hook fails on a seeded violation and passes on clean input (M0.2a, review R-15, R-011).

Every case runs in a scratch repository with this repository's hook config, stages the seed
and runs the hook at its own stage. A failure counts only when the output names the seeded
rule, so a hook that could not install does not pass vacuously. The yamllint and mypy seeds
are reported only in strict mode, so dropping `--strict` fails a test. Hook environments come
from `make bootstrap`; without them the module is skipped rather than fetching.
"""

import subprocess
from pathlib import Path

import pytest

from .conftest import ROOT, needs_hook_cache, run

pytestmark = needs_hook_cache

# The gitleaks seed is assembled at run time so no secret-shaped string is ever committed.
FAKE_TOKEN = "ghp_" + "q8Zr2LkP4mXv" + "9TbN7cYd1WsE" + "5HjF3aGu6QiO"
SECRET = f'github_token = "{FAKE_TOKEN}"\n'
WORKFLOW = "on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n"
MODIFIED = "files were modified by this hook"

# hook id -> (file, bad content, clean content, text the failure output must contain)
FILE_CASES = {
    "ruff": ("a.py", "import os\n", "x = 1\n", "F401"),
    "ruff-format": ("a.py", "x   =  1\n", "x = 1\n", MODIFIED),
    # Only --strict reports an unannotated function.
    "mypy": ("a.py", "def f(x):\n    return x\n", "x: int = 1\n", "no-untyped-def"),
    # truthy is a warning; only --strict turns a warning into a failure.
    "yamllint": ("a.yaml", "a: yes\n", "---\na: 1\n", "(truthy)"),
    "prettier": ("a.json", '{"a":1}\n', '{ "a": 1 }\n', MODIFIED),
    "gitleaks": ("creds.txt", SECRET, "nothing here\n", "leaks found"),
    "actionlint": (
        ".github/workflows/a.yml",
        WORKFLOW.replace("runs-on: ubuntu-latest", "runs-on: ubuntu-latest\n    bogus: 1"),
        WORKFLOW,
        'unexpected key "bogus"',
    ),
}


def run_hook(scratch: Path, hook: str, name: str, content: str) -> subprocess.CompletedProcess[str]:
    path = scratch / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    assert run(["git", "add", "-A"], scratch).returncode == 0
    r = run(["uv", "run", "pre-commit", "run", hook, "--files", name], scratch)
    print(r.stdout, r.stderr)
    return r


@pytest.mark.parametrize("hook", FILE_CASES)
def test_hook_fails_on_seeded_violation(scratch: Path, hook: str) -> None:
    name, bad, _, rule = FILE_CASES[hook]
    r = run_hook(scratch, hook, name, bad)
    assert r.returncode != 0 and rule in r.stdout


@pytest.mark.parametrize("hook", FILE_CASES)
def test_hook_passes_on_clean_input(scratch: Path, hook: str) -> None:
    name, _, clean, _ = FILE_CASES[hook]
    assert run_hook(scratch, hook, name, clean).returncode == 0


def install_hooks(scratch: Path) -> None:
    """Run the hook-install line of `make bootstrap` in the scratch repository."""
    recipe = run(["make", "-n", "--no-print-directory", "-C", str(ROOT), "bootstrap"], scratch)
    [line] = [ln for ln in recipe.stdout.splitlines() if "pre-commit install" in ln]
    assert run(["sh", "-c", line], scratch).returncode == 0


def test_bootstrap_installs_both_hook_types(scratch: Path) -> None:
    # Review R-001.
    install_hooks(scratch)
    hooks = scratch / ".git" / "hooks"
    assert (hooks / "pre-commit").is_file()
    assert (hooks / "commit-msg").is_file()


def git(scratch: Path, *args: str) -> subprocess.CompletedProcess[str]:
    r = run(["git", *args], scratch)
    print(r.stdout, r.stderr)
    return r


@pytest.mark.xfail(strict=True, reason="review R-028, fixed in the next commit")
def test_merge_keeps_gits_message_through_the_installed_hooks(scratch: Path) -> None:
    # Review R-028: `git merge main` (rule 14, O30) and `git pull` keep git's own message.
    install_hooks(scratch)
    assert git(scratch, "add", "-A").returncode == 0
    assert git(scratch, "commit", "-q", "--no-verify", "-m", "chore: base").returncode == 0
    base = git(scratch, "branch", "--show-current").stdout.strip()
    assert git(scratch, "switch", "-q", "-c", "topic").returncode == 0
    for branch in ("topic", base):
        assert git(scratch, "switch", "-q", branch).returncode == 0
        (scratch / f"{branch}.txt").write_text(f"{branch}\n")
        assert git(scratch, "add", f"{branch}.txt").returncode == 0
        assert git(scratch, "commit", "-q", "-m", f"docs: add {branch}.txt").returncode == 0
    assert git(scratch, "merge", "--no-ff", "--no-edit", "topic").returncode == 0
    assert len(git(scratch, "rev-parse", "HEAD^@").stdout.split()) == 2
    # The hook still refuses a bad message on an ordinary commit.
    (scratch / "c.txt").write_text("c\n")
    assert git(scratch, "add", "c.txt").returncode == 0
    r = git(scratch, "commit", "-q", "-m", "updated stuff")
    assert r.returncode != 0 and "not a Conventional Commit" in r.stdout + r.stderr


def test_commit_msg_stage_runs_only_the_message_lint(scratch: Path) -> None:
    # With both hook types installed, file hooks must not run on the message file:
    # prettier exits non-zero on it and every commit is refused (wave 2 fixes record, R-001).
    (scratch / "MSG").write_text("fix(core): handle an empty vintage\n")
    cmd = ["uv", "run", "pre-commit", "run", "--hook-stage", "commit-msg"]
    r = run([*cmd, "--commit-msg-filename", "MSG"], scratch)
    print(r.stdout, r.stderr)
    assert r.returncode == 0
    assert "prettier" not in r.stdout


def test_actionlint_refuses_untrusted_input_in_run(scratch: Path) -> None:
    # Review R-002: a pull request title reaches a `run:` script only through `env:`.
    bad = WORKFLOW.replace("echo hi", 'echo "${{ github.event.pull_request.title }}"')
    r = run_hook(scratch, "actionlint", ".github/workflows/a.yml", bad)
    assert r.returncode != 0 and "potentially untrusted" in r.stdout


def run_commit_msg(scratch: Path, message: str) -> subprocess.CompletedProcess[str]:
    (scratch / "MSG").write_text(message)
    cmd = ["uv", "run", "pre-commit", "run", "commit-msg-lint"]
    cmd += ["--hook-stage", "commit-msg", "--commit-msg-filename", "MSG"]
    r = run(cmd, scratch)
    print(r.stdout, r.stderr)
    return r


# commit-msg-lint is not a file hook: it runs at the commit-msg stage with a message file.
def test_commit_msg_lint_fails_on_seeded_violation(scratch: Path) -> None:
    r = run_commit_msg(scratch, "updated stuff\n")
    assert r.returncode != 0 and "not a Conventional Commit" in r.stdout


def test_commit_msg_lint_passes_on_clean_input(scratch: Path) -> None:
    assert run_commit_msg(scratch, "feat(core): add a thing\n").returncode == 0


def test_ruff_bans_yaml_import(scratch: Path) -> None:
    # ADR 0028: only ruamel.yaml is imported by our code (ruff TID251).
    r = run_hook(scratch, "ruff", "a.py", "import yaml\n\nyaml.safe_load('a')\n")
    assert r.returncode != 0 and "TID251" in r.stdout
    r = run_hook(scratch, "ruff", "a.py", "import ruamel.yaml\n\nruamel.yaml.YAML()\n")
    assert r.returncode == 0
