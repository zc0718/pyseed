---
name: het-test
description: "Testing and coverage workflow. Use for pytest layers, branch coverage floors, JUnit and coverage artifacts, stubtest and clean package tests. 测试与覆盖率：pytest 分层、分支覆盖率地板、报告工件、stubtest 与干净环境包测试。"
argument-hint: "Which tests or coverage issue should be handled? / 要处理哪类测试或覆盖率问题？"
user-invocable: true
license: Apache-2.0
---

# S2 · het-test — Tests（测试）

1. Place tests in the right layer: `tests/unit`, `tests/integration`, `tests/contracts`;
   GUI tests live in `tests/gui` and are local-only.
2. Run `python .github/misc/gates.py test`. It invokes pytest with branch coverage,
   writes `build/reports/coverage.json` and `coverage.xml`, and checks the raw hit/found
   floor from `[tool.pyseed.coverage].all`.
3. Read failures rather than retrying: no retry plugin is installed and flaky tests are
   treated as defects.
4. For native extensions, configure `.pyi` stubs and run `gates.py stubs` (mypy stubtest).
5. When adding tests for gates or scripts, add fixtures under `.github/misc/tests` and
   keep `--selftest` capabilities green. Never lower the coverage floor without a
   recorded reason.
