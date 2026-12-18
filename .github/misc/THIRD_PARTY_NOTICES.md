# Third-party notices

The template `NOTICE` file is owned by the upstream scaffold and is never edited by
downstream projects (it is pinned by `template_text` in `.github/project/scaffold.json`).
Third-party attributions for optional capabilities and development tooling are collected
here instead.

| Component | Used when | License / attribution |
|---|---|---|
| setuptools, wheel | PEP 517 backend support | MIT / BSD-3-Clause |
| pytest, pytest-cov | tests | MIT / Apache-2.0 |
| ruff | lint and format | MIT |
| mypy | type checking and stubtest | MIT |
| Sphinx, sphinx-rtd-theme | documentation | BSD-2-Clause / BSD-3-Clause |
| sphinx-intl | optional localisation | BSD-2-Clause |
| semantic-release and its official plugins | release automation (Node tooling under `.github/misc/`) | MIT |
| commitlint and conventional-changelog packages | commit linting (Node tooling under `.github/misc/`) | MIT / ISC |
| Cython | optional Cython scope/extension builds | Apache-2.0 |
| SWIG | optional external-language interop | GPL-3.0-or-later with BSD-style output exception (generated bindings keep their own license) |
| PySide6 and pyqtgraph | optional desktop GUI only | LGPL-3.0 / MIT |
| Streamlit | optional web GUI only | Apache-2.0 |
| gitleaks, actionlint, zizmor, pip-audit, clang-tidy, cppcheck | security/quality scanning | MIT / BSD / GPL-3.0 (cppcheck) |

The source project's `LICENSE` (Apache-2.0) and `NOTICE` (including the documentation
CC BY-NC 4.0 clause) govern the template itself. Optional dependencies are not bundled in
the headless wheel unless explicitly enabled through `pyproject.toml`; desktop/web extras
are installed only by GUI packaging jobs.
