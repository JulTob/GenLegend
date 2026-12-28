#!/usr/bin/env python3
"""Verify that a Player keeps what they chose when they gain levels.

The sheet's level buttons replay the same seed and identity at another level.
Every choice made at level N must therefore still be there, unaltered, at
every level above N.  Each Guild is walked from level 1 to 20 for several
seeds, and one shared URL is rendered under three string-hash seeds.

Run:

    .venv/bin/python scripts/verify_leveling.py [seeds per Guild]
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(
        __file__
        ).resolve().parent.parent
if str(
        PROJECT_ROOT
        ) not in sys.path:
    sys.path.insert(
            0,
            str(
                    PROJECT_ROOT
                    ),
            )


from AtlasActorLudi import summon_player
from AtlasActorLudi.ProficiencyKit import Ensure_Training_Record
from AtlasInventarium.Grimoire_of_Items import Armour, owned
from AtlasInventarium.Ledger_of_Gear import VALUABLES_BY_NAME
from AtlasLusoris.FeaturesKit import ORIGIN_FEATS
from AtlasLusoris.GuildKit import GUILDS
from AtlasLusoris.InvocationKit import all_invocations
from scripts.verify_player_replay import (
        player_sheet_projection,
        quiet_generation,
        rendered_projection,
        )


LEVELS = range(
        1,
        21,
        )

# Backgrounds that once crashed or lost a language on their Origin Feat.
EXTRA_BACKGROUNDS = (
        "Bailiff",
        "Sellsword",
        )

IDENTITY = {
        "species": "Species",
        "guild": "Class",
        "specialization": "Specialization",
        "background": "Background",
        "gender": "Gender",
        }

# Entries whose text is the choice itself, so it may never be reworded.
_CHOSEN_TEXT = re.compile(
        r"Increased |Boon of |.*(Fighting|Fighter|Warrior)$|Archery$|Defense$"
        r"|Dueling$|Interception$|Protection$"
        )

# A number inside a Chip value.
_NUMBER = re.compile(
        r"\d+"
        )


def spell_names(
        character: Any,
        ) -> set[str]:
    caster = character.spellcaster
    if caster is None:
        return set()
    return {
            spell.name
            for field in (
                "spells_known",
                "cantrips_known",
                "mystic_arcanum",
                )
            for spell in getattr(
                    caster,
                    field,
                    None,
                    ) or ()
            }


def choices_of(
        character: Any,
        sheet: dict[str, Any],
        ) -> dict[str, Counter]:
    """Everything this Character has chosen, grouped by kind."""
    features = Counter()
    for feature in sheet["features"]:
        chosen = _CHOSEN_TEXT.match(
                feature.name
                )
        features[
                (
                    feature.name,
                    feature.level,
                    feature.description if chosen else "",
                    )
                ] += 1

    return {
            "features": features,
            "entries": Counter(
                    (
                        built.tag.__name__,
                        built.entry.title,
                        )
                    for built in sheet["build"].entries
                    ),
            "increases": Counter(
                    (
                        feature.name,
                        feature.level,
                        feature.description,
                        )
                    for feature in sheet["features"]
                    if feature.name.startswith(
                            (
                                "Increased ",
                                "Boon of ",
                                )
                            )
                    ),
            "masteries": Counter(
                    getattr(
                            character,
                            "weapon_mastery_picks",
                            (),
                            )
                    ),
            "invocations": Counter(
                    invocation.NAME
                    for invocation in all_invocations()
                    if character in invocation
                    ),
            "spells": Counter(
                    spell_names(
                            character
                            )
                    ),
            "skills": Counter(
                    (
                        skill.name,
                        rank,
                        )
                    for skill in character.skills.get_all_skills()
                    for rank in range(
                            1,
                            int(
                                    skill.proficiency_level
                                    ) + 1,
                            )
                    ),
            "training": Counter(
                    grant.capability.name
                    for batch in Ensure_Training_Record(
                            character
                            ).gains
                    for grant in batch.grants
                    ),
            "languages": Counter(
                    character.languages.langs
                    ),
            # Armour may be traded up, never down: "armour class" below may
            # not fall.  Jewels are stored coin, sold to pay for armour or
            # drilled weapons.  Everything else bought once stays.
            "equipment": Counter(
                    item.name
                    for item in owned(
                            character
                            )
                    if item not in Armour
                    and item.name not in VALUABLES_BY_NAME
                    ),
            }


def resources_of(
        character: Any,
        sheet: dict[str, Any],
        ) -> dict[str, float]:
    """Every number on the sheet that a level may only raise."""
    numbers = {
            "proficiency bonus": character.proficiency_bonus,
            "speed": character.speed,
            "armour class": character.AC,
            "increases": sum(
                    feature.name.startswith(
                            (
                                "Increased ",
                                "Boon of ",
                                )
                            )
                    for feature in sheet["features"]
                    ),
            **{
                f"score {name}": score
                for name, score in sheet["Stats"].items()
                },
            }
    for built in sheet["build"].chips:
        value = str(
                built.chip.value
                )
        found = _NUMBER.findall(
                value
                )
        if found and re.fullmatch(
                r"\+?\d+|\d*d\d+",
                value,
                ):
            numbers[ f"chip {built.tag.__name__} {built.chip.label}" ] = (
                    int(
                            found[0]
                            )
                    * (
                        (
                            int(
                                    found[1]
                                    )
                            + 1
                            )
                        if len(
                                found
                                ) > 1
                        else 1
                        )
                    )

    slots = getattr(
            character.spellcaster,
            "spell_slots",
            None,
            ) or {}
    if character.char_class == "Warlock":
        # Pact slots all share one rank, which climbs with the Warlock.
        rank, count = next(
                iter(
                        slots.items()
                        )
                )
        numbers["pact rank"] = rank
        numbers["pact slots"] = count
    else:
        numbers.update(
                {
                    f"slots of rank {rank}": count
                    for rank, count in slots.items()
                    }
                )
    return numbers


def expected_increases(
        guild: str,
        level: int,
        ) -> int:
    levels = {
            "Fighter": (4, 6, 8, 12, 14, 16, 19),
            "Rogue": (4, 8, 10, 12, 16, 19),
            }.get(
            guild,
            (4, 8, 12, 16, 19),
            )
    return sum(
            level >= earned
            for earned in levels
            )


def broken_rules(
        character: Any,
        sheet: dict[str, Any],
        ) -> list[str]:
    """Promises printed on the sheet that its numbers do not keep."""
    broken = []

    texts = Counter(
            (
                feature.name,
                feature.level,
                " ".join(
                        str(
                                feature.description
                                ).split()
                        ),
                )
            for feature in sheet["features"]
            )
    broken += [
            f"{name} is printed {count} times"
            for (name, _level, _text), count in texts.items()
            if count > 1
            ]

    chips = {
            built.chip.label: built.chip.value
            for built in sheet["build"].chips
            }
    level = character.level
    if (
            character.char_class == "Artificer"
            and level >= 2
            ):
        plans = 4 + sum(
                level >= earned
                for earned in (6, 10, 14, 18)
                )
        for label, expected in (
                ("Plans Known", plans),
                ("Magic Items", plans - 2),
                ):
            if label not in chips:
                broken.append(
                        f"the Artificer sheet has no {label} chip"
                        )
            elif chips[label] != expected:
                broken.append(
                        f"{label} is {chips[label]}, not {expected}"
                        )

    promised = chips.get(
            "HP Bonus",
            0,
            )
    if promised != level * getattr(
            character,
            "bonus_health_sources",
            {},
            ).get(
            "Draconic Resilience",
            0,
            ):
        broken.append(
                "Draconic Resilience does not reach Health"
                )

    learned = "Magician" == getattr(
            character,
            "primal_order",
            None,
            ) or "Thaumaturge" == getattr(
            character,
            "divine_order",
            None,
            )
    bonus = max(
            1,
            (
                sheet["Stats"]["Wisdom"] - 10
                ) // 2,
            ) if learned else 0
    if character.skills.Arcana.flat_bonus != bonus:
        broken.append(
                f"Arcana gets +{character.skills.Arcana.flat_bonus}, "
                f"not +{bonus} from Wisdom"
                )

    lessons = any(
            invocation.NAME == "Lessons of the First Ones"
            and character in invocation
            for invocation in all_invocations()
            )
    if lessons:
        origins = sum(
                character in feat
                for feat in ORIGIN_FEATS.values()
                )
        if origins < 2:
            broken.append(
                    "Lessons of the First Ones granted no Origin feat"
                    )
    return broken


def walk(
        request: dict[str, Any],
        ) -> list[str]:
    """Raise one Character from level 1 to 20 and report every broken rule."""
    failures = []

    with quiet_generation():
        first = summon_player(
                **request,
                level=1,
                ).to_dict()
        identity = {
                argument: first[field]
                for argument, field in IDENTITY.items()
                }
        before = None

        for level in LEVELS:
            character = summon_player(
                    **identity,
                    seed=request["seed"],
                    level=level,
                    )
            sheet = character.to_dict()
            now = (
                    choices_of(
                            character,
                            sheet,
                            ),
                    resources_of(
                            character,
                            sheet,
                            ),
                    sheet["Health"],
                    {
                        field: sheet[field]
                        for field in (
                            "name",
                            "title",
                            "Alignment",
                            "size",
                            *IDENTITY.values(),
                            )
                        },
                    )

            def fail(
                    message: str,
                    level: int = level,
                    ) -> None:
                failures.append(
                        f"{identity} seed {request['seed']} level {level}: "
                        f"{message}"
                        )

            for broken in broken_rules(
                    character,
                    sheet,
                    ):
                fail(
                        broken
                        )
            if now[1]["increases"] != expected_increases(
                    identity["guild"],
                    level,
                    ):
                fail(
                        f"{now[1]['increases']} increases on the sheet"
                        )
            if before is not None:
                for kind, held in before[0].items():
                    lost = held - now[0][kind]
                    if lost:
                        fail(
                                f"{kind} lost: {sorted(lost, key=str)}"
                                )
                for name, number in before[1].items():
                    if now[1].get(
                            name,
                            0,
                            ) < number:
                        fail(
                                f"{name} fell from {number} to "
                                f"{now[1].get(name)}"
                                )
                if now[2] <= before[2]:
                    fail(
                            f"Hit Points {before[2]} -> {now[2]}"
                            )
                if now[3] != before[3]:
                    fail(
                            f"identity {before[3]} -> {now[3]}"
                            )
            before = now

    return failures


def fingerprint() -> str:
    """One digest over fully rendered sheets of every Guild."""
    digest = hashlib.sha256()
    with quiet_generation():
        for index, guild in enumerate(
                sorted(
                        GUILDS
                        )
                ):
            for level in (
                    1,
                    11,
                    20,
                    ):
                character = summon_player(
                        guild=guild,
                        seed=900 + index,
                        level=level,
                        )
                sheet = character.to_dict()
                digest.update(
                        rendered_projection(
                                player_sheet_projection(
                                        character
                                        )
                                ).encode()
                        )
                digest.update(
                        json.dumps(
                                [
                                    str(
                                            sheet[field]
                                            )
                                    for field in (
                                        "Languages",
                                        "Spellcaster",
                                        "Skills",
                                        "other_proficiencies",
                                        "Practices",
                                        "Story",
                                        "title",
                                        )
                                    ]
                                ).encode()
                        )
    return digest.hexdigest()


def assert_hash_seed_is_irrelevant() -> None:
    """The same URL must render byte for byte the same in any process."""
    digests = {
            seed: subprocess.run(
                    [
                        sys.executable,
                        __file__,
                        "--fingerprint",
                        ],
                    env={
                        **os.environ,
                        "PYTHONHASHSEED": seed,
                        },
                    cwd=PROJECT_ROOT,
                    capture_output=True,
                    text=True,
                    check=True,
                    ).stdout.split()[-1]
            for seed in (
                "1",
                "2",
                "3",
                )
            }
    assert len(
            set(
                    digests.values()
                    )
            ) == 1, f"Sheets depend on PYTHONHASHSEED: {digests}"


def requests(
        seeds: int,
        ) -> list[dict[str, Any]]:
    """Each Guild with its own seeds, so Species and Backgrounds vary."""
    found = [
            {
                "guild": guild,
                "seed": 100 * index + number,
                }
            for index, guild in enumerate(
                    sorted(
                            GUILDS
                            )
                    )
            for number in range(
                    1,
                    seeds + 1,
                    )
            ]
    return found + [
            {
                "guild": guild,
                "background": background,
                "seed": 7,
                }
            for background in EXTRA_BACKGROUNDS
            for guild in (
                "Fighter",
                "Bard",
                )
            ] + [
            # Sheets that once printed a rule their numbers did not follow.
            {
                "guild": "Warlock",
                "seed": 21,
                },
            {
                "guild": "Sorcerer",
                "specialization": "Draconic Sorcery",
                "seed": 5,
                },
            {
                "guild": "Cleric",
                "seed": 10,
                },
            {
                "guild": "Druid",
                "seed": 9,
                },
            ]


def main() -> None:
    seeds = int(
            sys.argv[1]
            ) if len(
            sys.argv
            ) > 1 else 3
    walked = requests(
            seeds
            )
    with ProcessPoolExecutor() as pool:
        failures = [
                failure
                for broken in pool.map(
                        walk,
                        walked,
                        )
                for failure in broken
                ]
    assert not failures, (
            f"{len(failures)} broken levelling rules:\n"
            + "\n".join(
                    failures[ :40 ]
                    )
            )
    print(
            f"OK — {len(walked)} Characters kept every choice from level 1 "
            "to 20."
            )
    assert_hash_seed_is_irrelevant()
    print(
            "OK — sheets are identical under PYTHONHASHSEED 1, 2 and 3."
            )


if __name__ == "__main__":
    if "--fingerprint" in sys.argv:
        print(
                fingerprint()
                )
    else:
        main()
