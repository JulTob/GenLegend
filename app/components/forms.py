"""Choices written into the page, and the wax and dice that commit them."""

from __future__ import annotations

from unicodedata import normalize

from htmltools import Tag
from htmltools import div
from htmltools import tags

from app.i18n import local
from app.i18n import t


#-- What an unmade choice is called on the page; its value stays "Random".
UNMADE = "unknown"


def by_label(options) -> list[tuple[str, str]]:
    """Each option with its label, in the reader's own alphabetical order."""
    return sorted(
            ((option, t(option)) for option in options),
            key=lambda pair: normalize("NFD", pair[1]).casefold(),
            )


def choice(name: str, label: str, choices, selected: str | None = None) -> Tag:
    """A selection that reads as a word of the sentence around it."""
    chosen = selected if selected in choices else "Random"
    return tags.select(
            {"class": "choice", "name": name, "aria-label": t(label)},
            *(
                tags.option(text, value=option, selected="" if option == chosen else None)
                for option, text in (
                        ("Random", t(UNMADE)),
                        *by_label(option for option in choices if option != "Random"),
                        )
                ),
            )


def circle_node(place: str, label: str, control: Tag) -> Tag:
    """A choice standing on one point of the summoning circle."""
    return tags.label({"class": f"node node--{place}"}, tags.span(t(label)), control)


def seal_button(label: str, **attrs) -> Tag:
    return tags.button({"class": "seal", "type": "submit"}, tags.span(t(label)), **attrs)


def level_stepper(level: int, address_at) -> Tag:
    """Level links; `address_at(level)` gives the same sheet at another level."""

    def step(target: int, sign: str, title: str) -> Tag:
        if not 1 <= target <= 20:
            return tags.span({"class": "step is-spent", "aria-hidden": "true"}, sign)
        return tags.a(
                {
                    "class": "step",
                    "href": local(address_at(target)),
                    "aria-label": t(title),
                    "data-step": target - level,
                    },
                sign,
                )

    return tags.span(
            {"class": "level-stepper"},
            step(level - 1, "−", "Level down"),
            tags.span({"class": "level-value", "aria-live": "polite"}, f"{t('level')} {level}"),
            step(level + 1, "+", "Level up"),
            )


def notice(title: str | None, text: str) -> Tag:
    return div(
            {"class": "notice", "role": "status"},
            tags.h2(t(title)) if title else None,
            tags.p(t(text)),
            )


__all__ = (
        "by_label",
        "choice",
        "circle_node",
        "level_stepper",
        "notice",
        "seal_button",
        )
