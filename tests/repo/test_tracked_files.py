"""Repository hygiene over every tracked file, text and binary alike (review R-001, R-003, R-019).

Reads `git ls-files` and the files it lists; no network. Binary files are scanned as bytes,
not skipped, because golden fixtures will add binary payloads.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The top-level domain must be letters, so `pnpm@12.22.0` and `action@<sha>` do not match.
# No allowlist: no file carries an email address (O20, O42).
EMAIL = re.compile(rb"[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
# A user's home directory on Linux, macOS or Windows. The character classes keep this
# file's own source from matching.
HOME_PATH = re.compile(rb"/home/[\w.-]+/|/Users/[\w.-]+/|[A-Za-z]:\\Users\\")
# Service accounts baked into container images, not people: the distroless `nonroot`
# user is where the Lakekeeper image keeps its binary. The exception holds only where it is
# recorded: spike results and the wave 2 findings that explain it (review R-024).
CONTAINER_HOMES = (b"/home/" + b"nonroot/",)
CONTAINER_HOME_PATHS = (
    "spikes/",
    "docs/plans/20261204-m0-foundations-and-spikes/007-wave-2-findings.md",
)


def tracked() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    ).stdout
    return [p for p in out.decode().split("\0") if p]


def matches(pattern: re.Pattern[bytes]) -> list[str]:
    found = []
    for name in tracked():
        path = ROOT / name
        if path.is_file():
            found += [f"{name}: {m.group()!r}" for m in pattern.finditer(path.read_bytes())]
    return found


def test_no_bytecode_tracked() -> None:
    # Bytecode embeds the absolute path of the machine that compiled it.
    bad = [p for p in tracked() if p.endswith(".pyc") or "__pycache__/" in p]
    assert not bad, f"bytecode tracked: {bad}"


def test_no_email_address_in_tracked_files() -> None:
    found = matches(EMAIL)
    assert not found, f"email addresses in tracked files: {found}"


def test_no_home_directory_path_in_tracked_files() -> None:
    found = [
        hit
        for hit in matches(HOME_PATH)
        if not (
            hit.startswith(CONTAINER_HOME_PATHS)
            and any(hit.endswith(f": {h!r}") for h in CONTAINER_HOMES)
        )
    ]
    assert not found, f"home-directory paths in tracked files: {found}"
