#!/usr/bin/env python3
"""Validate maintained file paths declared in an exercise's .meta/config.json."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REQUIRED_ROLES = ("solution", "test", "example")
OPTIONAL_ROLES = ("editor", "invalidator", "exemplar")


class ConfigPathError(ValueError):
    """Raised when exercise metadata or declared file paths are invalid."""


def _validate_relative_path(exercise_root: Path, role: str, raw_path: object) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ConfigPathError(f"{role}: path entry must be a non-empty string, got {raw_path!r}")

    if os.path.isabs(raw_path) or Path(raw_path).is_absolute():
        raise ConfigPathError(f"{role}: absolute paths are not allowed: {raw_path!r}")

    rel = Path(raw_path)
    if ".." in rel.parts:
        raise ConfigPathError(f"{role}: parent traversal ('..') is not allowed: {raw_path!r}")

    # Check every path component inside the exercise directory for symlinks before resolving.
    current = exercise_root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise ConfigPathError(f"{role}: symlink path is not allowed: {raw_path!r}")

    resolved = current.resolve(strict=False)
    if not resolved.is_relative_to(exercise_root):
        raise ConfigPathError(
            f"{role}: resolved path {resolved} escapes exercise directory {exercise_root}"
        )

    if not resolved.exists():
        raise ConfigPathError(f"{role}: declared file does not exist: {raw_path!r}")

    if not resolved.is_file():
        raise ConfigPathError(f"{role}: declared path is not a regular file: {raw_path!r}")

    return resolved


def validate_exercise_config(exercise_dir: Path) -> dict[str, list[Path]]:
    """Parse .meta/config.json and validate all declared file paths."""
    if not exercise_dir.exists() or not exercise_dir.is_dir():
        raise ConfigPathError(f"Exercise directory does not exist: {exercise_dir}")

    exercise_root = exercise_dir.resolve(strict=True)
    config_path = exercise_root / ".meta" / "config.json"
    if not config_path.is_file():
        raise ConfigPathError(f"Missing config file: {config_path}")

    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigPathError(f"Invalid JSON in {config_path}: {exc}") from exc

    if not isinstance(config, dict):
        raise ConfigPathError(f"Config root must be a JSON object in {config_path}")

    files = config.get("files")
    if not isinstance(files, dict):
        raise ConfigPathError(f"Missing or invalid 'files' object in {config_path}")

    resolved_map: dict[str, list[Path]] = {}

    for role in REQUIRED_ROLES:
        entries = files.get(role)
        if not isinstance(entries, list) or not entries:
            raise ConfigPathError(f"files.{role} must be a non-empty list in {config_path}")
        resolved_map[role] = [
            _validate_relative_path(exercise_root, f"files.{role}", entry)
            for entry in entries
        ]

    for role in OPTIONAL_ROLES:
        if role not in files:
            continue
        entries = files[role]
        if not isinstance(entries, list):
            raise ConfigPathError(f"files.{role} must be a list when present in {config_path}")
        resolved_map[role] = [
            _validate_relative_path(exercise_root, f"files.{role}", entry)
            for entry in entries
        ]

    return resolved_map


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate exercise .meta/config.json file-role paths."
    )
    parser.add_argument(
        "exercise_dir",
        nargs="?",
        default="exercises/practice/beer-song",
        help="Path to the exercise directory (default: exercises/practice/beer-song)",
    )
    args = parser.parse_args(argv)

    exercise_dir = Path(args.exercise_dir)
    try:
        resolved_map = validate_exercise_config(exercise_dir)
    except ConfigPathError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    exercise_root = exercise_dir.resolve()
    print(f"OK: validated {exercise_root / '.meta' / 'config.json'}")
    for role, paths in resolved_map.items():
        for path in paths:
            print(f"  {role}: {path.relative_to(exercise_root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
