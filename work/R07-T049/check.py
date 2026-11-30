#!/usr/bin/env python3
"""Check real, failing and zero-test runs without changing learner files."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "tools/course_checks/r07-t049.py"
spec = importlib.util.spec_from_file_location("knapsack_check", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def main():
    stub = ROOT / "exercises/practice/knapsack/knapsack.jq"
    original = module.digest(stub)
    count, before, after, _ = module.validate()
    assert before == after == original
    print(f"Success: {count} Bats cases; learner SHA-256 unchanged ({after})")

    try:
        module.validate(example_text="not valid jq syntax @@@\n")
    except RuntimeError:
        pass
    else:
        raise AssertionError("failing reference did not fail the checker")
    assert module.digest(stub) == original
    print("Deliberately failing reference: non-zero propagated; learner hash unchanged")

    empty = "#!/usr/bin/env bats\n# [[ $BATS_RUN_SKIPPED == \"true\" ]] || skip\n"
    try:
        module.validate(test_text=empty)
    except AssertionError as error:
        assert "zero-test" in str(error), str(error)
    else:
        raise AssertionError("empty test selection was accepted")
    assert module.digest(stub) == original
    print("Empty test selection: rejected; learner hash unchanged")


if __name__ == "__main__":
    main()
