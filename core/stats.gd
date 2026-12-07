class_name StatBlock
extends RefCounted
## Player stats (spec §4), computed as (base + flat) x mult in a fixed order.
##
## The order, also in docs/reference/stats.md:
##   1. base: the character's base value (BASE below until characters exist, M2);
##   2. + flat: the sum of every carried item's `flat` for that stat, in pickup order;
##   3. x mult: the product of every carried item's `mult` for that stat, in pickup order;
##   4. limits: hard floors that keep the simulation sane, the fire-rate soft cap and the
##      move-speed hard cap (spec §4);
##   5. v0.4 diminishing returns (SOFT_KNEES; Mark's playtest of 5 Dec 2026: "overpowered after
##      floor 5, during the 2nd run you one-shot every room"): damage and health keep growing
##      with every item and perk, but above a knee each extra point is worth less. No hard cap:
##      a strong build stays strong ("overpowered is a feature"), it just stops running away
##      from the enemies' curve.
## Extra copies of an item count once per copy. Nothing here clamps NaN away: a NaN stat is a
## bug in an item or module and the synergy fuzzer must see it.

const NAMES: Array[String] = [
	"health", "shield", "damage", "fireRate", "range", "shotSpeed", "moveSpeed", "luck", "themeStat",
]

## Base values. Units: health and shield in half units; damage per projectile; fireRate in shots
## per second; range in world units; shotSpeed and moveSpeed as multipliers of SHOT_SPEED_PX and
## MOVE_SPEED_PX; luck as an additive chance modifier; themeStat 0-100.
const BASE := {
	"health": 6.0, "shield": 0.0, "damage": 3.5, "fireRate": 4.0, "range": 280.0,
	"shotSpeed": 1.0, "moveSpeed": 1.0, "luck": 0.0, "themeStat": 100.0,
}
## World units per second (the room is 960x540 units, style guide §10).
## Tempo pass of 4 Dec 2026 (docs/reference/tuning.md): fire rate 2.5 -> 4.0, shots 240 -> 300,
## moving 125 -> 170.
## v0.5: 360 (300 before; the pace analysis of Mark's playtest: quicker shots feel tighter, the
## range in units is unchanged).
const SHOT_SPEED_PX := 360.0
const MOVE_SPEED_PX := 170.0

## Fire rate: above the knee each extra shot per second is worth less (sqrt growth).
const FIRE_RATE_KNEE := 8.0
## Move speed: hard cap for readability (spec §4).
const MOVE_SPEED_CAP := 2.0
## v0.4 soft knees: stat -> [knee as a multiple of the base value, power]. Above base x knee the
## value grows as base x knee x (value / (base x knee))^power: four times the knee is worth about
## twice the knee at power 0.5. Health is rounded down to whole half-hearts after the knee.
## docs/reference/stats.md, numbers measured in docs/reference/tuning.md.
const SOFT_KNEES := {"damage": [2.0, 0.55], "health": [2.5, 0.6]}
## Floors only keep the simulation meaningful (no zero-range or zero-speed shots).
const FLOORS := {
	"health": 1.0, "shield": 0.0, "damage": 0.1, "fireRate": 0.25, "range": 60.0,
	"shotSpeed": 0.3, "moveSpeed": 0.3, "luck": -10.0, "themeStat": 0.0,
}
## Upper bounds that are not gameplay caps but stability limits: shots faster than this tunnel
## through enemies at the fixed tick.
const CEILINGS := {"shotSpeed": 4.0, "range": 2000.0, "themeStat": 100.0, "health": 48.0}

## The base values of this block: BASE, or the balance file's (Tuning.player_base).
var base: Dictionary = Tuning.player_base.duplicate()
var flat := {}
var mult := {}
var values := {}


func _init() -> void:
	reset()


func reset() -> void:
	for n in NAMES:
		flat[n] = 0.0
		mult[n] = 1.0
	compute()


## Adds one item's `stats` object ({"damage": {"flat": 1, "mult": 1.2}, ...}).
func add_item_stats(item_stats: Dictionary) -> void:
	for n in NAMES:
		if not item_stats.has(n):
			continue
		var s: Dictionary = item_stats[n]
		flat[n] += float(s.get("flat", 0.0))
		mult[n] *= float(s.get("mult", 1.0))


func compute() -> void:
	for n in NAMES:
		var v: float = (float(base[n]) + flat[n]) * mult[n]
		v = maxf(v, FLOORS[n]) if not is_nan(v) else v
		# v0.4: the soft knee before the stability ceilings, so the ceiling stays the ceiling.
		if SOFT_KNEES.has(n) and not is_nan(v) and not is_inf(v):
			var knee: float = float(base[n]) * float(SOFT_KNEES[n][0])
			if v > knee:
				v = knee * pow(v / knee, float(SOFT_KNEES[n][1]))
		if CEILINGS.has(n) and not is_nan(v):
			v = minf(v, CEILINGS[n])
		values[n] = v
	values["health"] = floorf(values["health"]) if not is_nan(values["health"]) and not is_inf(values["health"]) else values["health"]
	var fr: float = values["fireRate"]
	if fr > FIRE_RATE_KNEE:
		values["fireRate"] = FIRE_RATE_KNEE + sqrt(fr - FIRE_RATE_KNEE)
	values["moveSpeed"] = minf(values["moveSpeed"], MOVE_SPEED_CAP)


func get_stat(n: String) -> float:
	return values[n]


func all_finite() -> bool:
	for n in NAMES:
		var v: float = values[n]
		if is_nan(v) or is_inf(v):
			return false
	return true
