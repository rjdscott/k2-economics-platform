"""Repository hygiene over every tracked file (review R-001, R-003).

Reads `git ls-files` only; no network.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The top-level domain must be letters, so `pnpm@12.22.0` and `action@<sha>` do not match.
EMAIL = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
# The only addresses a file may carry (O20, O27): neither is personal.
ALLOWED = (
    re.compile(r"noreply@anthropic\.com"),  # Co-Authored-By trailer of agent commits
    re.compile(r"[\w.+-]+@users\.noreply\.github\.com"),  # GitHub's no-reply commit identity
)


def tracked() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    ).stdout
    return [p for p in out.decode().split("\0") if p]


def test_no_bytecode_tracked() -> None:
    # Bytecode embeds the absolute path of the machine that compiled it.
    bad = [p for p in tracked() if p.endswith(".pyc") or "__pycache__/" in p]
    assert not bad, f"bytecode tracked: {bad}"


def test_no_email_address_in_tracked_files() -> None:
    found = []
    for name in tracked():
        path = ROOT / name
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:  # binary
            continue
        for m in EMAIL.finditer(data.decode(errors="replace")):
            if not any(a.fullmatch(m.group()) for a in ALLOWED):
                found.append(f"{name}: {m.group()}")
    assert not found, f"email addresses in tracked files: {found}"
