"""Fixture proving the template GUI skeletons can be enabled without core coupling."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

MISC = Path(__file__).resolve().parents[1]
ROOT = MISC.parents[1]


def test_windows_wxs_document_installs_full_bundle(tmp_path: Path) -> None:
    sys.path.insert(0, str(MISC))
    import gates

    bundle = tmp_path / "demo"
    (bundle / "_internal" / "libs").mkdir(parents=True)
    (bundle / "demo.exe").write_text("exe", encoding="utf-8")
    (bundle / "_internal" / "base.dll").write_text("dll", encoding="utf-8")
    (bundle / "_internal" / "libs" / "data.bin").write_text("data", encoding="utf-8")

    document = gates._windows_wxs_document(bundle, "demo", "1.2.3")

    assert '<Directory Id="ProgramFiles64Folder">' in document
    assert 'Name="_internal"' in document
    assert 'Name="libs"' in document
    assert str(bundle / "demo.exe") in document
    assert str(bundle / "_internal" / "base.dll") in document
    assert str(bundle / "_internal" / "libs" / "data.bin") in document
    assert 'UpgradeCode="00000000-0000-0000-0000-000000000000"' not in document
    assert document.count('<Component Id="Comp') == 2
    assert document.count('<ComponentRef Id="Comp') == 2
    assert '<ComponentRef Id="MainExecutable" />' in document


def test_template_gui_skeletons_can_be_enabled(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    shutil.copytree(
        ROOT,
        repo,
        ignore=shutil.ignore_patterns(
            ".git",
            ".venv",
            "venv",
            "build",
            "dist",
            "workspace",
            ".mypy_cache",
            ".pytest_cache",
            ".ruff_cache",
            ".coverage",
            ".agents",
            ".claude",
            ".codex",
            "__pycache__",
            "node_modules",
        ),
    )
    sys.path.insert(0, str(repo / ".github/misc"))
    import meta

    config = meta.load_config(repo)
    dist_name = str(config["project"]["name"])
    import_name = str(config["import_name"])
    pyproject = repo / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    text = text.replace(
        "[project.optional-dependencies]\n",
        "[project.scripts]\n"
        f'{dist_name}-desktop = "{import_name}.gui.desktop.app:main"\n'
        f'{dist_name}-web = "{import_name}.gui.web.app:main"\n\n'
        "[project.optional-dependencies]\n"
        'desktop = ["PySide6", "pyqtgraph"]\n'
        'web = ["streamlit"]\n',
    )
    text = text.replace(
        "[tool.pyseed.gui]\ndesktop = false\nweb = false",
        "[tool.pyseed.gui]\ndesktop = true\nweb = true",
    )
    pyproject.write_text(text, encoding="utf-8")
    gates = repo / ".github/misc/gates.py"
    for gate in ("config", "metadata", "layout", "gui-contract"):
        done = subprocess.run(
            [sys.executable, str(gates), gate],
            cwd=str(repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        assert done.returncode == 0, f"{gate}: {done.stdout}\n{done.stderr}"
