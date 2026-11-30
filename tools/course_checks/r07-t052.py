#!/usr/bin/env python3
"""Reusable reproducibility check for spiral-matrix test generation."""

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SLUG = "spiral-matrix"
EXERCISE_REL = Path("exercises/practice") / SLUG
ANCHOR_CASES = ("empty spiral", "trivial spiral", "spiral of size 2")
TIMESTAMP_LINE_RE = re.compile(r"(?m)^# generated on [0-9]{4}-[0-9]{2}-[0-9]{2}T[^\n]*$")
TEST_NAME_RE = re.compile(r"^\s*@test\s+['\"]([^'\"]+)['\"]", re.M)


def find_generator_python() -> str:
    """Return a Python 3.11+ interpreter with both tomllib and jinja2."""
    candidates = [sys.executable]
    for name in (
        "/opt/homebrew/bin/python3",
        "python3.15",
        "python3.14",
        "python3.13",
        "python3.12",
        "python3.11",
        "python3",
    ):
        resolved = name if Path(name).is_absolute() else shutil.which(name)
        if resolved and resolved not in candidates:
            candidates.append(resolved)

    probe = "import tomllib, jinja2; print('ok')"
    for candidate in candidates:
        res = subprocess.run(
            [candidate, "-c", probe],
            text=True,
            capture_output=True,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip() == "ok":
            return candidate
    raise RuntimeError(
        "No Python 3.11+ interpreter with tomllib and jinja2 found; "
        "install jinja2 for Python 3.11+ before running test-generator."
    )


def find_problem_specs() -> Path:
    """Locate the Exercism problem-specifications cache directory."""
    cache_dir = os.getenv("XDG_CACHE_HOME", str(Path.home() / ".cache"))
    specs = Path(cache_dir) / "exercism/configlet/problem-specifications"
    canonical = specs / "exercises" / SLUG / "canonical-data.json"
    if not canonical.is_file():
        raise FileNotFoundError(
            f"Missing canonical-data.json at {canonical}; "
            "populate problem-specifications in XDG_CACHE_HOME/~/.cache first."
        )
    return specs


def load_toml(python_exe: str, path: Path) -> dict:
    """Load a TOML file via tomllib in the generator Python interpreter."""
    script = (
        "import json, sys, tomllib; "
        "data = tomllib.load(open(sys.argv[1], 'rb')); "
        "print(json.dumps(data))"
    )
    res = subprocess.run(
        [python_exe, "-c", script, str(path)],
        text=True,
        capture_output=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Failed to parse TOML {path}: {res.stderr.strip()}")
    return json.loads(res.stdout)


def flatten_cases(cases: list) -> list:
    """Flatten nested canonical-data case groups preserving order."""
    flat = []
    for item in cases:
        if "cases" in item:
            flat.extend(flatten_cases(item["cases"]))
        else:
            flat.append(item)
    return flat


def enabled_canonical_cases(python_exe: str, exercise_dir: Path, specs_dir: Path) -> list:
    """Return canonical cases enabled by .meta/tests.toml in canonical order."""
    canonical = json.loads(
        (specs_dir / "exercises" / SLUG / "canonical-data.json").read_text(encoding="utf-8")
    )
    tests_toml = load_toml(python_exe, exercise_dir / ".meta/tests.toml")
    reimplemented = {
        entry["reimplements"]
        for entry in tests_toml.values()
        if isinstance(entry, dict) and entry.get("include", True) and "reimplements" in entry
    }
    enabled = []
    for case in flatten_cases(canonical["cases"]):
        uuid = case["uuid"]
        if uuid not in tests_toml or uuid in reimplemented:
            continue
        if not tests_toml[uuid].get("include", True):
            continue
        enabled.append(case)
    return enabled


def normalize_generated_header(text: str) -> str:
    """Normalize only the `# generated on <timestamp>` header line."""
    normalized, count = TIMESTAMP_LINE_RE.subn("# generated on <timestamp>", text, count=1)
    if count != 1:
        raise AssertionError("Expected exactly one `# generated on <ISO-timestamp>` line")
    return normalized


def extract_test_names(text: str) -> list:
    """Return @test descriptions in file order."""
    return TEST_NAME_RE.findall(text)


def prepare_temp_copy(source_root: Path, dest_root: Path, test_rel: str) -> Path:
    """Copy bin/test-generator and the exercise (with dotfiles) into a fresh copy."""
    gen_dst = dest_root / "bin/test-generator"
    gen_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_root / "bin/test-generator", gen_dst)

    ex_dst = dest_root / EXERCISE_REL
    shutil.copytree(source_root / EXERCISE_REL, ex_dst)

    # Remove the pre-existing Bats file so bin/test-generator must render from scratch
    # instead of returning early on its existing-file comparison.
    existing_test = ex_dst / test_rel
    if existing_test.exists():
        existing_test.unlink()
    return ex_dst


def verify_generation(repo_root: Path) -> dict:
    """Run two fresh test generations and compare outputs and enabled cases."""
    repo_root = repo_root.resolve()
    exercise_dir = repo_root / EXERCISE_REL
    config = json.loads((exercise_dir / ".meta/config.json").read_text(encoding="utf-8"))
    test_rel = config["files"]["test"][0]

    python_exe = find_generator_python()
    specs_dir = find_problem_specs()
    expected_cases = enabled_canonical_cases(python_exe, exercise_dir, specs_dir)
    expected_names = [case["description"] for case in expected_cases]
    if not expected_names:
        raise AssertionError("Enabled canonical case list is empty")

    for anchor in ANCHOR_CASES:
        if anchor not in expected_names:
            raise AssertionError(f"Anchor case missing from enabled cases: {anchor}")

    checked_in_text = (exercise_dir / test_rel).read_text(encoding="utf-8")
    outputs = []
    timestamps = []

    with tempfile.TemporaryDirectory(prefix="r07-t052-gen-") as tmp:
        tmp_path = Path(tmp)
        for idx in (1, 2):
            copy_root = tmp_path / f"copy-{idx}"
            copy_ex = prepare_temp_copy(repo_root, copy_root, test_rel)
            cmd = [
                python_exe,
                str(copy_root / "bin/test-generator"),
                "--no-pull",
                str(EXERCISE_REL),
            ]
            res = subprocess.run(
                cmd,
                cwd=copy_root,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            if res.returncode != 0:
                raise RuntimeError(
                    f"Generation {idx} failed with exit {res.returncode}:\n{res.stdout}"
                )
            generated_path = copy_ex / test_rel
            if not generated_path.is_file():
                raise AssertionError(f"Generation {idx} did not write {test_rel}")
            text = generated_path.read_text(encoding="utf-8")
            match = TIMESTAMP_LINE_RE.search(text)
            if not match:
                raise AssertionError(f"Generation {idx} missing generated timestamp line")
            timestamps.append(match.group(0))
            outputs.append(text)

    norm_1 = normalize_generated_header(outputs[0])
    norm_2 = normalize_generated_header(outputs[1])
    norm_checked_in = normalize_generated_header(checked_in_text)

    if norm_1 != norm_2:
        diff = "".join(
            difflib.unified_diff(
                norm_1.splitlines(True),
                norm_2.splitlines(True),
                fromfile="copy-1",
                tofile="copy-2",
            )
        )
        raise AssertionError(f"Fresh generations differ beyond timestamp:\n{diff}")

    if norm_1 != norm_checked_in:
        diff = "".join(
            difflib.unified_diff(
                norm_checked_in.splitlines(True),
                norm_1.splitlines(True),
                fromfile="checked-in",
                tofile="regenerated",
            )
        )
        raise AssertionError(
            f"Regenerated Bats file differs from checked-in {test_rel} beyond timestamp:\n{diff}"
        )

    cases_1 = extract_test_names(outputs[0])
    cases_2 = extract_test_names(outputs[1])
    cases_checked_in = extract_test_names(checked_in_text)
    if not (cases_1 == cases_2 == cases_checked_in == expected_names):
        raise AssertionError(
            "Test case mismatch across generations/canonical spec: "
            f"gen1={cases_1}, gen2={cases_2}, checked_in={cases_checked_in}, expected={expected_names}"
        )

    return {
        "exercise": SLUG,
        "command": "python3 bin/test-generator --no-pull exercises/practice/spiral-matrix",
        "generator_python": python_exe,
        "specs_dir": str(specs_dir),
        "runs": 2,
        "timestamps": timestamps,
        "timestamp_normalization": "# generated on <timestamp>",
        "normalized_two_copies_match": True,
        "normalized_matches_checked_in": True,
        "case_count": len(cases_1),
        "anchor_cases": list(ANCHOR_CASES),
        "cases": [
            {
                "uuid": case["uuid"],
                "description": case["description"],
                "input": case["input"],
                "expected": case["expected"],
            }
            for case in expected_cases
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    summary = verify_generation(args.repo_root)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, FileNotFoundError, RuntimeError, json.JSONDecodeError, OSError) as exc:
        print(f"r07-t052 check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
