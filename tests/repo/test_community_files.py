"""M0.3c: public community files exist, link each other, and carry no email address.

Plain pytest, no workspace needed: uv run --no-project --with pytest pytest tests/repo/test_community_files.py
"""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Canonical text: https://www.apache.org/licenses/LICENSE-2.0.txt (R-24)
APACHE_2_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
FILES = [
    "LICENSE",
    "README.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "CITATION.cff",
    ".github/ISSUE_TEMPLATE/bug.yml",
    ".github/ISSUE_TEMPLATE/feature.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
    "docs/runbooks/001-repository-settings.md",
]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def test_community_files() -> None:
    for name in FILES:
        assert (ROOT / name).is_file(), f"missing {name}"

    assert hashlib.sha256((ROOT / "LICENSE").read_bytes()).hexdigest() == APACHE_2_SHA256

    readme = (ROOT / "README.md").read_text()
    for link in ("LICENSE", "CONTRIBUTING.md", "SECURITY.md"):
        assert f"]({link})" in readme, f"README does not link {link}"
    # Badge host from the OpenSSF Scorecard README (read 2026-12-04).
    badge = "https://api.scorecard.dev/projects/github.com/rjdscott/k2-economics-platform/badge"
    assert badge in readme, "README lacks the Scorecard badge"

    for name in FILES[1:]:
        assert not EMAIL.search((ROOT / name).read_text()), f"email address in {name}"
