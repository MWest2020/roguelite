class_name StyleRoomOver
extends Node2D
## Style A: what of the room's back layer stands in front of the room's light (the doors, the
## inner walls of a closet or a hall, the furniture along the back wall and the decoration). The
## light pass (game/stylea/glow_view.gd) lies between the room's base and this layer, so a halo
## falls on the wall behind a monitor and not on the monitor, and the beam starts under the door.
## The drawing itself is the room view's (game/room_view.gd `draw_over`).

var view: Node2D


func _draw() -> void:
	if view != null:
		view.draw_over(self)
