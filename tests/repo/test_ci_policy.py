"""Dependency policy (DESIGN 12.5). M0.3.2 adds the CI and Renovate checks to this file."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_pnpm_policy() -> None:
    # minimumReleaseAge arrived in pnpm 10.16.0, strictDepBuilds in 10.3.0 (pnpm release notes).
    manager = json.loads((ROOT / "package.json").read_text())["packageManager"]
    m = re.fullmatch(r"pnpm@(\d+)\.(\d+)\.(\d+)", manager)
    assert m, f"packageManager is not an exact pnpm pin: {manager}"
    assert (int(m[1]), int(m[2])) >= (10, 16), f"{manager} predates minimumReleaseAge"

    workspace = (ROOT / "pnpm-workspace.yaml").read_text()
    # 14 days in minutes, the same age Renovate waits for (DESIGN 12.5).
    assert re.search(r"^minimumReleaseAge: 20160$", workspace, re.MULTILINE)
    assert re.search(r"^strictDepBuilds: true$", workspace, re.MULTILINE)
