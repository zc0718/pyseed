"""Tests for the pyseed core API."""

from __future__ import annotations

import pytest

import pyseed
from pyseed import greet, hello_package, hello_pyseed


def test_version_is_exposed() -> None:
    assert isinstance(pyseed.__version__, str)
    assert pyseed.__version__


def test_layout_examples_are_exported() -> None:
    assert hello_package() == "Hello from a package!"
    assert hello_pyseed() == "Hello from a single module!"


def test_greet_default() -> None:
    assert greet() == "Hello, world!"


def test_greet_with_name() -> None:
    assert greet("Ada") == "Hello, Ada!"


def test_greet_rejects_empty_name() -> None:
    with pytest.raises(ValueError, match="name must not be empty"):
        greet("   ")
