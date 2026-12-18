Public API
==========

The public surface is static: it is rendered from the public API contract and
the package stubs, without importing implementation modules.

.. py:module:: pyseed

.. py:data:: __version__

   Version string derived from installed distribution metadata and therefore
   sourced from ``[project].version`` in ``pyproject.toml``.

.. py:function:: greet(name='world')

   Return a greeting for ``name``.

   :param name: Non-empty name to greet; blank names raise ``ValueError``.
   :type name: str
   :returns: ``Hello, <name>!``
   :rtype: str

.. py:function:: hello_package()

   Return a greeting from the example ``hello/`` subpackage.

   :returns: ``Hello from a package!``
   :rtype: str

.. py:function:: hello_pyseed()

   Return a greeting from the example ``hello_module.py`` single module.

   :returns: ``Hello from a single module!``
   :rtype: str

The public symbols are resolved lazily from ``_private/``, the ``hello/``
subpackage and ``hello_module.py`` through ``__init__.py``'s ``__all__`` and
``_LAZY`` map. The generated review checklist lives at
``.github/misc/contracts/CHECKLIST.md``; update the contract and regenerate
the checklist when a public symbol changes.
