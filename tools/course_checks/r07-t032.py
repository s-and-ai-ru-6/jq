#!/usr/bin/env python3
"""Check test-generator reproducibility for atbash-cipher."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SLUG = "atbash-cipher"
REQUIRED = {"encode:encode yes", "encode:encode no", "encode:encode OMG"}


def prepare(source_root: Path, destination: Path) -> Path:
    exercise = destination / "exercises/practice" / SLUG
    exercise.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_root / "exercises/practice" / SLUG, exercise)
    generator = destination / "bin/test-generator"
    generator.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_root / "bin/test-generator", generator)
    return exercise


def normalize(text: str) -> str:
    return re.sub(r"(?m)^# generated on .*?$", "# generated on <timestamp>", text)


def cases(text: str) -> set[str]:
    return set(re.findall(r"^\s*@test\s+['\"]([^'\"]+)['\"]", text, re.M))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    source_root = args.repo_root.resolve()
    outputs = []
    commands = []
    with tempfile.TemporaryDirectory(prefix="r07-t032-") as tmp:
        base = Path(tmp)
        for index in (1, 2):
            copy_root = base / f"copy-{index}"
            exercise = prepare(source_root, copy_root)
            command = [sys.executable, str(copy_root / "bin/test-generator"),
                       "--no-pull", SLUG]
            commands.append(command)
            result = subprocess.run(command, cwd=copy_root, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    check=False)
            if result.returncode:
                raise SystemExit(f"generation {index} failed ({result.returncode}):\n{result.stdout}")
            outputs.append((exercise / "test-atbash-cipher.bats").read_text(encoding="utf-8"))
    first, second = map(normalize, outputs)
    if first != second:
        raise SystemExit("generated Bats files differ beyond the generated timestamp")
    actual_cases = cases(outputs[0])
    if not REQUIRED.issubset(actual_cases):
        raise SystemExit(f"named cases missing from generated output: {sorted(REQUIRED - actual_cases)}")
    if cases(outputs[1]) != actual_cases:
        raise SystemExit("the second generation silently changed the test case set")
    print(json.dumps({
        "command": "python3 bin/test-generator --no-pull atbash-cipher",
        "runs": 2,
        "normalized_outputs_identical": True,
        "timestamp_normalization": "# generated on <timestamp>",
        "case_count": len(actual_cases),
        "required_cases": sorted(REQUIRED),
        "actual_cases": sorted(actual_cases),
        "expected": "both fresh copies generate identical enabled cases after timestamp normalization",
        "actual": "identical",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
