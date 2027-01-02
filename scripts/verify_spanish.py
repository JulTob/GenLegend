#!/usr/bin/env python3
"""Measure how much of the sheet the Spanish catalogue knows.

Every Specialization is generated at three levels, and each different block of
text on those sheets is looked up. NonPlayer sheets and DM Companion pages are
measured apart. Fails when fewer than 95% of either are known, and always lists
some of the missing ones. Invented names count as missing, except the one that
heads a NonPlayer sheet. A Player the generator fails to build is counted and
skipped, up to 5% of them: Sweep judges that generator. No other check opens
these NonPlayer and DM Companion pages, so one that fails here fails the check.

Run:

    .venv/bin/python scripts/verify_spanish.py
"""

from __future__ import annotations

import asyncio
import logging
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.verify_npc_dm import fetch

from app import i18n
from app.choices import RACE_CHOICES
from app.choices import SPECIALIZATIONS
from app.components import build_character_sheet
from AtlasActorLudi.Map_of_Character_Generation import summon_player


LEVELS = (1, 9, 20)
THRESHOLD = 0.95
LISTED = 40
NPC_PAGES = 60

FORM = re.compile(r"<form.*?</form>", re.S)    # controls ask t() themselves
NPC_NAME = re.compile(r'<h2 class="character-name">(.*?)</h2>')


class Gaps(logging.Handler):
    """The blocks the catalogue did not know."""

    def __init__(self) -> None:
        super().__init__()
        self.blocks: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.blocks.append(record.args[0])


def blocks_of(markup: str) -> set[str]:
    """The blocks of a page that hold words."""
    return {
            block
            for block in i18n._BLOCK_TAG.split(markup)[::2]
            if any(map(i18n._WORD.search, i18n._TAG.split(block)[::2]))
            }


def player_blocks() -> tuple[set[str], int, int]:
    """Blocks of the Player sheets, how many sheets, and how many failed."""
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
        blocks |= blocks_of(str(build_character_sheet(data)))
    return blocks, len(requests) - skipped, skipped


def npc_blocks() -> tuple[set[str], int, int]:
    """The same for NonPlayer sheets and DM Companion pages with a scene."""
    blocks: set[str] = set()
    shown = skipped = 0
    guilds, species = list(SPECIALIZATIONS), list(RACE_CHOICES)
    for turn in range(NPC_PAGES):
        kin = species[turn % len(species)].replace(" ", "_")
        address = f"/npc/{kin}/{guilds[turn % len(guilds)]}/Spirit_Medium/{LEVELS[turn % 3]}/{8000 + turn}"
        for path in (address, f"/dm{address}?scene=1"):
            status, page = asyncio.run(fetch(path))
            if status != 200:
                skipped += 1
                continue
            shown += 1
            content = FORM.sub("", page.partition("<main")[2].partition("</main>")[0])
            blocks |= blocks_of(content) - set(NPC_NAME.findall(page))
    return blocks, shown, skipped


def measure(what: str, gaps: Gaps, blocks: set[str], shown: int, skipped: int, *, sparing: float = 0) -> bool:
    """Say how much of these blocks is known, and whether it is enough.

    `sparing` is the share of pages that may fail to generate.
    """
    gaps.blocks.clear()
    i18n._translated_run.cache_clear()
    for block in blocks:
        i18n._translated_run(block)
    known = 1 - len(gaps.blocks) / len(blocks) if blocks else 0
    enough = known >= THRESHOLD and skipped <= sparing * (shown + skipped)

    for block in sorted(gaps.blocks)[:LISTED]:
        print("missing:", " ".join(block.split())[:160])
    print(
            f"{'OK' if enough else 'FAILED'} — {known:.1%} of {len(blocks)} "
            f"different blocks on {shown} {what} are in Spanish "
            f"(at least {THRESHOLD:.0%} needed); {skipped} failed to generate "
            f"(at most {sparing:.0%} allowed)."
            )
    return enough


def main() -> int:
    gaps = Gaps()
    log = logging.getLogger("app.i18n")
    log.setLevel(logging.DEBUG)
    log.propagate = False
    log.addHandler(gaps)

    enough = [
            measure("Player sheets", gaps, *player_blocks(), sparing=1 - THRESHOLD),
            measure("NonPlayer and DM Companion pages", gaps, *npc_blocks()),
            ]
    return 0 if all(enough) else 1


if __name__ == "__main__":
    sys.exit(main())
