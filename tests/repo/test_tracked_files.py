"""Repository hygiene over every tracked file (review R-001, R-003).

Reads `git ls-files` only; no network.
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def tracked() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    ).stdout
    return [p for p in out.decode().split("\0") if p]


def test_no_bytecode_tracked() -> None:
    # Bytecode embeds the absolute path of the machine that compiled it.
    bad = [p for p in tracked() if p.endswith(".pyc") or "__pycache__/" in p]
    assert not bad, f"bytecode tracked: {bad}"
