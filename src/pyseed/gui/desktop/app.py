"""Minimal PySide6 + pyqtgraph desktop window (enabled by gui.desktop)."""

from __future__ import annotations

import sys
from typing import Any


def create_window() -> Any:
    """Create the main window; imported lazily so non-GUI installs are unaffected."""
    from pyqtgraph import PlotWidget
    from PySide6 import QtWidgets

    window = QtWidgets.QMainWindow()
    window.setWindowTitle("Project desktop")
    plot = PlotWidget(window)
    plot.plot([0.0, 1.0, 2.0], [0.0, 1.0, 4.0])
    window.setCentralWidget(plot)
    return window


def main(argv: list[str] | None = None) -> int:
    """Run the desktop GUI or a headless smoke check."""
    args = list(sys.argv[1:] if argv is None else argv)
    if "--smoke" in args:
        from PySide6 import QtWidgets

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        window = create_window()
        if window is None:
            return 1
        app.processEvents()
        return 0
    from PySide6 import QtWidgets

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = create_window()
    window.show()
    return int(app.exec())


if __name__ == "__main__":
    raise SystemExit(main())
