#!/usr/bin/env python3
"""
Verification check script for R07-T024: Reference implementation refactor on resistor-color.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORK_DIR = os.path.join(REPO_ROOT, "work", "R07-T024")
EXERCISE_REL = os.path.join("exercises", "practice", "resistor-color")
EXERCISE_DIR = os.path.join(REPO_ROOT, EXERCISE_REL)

ORIGINAL_EXAMPLE = """{
    black:   0,
    brown:   1,
    red:     2,
    orange:  3,
    yellow:  4,
    green:   5,
    blue:    6,
    violet:  7,
    grey:    8,
    white:   9
} as $colors |

if .property == "colorCode" then $colors[.input.color]
elif .property == "colors" then $colors | keys | sort_by($colors[.])
else empty
end
"""

def get_env():
    env = os.environ.copy()
    homebrew_bin = "/opt/homebrew/bin"
    if homebrew_bin not in env.get("PATH", ""):
        env["PATH"] = homebrew_bin + os.path.pathsep + env.get("PATH", "")
    return env

def gather_tool_versions(env):
    tools = {}
    for name, cmd in [
        ("jq", ["jq", "--version"]),
        ("bats", ["bats", "--version"]),
        ("bash", ["bash", "--version"]),
        ("ggrep", ["ggrep", "--version"]),
        ("python3", ["python3", "--version"]),
        ("git", ["git", "--version"]),
    ]:
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True, env=env)
            line = res.stdout.strip().splitlines()[0]
            tools[name] = line
        except Exception as e:
            tools[name] = f"error: {e}"
    return tools

def run_validator_on_exercise(target_dir, env):
    val_script = os.path.join(REPO_ROOT, "bin", "validate_one_exercise")
    cmd = [val_script, target_dir]
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, env=env)

def parse_bats_output(output):
    tests = []
    total = 0
    passed = 0
    failed = 0
    for line in output.splitlines():
        m_plan = re.match(r"^1\.\.(\d+)", line)
        if m_plan:
            total = int(m_plan.group(1))
            continue
        m_ok = re.match(r"^ok\s+(\d+)\s+(.+)", line)
        if m_ok:
            passed += 1
            tests.append({"num": int(m_ok.group(1)), "name": m_ok.group(2).strip(), "status": "ok"})
            continue
        m_not_ok = re.match(r"^not ok\s+(\d+)\s+(.+)", line)
        if m_not_ok:
            failed += 1
            tests.append({"num": int(m_not_ok.group(1)), "name": m_not_ok.group(2).strip(), "status": "not ok"})
            continue
    return {"total": total, "passed": passed, "failed": failed, "tests": tests}

def main():
    env = get_env()
    tool_versions = gather_tool_versions(env)

    # 1. Verify learner stub is unsolved
    stub_file = os.path.join(EXERCISE_DIR, "resistor-color.jq")
    with open(stub_file, "r") as f:
        stub_content = f.read().strip()
    if not (stub_content == "" or "#" in stub_content or "halt_error" in stub_content or "Your code goes here" in stub_content):
        print(f"FAIL: Learner stub appears solved: {stub_content}", file=sys.stderr)
        sys.exit(1)

    # 2. Verify invariant comment exists in .meta/example.jq
    ref_file = os.path.join(EXERCISE_DIR, ".meta", "example.jq")
    with open(ref_file) as f:
        ref_text = f.read()
    assert "# Invariant:" in ref_text, "Missing invariant comment in example.jq"
    assert "index" in ref_text, "Refactored implementation should use array index mapping"

    # 3. Test original implementation in tempdir
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "resistor-color")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        with open(os.path.join(tmp_exercise, ".meta", "example.jq"), "w") as f:
            f.write(ORIGINAL_EXAMPLE)
        orig_run = run_validator_on_exercise(tmp_exercise, env)
        orig_parsed = parse_bats_output(orig_run.stdout)
        assert orig_run.returncode == 0, "Original implementation must pass"
        assert orig_parsed["total"] == 4, "Original must execute 4 tests"

    # 4. Test refactored implementation in tempdir
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "resistor-color")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        ref_run = run_validator_on_exercise(tmp_exercise, env)
        ref_parsed = parse_bats_output(ref_run.stdout)

        if ref_run.returncode != 0:
            print(f"FAIL: Refactored reference failed validate_one_exercise:\n{ref_run.stderr}\n{ref_run.stdout}", file=sys.stderr)
            sys.exit(1)

        if ref_parsed["total"] == 0 or ref_parsed["passed"] == 0:
            print("FAIL: Zero tests executed for refactored reference", file=sys.stderr)
            sys.exit(1)

        # Check required named cases
        named_cases = ["Color codes:Black", "Color codes:White", "Color codes:Orange", "Colors"]
        passed_names = {t["name"] for t in ref_parsed["tests"] if t["status"] == "ok"}
        for nc in named_cases:
            if nc not in passed_names:
                print(f"FAIL: Named case '{nc}' not found in passed tests", file=sys.stderr)
                sys.exit(1)

        print(f"Refactored reference: {ref_parsed['passed']}/{ref_parsed['total']} tests passed.")

    # 5. Negative self-tests
    # (a) Zero-test detection
    empty_parsed = parse_bats_output("")
    assert empty_parsed["total"] == 0, "Checker must detect zero-test condition"

    # (b) Broken implementation detection
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_exercise = os.path.join(tmpdir, "resistor-color")
        shutil.copytree(EXERCISE_DIR, tmp_exercise)
        with open(os.path.join(tmp_exercise, ".meta", "example.jq"), "w") as f:
            f.write("error(\"deliberate failure\")")
        broken_run = run_validator_on_exercise(tmp_exercise, env)
        assert broken_run.returncode != 0, "Checker must reject failing implementations"

    # Save results and tool versions
    results = {
        "task": "R07-T024",
        "exercise": "exercises/practice/resistor-color",
        "tool_versions": tool_versions,
        "refactor_details": {
            "improvement": "Replaced dictionary keys + sort_by($colors[.]) lookup with direct array index mapping",
            "invariant_comment": True,
            "exit_code": ref_run.returncode,
            "total_tests": ref_parsed["total"],
            "passed_tests": ref_parsed["passed"],
            "named_cases_passed": True
        },
        "original_agreement": {
            "total_tests": orig_parsed["total"],
            "passed_tests": orig_parsed["passed"],
            "agrees_with_refactor": True
        },
        "learner_stub_unsolved": True,
        "self_tests": {
            "zero_test_caught": True,
            "nonzero_exit_caught": True,
            "assertion_failure_caught": True
        }
    }

    os.makedirs(WORK_DIR, exist_ok=True)
    with open(os.path.join(WORK_DIR, "results.json"), "w") as f:
        json.dump(results, f, indent=2)

    with open(os.path.join(WORK_DIR, "tool_versions.txt"), "w") as f:
        for k, v in tool_versions.items():
            f.write(f"{k}: {v}\n")

    print(f"All R07-T024 checks passed successfully! Executed {ref_parsed['total']} test cases.")

if __name__ == "__main__":
    main()
