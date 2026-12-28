from AtlasLudus.Map_of_Dice import Dice

HIT_DIE_TABLE = {
	"Barbarian": 12,
	"Fighter": 10, "Paladin": 10, "Ranger": 10,
	"Bard": 8, "Cleric": 8, "Druid": 8, "Monk": 8,
	"Rogue": 8, "Warlock": 8,
	"Sorcerer": 6, "Wizard": 6,
	"Artificer": 8,
	}

def roll_health(character):
	dice_value = health_dice(character.char_class)
	level = character.Level
	for lvl in range(1,level):
		character.base_health += Dice(D=dice_value)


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
