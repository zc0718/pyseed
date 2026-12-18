Command-line interface
======================

The console entry point is declared in ``[project.scripts]`` and mirrors the
module entry point:

.. code-block:: text

   pyseed [name]
   python -m pyseed [name]

Options
-------

``--version``
   Print the installed version and exit.

``-h``, ``--help``
   Show usage and exit.

Arguments
---------

``name``
   Optional name to greet; defaults to ``world``.
