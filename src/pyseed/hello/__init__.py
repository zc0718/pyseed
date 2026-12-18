"""Example subpackage: a package directory with __init__.py and a sibling module."""

from __future__ import annotations

from .greeting import hello_package

__all__ = ["hello_package"]
