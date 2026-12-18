"""pyseed - a PyPI-ready Python project scaffold (lazy public umbrella)."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ._private.core import greet as greet
    from ._private.version import __version__ as __version__
    from .hello.greeting import hello_package as hello_package
    from .hello_module import hello_pyseed as hello_pyseed

__all__ = ["__version__", "greet", "hello_package", "hello_pyseed"]

_LAZY: dict[str, tuple[str, str]] = {
    "greet": ("._private.core", "greet"),
    "__version__": ("._private.version", "__version__"),
    "hello_package": (".hello.greeting", "hello_package"),
    "hello_pyseed": (".hello_module", "hello_pyseed"),
}


def __getattr__(name: str) -> Any:
    """Resolve public attributes lazily and cache the loaded object."""
    try:
        module_name, attr = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    value = getattr(import_module(module_name, __name__), attr)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
