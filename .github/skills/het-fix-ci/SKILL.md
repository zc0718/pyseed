---
name: het-fix-ci
description: "CI troubleshooting for the unified orchestrator dashboard. Use when a workflow run is red, skipped unexpectedly or a trigger decision needs explanation. 排查 CI：读取统一编排器看板、触发决策、跳过原因与失败日志，定位并修复红色流水线。"
argument-hint: "Paste the failing job or run URL / 贴出失败 job 或运行链接"
user-invocable: true
license: Apache-2.0
---

# S6 · het-fix-ci — CI diagnosis（CI 排查）

1. Inspect the `decisions` / `dashboard` job summary from `ci-orchestrator.yml`. It lists
   package/version, `workflow_triggers`, emoji-derived intent and why each line ran or
   skipped. Skipped lines must explain themselves with a notice.
2. Check preflight gates first: `scaffold-check`, `commit-lint`, `schema/config-check`,
   `skills-contract`, `project-gates`.
3. Re-run the failing gate locally through `.github/misc/gates.py` with the same Python
   environment; setup/tool errors exit 2 and gate failures exit 1.
4. For workflow policy failures remember Y1–Y5: no `toJSON(secrets)`, every `uses:` needs
   a ref, no moving branches, at least one workflow, heavy checks stay out of CI.
5. Do not patch workflow logic around a red gate; fix the underlying code/config or
   adjust the planning skill (build/test/docs/security) as appropriate.
