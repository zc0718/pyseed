Configuration reference
=======================

``pyproject.toml`` is the single consumer-facing configuration entry. Its
standard PEP 621 fields are validated together with ``[tool.pyseed]`` by
``.github/misc/meta.py``; an invalid combination exits with status 2.

Key tables
----------

``[tool.pyseed]``
   ``schema`` (must be 1), ``is_template``, ``import_name``, ``scaffold``,
   and ``template_repository``.

``[tool.pyseed.coverage]``
   ``all`` floor in ``[0, 100]`` evaluated from hit/found line counts;
   optional ``core_scopes``.

``[tool.pyseed.cython]``
   ``scope`` list of ``src/`` files or globs; empty disables compilation.

``[tool.pyseed.foreign]``
   ``extensions`` entries with ``module``, ``language``, ``sources``,
   optional ``headers``, and required ``stub``.

``[tool.pyseed.interop]``
   ``backend = "swig"`` and ``targets`` (``csharp``, ``java``, ``lua``,
   ``ruby``, ``go``).

``[tool.pyseed.gui]``
   Independent booleans ``desktop`` and ``web`` (both false by default).

``[tool.pyseed.release]``
   ``platforms`` subset of ``linux``, ``windows``, ``macos``.

``[tool.pyseed.workflow_triggers]``
   Standing permissions for ``build``, ``tests``, ``docs``,
   ``security_scan``, and ``release``; commit emoji provide intent.
