extends TestCase
## Headless smoke: the game scene loads the theme, builds the room, the bot moves and fires, and
## module-made projectiles appear, with no script or engine error along the way.

const MAIN := preload("res://game/main.tscn")


func test_room_spawns_and_fires() -> void:
	var main = MAIN.instantiate()
	main.config = {"seed": "SMOKE001", "bot": true, "god_mode": true,
		"items": ["b_recursief_ticket", "b_tentakel_muis", "b_cc_iedereen", "b_gemorste_koffie", "b_stroompiek"]}
	tree.root.add_child(main)
	var max_proj := 0
	var children := 0
	var first_skin = null
	for f in 360:
		await tree.physics_frame
		if f == 0:
			# The skin of the starting build (a cleared room may add an item later).
			first_skin = main.sim.build.skin.get("item")
		max_proj = maxi(max_proj, main.sim.proj.count)
		for i in main.sim.proj.count:
			if main.sim.proj.depth[i] > 0:
				children += 1
	check(main.sim.enemies.count > 0 or main.sim.defeated_total > 0, "the room has enemies")
	check(max_proj > 3, "projectiles were fired (max %d)" % max_proj)
	check(children > 0, "module-spawned projectiles appeared")
	check(main.sim.defeated_total > 0, "the bot freed a colleague")
	eq(first_skin, "b_tentakel_muis", "the build's skin")
	main.queue_free()
	await tree.process_frame
