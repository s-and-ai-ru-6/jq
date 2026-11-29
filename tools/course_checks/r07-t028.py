#!/usr/bin/env python3
"""Validate every exercise file-role path declared in .meta/config.json."""
import argparse
import json
from pathlib import Path

REQUIRED = {"solution", "test", "example"}


def validate(config_path: Path, exercise_root: Path) -> dict:
    root = exercise_root.resolve()
    try:
        data = json.loads(config_path.resolve().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read config: {exc}") from exc
    files = data.get("files")
    if not isinstance(files, dict):
        raise ValueError("config has no files object")
    missing = REQUIRED - files.keys()
    if missing:
        raise ValueError(f"files object is missing roles: {', '.join(sorted(missing))}")

    resolved = {}
    for role, names in files.items():
        if not isinstance(names, list):
            raise ValueError(f"files.{role} must be an array")
        if role in REQUIRED and not names:
            raise ValueError(f"files.{role} must declare at least one path")
        resolved[role] = []
        for name in names:
            if not isinstance(name, str) or not name:
                raise ValueError(f"files.{role} contains an invalid path")
            candidate = (root / name).resolve()
            if candidate == root or root not in candidate.parents:
                raise ValueError(f"files.{role} path escapes exercise: {name}")
            if not candidate.is_file():
                raise ValueError(f"files.{role} path does not exist: {name}")
            resolved[role].append(str(candidate.relative_to(root)))
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--exercise-root", type=Path, required=True)
    args = parser.parse_args()
    try:
        paths = validate(args.config, args.exercise_root)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(paths, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
