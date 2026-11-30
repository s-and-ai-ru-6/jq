#!/usr/bin/env python3
"""Shared isolated runner for the R07 course checks."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable


def repository_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / "config.json").is_file() and (candidate / "bin/validate_one_exercise").is_file():
            return candidate
    raise RuntimeError(f"Could not locate repository root from {start}")


def exercise_config(repo: Path, slug: str) -> tuple[Path, dict]:
    exercise = repo / "exercises" / "practice" / slug
    config_path = exercise / ".meta" / "config.json"
    if not config_path.is_file():
        raise FileNotFoundError(config_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    for key in ("solution", "test", "example"):
        if not config.get("files", {}).get(key):
            raise ValueError(f"{config_path}: files.{key}[0] is required")
    return exercise, config


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tool_version(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
    except OSError as error:
        return f"unavailable ({error})"
    return result.stdout.strip() if result.returncode == 0 else f"unavailable (exit {result.returncode})"


def learner_hashes(exercise: Path, config: dict) -> dict[str, str]:
    result = {}
    for relative in config["files"]["solution"]:
        path = exercise / relative
        result[relative] = sha256(path) if path.is_file() else "MISSING"
    return result


def _make_scratch(repo: Path, slug: str, destination: Path) -> tuple[Path, dict]:
    exercise, config = exercise_config(repo, slug)
    scratch_exercise = destination / "exercises" / "practice" / slug
    scratch_exercise.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(exercise, scratch_exercise)
    (destination / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / "bin/validate_one_exercise", destination / "bin/validate_one_exercise")
    shutil.copy2(repo / "config.json", destination / "config.json")
    reference = scratch_exercise / config["files"]["example"][0]
    for relative in config["files"]["solution"]:
        shutil.copy2(reference, scratch_exercise / relative)
    return scratch_exercise, config


def run_validator(
    repo: Path,
    slug: str,
    *,
    expected_success: bool = True,
    mutate_example: Callable[[str], str] | None = None,
    empty_tests: bool = False,
) -> dict:
    exercise, config = exercise_config(repo, slug)
    before = learner_hashes(exercise, config)
    temp_name = ""
    try:
        with tempfile.TemporaryDirectory(prefix=f"r07-{slug}-") as temp_name:
            scratch_repo = Path(temp_name)
            scratch_exercise, scratch_config = _make_scratch(repo, slug, scratch_repo)
            example = scratch_exercise / scratch_config["files"]["example"][0]
            tests = scratch_exercise / scratch_config["files"]["test"][0]
            if mutate_example is not None:
                original = example.read_text(encoding="utf-8")
                changed = mutate_example(original)
                if changed == original:
                    raise AssertionError("Requested mutation did not change the example file")
                example.write_text(changed, encoding="utf-8")
            if empty_tests:
                tests.write_text(
                    '# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n',
                    encoding="utf-8",
                )

            command = [
                "bash",
                "bin/validate_one_exercise",
                f"exercises/practice/{slug}",
            ]
            env = os.environ.copy()
            env["BATS_RUN_SKIPPED"] = "true"
            completed = subprocess.run(
                command,
                cwd=scratch_repo,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            output = completed.stdout
            plans = re.findall(r"(?m)^1\.\.(\d+)\s*$", output)
            if not plans:
                raise AssertionError(
                    f"Validator did not report a Bats TAP plan; exit={completed.returncode}\n{output}"
                )
            test_count = int(plans[-1])
            if test_count == 0:
                raise AssertionError("Validator ran zero tests; empty test suites are not valid")
            success = completed.returncode == 0
            if success != expected_success:
                raise AssertionError(
                    f"Validator success={success}, expected={expected_success}; "
                    f"exit={completed.returncode}\n{output}"
                )
            result = {
                "command": " ".join(command),
                "exit_code": completed.returncode,
                "test_count": test_count,
                "output": output,
                "expected_success": expected_success,
                "success": success,
            }
    finally:
        after = learner_hashes(exercise, config)
        if before != after:
            raise AssertionError("Learner solution hashes changed during isolated validation")

    result["scratch_cleaned"] = bool(temp_name) and not Path(temp_name).exists()
    result["learner_hashes_unchanged"] = True
    return result


def write_evidence(task_dir: Path, report: dict) -> None:
    evidence = task_dir / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        f"Task: {report.get('task', 'R07')}",
        f"Result: {report.get('result', 'completed')}",
    ]
    for check in report.get("checks", []):
        lines.extend(
            [
                "",
                f"Check: {check.get('name', 'validator')}",
                f"Exit code: {check.get('exit_code', 'not run')}",
                f"Test count: {check.get('test_count', 'not available')}",
                f"Expected success: {check.get('expected_success', 'not specified')}",
                f"Scratch cleaned: {check.get('scratch_cleaned', 'not applicable')}",
            ]
        )
        if check.get("note"):
            lines.append(f"Note: {check['note']}")
        if check.get("output"):
            lines.extend(["", "Captured output:", check["output"].rstrip()])
    (evidence / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
