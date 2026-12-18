"""pyseed - a PyPI-ready Python project scaffold."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from pyseed.core import greet

try:
    __version__ = version("pyseed")
except PackageNotFoundError:  # running directly from a source checkout
    __version__ = "0.0.0+unknown"

__all__ = ["__version__", "greet"]
