"""Small request and response helpers shared by every page."""

from __future__ import annotations

from typing import Any

from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.responses import RedirectResponse

from app.i18n import local
from app.shell import render_page


RANDOM = "Random"


def raw_path(request: Request) -> str:
    """The path as the browser sent it; the address parsers do the decoding."""
    raw = request.scope.get("raw_path")
    return raw.decode("latin-1").split("?")[0] if raw else request.url.path


def chosen(request: Request, name: str, choices) -> str | None:
    """A submitted selection, or None when it is Random or unknown."""
    value = request.query_params.get(name)
    return value if value != RANDOM and value in choices else None


def level_from(value: Any, default: int) -> int:
    try:
        return max(1, min(20, int(value)))
    except (TypeError, ValueError):
        return default


def page(title: str, *content, guild: str | None = None, status: int = 200) -> HTMLResponse:
    return HTMLResponse(render_page(title, *content, guild=guild), status_code=status)


def go_to(path: str) -> RedirectResponse:
    """Redirect to an internal address, staying in the reader's language."""
    return RedirectResponse(local(path), status_code=303, headers={"cache-control": "no-store"})


async def go_home(request: Request) -> RedirectResponse:
    return go_to("/")


__all__ = (
        "RANDOM",
        "chosen",
        "go_home",
        "go_to",
        "level_from",
        "page",
        "raw_path",
        )
