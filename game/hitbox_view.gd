extends Node2D
## The player's hitbox, drawn on top of everything (style guide §3 rule 1): a 4x4 white core
## (the Core's hitbox: radius CoreSim.PLAYER_RADIUS = 4 world units = 2 game pixels, since v0.2)
## in an ink ring, a player-orange square around it and an outer ink ring, so it reads on any floor.

var sim: CoreSim
var pal := {}


func _draw() -> void:
	if sim == null:
		return
	var p := GameView.to_screen(sim.player_pos)
	draw_rect(Rect2(p - Vector2(6, 6), Vector2(12, 12)), pal["ink"])
	draw_rect(Rect2(p - Vector2(5, 5), Vector2(10, 10)), pal["player"])
	draw_rect(Rect2(p - Vector2(4, 4), Vector2(8, 8)), pal["ink"])
	draw_rect(Rect2(p - Vector2(2, 2), Vector2(4, 4)), Color.WHITE)
