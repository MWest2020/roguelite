class_name WearZones
extends RefCounted
## v0.16 skin alterations (docs/plans/v0.16.md §4.3, Mark's V3 of 23 Dec 2026: OK): which looks the
## character wears. One look per body zone (theme.json `wear_zones`: wear key -> zone); in a zone
## the item of the highest quality shows, a tie goes to the one picked up last (`items` in pickup
## order). A look without a zone (the mutations) always shows.


static func pick(items: Array, zones: Dictionary, worn: Dictionary) -> void:
	var best := {}
	var order := 0
	for it in items:
		order += 1
		var w = it.visual.get("wear", null)
		if not w is String:
			continue
		var z := str(zones.get(w, ""))
		if z.is_empty():
			worn[w] = true
			continue
		var b = best.get(z, null)
		if b == null or it.quality > int(b[0]) or (it.quality == int(b[0]) and order > int(b[1])):
			best[z] = [it.quality, order, w]
	for z in best:
		worn[best[z][2]] = true


## v0.16 §4.1: an item that changes a stat, the movement or the swing, applies a status or sets one
## off carries a look.
static func changes_status(it: ItemDef) -> bool:
	if not it.stats.is_empty() or not it.movement.is_empty() or not it.swing.is_empty() or not it.triggers.is_empty() \
			or not it.status_mods.is_empty():
		return true
	for t in it.tags:
		if t.begins_with("status:"):
			return true
	for m in it.modules:
		if str(m.get("module", "")) == "status":
			return true
	return false
