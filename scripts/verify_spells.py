#!/usr/bin/env python3
"""Find spells defined twice, and texts that print a number for a rules term.

A second definition silently replaces the first, so a correction made to one
copy may never reach a sheet. Fourteen spells once said "the area is 3" instead
of "the area is Difficult Terrain". The source is read, not the loaded spells,
because only the source still shows both.

Run:

    .venv/bin/python scripts/verify_spells.py
"""

from __future__ import annotations

import ast
import re
import sys
from collections import defaultdict
from pathlib import Path


SPELLS = Path(__file__).resolve().parent.parent / "AtlasMagia" / "Lodge_of_Spells.py"

#-- "is 3 for", "has 3.", "across 3 created": a number that ends its phrase,
#-- with no unit after it.
BARE_NUMBER = re.compile(
        r"\b(?:is|are|as|has|have|of|across|behind|becomes?|provides?|grants?|making it)"
        r"\s+\d+\b"
        r"(?=\s*(?:[.,;:](?!\d)|$|(?:for|from|until|with|made|created|and|even)\b))"
        )

#-- These are numbers in the rules: "a Strength of 2", "its Speed is 0".
NUMERIC = re.compile(
        r"\b(?:Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma|Speed|penalty)\b[^.]*$"
        )


def misplaced(text: str) -> list[str]:
    """Each bare number in the text, with the words around it."""
    return [
            " ".join(text[max(0, match.start() - 50):match.end() + 25].split())
            for match in BARE_NUMBER.finditer(text)
            if not NUMERIC.search(text[max(0, match.start() - 50):match.end()])
            ]


def repeated(tree: ast.Module) -> dict[str, list[int]]:
    """Each variable given a spell more than once, with the lines that do it."""
    lines = defaultdict(list)
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call)
                and getattr(node.value.func, "id", "") in ("Spell", "spell_from_data")):
            for target in node.targets:
                lines[ast.unparse(target)].append(node.lineno)
    return {name: sorted(found) for name, found in lines.items() if len(found) > 1}


def main() -> int:
    tree = ast.parse(SPELLS.read_text(encoding="utf-8"))
    twice = repeated(tree)
    for name, lines in twice.items():
        print(f"{SPELLS.name}: {name} is defined at lines {', '.join(map(str, lines))}.")
    print(f"{'FAILED' if twice else 'OK'} — {len(twice)} spells defined more than once.")
    found = [
            (node.lineno, words)
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            for words in misplaced(node.value)
            ]
    for line, words in found:
        print(f"{SPELLS.name}: text starting at line {line}: ...{words}...")
    print(f"{'FAILED' if found else 'OK'} — {len(found)} bare numbers in place of a rules term.")
    return 1 if twice or found else 0


if __name__ == "__main__":
    sys.exit(main())
