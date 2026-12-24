#!/usr/bin/env python3
"""
One name, one definition, per module.

The duplicate-definition family has been chased by hand three times now
(#109, #110, QST-0081.1). This script is the guard the reviews kept
asking for.

The bug family this closes is shadowed functions and classes: Python never
warns when a module defines `def f` twice, the second quietly wins, and the
first becomes a shadow no one can see. Duplicate assignments are only reported
as a note, because re-binding a configuration value at top level is a normal
Python idiom, not an accident.

The gate is a ratchet:

- A duplicate **not** in KNOWN_DEBT fails the run. No new shadows, ever.
- A duplicate in KNOWN_DEBT is printed as debt, so the ledger stays visible
  until the owning PR lands and the entry is removed.
- A KNOWN_DEBT entry that no longer matches anything is reported as resolved
  and fails the run, so the baseline only ever shrinks, and shrinks by
  deletion rather than by forgetting.

Parse errors are failures, not notes: an unparseable tracked file cannot be
proven shadow-free.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

# Package facades are exempt: an __init__.py re-exports names that live
# elsewhere, so a name appearing twice there is the design, not a shadow.
IGNORE_NAMES = {
    "__init__.py",
}

# Archived material that lives in the tree but is not importable source.
# .recovery-vault holds recovery debris; Enchantments/Grimire_of_Enchantments.py
# is a saved design transcript (prose interleaved with pasted code), kept for
# the record. Each deserves its own cleanup Questa; neither is source to judge.
IGNORE_PREFIXES = (
    ".recovery-vault/",
)
IGNORE_FILES = {
    "Enchantments/Grimire_of_Enchantments.py",
}

# Duplicates that already exist at the gate's first light. Every entry must
# name the work that owns its removal; when that work lands, delete the entry.
KNOWN_DEBT: dict[str, set[str]] = {
    # Owned by PR #109 (Weapon Masteries says each thing once), still open:
    # delete this entry in the same commit that merges it.
    "AtlasLusoris/Map_of_Weapon_Masteries.py": {
        "Weapon_Mastery", "mastery_count", "_mastery_tag", "mastered_tags",
    },
    # Owned by PR #110 (the Fighter map says each thing once), still open:
    # delete this entry in the same commit that merges it.
    "AtlasLusoris/AtlasOfTraining/Map_of_Fighter_Training.py": {
        "_combat_superiority_update", "_psionic_save_dc",
    },
    # AtlasOfFeatures/Map_of_Official_Origin_Feats.py: _grant_language and
    # _proficiency_bonus are byte-identical duplicates (safe to delete; a
    # small follow-up PR), while Strong_Arm diverges and needs a decision
    # about which version is the one true definition. One Questa owns all three.
    "AtlasLusoris/AtlasOfFeatures/Map_of_Official_Origin_Feats.py": {
        "_grant_language", "_proficiency_bonus", "Strong_Arm",
    },
    # Divergent duplicates: the second definition wins and differs from the
    # first, so deleting either would change behaviour. Each needs a human
    # decision about which version is the one true definition (open a Questa).
    "AtlasNomina/Map_of_Markov.py": {"MarkovNameGenerator"},
}


def tracked_python_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "*.py"],
        check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    return [
        Path(line) for line in out
        if line
        and Path(line).name not in IGNORE_NAMES
        and not any(line.startswith(prefix) for prefix in IGNORE_PREFIXES)
        and line not in IGNORE_FILES
    ]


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
    failures: list[str] = []
    debts: list[str] = []
    resolved: list[str] = []
    seen_debt: set[tuple[str, str]] = set()

    for path in tracked_python_files():
        key = path.as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as error:
            failures.append(f"parse error: {key}: does not parse ({error})")
            continue
        except UnicodeDecodeError as error:
            failures.append(f"read error: {key}: is not valid UTF-8 ({error})")
            continue
        except ValueError as error:
            # A null byte or similar makes ast.parse raise ValueError, not SyntaxError.
            failures.append(f"read error: {key}: cannot be parsed ({error})")
            continue
        except OSError as error:
            failures.append(f"read error: {key}: cannot be read ({error})")
            continue
        for name, lines in sorted(top_level_definitions(tree).items()):
            if len(lines) < 2:
                continue
            where = ", ".join(f"line {n}" for n in lines)
            if name in KNOWN_DEBT.get(key, set()):
                seen_debt.add((key, name))
                debts.append(f"{key}: '{name}' is defined {len(lines)} times ({where})")
            else:
                failures.append(f"{key}: '{name}' is defined {len(lines)} times ({where})")
        for name, lines in sorted(top_level_assignments(tree).items()):
            if len(lines) > 1:
                where = ", ".join(f"line {n}" for n in lines)
                print(f"note (allowed, by design): {key}: '{name}' is bound {len(lines)} times ({where})")

    for key, names in sorted(KNOWN_DEBT.items()):
        for name in sorted(names):
            if (key, name) not in seen_debt:
                resolved.append(f"{key}: '{name}'")

    for debt in debts:
        print(f"debt (owned, see KNOWN_DEBT): {debt}")

    if resolved:
        print("The debt ledger holds entries nothing owes any more; delete them:")
        for entry in resolved:
            print(f"  {entry}")
        failures.append("KNOWN_DEBT has resolved entries; the ledger only ever shrinks by deletion.")

    if failures:
        parse_failures = sum(1 for f in failures if f.startswith(("parse error:", "read error:")))
        shadow_failures = len(failures) - parse_failures
        print(
            f"prove-no-shadows failed: {shadow_failures} shadowed definition(s), "
            f"{parse_failures} file(s) that cannot be read or parsed."
        )
        print("One definition is the rule; these names break it:")
        for failure in failures:
            print(f"  {failure}")
        return 1
    print("prove-no-shadows OK: no module-level def or class is defined twice outside known debt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
