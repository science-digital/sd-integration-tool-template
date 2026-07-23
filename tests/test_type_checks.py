"""Runs mypy in strict mode over the repo's Python code as part of the test suite."""

import logging
import subprocess
import sys

from test_utils.framework import REPO_ROOT

logger = logging.getLogger(__name__)


class TestTypeChecks:

    def test_mypy_strict_reports_no_errors(self) -> None:
        command = [sys.executable, "-m", "mypy", "--strict", str(REPO_ROOT)]
        logger.info(f"Running: {' '.join(command)}")

        result = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True)

        logger.info(f"MyPy output:\n{result.stdout}{result.stderr}")
        assert result.returncode == 0, f"MyPy --strict found problems:\n{result.stdout}{result.stderr}"
