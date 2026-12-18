#!/usr/bin/env python3
"""Compute emoji CI trigger decisions from pyproject.toml permissions + event messages."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

MISC = Path(__file__).resolve().parent
ROOT = MISC.parents[1]
if str(MISC) not in sys.path:
    sys.path.insert(0, str(MISC))

import ci_messages  # noqa: E402
import meta  # noqa: E402

EMOJI_TO_LINE = {
    ":building_construction:": "build",
    ":beer:": "tests",
    ":book:": "docs",
    ":shield:": "security_scan",
    ":package:": "release",
}


def _has_emoji(messages: list[str], token: str) -> str | None:
    for message in messages:
        if token in message:
            return message.splitlines()[0][:120]
    return None


def compute_decisions(
    root: Path = ROOT,
    *,
    messages: list[str] | None = None,
    event_name: str | None = None,
) -> dict[str, object]:
    config = meta.load_config(root)
    permissions: dict[str, bool] = dict(config["workflow_triggers"])
    name = event_name or os.environ.get("GITHUB_EVENT_NAME", "push")
    messages = ci_messages.collect_messages(root) if messages is None else messages
    reasons: dict[str, str] = {}
    decisions: dict[str, bool] = {key: False for key in ("build", "tests", "docs", "security_scan", "release")}
    evidence: dict[str, str | None] = {}

    # PR shift-left: build/tests/security always run when the standing switch permits.
    if name == "pull_request":
        for line in ("build", "tests", "security_scan"):
            if permissions.get(line, False):
                decisions[line] = True
                reasons[line] = "PR shift-left (permission enabled)"
            else:
                reasons[line] = "skipped: workflow_triggers switch is false"
    elif name == "workflow_dispatch":
        for line in decisions:
            decisions[line] = True
            reasons[line] = "workflow_dispatch simulation (subject to standing permission)"

    for token, line in EMOJI_TO_LINE.items():
        matched = _has_emoji(messages, token)
        evidence[line] = matched
        if line == "release" and name == "pull_request":
            decisions[line] = False
            reasons[line] = "skipped: release runs only on main/dispatch, never on PR"
            continue
        if matched and permissions.get(line, False):
            decisions[line] = True
            reasons[line] = f"emoji {token} in: {matched}"
        elif matched and not permissions.get(line, False):
            reasons[line] = f"skipped: emoji {token} present but workflow_triggers.{line} is false"
        elif not reasons.get(line):
            reasons[line] = f"skipped: no {token} emoji in commit/PR messages"

    # workflow_dispatch still requires standing permission and release intent.
    if name == "workflow_dispatch":
        for line in decisions:
            if not permissions.get(line, False):
                decisions[line] = False
                reasons[line] = f"skipped: disabled (workflow_triggers.{line} is false)"
            elif line == "release" and not evidence.get("release"):
                decisions[line] = False
                reasons[line] = "skipped: no :package: emoji in simulated messages"
            elif line in {"build", "tests", "docs", "security_scan"} and not evidence.get(line):
                decisions[line] = False
                reasons[line] = "skipped: no matching emoji in simulated messages"

    # A release intent always runs the required verification lines first.
    if decisions.get("release"):
        missing_required = [line for line in ("build", "tests", "security_scan") if not permissions.get(line, False)]
        if missing_required:
            decisions["release"] = False
            reasons["release"] = f"blocked: required workflow_triggers are disabled ({', '.join(missing_required)})"
        else:
            for line in ("build", "tests", "security_scan"):
                if not decisions.get(line):
                    decisions[line] = True
                    reasons[line] = "required for release verification"

    for line, enabled in decisions.items():
        if not enabled and not reasons.get(line):
            reasons[line] = "skipped: no matching emoji intent"
    return {
        "event": name,
        "package": config["project"]["name"],
        "version": config["project"]["version"],
        "permissions": permissions,
        "messages": messages,
        "evidence": evidence,
        "decisions": decisions,
        "reasons": reasons,
    }


def write_github_outputs(path: str, result: dict[str, object]) -> None:
    decisions = result["decisions"]
    if not isinstance(decisions, dict):
        raise TypeError("decision result has no decisions mapping")
    with Path(path).open("a", encoding="utf-8") as handle:
        for key in ("build", "tests", "docs", "security_scan", "release"):
            handle.write(f"{key}={'true' if decisions.get(key) else 'false'}\n")


def render_summary(result: dict[str, object]) -> str:
    decisions = result.get("decisions") or {}
    reasons = result.get("reasons") or {}
    messages = result.get("messages") or []
    lines = [
        "### CI decision board",
        "",
        f"- package: `{result.get('package')}`",
        f"- version: `{result.get('version')}`",
        f"- event: `{result.get('event')}`",
        f"- messages: {len(messages) if isinstance(messages, list) else 0}",
        "",
        "| line | trigger | reason |",
        "|---|---|---|",
    ]
    if isinstance(decisions, dict) and isinstance(reasons, dict):
        for key in ("build", "tests", "docs", "security_scan", "release"):
            status = "RUN" if decisions.get(key) else "SKIP"
            lines.append(f"| {key} | {status} | {str(reasons.get(key, ''))[:160]} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--event-name", default=os.environ.get("GITHUB_EVENT_NAME", ""))
    parser.add_argument("--github-output", default="")
    parser.add_argument("--output-file", default="")
    parser.add_argument("--render-from", default="", help="render the summary from a saved decision JSON file")
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args(argv)
    if args.render_from:
        result = json.loads(Path(args.render_from).read_text(encoding="utf-8"))
        print(render_summary(result))
        return 0
    try:
        result = compute_decisions(Path(args.root), event_name=args.event_name or None)
    except meta.ConfigError as exc:
        print(f"[triggers] error: {exc}", file=sys.stderr)
        return 2
    if args.output_file:
        target = Path(args.output_file)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.github_output:
        write_github_outputs(args.github_output, result)
    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
