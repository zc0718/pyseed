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
stub (``stub == src/<module path>.pyi``). The template examples live under
``src/<import_name>/_native/`` and use modules ``pkg._native._native_c`` and
``pkg._native._fast``. Pure ``.py`` + ``.pyx`` projects use
``language = "cython"`` here; nested pure ``.pyx`` modules are supported by the
capability matrix. The build produces platform wheels and ``gates.py stubs``
runs ``mypy.stubtest`` against installed stubs.

SWIG interop
------------

``[tool.pyseed.interop]`` targets external languages (``csharp``, ``java``,
``lua``, ``ruby``, ``go``) through a C ABI facade. Interop artifacts never
enter the headless wheel; unlisted and assembly targets are rejected.

GUI legs
--------

``[tool.pyseed.gui]`` switches desktop (PySide6 + pyqtgraph) and web
(Streamlit in containers) independently. The template ships empty,
core-independent skeletons under ``src/<import_name>/gui/{desktop,web}/``;
``gates.py gui-contract`` rejects GUI imports of the project package and core
imports of ``gui``. GUI packaging runs in the reusable ``gui-package.yml``
workflow when commit intent includes ``(:art:):`` (or on dispatch): desktop
artifacts follow ``[tool.pyseed.release].platforms`` and the web container is
built on Linux, with an optional Podman fifth leg controlled by repository
variable ``PYSEED_GUI_PODMAN=true``. ``:art:`` is additive and never runs on PR
or blocks release.
