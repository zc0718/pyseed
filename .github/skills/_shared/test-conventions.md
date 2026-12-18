# Test conventions

pytest + pytest-cov is the only primary test framework, configured under
`[tool.pytest.ini_options]` with `--strict-config` and `--strict-markers`.

Layers under `tests/`:

- `tests/unit/`: fast API and pure logic tests.
- `tests/integration/`: CLI, packaging, config and template-init behaviour.
- `tests/contracts/`: public surface, stubs and interop contracts.
- `tests/gui/`: local headless tests only; GUI legs never run in online CI.

Coverage is measured with branches and a raw hit/found floor from
`[tool.pyseed.coverage].all`; `.github/misc/gates.py test` prints
`[coverage] ok/FAIL ... floor ...` and writes JSON/XML reports under `build/reports/`.
Never lower the floor without a recorded reason; add tests to raise it. Upload test and
coverage artifacts before asserting the floor in CI. Do not hide flaky tests with retries.

Gate self-tests use `--selftest` or fixtures under `.github/misc/tests/`; every gate
needs a fixture that can turn red for the rule it claims to enforce. CLI/package tests
install the built wheel in a clean temporary venv and smoke-test `<pkg> --version` and
`python -m <pkg>` without dev dependencies.
