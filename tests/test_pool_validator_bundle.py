"""A staged validator must start without borrowing modules from the installed board."""

import subprocess
import sys

import pytest

from gymhub.runner import pooled


@pytest.mark.parametrize("graders", [False, True])
def test_staged_validator_imports_without_installed_gymhub(tmp_path, graders):
    package = tmp_path / "input"
    package.mkdir()
    work = tmp_path / "work"
    pooled.stage_validation(package, work, graders=graders)
    # Ignore PYTHONPATH and site-packages: an editable install can hide missing staged files.
    result = subprocess.run([sys.executable, "-E", "-S", "-m", "gymhub.runner.validate", "--help"],
                            cwd=work, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert "--out" in result.stdout
