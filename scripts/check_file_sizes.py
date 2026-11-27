#!/usr/bin/env python3
"""
RUKO — Source file size checker.

Checks handwritten source files for the 500-line hard limit.
Generated files, lockfiles, and dependency directories are excluded.

Usage:
    python scripts/check_file_sizes.py

Exit code:
    0 — All files within the 500-line limit.
    1 — One or more files exceed the limit.

Future modules should run this script in CI and before merging.
"""

from __future__ import annotations

import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ROOT = Path(__file__).parent.parent

# File extensions to check.
CHECKED_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".css"}

# Directories to skip entirely.
EXCLUDED_DIRS = {
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".pytest_cache",
    ".ruff_cache",
    "coverage",
    "htmlcov",
    ".git",
    "models",
    "huggingface_cache",
    "whisper_cache",
    "static",
}

# Individual files to skip (generated or vendored).
EXCLUDED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
}

# Line limit for handwritten source files.
MAX_LINES = 500

# Warn (but do not fail) at this threshold.
WARN_LINES = 300


def should_skip_path(path: Path) -> bool:
    """Return True if the path is in an excluded directory."""
    for part in path.parts:
        if part in EXCLUDED_DIRS:
            return True
    return path.name in EXCLUDED_FILES


def count_lines(path: Path) -> int:
    """Count non-empty, non-comment lines in a source file."""
    try:
        return sum(1 for _ in path.open(encoding="utf-8", errors="ignore"))
    except OSError:
        return 0


def main() -> int:
    """
    Scan source files and report size violations.

    Returns:
        0 if no violations, 1 if any file exceeds MAX_LINES.
    """
    violations: list[tuple[Path, int]] = []
    warnings: list[tuple[Path, int]] = []
    checked: list[tuple[Path, int]] = []

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if should_skip_path(path):
            continue
        if path.suffix not in CHECKED_EXTENSIONS:
            continue

        line_count = count_lines(path)
        rel = path.relative_to(ROOT)
        checked.append((rel, line_count))

        if line_count > MAX_LINES:
            violations.append((rel, line_count))
        elif line_count > WARN_LINES:
            warnings.append((rel, line_count))

    # --- Report ---------------------------------------------------------
    print(f"\n{'=' * 60}")
    print("RUKO — Source File Size Report")
    print(f"{'=' * 60}")
    print(f"Files checked: {len(checked)}")
    print(f"Limit:         {MAX_LINES} lines")
    print(f"Warning at:    {WARN_LINES} lines")

    if checked:
        largest = max(checked, key=lambda x: x[1])
        print(f"Largest file:  {largest[0]} ({largest[1]} lines)")

    if warnings:
        print(f"\n⚠  Files approaching the limit ({WARN_LINES}+ lines):")
        for path, count in sorted(warnings, key=lambda x: -x[1]):
            print(f"   {count:4d}  {path}")

    if violations:
        print(f"\n✗  Files exceeding the {MAX_LINES}-line limit:")
        for path, count in sorted(violations, key=lambda x: -x[1]):
            print(f"   {count:4d}  {path}  ← VIOLATION")
        print(f"\n{len(violations)} violation(s) found. Split these files.")
        print("=" * 60)
        return 1

    print("\n✓  All handwritten source files are within the 500-line limit.")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
