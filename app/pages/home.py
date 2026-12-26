"""Home: the generator forms."""

from __future__ import annotations

from htmltools import Tag
from htmltools import div
from htmltools import tags
from starlette.requests import Request
from starlette.responses import Response

from app.character_url import character_params_to_path
from app.character_url import parse_character_params_from_query
from app.choices import BACKGROUND_CHOICES
from app.choices import GUILD_CHOICES
from app.choices import NONPLAYER_BACKGROUND_CHOICES
from app.choices import NONPLAYER_GUILD_CHOICES
from app.choices import RACE_CHOICES
from app.choices import SPECIES_CHOICES
from app.components.forms import choice
from app.components.forms import circle_node
from app.components.forms import seal_button
from app.components.loader import summoning_circle
from app.i18n import local
from app.i18n import t
from app.publish_scope import PLAYER_ONLY_PUBLISH
from app.publish_scope import home_welcome
from app.web import go_to
from app.web import page


def _ritual() -> Tag:
    """The Character generator: three choices on a circle, one die to cast."""
    return tags.form(
            {"class": "ritual", "action": local("/character"), "data-summons": ""},
            summoning_circle(),
            circle_node("crown", "Species", choice("species", "Species", SPECIES_CHOICES)),
            circle_node("left", "Class", choice("char_class", "Class", GUILD_CHOICES)),
            circle_node("right", "Background", choice("background", "Background", BACKGROUND_CHOICES)),
            tags.button({"class": "die", "type": "submit", "aria-label": t("Generate Character")}, tags.span("20")),
            tags.p({"class": "omen", "aria-live": "polite"}, t("Cast the die")),
            )


def _nonplayer_form() -> Tag:
    return tags.form(
            {"class": "invocation", "action": local("/npc"), "data-summons": ""},
            tags.h2(t("Or call a stranger")),
            tags.p(
                    t("Of"), " ", choice("race", "Race", RACE_CHOICES), " ", t("blood, on the"), " ",
                    choice("guild", "Class", NONPLAYER_GUILD_CHOICES), " ", t("path, once"), " ",
                    choice("npc_background", "Background", NONPLAYER_BACKGROUND_CHOICES), ".",
                    ),
            div(
                    {"class": "actions"},
                    seal_button("Summon NPC"),
                    seal_button("Summon five", formaction=local("/npc-list")),
                    ),
            )


async def show(request: Request) -> Response:
    #-- Old links carried the whole Character in the query string.
    shared = parse_character_params_from_query(request.url.query)
    if shared is not None:
        return go_to(character_params_to_path(shared))
    return page(
            t("Home"),
            tags.h1(t("Who answers the call?")),
            tags.p({"class": "lede"}, t(home_welcome())),
            _ritual(),
            None if PLAYER_ONLY_PUBLISH else _nonplayer_form(),
            )


__all__ = ("show",)
