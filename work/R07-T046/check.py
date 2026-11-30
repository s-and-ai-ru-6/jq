#!/usr/bin/env python3
"""Run reference tests and compare both approaches on the same cases."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = Path("exercises/practice/scrabble-score")


def run(args, **kwargs):
    result = subprocess.run(args, text=True, capture_output=True, **kwargs)
    if result.returncode:
        raise RuntimeError(f"{args!r} failed ({result.returncode})\n{result.stdout}\n{result.stderr}")
    return result


def score(program, word):
    payload = json.dumps({"word": word})
    return int(run(["jq", "-f", str(program)], input=payload).stdout.strip())


def main():
    source = ROOT / EXERCISE
    config = json.loads((source / ".meta/config.json").read_text())
    solution = source / config["files"]["solution"][0]
    example = source / config["files"]["example"][0]
    tests = source / config["files"]["test"][0]
    assert solution.is_file() and example.is_file() and tests.is_file()
    alternative = ROOT / "work/R07-T046/alternative.jq"
    cases = [("a", 1), ("A", 1), ("z", 10), ("cab", 7), ("CAB", 7), ("zoo", 12)]

    with tempfile.TemporaryDirectory(prefix="r07-t046-") as tmp:
        copied = Path(tmp) / EXERCISE
        shutil.copytree(source, copied, dirs_exist_ok=True)
        cfg = json.loads((copied / ".meta/config.json").read_text())
        shutil.copyfile(copied / cfg["files"]["example"][0], copied / cfg["files"]["solution"][0])
        validation = run([str(ROOT / "bin/validate_one_exercise"), str(copied)], cwd=ROOT)
        count = re.search(r"^1\.\.([0-9]+)$", validation.stdout, re.M)
        if not count or int(count.group(1)) == 0:
            raise AssertionError("reference validation returned zero or no Bats tests")
        print(f"Reference validation executed {count.group(1)} Bats cases.")

    print("word | expected | reference | direct-key alternative")
    for word, expected in cases:
        reference = score(example, word)
        other = score(alternative, word)
        print(f"{word} | {expected} | {reference} | {other}")
        assert reference == expected and other == expected


if __name__ == "__main__":
    main()
