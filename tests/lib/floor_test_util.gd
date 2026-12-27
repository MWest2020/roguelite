extends RefCounted
## A floor-mode CoreSim on the game's own data (the same set-up as test_floor.gd floor_sim).


static func sim(code: String) -> CoreSim:
	var pack := ThemePack.open("b_helpdesk")
	return CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(), "wave_sizes": [12],
		"room_templates": pack.room_templates, "band_templates": pack.band_templates, "god_mode": true, "floor": true, "item_pool": pack.base_items(),
		"floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}), "levels": pack.level_config()})
