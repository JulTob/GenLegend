#!/usr/bin/env python3
"""Measure how much of the sheet the Spanish catalogue knows.

Every Specialization is generated at three levels, and each different block of
text on those sheets is looked up. Fails when fewer than 95% are known, and
always lists some of the missing ones. Invented names count as missing. A
Character the generator fails to build is counted and skipped: Sweep judges
the generator, this judges the catalogue.

Run:

    .venv/bin/python scripts/verify_spanish.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import i18n
from app.choices import SPECIALIZATIONS
from app.components import build_character_sheet
from AtlasActorLudi.Map_of_Character_Generation import summon_player


LEVELS = (1, 9, 20)
THRESHOLD = 0.95
LISTED = 40


class Gaps(logging.Handler):
    """The blocks the catalogue did not know."""

    def __init__(self) -> None:
        super().__init__()
        self.blocks: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.blocks.append(record.args[0])


def main() -> int:
    gaps = Gaps()
    log = logging.getLogger("app.i18n")
    log.setLevel(logging.DEBUG)
    log.propagate = False
    log.addHandler(gaps)

    blocks: set[str] = set()
    requests = [
            (guild, specialization, level)
            for guild, specializations in SPECIALIZATIONS.items()
            for specialization in specializations
            for level in LEVELS
            ]
    skipped = 0
    for seed, (guild, specialization, level) in enumerate(requests, 7000):
        try:
            data = summon_player(
                    guild=guild,
                    specialization=specialization,
                    level=level,
                    seed=seed,
                    ).to_dict()
        except Exception:
            skipped += 1
            continue
        blocks.update(
                block
                for block in i18n._BLOCK_TAG.split(str(build_character_sheet(data)))[::2]
                if any(map(i18n._WORD.search, i18n._TAG.split(block)[::2]))
                )

    for block in blocks:
        i18n._translated_run(block)
    known = 1 - len(gaps.blocks) / len(blocks)

    for block in sorted(gaps.blocks)[:LISTED]:
        print("missing:", " ".join(block.split())[:160])
    print(
            f"{'OK' if known >= THRESHOLD else 'FAILED'} — {known:.1%} of {len(blocks)} "
            f"different blocks on {len(requests) - skipped} sheets are in Spanish "
            f"(at least {THRESHOLD:.0%} needed); {skipped} Characters failed to generate."
            )
    return 0 if known >= THRESHOLD else 1


if __name__ == "__main__":
    sys.exit(main())
