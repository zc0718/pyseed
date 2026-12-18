"""Minimal independent PySide6 desktop skeleton (enabled by gui.desktop)."""

from __future__ import annotations

import sys
from typing import Any


def create_window() -> Any:
    """Create an empty main window without importing project core modules."""
    from PySide6 import QtWidgets

    window = QtWidgets.QMainWindow()
    window.setWindowTitle("Project desktop")
    window.setCentralWidget(QtWidgets.QWidget(window))
    return window


def main(argv: list[str] | None = None) -> int:
    """Run the desktop GUI or a headless smoke check."""
    args = list(sys.argv[1:] if argv is None else argv)
    from PySide6 import QtWidgets

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = create_window()
    if "--smoke" in args:
        app.processEvents()
        return 0
    window.show()
    return int(app.exec())


if __name__ == "__main__":
    raise SystemExit(main())
