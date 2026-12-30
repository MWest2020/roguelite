class_name StyleRoomOver
extends Node2D
## Style A: a layer the room view (game/room_view.gd) draws a part of the room's back layer on.
## - `under` false, in the game's scene after the light: what stands in front of the room's
##   light (the doors, the inner walls of a closet or a hall, the furniture along the back wall
##   and the decoration), so a halo falls on the wall behind a monitor and not on the monitor.
## - `under` true, inside the lit room's own picture (game/stylea/glow_view.gd): what lies under
##   the light (the room's base, a hall's curtain, the floor's decals).

var view: Node2D
var under := false


func _draw() -> void:
	if view == null:
		return
	if under:
		view.draw_under(self)
	else:
		view.draw_over(self)
