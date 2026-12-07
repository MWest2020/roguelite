class_name Tuning
extends RefCounted
## The balance knobs the Core reads at run time (Mark's mail of 7 Dec 2026: "kan ik ergens in de
## repo ... game balance variabelen aanzetten? zoals damage doen on both sides?"). The values
## below are the game's own numbers; the game overwrites them from the theme's balance file
## (game/balance.gd, docs/how-to/tweak-and-run.md) and `reset()` puts them back. With these
## defaults every multiplication is by exactly 1.0, so a run is identical to one without this
## class (the seed-regression goldens prove it).

## The player's base stats (StatBlock: `(base + flat) x mult`; the soft knees are multiples of
## these). Units as in StatBlock.BASE.
static var player_base: Dictionary = StatBlock.BASE.duplicate()
## World units per second at moveSpeed 1.0 and shotSpeed 1.0.
static var move_speed_px := StatBlock.MOVE_SPEED_PX
static var shot_speed_px := StatBlock.SHOT_SPEED_PX
## "Damage both sides": every hit an enemy takes, and every hit the player takes.
static var player_damage_mult := 1.0
static var enemy_damage_mult := 1.0
## Per floor (1-based floor number -> factor); a floor that is not listed has 1.0.
static var floor_hp: Dictionary = {}
static var floor_damage: Dictionary = {}
## Room reward odds, cumulative (FloorMap): uptime (heal), firewall (shield), chest, else nothing.
static var reward_odds: Array = FloorMap.REWARD_ODDS.duplicate(true)
## Item weight per quality 0-4 (LootTable): higher is drawn more often.
static var quality_weight: Array = LootTable.QUALITY_WEIGHT.duplicate()
## Debug: every enemy falls to its first hit.
static var one_hit_kills := false


static func reset() -> void:
	player_base = StatBlock.BASE.duplicate()
	move_speed_px = StatBlock.MOVE_SPEED_PX
	shot_speed_px = StatBlock.SHOT_SPEED_PX
	player_damage_mult = 1.0
	enemy_damage_mult = 1.0
	floor_hp = {}
	floor_damage = {}
	reward_odds = FloorMap.REWARD_ODDS.duplicate(true)
	quality_weight = LootTable.QUALITY_WEIGHT.duplicate()
	one_hit_kills = false


## The factor of floor `index` (0-based, as CoreSim.floor_index) in `table`, 1.0 when not listed.
static func per_floor(table: Dictionary, index: int) -> float:
	return float(table.get(index + 1, 1.0))
