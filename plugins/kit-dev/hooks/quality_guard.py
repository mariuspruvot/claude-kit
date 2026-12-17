#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""PreToolUse guard on Edit and Write: refuse a change that lowers the quality bar.

Denied: a new lint or type suppression in a Python file (`# noqa`, `# type: ignore`,
`# pyright: ignore`). Asked: a new test skip or coverage pragma, a removed test function,
a lowered coverage threshold. Everything is counted before and after the edit, so code that
already carries a suppression can still be edited; only an increase trips the guard.
"""

import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

SUPPRESSIONS = re.compile(r"#\s*(noqa|type:\s*ignore|pyright:\s*ignore)\b")
SKIPS = re.compile(
    r"@pytest\.mark\.(skip|skipif|xfail)\b|\bpytest\.(skip|xfail)\(|#\s*pragma:\s*no\s*cover"
)
TEST_FUNCTION = re.compile(r"^\s*(async\s+)?def\s+test_", re.MULTILINE)
COVERAGE_THRESHOLD = re.compile(r"fail[_-]under[\s=:\"']*(\d+(?:\.\d+)?)")
COVERAGE_CONFIGS = {"pyproject.toml", "setup.cfg", ".coveragerc", "tox.ini", "pytest.ini"}


@dataclass(frozen=True)
class Verdict:
    decision: Literal["deny", "ask"]
    reason: str


@dataclass(frozen=True)
class Change:
    path: Path
    before: str
    after: str


def read_change(
    tool_name: str, tool_input: dict[str, object], read_file: Callable[[Path], str]
) -> Change | None:
    path = Path(str(tool_input.get("file_path", "")))
    match tool_name:
        case "Edit":
            return Change(
                path, str(tool_input.get("old_string", "")), str(tool_input.get("new_string", ""))
            )
        case "Write":
            return Change(path, read_file(path), str(tool_input.get("content", "")))
        case _:
            return None


def count_increase(pattern: re.Pattern[str], change: Change) -> int:
    return len(pattern.findall(change.after)) - len(pattern.findall(change.before))


def is_test_file(path: Path) -> bool:
    return path.name.startswith("test_") or path.name.endswith("_test.py")


def lowest_threshold(text: str) -> float | None:
    values = [float(value) for value in COVERAGE_THRESHOLD.findall(text)]
    return min(values) if values else None


def judge_python(change: Change) -> Verdict | None:
    if count_increase(SUPPRESSIONS, change) > 0:
        return Verdict(
            "deny",
            f"New lint or type suppression in {change.path.name}. Fix the code instead "
            "(precise types, a wrapper at the edge, a refactor). If a suppression is truly "
            "unavoidable, stop and ask the user.",
        )
    if count_increase(SKIPS, change) > 0:
        return Verdict("ask", f"Adds a test skip, xfail or coverage pragma in {change.path.name}.")
    if is_test_file(change.path) and count_increase(TEST_FUNCTION, change) < 0:
        return Verdict("ask", f"Removes test functions from {change.path.name}.")
    return None


def judge_config(change: Change) -> Verdict | None:
    before = lowest_threshold(change.before)
    after = lowest_threshold(change.after)
    if before is not None and (after is None or after < before):
        return Verdict("ask", f"Lowers or removes the coverage threshold in {change.path.name}.")
    return None


def judge(change: Change) -> Verdict | None:
    if change.path.suffix == ".py":
        return judge_python(change)
    if change.path.name in COVERAGE_CONFIGS:
        return judge_config(change)
    return None


def read_existing(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def main() -> None:
    payload: dict[str, object] = json.load(sys.stdin)
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return
    change = read_change(str(payload.get("tool_name", "")), tool_input, read_existing)
    verdict = judge(change) if change else None
    if verdict:
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": verdict.decision,
                "permissionDecisionReason": verdict.reason,
            }
        }
        print(json.dumps(output))


if __name__ == "__main__":
    main()
