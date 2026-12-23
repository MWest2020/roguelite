extends TestCase
## v0.16a the eight status passives of docs/plans/v0.16.md §3 (#33-40): in the theme, each with its
## trigger or status rule and a look; the Loud Shirt gives Weekend after a cleared room in a real sim.

const F := preload("res://tests/lib/fixtures.gd")
const IDS := ["b_hawaihemd", "b_pyjamashirt", "b_stofmasker", "b_deadline_hoofdband", "b_pantoffels", "b_papieren_kroon",
	"b_lanyard_vol_pasjes", "b_vierdaagse_werkweek"]


func test_the_eight_status_passives() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for id in IDS:
		var it := pack.item(id)
		check(it != null, "%s exists" % id)
		if it == null:
			continue
		check(not it.triggers.is_empty() or not it.status_mods.is_empty(), "%s sets a status off or changes one" % id)
		check(it.visual.get("wear", null) is String, "%s shows on the character" % id)
		var tagged := false
		for t in it.tags:
			tagged = tagged or t.begins_with("status:")
		check(tagged, "%s is tagged with its status" % id)


func test_loud_shirt_gives_weekend_after_a_cleared_room() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var shirt := pack.item("b_hawaihemd")
	if not check(shirt != null, "the Loud Shirt exists"):
		return
	var s := F.sim([shirt])
	var e := F.add_enemy(s, F.at(200, 0), 1)
	s.damage_enemy(e, 1000.0, 0)
	F.run(s, 3)
	check(s.player_status_left("weekend") > 5.0, "six seconds of Weekend")
