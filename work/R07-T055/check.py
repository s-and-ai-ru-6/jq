#!/usr/bin/env python3
"""Verification and cost-analysis check for exercises/practice/rna-transcription (R07-T055)."""

from __future__ import annotations

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_REL = Path("exercises/practice/rna-transcription")
WORK_DIR = REPO_ROOT / "work" / "R07-T055"

NAMED_CASES = [
    "Empty RNA sequence",
    "RNA complement of cytosine is guanine",
    "RNA complement of guanine is cytosine",
]

DNA_TO_RNA = str.maketrans({"G": "C", "C": "G", "A": "U", "T": "A"})
REPETITIONS = 7
BENCHMARK_SIZES = [1000, 10000, 50000]


def build_env() -> dict[str, str]:
    """Return a controlled environment with Homebrew tools prioritized when present."""
    env = os.environ.copy()
    homebrew_bin = "/opt/homebrew/bin"
    current_path = env.get("PATH", "")
    parts = [p for p in current_path.split(os.pathsep) if p]
    if os.path.isdir(homebrew_bin):
        parts = [p for p in parts if p != homebrew_bin]
        env["PATH"] = os.pathsep.join([homebrew_bin, *parts])
    return env


def get_tool_versions(env: dict[str, str]) -> dict[str, str]:
    """Collect exact versions of tools used by the check."""
    commands = {
        "jq": ["jq", "--version"],
        "bats": ["bats", "--version"],
        "bash": ["bash", "--version"],
        "python3": [sys.executable, "--version"],
        "git_head": ["git", "rev-parse", "HEAD"],
    }
    versions: dict[str, str] = {}
    for name, cmd in commands.items():
        proc = subprocess.run(
            cmd,
            cwd=REPO_ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Failed to query {name} version: {proc.stderr.strip()}")
        first_line = (proc.stdout or proc.stderr).strip().splitlines()[0]
        versions[name] = first_line
    return versions


def make_dna(length: int) -> str:
    """Generate a valid DNA strand of exact nucleotide length using ACGT."""
    if length < 0:
        raise ValueError(f"Length must be non-negative, got {length}")
    if length == 0:
        return ""
    pattern = "ACGT"
    return (pattern * ((length // len(pattern)) + 1))[:length]


def expected_rna(dna: str) -> str:
    """Reference specification for DNA -> RNA transcription."""
    if not set(dna) <= {"A", "C", "G", "T"}:
        raise ValueError("Invalid DNA nucleotide in input")
    return dna.translate(DNA_TO_RNA)


def parse_tap(stdout: str) -> tuple[int, list[dict[str, object]]]:
    """Parse TAP output from bats and return (planned_count, executed_cases)."""
    planned_count = 0
    cases: list[dict[str, object]] = []
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        plan_match = re.fullmatch(r"1\.\.(\d+)", line)
        if plan_match:
            planned_count = int(plan_match.group(1))
            continue
        case_match = re.fullmatch(r"(ok|not ok)\s+(\d+)\s+(.+)", line)
        if case_match:
            status, index_str, name = case_match.groups()
            cases.append(
                {
                    "index": int(index_str),
                    "status": status,
                    "passed": status == "ok",
                    "name": name,
                }
            )
    return planned_count, cases


def verify_learner_stub_unsolved(
    exercise_dir: Path,
    solution_rel: str,
    test_rel: str,
    env: dict[str, str],
) -> dict[str, object]:
    """Verify the working-tree learner stub is still unsolved without modifying it."""
    stub_path = exercise_dir / solution_rel
    stub_text = stub_path.read_text(encoding="utf-8")
    if "halt_error" not in stub_text:
        raise AssertionError(f"Learner stub {stub_path} no longer appears unsolved")

    with tempfile.TemporaryDirectory(prefix="r07_t055_stub_") as tmp:
        tmp_ex = Path(tmp) / "exercise"
        shutil.copytree(exercise_dir, tmp_ex)
        stub_env = dict(env)
        stub_env["BATS_RUN_SKIPPED"] = "true"
        proc = subprocess.run(
            ["bats", test_rel],
            cwd=tmp_ex,
            env=stub_env,
            text=True,
            capture_output=True,
            check=False,
        )
        planned, cases = parse_tap(proc.stdout)
        if proc.returncode == 0:
            raise AssertionError("Learner stub unexpectedly passed the test suite")
        if planned == 0 or len(cases) == 0:
            raise AssertionError("Learner stub test run executed zero cases")
        return {
            "stub_path": str(stub_path.relative_to(REPO_ROOT)),
            "unsolved_confirmed": True,
            "returncode": proc.returncode,
            "planned_cases": planned,
            "executed_cases": len(cases),
            "passed_cases": sum(1 for c in cases if c["passed"]),
        }


def run_reference_validation(
    config: dict[str, object],
    env: dict[str, str],
) -> dict[str, object]:
    """Copy exercise (including dotfiles) into temp repo, substitute reference, and run validate_one_exercise."""
    files_cfg = config["files"]
    assert isinstance(files_cfg, dict)
    solution_rel = files_cfg["solution"][0]
    test_rel = files_cfg["test"][0]
    example_rel = files_cfg["example"][0]

    src_exercise = REPO_ROOT / EXERCISE_REL
    src_validator = REPO_ROOT / "bin" / "validate_one_exercise"

    with tempfile.TemporaryDirectory(prefix="r07_t055_val_") as tmp:
        tmp_repo = Path(tmp)
        tmp_bin = tmp_repo / "bin"
        tmp_bin.mkdir(parents=True, exist_ok=True)
        tmp_validator = tmp_bin / "validate_one_exercise"
        shutil.copy2(src_validator, tmp_validator)

        tmp_exercise = tmp_repo / EXERCISE_REL
        shutil.copytree(src_exercise, tmp_exercise)

        # Substitute reference implementation ONLY inside the temporary copy.
        shutil.copy2(tmp_exercise / example_rel, tmp_exercise / solution_rel)

        proc = subprocess.run(
            [str(tmp_validator), str(EXERCISE_REL)],
            cwd=tmp_repo,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"bin/validate_one_exercise failed with exit code {proc.returncode}:\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )

        planned, cases = parse_tap(proc.stdout)
        if planned == 0 or len(cases) == 0:
            raise AssertionError("Zero-test run detected in bin/validate_one_exercise output")
        if planned != len(cases):
            raise AssertionError(
                f"TAP plan mismatch: planned {planned} cases, executed {len(cases)}"
            )

        failed = [c for c in cases if not c["passed"]]
        if failed:
            raise AssertionError(f"Reference validation had failing cases: {failed}")

        case_names = {c["name"] for c in cases}
        missing_named = [name for name in NAMED_CASES if name not in case_names]
        if missing_named:
            raise AssertionError(f"Missing expected named cases: {missing_named}")

        return {
            "command": f"bin/validate_one_exercise {EXERCISE_REL}",
            "returncode": proc.returncode,
            "planned_cases": planned,
            "executed_cases": len(cases),
            "cases": cases,
            "named_cases_verified": NAMED_CASES,
        }


def run_benchmarks(
    example_path: Path,
    solution_rel: str,
    env: dict[str, str],
) -> dict[str, object]:
    """Assert correctness before timing, then benchmark n=0 baseline and three domain sizes."""
    filter_expr = f'include "./{Path(solution_rel).stem}"; .dna | toRna'

    with tempfile.TemporaryDirectory(prefix="r07_t055_bench_") as tmp:
        tmp_dir = Path(tmp)
        shutil.copy2(example_path, tmp_dir / solution_rel)

        all_sizes = [0, *BENCHMARK_SIZES]
        measurements: list[dict[str, object]] = []

        for size in all_sizes:
            dna = make_dna(size)
            exp = expected_rna(dna)
            payload = json.dumps({"dna": dna})

            # Correctness assertion BEFORE timing.
            check_proc = subprocess.run(
                ["jq", "-r", filter_expr],
                cwd=tmp_dir,
                env=env,
                input=payload,
                text=True,
                capture_output=True,
                check=False,
            )
            if check_proc.returncode != 0:
                raise AssertionError(
                    f"jq failed for n={size} with code {check_proc.returncode}: {check_proc.stderr}"
                )
            actual = check_proc.stdout.rstrip("\n")
            if actual != exp:
                raise AssertionError(
                    f"Output mismatch for n={size}: expected len={len(exp)}, got len={len(actual)}"
                )

            samples_ms: list[float] = []
            for _ in range(REPETITIONS):
                t0 = time.perf_counter()
                proc = subprocess.run(
                    ["jq", "-r", filter_expr],
                    cwd=tmp_dir,
                    env=env,
                    input=payload,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                t1 = time.perf_counter()
                if proc.returncode != 0:
                    raise AssertionError(
                        f"jq benchmark run failed for n={size} with code {proc.returncode}"
                    )
                if proc.stdout.rstrip("\n") != exp:
                    raise AssertionError(f"jq benchmark output mismatch for n={size}")
                samples_ms.append(round((t1 - t0) * 1000.0, 3))

            median_ms = round(statistics.median(samples_ms), 3)
            measurements.append(
                {
                    "input_size_nucleotides": size,
                    "role": "startup_and_compile_baseline" if size == 0 else "measured_domain_size",
                    "repetitions": REPETITIONS,
                    "input_preview": dna[:16] + ("..." if len(dna) > 16 else ""),
                    "expected_preview": exp[:16] + ("..." if len(exp) > 16 else ""),
                    "actual_matches_expected": True,
                    "samples_ms": samples_ms,
                    "median_ms": median_ms,
                    "min_ms": min(samples_ms),
                    "max_ms": max(samples_ms),
                }
            )

        baseline_ms = measurements[0]["median_ms"]
        assert isinstance(baseline_ms, float)
        for item in measurements:
            med = item["median_ms"]
            assert isinstance(med, float)
            item["net_above_baseline_ms"] = round(max(0.0, med - baseline_ms), 3)

        return {
            "filter": filter_expr,
            "repetitions_per_size": REPETITIONS,
            "baseline_size": 0,
            "measured_sizes": BENCHMARK_SIZES,
            "measurements": measurements,
        }


def write_outputs(results: dict[str, object]) -> None:
    """Write results.json and report.md in work/R07-T055/."""
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    results_path = WORK_DIR / "results.json"
    results_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    val = results["reference_validation"]
    stub = results["learner_stub_check"]
    bench = results["benchmark"]
    versions = results["tool_versions"]
    assert isinstance(val, dict)
    assert isinstance(stub, dict)
    assert isinstance(bench, dict)
    assert isinstance(versions, dict)

    rows = []
    for m in bench["measurements"]:
        rows.append(
            f"| {m['input_size_nucleotides']} | {m['role']} | {m['repetitions']} | "
            f"{m['median_ms']:.3f} | {m['net_above_baseline_ms']:.3f} | "
            f"{m['min_ms']:.3f}–{m['max_ms']:.3f} | `{m['actual_matches_expected']}` |"
        )

    case_rows = []
    for c in val["cases"]:
        case_rows.append(f"| {c['index']} | {c['name']} | `{c['status']}` |")

    report = f"""# R07-T055: Cost Analysis of `rna-transcription` Reference Implementation

## Reference Implementation

`exercises/practice/rna-transcription/.meta/example.jq`:

```jq
def toRna:  split("") |
            map({{"G":"C", "C":"G", "A":"U", "T":"A"}}[.]) |
            join("");
```

## Validation Summary

- Command (executed in isolated temporary copy): `{val['command']}`
- Child exit code: `{val['returncode']}`
- Executed cases: `{val['executed_cases']}` / `{val['planned_cases']}` planned
- Named cases verified: {', '.join(f'`{name}`' for name in val['named_cases_verified'])}
- Learner stub (`{stub['stub_path']}`): unsolved confirmed (`returncode={stub['returncode']}`, `{stub['passed_cases']}/{stub['executed_cases']}` passed)

| # | Test Case | Status |
|---|---|---|
{chr(10).join(case_rows)}

## Cost Model & Measurement

Input size $n$ is the number of DNA nucleotide symbols (`A`, `C`, `G`, `T`) in `.dna`.

Each `jq` subprocess invocation incurs two distinct cost components:

1. **Process startup & filter compilation ($O(1)$ per invocation)**: OS process spawn, `jq` runtime initialization, parsing/compiling `include "./rna-transcription"; .dna | toRna`, and parsing an empty JSON wrapper. Measured at $n = 0$ (`{{"dna": ""}}`), this fixed floor has a median of **{bench['measurements'][0]['median_ms']:.3f} ms**.
2. **Algorithm work + JSON string I/O ($\Theta(n)$ work in `toRna`)**:
   - `split("")`: splits the $n$-character DNA string into an array of $n$ single-character strings ($\Theta(n)$ time and $\Theta(n)$ intermediate array space).
   - `map({{"G":"C", "C":"G", "A":"U", "T":"A"}}[.])`: iterates over all $n$ symbols, performing an $O(1)$ 4-key object lookup per symbol ($\Theta(n)$ time and $\Theta(n)$ output array space).
   - `join("")`: concatenates the $n$ mapped RNA characters into the output string ($\Theta(n)$ time and $\Theta(n)$ output string space).

All measured inputs were constructed from valid DNA nucleotides (`ACGT` cycle) and verified for exact output equality against the specification before timing. Each size was run for {bench['repetitions_per_size']} repetitions in a constant environment.

| Input Size ($n$ symbols) | Role | Repetitions | Median Wall Time (ms) | Net Above $n=0$ Baseline (ms) | Min–Max (ms) | Correctness |
|---|---|---:|---:|---:|---:|---|
{chr(10).join(rows)}

## Tool Versions

- `jq`: `{versions['jq']}`
- `bats`: `{versions['bats']}`
- `bash`: `{versions['bash']}`
- `python3`: `{versions['python3']}`
- `git HEAD`: `{versions['git_head']}`
"""
    (WORK_DIR / "report.md").write_text(report, encoding="utf-8")


def main() -> int:
    env = build_env()
    config_path = REPO_ROOT / EXERCISE_REL / ".meta" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))

    files_cfg = config["files"]
    solution_rel = files_cfg["solution"][0]
    test_rel = files_cfg["test"][0]
    example_rel = files_cfg["example"][0]

    exercise_dir = REPO_ROOT / EXERCISE_REL
    tool_versions = get_tool_versions(env)
    stub_check = verify_learner_stub_unsolved(exercise_dir, solution_rel, test_rel, env)
    ref_validation = run_reference_validation(config, env)
    benchmark = run_benchmarks(exercise_dir / example_rel, solution_rel, env)

    results = {
        "task": "R07-T055",
        "exercise": str(EXERCISE_REL),
        "config_resolved": {
            "solution": solution_rel,
            "test": test_rel,
            "example": example_rel,
        },
        "tool_versions": tool_versions,
        "learner_stub_check": stub_check,
        "reference_validation": ref_validation,
        "benchmark": benchmark,
    }
    write_outputs(results)

    print(
        f"R07-T055 check passed: {ref_validation['executed_cases']} executed cases, "
        f"learner stub unsolved ({stub_check['passed_cases']}/{stub_check['executed_cases']}), "
        f"medians (ms): "
        + ", ".join(
            f"n={m['input_size_nucleotides']}:{m['median_ms']:.3f}"
            for m in benchmark["measurements"]
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"R07-T055 check FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
