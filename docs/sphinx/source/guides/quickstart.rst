Quickstart
==========

Install the CLI wheel in a tool-neutral environment (``venv + pip``, ``conda``,
``mamba``, or ``uv`` all work; no lockfile is required):

.. code-block:: bash

   python -m venv .venv
   . .venv/bin/activate
   python -m pip install -e ".[dev]"
   python -m build --wheel
   python .github/misc/gates.py all

The default configuration is pure Python, so no compiler is needed and the
built wheel is tagged ``py3-none-any``. Run the command-line interface with
``pyseed`` or ``python -m pyseed``; use ``--version`` to confirm the version
read from ``pyproject.toml``.

Configuration lives only in ``pyproject.toml``. Do not edit generated
``CHANGELOG.md``; semantic-release owns version bumps and release notes.
