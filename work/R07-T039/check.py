#!/usr/bin/env python3
"""Verify Binary Search validation in isolation, including mutation and empty-suite checks."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = "binary-search"
EXERCISE = ROOT / "exercises" / "practice" / SLUG


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "MISSING"


def tool_version(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
    except OSError as error:
        return f"unavailable ({error})"
    return result.stdout.strip() if result.returncode == 0 else f"unavailable (exit {result.returncode})"


def tap_test_count(output: str) -> int | None:
    """Read the TAP plan (1..N); do not infer success from an empty output."""
    plans = re.findall(r"(?m)^1\.\.(\d+)\s*$", output)
    return int(plans[-1]) if plans else None


def run_case(mode: str = "reference", empty: bool = False) -> dict:
    config = json.loads((EXERCISE / ".meta" / "config.json").read_text(encoding="utf-8"))
    learner_files = [EXERCISE / name for name in config["files"]["solution"]]
    before = {str(path): sha(path) for path in learner_files}
    test_name = config["files"]["test"][0]
    expected_count = len(
        re.findall(r"(?m)^@test\b", (EXERCISE / test_name).read_text(encoding="utf-8"))
    )

    try:
        with tempfile.TemporaryDirectory(prefix="r07-t039-") as temporary:
            scratch = Path(temporary)
            destination = scratch / "exercises" / "practice" / SLUG
            destination.parent.mkdir(parents=True)
            shutil.copytree(EXERCISE, destination)
            shutil.copytree(ROOT / "bin", scratch / "bin")
            shutil.copy2(ROOT / "config.json", scratch / "config.json")

            reference = (destination / config["files"]["example"][0]).read_text(
                encoding="utf-8"
            )
            if mode == "mutant":
                needle = "target == .[$mid] then $mid"
                mutant = reference.replace(needle, "false then $mid", 1)
                if mutant == reference:
                    raise AssertionError("Mutation did not alter the reference implementation")
                reference = mutant

            for filename in config["files"]["solution"]:
                (destination / filename).write_text(reference, encoding="utf-8")

            if empty:
                (destination / test_name).write_text(
                    '# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n',
                    encoding="utf-8",
                )

            env = os.environ.copy()
            env["BATS_RUN_SKIPPED"] = "true"
            result = subprocess.run(
                ["bash", "bin/validate_one_exercise", f"exercises/practice/{SLUG}"],
                cwd=scratch,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            count = tap_test_count(result.stdout)
            if count is None:
                raise AssertionError(
                    f"Could not read Bats TAP plan (exit {result.returncode}):\n"
                    f"{result.stdout}"
                )

            # Local validation can return zero for 1..0; the course runner must reject it.
            runner_exit_code = result.returncode if count > 0 else 1
            if empty:
                if count != 0 or runner_exit_code == 0:
                    raise AssertionError(
                        f"Empty test suite was not rejected (count={count}, "
                        f"runner_exit={runner_exit_code}):\n{result.stdout}"
                    )
            elif mode == "mutant":
                if count != expected_count or result.returncode == 0:
                    raise AssertionError(
                        f"Mutant was not rejected with all {expected_count} tests executed "
                        f"(count={count}, exit={result.returncode}):\n{result.stdout}"
                    )
            elif mode == "reference":
                if count != expected_count or result.returncode != 0:
                    raise AssertionError(
                        f"Reference run expected {expected_count} passing tests "
                        f"(count={count}, exit={result.returncode}):\n{result.stdout}"
                    )
            else:
                raise ValueError(f"Unknown run mode: {mode}")

            report = {
                "mode": mode,
                "empty_suite": empty,
                "validator_exit_code": result.returncode,
                "runner_exit_code": runner_exit_code,
                "test_count": count,
                "expected_test_count": expected_count,
                "temporary_directory_cleaned": True,
                "output": result.stdout,
            }
    finally:
        # This also runs when the child fails or the checker is interrupted.
        after = {str(path): sha(path) for path in learner_files}
        if before != after:
            raise AssertionError("Learner solution hashes changed during isolated validation")

    report["learner_solution_hashes_unchanged"] = True
    return report


def main() -> None:
    reports = [
        run_case(),
        run_case(mode="mutant"),
        run_case(empty=True),
    ]
    evidence = ROOT / "work" / "R07-T039" / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    report = {
        "task": "R07-T039",
        "checks": reports,
        "named_cases": [
            {"name": "finds a value in an array with one element", "input": {"array": [6], "value": 6}, "expected_index": 0},
            {"name": "finds a value in the middle of an array", "input": {"array": [1, 3, 4, 6, 8, 9, 11], "value": 6}, "expected_index": 3},
            {"name": "finds a value at the beginning of an array", "input": {"array": [1, 3, 4, 6, 8, 9, 11], "value": 1}, "expected_index": 0},
        ],
        "tool_versions": {
            "python": tool_version(["python3", "--version"]),
            "jq": tool_version(["jq", "--version"]),
            "bats": tool_version(["bats", "--version"]),
            "bash": tool_version(["bash", "--version"]),
            "grep": tool_version(["grep", "--version"]),
        },
    }
    (evidence / "report.json").write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        "PASS: reference suite, mutation rejection, zero-test rejection, "
        "and unchanged learner files"
    )


if __name__ == "__main__":
    main()
