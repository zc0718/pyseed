Template lifecycle
==================

A project created from the GitHub template starts with
``[tool.pyseed].is_template = true``. On the template-created initial push the
``template-bootstrap.yml`` workflow reads ``repository.name`` from the native
event payload, runs ``.github/misc/init.py``, and commits the renamed package
together with the materialised ``.agents/skills`` view.

Local or manual initialisation uses the same structured script:

.. code-block:: bash

   python .github/misc/init.py --name demo-pkg --import-name demo_pkg

The script only rewrites project-owned files (``pyproject.toml``, ``src/``,
``tests/``, ``README.md``, ``docs/``). Template-surface files under
``.github/misc``, ``.github/workflows`` and ``.github/skills`` are never
modified, and ``LICENSE``/``NOTICE`` keep their byte-pinned hashes.

Upstream template changes are tracked through the scaffold contract in
``.github/project/scaffold.json`` and ``.github/misc/scaffold_gate.py``.
Any intentional fork of a template-surface file must be declared as a
``tolerated`` entry with a patch and exit condition; undocumented drift and
stale tolerances fail the gate.
