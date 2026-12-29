"""The document surrounding every Atlas frontline."""

from __future__ import annotations

from pathlib import Path

from htmltools import Tag
from htmltools import tags

from app.components.loader import STATUS_LINES
from app.components.loader import guild_emblem
from app.components.loader import loader_panel
from app.i18n import language
from app.i18n import local
from app.i18n import other_language
from app.i18n import t
from app.publish_scope import PLAYER_ONLY_PUBLISH


STATIC_PATH = Path(__file__).resolve().parent / "static"

NAVIGATION = (
        ("Home", "/"),
        ("Character", "/character"),
        )
PARKED_NAVIGATION = (
        ("NPC", "/npc"),
        ("NPC List", "/npc-list"),
        ("DM", "/dm"),
        )

SCRIPTS = (
        "js/frontline.js",
        "js/masonry.js",
        "js/eldritch.js",
        )


def static_url(name: str) -> str:
    """A static address that changes whenever the file does."""
    return f"/static/{name}?v={int((STATIC_PATH / name).stat().st_mtime)}"


def _head(title: str) -> Tag:
    return tags.head(
            tags.meta(charset="utf-8"),
            tags.meta(name="viewport", content="width=device-width, initial-scale=1"),
            tags.title(title),
            tags.link(rel="alternate", hreflang=other_language()[0], href=other_language()[2]),
            tags.link(rel="icon", type="image/svg+xml", href=static_url("img/wax.svg")),
            tags.link(rel="stylesheet", href=static_url("fonts.css")),
            tags.link(rel="stylesheet", href=static_url("style.css")),
            *(tags.script(src=static_url(name), defer="") for name in SCRIPTS),
            )


def _header() -> Tag:
    code, name, address = other_language()
    links = NAVIGATION if PLAYER_ONLY_PUBLISH else NAVIGATION + PARKED_NAVIGATION
    return tags.header(
            {"class": "masthead"},
            tags.a({"class": "wordmark", "href": local("/")}, "Gen Legend"),
            tags.nav(
                    {"aria-label": t("Main")},
                    *(
                        tags.a(
                                {"href": local(path)},
                                {} if path == "/" else {"data-summons": ""},
                                t(label),
                                )
                        for label, path in links
                        ),
                    tags.a({"href": address, "hreflang": code, "lang": code}, name),
                    ),
            )


def _footer() -> Tag:
    def away(label: str, address: str) -> Tag:
        return tags.a(label, href=address, target="_blank", rel="noopener")

    return tags.footer(
            {"class": "colophon"},
            away(t("About Us"), "https://github.com/JulTob/DnD#readme"),
            away("Lore Wiki", "https://github.com/JulTob/DnD/wiki"),
            tags.span(t("By"), " ", away("Julio Toboso", "https://github.com/JulTob")),
            #-- CC-BY-4.0 asks for this statement word for word, so it stays in English.
            tags.p(
                    {"class": "attribution"},
                    tags.span(
                            {"lang": "en"},
                            "This work includes material from the System Reference Document 5.2 "
                            "(“SRD 5.2”) by Wizards of the Coast LLC, available at ",
                            away("https://www.dndbeyond.com/srd", "https://www.dndbeyond.com/srd"),
                            ". The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 "
                            "International License, available at ",
                            away(
                                    "https://creativecommons.org/licenses/by/4.0/legalcode",
                                    "https://creativecommons.org/licenses/by/4.0/legalcode",
                                    ),
                            ".",
                            ),
                    " ",
                    t("Some of that material is modified here, and translated in the Spanish pages."),
                    ),
            )


def render_page(title: str, *content, guild: str | None = None) -> str:
    """The whole document for one page; a Guild lends it its emblem."""
    document = tags.html(
            {"lang": language()},
            _head(f"{title} · Gen Legend"),
            tags.body(
                    {"data-guild": guild} if guild else {},
                    loader_panel(tuple(map(t, STATUS_LINES))),
                    guild_emblem(guild) if guild else None,
                    _header(),
                    tags.main({"class": "leaf"}, *content),
                    _footer(),
                    ),
            )
    return f"<!DOCTYPE html>\n{document}"


__all__ = (
        "render_page",
        "static_url",
        )
