---
name: het-module
description: "Add or change Python modules and the public API under template-level src constraints. Use for package layout, _private boundaries, __init__ exports and contract checklists. 模块与公开 API：遵循 src 单包约束、_private 私有边界、__init__ 导出和公开契约清单。"
argument-hint: "What module or API should be added or changed? / 要新增或修改什么模块/API？"
user-invocable: true
license: Apache-2.0
---

# N2 · het-module — Modules（模块）

1. `src/` has exactly one package `src/<import_name>/` (from pyproject via `meta.py`).
   Put new internal code in `src/<import_name>/_private/` or a `_`-prefixed module; never
   import `_private` from public modules.
2. Export public names from `__init__.py` and record them in
   `.github/misc/contracts/public_api.json` with a concrete `why`; run
   `python .github/misc/gates.py api --emit-checklist` to refresh `CHECKLIST.md`.
3. Update `tests/unit` or `tests/contracts`; make sure CLI depends on core one-way and
   test dependencies never enter runtime imports.
4. Native/Cython additions need a `.pyi` stub and `gates.py config`/`stubs` coverage.
5. Run `layout`, `metadata`, `api`, `types`, `lint`, `test` and `selfcheck` before finishing.
