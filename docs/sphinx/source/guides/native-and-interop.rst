Native extensions and interop
=============================

C and Cython extension examples live under ``src/<import_name>/`` and are
disabled by default. Enable them in ``pyproject.toml``:

.. code-block:: text

   [tool.pyseed.foreign]
   extensions = [
     { module = "pkg._native_c", language = "c",
       sources = ["src/pkg/_native/module.c", "src/pkg/_native/api.c"],
       headers = ["src/pkg/_native/api.h"],
       stub = "src/pkg/_native_c.pyi" },
     { module = "pkg._fast", language = "cython",
       sources = ["src/pkg/_fast.pyx"],
       stub = "src/pkg/_fast.pyi" },
   ]

Builds produce platform wheels with compiled modules and ``.pyi`` stubs;
``python .github/misc/gates.py stubs`` runs ``mypy.stubtest`` against installed
modules. ``[tool.pyseed.interop]`` uses SWIG with an allowed target list
(``csharp``, ``java``, ``lua``, ``ruby``, ``go``) over a language-neutral C ABI
facade declared by a foreign C/C++/Fortran source; interop artifacts never enter
the CLI wheel and assembly/unlisted targets are rejected at config time.

Cython scope is reversible compilation rather than cryptographic encryption; a
non-empty scope disables sdist publication by default and should be paired with
stubs for typed modules.
