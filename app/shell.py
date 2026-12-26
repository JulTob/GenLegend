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

FONTS_URL = "https://fonts.googleapis.com/css2?" + "&".join(
        f"family={family}"
        for family in (
            "Cinzel:wght@600",
            "Eagle+Lake",
            "IM+Fell+DW+Pica:ital@0;1",
            "IM+Fell+DW+Pica+SC",
            "IM+Fell+Double+Pica+SC",
            "IM+Fell+English+SC",
            "IM+Fell+French+Canon+SC",
            "IM+Fell+Great+Primer:ital@0;1",
            "IM+Fell+Great+Primer+SC",
            "Grenze+Gotisch:wght@500",
            "Manufacturing+Consent",
            "Spectral+SC:wght@400;600;700",
            "UnifrakturMaguntia",
            )
        ) + "&display=swap"

#-- The Fell types' old-style 1 reads as a capital I, so "12" looks like "I2".
#-- This face carries figures only and stands first in their stacks.
FIGURES_URL = "https://fonts.googleapis.com/css2?family=Spectral:ital@0;1&text=0123456789%2B&display=swap"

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
            tags.link(rel="preconnect", href="https://fonts.googleapis.com"),
            tags.link(rel="preconnect", href="https://fonts.gstatic.com", crossorigin=""),
            tags.link(rel="stylesheet", href=FONTS_URL),
            tags.link(rel="stylesheet", href=FIGURES_URL),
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
