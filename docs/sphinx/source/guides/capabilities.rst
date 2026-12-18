Optional capabilities
=====================

Every capability is declarative and lives in ``[tool.pyseed]``:

Cython source scope
-------------------

Add files or globs under ``src/`` to ``[tool.pyseed.cython].scope``. Matched
modules are compiled, removed from the wheel as text sources, and the wheel
becomes platform-specific. A non-empty scope disables sdist publication by
default. This raises reverse-engineering cost; it is not cryptographic
encryption.

Foreign extensions and stubs
----------------------------

Declare C, C++, Cython, or Fortran extensions in
``[tool.pyseed.foreign].extensions`` with sources and a matching ``.pyi``
stub. The build produces platform wheels and ``gates.py stubs`` runs
``mypy.stubtest`` against installed stubs.

SWIG interop
------------

``[tool.pyseed.interop]`` targets external languages (``csharp``, ``java``,
``lua``, ``ruby``, ``go``) through a C ABI facade. Interop artifacts never
enter the CLI wheel; unlisted and assembly targets are rejected.

GUI legs
--------

``[tool.pyseed.gui]`` switches desktop (PySide6 + pyqtgraph) and web
(Streamlit in containers) independently. GUI packaging is local/offline only
and is excluded from online CI.
