#!/usr/bin/env python3
"""
One name, one definition, per module.

The duplicate-definition family has been chased by hand three times now
(#109, #110, QST-0081.1). This script is the guard the reviews kept
asking for.

The bug family this closes is shadowed functions and classes: Python never
warns when a module defines `def f` twice, the second quietly wins, and the
first becomes shadow no one can see. Duplicate assignments are only reported
as a note, because re-binding a configuration value at top level is a normal
Python idiom, not an accident.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

IGNORE_MODULES = {
    "__init__.py",  # re-exports are a definition's second name, by design
}


def tracked_python_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "*.py"],
        check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    return [Path(line) for line in out if line]


def top_level_definitions(tree: ast.Module) -> dict[str, list[int]]:
    """Name -> line numbers of module-level def / class definitions."""
    defined: dict[str, list[int]] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.setdefault(node.name, []).append(node.lineno)
    return defined


def top_level_assignments(tree: ast.Module) -> dict[str, list[int]]:
    """Name -> line numbers of module-level simple bindings (not def/class)."""
    bound: dict[str, list[int]] = {}

    def note(name: str, line: int) -> None:
        bound.setdefault(name, []).append(line)

    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                for name in ast.walk(target):
                    if isinstance(name, ast.Name):
                        note(name.id, node.lineno)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            note(node.target.id, node.lineno)
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            note(node.target.id, node.lineno)
    return bound


def main() -> int:
    shadows: list[str] = []
    notes: list[str] = []
    for path in tracked_python_files():
        if path.name in IGNORE_MODULES:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as error:
            shadows.append(f"{path}: does not parse ({error})")
            continue
        for name, lines in sorted(top_level_definitions(tree).items()):
            if len(lines) > 1:
                where = ", ".join(f"line {n}" for n in lines)
                shadows.append(f"{path}: '{name}' is defined {len(lines)} times ({where})")
        for name, lines in sorted(top_level_assignments(tree).items()):
            if len(lines) > 1:
                where = ", ".join(f"line {n}" for n in lines)
                notes.append(f"{path}: '{name}' is bound {len(lines)} times ({where})")

    for note in notes:
        print(f"note (allowed, by design): {note}")

    if shadows:
        print("One definition is the rule; these names break it:")
        for shadow in shadows:
            print(f"  {shadow}")
        return 1
    print("prove-no-shadows OK: no module-level def or class is defined twice.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
