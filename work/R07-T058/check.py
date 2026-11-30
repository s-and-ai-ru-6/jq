#!/usr/bin/env python3
"""Automated verification for R07-T058 (exercises/practice/beer-song)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_REL = Path("exercises/practice/beer-song")
EXERCISE_DIR = REPO_ROOT / EXERCISE_REL
CHECKER_SCRIPT = REPO_ROOT / "tools/course_checks/r07-t058.py"
VALIDATE_SCRIPT = REPO_ROOT / "bin/validate_one_exercise"
WORK_DIR = REPO_ROOT / "work/R07-T058"

NAMED_CASES = [
    "verse:single verse:first generic verse",
    "verse:single verse:last generic verse",
    "verse:single verse:verse with 2 bottles",
]

EXPECTED_STUB = '"Remove this line and implement your solution" | halt_error'


def run_cmd(cmd: list[str], cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )


def collect_tool_versions() -> dict[str, str]:
    commands = {
        "git": ["git", "--version"],
        "jq": ["jq", "--version"],
        "grep": ["ggrep", "--version"] if shutil.which("ggrep") else ["grep", "--version"],
        "bats": ["bats", "--version"],
        "bash": ["bash", "--version"],
        "python3": ["python3", "--version"],
    }
    versions: dict[str, str] = {}
    for name, cmd in commands.items():
        proc = run_cmd(cmd)
        first_line = (proc.stdout or proc.stderr).strip().splitlines()[0] if (proc.stdout or proc.stderr).strip() else f"exit {proc.returncode}"
        versions[name] = first_line
    return versions


def make_fixture(base_tmp: Path, name: str, mutate_files) -> Path:
    fixture_dir = base_tmp / name
    shutil.copytree(EXERCISE_DIR, fixture_dir)
    config_path = fixture_dir / ".meta/config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    mutate_files(config["files"])
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return fixture_dir


def parse_bats_tap(output: str) -> tuple[int, list[str], list[str]]:
    plan_count = 0
    passed_cases: list[str] = []
    failed_cases: list[str] = []

    for line in output.splitlines():
        plan_match = re.match(r"^1\.\.(\d+)\s*$", line)
        if plan_match:
            plan_count = int(plan_match.group(1))
            continue
        ok_match = re.match(r"^ok\s+\d+\s+(.+?)(?:\s+#\s+skip.*)?$", line)
        if ok_match:
            if "# skip" in line.lower():
                failed_cases.append(line)
            else:
                passed_cases.append(ok_match.group(1).strip())
            continue
        not_ok_match = re.match(r"^not ok\s+\d+\s+(.+)$", line)
        if not_ok_match:
            failed_cases.append(line)

    return plan_count, passed_cases, failed_cases


def main() -> int:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    tool_versions = collect_tool_versions()

    # 1. Validate real metadata with tools/course_checks/r07-t058.py
    real_check = run_cmd([sys.executable, str(CHECKER_SCRIPT), str(EXERCISE_REL)])
    if real_check.returncode != 0:
        raise AssertionError(
            f"Real config check failed (exit {real_check.returncode}):\n{real_check.stdout}\n{real_check.stderr}"
        )

    # 2. Test 3 deliberately invalid metadata fixtures
    fixture_results: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory(prefix="r07-t058-fixtures-") as tmp_str:
        tmp_dir = Path(tmp_str)
        fixtures = [
            (
                "missing_reference",
                lambda f: f.__setitem__("example", [".meta/missing-example.jq"]),
                "does not exist",
            ),
            (
                "missing_test",
                lambda f: f.__setitem__("test", ["missing-test.bats"]),
                "does not exist",
            ),
            (
                "outside_exercise",
                lambda f: f.__setitem__("example", ["../outside.jq"]),
                "parent traversal",
            ),
        ]
        for fixture_name, mutator, expected_substr in fixtures:
            fdir = make_fixture(tmp_dir, fixture_name, mutator)
            proc = run_cmd([sys.executable, str(CHECKER_SCRIPT), str(fdir)])
            combined = f"{proc.stdout}\n{proc.stderr}".strip()
            passed_expected_failure = proc.returncode != 0 and expected_substr in combined
            fixture_results.append(
                {
                    "fixture": fixture_name,
                    "expected_exit": "non-zero",
                    "expected_error_contains": expected_substr,
                    "actual_exit": proc.returncode,
                    "actual_output": combined,
                    "passed": passed_expected_failure,
                }
            )
            if not passed_expected_failure:
                raise AssertionError(
                    f"Fixture {fixture_name} did not fail as expected: exit={proc.returncode}, output={combined}"
                )

    # 3. Copy exercise (including dotfiles) to temp dir, substitute reference in copy, run validate_one_exercise
    config = json.loads((EXERCISE_DIR / ".meta/config.json").read_text(encoding="utf-8"))
    files_obj = config["files"]
    stub_rel = files_obj["solution"][0]
    test_rel = files_obj["test"][0]
    example_rel = files_obj["example"][0]

    with tempfile.TemporaryDirectory(prefix="r07-t058-validate-") as val_tmp_str:
        val_dir = Path(val_tmp_str) / "beer-song"
        shutil.copytree(EXERCISE_DIR, val_dir)
        shutil.copyfile(val_dir / example_rel, val_dir / stub_rel)
        val_proc = run_cmd([str(VALIDATE_SCRIPT), str(val_dir)])

    if val_proc.returncode != 0:
        raise AssertionError(
            f"bin/validate_one_exercise failed (exit {val_proc.returncode}):\n{val_proc.stdout}\n{val_proc.stderr}"
        )

    plan_count, passed_cases, failed_cases = parse_bats_tap(val_proc.stdout)
    if plan_count == 0 or len(passed_cases) == 0:
        raise AssertionError(f"Zero-test run detected: plan={plan_count}, passed={len(passed_cases)}")
    if failed_cases:
        raise AssertionError(f"Failed or skipped cases detected: {failed_cases}")
    if len(passed_cases) != plan_count:
        raise AssertionError(f"Executed count mismatch: plan={plan_count}, passed={len(passed_cases)}")

    for case_name in NAMED_CASES:
        if case_name not in passed_cases:
            raise AssertionError(f"Named case did not pass: {case_name}")

    # 4. Verify learner stub in working tree is still unsolved
    stub_content = (EXERCISE_DIR / stub_rel).read_text(encoding="utf-8").strip()
    if stub_content != EXPECTED_STUB:
        raise AssertionError(f"Learner stub was modified: {stub_content!r}")

    results = {
        "task": "R07-T058",
        "exercise": str(EXERCISE_REL),
        "tool_versions": tool_versions,
        "resolved_paths": {
            "solution": stub_rel,
            "test": test_rel,
            "example": example_rel,
            "invalidator": files_obj.get("invalidator", []),
        },
        "real_config_check": {
            "command": f"python3 tools/course_checks/r07-t058.py {EXERCISE_REL}",
            "expected_exit": 0,
            "actual_exit": real_check.returncode,
            "stdout": real_check.stdout.strip(),
        },
        "invalid_fixtures": fixture_results,
        "validate_one_exercise": {
            "command": f"bin/validate_one_exercise {EXERCISE_REL} (in isolated temp copy)",
            "expected_exit": 0,
            "actual_exit": val_proc.returncode,
            "plan_count": plan_count,
            "passed_count": len(passed_cases),
            "failed_count": len(failed_cases),
            "passed_cases": passed_cases,
            "named_cases_verified": NAMED_CASES,
        },
        "learner_stub_unsolved": True,
    }

    (WORK_DIR / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    report_lines = [
        "# R07-T058 Verification Report",
        "",
        "## Tool Versions",
        "",
        *[f"- `{k}`: `{v}`" for k, v in tool_versions.items()],
        "",
        "## Metadata Path Check",
        "",
        f"- Real config (`{EXERCISE_REL}/.meta/config.json`): **PASS** (exit `{real_check.returncode}`)",
        *[
            f"- Fixture `{item['fixture']}`: **PASS** (failed as expected with exit `{item['actual_exit']}`: `{item['actual_output']}`)"
            for item in fixture_results
        ],
        "",
        "## Exercise Validation",
        "",
        f"- Command: `bin/validate_one_exercise` on isolated temp copy of `{EXERCISE_REL}`",
        f"- Exit code: `{val_proc.returncode}`",
        f"- Executed tests: `{len(passed_cases)}/{plan_count}` passed, `{len(failed_cases)}` failed",
        f"- Learner stub (`{EXERCISE_REL}/{stub_rel}`): unsolved (`{EXPECTED_STUB}`)",
        "",
        "### Passed Cases",
        "",
        *[f"- `{case}`" for case in passed_cases],
        "",
    ]
    (WORK_DIR / "report.md").write_text("\n".join(report_lines), encoding="utf-8")

    print(f"ALL CHECKS PASSED: {len(passed_cases)}/{plan_count} tests passed; 3 invalid fixtures failed as expected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
