"""Shared helpers: a scratch git repository carrying this repository's hook config."""

import os
import re
import shutil
import sqlite3
import subprocess
from contextlib import closing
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


def hooks_cached() -> bool:
    """True when every pinned hook repository has an installed environment in the pre-commit
    cache, so running a hook needs no network (rule 7). Reads the cache, writes nothing."""
    # ponytail: reads pre-commit's own store (db.db, .install_state_v1); if that layout
    # changes this returns False and the hook tests skip, they never fetch.
    base = os.environ.get("PRE_COMMIT_HOME") or os.path.join(
        os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "pre-commit"
    )
    db = Path(base) / "db.db"
    if not db.is_file():
        return False
    with closing(sqlite3.connect(f"file:{db}?mode=ro", uri=True)) as conn:
        rows = conn.execute("SELECT ref, path FROM repos").fetchall()
    ready = {ref for ref, path in rows if any(Path(path).glob("*/.install_state_v1"))}
    config = (ROOT / ".pre-commit-config.yaml").read_text()
    return set(re.findall(r"^\s+rev: (\S+)", config, re.MULTILINE)) <= ready


# pre-commit clones every configured repository before running any one hook.
needs_hook_cache = pytest.mark.skipif(
    not hooks_cached(),
    reason="hook environments are not cached; run `make bootstrap` first (tests never fetch)",
)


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
