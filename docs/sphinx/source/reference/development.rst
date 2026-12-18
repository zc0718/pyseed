Development workflow
====================

Quality gates
-------------

Run the same entry point used by CI, pre-commit, and editor tasks:

.. code-block:: bash

   python .github/misc/gates.py metadata
   python .github/misc/gates.py config
   python .github/misc/gates.py layout
   python .github/misc/gates.py neutral
   python .github/misc/gates.py ci-policy
   python .github/misc/gates.py docs-contract
   python .github/misc/gates.py api
   python .github/misc/gates.py lint
   python .github/misc/gates.py format
   python .github/misc/gates.py types
   python .github/misc/gates.py test
   python .github/misc/gates.py all
   python .github/misc/gates.py selfcheck

Commits use ``<type>(:emoji:): <description>``. Emoji supply pipeline intent:
``:building_construction:`` build, ``:beer:`` tests, ``:book:`` docs,
``:shield:`` security, and ``(:package:):`` release. ``workflow_triggers`` in
``pyproject.toml`` remains the standing permission switch.
