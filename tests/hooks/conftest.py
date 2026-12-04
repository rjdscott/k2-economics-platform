"""Shared helpers: a scratch git repository carrying this repository's hook config."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
# Files a hook needs from this repository; copied, never symlinked, so the scratch repo is isolated.
CONFIG_FILES = [
    ".pre-commit-config.yaml",
    ".yamllint.yaml",
    ".prettierignore",
    "pyproject.toml",
    "ops/scripts/commit_msg_lint.py",
]
# Empty identity values keep any address out of the test source (O42).
GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "",
}


def run(
    args: list[str], cwd: Path, extra_env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    # UV_PROJECT points `uv run` in a scratch repo at the workspace environment.
    env = {**os.environ, **GIT_ENV, "UV_PROJECT": str(ROOT), **(extra_env or {})}
    return subprocess.run(args, cwd=cwd, env=env, check=False, capture_output=True, text=True)


@pytest.fixture
def scratch(tmp_path: Path) -> Path:
    """A fresh git repository holding only this repository's hook configuration."""
    assert run(["git", "init", "-q"], tmp_path).returncode == 0
    for name in CONFIG_FILES:
        dest = tmp_path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, dest)
    return tmp_path
