shader_type canvas_item;
// Lore round 3 (Mark, 27 Dec 2026: "meer eldritch"): the space near Azathoth bends. The hall's floor
// (the room view's own drawing, so no copy of the screen is needed) is shifted by whole texels in a
// band round his edge, in slow travelling waves: pixel art, no blur. Shots and characters are
// drawn later, by other nodes, and never bend. game/god_view.gd sets the uniforms every frame.
uniform vec2 centre = vec2(240.0, 135.0);
uniform vec2 radii = vec2(150.0, 88.0);
uniform float t = 0.0;
uniform float amp = 0.0;
varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec2 sp = floor(SCREEN_UV / SCREEN_PIXEL_SIZE);
	vec2 p = sp - floor(centre);
	float e = length(p / max(radii, vec2(1.0)));
	float k = amp * clamp(1.0 - abs(e - 1.12) * 2.0, 0.0, 1.0);
	vec2 off = vec2(round(sin(sp.y * 0.33 + t * 2.6) * k * 1.6), round(sin(sp.x * 0.21 - t * 1.9) * k * 0.9));
	COLOR = texture(TEXTURE, UV + off * TEXTURE_PIXEL_SIZE) * tint;
}
