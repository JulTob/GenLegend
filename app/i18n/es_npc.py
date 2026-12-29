"""Castellano for the sheet of a NonPlayer.

Its Maps glue entries together with `+` and `join`: attacks, senses and lairs
come as one long block of `<b>Name:</b> <i>text</i>` pieces. A block is taken
apart at its tags and each piece is looked up by itself, in `es/npc.json` or in
the rest of the catalogue; a block with an unknown piece stays in English.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from app.i18n.es_items import DAMAGE
from app.i18n.es_items import damage_property
from app.i18n.es_story import titled
from app.i18n.es_templates import Entries


_POOLS: dict[str, dict[str, str]] = json.loads(
        (Path(__file__).parent / "es" / "npc.json").read_text(encoding="utf-8")
        )
_WEAPONS = {
        **json.loads((Path(__file__).parent / "es" / "items.json").read_text(encoding="utf-8"))["weapons"],
        **_POOLS["weapons"],
        }

_MARK = re.compile(r"(</?[\w-]+>)")
_WORD = re.compile(r"[A-Za-z]{2}")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_DAMAGE = "|".join(DAMAGE)
_DAMAGE_LINE = re.compile(rf"(\d+(?:d\d+)?(?:[+-]\d+)?) ({_DAMAGE})(?:, (.+?)|\.)?", re.S)
_REACH = re.compile(r"(\d+/\d+)(?: (thrown))?(?: range)?(?=[,. ]|$)")
_FORGED = re.compile(rf"({_DAMAGE}) (.+)")
_NONMAGICAL = re.compile(
        r"bludgeoning, piercing, and slashing from nonmagical attacks( that aren't silvered)?"
        )
_FRAMED = re.compile(r"Your DM Character is (.+?)(?:, (The .+?))?(?: — (.+))?\.")
_TAGGED = re.compile(r"(?:([A-Z][a-z]+(?:, [A-Z][a-z]+)*) · )?Tags: (.+)")


@lru_cache(maxsize=1)
def _entries() -> Entries:
    pools = {
            "damage": Entries(DAMAGE, {}),
            "condition": Entries(_POOLS["conditions"], {}),
            "save": Entries(_POOLS["saves"], {}),
            }
    return Entries({**_POOLS["creatures"], **_POOLS["texts"]}, pools)


def _known(text: str) -> str | None:
    """A text of the NonPlayer catalogue, its numbers put back."""
    numbers: list[str] = []

    def take(match: re.Match) -> str:
        numbers.append(match.group())
        return f"{{{len(numbers) - 1}}}"

    found = _entries().get(_NUMBER.sub(take, text))
    if found is not None:
        for index, number in enumerate(numbers):
            found = found.replace(f"{{{index}}}", number)
    return found


def _weapon(text: str) -> str | None:
    """"Cold Shortbow", or the plain weapon: "Arco corto de frío"."""
    plain = _WEAPONS.get(text)
    if plain:
        return plain
    forged = _FORGED.fullmatch(text)
    weapon = forged and _WEAPONS.get(forged[2])
    return weapon and f"{weapon} ({DAMAGE[forged[1]]})"


def _damage_line(text: str) -> str | None:
    """"3d6+1 Cold, 80/320 range, Ammunition, two handed." and what a hit does."""
    from app.i18n import _spanish

    found = _DAMAGE_LINE.fullmatch(text)
    if not found:
        return None
    line, rest = [f"{found[1]} {DAMAGE[found[2]]}"], (found[3] or "").strip()
    while rest and rest != ".":
        reach = _REACH.match(rest)
        if reach:
            line.append(f"alcance {reach[1]}{' (arrojadiza)' if reach[2] else ''}")
            rest = rest[reach.end():]
        else:
            head = re.match(r"[A-Za-z]+(?:[ -][Hh]anded)?(?=[,.]|\s|$)", rest)
            known = head and damage_property(head[0].replace(" ", "-").title())
            if not known:
                break
            line.append(known)
            rest = rest[head.end():]
        rest = rest.lstrip(",. ")
    said = ", ".join(line) + "."
    if not rest.strip(". "):
        return said
    effect = _spanish(rest)
    return effect and f"{said} {effect}"


def _damage_list(text: str) -> str | None:
    """"cold fire" or "Exhaustion Frightened", as resistances are listed."""
    conditions = [_POOLS["conditions"].get(word) for word in text.split()]
    if conditions and all(conditions):
        return ", ".join(conditions)

    names = []
    silvered = _NONMAGICAL.search(text)
    if silvered:
        text = text[:silvered.start()] + text[silvered.end():]
    for word in text.replace(",", " ").split():
        if word.title() not in DAMAGE or not word.islower():
            return None
        names.append(DAMAGE[word.title()].removeprefix("de "))
    if silvered:
        names.append(
                "contundente, perforante y cortante de ataques no mágicos"
                + (" que no sean de plata" if silvered[1] else "")
                )
    return ", ".join(names) or None


def _tags(text: str) -> str | None:
    """"Defense, Support · Tags: fighter"."""
    found = _TAGGED.fullmatch(text)
    lists = [found[1], found[2]] if found else [text]
    said = []
    for names in lists:
        if names is None:
            continue
        words = [_POOLS["tags"].get(name) for name in names.split(", ")]
        if not all(words):
            return None
        said.append(", ".join(words))
    if found:
        said[-1] = f"Etiquetas: {said[-1]}"
    return " · ".join(said)


def _paired(text: str) -> str | None:
    """"Goblin: Goblin", a species and its lineage."""
    from app.i18n import _spanish

    first, colon, second = text.partition(": ")
    if not colon or len(text) > 60:
        return None
    names = [_POOLS["creatures"].get(name) or _spanish(name) for name in (first, second)]
    return ": ".join(names) if all(names) else None


def _mood(text: str) -> str | None:
    """A trait after the word that sums it up: "Absurdist I have a joke for..."."""
    from app.i18n import _spanish

    for gap in re.finditer(r" (?=[A-Z{])", text[:120]):
        mood = _POOLS["texts"].get(text[:gap.start()])
        rest = mood and _spanish(text[gap.end():])
        if rest:
            return f"{mood.rstrip('.')}. {rest}"
    return None


def _calling(text: str) -> str | None:
    """"High Elf Wizard Sage", a species, a Guild and a Background, read apart."""
    from app.i18n import _spanish

    words = text.split()
    for end in range(len(words), 0, -1):
        first = " ".join(words[:end])
        name = _POOLS["creatures"].get(first) or _spanish(first)
        rest = name and (_calling(" ".join(words[end:])) if end < len(words) else "")
        if rest is not None and name:
            return f"{name} · {rest}" if rest else name
    return None


def _framed(text: str) -> str | None:
    """The DM Companion's "Your DM Character is Alaxandar, The Green — Elf Druid Guide."."""
    found = _FRAMED.fullmatch(text)
    if not found:
        return None
    name, title, calling = found.groups()
    said = f"Tu personaje del DM es {name}"
    if title:
        spanish = titled(title) or title
        said += f", {spanish[0].lower()}{spanish[1:]}"
    if calling:
        known = _calling(calling)
        if known is None:
            return None
        said += f" ({known})"
    return f"{said}."


def _trait(text: str) -> str | None:
    """"Trait: I would rather observe than meddle.", on a face of a scene."""
    from app.i18n import _spanish

    trait = text.removeprefix("Trait: ")
    spanish = _spanish(trait) if trait != text else None
    return spanish and f"Rasgo: {spanish}"


def translate(block: str) -> str | None:
    """A block of a NonPlayer sheet in Spanish, or None when a piece is unknown."""
    from app.i18n import _spanish

    if not _MARK.search(block):
        colon = ":" if block.endswith(":") else ""
        weapon = _weapon(block.removesuffix(":"))
        return (
                _known(block)
                or (weapon and weapon + colon)
                or _damage_line(block)
                or _damage_list(block)
                or _tags(block)
                or _paired(block)
                or _framed(block)
                or _trait(block)
                or _mood(block)
                )

    said = []
    for piece in _MARK.split(block):
        text = piece.strip()
        if _MARK.fullmatch(piece) or not _WORD.search(text):
            said.append(piece)
            continue
        spanish = _spanish(text)
        if spanish is None:
            return None
        start = len(piece) - len(piece.lstrip())
        said.append(piece[:start] + spanish + piece[start + len(text):])
    return "".join(said)


__all__ = (
        "translate",
        )
