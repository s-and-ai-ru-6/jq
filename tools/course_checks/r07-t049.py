#!/usr/bin/env python3
"""Validate knapsack using the maintained reference in a disposable copy."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = Path("exercises/practice/knapsack")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(root=ROOT, example_text=None, test_text=None):
    root = Path(root).resolve()
    source = root / EXERCISE
    cfg = json.loads((source / ".meta/config.json").read_text())
    stub = source / cfg["files"]["solution"][0]
    example = source / cfg["files"]["example"][0]
    tests = source / cfg["files"]["test"][0]
    before = digest(stub)
    with tempfile.TemporaryDirectory(prefix="r07-t049-") as tmp:
        copy = Path(tmp) / EXERCISE
        shutil.copytree(source, copy, dirs_exist_ok=True)
        ccfg = json.loads((copy / ".meta/config.json").read_text())
        copied_example = copy / ccfg["files"]["example"][0]
        copied_stub = copy / ccfg["files"]["solution"][0]
        copied_tests = copy / ccfg["files"]["test"][0]
        if example_text is not None:
            copied_example.write_text(example_text)
        if test_text is not None:
            copied_tests.write_text(test_text)
        shutil.copyfile(copied_example, copied_stub)
        try:
            child = subprocess.run([str(root / "bin/validate_one_exercise"), str(copy)],
                                   cwd=root, text=True, capture_output=True)
        finally:
            after = digest(stub)
        if before != after:
            raise AssertionError("learner file changed during isolated validation")
        if child.returncode:
            raise RuntimeError(f"validator exited {child.returncode}\n{child.stdout}\n{child.stderr}")
        if not match or int(match.group(1)) == 0:
            raise AssertionError("validator reported a zero-test or uncountable run")
        return int(match.group(1)), before, after, child.stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-check", action="store_true", help="also verify failing-reference and zero-test behavior")
    args = parser.parse_args()
    count, before, after, _ = validate()
    print(f"PASS: {count} Bats cases; learner SHA-256 {before} (unchanged: {before == after})")
    if args.self_check:
        failing = "not valid jq syntax @@@\n"
        try:
            validate(example_text=failing)
        except RuntimeError:
            print("PASS: failing reference propagated as a non-zero validation")
        else:
            raise AssertionError("deliberately failing reference was accepted")
        no_tests = "#!/usr/bin/env bats\n# [[ $BATS_RUN_SKIPPED == \"true\" ]] || skip\n"
        try:
            validate(test_text=no_tests)
        except AssertionError as error:
            if "zero-test" not in str(error):
                raise
            print("PASS: zero-test run rejected")
        else:
            raise AssertionError("zero-test run was accepted")


if __name__ == "__main__":
    main()
