"""Compose the web frontline from pages, components, and Atlas APIs.

Every generated sheet is a pure function of its address, so the server keeps
no session. A generation request draws a seed, then redirects to the address
that replays it.

Handlers that generate are `async def` without awaiting, on purpose: the
Atlases draw from process-wide generators (`random`, `app.random`), and running
on the event loop keeps two requests from interleaving their draws. Do not move
them to threads. `one_at_a_time` holds the rule even if one of them ever awaits.
"""

from __future__ import annotations

from asyncio import Lock
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.routing import Mount
from starlette.routing import Route
from starlette.staticfiles import StaticFiles

from app.i18n import Language_Prefix
from app.pages import alusoris
from app.pages import alusoris_list
from app.pages import home
from app.pages import magistratum
from app.pages import player
from app.publish_scope import PLAYER_ONLY_PUBLISH
from app.web import go_home


STATIC_PATH = Path(__file__).resolve().parent / "static"


class Fresh_Static_Files(StaticFiles):
    """Static files a browser may keep, but asks about before reusing.

    Images named inside `style.css` carry no version, so without this a
    changed one would not be seen for a while. Fonts never change, and asking
    again would delay the text on every page.
    """

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["cache-control"] = (
                "max-age=31536000, immutable" if path.endswith(".woff2") else "no-cache"
                )
        return response


_atlases = Lock()


def one_at_a_time(endpoint):
    """Let one request at a time draw from the Atlases."""

    async def alone(request):
        async with _atlases:
            return await endpoint(request)

    return alone


def published(endpoint, *, player_only: bool = PLAYER_ONLY_PUBLISH):
    """Send parked destinations home until Decree 0004 is lifted."""
    return go_home if player_only else one_at_a_time(endpoint)


app = Starlette(
        routes=[
            Route("/", home.show),
            Route("/character", one_at_a_time(player.summon)),
            Route("/character/{address:path}", one_at_a_time(player.show)),
            Route("/npc", published(alusoris.summon)),
            Route("/npc/{address:path}", published(alusoris.show)),
            Route("/npc-list", published(alusoris_list.show)),
            Route("/dm", published(magistratum.summon)),
            Route("/dm/{address:path}", published(magistratum.show)),
            Mount("/static", Fresh_Static_Files(directory=STATIC_PATH)),
            ],
        middleware=[
            Middleware(GZipMiddleware, minimum_size=1024),
            Middleware(Language_Prefix),
            ],
        )

__all__ = ("app",)
