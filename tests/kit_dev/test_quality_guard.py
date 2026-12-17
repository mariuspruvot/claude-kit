"""Tests for plugins/kit-dev/hooks/quality_guard.py.

Run from the repository root:
    uvx --with pytest pytest -o pythonpath=plugins/kit-dev/hooks tests
"""

import json
import subprocess
from collections.abc import Mapping
from pathlib import Path

import pytest
from quality_guard import Change, Verdict, judge, read_change

HOOK = Path(__file__).parents[2] / "plugins/kit-dev/hooks/quality_guard.py"


def edit(path: str, before: str, after: str) -> Verdict | None:
    return judge(Change(Path(path), before, after))


@pytest.mark.parametrize(
    "comment", ["# noqa: E501", "# type: ignore[arg-type]", "#type:ignore", "# pyright: ignore"]
)
def test_new_suppression_is_denied(comment: str) -> None:
    verdict = edit("app/core.py", "x = f()\n", f"x = f()  {comment}\n")

    assert verdict is not None
    assert verdict.decision == "deny"


def test_existing_suppression_can_be_edited() -> None:
    before = "x = f()  # noqa: E501\n"
    after = "x = g()  # noqa: E501\n"

    assert edit("app/core.py", before, after) is None


def test_removing_a_suppression_is_allowed() -> None:
    assert edit("app/core.py", "x = f()  # type: ignore\n", "x = f()\n") is None


@pytest.mark.parametrize(
    "line",
    [
        "@pytest.mark.skip(reason='later')",
        "@pytest.mark.xfail",
        "pytest.skip('no db')",
        "if x:  # pragma: no cover",
    ],
)
def test_new_skip_asks(line: str) -> None:
    verdict = edit("tests/test_core.py", "", f"{line}\n")

    assert verdict is not None
    assert verdict.decision == "ask"


def test_removed_test_function_asks() -> None:
    before = "def test_a() -> None: ...\n\nasync def test_b() -> None: ...\n"
    after = "def test_a() -> None: ...\n"

    verdict = edit("tests/test_core.py", before, after)

    assert verdict is not None
    assert verdict.decision == "ask"


def test_removing_a_function_outside_a_test_file_is_allowed() -> None:
    assert edit("app/core.py", "def test_helper() -> None: ...\n", "") is None


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("fail_under = 95\n", "fail_under = 90\n"),
        ('addopts = "--cov-fail-under=95"\n', 'addopts = "--cov-fail-under=80"\n'),
        ("fail_under = 95\n", ""),
    ],
)
def test_lowered_coverage_threshold_asks(before: str, after: str) -> None:
    verdict = edit("pyproject.toml", before, after)

    assert verdict is not None
    assert verdict.decision == "ask"


def test_raised_coverage_threshold_is_allowed() -> None:
    assert edit("pyproject.toml", "fail_under = 90\n", "fail_under = 95\n") is None


def test_other_files_are_ignored() -> None:
    assert edit("README.md", "", "Use `# noqa` sparingly.\n") is None


def test_write_compares_with_the_file_on_disk() -> None:
    def existing(_: Path) -> str:
        return "x = 1  # noqa\n"

    change = read_change("Write", {"file_path": "a.py", "content": "x = 2  # noqa\n"}, existing)

    assert change == Change(Path("a.py"), "x = 1  # noqa\n", "x = 2  # noqa\n")


def test_other_tools_are_ignored() -> None:
    def unread(_: Path) -> str:
        raise AssertionError

    assert read_change("Bash", {"command": "ls"}, unread) is None


def run_hook(payload: Mapping[str, object]) -> str:
    result = subprocess.run(
        ["uv", "run", "--quiet", "--script", str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def test_hook_prints_a_deny_decision() -> None:
    payload = {
        "tool_name": "Edit",
        "tool_input": {"file_path": "a.py", "old_string": "x", "new_string": "x  # noqa"},
    }

    output = json.loads(run_hook(payload))

    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_hook_prints_nothing_for_a_clean_edit() -> None:
    payload = {
        "tool_name": "Edit",
        "tool_input": {"file_path": "a.py", "old_string": "x", "new_string": "y"},
    }

    assert run_hook(payload) == ""
