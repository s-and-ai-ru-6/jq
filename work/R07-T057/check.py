#!/usr/bin/env python3
"""Verification script for R07-T057 (exercises/practice/space-age)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def count_enabled_toml_entries(toml_text: str) -> int:
    """Count enabled [section] entries in tests.toml without tomllib (Python <3.11)."""
    sections: list[bool] = []
    for raw_line in toml_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^\[[^\]]+\]\s*(?:#.*)?$", line):
            sections.append(True)
        elif sections:
            if re.match(r"^include\s*=\s*false(?:\s*(?:#.*)?)$", line):
                sections[-1] = False
            elif re.match(r"^include\s*=\s*true(?:\s*(?:#.*)?)$", line):
                sections[-1] = True
    return sum(1 for enabled in sections if enabled)


def build_env() -> dict[str, str]:
    """Return a clean environment with Homebrew/local bins prioritized when present."""
    env = os.environ.copy()
    preferred = [
        str(Path.home() / ".local" / "bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
    ]
    current_parts = env.get("PATH", "").split(os.pathsep) if env.get("PATH") else []
    new_parts: list[str] = []
    for p in preferred + current_parts:
        if p and Path(p).is_dir() and p not in new_parts:
            new_parts.append(p)
    env["PATH"] = os.pathsep.join(new_parts)
    return env


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a command and capture stdout/stderr as text."""
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        env=env,
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


def first_line(cmd: list[str], env: dict[str, str]) -> str:
    """Run a version command and return its first non-empty output line."""
    proc = run_cmd(cmd, env=env)
    combined = (proc.stdout or proc.stderr or "").strip()
    return combined.splitlines()[0] if combined else f"exit {proc.returncode}"


def collect_tool_versions(env: dict[str, str]) -> dict[str, str]:
    """Collect versions of jq, bats, bash, grep, Python, and git."""
    grep_bin = "ggrep" if shutil.which("ggrep", path=env.get("PATH")) else "grep"
    return {
        "jq": first_line(["jq", "--version"], env),
        "bats": first_line(["bats", "--version"], env),
        "bash": first_line(["bash", "--version"], env),
        "grep": first_line([grep_bin, "--version"], env),
        "python": sys.version.splitlines()[0],
        "git": first_line(["git", "--version"], env),
    }


def parse_tap(output: str) -> dict[str, object]:
    """Parse TAP output into plan, passed/failed/skipped cases, and executed count."""
    plan_match = re.search(r"^1\.\.(\d+)\s*$", output, flags=re.MULTILINE)
    plan_count = int(plan_match.group(1)) if plan_match else None

    cases: list[dict[str, object]] = []
    for line in output.splitlines():
        m = re.match(r"^(ok|not ok)\s+(\d+)\s+(.*)$", line)
        if not m:
            continue
        status, num_str, rest = m.groups()
        skipped = bool(re.search(r"#\s*skip\b", rest, flags=re.IGNORECASE))
        name = re.sub(r"\s*#\s*skip.*$", "", rest, flags=re.IGNORECASE).strip()
        cases.append(
            {
                "number": int(num_str),
                "ok": status == "ok",
                "skipped": skipped,
                "name": name,
            }
        )

    passed = [str(c["name"]) for c in cases if c["ok"] and not c["skipped"]]
    failed = [str(c["name"]) for c in cases if not c["ok"]]
    skipped = [str(c["name"]) for c in cases if c["skipped"]]
    return {
        "has_plan": plan_count is not None,
        "plan_count": plan_count,
        "executed_count": len(cases),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
    }


def validate_tap_run(
    returncode: int,
    tap_output: str,
    expected_count: int,
    required_cases: list[str],
) -> tuple[bool, dict[str, object], list[str]]:
    """Validate a TAP run against return code, plan, counts, skips, and required cases."""
    parsed = parse_tap(tap_output)
    errors: list[str] = []

    if returncode != 0:
        errors.append(f"non-zero exit code: {returncode}")
    if not parsed["has_plan"]:
        errors.append("missing TAP test plan (1..N)")
    if parsed["executed_count"] == 0:
        errors.append("zero tests executed")
    if parsed["executed_count"] != expected_count:
        errors.append(
            f"executed count {parsed['executed_count']} != expected {expected_count}"
        )
    if parsed["failed"]:
        errors.append(f"failed cases: {parsed['failed']}")
    if parsed["skipped"]:
        errors.append(f"skipped cases: {parsed['skipped']}")

    passed_set = set(parsed["passed"])  # type: ignore[arg-type]
    missing_required = [name for name in required_cases if name not in passed_set]
    if missing_required:
        errors.append(f"missing required passing cases: {missing_required}")

    return len(errors) == 0, parsed, errors


def validate_micro_example(
    expr: str, expected_stdout: str, env: dict[str, str]
) -> tuple[bool, dict[str, object]]:
    """Run a standalone jq micro-example and compare against exact expected stdout."""
    proc = run_cmd(["jq", "-nc", expr], env=env)
    actual_stdout = proc.stdout.strip()
    ok = proc.returncode == 0 and actual_stdout == expected_stdout
    return ok, {
        "command": f"jq -nc '{expr}'",
        "expected": expected_stdout,
        "actual": actual_stdout,
        "returncode": proc.returncode,
        "passed": ok,
    }


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    exercise_rel = Path("exercises/practice/space-age")
    exercise_dir = repo_root / exercise_rel
    work_dir = repo_root / "work" / "R07-T057"
    work_dir.mkdir(parents=True, exist_ok=True)
    results_path = work_dir / "results.json"

    env = build_env()
    checks: dict[str, dict[str, object]] = {}
    executed_count = 0
    overall_ok = True

    try:
        config_path = exercise_dir / ".meta" / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        solution_rel = Path(config["files"]["solution"][0])
        test_rel = Path(config["files"]["test"][0])
        example_rel = Path(config["files"]["example"][0])

        solution_path = exercise_dir / solution_rel
        test_path = exercise_dir / test_rel
        example_path = exercise_dir / example_rel
        toml_path = exercise_dir / ".meta" / "tests.toml"
        hints_path = exercise_dir / ".docs" / "hints.md"
        validate_script = repo_root / "bin" / "validate_one_exercise"

        watched_files = {
            "stub": solution_path,
            "reference": example_path,
            "tests": test_path,
            "hint": hints_path,
        }
        hashes_before = {k: sha256_file(p) for k, p in watched_files.items()}

        # Derive expected test count from @test entries and enabled tests.toml entries.
        bats_text = test_path.read_text(encoding="utf-8")
        bats_test_count = len(re.findall(r"^@test\s+", bats_text, flags=re.MULTILINE))
        enabled_toml_count = count_enabled_toml_entries(
            toml_path.read_text(encoding="utf-8")
        )
        counts_match = bats_test_count == enabled_toml_count and bats_test_count > 0
        checks["test_count_derivation"] = {
            "input": {"bats": str(test_rel), "toml": ".meta/tests.toml"},
            "expected": {"bats_eq_toml": True, "positive": True},
            "actual": {
                "bats_test_count": bats_test_count,
                "enabled_toml_count": enabled_toml_count,
            },
            "passed": counts_match,
        }
        if not counts_match:
            overall_ok = False

        # Run bin/validate_one_exercise in an isolated temporary directory.
        required_cases = ["age on Earth", "age on Mercury", "age on Venus"]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            tmp_exercise = tmp_root / exercise_rel
            tmp_exercise.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(exercise_dir, tmp_exercise)

            tmp_bin = tmp_root / "bin"
            tmp_bin.mkdir(parents=True, exist_ok=True)
            tmp_validate = tmp_bin / "validate_one_exercise"
            shutil.copy2(validate_script, tmp_validate)
            tmp_validate.chmod(validate_script.stat().st_mode)

            # Overwrite solution with reference only inside the temporary copy.
            shutil.copy2(tmp_exercise / example_rel, tmp_exercise / solution_rel)

            proc = run_cmd(
                ["bin/validate_one_exercise", str(exercise_rel)],
                cwd=tmp_root,
                env=env,
            )

        tap_ok, parsed_tap, tap_errors = validate_tap_run(
            proc.returncode,
            proc.stdout,
            bats_test_count,
            required_cases,
        )
        executed_count = int(parsed_tap["executed_count"])  # type: ignore[arg-type]
        print(f"Executed test cases: {executed_count}")
        checks["reference_validation"] = {
            "input": "bin/validate_one_exercise exercises/practice/space-age",
            "expected": {
                "returncode": 0,
                "executed_count": bats_test_count,
                "required_passes": required_cases,
                "failed": [],
                "skipped": [],
            },
            "actual": {
                "returncode": proc.returncode,
                "executed_count": executed_count,
                "has_plan": parsed_tap["has_plan"],
                "passed": parsed_tap["passed"],
                "failed": parsed_tap["failed"],
                "skipped": parsed_tap["skipped"],
                "errors": tap_errors,
            },
            "passed": tap_ok,
        }
        if not tap_ok:
            overall_ok = False

        # Assert learner stub is still unsolved and byte-identical to the merge-base with org main.
        stub_bytes = solution_path.read_bytes()
        stub_text = stub_bytes.decode("utf-8")
        has_placeholder = "Remove this line and implement your solution" in stub_text
        fetch_proc = run_cmd(
            ["git", "fetch", "https://github.com/s-and-ai-ru-6/jq.git", "main"],
            cwd=repo_root,
            env=env,
        )
        org_main_ref = "FETCH_HEAD" if fetch_proc.returncode == 0 else "upstream/main"
        merge_base_proc = run_cmd(
            ["git", "merge-base", "HEAD", org_main_ref],
            cwd=repo_root,
            env=env,
        )
        merge_base_sha = (
            merge_base_proc.stdout.strip() if merge_base_proc.returncode == 0 else ""
        )
        if not merge_base_sha:
            identical_to_base = False
        else:
            git_show = subprocess.run(
                ["git", "show", f"{merge_base_sha}:{exercise_rel / solution_rel}"],
                cwd=str(repo_root),
                capture_output=True,
                check=False,
            )
            identical_to_base = (
                git_show.returncode == 0 and stub_bytes == git_show.stdout
            )
        stub_run = run_cmd(
            ["jq", "-r", "-f", str(solution_path)],
            env=env,
            input_text='{"planet": "Earth", "seconds": 1000000000}\n',
        )
        stub_exits_nonzero = stub_run.returncode != 0
        stub_ok = (
            bool(merge_base_sha)
            and has_placeholder
            and identical_to_base
            and stub_exits_nonzero
        )
        checks["learner_stub_unsolved"] = {
            "input": str(solution_rel),
            "expected": {
                "merge_base_found": True,
                "has_placeholder": True,
                "identical_to_merge_base": True,
                "exits_nonzero": True,
            },
            "actual": {
                "merge_base_found": bool(merge_base_sha),
                "has_placeholder": has_placeholder,
                "identical_to_merge_base": identical_to_base,
                "returncode": stub_run.returncode,
                "exits_nonzero": stub_exits_nonzero,
            },
            "passed": stub_ok,
        }
        if not stub_ok:
            overall_ok = False

        # Assert reference contains the object literal and has($planet).
        example_text = example_path.read_text(encoding="utf-8")
        has_planet_guard = "has($planet)" in example_text
        has_object_literal = bool(
            re.search(r"\{\s*\"Mercury\"\s*:", example_text, flags=re.DOTALL)
        )
        construct_ok = has_planet_guard and has_object_literal
        checks["reference_construct"] = {
            "input": str(example_rel),
            "expected": {"has_planet_guard": True, "has_object_literal": True},
            "actual": {
                "has_planet_guard": has_planet_guard,
                "has_object_literal": has_object_literal,
            },
            "passed": construct_ok,
        }
        if not construct_ok:
            overall_ok = False

        # Run both micro-examples and verify they appear in hints.md.
        ex_a_expr = '{"apple": 3, "banana": 5} | [has("banana"), .["banana"]]'
        ex_b_expr = '{"apple": 3, "banana": 5} | [has("mango"), .["mango"]]'
        ex_a_ok, ex_a_detail = validate_micro_example(ex_a_expr, "[true,5]", env)
        ex_b_ok, ex_b_detail = validate_micro_example(ex_b_expr, "[false,null]", env)
        hints_text = hints_path.read_text(encoding="utf-8")
        hints_match = (
            f"jq -nc '{ex_a_expr}'" in hints_text
            and "[true,5]" in hints_text
            and f"jq -nc '{ex_b_expr}'" in hints_text
            and "[false,null]" in hints_text
        )
        micro_ok = ex_a_ok and ex_b_ok and hints_match
        checks["micro_examples"] = {
            "input": {"example_a": ex_a_expr, "example_b": ex_b_expr},
            "expected": {
                "example_a": "[true,5]",
                "example_b": "[false,null]",
                "present_in_hints": True,
            },
            "actual": {
                "example_a": ex_a_detail,
                "example_b": ex_b_detail,
                "present_in_hints": hints_match,
            },
            "passed": micro_ok,
        }
        if not micro_ok:
            overall_ok = False

        # Negative self-tests: zero-test run, non-zero child exit, wrong expected output.
        neg_zero_ok, _, _ = validate_tap_run(0, "1..0\n", 9, required_cases)
        neg_nonzero_ok, _, _ = validate_tap_run(
            1, "1..1\nok 1 age on Earth\n", 1, ["age on Earth"]
        )
        neg_wrong_out_ok, neg_wrong_out_detail = validate_micro_example(
            ex_a_expr, "[false,5]", env
        )
        self_tests_ok = (not neg_zero_ok) and (not neg_nonzero_ok) and (not neg_wrong_out_ok)
        checks["negative_self_tests"] = {
            "input": [
                "zero_test_run",
                "nonzero_child_exit",
                "wrong_expected_output",
            ],
            "expected": {
                "zero_test_run_rejected": True,
                "nonzero_child_exit_rejected": True,
                "wrong_expected_output_rejected": True,
            },
            "actual": {
                "zero_test_run_rejected": not neg_zero_ok,
                "nonzero_child_exit_rejected": not neg_nonzero_ok,
                "wrong_expected_output_rejected": not neg_wrong_out_ok,
                "wrong_expected_actual": neg_wrong_out_detail["actual"],
            },
            "passed": self_tests_ok,
        }
        if not self_tests_ok:
            overall_ok = False

        # Verify watched files were not modified during the run.
        hashes_after = {k: sha256_file(p) for k, p in watched_files.items()}
        hashes_unchanged = hashes_before == hashes_after
        checks["file_integrity"] = {
            "input": list(watched_files.keys()),
            "expected": hashes_before,
            "actual": hashes_after,
            "passed": hashes_unchanged,
        }
        if not hashes_unchanged:
            overall_ok = False

    except Exception as exc:  # noqa: BLE001
        overall_ok = False
        checks["unexpected_error"] = {
            "input": "check.py",
            "expected": "no exception",
            "actual": f"{type(exc).__name__}: {exc}",
            "passed": False,
        }

    report = {
        "task": "R07-T057",
        "exercise": "exercises/practice/space-age",
        "overall_passed": overall_ok,
        "executed_case_count": executed_count,
        "tool_versions": collect_tool_versions(env),
        "checks": checks,
    }
    results_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
