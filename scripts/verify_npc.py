#!/usr/bin/env python3
"""Open an NPC page and a DM Companion page, in English and in Spanish.

Both pages once failed without any check noticing. Each address below is asked
of the real app, in this process and with no server, and must answer 200 with
the sheet on it. The destinations are opened even while Decree 0004 parks them.

Run:

    .venv/bin/python scripts/verify_npc.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import publish_scope

publish_scope.PLAYER_ONLY_PUBLISH = False    # read once, when app.main loads
from app.main import app


NPC = "/npc/Goblin/Monk/Spirit_Medium/5/42"
#-- Address, and a class only the finished page carries.
PAGES = {
        NPC: "npc-header",
        f"/dm{NPC}": "dm-briefing",
        f"/es{NPC}": "npc-header",
        f"/es/dm{NPC}": "dm-briefing",
        }


async def fetch(path: str) -> tuple[int, str]:
    """The status and body the app answers with."""
    status, body = 0, bytearray()

    async def receive() -> dict:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict) -> None:
        nonlocal status
        if message["type"] == "http.response.start":
            status = message["status"]
        else:
            body.extend(message.get("body", b""))

    await app(
            {
                "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
                "method": "GET", "scheme": "http", "path": path, "raw_path": path.encode(),
                "root_path": "", "query_string": b"", "headers": [(b"host", b"localhost")],
                "client": ("127.0.0.1", 0), "server": ("localhost", 80),
            },
            receive,
            send,
            )
    return status, body.decode()


async def main() -> int:
    failed = 0
    for path, marker in PAGES.items():
        try:
            status, body = await fetch(path)
        except Exception as error:
            status, body = 500, repr(error)
        good = status == 200 and f'"{marker}' in body
        failed += not good
        print("OK    " if good else "FAILED", status, len(body), path)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
