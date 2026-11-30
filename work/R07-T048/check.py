#!/usr/bin/env python3
"""Exercise the metadata checker with the real config and invalid fixtures."""
import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "tools/course_checks/r07-t048.py"
spec = importlib.util.spec_from_file_location("roman_check", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def main():
    actual = module.check_files(ROOT / "exercises/practice/roman-numerals")
    print(f"Real config: PASS ({len(actual)} declared paths)")
    for name, config, files, expected in (
        ("missing-reference", {"solution": ["stub.jq"], "test": ["test.bats"], "example": [".meta/example.jq"]}, ["stub.jq", "test.bats"], "does not exist"),
        ("missing-test", {"solution": ["stub.jq"], "test": ["absent.bats"], "example": [".meta/example.jq"]}, ["stub.jq", ".meta/example.jq"], "does not exist"),
        ("outside-exercise", {"solution": ["stub.jq"], "test": ["test.bats"], "example": ["../outside.jq"]}, ["stub.jq", "test.bats"], "escapes the exercise"),
    ):
        with tempfile.TemporaryDirectory(prefix=f"r07-t048-{name}-") as tmp:
            exercise = Path(tmp)
            (exercise / ".meta").mkdir()
            for file in files:
                p = exercise / file
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("fixture\n")
            (exercise / ".meta/config.json").write_text(json.dumps({"files": config}))
            try:
                module.check_files(exercise)
            except ValueError as error:
                assert expected in str(error), str(error)
                print(f"{name}: rejected as expected ({error})")
            else:
                raise AssertionError(f"{name} fixture was accepted")
    paths, cases = module.validate(ROOT)
    print(f"Focused reference validation: {cases} Bats cases; declared paths: {len(paths)}")


if __name__ == "__main__":
    main()
