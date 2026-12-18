---
name: het-package
description: "Local packaging of CLI, desktop and web legs. Use for clean wheel smoke tests, desktop offline bundles and docker/podman Streamlit containers. 本地打包与三腿交付：CLI 轮子烟测、桌面离线安装包、docker 与 podman 的 Streamlit 容器。"
argument-hint: "Which packaging leg should be built or verified? / 要构建或验证哪条打包腿？"
user-invocable: true
license: Apache-2.0
---

# N3 · het-package — Packaging（打包）

- CLI leg is always present: `python .github/misc/gates.py package cli` builds the wheel,
  inspects contents and runs a clean temporary-venv install plus `python -m <pkg> --version`
  smoke. Online CI covers only the CLI wheel on Ubuntu, Windows and macOS.
- Desktop leg exists only when `[tool.pyseed.gui].desktop = true`: source under
  `src/<import_name>/gui/desktop/`, PySide6 + pyqtgraph only, optional extras and entry
  point declared in `pyproject.toml`. Linux DEB is verified locally; MSI/DMG on the
  respective platform developer machine. GUI legs are excluded from online CI.
- Web leg exists only when `[tool.pyseed.gui].web = true`: Streamlit source under
  `gui/web/`, executed as a non-root container with health check; both `docker` and
  `podman` must build/run locally.
- Release legs derive from `[tool.pyseed]` (`cli` always, desktop/web from `gui.*`); never
  duplicate the matrix in workflow files.
