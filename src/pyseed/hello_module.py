"""Example single module: a standalone .py file inside the package."""

from __future__ import annotations

__all__ = ["hello_pyseed"]


def hello_pyseed() -> str:
    """Return a greeting from the single-module example."""
    return "Hello from a single module!"
