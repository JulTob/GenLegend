"""The site in other languages.

English is the source. Any address under `/es` is the same page, and the same
Character, shown in Spanish: generation never sees the language, only the
finished markup is looked up, block by block, in `app/i18n/es/*.json`.

A catalogue key is the inner HTML of one block, inline tags without attributes
and numbers folded to {0}, {1}... A key may also hold slots for the values that
change from one Character to the next (`es_templates`). Text the generator
composes from random pieces cannot be listed, so `es_story`, `es_items`
and `es_npc` translate it by pattern. What is left is tried piece by piece, and a block
nobody knows stays in English, with a debug line in this module's log.

The catalogue is read once and every lookup is cached for the life of the
process: restart the server after editing it. The caches hold Spanish only, so
a third language would need the language in their keys.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from contextvars import ContextVar
from functools import lru_cache
from html import escape
from html import unescape
from pathlib import Path
from urllib.parse import quote

from htmltools import HTML
from htmltools import Tag


ENGLISH = "en"
SPANISH = "es"

_log = logging.getLogger(__name__)

_language: ContextVar[str] = ContextVar("language", default=ENGLISH)
_path: ContextVar[str] = ContextVar("path", default="/")

#-- Tags that end a block. Everything else is part of the sentence around it.
_BLOCK_TAGS = (
        "p li h1 h2 h3 h4 h5 td th dt dd div blockquote pre table ul ol dl tr "
        "tbody thead section br".split()
        )
_BLOCK_TAG = re.compile(rf"(</?(?:{'|'.join(_BLOCK_TAGS)})(?=[\s/>])[^>]*>)", re.I)
_TAG = re.compile(r"(</?[A-Za-z][^>]*>)")
_TAG_NAME = re.compile(r"</?([A-Za-z][\w-]*)")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_WORD = re.compile(r"[A-Za-z]{2}")
_MARK = re.compile(r"(</?[\w-]+>)")

#-- Where a block nobody knows as a whole may be taken apart.
_WRAPPED = re.compile(r"((?:</?[\w-]+>\s*)*)(.*?)([.:]?(?:\s*</?[\w-]+>)*)", re.S)
_SENTENCE_END = re.compile(
        r"(?:(?<=[.!?])|(?<=[.!?]</b>)|(?<=[.!?]</i>)|(?<=[.!?]</em>)|(?<=[.!?]</strong>)) (?=[A-Z<])"
        )
_CACHED_BLOCKS = 8192


class Language_Prefix:
    """Serve `/es/...` as `/...`, remembering the language for the response."""

    def __init__(self, wrapped_app: Callable) -> None:
        self.wrapped_app = wrapped_app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http":
            path, language = scope["path"], ENGLISH
            if path == "/es" or path.startswith("/es/"):
                language = SPANISH
                #-- As the root path, `/es` stays in any redirect the router makes.
                scope = {
                        **scope,
                        "path": "/es/" if path == "/es" else path,
                        "root_path": "/es",
                        "raw_path": _without_prefix(scope.get("raw_path"), path),
                        }
            _language.set(language)
            address = scope.get("raw_path", scope["path"].encode()).decode("latin-1").split("?")[0]
            query = scope.get("query_string", b"").decode("latin-1")
            _path.set(f"{address}?{query}" if query else address)
        await self.wrapped_app(scope, receive, send)


def _without_prefix(raw: bytes | None, path: str) -> bytes:
    """The address as sent, minus `/es`, which may itself come encoded."""
    if raw is None or not raw.startswith(b"/es"):
        raw = quote(path).encode()
    return raw[3:] or b"/"


def language() -> str:
    return _language.get()


def local(path: str) -> str:
    """An internal address, kept in the reader's language."""
    return f"/es{path}" if _language.get() == SPANISH else path


def other_language() -> tuple[str, str, str]:
    """The same page in the other language: code, name, address."""
    if _language.get() == SPANISH:
        return ENGLISH, "English", _path.get()
    return SPANISH, "Español", f"/es{_path.get()}"


@lru_cache(maxsize=1)
def _catalogue() -> dict[str, str]:
    known: dict[str, str] = {}
    folder = Path(__file__).parent / "es"
    for file in (
            folder / "spells.json",
            *sorted(folder.glob("[0-9]*.json")),
            folder / "templates.json",
            folder / "ui.json",
            ):
        known.update(json.loads(file.read_text(encoding="utf-8")))
    return known


@lru_cache(maxsize=1)
def _entries():
    """The catalogue, able to fill the slots of its templates."""
    from app.i18n.es_items import DAMAGE
    from app.i18n.es_items import SKILLS
    from app.i18n.es_templates import Entries

    slots = json.loads((Path(__file__).parent / "es" / "slots.json").read_text(encoding="utf-8"))
    pools = {"skill": Entries(SKILLS, {}), "damage": Entries(DAMAGE, {})}
    for name, values in slots.items():
        pools[name] = Entries(values, pools)
    return Entries(_catalogue(), pools)


@lru_cache(maxsize=1)
def _composers() -> tuple[Callable[[str], str | None], ...]:
    from app.i18n import es_items
    from app.i18n import es_npc
    from app.i18n import es_story

    return (es_story.translate, es_items.translate, es_npc.translate)


def _fold(block: str) -> tuple[str, list[str]]:
    numbers: list[str] = []

    def take(match: re.Match) -> str:
        numbers.append(match.group())
        return f"{{{len(numbers) - 1}}}"

    return _NUMBER.sub(take, block), numbers


@lru_cache(maxsize=_CACHED_BLOCKS)
def _spanish(block: str) -> str | None:
    """One block in Spanish, or None when nobody knows it."""
    key, numbers = _fold(block)
    found = _entries().get(key)
    if found is not None:
        for index, number in enumerate(numbers):
            found = found.replace(f"{{{index}}}", number)
        return found
    for compose in _composers():
        found = compose(block)
        if found is not None:
            return found
    return _by_pieces(block)


def _by_pieces(block: str) -> str | None:
    """A block taken apart, when every piece of it is known."""
    before, inside, after = _WRAPPED.fullmatch(block).groups()
    if before or after:
        found = _spanish(inside) if _WORD.search(inside) else None
        if found is not None:
            return f"{before}{found}{after}"

    for pieces, link in ((block.split(" · "), " · "), (_SENTENCE_END.split(block), " ")):
        if len(pieces) == 1:
            continue
        translated = []
        for piece in pieces:
            found = _spanish(piece) if _WORD.search(_MARK.sub("", piece)) else piece
            if found is None:
                break
            translated.append(found)
        else:
            return link.join(translated)
    return None


def t(text: str) -> str:
    """Interface text in the reader's language."""
    if _language.get() == ENGLISH:
        return text
    return _spanish(text) or text


def localized(markup) -> HTML:
    """Finished sheet markup in the reader's language."""
    if _language.get() == ENGLISH:
        return HTML(str(markup))

    #-- A sheet is plain tags, so htmltools need not look for widgets to expand.
    source = str(markup.get_html_string() if isinstance(markup, Tag) else markup)

    pieces = _BLOCK_TAG.split(source)
    pieces[::2] = [run and _translated_run(run) for run in pieces[::2]]
    return HTML("".join(pieces))


@lru_cache(maxsize=_CACHED_BLOCKS)
def _translated_run(source: str) -> str:
    """The text between two block tags, with its inline tags kept."""
    run = _TAG.split(source)
    if not any(_WORD.search(text) for text in run[::2]):
        return source

    originals: dict[str, list[str]] = {}
    plain: list[str] = []
    for piece in run:
        name = _TAG_NAME.match(piece)
        if name:
            bare = f"</{name.group(1)}>" if piece.startswith("</") else f"<{name.group(1)}>"
            originals.setdefault(bare, []).append(piece)
            plain.append(bare)
        else:
            plain.append(unescape(piece))
    found = _spanish(re.sub(r"\s+", " ", "".join(plain)).strip())
    if found is None:
        _log.debug("No Spanish for: %s", source)
        return source

    #-- Give the inline tags their attributes back, in order.
    return "".join(
            (originals[piece].pop(0) if originals.get(piece) else piece)
            if _MARK.fullmatch(piece)
            else escape(piece, quote=False)
            for piece in _MARK.split(found)
            )


__all__ = (
        "Language_Prefix",
        "language",
        "local",
        "localized",
        "other_language",
        "t",
        )
