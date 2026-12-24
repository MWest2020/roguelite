// v0.17 round 10: the player seen through a colleague standing in front of it: its silhouette in
// one flat colour at a fixed alpha, drawn over the crowd (game/main.gd _update_ghost). View only.
shader_type canvas_item;

uniform vec4 tint : source_color = vec4(1.0, 0.75, 0.4, 1.0);
uniform float alpha = 0.45;

void fragment() {
	vec4 tex = texture(TEXTURE, UV);
	COLOR = vec4(tint.rgb, step(0.5, tex.a) * alpha);
}
