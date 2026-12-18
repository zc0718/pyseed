Native extensions and interop
=============================

C and Cython extension examples live under ``src/<import_name>/_native/`` and are
disabled by default. Enable them in ``pyproject.toml``:

.. code-block:: text

   [tool.pyseed.foreign]
   extensions = [
     { module = "pkg._native._native_c", language = "c",
       sources = ["src/pkg/_native/c/module.c", "src/pkg/_native/c/api.c"],
       headers = ["src/pkg/_native/c/api.h"],
       stub = "src/pkg/_native/_native_c.pyi" },
     { module = "pkg._native._fast", language = "cython",
       sources = ["src/pkg/_native/cython/_fast.pyx"],
       stub = "src/pkg/_native/_fast.pyi" },
   ]

``_native/`` is a normal Python package (``__init__.py`` plus adjacent stubs);
its ``c/``, ``cython/`` and ``swig/`` subdirectories contain only build sources
(no ``.py``/``.pyi`` files) and are exempt from the package ``__init__.py`` gate.
Builds produce platform wheels with compiled modules and ``.pyi`` stubs;
``python .github/misc/gates.py stubs`` runs ``mypy.stubtest`` against installed
modules. Stub paths must equal ``src/<module path>.pyi``.

Pure ``.py`` + ``.pyx`` projects use ``foreign.extensions`` with
``language = "cython"`` (including nested pure ``.pyx`` packages);
``[tool.pyseed.cython].scope`` remains the switch for compiling and removing
``.py`` source files from the wheel. ``[tool.pyseed.interop]`` uses SWIG with an
allowed target list (``csharp``, ``java``, ``lua``, ``ruby``, ``go``) over a
language-neutral C ABI facade declared by a foreign C/C++/Fortran source; the
example interface includes ``pyseed/_native/c/api.h``. Interop artifacts never
enter the headless wheel and assembly/unlisted targets are rejected at config
time.

Cython scope is reversible compilation rather than cryptographic encryption; a
non-empty scope disables sdist publication by default and should be paired with
stubs for typed modules.
