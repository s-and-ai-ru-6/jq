#!/usr/bin/env python3
"""Verify Rotational Cipher readability refactor against the original reference."""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = "rotational-cipher"
BASE_COMMIT = "9b918b80c54b40561fbd535446bad298848adfeb"
REFERENCE_RELATIVE = "exercises/practice/rotational-cipher/.meta/example.jq"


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


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "MISSING"


def original_reference() -> str:
    result = subprocess.run(
        ["git", "show", f"{BASE_COMMIT}:{REFERENCE_RELATIVE}"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"Could not read baseline reference from commit {BASE_COMMIT}: {result.stderr}"
        )
    return result.stdout


def run_variant(source: str, label: str, expected_count: int) -> dict:
    exercise = ROOT / "exercises" / "practice" / SLUG
    config = json.loads(
        (exercise / ".meta" / "config.json").read_text(encoding="utf-8")
    )
    learner_files = [exercise / relative for relative in config["files"]["solution"]]
    before = {str(path): sha256(path) for path in learner_files}

    try:
        with tempfile.TemporaryDirectory(prefix=f"r07-t044-{label}-") as temporary:
            scratch = Path(temporary)
            destination = scratch / "exercises" / "practice" / SLUG
            destination.parent.mkdir(parents=True)
            shutil.copytree(exercise, destination)
            shutil.copytree(ROOT / "bin", scratch / "bin")
            shutil.copy2(ROOT / "config.json", scratch / "config.json")

            example = destination / config["files"]["example"][0]
            example.write_text(source, encoding="utf-8")
            test_name = config["files"]["test"][0]
            env = os.environ.copy()
            env["BATS_RUN_SKIPPED"] = "true"
            env["BATS_NO_COLOR"] = "1"
            result = subprocess.run(
                ["bash", "bin/validate_one_exercise", f"exercises/practice/{SLUG}"],
                cwd=scratch,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            plans = re.findall(r"(?m)^1\.\.(\d+)\s*$", result.stdout)
            count = int(plans[-1]) if plans else 0
            if count == 0:
                raise AssertionError(f"{label}: validator executed zero tests")
            if count != expected_count:
                raise AssertionError(
                    f"{label}: expected {expected_count} tests, got {count}\n{result.stdout}"
                )
            if result.returncode != 0:
                raise AssertionError(
                    f"{label}: validator exited {result.returncode}\n{result.stdout}"
                )
            report = {
                "variant": label,
                "exit_code": result.returncode,
                "test_count": count,
                "expected_test_count": expected_count,
                "output": result.stdout,
                "scratch_cleaned": True,
            }
    finally:
        after = {str(path): sha256(path) for path in learner_files}
        if before != after:
            raise AssertionError(f"{label}: learner solution files changed")

    report["scratch_cleaned"] = not scratch.exists()
    report["learner_hashes_unchanged"] = True
    return report


def main() -> None:
    exercise = ROOT / "exercises" / "practice" / SLUG
    config = json.loads(
        (exercise / ".meta" / "config.json").read_text(encoding="utf-8")
    )
    test_file = exercise / config["files"]["test"][0]
    expected_count = sum(
        1
        for line in test_file.read_text(encoding="utf-8").splitlines()
        if line.startswith("@test ")
    )
    if expected_count == 0:
        raise AssertionError("Rotational Cipher has no declared Bats tests")

    baseline = original_reference()
    refactored = (
        exercise / config["files"]["example"][0]
    ).read_text(encoding="utf-8")

    before = run_variant(baseline, "baseline", expected_count)
    after = run_variant(refactored, "refactored", expected_count)
    if before["output"] != after["output"]:
        difference = "".join(
            difflib.unified_diff(
                before["output"].splitlines(keepends=True),
                after["output"].splitlines(keepends=True),
                fromfile="baseline",
                tofile="refactored",
            )
        )
        raise AssertionError(f"Before/after test output differs:\n{difference}")

    evidence = ROOT / "work" / "R07-T044" / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    report = {
        "task": "R07-T044",
        "baseline_commit": BASE_COMMIT,
        "reference_path": REFERENCE_RELATIVE,
        "checks": [before, after],
        "outputs_identical": True,
        "named_cases": [
            {"name": "rotate a by 0, same output as input", "input": {"text": "a", "shiftKey": 0}, "expected": "a"},
            {"name": "rotate a by 1", "input": {"text": "a", "shiftKey": 1}, "expected": "b"},
            {"name": "rotate a by 26, same output as input", "input": {"text": "a", "shiftKey": 26}, "expected": "a"},
        ],
        "tool_versions": {
            "python": tool_version(["python3", "--version"]),
            "jq": tool_version(["jq", "--version"]),
            "bats": tool_version(["bats", "--version"]),
            "bash": tool_version(["bash", "--version"]),
            "grep": tool_version(["grep", "--version"]),
            "git": tool_version(["git", "--version"]),
        },
    }
    (evidence / "report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"PASS: baseline and refactored references produce identical output "
        f"for all {expected_count} Rotational Cipher tests"
    )


if __name__ == "__main__":
    main()
