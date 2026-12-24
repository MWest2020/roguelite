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
## v0.7 (Mark's playtest of v0.6: "tempo ligt nog te laag ... vanaf floor 2 in principe
## overpowered"): per floor, the enemies' walking speed, the speed of their shots, how often they
## shoot, the size of the waves and the chance that a cleared room leaves an uptime (a heart).
static var floor_speed: Dictionary = {}
static var floor_shot_speed: Dictionary = {}
static var floor_fire_rate: Dictionary = {}
static var floor_wave: Dictionary = {}
static var floor_heal: Dictionary = {}
## v0.4 diminishing returns on weapon items (CoreSim): the first `stack_free` weapon items are
## free, every further one multiplies every player hit by `stack_damp`.
static var stack_free := 3
static var stack_damp := 0.92
## Room reward odds, cumulative (FloorMap): uptime (heal), firewall (shield), chest, else nothing.
static var reward_odds: Array = FloorMap.REWARD_ODDS.duplicate(true)
## Item weight per quality 0-4 (LootTable): higher is drawn more often.
static var quality_weight: Array = LootTable.QUALITY_WEIGHT.duplicate()
## Debug: every enemy falls to its first hit.
static var one_hit_kills := false
## v0.14 smarter colleagues (Mark, 17 Dec 2026: "make enemies smarter"; CoreSim, the `ai` block of
## an enemy type): factors on every type's lead and dodge chance, and the three behaviours on/off.
static var ai_lead := 1.0
static var ai_dodge := 1.0
static var ai_cover := true
static var ai_surround := true
static var ai_squad := true
static var ai_weave := true
## Off by default: measured, it made the transformed player safer (docs/reference/tuning.md v0.14).
static var ai_fall_back := false
## v0.17 each colleague its own way of moving (enemies.json `move`, CoreSim._pattern_move).
static var move_patterns := true
## v0.17 at most this many colleagues' tells start within TELL_WINDOW s in a room (bosses aside).
static var tell_cap := 2
## v0.17 how far a landed shot pushes a colleague (units; CoreSim._shot_knock). 0 = none.
static var shot_knock := 5.0


static func reset() -> void:
	player_base = StatBlock.BASE.duplicate()
	move_speed_px = StatBlock.MOVE_SPEED_PX
	shot_speed_px = StatBlock.SHOT_SPEED_PX
	player_damage_mult = 1.0
	enemy_damage_mult = 1.0
	floor_hp = {}
	floor_damage = {}
	floor_speed = {}
	floor_shot_speed = {}
	floor_fire_rate = {}
	floor_wave = {}
	floor_heal = {}
	stack_free = 3
	stack_damp = 0.92
	reward_odds = FloorMap.REWARD_ODDS.duplicate(true)
	quality_weight = LootTable.QUALITY_WEIGHT.duplicate()
	one_hit_kills = false
	ai_lead = 1.0
	ai_dodge = 1.0
	ai_cover = true
	ai_surround = true
	ai_squad = true
	ai_weave = true
	ai_fall_back = false
	move_patterns = true
	tell_cap = 2
	shot_knock = 5.0


## The factor of floor `index` (0-based, as CoreSim.floor_index) in `table`, 1.0 when not listed.
static func per_floor(table: Dictionary, index: int) -> float:
	return float(table.get(index + 1, 1.0))


## v0.7: the room reward odds of floor `index` (0-based): the uptime share times the floor's
## [floor_heal] factor, the firewall and chest shares unchanged (the rest is "nothing").
static func reward_odds_on(index: int) -> Array:
	var f := per_floor(floor_heal, index)
	if f == 1.0:
		return reward_odds
	# The shares, the uptime's scaled (never past what the other two leave), then cumulative again.
	var shares := []
	var prev := 0.0
	for o in reward_odds:
		shares.append(float(o[1]) - prev)
		prev = float(o[1])
	var others := 0.0
	for k in reward_odds.size():
		if reward_odds[k][0] != "heal":
			others += shares[k]
	var out: Array = []
	var acc := 0.0
	for k in reward_odds.size():
		var share: float = shares[k]
		if reward_odds[k][0] == "heal":
			share = clampf(share * f, 0.0, maxf(1.0 - others, 0.0))
		acc += share
		out.append([reward_odds[k][0], acc])
	return out
