#!/usr/bin/env python3
"""Verification script for R07-T056: compare reference and alternative bottle-song solutions."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

EXERCISE_REL = Path("exercises/practice/bottle-song")
REQUIRED_CASES = (
    "verse:single verse:first generic verse",
    "verse:single verse:last generic verse",
    "verse:single verse:verse with 2 bottles",
)


class CheckFailure(RuntimeError):
    """Raised when validation or an assertion fails."""


def find_repo_root() -> Path:
    """Locate the repository root relative to this script."""
    return Path(__file__).resolve().parents[2]


def build_env() -> dict[str, str]:
    """Build subprocess environment with Homebrew tools prioritized and BATS_RUN_SKIPPED=true."""
    env = os.environ.copy()
    homebrew_bin = "/opt/homebrew/bin"
    current_path = env.get("PATH", "")
    parts = [p for p in current_path.split(os.pathsep) if p]
    if os.path.isdir(homebrew_bin) and homebrew_bin not in parts[:1]:
        parts = [homebrew_bin] + [p for p in parts if p != homebrew_bin]
    env["PATH"] = os.pathsep.join(parts)
    env["BATS_RUN_SKIPPED"] = "true"
    return env


def load_config(exercise_dir: Path) -> dict[str, list[str]]:
    """Resolve solution, test, and example paths from .meta/config.json."""
    config_path = exercise_dir / ".meta" / "config.json"
    with config_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    files = data.get("files", {})
    if not files.get("solution") or not files.get("test") or not files.get("example"):
        raise CheckFailure(f"Incomplete files config in {config_path}")
    return files


def load_enabled_tests(exercise_dir: Path) -> list[str]:
    """Return enabled test descriptions from .meta/tests.toml."""
    toml_path = exercise_dir / ".meta" / "tests.toml"
    with toml_path.open("rb") as fh:
        data = tomllib.load(fh)
    enabled: list[str] = []
    for entry in data.values():
        if isinstance(entry, dict) and entry.get("include", True) is not False:
            desc = entry.get("description", "")
            enabled.append(desc)
    return enabled


def parse_tap_output(stdout: str) -> tuple[list[str], list[str], list[str]]:
    """Parse Bats TAP output into (passed_executed, skipped, failed)."""
    passed: list[str] = []
    skipped: list[str] = []
    failed: list[str] = []

    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        ok_match = re.match(r"^ok\s+\d+\s+(.+)$", line)
        if ok_match:
            rest = ok_match.group(1)
            skip_match = re.match(r"^(.+?)\s+#\s*skip(?:\s.*)?$", rest, re.IGNORECASE)
            if skip_match:
                skipped.append(skip_match.group(1).strip())
            else:
                passed.append(rest.strip())
            continue

        not_ok_match = re.match(r"^not ok\s+\d+\s+(.+)$", line)
        if not_ok_match:
            failed.append(not_ok_match.group(1).strip())

    return passed, skipped, failed


def run_validator_in_copy(
    repo_root: Path,
    impl_source: Path,
    env: dict[str, str],
    expected_count: int,
    *,
    mutate_copy: callable | None = None,
) -> dict[str, object]:
    """Copy exercise (including dotfiles) and validator into a temp dir and validate."""
    src_exercise = repo_root / EXERCISE_REL
    files_cfg = load_config(src_exercise)
    example_rel = files_cfg["example"][0]
    test_rel = files_cfg["test"][0]
    solution_rel = files_cfg["solution"][0]

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmp_root = Path(tmpdir_str)
        tmp_bin = tmp_root / "bin"
        tmp_bin.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo_root / "bin" / "validate_one_exercise", tmp_bin / "validate_one_exercise")

        tmp_exercise = tmp_root / EXERCISE_REL
        shutil.copytree(src_exercise, tmp_exercise, symlinks=False)

        # Substitute implementation only in the temporary copy
        target_example = tmp_exercise / example_rel
        target_example.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(impl_source, target_example)

        if mutate_copy is not None:
            mutate_copy(tmp_exercise, test_rel, solution_rel, example_rel)

        proc = subprocess.run(
            [str(tmp_bin / "validate_one_exercise"), str(EXERCISE_REL)],
            cwd=tmp_root,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

        passed, skipped, failed = parse_tap_output(proc.stdout)
        executed_count = len(passed) + len(failed)

        if proc.returncode != 0:
            raise CheckFailure(
                f"Validator exited with {proc.returncode}.\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )
        if executed_count == 0:
            raise CheckFailure(f"Zero tests executed.\nSTDOUT:\n{proc.stdout}")
        if failed:
            raise CheckFailure(f"Failed tests: {failed}\nSTDOUT:\n{proc.stdout}")
        if executed_count != expected_count:
            raise CheckFailure(
                f"Expected {expected_count} executed tests, got {executed_count} (skipped={len(skipped)})."
            )
        missing_required = [name for name in REQUIRED_CASES if name not in passed]
        if missing_required:
            raise CheckFailure(f"Required cases did not run and pass: {missing_required}")

        return {
            "returncode": proc.returncode,
            "executed_count": executed_count,
            "passed_count": len(passed),
            "skipped_count": len(skipped),
            "passed_cases": passed,
        }


def extract_bats_cases(bats_path: Path) -> list[dict[str, object]]:
    """Extract test names, JSON inputs, and expected JSON outputs from the .bats file."""
    content = bats_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"@test\s+'([^']+)'\s*\{.*?"
        r"<<\s*'END_INPUT'\s*\n(.*?)\nEND_INPUT.*?"
        r"expected='(.*?)'\n\s*assert_equal",
        re.DOTALL,
    )
    cases: list[dict[str, object]] = []
    for match in pattern.finditer(content):
        name = match.group(1)
        input_raw = match.group(2).strip()
        # In bash single-quoted strings, '"'"' represents a literal apostrophe
        expected_raw = match.group(3).replace("""'"'"'""", "'")
        cases.append(
            {
                "name": name,
                "input": json.loads(input_raw),
                "expected": json.loads(expected_raw),
            }
        )
    return cases


def run_jq_case(jq_file: Path, input_obj: dict[str, object], env: dict[str, str]) -> list[str]:
    """Run jq -c -f <jq_file> on a single JSON input and parse output."""
    proc = subprocess.run(
        ["jq", "-c", "-f", str(jq_file)],
        input=json.dumps(input_obj),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise CheckFailure(f"jq failed on {jq_file.name}: {proc.stderr}")
    return json.loads(proc.stdout.strip())


def collect_tool_versions(env: dict[str, str]) -> dict[str, str]:
    """Collect tool version strings without personal paths."""
    commands = {
        "git": ["git", "--version"],
        "gh": ["gh", "--version"],
        "jq": ["jq", "--version"],
        "grep": ["ggrep", "--version"],
        "bats": ["bats", "--version"],
        "bash": ["bash", "--version"],
        "python3": [sys.executable, "--version"],
    }
    versions: dict[str, str] = {}
    for tool, cmd in commands.items():
        proc = subprocess.run(cmd, env=env, text=True, capture_output=True, check=False)
        if proc.returncode == 0 and proc.stdout.strip():
            versions[tool] = proc.stdout.strip().splitlines()[0]
        else:
            versions[tool] = f"unavailable (rc={proc.returncode})"
    return versions


def run_self_tests(
    repo_root: Path,
    ref_path: Path,
    env: dict[str, str],
    expected_count: int,
) -> dict[str, str]:
    """Verify check logic catches zero-test, non-zero-exit, and assertion-failure modes."""
    results: dict[str, str] = {}

    # 1. Zero-test run
    def mutate_zero_tests(tmp_ex: Path, test_rel: str, _sol: str, _ex: str) -> None:
        bats_file = tmp_ex / test_rel
        bats_file.write_text("#!/usr/bin/env bats\n# [[ $BATS_RUN_SKIPPED == \"true\" ]] || skip\n", encoding="utf-8")

    try:
        run_validator_in_copy(repo_root, ref_path, env, expected_count, mutate_copy=mutate_zero_tests)
    except CheckFailure:
        results["zero_test_caught"] = "PASS"
    else:
        raise CheckFailure("Self-test failed: zero-test run was not caught")

    # 2. Non-zero child exit (broken jq implementation)
    with tempfile.NamedTemporaryFile("w", suffix=".jq", delete=False, encoding="utf-8") as tf:
        tf.write('"deliberately broken" | halt_error\n')
        broken_jq = Path(tf.name)
    try:
        try:
            run_validator_in_copy(repo_root, broken_jq, env, expected_count)
        except CheckFailure:
            results["nonzero_exit_caught"] = "PASS"
        else:
            raise CheckFailure("Self-test failed: non-zero child exit was not caught")
    finally:
        broken_jq.unlink(missing_ok=True)

    # 3. Assertion failure (required case skipped -> skipped not counted as executed)
    def mutate_skip_required(tmp_ex: Path, test_rel: str, _sol: str, _ex: str) -> None:
        bats_file = tmp_ex / test_rel
        text = bats_file.read_text(encoding="utf-8")
        # Force a literal skip regardless of BATS_RUN_SKIPPED
        text = text.replace(
            "@test 'verse:single verse:verse with 2 bottles' {",
            "@test 'verse:single verse:verse with 2 bottles' {\n    skip 'forced skip for self-test'",
            1,
        )
        bats_file.write_text(text, encoding="utf-8")

    try:
        run_validator_in_copy(repo_root, ref_path, env, expected_count, mutate_copy=mutate_skip_required)
    except CheckFailure:
        results["assertion_failure_caught"] = "PASS"
    else:
        raise CheckFailure("Self-test failed: assertion failure was not caught")

    # 4. Wrong output (valid jq exiting 0, but wrong lyrics -> bats assert_equal fails)
    with tempfile.NamedTemporaryFile("w", suffix=".jq", delete=False, encoding="utf-8") as tf:
        tf.write("[]\n")
        wrong_jq = Path(tf.name)
    try:
        try:
            run_validator_in_copy(repo_root, wrong_jq, env, expected_count)
        except CheckFailure:
            results["wrong_output_caught"] = "PASS"
        else:
            raise CheckFailure("Self-test failed: wrong output was not caught")
    finally:
        wrong_jq.unlink(missing_ok=True)

    return results


def main() -> int:
    repo_root = find_repo_root()
    work_dir = repo_root / "work" / "R07-T056"
    exercise_dir = repo_root / EXERCISE_REL
    env = build_env()

    files_cfg = load_config(exercise_dir)
    ref_path = exercise_dir / files_cfg["example"][0]
    alt_path = work_dir / "alternative.jq"
    bats_path = exercise_dir / files_cfg["test"][0]

    enabled_tests = load_enabled_tests(exercise_dir)
    expected_count = len(enabled_tests)
    if expected_count == 0:
        raise CheckFailure("No enabled tests found in .meta/tests.toml")

    ref_result = run_validator_in_copy(repo_root, ref_path, env, expected_count)
    alt_result = run_validator_in_copy(repo_root, alt_path, env, expected_count)
    self_test_results = run_self_tests(repo_root, ref_path, env, expected_count)

    cases = extract_bats_cases(bats_path)
    if len(cases) != expected_count:
        raise CheckFailure(f"Extracted {len(cases)} cases from bats, expected {expected_count}")

    case_comparisons: list[dict[str, object]] = []
    for case in cases:
        ref_actual = run_jq_case(ref_path, case["input"], env)
        alt_actual = run_jq_case(alt_path, case["input"], env)
        if ref_actual != case["expected"] or alt_actual != case["expected"]:
            raise CheckFailure(f"Output mismatch for case: {case['name']}")
        case_comparisons.append(
            {
                "name": case["name"],
                "input": case["input"],
                "expected": case["expected"],
                "reference_actual": ref_actual,
                "alternative_actual": alt_actual,
                "match": True,
            }
        )

    versions = collect_tool_versions(env)
    versions_text = "\n".join(f"{k}: {v}" for k, v in versions.items()) + "\n"
    (work_dir / "tool_versions.txt").write_text(versions_text, encoding="utf-8")

    evidence = {
        "exercise": str(EXERCISE_REL),
        "enabled_test_count": expected_count,
        "required_cases": list(REQUIRED_CASES),
        "reference": ref_result,
        "alternative": alt_result,
        "self_tests": self_test_results,
        "cases": case_comparisons,
    }
    (work_dir / "results.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    print(f"Reference executed cases: {ref_result['executed_count']}/{expected_count}")
    print(f"Alternative executed cases: {alt_result['executed_count']}/{expected_count}")
    print("Self-tests: " + ", ".join(f"{k}={v}" for k, v in self_test_results.items()))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except CheckFailure as exc:
        print(f"CHECK FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
