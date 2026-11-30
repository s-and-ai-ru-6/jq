#!/usr/bin/env python3
"""Validate the maintained reference in a temporary exercise copy."""
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = Path("exercises/practice/difference-of-squares")


def run(args, **kwargs):
    result = subprocess.run(args, text=True, capture_output=True, **kwargs)
    if result.returncode:
        raise RuntimeError(f"{args!r} failed ({result.returncode})\n{result.stdout}\n{result.stderr}")
    return result


def main():
    source = ROOT / EXERCISE
    config = json.loads((source / ".meta/config.json").read_text())
    solution = source / config["files"]["solution"][0]
    example = source / config["files"]["example"][0]
    tests = source / config["files"]["test"][0]
    assert solution.is_file() and example.is_file() and tests.is_file()

    cases = [(1, "squareOfSum", 1), (5, "squareOfSum", 225), (100, "squareOfSum", 25502500),
             (1, "difference", 0), (5, "difference", 170), (100, "difference", 25164150)]
    with tempfile.TemporaryDirectory(prefix="r07-t045-") as tmp:
        copied = Path(tmp) / EXERCISE
        shutil.copytree(source, copied, dirs_exist_ok=True)
        cfg = json.loads((copied / ".meta/config.json").read_text())
        shutil.copyfile(copied / cfg["files"]["example"][0], copied / cfg["files"]["solution"][0])
        validation = run([str(ROOT / "bin/validate_one_exercise"), str(copied)], cwd=ROOT)
        count_match = re.search(r"^1\.\.([0-9]+)$", validation.stdout, re.M)
        if not count_match or int(count_match.group(1)) == 0:
            raise AssertionError("validator returned no non-zero Bats test count")
        print(f"Reference validation executed {count_match.group(1)} Bats cases.")

        print("Inputs and expected/actual outputs:")
        for n, operation, want in cases:
            payload = json.dumps({"property": operation, "input": {"number": n}})
            actual = run(["jq", "-f", str(example)], input=payload).stdout.strip()
            if json.loads(actual) != want:
                raise AssertionError(f"{payload}: expected {want}, got {actual}")
            print(f"{payload} => expected {want}, actual {actual}")

        print("\nMedian end-to-end CLI time (5 repetitions; includes startup):")
        for n in (1, 5, 100):
            payload = json.dumps({"property": "difference", "input": {"number": n}})
            samples = []
            for _ in range(5):
                start = time.perf_counter_ns()
                actual = run(["jq", "-f", str(example)], input=payload).stdout.strip()
                samples.append((time.perf_counter_ns() - start) / 1_000_000)
                if json.loads(actual) != {1: 0, 5: 170, 100: 25164150}[n]:
                    raise AssertionError(f"incorrect result before timing n={n}: {actual}")
            print(f"n={n}: median={statistics.median(samples):.3f} ms; samples={[round(x, 3) for x in samples]}")

    print(f"jq: {run(['jq', '--version']).stdout.strip()}")
    print(f"Python: {sys.version.split()[0]}")


if __name__ == "__main__":
    main()
