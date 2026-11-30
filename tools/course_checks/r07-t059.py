#!/usr/bin/env python3
"""Isolated test runner for exercises/practice/flower-field."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXERCISE_REL = Path("exercises/practice/flower-field")
REQUIRED_ROLES = ("solution", "test", "example")
OPTIONAL_ROLES = ("editor", "invalidator", "exemplar")


class RunnerError(RuntimeError):
    """Raised when configuration, isolation, or execution checks fail."""


class InterruptedRun(RuntimeError):
    """Raised when SIGINT or SIGTERM interrupts the runner."""

    def __init__(self, signum: int) -> None:
        super().__init__(f"Interrupted by signal {signum}")
        self.signum = signum


def hash_directory(directory: Path) -> dict[str, str]:
    """Return a sorted map of relative POSIX paths -> SHA-256 hex digests."""
    if not directory.is_dir():
        raise RunnerError(f"Exercise directory does not exist: {directory}")
    hashes: dict[str, str] = {}
    for item in sorted(directory.rglob("*")):
        if item.is_file() or item.is_symlink():
            rel = item.relative_to(directory).as_posix()
            digest = hashlib.sha256(item.read_bytes()).hexdigest()
            hashes[rel] = digest
    return hashes


def _validate_rel_path(exercise_root: Path, role: str, raw_path: object) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise RunnerError(f"{role}: invalid path entry {raw_path!r}")
    if os.path.isabs(raw_path) or Path(raw_path).is_absolute():
        raise RunnerError(f"{role}: absolute path not allowed: {raw_path!r}")
    rel = Path(raw_path)
    if ".." in rel.parts:
        raise RunnerError(f"{role}: parent traversal ('..') not allowed: {raw_path!r}")
    current = exercise_root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise RunnerError(f"{role}: symlink not allowed: {raw_path!r}")
    resolved = current.resolve(strict=False)
    if not resolved.is_relative_to(exercise_root):
        raise RunnerError(f"{role}: path escapes exercise directory: {raw_path!r}")
    if not resolved.is_file():
        raise RunnerError(f"{role}: declared file missing: {raw_path!r}")
    return rel


def load_exercise_paths(exercise_dir: Path) -> dict[str, list[Path]]:
    """Read and validate declared file paths from .meta/config.json."""
    exercise_root = exercise_dir.resolve(strict=True)
    config_path = exercise_root / ".meta" / "config.json"
    if not config_path.is_file():
        raise RunnerError(f"Missing config file: {config_path}")

    config = json.loads(config_path.read_text(encoding="utf-8"))
    files = config.get("files")
    if not isinstance(files, dict):
        raise RunnerError(f"Missing or invalid 'files' object in {config_path}")

    paths: dict[str, list[Path]] = {}
    for role in REQUIRED_ROLES:
        entries = files.get(role)
        if not isinstance(entries, list) or not entries:
            raise RunnerError(f"files.{role} must be a non-empty list in {config_path}")
        paths[role] = [_validate_rel_path(exercise_root, f"files.{role}", p) for p in entries]

    for role in OPTIONAL_ROLES:
        if role in files:
            entries = files[role]
            if not isinstance(entries, list):
                raise RunnerError(f"files.{role} must be a list in {config_path}")
            paths[role] = [_validate_rel_path(exercise_root, f"files.{role}", p) for p in entries]

    return paths


def parse_tap_counts(output: str) -> dict[str, object]:
    """Parse Bats TAP output into executed, passed, failed, and skipped counts."""
    plan_count: int | None = None
    passed_names: list[str] = []
    failed_names: list[str] = []
    skipped_names: list[str] = []

    for line in output.splitlines():
        plan_match = re.match(r"^1\.\.(\d+)\s*$", line)
        if plan_match:
            plan_count = int(plan_match.group(1))
            continue

        ok_match = re.match(r"^ok\s+\d+\s+(.+?)(?:\s+#\s+skip.*)?$", line)
        if ok_match:
            if "# skip" in line.lower():
                skipped_names.append(ok_match.group(1).strip())
            else:
                passed_names.append(ok_match.group(1).strip())
            continue

        not_ok_match = re.match(r"^not ok\s+\d+\s+(.+)$", line)
        if not_ok_match:
            failed_names.append(not_ok_match.group(1).strip())

    executed = len(passed_names) + len(failed_names)
    return {
        "plan": plan_count,
        "executed": executed,
        "passed": len(passed_names),
        "failed": len(failed_names),
        "skipped": len(skipped_names),
        "passed_names": passed_names,
        "failed_names": failed_names,
        "skipped_names": skipped_names,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run flower-field tests in an isolated temporary directory."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=DEFAULT_REPO_ROOT,
        help="Repository root containing bin/validate_one_exercise",
    )
    parser.add_argument(
        "--exercise",
        type=Path,
        default=DEFAULT_EXERCISE_REL,
        help="Exercise path relative to repo root (default: exercises/practice/flower-field)",
    )
    parser.add_argument(
        "--reference",
        type=Path,
        default=None,
        help="Optional alternative jq reference file (applied only in temporary copy)",
    )
    parser.add_argument(
        "--empty-tests",
        action="store_true",
        help="Replace tests in temporary copy with an empty Bats suite (for zero-test verification)",
    )
    parser.add_argument(
        "--validate-script",
        type=Path,
        default=None,
        help="Optional override for bin/validate_one_exercise (copied into temporary root)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON summary to stdout",
    )
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    exercise_rel = args.exercise
    exercise_dir = (repo_root / exercise_rel).resolve()
    validate_src = (
        args.validate_script.resolve()
        if args.validate_script is not None
        else (repo_root / "bin" / "validate_one_exercise").resolve()
    )

    if not validate_src.is_file():
        print(f"ERROR: Missing validation script: {validate_src}", file=sys.stderr)
        return 1

    try:
        declared = load_exercise_paths(exercise_dir)
    except RunnerError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    stub_rel = declared["solution"][0]
    test_rel = declared["test"][0]
    example_rel = declared["example"][0]

    before_hashes = hash_directory(exercise_dir)
    tmp_root = Path(tempfile.mkdtemp(prefix="r07-t059-runner-"))
    proc: subprocess.Popen[str] | None = None
    interrupted_signum: int | None = None
    hash_error: str | None = None

    def _signal_handler(signum: int, _frame: object) -> None:
        raise InterruptedRun(signum)

    prev_sigint = signal.getsignal(signal.SIGINT)
    prev_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    stdout_text = ""
    stderr_text = ""
    child_rc: int | None = None

    try:
        tmp_exercise = tmp_root / exercise_rel
        tmp_exercise.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(exercise_dir, tmp_exercise, symlinks=False)

        tmp_bin = tmp_root / "bin"
        tmp_bin.mkdir(parents=True, exist_ok=True)
        tmp_validate = tmp_bin / "validate_one_exercise"
        shutil.copy2(validate_src, tmp_validate)
        tmp_validate.chmod(0o755)

        if args.reference is not None:
            ref_source = args.reference.resolve()
            if not ref_source.is_file():
                raise RunnerError(f"Reference file does not exist: {ref_source}")
            shutil.copyfile(ref_source, tmp_exercise / stub_rel)
            shutil.copyfile(ref_source, tmp_exercise / example_rel)
        else:
            shutil.copyfile(tmp_exercise / example_rel, tmp_exercise / stub_rel)

        if args.empty_tests:
            empty_bats = (
                "#!/usr/bin/env bats\n"
                "load bats-extra\n"
                "load bats-jq\n"
                '# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n'
            )
            (tmp_exercise / test_rel).write_text(empty_bats, encoding="utf-8")

        proc = subprocess.Popen(
            ["bin/validate_one_exercise", exercise_rel.as_posix()],
            cwd=tmp_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        stdout_text, stderr_text = proc.communicate()
        child_rc = proc.returncode

    except InterruptedRun as exc:
        interrupted_signum = exc.signum
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                stdout_text, stderr_text = proc.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                stdout_text, stderr_text = proc.communicate()
        print(f"ERROR: Runner interrupted by signal {exc.signum}", file=sys.stderr)

    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    finally:
        signal.signal(signal.SIGINT, prev_sigint)
        signal.signal(signal.SIGTERM, prev_sigterm)
        shutil.rmtree(tmp_root, ignore_errors=True)
        try:
            after_hashes = hash_directory(exercise_dir)
            if after_hashes != before_hashes:
                hash_error = "Original exercise directory changed during run!"
        except Exception as exc:
            hash_error = f"Failed to verify exercise hashes: {exc}"

    if hash_error:
        print(f"ERROR: {hash_error}", file=sys.stderr)
        return 1

    if interrupted_signum is not None:
        return 128 + interrupted_signum

    if stdout_text and not args.json:
        print(stdout_text, end="" if stdout_text.endswith("\n") else "\n")
    if stderr_text:
        print(stderr_text, end="" if stderr_text.endswith("\n") else "\n", file=sys.stderr)

    counts = parse_tap_counts(stdout_text)
    plan = counts["plan"]
    executed = counts["executed"]
    passed = counts["passed"]
    failed = counts["failed"]
    skipped = counts["skipped"]

    exit_code = 0
    failure_reasons: list[str] = []

    if child_rc != 0:
        failure_reasons.append(f"child exited with code {child_rc}")
        exit_code = child_rc if child_rc else 1

    if "Found no tests" in stderr_text:
        failure_reasons.append("zero-test run (bats reported no tests)")
        exit_code = exit_code or 1
    elif plan is None:
        failure_reasons.append("unreadable or missing TAP plan header (1..N)")
        exit_code = exit_code or 1
    elif executed == 0 or plan == 0:
        failure_reasons.append(f"zero-test run (plan={plan}, executed={executed})")
        exit_code = exit_code or 1

    if failed:
        failure_reasons.append(f"{failed} test(s) failed")
        exit_code = exit_code or 1

    if skipped:
        failure_reasons.append(f"{skipped} test(s) skipped")
        exit_code = exit_code or 1

    summary = {
        "exercise": exercise_rel.as_posix(),
        "child_exit_code": child_rc,
        "plan": plan,
        "executed": executed,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "passed_names": counts["passed_names"],
        "failed_names": counts["failed_names"],
        "skipped_names": counts["skipped_names"],
        "hashes_unchanged": True,
        "exit_code": exit_code,
        "failure_reasons": failure_reasons,
    }

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"COUNTS: executed={executed} passed={passed} failed={failed} skipped={skipped} child_exit={child_rc}"
        )

    for reason in failure_reasons:
        print(f"ERROR: {reason}", file=sys.stderr)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
