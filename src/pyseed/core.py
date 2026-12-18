"""Core library functionality for pyseed."""

from __future__ import annotations

__all__ = ["greet"]


def greet(name: str = "world") -> str:
    """Return a friendly greeting for *name*.

    Raises:
        ValueError: If *name* is empty or whitespace only.
    """
    if not name.strip():
        raise ValueError("name must not be empty")
    return f"Hello, {name}!"
