extends TestCase
## v0.16d skin alterations (docs/plans/v0.16.md §4; Mark, 21 Dec 2026: "skins alteration (zoals de
## zonnebril etc.) voor vrijwel elk status-aanpassend item"): every status-changing item carries a
## look, every look sits in one body zone, one look per zone shows (the best item, a tie to the
## last picked up), and the shirts have a strip per character.

const ZONES := ["head_top", "ears", "eyes", "mouth", "neck", "torso", "right_hand", "left_hand", "feet", "back"]


func _it(id: String, quality: int, wear: String) -> ItemDef:
	return ItemDef.from_dict({"id": id, "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR", "type": "passive",
		"quality": quality, "pools": ["treasure"], "tags": [], "visual": {"wear": wear}})


func test_every_status_changing_item_shows_on_the_character() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var wear: Dictionary = pack.meta.get("wear", {})
	var n := 0
	for it in pack.items:
		if not WearZones.changes_status(it):
			continue
		n += 1
		var w = it.visual.get("wear", null)
		check(w is String and wear.has(w), "%s changes a stat, the movement, the swing or a status and wears a look (%s)" % [it.id, w])
	check(n >= 80, "the rule covers the status-changing items (%d)" % n)


func test_every_look_sits_in_one_zone() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var zones: Dictionary = pack.meta.get("wear_zones", {})
	for key in pack.meta.get("wear", {}):
		if str(key).begins_with("_") or str(key).begins_with("m_") or str(key).begins_with("senior_"):
			continue
		check(zones.has(key) and str(zones[key]) in ZONES, "%s has a body zone (%s)" % [key, zones.get(key, "")])
	for key in zones:
		check(str(zones[key]) in ZONES, "%s: zone %s is one of the ten" % [key, zones[key]])


func test_one_look_per_zone() -> void:
	var zones := {"hat": "head_top", "crown": "head_top", "shades": "eyes", "m_halo": ""}
	var worn := {}
	WearZones.pick([_it("a", 2, "hat"), _it("b", 3, "crown"), _it("c", 1, "shades"), _it("d", 1, "m_halo")], zones, worn)
	check(worn.has("crown") and not worn.has("hat"), "the better item wins the head")
	check(worn.has("shades") and worn.has("m_halo"), "other zones and the mutations still show")
	worn = {}
	WearZones.pick([_it("a", 2, "crown"), _it("b", 2, "hat")], zones, worn)
	check(worn.has("hat") and not worn.has("crown"), "a tie goes to the one picked up last")
	eq(worn.size(), 1, "at most one look in a zone")


func test_shirts_have_a_strip_per_character() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var variants: Dictionary = pack.meta.get("wear_variants", {})
	check(variants.has("loudshirt") and variants.has("pyjama"), "the loud shirt and the pyjama top per character")
	for key in variants:
		for c in pack.meta.get("characters", {}).get("list", []):
			var rel := str(variants[key].get(str(c["id"]), ""))
			check(not rel.is_empty() and ResourceLoader.exists(pack.dir + rel), "%s for %s" % [key, c["id"]])
