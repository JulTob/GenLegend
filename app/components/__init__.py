"""Stable presentation API for the web frontline."""

from app.components.character_sheet import build_character_sheet
from app.components.npc_sheet import build_npc_sheet
from app.components.spellbook import spellbook_html

__all__ = [
	"build_character_sheet",
	"build_npc_sheet",
	"spellbook_html",
	]
