"""Catalogue entries with holes in them.

Most sentences on a sheet are fixed, but some carry a value drawn for one
Character: a name, an ability, a list of spells. Their keys hold a slot there,
and so does the Spanish side:

    {name}           the Character's own name, copied as it is
    {title}          the title they are known by, said in Spanish
    {race}           a species, which the Spanish side may leave out
    {term} {terms}   anything the catalogue already knows by itself, or a list
    {damage} ...     a value of the pool with that name in `es/slots.json`
    {damage2}        a second value of the same pool

A pool may be built from other pools, as long as those come first in the file.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from app.i18n.es_items import joined
from app.i18n.es_story import contracted
from app.i18n.es_story import titled


_SLOT = re.compile(r"\{([a-z]+)(\d*)\}")
_OPEN = {
        #-- Letters of any script, with their marks, apostrophes, hyphens and spaces,
        #-- and the colon inside "Centir:X".
        "name": r"[^\W\d_](?:[^\d<>{}\",;:!?]|:(?=\w))*?",
        "title": r"[A-Z][^\d<>{}\".,;:!?]*?",
        "race": r"[A-Z][\w' -]*?",
        "term": r"[^<>{}.]+?",
        "terms": r"[^<>{}.]+?",
        }
_ARTICLE = re.compile(r"(El|La|Los|Las) ")
_SEPARATOR = re.compile(r"(, and | and |, )")


def _fixed_length(entry: tuple[str, str]) -> int:
    return -len(_SLOT.sub("", entry[0]))


class Entries:
    """English to Spanish, for fixed texts and for those with slots."""

    def __init__(self, entries: Mapping[str, str], pools: Mapping[str, Entries]) -> None:
        self.entries = entries
        self._pools = pools
        self._templates = [
                #-- The longest fixed piece rules most templates out without a regex.
                (max(_SLOT.split(english)[::3], key=len), self._reader(english), spanish)
                #-- The one that says most comes first: "{term} on yourself" before "{term}".
                for english, spanish in sorted(entries.items(), key=_fixed_length)
                if _SLOT.search(english)
                ]

    def get(self, text: str) -> str | None:
        found = self._term(text)
        if found is not None:
            return found
        for fixed, reader, spanish in self._templates:
            match = reader.fullmatch(text) if fixed in text else None
            if match:
                values = match.groupdict()
                return contracted(
                        _SLOT.sub(lambda m: self._placed(m, values[m[1] + m[2]]), spanish)
                        )
        return None

    def any_of(self) -> str:
        """A pattern for every text of this pool."""
        longest_first = sorted(self.entries, key=len, reverse=True)
        return "|".join(self._pattern(english, captured=False) for english in longest_first)

    def _reader(self, english: str) -> re.Pattern:
        return re.compile(self._pattern(english, captured=True))

    def _pattern(self, english: str, captured: bool) -> str:
        pattern, at, seen = "", 0, set()
        for slot in _SLOT.finditer(english):
            pattern += re.escape(english[at:slot.start()])
            at = slot.end()
            label = slot[1] + slot[2]
            if captured and label in seen:
                pattern += f"(?P={label})"
                continue
            seen.add(label)
            values = _OPEN.get(slot[1]) or self._pools[slot[1]].any_of()
            pattern += f"(?P<{label}>{values})" if captured else f"(?:{values})"
        return pattern + re.escape(english[at:])

    def _placed(self, slot: re.Match, text: str) -> str:
        found = self._value(slot[1], text)
        opens = slot.string[:slot.start()].rstrip()[-1:] in ("", ".", "!", "?", ":")
        #-- "La Hidra" opens a sentence, but in the middle of one it is "la Hidra".
        return found if slot[1] != "title" or opens else _ARTICLE.sub(lambda m: m[0].lower(), found)

    def _value(self, slot: str, text: str) -> str:
        if slot == "name":
            return text
        if slot == "title":
            return titled(text) or text
        if slot == "term":
            return self._term(text) or text
        if slot == "terms":
            return self._terms(text)
        return self._pools[slot].get(text) or text

    def _term(self, text: str) -> str | None:
        """A name with an entry of its own, which may be a heading: "Parry."."""
        found = self.entries.get(text)
        if found is None:
            found = self.entries.get(f"{text}.")
            return found and found.removesuffix(".")
        return found

    def _terms(self, text: str) -> str:
        pieces = _SEPARATOR.split(text)
        names: list[str] = []
        at = 0
        while at < len(pieces):
            #-- "Bait and Switch" is one name, so the longest known one wins.
            for end in range(len(pieces), at, -2):
                name = "".join(pieces[at:end])
                spanish = self._term(name)
                if spanish or end == at + 1:
                    names.append(spanish or name)
                    linked = at > 0 and pieces[at - 1] != ", "
                    at = end + 1
                    break
        return joined(names) if linked else ", ".join(names)
