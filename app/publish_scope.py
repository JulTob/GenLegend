"""First-publish frontline scope (Decree 0004).

The Atlas code for NonPlayer Characters, NPC lists, and the Dungeon Master
Companion stays in the tree. This module only parks their *chrome*.

Flip ``PLAYER_ONLY_PUBLISH`` to ``False`` to restore the NPC generator on
Home, the NPC / NPC List / DM links, and the pages behind them.
"""

PLAYER_ONLY_PUBLISH = True


def home_welcome() -> str:
    if PLAYER_ONLY_PUBLISH:
        return (
            "Generate a legendary Character "
            "for your next adventure."
            )
    return (
        "Generate legendary Characters and Non-Player "
        "Characters for your next adventure."
        )


__all__ = (
        "PLAYER_ONLY_PUBLISH",
        "home_welcome",
        )
