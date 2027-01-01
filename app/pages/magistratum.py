"""Frontline for the Dungeon Master Companion.

A session's address names its DM Character: `/dm/<level>/<seed>` for one the
Companion generated, `/dm/npc/<Race>/<Class>/<Background>/<level>/<seed>` for
one imported from a sheet. `?scene=3` draws the third inspiration card on top.
"""

from __future__ import annotations

from typing import Any

from htmltools import Tag
from htmltools import div
from htmltools import tags
from starlette.requests import Request
from starlette.responses import Response

from AtlasActorLudi.AtlasAlusoris import nonplayer_hash
from AtlasMagistratum import bind_dm_character
from AtlasMagistratum import briefing_for
from AtlasMagistratum import dm_session_hash
from AtlasMagistratum import draw_inspiration
from AtlasMagistratum import parse_npc_or_dm_path
from app.components.forms import notice
from app.components.forms import seal_button
from app.i18n import local
from app.i18n import localized
from app.i18n import t
from app.pages.actor_ludi.alusoris import nonplayer_path
from app.pages.actor_ludi.alusoris import summon_from
from app.web import go_to
from app.web import level_from
from app.web import page
from app.web import raw_path


DEFAULT_LEVEL = 5

LEDE = (
        "Set a DM Character — Area and Lair lock from their Tags. They may be a "
        "villain, a Quest Master, a contested guardian, or another role you "
        "choose. Generate one inspiration card at a time. Presentation only; "
        "the table owns the rest."
        )


def _controls(level: int = DEFAULT_LEVEL) -> Tag:
    return div(
            tags.h1(t("Dungeon Master Companion")),
            tags.p({"class": "lede"}, t(LEDE)),
            tags.form(
                    {"class": "inscription", "action": local("/dm"), "data-summons": ""},
                    tags.input(type="hidden", name="new", value="1"),
                    div(
                            {"class": "field"},
                            tags.label(t("DM Character level"), for_="level"),
                            tags.input(id="level", name="level", type="number", min=1, max=20, value=level),
                            ),
                    seal_button("Summon DM Character"),
                    ),
            tags.form(
                    {"class": "inscription", "action": local("/dm"), "data-summons": ""},
                    div(
                            {"class": "field"},
                            tags.label(t("Import DM Character from NPC URL"), for_="import"),
                            tags.input(
                                    id="import",
                                    name="import",
                                    type="text",
                                    required="",
                                    placeholder="/npc/Race/Class/Background/level/seed",
                                    ),
                            ),
                    seal_button("Import DM Character"),
                    ),
            )


def _lines(text: str) -> list[Tag]:
    return [tags.p(line) for line in text.split("\n") if line.strip()]


def _occupant_path(occupant: Any, host: Any) -> str | None:
    if any(
            getattr(occupant, mark, False)
            for mark in ("link_dm_character", "link_bbeg", "link_master")
            ):
        return nonplayer_path(host)
    seed = getattr(occupant, "npc_seed", None)
    if seed is None:
        return None
    guild = getattr(occupant, "npc_guild", None)
    background = getattr(occupant, "npc_background", None)
    identity = (
            {"guild": guild, "background": background}
            if guild and background
            else {"archetype": background or "Commoner"}
            )
    return "/" + nonplayer_hash(
            race=occupant.npc_race,
            level=int(occupant.npc_level or 1),
            seed=int(seed),
            **identity,
            )


def _occupant(occupant: Any, host: Any) -> Tag:
    path = _occupant_path(occupant, host)
    return div(
            {"class": "dm-occupant"},
            tags.h4(f"{occupant.kind}: {occupant.name}"),
            tags.p(occupant.why_here),
            tags.a({"href": local(path), "data-summons": ""}, f"{t('Open the sheet of')} {occupant.name}") if path else None,
            )


def _scene(scene: Any, host: Any) -> Tag:
    return tags.section(
            {"class": "dm-passage"},
            tags.h2(scene.title or "Inspiration"),
            *_lines(scene.prose),
            tags.h3("In this scene") if scene.occupants else None,
            *(_occupant(occupant, host) for occupant in scene.occupants),
            )


def _refusal(text: str, status: int) -> Response:
    return page("DM Companion", _controls(), notice("DM Companion note", text), status=status)


def _card_asked(request: Request) -> int:
    """Which inspiration card the address asks for, from 1; 0 for none."""
    asked = request.query_params.get("scene")
    if asked is None:
        return 0
    try:
        return max(1, int(asked))
    except ValueError:
        return 1


async def summon(request: Request) -> Response:
    """Open the Companion, generate a DM Character, or import one."""
    address = request.query_params.get("import", "").strip()
    if address:
        parsed = parse_npc_or_dm_path(address)
        if parsed is None:
            return _refusal(
                    "Could not parse an NPC URL. Use /npc/Race/Class/Background/level/seed.",
                    400,
                    )
        parsed["level"] = level_from(parsed["level"], DEFAULT_LEVEL)
        if parsed.get("race") is None:
            return go_to("/" + dm_session_hash(parsed["level"], parsed["seed"]))
        try:
            return go_to("/dm" + nonplayer_path(summon_from(parsed)))
        except Exception as error:
            return _refusal(str(error), 500)
    if "new" in request.query_params:
        level = level_from(request.query_params.get("level"), DEFAULT_LEVEL)
        try:
            host = summon_from({"level": level})
        except Exception as error:
            return _refusal(str(error), 500)
        return go_to("/" + dm_session_hash(level, host.seed))
    return page(
            "DM Companion",
            _controls(),
            notice(None, "Generate or import a DM Character to lock Area and Lair, then generate a scene."),
            )


async def show(request: Request) -> Response:
    """The session an address stands for."""
    path = raw_path(request)
    parsed = parse_npc_or_dm_path(path)
    if parsed is None:
        return go_to("/dm")
    parsed["level"] = level_from(parsed["level"], DEFAULT_LEVEL)
    card = _card_asked(request)
    try:
        host = summon_from(parsed)
        adventure = bind_dm_character(host, level=parsed["level"])
        briefing = briefing_for(adventure)
        #-- Each card has its own dice, so the third needs no first or second.
        adventure.card_index = max(0, card - 1)
        scene = draw_inspiration(adventure) if card else None
    except Exception as error:
        return _refusal(str(error), 500)
    return page(
            "DM Companion",
            _controls(parsed["level"]),
            localized(tags.section({"class": "dm-briefing"}, *_lines(briefing))),
            div(
                    {"class": "actions"},
                    tags.a({"class": "seal", "href": local(f"{path}?scene={card + 1}"), "data-summons": ""}, tags.span(t("Draw a scene"))),
                    tags.a({"class": "quill", "href": local(nonplayer_path(host)), "data-summons": ""}, t("Open DM Character sheet")),
                    ),
            _scene(scene, host) if scene else None,
            )


__all__ = (
        "show",
        "summon",
        )
