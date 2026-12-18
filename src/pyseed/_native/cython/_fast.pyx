# cython: language_level=3
"""Example Cython extension module (enabled only through pyproject.toml)."""


def square(x: int) -> int:
    """Return x squared."""
    return x * x
