class_name Build
extends RefCounted
## What the carried items add up to: the stats, the module instances per hook, and the
## projectile look (style guide §4.3, docs/reference/item-visuals.md). Pure function of the item
## list in pickup order, so the same run state always gives the same behaviour and picture.
##
## Copies of one item merge into one module instance per module entry with `stacks` = copies
## (params fold their PerStack values). Different items with the same module are separate
## instances and both act (two homing items steer twice as hard); per-tick and per-spawn modules
## of the same kind are folded into one instance that combines them (ProjModule.absorb), which
## costs one call per projectile however many items carry it. Modules run in the order of the
## items' first pickup, then their order inside the item.

## Item types whose projectile skin counts ("the items the player holds").
const SKIN_TYPES: Array[String] = ["passive", "active", "trinket"]

var items: Array[ItemDef] = []
var stats := StatBlock.new()
## Every module instance, one per module entry per distinct item (for the look and reports).
var all: Array[ProjModule] = []
## The instances that run: `all` with mergeable ones folded (ProjModule.absorb).
var active: Array[ProjModule] = []
## Every shape instance before folding, with its item's quality (the render-mode rule).
var shape_sources: Array[ProjModule] = []
var fire: Array[ProjModule] = []
var shapes: Array[ProjModule] = []
var flight: Array[ProjModule] = []
var hit: Array[ProjModule] = []
var kill: Array[ProjModule] = []
var expire: Array[ProjModule] = []
var spawn_mods: Array[ProjModule] = []
var motion_mods: Array[ProjModule] = []
var range_end_mods: Array[ProjModule] = []
var render_mode := "bullet"
## The skin: {"item": item id, "skin": path, "orient": ...} from an item, or {"default": mode}.
var skin := {}
## The trail accent, or "" for none.
var trail := ""


func _init(picked: Array[ItemDef]) -> void:
	items = picked
	var first_index := {}
	var copies := {}
	var unique: Array[ItemDef] = []
	for k in picked.size():
		var item := picked[k]
		stats.add_item_stats(item.stats)
		if not first_index.has(item.id):
			first_index[item.id] = k
			copies[item.id] = 0
			unique.append(item)
		copies[item.id] += 1
	stats.compute()
	for item in unique:
		for entry in item.modules:
			var m := ModuleRegistry.create(entry["module"], entry["hook"], entry.get("params", {}), copies[item.id])
			m.quality = item.quality
			m.order = first_index[item.id]
			m.item_id = item.id
			all.append(m)
			if m.hook == ProjModule.Hook.SHAPE:
				shape_sources.append(m)
	# Fold mergeable instances of one module on one hook into the first (see ProjModule.absorb).
	var first_of := {}
	for m in all:
		var key := "%s@%d" % [m.id, m.hook]
		if m.mergeable and first_of.has(key):
			first_of[key].absorb(m)
			continue
		first_of[key] = m
		active.append(m)
		if m.uses_hook:
			match m.hook:
				ProjModule.Hook.ON_FIRE:
					fire.append(m)
				ProjModule.Hook.SHAPE:
					shapes.append(m)
				ProjModule.Hook.ON_FLIGHT:
					flight.append(m)
				ProjModule.Hook.ON_HIT:
					hit.append(m)
				ProjModule.Hook.ON_KILL:
					kill.append(m)
				ProjModule.Hook.ON_EXPIRE:
					expire.append(m)
		if m.uses_spawn:
			spawn_mods.append(m)
		if m.uses_motion:
			motion_mods.append(m)
		if m.uses_range_end:
			range_end_mods.append(m)
	_pick_look(unique, first_index)


## Style guide §4.3: (1) the shape module of the highest-quality item sets the render mode;
## (2) the highest-quality held item whose skin fits that mode sets the skin; (3) otherwise the
## theme default for the mode; (4) one trail, from the highest-quality item that has one.
## Ties on quality go to the item picked up last (by first copy); copies never change the look.
func _pick_look(unique: Array[ItemDef], first_index: Dictionary) -> void:
	var best_shape: ProjModule = null
	for m in shape_sources:
		if best_shape == null or _beats(m.quality, m.order, best_shape.quality, best_shape.order):
			best_shape = m
	render_mode = best_shape.render_mode() if best_shape != null else "bullet"
	var skin_item: ItemDef = null
	var trail_item: ItemDef = null
	for item in unique:
		if item.type not in SKIN_TYPES:
			continue
		var ps := item.projectile_sprite()
		if ps.is_empty():
			continue
		if render_mode in ps.get("fits", []):
			if skin_item == null or _beats(item.quality, first_index[item.id], skin_item.quality, first_index[skin_item.id]):
				skin_item = item
		var trail_name = ps.get("trail", null)
		if trail_name is String and not trail_name.is_empty():
			if trail_item == null or _beats(item.quality, first_index[item.id], trail_item.quality, first_index[trail_item.id]):
				trail_item = item
	if skin_item != null:
		var ps := skin_item.projectile_sprite()
		skin = {"item": skin_item.id, "skin": ps["skin"], "orient": ps.get("orient", "velocity")}
	else:
		skin = {"default": render_mode}
	trail = trail_item.projectile_sprite()["trail"] if trail_item != null else ""


static func _beats(q: int, order: int, best_q: int, best_order: int) -> bool:
	return q > best_q or (q == best_q and order > best_order)


func module_ids() -> Array[String]:
	var out: Array[String] = []
	for m in all:
		out.append(m.id)
	return out
