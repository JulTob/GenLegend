#!/usr/bin/env python3
"""Open NPC and DM Companion pages, and prove an address always opens the same one.

Both pages once failed without any check noticing. Each address below is asked
of the real app, in this process and with no server, and must answer 200 with
the sheet on it.

Then two fresh processes, with different hash seeds and visiting in opposite
order, must give identical pages; and the sheet a scene links to must bear the
name the scene gave. The destinations are opened even while Decree 0004 parks them.

Run:

    .venv/bin/python scripts/verify_npc_dm.py
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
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
        f"/dm{NPC}?scene=1": "dm-passage",
        f"/es{NPC}": "npc-header",
        f"/es/dm{NPC}?scene=1": "dm-passage",
        }

REPLAYED = (
        NPC,
        "/npc/Elf/Wizard/Sage/9/777",
        "/npc/Elemental/Druid/Hermit/5/1466",
        "/npc/Dragon/Fighter/Noble/20/31",
        "/npc/Undead/Cleric/Acolyte/13/8",
        f"/dm{NPC}?scene=1",
        "/dm/npc/Elemental/Wizard/Sage/9/77?scene=1",
        "/dm/npc/Human/Rogue/Criminal/3/5?scene=1",
        #-- These three once moved to another Lair on every start.
        "/dm/npc/Dwarf/Wizard/Noble/3/322?scene=1",
        "/dm/npc/Dragon/Rogue/Criminal/2/211?scene=4",
        "/dm/npc/Goblin/Paladin/Sage/16/285?scene=6",
        "/dm/9/77?scene=1",
        )
LINKED = re.compile(r'<a href="(/npc/[^"]+)"[^>]*>Open the sheet of (.*?)</a>')
NAMED = re.compile(r'<h2 class="character-name">(.*?)</h2>')


async def fetch(path: str) -> tuple[int, str]:
    """The status and body the app answers with."""
    path, _, query = path.partition("?")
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
                "root_path": "", "query_string": query.encode(), "headers": [(b"host", b"localhost")],
                "client": ("127.0.0.1", 0), "server": ("localhost", 80),
            },
            receive,
            send,
            )
    return status, body.decode()


async def digests(paths: list[str]) -> dict[str, str | None]:
    """What each page is, short enough to compare; None when it did not open."""
    found = {}
    for path in paths:
        status, body = await fetch(path)
        found[path] = hashlib.sha256(body.encode()).hexdigest() if status == 200 else None
    return found


def replayed(hash_seed: str, *order: str) -> dict[str, str | None]:
    """The digests a fresh process gives."""
    answer = subprocess.run(
            [sys.executable, __file__, "--digests", *order],
            env={**os.environ, "PYTHONHASHSEED": hash_seed},
            capture_output=True,
            text=True,
            check=True,
            )
    return json.loads(answer.stdout)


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

    first, second = replayed("1", *REPLAYED), replayed("2", *reversed(REPLAYED))
    for path in REPLAYED:
        same = first[path] is not None and first[path] == second[path]
        failed += not same
        print("OK    " if same else "FAILED", "replay", path)

    for path in REPLAYED:
        linked = LINKED.findall((await fetch(path))[1])
        #-- Every card has someone with a sheet: none means the links changed.
        if "?scene=" in path and not linked:
            failed += 1
            print("FAILED", "no sheet is linked from", path)
        for link, name in linked:
            opened = NAMED.findall((await fetch(link))[1])
            good = [name.strip()] == [found.strip() for found in opened]
            failed += not good
            print("OK    " if good else "FAILED", "scene link", link, name, opened)
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--digests"]:
        #-- The Atlases print while they draw, so only the answer reaches stdout.
        with contextlib.redirect_stdout(io.StringIO()):
            found = asyncio.run(digests(sys.argv[2:]))
        print(json.dumps(found))
        sys.exit()
    sys.exit(asyncio.run(main()))
