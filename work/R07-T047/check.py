#!/usr/bin/env python3
"""Validate ETL's reference and assert both guidance micro-example outputs."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = Path("exercises/practice/etl")


def run(args, **kwargs):
    result = subprocess.run(args, text=True, capture_output=True, **kwargs)
    if result.returncode:
        raise RuntimeError(f"{args!r} failed ({result.returncode})\n{result.stdout}\n{result.stderr}")
    return result


def jq(expression, data):
    return json.loads(run(["jq", expression], input=json.dumps(data)).stdout)


def main():
    source = ROOT / EXERCISE
    config = json.loads((source / ".meta/config.json").read_text())
    solution = source / config["files"]["solution"][0]
    example = source / config["files"]["example"][0]
    tests = source / config["files"]["test"][0]
    assert solution.is_file() and example.is_file() and tests.is_file()
    data = {"legacy": {"1": ["A", "E"], "3": ["B"]}}
    expected = {"a": 1, "b": 3, "e": 1}
    actual = jq("[.legacy | to_entries[] | {key: (.value[] | ascii_downcase), value: (.key | tonumber)}] | sort_by(.key) | from_entries", data)
    assert actual == expected, (expected, actual)
    print(f"Micro-example: expected {expected}, actual {actual}")
    contrast = jq("[.legacy | to_entries[] | .value[] | ascii_downcase]", data)
    contrast_expected = ["a", "e", "b"]
    assert contrast == contrast_expected, (contrast_expected, contrast)
    print(f"Stream contrast: expected {contrast_expected}, actual {contrast}")

    with tempfile.TemporaryDirectory(prefix="r07-t047-") as tmp:
        copied = Path(tmp) / EXERCISE
        shutil.copytree(source, copied, dirs_exist_ok=True)
        cfg = json.loads((copied / ".meta/config.json").read_text())
        shutil.copyfile(copied / cfg["files"]["example"][0], copied / cfg["files"]["solution"][0])
        result = run([str(ROOT / "bin/validate_one_exercise"), str(copied)], cwd=ROOT)
        match = re.search(r"^1\.\.([0-9]+)$", result.stdout, re.M)
        if not match or int(match.group(1)) == 0:
            raise AssertionError("reference validation returned zero or no Bats tests")
        print(f"Reference validation executed {match.group(1)} Bats cases.")


if __name__ == "__main__":
    main()
