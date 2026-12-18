# Code conventions

- `src/` is the only source root and contains exactly one top-level package
  `src/<import_name>/` with `__init__.py` and `py.typed`. All Python, C/C++/Fortran,
  Cython and SWIG sources live inside that package tree.
- Public API is exported from `src/<import_name>/__init__.py` and registered in
  `.github/misc/contracts/public_api.json` with a `why`. Regenerate
  `.github/misc/contracts/CHECKLIST.md` with `python .github/misc/gates.py api --emit-checklist`.
- Non-public implementation belongs in `src/<import_name>/_private/` or `_`-prefixed
  modules. Public modules may not import `_private`; CLI may depend on core, never the
  reverse; tests/dev dependencies never enter runtime imports.
- Native/Cython modules ship a matching `.pyi` stub and `gates.py stubs` runs
  `mypy.stubtest` when extensions are configured.
- Formatting: ruff format with double quotes and line length from `pyproject.toml`;
  static typing: mypy strict over `src/`. Run `.github/misc/gates.py lint|format|types`.
- Never hardcode project identity in template-surface files; read values via
  `.github/misc/meta.py`. Keep generated artifacts (`build/`, `dist/`, caches, docs HTML)
  out of version control.
