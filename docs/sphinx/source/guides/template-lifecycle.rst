Template lifecycle
==================

A project created from the GitHub template starts with
``[tool.pyseed].is_template = true``. The only event-entry workflow is
``ci-orchestrator.yml``. Its ``decisions`` job (``triggers.py``) computes a
``bootstrap`` decision for the template-created initial push or an explicit
``workflow_dispatch`` override; the reusable ``template-bootstrap.yml`` is then
called as a job inside the same orchestrator run (there is no standalone
bootstrap workflow). Bootstrap reads ``repository.name`` from the native event
payload, runs ``.github/misc/init.py``, materialises the ``.agents/skills`` view
and commits the renamed package. Normal jobs skip while bootstrap runs, and the
unified dashboard reports ``bootstrap`` alongside every other job.

Manual initialisation uses the same structured script:

.. code-block:: bash

   python .github/misc/init.py --name demo-pkg --import-name demo_pkg

The script only rewrites project-owned files (``pyproject.toml``, ``src/``,
``tests/``, ``README.md``, ``docs/``). Template-surface files under
``.github/misc``, ``.github/workflows`` and ``.github/skills`` are never
modified, and ``LICENSE``/``NOTICE`` keep their byte-pinned hashes. The
``package_name`` / ``import_name`` overrides are inputs of
``ci-orchestrator.yml``'s ``workflow_dispatch`` trigger and are forwarded to
``metadata-controller.yml`` and ``template-bootstrap.yml``.

Upstream template changes are tracked through the scaffold contract in
``.github/project/scaffold.json`` and ``.github/misc/scaffold_gate.py``.
Any intentional fork of a template-surface file must be declared as a
``tolerated`` entry with a patch and exit condition; undocumented drift and
stale tolerances fail the gate.
