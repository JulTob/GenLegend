"""Frontline for the Actor Ludi Player sheet."""

from __future__ import annotations

import json
from typing import Any

from htmltools import Tag
from htmltools import tags
from starlette.requests import Request
from starlette.responses import Response

from AtlasActorLudi import summon_player
from AtlasActorLudi.GendersKit import GENDER_TAGS
from app.character_url import character_params_to_path
from app.character_url import character_params_to_query
from app.character_url import parse_character_params_from_path
from app.choices import BACKGROUND_CHOICES
from app.choices import GUILD_CHOICES
from app.choices import SPECIALIZATIONS
from app.choices import SPECIES_CHOICES
from app.components import build_character_sheet
from app.components.forms import by_label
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


#-- Where each address dimension is written on a finished sheet.
SHEET_KEYS = {
        "species": "Species",
        "char_class": "Class",
        "specialization": "Specialization",
        "background": "Background",
        "gender": "Gender",
        "seed": "Seed",
        }


def _known_gender(value: str | None) -> str | None:
    """The generator prints any gender it is given, so only known ones pass."""
    if value is None or value.strip().casefold() in GENDER_TAGS:
        return value
    return "They"


def _summon(parameters: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Generate a Player: the sheet, and the parameters that replay it."""
    data = summon_player(
            species=parameters.get("species"),
            guild=parameters.get("char_class"),
            specialization=parameters.get("specialization"),
            background=parameters.get("background"),
            level=parameters["level"],
            gender=_known_gender(parameters.get("gender")),
            seed=parameters.get("seed"),
            ).to_dict()
    resolved = {
            name: data.get(key, parameters.get(name))
            for name, key in SHEET_KEYS.items()
            }
    resolved["level"] = parameters["level"]
    return data, resolved


def _controls(parameters: dict[str, Any]) -> Tag:
    guild = parameters.get("char_class")

    def at_level(level: int) -> str:
        asked = {**parameters, "level": level}
        #-- A summoning that failed has no seed, so no address yet: ask again.
        return character_params_to_path(asked) or f"/character{character_params_to_query(asked)}"

    return tags.form(
            {
                "class": "invocation",
                "action": local("/character"),
                "data-summons": "",
                "data-gained": t("New at level"),
                "data-specializations": json.dumps(
                        {
                            name: by_label(names)
                            for name, names in SPECIALIZATIONS.items()
                            }
                        ),
                },
            tags.p(
                    t("Of"), " ", choice("species", "Species", SPECIES_CHOICES, parameters.get("species")),
                    " ", t("blood, on the"), " ", choice("char_class", "Class", GUILD_CHOICES, guild),
                    " ", t("path of the"), " ", choice(
                            "specialization",
                            "Specialization",
                            ("Random", *SPECIALIZATIONS.get(guild, ())),
                            parameters.get("specialization"),
                            ),
                    ", ", t("once"), " ", choice("background", "Background", BACKGROUND_CHOICES, parameters.get("background")),
                    ", ", t("risen to"), " ", level_stepper(parameters["level"], at_level),
                    ),
            tags.input(type="hidden", name="level", value=parameters["level"]),
            tags.input(type="hidden", name="gender", value=parameters.get("gender") or ""),
            seal_button("Summon anew"),
            tags.p(
                    {"class": "share"},
                    tags.button({"class": "quill", "type": "button", "data-share": t("Link copied.")}, t("Share this legend")),
                    tags.span(
                            {"class": "print-choice"},
                            t("Print:"), " ",
                            tags.button({"class": "quill", "type": "button", "data-print": "original"}, t("original")),
                            " ", t("or"), " ",
                            tags.button({"class": "quill", "type": "button", "data-print": "plain"}, t("printer-friendly")),
                            ),
                    tags.span({"class": "share-status", "aria-live": "polite"}),
                    ),
            )


def _failure(parameters: dict[str, Any], error: Exception) -> Response:
    return page(
            t("Character"),
            _controls(parameters),
            notice("Character generation failed", str(error)),
            status=500,
            )


async def summon(request: Request) -> Response:
    """Generate a new Player, then hand over the address that replays them."""
    guild = chosen(request, "char_class", GUILD_CHOICES)
    parameters = {
            "species": chosen(request, "species", SPECIES_CHOICES),
            "char_class": guild,
            "specialization": chosen(request, "specialization", SPECIALIZATIONS.get(guild, ())),
            "background": chosen(request, "background", BACKGROUND_CHOICES),
            "gender": request.query_params.get("gender") or None,
            "level": level_from(request.query_params.get("level"), 1),
            }
    try:
        _, resolved = _summon(parameters)
    except Exception as error:
        return _failure(parameters, error)
    return go_to(character_params_to_path(resolved))


def _known(parameters: dict[str, Any]) -> dict[str, Any]:
    """The parameters with every selection no Atlas offers left to the die."""
    offered = {
            "species": SPECIES_CHOICES,
            "char_class": GUILD_CHOICES,
            "background": BACKGROUND_CHOICES,
            "specialization": SPECIALIZATIONS.get(parameters.get("char_class"), ()),
            }
    return {
            name: None if name in offered and value not in offered[name] else value
            for name, value in parameters.items()
            }


async def show(request: Request) -> Response:
    """The sheet an address stands for."""
    parameters = parse_character_params_from_path(raw_path(request))
    if parameters is None:
        return await go_home(request)
    known = _known(parameters)
    try:
        data, resolved = _summon(known)
    except Exception as error:
        return _failure(known, error)
    if known != parameters:
        return go_to(character_params_to_path(resolved))
    return page(
            str(data["name"]),
            _controls(resolved),
            localized(build_character_sheet(data)),
            guild=resolved["char_class"],
            )


__all__ = (
        "show",
        "summon",
        )
