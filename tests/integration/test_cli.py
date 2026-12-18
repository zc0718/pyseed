"""Tests for the pyseed command-line interface."""

from __future__ import annotations

import subprocess
import sys

import pytest

from pyseed import __version__
from pyseed.cli import main


def test_cli_default(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    assert capsys.readouterr().out == "Hello, world!\n"


def test_cli_with_name(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["Ada"]) == 0
    assert capsys.readouterr().out == "Hello, Ada!\n"


def test_cli_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert capsys.readouterr().out.strip() == f"pyseed {__version__}"


def test_module_entry_point() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "pyseed", "Ada"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout == "Hello, Ada!\n"
