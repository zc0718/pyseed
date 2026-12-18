---
name: het-deps
description: "Dependency and environment governance. Use when adding dependencies, optional extras or working with venv, conda, mamba and uv environments. 依赖与环境治理：在 pyproject.toml 添加依赖或可选 extras，并保持 venv、conda、mamba、uv 工具中立。"
argument-hint: "Which dependency or environment change is needed? / 需要调整哪个依赖或环境？"
user-invocable: true
license: Apache-2.0
---

# N1 · het-deps — Dependencies（依赖）

- Declare runtime dependencies in `[project].dependencies` and development tools in
  `[project.optional-dependencies]` (`dev`, `test`, `docs`, plus optional capability extras
  such as `desktop`/`web`). There is no second dependency file and no committed lockfile.
- Support `venv + pip`, `conda`, `mamba` and `uv` equally; CI and scripts call the current
  interpreter (`python -m ...`) and never require `uv`.
- GUI frameworks are restricted: desktop uses PySide6 + pyqtgraph, web uses Streamlit;
  PyQt5/PyQt6/Tkinter/wxPython/Kivy are rejected by config validation.
- Keep optional GUI dependencies out of the headless wheel; the orchestrator's `:art:`
  `gui_package` workflow installs the `desktop`/`web` extras only for its own jobs, never
  on PR and never as a release blocker.
- After changes run `python .github/misc/gates.py metadata`, `config`, `imports`,
  `gui-contract` and `lint`; audit with `pip-audit` as wired in the security line.
