"""Frontline for an Alusoris NonPlayer sheet."""

from __future__ import annotations

from typing import Any

from htmltools import Tag
from htmltools import tags
from starlette.requests import Request
from starlette.responses import Response

from AtlasActorLudi.AtlasAlusoris import nonplayer_hash
from AtlasActorLudi.AtlasAlusoris import parse_nonplayer_path
from AtlasActorLudi.AtlasAlusoris import summon_nonplayer
from AtlasPugna.Map_of_Legendary_Actions import Is_Legendary
from AtlasPugna.Map_of_Legendary_Actions import Lair
from AtlasPugna.Map_of_Legendary_Actions import Legendary
from AtlasPugna.Map_of_Legendary_Actions import Region
from app.choices import NONPLAYER_BACKGROUND_CHOICES
from app.choices import NONPLAYER_GUILD_CHOICES
from app.choices import RACE_CHOICES
from app.components import build_npc_sheet
from app.components.forms import choice
from app.components.forms import level_stepper
from app.components.forms import notice
from app.components.forms import seal_button
from app.i18n import local
from app.i18n import localized
from app.i18n import t
from app.web import chosen
from app.web import go_home
from app.web import go_to
from app.web import level_from
from app.web import page
from app.web import raw_path


DEFAULT_LEVEL = 5


def nonplayer_path(character: Any, *, level: int | None = None) -> str:
    """The address that replays this NonPlayer."""
    return "/" + nonplayer_hash(
            race=character.race,
            guild=character.char_class,
            background=character.background,
            level=level or character.level,
            seed=character.seed,
            )


def summon_from(parameters: dict[str, Any]) -> Any:
    """Generate the NonPlayer a parsed address or form stands for."""
    return summon_nonplayer(
            race=parameters.get("race"),
            guild=parameters.get("guild"),
            background=parameters.get("background"),
            archetype=parameters.get("archetype"),
            level=parameters["level"],
            seed=parameters.get("seed"),
            )


def _controls(race: str | None, guild: str | None, background: str | None, level: int, stepper: Tag | None = None) -> Tag:
    return tags.form(
            {"class": "invocation", "action": local("/npc"), "data-summons": ""},
            tags.p(
                    t("Of"), " ", choice("race", "Creature Type", RACE_CHOICES, race),
                    " ", t("blood, on the"), " ", choice("guild", "Class", NONPLAYER_GUILD_CHOICES, guild),
                    " ", t("path, once"), " ", choice("npc_background", "Background", NONPLAYER_BACKGROUND_CHOICES, background),
                    *((", ", t("risen to"), " ", stepper) if stepper else ()),
                    ),
            tags.p(
                    {"class": "for-the-master"},
                    t("For the Dungeon Master. Playing one yourself?"), " ",
                    tags.a({"href": local("/character")}, t("Summon a Character instead")), ".",
                    ),
            tags.input(type="hidden", name="level", value=level),
            seal_button("Reroll NPC"),
            )


def _failure(parameters: dict[str, Any], error: Exception) -> Response:
    return page(
            "NPC",
            _controls(
                    parameters.get("race"),
                    parameters.get("guild"),
                    parameters.get("background"),
                    parameters["level"],
                    ),
            notice("NPC generation failed", str(error)),
            status=500,
            )


async def summon(request: Request) -> Response:
    """Generate a new NonPlayer, then hand over the address that replays them."""
    parameters = {
            "race": chosen(request, "race", RACE_CHOICES),
            "guild": chosen(request, "guild", NONPLAYER_GUILD_CHOICES),
            "background": chosen(request, "npc_background", NONPLAYER_BACKGROUND_CHOICES),
            "level": level_from(request.query_params.get("level"), DEFAULT_LEVEL),
            }
    try:
        character = summon_from(parameters)
    except Exception as error:
        return _failure(parameters, error)
    return go_to(nonplayer_path(character))


async def show(request: Request) -> Response:
    """The sheet an address stands for."""
    parameters = parse_nonplayer_path(raw_path(request))
    if parameters is None:
        return await go_home(request)
    parameters["level"] = level_from(parameters["level"], DEFAULT_LEVEL)
    try:
        character = summon_from(parameters)
    except Exception as error:
        return _failure(parameters, error)
    renderers = {
            "legendary_renderer": Legendary,
            "lair_renderer": Lair,
            "region_renderer": Region,
            } if Is_Legendary(character) else {}
    return page(
            str(character.name),
            _controls(
                    character.race,
                    character.char_class,
                    character.background,
                    character.level,
                    level_stepper(
                            character.level,
                            lambda level: nonplayer_path(character, level=level),
                            ),
                    ),
            localized(build_npc_sheet(
                    character,
                    **renderers,
                    )),
            guild=character.char_class,
            )


__all__ = (
        "nonplayer_path",
        "show",
        "summon",
        "summon_from",
        )
