"""Command-line interface for pyseed."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from pyseed import __version__
from pyseed.core import greet


def build_parser() -> argparse.ArgumentParser:
    """Build and return the argument parser for the ``pyseed`` CLI."""
    parser = argparse.ArgumentParser(
        prog="pyseed",
        description="A minimal, PyPI-ready Python project scaffold.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "name",
        nargs="?",
        default="world",
        help="name to greet (default: %(default)s)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``pyseed`` command."""
    args = build_parser().parse_args(argv)
    print(greet(args.name))
    return 0
