"""Each hook fails on a seeded violation and passes on clean input (M0.2a, review R-15).

Every case runs in a scratch repository with this repository's hook config, stages the seed
and runs the hook at its own stage. Hook environments come from `make bootstrap`.
"""

from pathlib import Path

import pytest

from .conftest import run

# The gitleaks seed is assembled at run time so no secret-shaped string is ever committed.
FAKE_KEY = "AKIA" + "IOSFODNN7" + "EXAMPLE"
FAKE_SECRET = "wJalrXUtnFEMI" + "/K7MDENG/bPxRfiCYEXAMPLEKEY"
SECRET = f'aws_access_key_id = "{FAKE_KEY}"\naws_secret_access_key = "{FAKE_SECRET}"\n'
WORKFLOW = "on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n"

# hook id -> (file, bad content, clean content)
FILE_CASES = {
    "ruff": ("a.py", "import os\n", "x = 1\n"),
    "ruff-format": ("a.py", "x   =  1\n", "x = 1\n"),
    "mypy": ("a.py", "x: int = 'a'\n", "x: int = 1\n"),
    "yamllint": ("a.yaml", "a: 1\na: 2\n", "---\na: 1\n"),
    "prettier": ("a.json", '{"a":1}\n', '{ "a": 1 }\n'),
    "gitleaks": ("creds.txt", SECRET, "nothing here\n"),
    "actionlint": (
        ".github/workflows/a.yml",
        WORKFLOW.replace("runs-on: ubuntu-latest", "runs-on: ubuntu-latest\n    bogus: 1"),
        WORKFLOW,
    ),
}


def run_hook(scratch: Path, hook: str, name: str, content: str) -> int:
    path = scratch / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    assert run(["git", "add", "-A"], scratch).returncode == 0
    r = run(["uv", "run", "pre-commit", "run", hook, "--files", name], scratch)
    print(r.stdout, r.stderr)
    return r.returncode


@pytest.mark.parametrize("hook", FILE_CASES)
def test_hook_fails_on_seeded_violation(scratch: Path, hook: str) -> None:
    name, bad, _ = FILE_CASES[hook]
    assert run_hook(scratch, hook, name, bad) != 0


@pytest.mark.parametrize("hook", FILE_CASES)
def test_hook_passes_on_clean_input(scratch: Path, hook: str) -> None:
    name, _, clean = FILE_CASES[hook]
    assert run_hook(scratch, hook, name, clean) == 0


def run_commit_msg(scratch: Path, message: str) -> int:
    (scratch / "MSG").write_text(message)
    cmd = ["uv", "run", "pre-commit", "run", "commit-msg-lint"]
    cmd += ["--hook-stage", "commit-msg", "--commit-msg-filename", "MSG"]
    r = run(cmd, scratch)
    print(r.stdout, r.stderr)
    return r.returncode


# commit-msg-lint is not a file hook: it runs at the commit-msg stage with a message file.
def test_commit_msg_lint_fails_on_seeded_violation(scratch: Path) -> None:
    assert run_commit_msg(scratch, "updated stuff\n") != 0


def test_commit_msg_lint_passes_on_clean_input(scratch: Path) -> None:
    assert run_commit_msg(scratch, "feat(core): add a thing\n") == 0


def test_ruff_bans_yaml_import(scratch: Path) -> None:
    # ADR 0028: only ruamel.yaml is imported by our code (ruff TID251).
    assert run_hook(scratch, "ruff", "a.py", "import yaml\n\nyaml.safe_load('a')\n") != 0
    assert run_hook(scratch, "ruff", "a.py", "import ruamel.yaml\n\nruamel.yaml.YAML()\n") == 0
