"""Sphinx configuration for static, implementation-independent documentation."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PYPROJECT = ROOT / "pyproject.toml"


def _project_values() -> tuple[str, str, str]:
    text = PYPROJECT.read_text(encoding="utf-8") if PYPROJECT.is_file() else ""
    name = "Python Project"
    version = "0.0.0"
    description = ""
    try:
        import tomllib  # type: ignore[import-not-found]
    except ModuleNotFoundError:  # pragma: no cover - Python 3.10 in Gallery runners
        match = re.search(r'(?ms)^\[project\].*?^name\s*=\s*"([^"]+)"', text)
        if match:
            name = match.group(1)
        match = re.search(r'(?ms)^\[project\].*?^version\s*=\s*"([^"]+)"', text)
        if match:
            version = match.group(1)
        match = re.search(r'(?ms)^\[project\].*?^description\s*=\s*"([^"]+)"', text)
        if match:
            description = match.group(1)
        return name, version, description
    data = tomllib.loads(text) if text else {}
    project = data.get("project") if isinstance(data, dict) else {}
    if isinstance(project, dict):
        name = str(project.get("name", name))
        version = str(project.get("version", version))
        description = str(project.get("description", description))
    return name, version, description


project, release, project_description = _project_values()
version = release
author = "Project contributors"
copyright = "Project contributors"
root_doc = "index"

extensions: list[str] = []
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
templates_path = []
html_static_path = ["_static"]
html_logo = "../images/OUT_logo.svg"
html_favicon = "../images/ALL_logo.jpg"
html_css_files = ["custom.css"]
locale_dirs = ["../locales/"]
gettext_compact = False

html_theme = "sphinx_rtd_theme"
html_title = f"{project} documentation"
html_short_title = project
html_show_sourcelink = False
html_copy_source = False
html_show_sphinx = False
html_theme_options = {
    "navigation_depth": 4,
    "collapse_navigation": False,
    "sticky_navigation": True,
}
html_context = {"project_description": project_description}
suppress_warnings = ["config.cache"]
