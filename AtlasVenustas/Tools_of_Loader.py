"""Summon-loader: the circle that burns while a Character is on their way.

The markup is here; `app/static/js/frontline.js` lights it and reads the
status lines from `data-lines`.
"""

from __future__ import annotations

import json
from pathlib import Path

import htmltools as ui


IMAGE_PATH = Path(__file__).resolve().parents[1] / "app" / "static" / "img"
CIRCLE_PATH = IMAGE_PATH / "circle.svg"

STATUS_LINES: tuple[str, ...] = (
    "Summoning your legend...",
    "Inscribing dice runes...",
    "Binding fate...",
    "Consulting the oracle...",
    "Polishing weapons...",
    "Crafting armor...",
    "Infusing potions...",
    "Awakening powers...",
    "Joining guild...",
    "Writing tragic past...",
    "Finding tavern...",
    "Setting the stars to guide party...",
    "Assembling party...",
    "Enfuriating goblins...",
    "Wake up, traveler...",
    "The journey begins...",
    )


def summoning_circle() -> ui.HTML:
    """The circle, inline so its lines can catch fire one layer at a time."""
    return ui.HTML(CIRCLE_PATH.read_text(encoding="utf-8"))


def guild_emblem(guild: str) -> ui.Tag | None:
    """What a Guild shows when a level is gained, for the browser to copy.

    The Wizard has no drawing: theirs is the summoning circle itself.
    """
    drawing = IMAGE_PATH / "omens" / f"{guild}.svg"
    if not drawing.is_file():
        return None
    return ui.tags.template({"id": "emblem"}, ui.HTML(drawing.read_text(encoding="utf-8")))


def loader_panel(lines: tuple[str, ...] = STATUS_LINES) -> ui.Tag:
    """The overlay shown between one sheet and the next."""
    return ui.div(
        {"id": "loader", "aria-live": "polite", "data-lines": json.dumps(lines)},
        summoning_circle(),
        ui.p({"class": "omen"}),
    )


if __name__ == "__main__":
    panel = str(loader_panel())
    assert "c-runes" in panel, "expected the circle inline"
    assert "Binding fate" in panel, "expected the status lines"
    print("Tools_of_Loader self-test passed.")
