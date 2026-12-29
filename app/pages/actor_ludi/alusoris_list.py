"""Frontline for an Alusoris NonPlayer list."""

from __future__ import annotations

from typing import Any

from htmltools import Tag
from htmltools import div
from htmltools import tags
from starlette.requests import Request
from starlette.responses import Response

from AtlasActorLudi.AtlasAlusoris import summon_nonplayer_list
from app.choices import NONPLAYER_BACKGROUND_CHOICES
from app.choices import NONPLAYER_GUILD_CHOICES
from app.choices import RACE_CHOICES
from app.components.forms import notice
from app.components.shared import safe_str
from app.i18n import local
from app.i18n import t
from app.pages.actor_ludi.alusoris import nonplayer_path
from app.web import chosen
from app.web import page


LIST_SIZE = 5


def _entry(character: Any) -> Tag:
    identity = (character.race, character.char_class, character.background)
    return tags.a(
            {"href": local(nonplayer_path(character)), "data-summons": ""},
            tags.h2(safe_str(character.name)),
            tags.h3(safe_str(getattr(character, "title", ""))),
            tags.p(" · ".join(t(safe_str(part)) for part in identity)),
            )


async def show(request: Request) -> Response:
    """Five new NonPlayers; reloading the same address draws five more."""
    try:
        characters = summon_nonplayer_list(
                race=chosen(request, "race", RACE_CHOICES),
                guild=chosen(request, "guild", NONPLAYER_GUILD_CHOICES),
                background=chosen(request, "npc_background", NONPLAYER_BACKGROUND_CHOICES),
                count=LIST_SIZE,
                )
    except Exception as error:
        return page("NPC List", notice("NPC list generation failed", str(error)), status=500)
    query = f"?{request.url.query}" if request.url.query else ""
    return page(
            t("NPC List"),
            tags.h1(t("Legendary NPC List")),
            div({"class": "npc-list"}, *map(_entry, characters)),
            div(
                    {"class": "actions"},
                    tags.a(
                            {"class": "seal", "href": local(f"/npc-list{query}"), "data-summons": ""},
                            tags.span(t("Five more")),
                            ),
                    ),
            )


__all__ = (
        "LIST_SIZE",
        "show",
        )
