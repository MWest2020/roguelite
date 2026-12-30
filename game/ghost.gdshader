// v0.17 round 10: the player seen through a colleague standing in front of it, drawn over the crowd
// (game/main.gd _update_ghost). View only.
// Anim pass round 3 (both reviewers of round 2: the flat orange body covered a colleague's held
// pose and its tell contour): a 1 px outline of the player's silhouette in its colour, with only a
// faint fill, so the colleague in front keeps its pose and its contour readable.
shader_type canvas_item;

uniform vec4 tint : source_color = vec4(1.0, 0.75, 0.4, 1.0);
uniform float alpha = 0.45;
uniform float fill = 0.06;      // (anim pass round 5: 0.12 muddied the colleague in front)

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	float a = step(0.99, texture(TEXTURE, UV).a);      // (round 4: the baked floor shadow is see-through: not outlined)
	float n = step(0.99, texture(TEXTURE, UV + vec2(px.x, 0.0)).a) * step(0.99, texture(TEXTURE, UV - vec2(px.x, 0.0)).a)
		* step(0.99, texture(TEXTURE, UV + vec2(0.0, px.y)).a) * step(0.99, texture(TEXTURE, UV - vec2(0.0, px.y)).a);
	float edge = a * (1.0 - n);
	COLOR = vec4(tint.rgb, max(edge * min(alpha * 2.0, 0.95), a * fill));
}
