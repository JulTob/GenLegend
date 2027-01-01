"""Spanish for the Backstory and the character title.

Both are composed from random pieces (`AtlasEpica/Map_of_Stories.py` and
`AtlasEpica/Map_of_Titles.py`), so a finished block is parsed back into the
pieces that made it, and those are written again in Spanish.

`es/story.json` holds the grammar of the Backstory: for each token, its English
templates beside the Spanish ones (null: an invented name, kept as it is).
`es/story_titles.json` holds the vocabulary of titles. In the Spanish side:

    f Costa            a noun and its gender: m, f, mp, fp
    {nation} ~Libre~   an adjective that agrees with the noun beside it
    {kingdom:the}      with its article; also {weapon:a} and {background:pl}
    Mago|Magos         singular and plural
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path


_DATA = Path(__file__).parent / "es"
_STORY: dict[str, list[list[str | None]]] = json.loads(
        (_DATA / "story.json").read_text(encoding="utf-8")
        )
_TITLES: dict[str, dict[str, str]] = json.loads(
        (_DATA / "story_titles.json").read_text(encoding="utf-8")
        )

#-- Spanish agreement

_NOUN = re.compile(r"(mp|fp|m|f) (.+)", re.S)
_STRESSED_A = re.compile(
        r"(?:á|há|(?:agua|ala|alba|alma|arca|arma|ascua|aura|ave|hacha|hada|hambre)\b)",
        re.I,
        )
_THE = {"m": "el", "f": "la", "mp": "los", "fp": "las"}
_A = {"m": "un", "f": "una", "mp": "unos", "fp": "unas"}
_FEMININE = (("o", "a"), ("ón", "ona"), ("án", "ana"), ("ín", "ina"), ("or", "ora"))
_PLURAL = (("z", "ces"), ("ón", "ones"), ("án", "anes"), ("ín", "ines"), ("í", "íes"))
_SAME_IN_FEMININE = frozenset(("exterior", "superior", "inferior"))
_SAME_IN_PLURAL = frozenset(("rompehechizos",))
_PHRASE = frozenset("de del a en sin con para que rumbo presa".split())


def _with_article(articles: dict[str, str], gender: str | None, noun: str) -> str:
    if gender is None:
        return noun
    if gender == "f" and _STRESSED_A.match(noun):
        gender = "m"
    return f"{articles[gender]} {noun}"


def _agreeing(adjective: str, gender: str) -> str:
    masculine, _, feminine = adjective.partition("/")
    first, space, rest = masculine.partition(" ")
    if first in _PHRASE:
        return masculine
    if gender[0] == "f":
        if feminine:
            first, space, rest = feminine.partition(" ")
        elif first.lower() not in _SAME_IN_FEMININE:
            for ending, other in _FEMININE:
                if first.endswith(ending):
                    first = first.removesuffix(ending) + other
                    break
    if gender[-1] == "p" and first not in _SAME_IN_PLURAL:
        for ending, other in _PLURAL:
            if first.endswith(ending):
                first = first.removesuffix(ending) + other
                break
        else:
            first += "s" if first[-1] in "aeiouáéó" else "es"
    return first + space + rest


_CONTRACTION = re.compile(r"\b([Dd]e|[Aa]) el (?=\S)")
_BEFORE_EL = re.compile(r"\b(?:[Dd]e|[Aa]) $")
_SENTENCE = re.compile(r"(^|[^.][.!?] )([a-záéíóúñ])")


def contracted(text: str) -> str:
    return _CONTRACTION.sub(lambda m: "del " if m[1] == "de" else f"{m[1]}l ", text)


#-- Titles: "The {descriptor} {rank} {origin}"

_DESCRIPTORS = _TITLES["descriptors"]
_RANKS = _TITLES["ranks"]
_ORIGINS = _TITLES["origins"]
_NOUNS = _TITLES["nouns"]
_SMALL = frozenset(
        "a al con de del e el en la las lo los más no o para por que se sin su un una y".split()
        )
_ORIGIN_START = re.compile(r"(?:of|from|for)(?: the)? ")
_WORD = re.compile(r"[^\W\d_]+")
_LONGEST_TITLE = 120


def _capitalized(title: str) -> str:
    return _WORD.sub(
            lambda m: m[0] if m[0] in _SMALL else m[0][0].upper() + m[0][1:],
            title,
            )


def _splits(phrase: str) -> Iterator[tuple[str, str]]:
    cut = phrase.find(" ")
    while cut > 0:
        yield phrase[:cut], phrase[cut + 1:]
        cut = phrase.find(" ", cut + 1)


def _noun(noun: str) -> tuple[str, str]:
    gender, _, text = noun.partition(" ")
    return gender, text


def _of(noun: str) -> str:
    return f"de {_with_article(_THE, *_noun(noun))}"


def _possessor(owner: str) -> str | None:
    """The noun in "the king war" or "the king's war"."""
    for name in (owner, owner.removesuffix("s")):
        noun = _RANKS.get(name) or _NOUNS.get(name)
        if noun:
            return noun
    return None


def _described(phrase: str) -> tuple[str, str] | None:
    """A noun after its modifier, as in "crimson moon": gender and Spanish."""
    for modifier, name in _splits(phrase):
        noun = _NOUNS.get(name)
        if noun and modifier in _DESCRIPTORS:
            gender, text = _noun(noun)
            return gender, f"{text} {_agreeing(_DESCRIPTORS[modifier], gender)}"
    for modifier, name in _splits(phrase):
        noun = _NOUNS.get(name) or _RANKS.get(name)
        owner = _possessor(modifier)
        if noun and owner:
            gender, text = _noun(noun)
            return gender, f"{text} {_of(owner)}"
        if noun and modifier in _DESCRIPTORS:
            gender, text = _noun(noun)
            return gender, f"{text} {_agreeing(_DESCRIPTORS[modifier], gender)}"
    for ending in ("beard", "mine"):
        modifier = phrase.removesuffix(ending)
        if modifier != phrase and modifier in _DESCRIPTORS:
            gender, text = _noun(_NOUNS[ending])
            return gender, f"{text} {_agreeing(_DESCRIPTORS[modifier], gender)}"
    return None


def _origin(phrase: str) -> str | None:
    known = _ORIGINS.get(phrase)
    if known:
        return known
    start = _ORIGIN_START.match(phrase)
    if not start:
        return None
    rest = phrase[start.end():]
    before = "para" if phrase.startswith("for") else "de"

    marked = rest.removeprefix("mark of ")
    if marked != rest:
        noun = _NOUNS.get(marked.removeprefix("the "))
        return noun and f"{before} la marca {_of(noun)}"

    alone = _NOUNS.get(rest) or _RANKS.get(rest)
    found = _noun(alone) if alone else _described(rest)
    if found:
        return f"{before} {_with_article(_THE, *found)}"

    #-- "the crimson moon goblin clan"
    crew = rest.removesuffix(" clan")
    if crew != rest:
        modifier, moon, rank = crew.partition(" moon ")
        if moon and modifier in _DESCRIPTORS and rank in _RANKS:
            member = _noun(_RANKS[rank])[1]
            return f"{before} el clan {member} de la luna {_agreeing(_DESCRIPTORS[modifier], 'f')}"
    return None


def _ranked(phrase: str) -> tuple[str, str] | None:
    """A rank, alone or after its descriptor: gender and Spanish."""
    #-- A whole rank first: "high priest" is not a tall priest.
    if phrase in _RANKS:
        return _noun(_RANKS[phrase])
    for descriptor, rank in _splits(phrase):
        if descriptor in _DESCRIPTORS and rank in _RANKS:
            gender, text = _noun(_RANKS[rank])
            return gender, f"{text} {_agreeing(_DESCRIPTORS[descriptor], gender)}"
    return None


@lru_cache(maxsize=512)
def titled(title: str) -> str | None:
    if len(title) > _LONGEST_TITLE:
        return None
    phrase = " ".join(title.replace("'", "").replace("-", " ").lower().split())
    known = _TITLES["last_resort"].get(phrase)
    if known:
        return known
    name = phrase.removeprefix("the ")
    if name == phrase:
        return None

    found, origin = _ranked(name), ""
    if found is None:
        for ranked, rest in _splits(name):
            origin = _origin(rest)
            found = _ranked(ranked) if origin else None
            if found:
                gender = found[0]
                origin = " " + _agreeing(origin, gender)
                break
        else:
            return None
    gender, text = found
    whole = _capitalized(contracted(f"{_with_article(_THE, gender, text)}{origin}"))
    return whole[0].upper() + whole[1:]


#-- Backstory: templates with {tokens}, each token collapsed once

_TOKEN = re.compile(r"\{(\w+)(?::(\w+))?\}")
_PIECE = re.compile(r"(\{\w+(?::\w+)?\}|~[^~]+~)")
_SPACE = re.compile(r"\s+")
_FREE = frozenset(("name", "full_name", "hero"))
#-- A colon inside a name, as in "Minesh:Cixci", does not end it.
_FREE_END = re.compile(r"[.,;!?«»<>\"]|:(?!\w)")
_LONGEST_NAME = 100
#-- A Backstory has sentences and its heading starts like this, so a bare name is neither.
_HEADING = "The story of "
_STOP = re.compile(r"[.!?]")

#-- The generator stops after five passes and erases what it had not reached,
#   so any of these may be missing from a finished story.
_SENTENCES = frozenset(
        "Origin Outro GenericOrigin NobleOrigin SoldierOrigin WarlockOrigin "
        "MerchantOrigin Archetype Incident Learner".split()
        )
_ERASED = {
        "AcademicGoal": "comprender los misterios del mundo",
        "Academia": "f Academia",
        "academia": "f Academia",
        "background": "viajero|Viajeros",
        "fantasy_name": "tierras sin nombre",
        "heroic_class": "aventurero|Aventureros",
        "hometown": "su hogar",
        "kingdom": "m Reino",
        "fantasy_full_name": "local",
        "metal": "metal",
        "nation": "m Reino",
        "noble_house": "sus mayores",
        "organization": "f Orden",
        "season": "antaño",
        "species": "desconocida",
        "tech": "mp ingenios",
        "technology": "f técnica",
        "weapon": "f arma",
        }

_Parts = tuple[tuple[bool, str], ...]
_Found = dict[str, "str | _Option"]


class _Option:
    """One template of a token: what to look for, and how to write it."""

    __slots__ = ("english", "parts", "gender", "spanish")

    def __init__(self, english: str, spanish: str | None) -> None:
        self.english = english
        #-- Spaces are ignored: the generator doubles some and loses others.
        self.parts: _Parts = tuple(
                (is_token, piece)
                for is_token, piece in (
                        (index % 2 == 1, _SPACE.sub("", piece))
                        for index, piece in enumerate(re.split(r"\{(\w+)\}", english))
                        )
                if piece
                )
        noun = _NOUN.fullmatch(spanish) if spanish else None
        self.gender = noun[1] if noun else None
        self.spanish = None if spanish is None else tuple(
                piece for piece in _PIECE.split(noun[2] if noun else spanish) if piece
                )


#-- Longest first, so "Clans" is not read as "Clan".
_GRAMMAR: dict[str, tuple[_Option, ...]] = {
        token: tuple(
                _Option(english, spanish)
                for english, spanish in sorted(rows, key=lambda row: -len(row[0]))
                )
        for token, rows in _STORY.items()
        }
_ERASED_OPTIONS = {token: _Option("", spanish) for token, spanish in _ERASED.items()}


def _read(text: str, parts: _Parts, at: int, found: _Found) -> Iterator[tuple[int, _Found]]:
    """Every way of reading `parts` in `text` from `at`."""
    if not parts:
        yield at, found
        return
    is_token, piece = parts[0]
    rest = parts[1:]
    if not is_token:
        if text.startswith(piece, at):
            yield from _read(text, rest, at + len(piece), found)
        return
    for end, more in _read_token(text, piece, rest, at, found):
        yield from _read(text, rest, end, more)


def _read_token(
        text: str,
        token: str,
        rest: _Parts,
        at: int,
        found: _Found,
        ) -> Iterator[tuple[int, _Found]]:
    chosen = found.get(token)
    if token in _FREE:
        if chosen:
            if text.startswith(chosen, at):
                yield at + len(chosen), found
        else:
            for end in _name_ends(text, rest, at):
                yield end, {**found, token: text[at:end]}
    elif chosen:
        yield from _read(text, chosen.parts, at, found)
    else:
        for option in _GRAMMAR[token]:
            for end, more in _read(text, option.parts, at, found):
                yield end, {**more, token: option}
    if token not in _SENTENCES:
        yield at, found


def _name_ends(text: str, rest: _Parts, at: int) -> Iterator[int]:
    stop = _FREE_END.search(text, at)
    limit = min(stop.start() if stop else len(text), at + _LONGEST_NAME)
    if not rest:
        yield from range(limit, at, -1)
    elif rest[0][0]:
        yield from range(at + 1, limit + 1)
    else:
        literal = rest[0][1]
        end = text.find(literal, at + 1, limit + len(literal))
        while end > 0:
            yield end
            end = text.find(literal, end + 1, limit + len(literal))


def _verbatim(token: str, found: _Found) -> str:
    """An invented name, as the generator wrote it."""
    option = found.get(token)
    if option is None:
        return ""
    return _TOKEN.sub(lambda m: _verbatim(m[1], found), option.english)


def _written(option: _Option, found: _Found) -> tuple[str | None, str]:
    """An option in Spanish, with its gender when it is a noun."""
    gender = option.gender
    written: list[str] = []
    for piece in option.spanish or ():
        token = _TOKEN.fullmatch(piece)
        if token:
            its_gender, piece = _value(token[1], token[2], found)
            gender = gender or its_gender
            if token[1] == "hero" and piece.startswith("El ") and _BEFORE_EL.search("".join(written)):
                #-- "de El Gigante" is said "del Gigante".
                written[-1], piece = f"{written[-1][:-1]}l ", piece[3:]
        written.append(piece)
    return gender, "".join(
            _agreeing(piece[1:-1], gender or "m") if piece[0] == "~" else piece
            for piece in written
            if piece
            )


def _value(token: str, form: str | None, found: _Found) -> tuple[str | None, str]:
    if token in _FREE:
        name = (
                found.get(token)
                or found.get("name")
                or found.get("full_name")
                or found.get("hero")
                or "esta alma errante"
                )
        return None, titled(name) or name if token == "hero" else name
    option = found.get(token) or _ERASED_OPTIONS.get(token)
    if option is None:
        return None, ""
    if option.spanish is None:
        return None, _verbatim(token, found)
    gender, text = _written(option, found)
    if form == "the":
        text = _with_article(_THE, gender, text)
    elif form == "a":
        text = _with_article(_A, gender, text)
    singular, _, plural = text.partition("|")
    return gender, plural if form == "pl" else singular


def _story(block: str) -> str | None:
    if not block.startswith(_HEADING) and not _STOP.search(block):
        return None
    words = [(match.start(), match.group()) for match in re.finditer(r"\S+", block)]
    text = "".join(word for _, word in words)
    for option in _GRAMMAR["Block"]:
        for end, found in _read(text, option.parts, 0, {}):
            if end < len(text):
                continue
            #-- Names were read without their spaces.
            for token in _FREE & found.keys():
                found[token] = _spaced(found[token], block)
            spanish = contracted(_SPACE.sub(" ", _written(option, found)[1]).strip())
            return _SENTENCE.sub(lambda m: m[1] + m[2].upper(), spanish)
    return None


def _spaced(name: str, block: str) -> str:
    match = re.search(r"\s*".join(map(re.escape, name)), block)
    return match[0] if match else name


def translate(block: str) -> str | None:
    """A Backstory or title block in Spanish, or None when it is neither."""
    return titled(block) or _story(block)


if __name__ == "__main__":
    for source, expected in (
            ("The Giant", "El Gigante"),
            ("The Crimson Hydra", "La Hidra Carmesí"),
            ("The Timeless Writer", "El Escritor Intemporal"),
            ("The Oracle Of The Wight Flame", "El Oráculo de la Llama del Tumulario"),
            ("The Hawk For Hire", "El Gavilán a Sueldo"),
            ("The Druid Of The King's Will", "El Druida de la Voluntad del Rey"),
            ("The Quiet", "La Voz Callada"),
            ("The story of The Giant", "La historia del Gigante"),
            ("The story of The Crimson Hydra", "La historia de La Hidra Carmesí"),
            ("A block of somebody else.", None),
            ("Rope", None),
            ):
        assert translate(source) == expected, (source, translate(source))

    #-- One person, several readings: erased tokens, lost spaces, a spaced name.
    told = translate(
            "Lord Maheyal worked hard to reach The Druid Institution. Now Maheyal must "
            "work harder still to become not just a Druid, but a legend Maheyal joined "
            "the Druid Institution to understand the hieroglyphs of an ancient "
            "civilization found in Wind. The tests were difficult, but Maheyal learned "
            "from every failure.Thus the tale begins: what do you want to do now?"
            )
    assert told and told.startswith("Lord Maheyal trabajó con ahínco"), told
    assert "la Institución de Druidas" in told and "hallados en Wind." in told, told

    told = translate(
            "Abandoning the High 's Protectors and adopting the title of The Cosmos "
            "Skyrider, Cocona now strikes alone, ready to be the deadly weapon the High "
            "Clans needs. But Cocona is also trying to replace the stolen memories with "
            "ones of new making. But whatever happens, Cocona is sure to find adventures."
            )
    assert told and "los Protectores de los Altos Clanes" in told, told
    print("es_story self-test OK")
