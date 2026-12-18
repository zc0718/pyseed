"""Implementation module inside the hello example subpackage."""

from __future__ import annotations

__all__ = ["hello_package"]


def hello_package() -> str:
    """Return a greeting from the example subpackage."""
    return "Hello from a package!"
