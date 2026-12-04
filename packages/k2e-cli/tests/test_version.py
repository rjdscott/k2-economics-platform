"""M0.1: the installed `k2e` entry point runs and reports the package version."""

import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest
from k2e_cli.main import main


def test_k2e_version_runs() -> None:
    exe = Path(sys.executable).parent / "k2e"
    result = subprocess.run([str(exe), "--version"], capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert version("k2e-cli") in result.stdout


def test_main_version_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    # In-process, so coverage measures `main` (review R-009).
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert version("k2e-cli") in capsys.readouterr().out
