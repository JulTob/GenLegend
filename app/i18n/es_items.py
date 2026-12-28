"""Castellano for the gear a Character carries and the lists of what they trained with.

The generator composes these blocks: an earned title is "<noun> of <epithet>", a
description is a row of clauses, and a jewel is made of one of many materials. The
vocabulary lives in `es/items.json`; this module only knows how the pieces join.
"""

from __future__ import annotations

import json
import re
from pathlib import Path


_POOLS: dict[str, dict[str, str]] = json.loads(
        (Path(__file__).parent / "es" / "items.json").read_text(encoding="utf-8")
        )


def _uncapitalized(text: str) -> str:
    return text[:1].lower() + text[1:]


SKILLS = _POOLS["skills"]
DAMAGE = _POOLS["damage"]
_ARTICLED = _POOLS["instruments"]
_INSTRUMENTS = {
        name: article_and_name.split(" ", 1)[1]
        for name, article_and_name in _ARTICLED.items()
        }

#-- Whatever a sheet can list by name, as written in the middle of a sentence. Only skills keep their capital.
_LISTED = {
        **{
                name: _uncapitalized(spanish)
                for pool in ("weapons", "armour", "tools", "training")
                for name, spanish in _POOLS[pool].items()
                },
        **{name.title(): _uncapitalized(spanish) for name, spanish in _POOLS["training"].items()},
        **_INSTRUMENTS,
        **SKILLS,
        }

#-- Things that can earn a title, and the name each one starts from.
_THINGS = {
        **_POOLS["nouns"],
        **_POOLS["goods"],
        **_POOLS["armour"],
        **_POOLS["weapons"],
        }

#-- A noun alone ("Cat", "Blade") is never shown, so it is not claimed here.
_WHOLE = {
        **_POOLS["goods"],
        **_POOLS["armour"],
        **_POOLS["weapons"],
        **_POOLS["labels"],
        }

_DESCRIPTIONS = {
        english.replace("{material}", material): spanish.replace("{material}", material_spanish)
        for english, spanish in _POOLS["descriptions"].items()
        for material, material_spanish in (
                _POOLS["materials"].items() if "{material}" in english else (("", ""),)
                )
        }
_ARMOUR_KINDS = {
        "Light": "ligera",
        "Medium": "media",
        "Heavy": "pesada",
        }
_UNITS = {
        "lb": "lb",
        "lbs": "lb",
        "cp": "pc",
        "sp": "pp",
        "gp": "po",
        }

_AMOUNT = re.compile(r"(Purse: )?(-|[\d.,]+) (lbs?|cp|sp|gp)")
_QUANTITY = re.compile(r"x\d+")
_ENTRY = re.compile(r"<b>([^<]+):</b> <i>([^<]+)</i>")
_DARKVISION = re.compile(r"Darkvision to (\d+) feet, or a further (\d+) for eyes that already have it")
_ARMOUR_LINE = re.compile(r"AC (\d+)( \+ Dex)?(?: \(max \+(\d+)\))?, (Light|Medium|Heavy) armour")
_DAMAGE_LINE = re.compile(r"(\d+d\d+|\d+) ([A-Z][a-z]+)(?:, (.+))?")
_MEASURED_PROPERTY = re.compile(r"([A-Z][a-z]+)( \(?[\dd/]+\)?)")
_GRANT = re.compile(r"([+-]\d+) (\w+)")
_SEPARATOR = re.compile(r", and | and |, ")
_LONG_I = re.compile(r"h?i(?!e)", re.IGNORECASE)

_TAGS = r"(<b>|<strong>|)"
_CLOSE = r"(</b>|</strong>|)"
_NAMES = r"([^<.]+)"
_PROFICIENT = re.compile(rf"You have proficiency in {_TAGS}{_NAMES}{_CLOSE}\.")
_TRAINED = re.compile(
        r"(?:<b>(Tool Proficiency|Instrument Training|Instrumental Training)\.</b> )?"
        rf"You have proficiency with {_NAMES}\."
        )
_TRAINED_HEADINGS = {
        "Tool Proficiency": "<b>Competencia con herramientas.</b> ",
        "Instrument Training": "<b>Formación instrumental.</b> ",
        "Instrumental Training": "<b>Formación instrumental.</b> ",
        None: "",
        }
_KNOWN_INSTRUMENTS = re.compile(rf"<strong>Known Instruments\.</strong> {_NAMES}")
_TWO_GAINED = re.compile(
        rf"You gain proficiency with <strong>{_NAMES}</strong> and <strong>{_NAMES}</strong>\."
        )
_EXPERTISE = re.compile(
        rf"You have Expertise in <strong>{_NAMES}</strong>"
        rf"(?: and <strong>{_NAMES}</strong>)?(, and you know two languages)?\."
        )
_EXPERTISE_LISTED = re.compile(rf"You have Expertise in {_NAMES}\.")
_CHANNELLED = re.compile(
        rf"<b>Channelled Prowess\.</b> You have proficiency in <b>{_NAMES}</b> and <b>{_NAMES}</b>, "
        rf"and <b>Expertise</b> in <b>{_NAMES}</b>, changeable on a Long Rest\."
        )
_EXPERTISE_GAINED = re.compile(rf"You have proficiency in {_NAMES} and Expertise in {_NAMES}\.")
_DOUBLED = re.compile(
        rf"Your Proficiency Bonus is <strong>doubled</strong> on <strong>{_NAMES}</strong>\."
        )
_COLLEGE = re.compile(rf"The College trained you in <strong>{_NAMES}</strong>\.")
_MASTERY_SENTENCE = re.compile(
        rf"Your training with weapons allows you to use the mastery properties of <strong>{_NAMES}</strong>\. "
        r"Whenever you finish a Long Rest, you can change one of those weapon choices\."
        )
_MASTERY_HEADING = re.compile(rf"{_TAGS}([\w' ]+) Mastery: (\w+){_CLOSE}")


def _title(text: str) -> str | None:
    """A thing's name, plain or earned: "Gladius of the Keen Edge"."""
    if text in _WHOLE:
        return _WHOLE[text]
    cut = text.rfind(" of ")
    while cut > 0:
        epithet = _POOLS["epithets"].get(text[cut + 4:])
        if epithet is not None:
            #-- A thing forged twice carries both properties, so the rest may be a title too.
            thing = _THINGS.get(text[:cut]) or _title(text[:cut])
            if thing is not None:
                return f"{thing} {epithet}"
        cut = text.rfind(" of ", 0, cut)
    return None


def damage_property(text: str) -> str | None:
    known = _POOLS["properties"].get(text)
    if known is not None:
        return known
    measured = _MEASURED_PROPERTY.fullmatch(text)
    if measured and measured[1] in _POOLS["properties"]:
        return _POOLS["properties"][measured[1]] + measured[2]
    return None


def _clause(text: str) -> str | None:
    """One clause of what a thing does: its defence, damage, mastery or bonuses."""
    if text.startswith("Mastery: "):
        mastery = _POOLS["masteries"].get(text[9:])
        return mastery and f"Maestría: {mastery}"
    if text.startswith("Attacks with "):
        ability = _POOLS["abilities"].get(text[13:])
        return ability and f"Ataca con {ability}"

    found = _ARMOUR_LINE.fullmatch(text)
    if found:
        dexterity = " + DES" if found[2] else ""
        limit = f" (máximo +{found[3]})" if found[3] else ""
        return f"CA {found[1]}{dexterity}{limit}, armadura {_ARMOUR_KINDS[found[4]]}"

    found = _DAMAGE_LINE.fullmatch(text)
    if found:
        parts = [DAMAGE.get(found[2])]
        if found[3]:
            parts += [damage_property(part) for part in found[3].split(", ")]
        return f"{found[1]} {', '.join(parts)}" if all(parts) else None

    grants = []
    for part in text.split(", "):
        found = _GRANT.fullmatch(part)
        if not found or found[2] not in _POOLS["grants"]:
            return None
        grants.append(f"{found[1]} {_POOLS['grants'][found[2]]}")
    return ", ".join(grants)


def _description(text: str) -> str | None:
    known = _DESCRIPTIONS.get(text)
    if known is not None:
        return known
    found = _DARKVISION.fullmatch(text)
    return found and (
            f"Visión en la oscuridad hasta {found[1]} pies, o {found[2]} más para los ojos que ya la tienen"
            )


def _entry(name: str, body: str) -> str | None:
    title = _title(name)
    if title is None:
        return None
    clauses = []
    rest = body.removesuffix(".")
    while rest:
        described = _description(rest)
        if described is not None:
            clauses.append(described)
            break
        head, _, rest = rest.partition(". ")
        clause = _clause(head)
        if clause is None:
            return None
        clauses.append(clause)
    return f"<b>{title}:</b> <i>{'. '.join(clauses)}.</i>"


def joined(names: list[str]) -> str:
    """ "a, b y c", or "e" before the sound of an i."""
    if len(names) == 1:
        return names[0]
    link = "e" if _LONG_I.match(names[-1]) else "y"
    return f"{', '.join(names[:-1])} {link} {names[-1]}"


def _names(text: str) -> list[str] | None:
    """The English names in an enumeration, when every one is known."""
    names = _SEPARATOR.split(text)
    return names if all(name in _LISTED for name in names) else None


def _enumeration(text: str) -> str | None:
    names = _names(text)
    return names and joined([_LISTED[name] for name in names])


def _bare_list(text: str) -> str | None:
    """Names with nothing around them: "Spear, Club"."""
    names = text.split(", ")
    if not all(name in _LISTED for name in names):
        return None
    spanish = ", ".join(_LISTED[name] for name in names)
    return spanish[:1].upper() + spanish[1:]


def _proficiencies(text: str) -> str | None:
    """Competence IN a skill, but WITH a tool."""
    names = _names(text)
    if names is None:
        return None
    skills = [_LISTED[name] for name in names if name in SKILLS]
    tools = [_LISTED[name] for name in names if name not in SKILLS]
    if skills and tools:
        return f"en {joined(skills)}, y con {joined(tools)}"
    return f"en {joined(skills)}" if skills else f"con {joined(tools)}"


def _sentence(block: str) -> str | None:
    """A sentence, or heading, around names the Character trained with."""
    found = _MASTERY_SENTENCE.fullmatch(block)
    if found:
        weapons = _enumeration(found[1])
        return weapons and (
                "Tu entrenamiento con armas te permite usar las propiedades de maestría de estas armas: "
                f"<strong>{weapons}</strong>. Cada vez que terminas un descanso largo, puedes cambiar una de ellas."
                )

    found = _MASTERY_HEADING.fullmatch(block)
    if found:
        weapon, mastery = _POOLS["weapons"].get(found[2]), _POOLS["masteries"].get(found[3])
        if weapon and mastery:
            return f"{found[1]}Maestría con {_uncapitalized(weapon)}: {mastery}{found[4]}"
        return None

    found = _KNOWN_INSTRUMENTS.fullmatch(block)
    if found:
        instruments = _bare_list(found[1])
        return instruments and f"<strong>Instrumentos conocidos.</strong> {instruments}"

    found = _TRAINED.fullmatch(block)
    if found:
        heading = _TRAINED_HEADINGS[found[1]]
        if found[2] in _ARTICLED:
            return f"{heading}Tienes competencia con {_ARTICLED[found[2]]}."
        tools = _enumeration(found[2])
        return tools and f"{heading}Tienes competencia con {tools}."

    found = _EXPERTISE_GAINED.fullmatch(block)
    if found:
        trained, expert = _proficiencies(found[1]), _proficiencies(found[2])
        return trained and expert and f"Tienes competencia {trained}, y pericia {expert}."

    found = _PROFICIENT.fullmatch(block)
    if found:
        trained = _proficiencies(found[2])
        if trained is None:
            return None
        preposition, names = trained.split(" ", 1)
        return f"Tienes competencia {preposition} {found[1]}{names}{found[3]}."

    found = _TWO_GAINED.fullmatch(block)
    if found:
        first, second = _LISTED.get(found[1]), _LISTED.get(found[2])
        if first and second:
            link = "e" if _LONG_I.match(second) else "y"
            preposition = "en" if found[1] in SKILLS else "con"
            if (found[1] in SKILLS) != (found[2] in SKILLS):
                link = "y en" if found[2] in SKILLS else "y con"
            return f"Obtienes competencia {preposition} <strong>{first}</strong> {link} <strong>{second}</strong>."
        return None

    found = _EXPERTISE.fullmatch(block)
    if found:
        names = [_LISTED.get(name) for name in found.groups()[:2] if name]
        if not all(names):
            return None
        expert = f"<strong>{names[0]}</strong>"
        if len(names) == 2:
            expert += f" {'e' if _LONG_I.match(names[1]) else 'y'} <strong>{names[1]}</strong>"
        preposition = "en" if found[1] in SKILLS else "con"
        languages = " y conoces dos idiomas" if found[3] else ""
        return f"Tienes pericia {preposition} {expert}{languages}."

    found = _EXPERTISE_LISTED.fullmatch(block)
    if found:
        expert = _proficiencies(found[1])
        return expert and f"Tienes pericia {expert}."

    found = _CHANNELLED.fullmatch(block)
    if found:
        first, second, expert = (SKILLS.get(name) for name in found.groups())
        if not (first and second and expert):
            return None
        link = "e" if _LONG_I.match(second) else "y"
        return (
                f"<b>Destreza canalizada.</b> Tienes competencia en <b>{first}</b> {link} <b>{second}</b>, "
                f"y <b>pericia</b> en <b>{expert}</b>, que puedes cambiar tras un descanso largo."
                )

    found = _DOUBLED.fullmatch(block)
    if found:
        skills = _enumeration(found[1])
        return skills and (
                f"Tu bonificador por competencia se <strong>duplica</strong> en <strong>{skills}</strong>."
                )

    found = _COLLEGE.fullmatch(block)
    if found:
        skills = _enumeration(found[1])
        return skills and f"El Colegio te formó en <strong>{skills}</strong>."
    return None


def translate(block: str) -> str | None:
    """A block of gear or trained names in Spanish, or None when it is something else."""
    found = _AMOUNT.fullmatch(block)
    if found:
        return f"{'Monedero: ' if found[1] else ''}{found[2]} {_UNITS[found[3]]}"
    if _QUANTITY.fullmatch(block):
        return block
    found = _ENTRY.fullmatch(block)
    if found:
        return _entry(found[1], found[2])
    return _title(block) or _bare_list(block) or _sentence(block)


__all__ = (
        "damage_property",
        "translate",
        )


def _self_test() -> None:
    """Every name, material and clause the generator can draw has its Spanish."""
    from AtlasInventarium import Ledger_of_Armors
    from AtlasInventarium import Ledger_of_Gear
    from AtlasInventarium import Ledger_of_Tools
    from AtlasInventarium import Ledger_of_Weapons
    from AtlasInventarium import Ledger_of_Wonders
    from AtlasInventarium import Map_of_Gear_Titles as titles
    from AtlasInventarium import Map_of_Materials as materials
    from AtlasInventarium.Grimoire_of_Crafts import CRAFTS

    substances = {
            *materials._PLAIN,
            *(name for _, names in materials._THEMES for name in names),
            *(name for names in materials._CULTURAL_MATERIALS.values() for name in names),
            }
    worn = (
            *Ledger_of_Armors.ARMORS,
            Ledger_of_Armors.Shield,
            *Ledger_of_Gear.VALUABLES,
            *Ledger_of_Weapons.WEAPONS_BY_NAME.values(),
            *Ledger_of_Wonders.WONDERS,
            *Ledger_of_Wonders.IMPLEMENTS,
            )
    for item in worn:
        blurb = item.blurb()
        for substance in substances if "{material}" in blurb else ("",):
            block = f"<b>{item.name}:</b> <i>{blurb.replace('{material}', substance)}</i>"
            assert translate(block), block
    for item in (
            *worn,
            *Ledger_of_Gear.ADVENTURING_GEAR,
            *Ledger_of_Gear.PACKS,
            *Ledger_of_Tools.TOOLS,
            ):
        assert translate(item.name), item.name

    nouns = {
            noun
            for pool in (
                    titles._NOUNS,
                    titles._THEMED_NOUNS,
                    *titles._CULTURAL_NOUNS.values(),
                    *titles._LEGEND_NOUNS.values(),
                    )
            for names in pool.values()
            for noun in names
            }
    epithets = {
            epithet
            for pool in (titles._PAIRED, titles._CRAFT_ONLY, titles._HERO_ONLY)
            for names in pool.values()
            for epithet in names
            } | {craft.NAME.removeprefix("of ") for craft in CRAFTS}
    for noun in nouns:
        assert translate(f"{noun} of Ruin"), noun
    for epithet in epithets:
        assert translate(f"Coat of Rings of {epithet}"), epithet

    for craft in CRAFTS:
        grants = ", ".join(f"{value:+} {key}" for key, value in sorted(craft.GRANTS.items()))
        assert _clause(grants), grants

    expected = {
            "Purse: 12.5 gp": "Monedero: 12.5 po",
            "0.5 lbs": "0.5 lb",
            "x3": "x3",
            "Spear, Lute": "Lanza, laúd",
            "Plate of Defense of Warding": "Armadura de placas de defensa de protección",
            "You have proficiency in Insight, Smith's Tools, and Intimidation.":
                "Tienes competencia en Perspicacia e Intimidación, y con herramientas de herrero.",
            "<strong>War Pick Mastery: Sap</strong>": "<strong>Maestría con pico de guerra: Debilitar</strong>",
            }
    for english, spanish in expected.items():
        assert translate(english) == spanish, (english, translate(english))
    for foreign in ("The Spear", "Cat", "Calfur", "Tasha's Mind Whip", "You have proficiency in one skill."):
        assert translate(foreign) is None, foreign

    print(
            f"OK: {len(nouns)} nouns, {len(epithets)} epithets, {len(substances)} materials, "
            f"{len(worn)} described items"
            )


if __name__ == "__main__":
    _self_test()
