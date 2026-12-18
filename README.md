# pyseed

[![CI](https://github.com/zc0718/pyseed/actions/workflows/ci-orchestrator.yml/badge.svg)](https://github.com/zc0718/pyseed/actions/workflows/ci-orchestrator.yml)
[![PyPI](https://img.shields.io/pypi/v/pyseed.svg)](https://pypi.org/project/pyseed/)
[![Python versions](https://img.shields.io/pypi/pyversions/pyseed.svg)](https://pypi.org/project/pyseed/)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Docs](https://img.shields.io/badge/docs-Sphinx-blue.svg)](docs/sphinx/source/index.rst)

A reusable, governed Python project template with `pyproject.toml` as the single
configuration entry. It is usable as a GitHub Template repository: the first push of a
new repository created from the template renames the package and materialises the Agent
Skills view automatically.

## Features

- `pyproject.toml` is the only consumer configuration entry: `[project]` plus
  schema-validated `[tool.pyseed]` read only by `.github/misc/meta.py`.
- Directory-as-design package: a thin lazy umbrella (`__all__` + `_LAZY` + `__getattr__`),
  private implementation in `_private/`, build buckets in `_native/{c,cython,swig}/`,
  independent `gui/{desktop,web}/` skeletons, and customer-facing layout examples
  (`hello/` subpackage and `hello_module.py` single module).
- Docs carry the fcpp logo (`OUT_logo.svg`) and favicon (`ALL_logo.jpg`) in the Sphinx
  navigation; `docs/build.py` mirrors `docs/images/` and validates the strict output.
- Pure-Python default (`py3-none-any` wheel) with opt-in capability switches:
  Cython source-scope compilation, non-Python extensions with `.pyi` stubs, SWIG
  external-language interop, and independent PySide6+pyqtgraph desktop / Streamlit web
  GUI legs.
- Tool-neutral development: `venv + pip`, `conda`, `mamba`, and `uv` all work; no
  lockfile is committed. `python -m build` is the canonical PEP 517 frontend.
- One quality gate implementation (`.github/misc/gates.py`) shared by CI, pre-commit,
  and editor tasks; exit `2` is a setup error, exit `1` is a failed gate.
- Production CI: one emoji-triggered orchestrator dashboard, headless wheel matrix
  derived from `release.platforms` (Ubuntu/Windows/macOS by default), Ubuntu docs line,
  DevSecOps scanning, semantic-release with bot-generated `CHANGELOG.md`, an optional
  project-owned private gate hook, and additive `:art:` GUI packaging (desktop
  deb/msi/dmg + Linux web container) via `gui-package.yml`. Bootstrap is a job of the
  same orchestrator run (`template-bootstrap.yml` is reusable `workflow_call`).
- Upstream/downstream scaffold contract: pinned template surface, tolerated forks with
  patches and budget, byte-pinned `LICENSE`/`NOTICE` (Apache-2.0 + documentation
  CC BY-NC 4.0 clause).
- Documentation is separated from implementation: Sphinx sources and the public API
  checklist are static (no autodoc/viewcode/linkcode) and compatible with
  HeT-AI-Gallery.

## Installation

```bash
pip install pyseed
```

Or with any other PEP 517 frontend, for example `uv add pyseed`.

## Usage

```python
from pyseed import greet, hello_package, hello_pyseed

print(greet("Ada"))          # Hello, Ada!
print(hello_package())       # Hello from a package!
print(hello_pyseed())        # Hello from a single module!
```

Both `hello_package` (implemented in the `hello/` subpackage) and `hello_pyseed`
(implemented in the standalone `hello_module.py`) are loaded lazily through the
package umbrella, so `import pyseed` stays cheap.

## Development

Install the optional dependencies with whichever environment manager you use:

```bash
python -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[dev]"
python .github/misc/gates.py all
python .github/misc/gates.py selfcheck
python -m build --wheel
```

`uv` and `conda`/`mamba` are optional; CI does not assume a lockfile. Run `gates.py
package headless` to build a wheel and validate the headless import/API smoke in a clean
temporary venv (`package cli` is a deprecated alias).

## Configuration

All switches live in `[tool.pyseed]` in `pyproject.toml`; see
[`.github/misc/CONTRACTS.md`](.github/misc/CONTRACTS.md) and the JSON Schema at
`.github/misc/pyproject.schema.json`. The default configuration has Cython scope,
foreign extensions, interop targets, and both GUI legs disabled, so the wheel is pure
Python and no compiler is required.

## Repository layout

```text
.
├── .github/misc/        # gates, meta, build hooks, contracts, release tooling
├── .github/workflows/   # single orchestrator + reusable CI lines
├── .github/skills/      # canonical Agent Skills + skillkit
├── .github/project/     # downstream private gates, scaffold manifest, patches
├── docs/                # Sphinx docs + docs/build.py (Gallery contract)
├── src/pyseed/          # package source (src layout)
│   ├── __init__.py      # lazy public umbrella (__all__ + _LAZY + __getattr__)
│   ├── py.typed         # PEP 561 marker (keep at package root)
│   ├── hello/           # example subpackage: __init__.py + greeting.py
│   ├── hello_module.py  # example single module: hello_pyseed()
│   ├── _private/        # private implementation (never imported by public modules)
│   ├── _native/         # native/Cython/SWIG build-source buckets
│   └── gui/             # independent desktop/web skeletons
├── tests/               # unit, contracts (and local gui) tests
├── LICENSE / NOTICE     # pinned template texts
└── pyproject.toml       # single configuration entry
```

See [`.github/CONTRIBUTING.md`](.github/CONTRIBUTING.md) for the gate list, ownership
zones, commit format, and release process.

## Releasing

Include `(:package:):` in a conventional commit on `main` while
`[tool.pyseed].workflow_triggers.release` is enabled. After required checks pass,
semantic-release updates `[project].version`, generates `CHANGELOG.md`, commits and tags
`vX.Y.Z`, creates the GitHub Release, and publishes the headless wheel through PyPI
Trusted Publishing. `CHANGELOG.md` is bot-generated and must never be edited by hand.
Add `(:art:):` when you also want the additive GUI packaging legs to run; it is never
required for release.

## License

The template is licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE) for the
upstream attribution and documentation CC BY-NC 4.0 clause. Third-party component
notices are in [`.github/misc/THIRD_PARTY_NOTICES.md`](.github/misc/THIRD_PARTY_NOTICES.md).
