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
   python .github/misc/gates.py imports
   python .github/misc/gates.py gui-contract
   python .github/misc/gates.py docs-contract
   python .github/misc/gates.py api
   python .github/misc/gates.py lint
   python .github/misc/gates.py format
   python .github/misc/gates.py types
   python .github/misc/gates.py test
   python .github/misc/gates.py all
   python .github/misc/gates.py selfcheck

Commits use ``<type>(:emoji:): <description>`` with exactly one allowlisted
canonical emoji token in the header scope. Emoji supply pipeline intent:
``:building_construction:`` build, ``:beer:`` tests, ``:book:`` docs,
``:shield:`` security, ``:package:`` release, and ``:art:`` GUI packaging;
``:wrench:`` is the tooling token for bootstrap automation. Body emojis and
multi-token scopes do not trigger lines, and ``workflow_triggers`` in
``pyproject.toml`` remains the standing permission switch.

CI wiring
---------

``ci-orchestrator.yml`` is the only event-entry workflow; all other workflow
files declare ``workflow_call`` and are invoked as jobs of the orchestrator.
The wiring gate in ``ci-policy`` checks local targets, dashboard job coverage,
and metadata/trigger output consistency. ``gui_package`` is additive and is
never a release blocker; ``bootstrap`` is reported in the same dashboard and
normal jobs skip while it runs.

Documentation
-------------

``python docs/build.py --clean`` runs strict Sphinx, mirrors
``docs/images/`` (including ``OUT_logo.svg`` and ``ALL_logo.jpg``) into
``docs/sphinx/images/`` for the navigation logo/favicon, and validates that the
generated output contains both assets. ``gates.py docs-contract`` enforces the
same asset, static-path and no-autodoc/no-source-leak settings.
