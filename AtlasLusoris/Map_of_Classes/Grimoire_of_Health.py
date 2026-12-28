HIT_DIE_TABLE = {
	"Barbarian": 12,
	"Fighter": 10, "Paladin": 10, "Ranger": 10,
	"Bard": 8, "Cleric": 8, "Druid": 8, "Monk": 8,
	"Rogue": 8, "Warlock": 8,
	"Sorcerer": 6, "Wizard": 6,
	"Artificer": 8,
	}

def roll_health(character):
	"""
	Roll one Hit Die for every level after the first.

	Each level has its own Dice Bag, so gaining a level never re-rolls the
	Hit Points of the levels before it.
	"""
	die = health_dice(character.char_class)
	character.hit_point_rolls = [
			character.Dice_Bag(
					f"hit_points.level.{level}",
					namespace="GenLegendLusoris",
					).randint(1, die)
			for level in range(2, character.level + 1)
			]


def health_dice(class_name: str) -> int:
	"""
	Return the size of this class’s hit die (e.g. 10 → d10).
	"""
	try:
		return HIT_DIE_TABLE[class_name.title()]
	except KeyError:
		raise ValueError(
				f"No Hit Die for the class {class_name!r}. "
				"Add it to HIT_DIE_TABLE."
				) from None
