class_name ItemDef
extends Resource
## One item, read from its JSON file (spec §6.5, §11: "ingelezen in typed Resource-objecten").
## `name` and `flavor` are translation keys (AGENTS.md rule 9); the theme's CSV holds the text.
## Validate the JSON with ItemSchema before building an ItemDef from it.

@export var id: String
@export var theme: String
@export var name: String
@export var flavor: String
@export var type: String
@export var quality: int
@export var pools: PackedStringArray
@export var tags: PackedStringArray
@export var stats: Dictionary
## Lore phase 3 (The Thousandth Mask): stat blocks of which one counts per floor instead of
## `stats`, picked from the run's seed and the floor (CoreSim.set_items; no RNG stream drawn).
@export var rotate: Array
@export var modules: Array[Dictionary]
@export var visual: Dictionary
## Active items (type "active"): {effect, seconds, charges}; empty otherwise.
@export var active: Dictionary
## Familiars (type "familiar"): {kind, interval, damageMult, sprite}; empty otherwise.
@export var familiar: Dictionary
## v0.7 movement (ItemSchema.MOVEMENT_KEYS): slide, bounce, ram, knockback, wall stun, fire alarm;
## empty for items that do not change how the player moves.
@export var movement: Dictionary
## v0.12 the lash (ItemSchema.LASH_KEYS): {reach, cooldown, hold, pull, damage}; empty for none.
@export var lash: Dictionary
## v0.13 (Mark, 16 Dec 2026: "Still missing melee options ... a big beam special ... a sword-release
## style power ... a hunter"): swing (melee, ItemSchema.SWING_KEYS), beam (a charged beam,
## BEAM_KEYS) and hunt (the hunt streak, HUNT_KEYS); empty for none.
@export var swing: Dictionary
@export var beam: Dictionary
@export var hunt: Dictionary
## v0.14 bill (the Local Model: ItemSchema.BILL_KEYS) and senior (the Super Senior meter:
## SENIOR_KEYS); empty for none.
@export var bill: Dictionary
@export var senior: Dictionary
## v0.15b a legendary item (ItemSchema.LEGENDARY_KEYS): drawn once per run from its own stream
## (CoreSim._plan_legendaries) instead of from a pool; empty for an ordinary item.
@export var legendary: Dictionary
@export var unlock: String
## v0.16 (docs/plans/v0.16.md §2.3, §5): triggers (ItemSchema.TRIGGER_ONS: what sets a status off
## on the player or a colleague) and status_mods (ItemSchema.STATUS_MOD_KEYS: immunity, duration
## factors, fire rate in a zone); empty for none.
@export var triggers: Array
@export var status_mods: Dictionary


static func from_dict(d: Dictionary) -> ItemDef:
	var item := ItemDef.new()
	item.id = d["id"]
	item.theme = d.get("theme", "")
	item.name = d.get("name", "")
	item.flavor = d.get("flavor", "")
	item.type = d.get("type", "passive")
	item.quality = int(d.get("quality", 0))
	item.pools = PackedStringArray(d.get("pools", []))
	item.tags = PackedStringArray(d.get("tags", []))
	item.stats = d.get("stats", {})
	var rot = d.get("rotate", [])
	item.rotate = rot if rot is Array else []
	for m in d.get("modules", []):
		item.modules.append(m)
	item.visual = d.get("visual", {})
	var a = d.get("active", {})
	item.active = a if a is Dictionary else {}
	var f = d.get("familiar", {})
	item.familiar = f if f is Dictionary else {}
	var mv = d.get("movement", {})
	item.movement = mv if mv is Dictionary else {}
	var ls = d.get("lash", {})
	item.lash = ls if ls is Dictionary else {}
	for k in ["swing", "beam", "hunt", "bill", "senior", "legendary"]:
		var v = d.get(k, {})
		item.set(k, v if v is Dictionary else {})
	item.unlock = d.get("unlock", "default")
	var tr = d.get("triggers", [])
	item.triggers = tr if tr is Array else []
	var sm = d.get("statusMods", {})
	item.status_mods = sm if sm is Dictionary else {}
	return item


## The item's projectile skin object, or an empty dictionary.
func projectile_sprite() -> Dictionary:
	var ps = visual.get("projectileSprite", null)
	return ps if ps is Dictionary else {}
