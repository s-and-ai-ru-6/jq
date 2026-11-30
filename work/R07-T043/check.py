#!/usr/bin/env python3
"""Check the RLE reference and prove the singleton/count mutant is rejected."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

os.environ["BATS_RUN_SKIPPED"] = "true"
ROOT = Path(__file__).resolve().parents[2]
SLUG = "run-length-encoding"
REJECTING_CASES = [
    "run-length encode a string:single characters only are encoded without count",
    "run-length encode a string:string with no single characters",
]


def tool_version(command):
    try:
        result = subprocess.run(
            command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False
        )
    except OSError as error:
        return f"unavailable ({error})"
    return result.stdout.strip() if result.returncode == 0 else f"unavailable (exit {result.returncode})"


def run(mutant=False):
    exercise = ROOT / "exercises/practice" / SLUG
    config = json.loads((exercise / ".meta/config.json").read_text(encoding="utf-8"))
    test_name = config["files"]["test"][0]
    expected_count = sum(
        1
        for line in (exercise / test_name).read_text(encoding="utf-8").splitlines()
        if line.startswith("@test ")
    )
    with tempfile.TemporaryDirectory(prefix="r07-t043-") as temporary:
        scratch = Path(temporary)
        destination = scratch / "exercises/practice" / SLUG
        destination.parent.mkdir(parents=True)
        shutil.copytree(exercise, destination)
        shutil.copytree(ROOT / "bin", scratch / "bin")
        shutil.copy2(ROOT / "config.json", scratch / "config.json")
        reference_path = destination / config["files"]["example"][0]
        reference = reference_path.read_text(encoding="utf-8")
        if mutant:
            needle = 'if $count == "1" then "" else $count end'
            changed = reference.replace(
                needle, 'if $count != "1" then "" else $count end', 1
            )
            if changed == reference:
                raise AssertionError("Mutation target not found in the reference")
            reference = changed
        for relative in config["files"]["solution"]:
            (destination / relative).write_text(reference, encoding="utf-8")

        result = subprocess.run(
            ["bash", "bin/validate_one_exercise", f"exercises/practice/{SLUG}"],
            cwd=scratch,
            env=os.environ.copy(),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        plans = re.findall(r"(?m)^1\.\.(\d+)\s*$", result.stdout)
        count = int(plans[-1]) if plans else 0
        if count == 0:
            raise AssertionError("Validator executed zero tests")
        if count != expected_count:
            raise AssertionError(
                f"Expected {expected_count} enabled tests, got {count}\n{result.stdout}"
            )
        if not mutant and result.returncode != 0:
            raise AssertionError(f"Reference failed\n{result.stdout}")
        if mutant:
            if result.returncode == 0:
                raise AssertionError("Deliberate mutant unexpectedly passed")
            failed_lines = [
                line for line in result.stdout.splitlines() if line.startswith("not ok ")
            ]
            for case in REJECTING_CASES:
                if not any(case in line for line in failed_lines):
                    raise AssertionError(
                        f"Expected mutant rejection from case {case!r}; "
                        f"observed failures: {failed_lines}"
                    )
        return {
            "mutant": mutant,
            "exit_code": result.returncode,
            "test_count": count,
            "expected_test_count": expected_count,
            "rejecting_cases": REJECTING_CASES if mutant else [],
            "output": result.stdout,
            "scratch_cleaned": not scratch.exists(),
        }


def main():
    exercise = ROOT / "exercises/practice" / SLUG
    config = json.loads((exercise / ".meta/config.json").read_text(encoding="utf-8"))
    learner_files = [exercise / relative for relative in config["files"]["solution"]]
    before = {
        str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        if path.is_file()
        else "MISSING"
        for path in learner_files
    }
    try:
        reports = [run(), run(mutant=True)]
    finally:
        after = {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            if path.is_file()
            else "MISSING"
            for path in learner_files
        }
        if before != after:
            raise AssertionError("Learner solution changed during a failing or successful run")
    evidence = ROOT / "work/R07-T043/evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    report = {
        "task": "R07-T043",
        "checks": reports,
        "learner_hashes_unchanged": True,
        "mutation": {
            "change": 'invert the condition if $count == "1" to if $count != "1"',
            "cases": [
                {
                    "uuid": "52012823-b7e6-4277-893c-5b96d42f82de",
                    "name": REJECTING_CASES[0],
                    "input": "XYZ",
                    "expected": "XYZ",
                },
                {
                    "uuid": "b7868492-7e3a-415f-8da3-d88f51f80409",
                    "name": REJECTING_CASES[1],
                    "input": "AABBBCCCC",
                    "expected": "2A3B4C",
                },
            ],
        },
        "tool_versions": {
            "python": tool_version(["python3", "--version"]),
            "jq": tool_version(["jq", "--version"]),
            "bats": tool_version(["bats", "--version"]),
            "bash": tool_version(["bash", "--version"]),
            "grep": tool_version(["grep", "--version"]),
        },
    }
    (evidence / "report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print("PASS: reference passes and the named singleton/count mutant is rejected")


if __name__ == "__main__":
    main()
