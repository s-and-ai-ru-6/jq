#!/usr/bin/env python3
"""Validate the Hello World contract and the shared runner's failure guards."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "course_checks"))
from _runner import repository_root, run_validator, tool_version, write_evidence

ROOT = repository_root(ROOT)
SLUG = "hello-world"


def wrong_greeting(source: str) -> str:
    changed = source.replace('"Hello, World!"', '"Hello, Wrong!"', 1)
    if changed == source:
        raise AssertionError("Hello World mutation target was not found")
    return changed


def main() -> int:
    reference = run_validator(ROOT, SLUG, expected_success=True)
    if reference["test_count"] != 1:
        raise AssertionError(
            f"Expected exactly one Say Hi! test, got {reference['test_count']}"
        )
    if "Say Hi!" not in reference["output"]:
        raise AssertionError("Validator output did not identify the Say Hi! case")
    if not reference["scratch_cleaned"] or not reference["learner_hashes_unchanged"]:
        raise AssertionError("Scratch cleanup or learner-file integrity check failed")

    mutant = run_validator(
        ROOT,
        SLUG,
        expected_success=False,
        mutate_example=wrong_greeting,
    )
    if mutant["test_count"] != 1 or mutant["exit_code"] == 0:
        raise AssertionError("The deliberately incorrect greeting was not rejected")

    zero_test_caught = False
    try:
        run_validator(ROOT, SLUG, empty_tests=True)
    except AssertionError as error:
        zero_test_caught = "zero tests" in str(error)
    if not zero_test_caught:
        raise AssertionError("The shared runner did not reject an empty test selection")

    assertion_failure_caught = False
    try:
        run_validator(ROOT, SLUG, expected_success=False)
    except AssertionError as error:
        assertion_failure_caught = "expected=False" in str(error)
    if not assertion_failure_caught:
        raise AssertionError("The shared runner did not reject an unexpected success")

    reference["name"] = "hello-world reference"
    reference["note"] = (
        "The canonical case supplies an empty JSON object and expects the literal "
        "string Hello, World!; jq -r emits it without JSON quotes."
    )
    mutant["name"] = "deliberately incorrect greeting"
    report = {
        "task": "R07-T040",
        "result": "completed",
        "checks": [reference, mutant],
        "negative_self_tests": {
            "zero_test_caught": zero_test_caught,
            "assertion_failure_caught": assertion_failure_caught,
            "mutant_rejected": mutant["exit_code"] != 0,
        },
        "input_and_expected": {
            "case": "Say Hi!",
            "input": {},
            "expected_output": "Hello, World!",
            "actual_validator_output": reference["output"],
        },
        "tool_versions": {
            "python": tool_version(["python3", "--version"]),
            "jq": tool_version(["jq", "--version"]),
            "bats": tool_version(["bats", "--version"]),
            "bash": tool_version(["bash", "--version"]),
            "grep": tool_version(["grep", "--version"]),
        },
    }
    write_evidence(Path(__file__).resolve().parent, report)
    print(reference["output"])
    print("PASS: Say Hi! contract, mutation, zero-test guard, and assertion guard verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
