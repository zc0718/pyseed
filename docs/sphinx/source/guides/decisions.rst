Architecture decisions
======================

Build backend
-------------

The template uses a small PEP 517 backend in ``.github/misc/build_backend.py``
referenced through ``build-system.backend-path``. Compared with a hatchling hook
or ``meson-python``/``scikit-build-core``, this keeps pure-Python wheels free of
native build dependencies and lets one reader (``.github/misc/meta.py``) drive
``[tool.pyseed.cython]`` scope compilation, foreign C/C++/Cython/Fortran
extensions, platform wheel tags, stubs, editable wheels and the sdist policy.

Pure-Python projects build ``py3-none-any`` wheels with no compiler. Enabling a
Cython scope or foreign extension switches to a platform tag, removes compiled
``.py`` sources from the wheel and exposes Cython as a dynamic build requirement.
Wheel construction is deterministic and never imports the project package.

GUI packaging
-------------

Desktop packaging uses PyInstaller to freeze the PySide6 + pyqtgraph entry point
and native platform packagers (``dpkg-deb`` on Linux, ``hdiutil`` on macOS, WiX
on Windows). Web packaging renders the Streamlit container template in
``.github/misc/templates/Dockerfile`` from ``pyproject.toml`` and drives either
``docker`` or ``podman`` through one adapter, including a non-root container and
health-check smoke. GUI legs are local/offline only and never enter online CI.

Documentation and informatics evaluation
----------------------------------------

Sphinx sources are static and never import the implementation package. The
``informatics`` package (0.0.6rc0, import name ``info``) was evaluated and not
adopted as a required dependency: it pulls heavy scientific dependencies, has a
runtime setuptools import gap in its wheel, and its docstring helper still keeps
literals in implementation source. API pages render from the static contract and
``.pyi`` stubs with autodoc, viewcode and linkcode disabled.
