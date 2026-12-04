"""M0.1: the installed `k2e` entry point runs and reports the package version."""

import subprocess
import sys
from importlib.metadata import version
from pathlib import Path


def test_k2e_version_runs() -> None:
    exe = Path(sys.executable).parent / "k2e"
    result = subprocess.run([str(exe), "--version"], capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert version("k2e-cli") in result.stdout
