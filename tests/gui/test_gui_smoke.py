"""Local-only headless GUI smoke tests (skipped when optional GUI stacks are absent)."""

from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path

import pytest


def test_desktop_window_smoke(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app_module = importlib.import_module("pyseed.gui.desktop.app")
    assert app_module.main(["--smoke"]) == 0


def test_web_apptest_smoke() -> None:
    pytest.importorskip("streamlit")
    pytest.importorskip("streamlit.testing.v1")
    from streamlit.testing.v1 import AppTest

    spec = importlib.util.find_spec("pyseed.gui.web.app")
    assert spec is not None and spec.origin is not None
    app = AppTest.from_file(str(Path(spec.origin)))
    app.run()
    assert not app.exception
