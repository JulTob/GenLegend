"""
Artificer Training Tags — 2024 core Guild lessons + all Specialties.

Thought pattern
        1. Core lessons belong to the Artificer Guild (no Specialty).
        2. Specialty lessons set path=… and awaken only for that Specialty.
        3. Replicate Magic Item counts live as Chips.
        4. Artificer has no legacy Progression — all lessons live here.
"""

from __future__ import annotations

from AtlasLusoris.TrainingKit import Make_Training
from AtlasVenustas import Chip


GUILD = "Artificer"
CORE_SOURCE = "Training: Artificer"
ALCHEMIST = "Alchemist"
ARMORER = "Armorer"
ARTILLERIST = "Artillerist"
BATTLE_SMITH = "Battle Smith"


def _rank(
		char,
		) -> int:
	from AtlasLusoris.TrainingKit import level_in_guild
	return level_in_guild(
			char,
			GUILD,
			)


def _plans_known(
		char,
		) -> int:
	"""
	Replicate Magic Item: the Plans Known column.

	From the Artificer table of Eberron: Forge of the Artificer (2025), which
	starts at 4 plans and 2 Magic Items at level 2.
	"""
	return 4 + sum(
			_rank(
					char
					) >= level
			for level in (
				6,
				10,
				14,
				18,
				)
			)


def _magic_items(
		char,
		) -> int:
	"""The Magic Items column: always two fewer than the plans."""
	return _plans_known(
			char
			) - 2


def _core(
		*,
		name: str,
		min_level: int,
		description,
		chips=(),
		apply=None,
		):
	return Make_Training(
			name=name,
			guild_name=GUILD,
			min_level=min_level,
			description=description,
			chips=chips,
			apply=apply,
			source=CORE_SOURCE,
			)


def _specialty(
		specialty_name: str,
		*,
		name: str,
		min_level: int,
		description,
		chips=(),
		):
	return Make_Training(
			name=name,
			guild_name=GUILD,
			min_level=min_level,
			description=description,
			chips=chips,
			path=specialty_name,
			source=f"Training: {specialty_name} Specialty",
			)


# ---------------------------------------------------------------------------
# Core Guild lessons
# ---------------------------------------------------------------------------


Spellcasting = _core(
		name="Spellcasting",
		min_level=1,
		description=(
			"You have studied the workings of magic and learned to channel "
			"it through tools. Intelligence is your spellcasting ability "
			"for Artificer spells. You can use Thieves' Tools, Tinker's "
			"Tools, or another Artisan's Tool you are proficient with as a "
			"Spellcasting Focus."
			),
		)

Tinkers_Magic = _core(
		name="Tinker's Magic",
		min_level=1,
		description=(
			"With Tinker's Tools or other Artisan's Tools in hand, you can "
			"imbue a Tiny nonmagical object with one magical property of "
			"your choice: a gentle light, a recorded message, a faint odor "
			"or nonverbal sound, or a static visual effect. You can maintain "
			"a number of such objects equal to your Intelligence modifier "
			"(minimum 1)."
			),
		)

Replicate_Magic_Item = _core(
		name="Replicate Magic Item",
		min_level=2,
		description=(
			"You have learned plans for crafting certain magic items. "
			"Whenever you finish a Long Rest, you can create one or more "
			"magic items from your known plans. The number of items you "
			"can maintain and the plans available scale with your Artificer "
			"level. Creating an item requires the tools named in the plan."
			),
		chips=(
				Chip(
					"✦",
					"Plans Known",
					_plans_known,
					),
				Chip(
					"✦",
					"Magic Items",
					_magic_items,
					),
				),
		)

Magic_Item_Tinker = _core(
		name="Magic Item Tinker",
		min_level=6,
		description=(
			"Your understanding of magic items deepens. You can be attuned "
			"to a maximum of **four** magic items simultaneously "
			"(instead of the normal three)."
			),
		)

Flash_of_Genius = _core(
		name="Flash of Genius",
		min_level=7,
		description=(
			"As a Reaction when you or another creature you can see within "
			"30 feet makes an ability check or saving throw, you can "
			"add your Intelligence modifier to the roll. Uses equal your "
			"Intelligence modifier (minimum 1); regained on a Long Rest."
			),
		)

Magic_Item_Adept = _core(
		name="Magic Item Adept",
		min_level=10,
		description=(
			"You can be attuned to up to **five** magic items at once. "
			"If you craft a magic item requiring an Uncommon or Rare formula, "
			"it takes a quarter of the normal time and costs half as much "
			"gold."
			),
		)

Spell_Storing_Item = _core(
		name="Spell-Storing Item",
		min_level=11,
		description=(
			"When you finish a Long Rest, touch a Simple or Martial weapon "
			"or a Spellcasting Focus and store a level 1 or 2 Artificer "
			"spell in it (casting time: 1 Action). While holding the item, "
			"a creature can take a Magic action to expend a stored charge "
			"and cast the spell. The item holds up to your Intelligence "
			"modifier (minimum 1) charges."
			),
		)

Advanced_Artifice = _core(
		name="Advanced Artifice",
		min_level=14,
		description=(
			"You can be attuned to up to **six** magic items at once. "
			"You can now replicate Rare magic items with Replicate Magic Item. "
			"Once per Long Rest per spell, you can cast any Artificer "
			"spell you know using Tinker's Tools without expending a "
			"spell slot."
			),
		)

Magic_Item_Master = _core(
		name="Magic Item Master",
		min_level=18,
		description=(
			"Magic items are extensions of your will. You can be attuned "
			"to up to **seven** magic items simultaneously."
			),
		)

Soul_of_Artifice = _core(
		name="Soul of Artifice",
		min_level=20,
		description=(
			"You have a mystical connection to your magic items."
			"\n\n**Cheat Death.** If you are reduced to 0 Hit Points but not "
			"killed outright, you can disintegrate any number of Uncommon or "
			"Rare magic items created by your Replicate Magic Item feature. "
			"Your Hit Points instead change to 20 times the number of magic "
			"items disintegrated."
			"\n\n**Magical Guidance.** When you finish a Short Rest, you regain "
			"all expended uses of your Flash of Genius if you are attuned to "
			"at least one magic item."
			),
		)


# ---------------------------------------------------------------------------
# Alchemist Specialty
# ---------------------------------------------------------------------------


def _alchemist(
		*,
		name: str,
		min_level: int,
		description,
		chips=(),
		):
	return _specialty(
			ALCHEMIST,
			name=name,
			min_level=min_level,
			description=description,
			chips=chips,
			)


Tools_of_the_Trade_Alchemist = _alchemist(
		name="Tools of the Trade",
		min_level=3,
		description=(
			"You gain proficiency with Alchemist's Supplies. If you already "
			"have this proficiency, gain proficiency with one other Artisan's "
			"Tools of your choice. You can use Alchemist's Supplies as a "
			"Spellcasting Focus for Artificer spells."
			),
		)

Alchemist_Spells = _alchemist(
		name="Alchemist Spells",
		min_level=3,
		description=(
			"Your alchemical study unlocks extra spells always prepared: "
			"*Healing Word, Ray of Sickness, Flaming Sphere, Melf's "
			"Acid Arrow, Mass Healing Word, Stinking Cloud.* "
			"These don't count against your prepared spells."
			),
		)

Experimental_Elixir = _alchemist(
		name="Experimental Elixir",
		min_level=3,
		description=(
			"When you finish a Long Rest, produce a number of experimental "
			"elixirs equal to your Intelligence modifier (minimum 1). "
			"Roll for each on the Experimental Elixir table or choose: "
			"*Healing* (2d4+Int HP), *Swiftness* (+10 ft Speed "
			"1 hour), *Resilience* (1d8+Int Temp HP), *Boldness* "
			"(Advantage on attacks and saves vs. fear 1 min), *Flight* "
			"(10 ft Fly Speed 10 min), *Transformation* (Alter Self "
			"10 min). Elixirs expire on your next Long Rest."
			),
		)

Alchemical_Savant = _alchemist(
		name="Alchemical Savant",
		min_level=5,
		description=(
			"When you cast a spell using Alchemist's Supplies as your "
			"Spellcasting Focus, add your Intelligence modifier to one "
			"roll that restores Hit Points or deals Acid, Fire, Necrotic, "
			"or Poison damage."
			),
		)

Restorative_Reagents = _alchemist(
		name="Restorative Reagents",
		min_level=9,
		description=(
			"Whenever a creature drinks one of your Experimental Elixirs, "
			"it gains Temporary Hit Points equal to 2d6 plus your "
			"Intelligence modifier. You always have *Lesser Restoration* "
			"prepared; you can cast it without a spell slot a number "
			"of times equal to your Intelligence modifier (minimum 1), "
			"regained on a Long Rest."
			),
		)

Chemical_Mastery = _alchemist(
		name="Chemical Mastery",
		min_level=15,
		description=(
			"You gain Immunity to the Poisoned condition and Resistance to "
			"Acid and Poison damage. You can cast *Greater Restoration* "
			"and *Heal* each once per Long Rest without expending a "
			"spell slot, using Alchemist's Supplies as the focus."
			),
		)


# ---------------------------------------------------------------------------
# Armorer Specialty
# ---------------------------------------------------------------------------


def _armorer(
		*,
		name: str,
		min_level: int,
		description,
		chips=(),
		):
	return _specialty(
			ARMORER,
			name=name,
			min_level=min_level,
			description=description,
			chips=chips,
			)


Tools_of_the_Trade_Armorer = _armorer(
		name="Tools of the Trade",
		min_level=3,
		description=(
			"You gain proficiency with Heavy armor and Smith's Tools. "
			"If you already have Smith's Tools proficiency, gain proficiency "
			"with one other Artisan's Tools of your choice."
			),
		)

Armorer_Spells = _armorer(
		name="Armorer Spells",
		min_level=3,
		description=(
			"Your research into armored combat unlocks extra spells "
			"always prepared: *Magic Missile, Thunderwave, Mirror "
			"Image, Shatter, Hypnotic Pattern, Lightning Bolt.* "
			"These don't count against your prepared spells."
			),
		)

Arcane_Armor = _armorer(
		name="Arcane Armor",
		min_level=3,
		description=(
			"As a Magic action with Smith's Tools in hand, turn a suit of "
			"armor you wear into Arcane Armor. Benefits while wearing it: "
			"ignore the Strength property; use it as a Spellcasting Focus; "
			"attach or detach it as a Bonus Action; it can't be removed "
			"against your will."
			),
		)

Armor_Model = _armorer(
		name="Armor Model",
		min_level=3,
		description=(
			"Choose a model for your Arcane Armor — **Guardian** "
			"or **Infiltrator**. You can change the model when "
			"you finish a Short or Long Rest.\n\n**Guardian.** "
			"Thunder Gauntlets (1d8 Thunder, Str-based; hit targets "
			"have Disadvantage on attacks against others until "
			"your next turn) and Defensive Field (Bonus Action: "
			"Temp HP = Artificer level; uses = Prof Bonus / Long Rest)."
			"\n\n**Infiltrator.** Lightning Launcher (ranged 1d6 "
			"Lightning, Dex-based; once per turn +1d6 Lightning on hit), "
			"Powered Steps (+5 ft Speed), Dampening Field (Advantage on "
			"Stealth checks)."
			),
		)

Extra_Attack_Armorer = _armorer(
		name="Extra Attack",
		min_level=5,
		description=(
			"You can attack twice, instead of once, whenever you take the "
			"Attack action on your turn."
			),
		)

Improved_Armorer = _armorer(
		name="Improved Armorer",
		min_level=9,
		description=(
			"Your Arcane Armor grows in power. Guardian: Defensive Field "
			"gives Temp HP equal to twice your Artificer level. Infiltrator: "
			"Lightning Launcher's bonus damage increases to 2d6. You can "
			"use your armor's special attacks with the Attack action, "
			"replacing one of your attacks."
			),
		)

Perfected_Armor = _armorer(
		name="Perfected Armor",
		min_level=15,
		description=(
			"\n\n**Guardian.** When you use Defensive Field, one "
			"creature within 60 feet receives the same Temp HP. "
			"You can also use a Reaction when hit to add your "
			"Intelligence modifier to your AC against that hit.\n\n"
			"\n\n**Infiltrator.** Activate a Stealth device as a Bonus "
			"Action — you become Invisible until the start of your next "
			"turn. Uses: Proficiency Bonus per Long Rest."
			),
		)


# ---------------------------------------------------------------------------
# Artillerist Specialty
# ---------------------------------------------------------------------------


def _artillerist(
		*,
		name: str,
		min_level: int,
		description,
		chips=(),
		):
	return _specialty(
			ARTILLERIST,
			name=name,
			min_level=min_level,
			description=description,
			chips=chips,
			)


Tools_of_the_Trade_Artillerist = _artillerist(
		name="Tools of the Trade",
		min_level=3,
		description=(
			"You gain proficiency with Woodworker's Tools. If you already "
			"have this proficiency, gain proficiency with one other "
			"Artisan's Tools of your choice."
			),
		)

Artillerist_Spells = _artillerist(
		name="Artillerist Spells",
		min_level=3,
		description=(
			"Your knowledge of battlefield magic unlocks extra "
			"spells always prepared: *Shield, Thunderwave, "
			"Scorching Ray, Shatter, Fireball, Wind Wall.* "
			"These don't count against your prepared spells."
			),
		)

Eldritch_Cannon = _artillerist(
		name="Eldritch Cannon",
		min_level=3,
		description=(
			"Using Woodworker's or Smith's Tools, take a Magic action to "
			"create a Small or Tiny Eldritch Cannon in an unoccupied space "
			"within 5 feet. It lasts 1 hour, until 0 HP, or until dismissed. "
			"Activate a cannon within 60 feet as a Bonus Action each turn."
			"\n\n**Flamethrower.** 15-ft Cone, 2d8 Fire, Dex save half."
			"\n\n**Force Ballista.** 120 ft, 2d8 Force, push target 5 ft."
			"\n\n**Protector.** You and allies within 10 ft gain 1d8 + "
			"Int Temp HP."
			),
		)

Arcane_Firearm = _artillerist(
		name="Arcane Firearm",
		min_level=5,
		description=(
			"Carve sigils into a wand, staff, rod, or ranged weapon with "
			"your Woodworker's Tools to make it your Arcane Firearm. "
			"It serves as a Spellcasting Focus, and when you cast a spell "
			"through it, roll 1d8 and add the result to one of the spell's "
			"damage rolls."
			),
		)

Explosive_Cannon = _artillerist(
		name="Explosive Cannon",
		min_level=9,
		description=(
			"Every Eldritch Cannon you create deals 1d8 more damage. "
			"As a Magic action within 60 feet of it, you can command it to "
			"detonate: each creature within 20 feet makes a Dex saving throw "
			"— fail: 3d8 Force damage; success: half."
			),
		)

Fortified_Position = _artillerist(
		name="Fortified Position",
		min_level=15,
		description=(
			"You and your allies have Half Cover while within 10 feet of "
			"an Eldritch Cannon you create. You can also create two cannons "
			"simultaneously with the same Magic action (each must be a "
			"different type)."
			),
		)


# ---------------------------------------------------------------------------
# Battle Smith Specialty
# ---------------------------------------------------------------------------


def _battle_smith(
		*,
		name: str,
		min_level: int,
		description,
		chips=(),
		):
	return _specialty(
			BATTLE_SMITH,
			name=name,
			min_level=min_level,
			description=description,
			chips=chips,
			)


Tools_of_the_Trade_Battle_Smith = _battle_smith(
		name="Tools of the Trade",
		min_level=3,
		description=(
			"You gain proficiency with Martial weapons and Smith's Tools. "
			"If you already have Smith's Tools proficiency, gain proficiency "
			"with one other Artisan's Tools of your choice."
			),
		)

Battle_Smith_Spells = _battle_smith(
		name="Battle Smith Spells",
		min_level=3,
		description=(
			"Your martial artifice unlocks extra spells always "
			"prepared: *Heroism, Shield, Branding Smite, "
			"Warding Bond, Aura of Vitality, Conjure Barrage.* "
			"These don't count against your prepared spells."
			),
		)

Battle_Ready = _battle_smith(
		name="Battle Ready",
		min_level=3,
		description=(
			"Your combat training and arcane knowledge fuse into a cohesive "
			"whole. When you attack with a magic weapon, you can use your "
			"Intelligence modifier instead of Strength or Dexterity for the "
			"attack and damage rolls."
			),
		)

Steel_Defender = _battle_smith(
		name="Steel Defender",
		min_level=3,
		description=(
			"Your tinkering produces a loyal mechanical companion — the "
			"Steel Defender. It is friendly to you and your allies, obeys "
			"your commands, and acts on your initiative. If it dies, "
			"you can rebuild it using Smith's Tools over a Long Rest. "
			"Its statistics use your Proficiency Bonus and scale with your "
			"Artificer level."
			),
		)

Extra_Attack_Battle_Smith = _battle_smith(
		name="Extra Attack",
		min_level=5,
		description=(
			"You can attack twice, instead of once, whenever you take the "
			"Attack action on your turn."
			),
		)

Arcane_Jolt = _battle_smith(
		name="Arcane Jolt",
		min_level=9,
		description=(
			"When you or your Steel Defender hit a target "
			"with a magic weapon attack, you can channel "
			"magical energy through the strike for one effect:"
			"\n\n**Healing.** One creature or object within "
			"30 feet of the target restores 2d6 Hit Points."
			"\n\n**Lightning Strike.** The target takes "
			"an extra 2d6 Lightning damage and can't take "
			"Reactions until the start of its next turn."
			"\n\nUses: Intelligence modifier per Long Rest (minimum 1)."
			),
		)

Improved_Defender = _battle_smith(
		name="Improved Defender",
		min_level=15,
		description=(
			"Arcane Jolt damage and healing both increase to **4d6**. "
			"Your Steel Defender gains a +2 bonus to AC. Whenever your "
			"Steel Defender uses its Deflect Attack, the attacker takes "
			"1d4 + your Intelligence modifier Force damage."
			),
		)
