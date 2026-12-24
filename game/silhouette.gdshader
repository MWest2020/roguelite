// v0.14 readable silhouettes (Mark, 17 Dec 2026: "clearer sprite details (like the clarity of a
// top-down roguelite with readable silhouettes)"). The ink outline of a sprite drowns on the dark
// floors (the deep sea, the cloud, the conclave: floor luminance 22-28, the ink is 19), and so do
// dark suits. Every transparent pixel next to a solid one gets a thin cool rim light, stronger on
// the dark floors (theme.json `silhouette`, per band look). The half-alpha floor shadow is not
// rimmed (only fully solid neighbours count). The rim keeps its own colour (the band tint and the
// hit flash do not tint it), only the sprite's alpha. Every frame of a character strip has an
// empty first and last column (tests/unit/test_v14_art.gd), so a neighbour sample never reads
// the next frame. View only.
shader_type canvas_item;

uniform vec4 rim_color : source_color = vec4(0.784, 0.839, 1.0, 1.0);
uniform float rim_alpha = 0.3;

varying vec4 v_mod;

void vertex() {
	v_mod = COLOR;
}

void fragment() {
	// v0.17 a hit flash: a modulate of 3.0 or more (main.gd HIT_FLASH) draws the sprite flat warm
	// white, ink included, so the flash reads as a hit and not as a pale wash.
	if (v_mod.r > 2.9 && texture(TEXTURE, UV).a >= 0.01) {
		COLOR = vec4(1.0, 0.97, 0.9, texture(TEXTURE, UV).a);
	}
	if (rim_alpha > 0.0 && texture(TEXTURE, UV).a < 0.01) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		float n = step(0.99, texture(TEXTURE, UV + vec2(px.x, 0.0)).a);
		n = max(n, step(0.99, texture(TEXTURE, UV - vec2(px.x, 0.0)).a));
		n = max(n, step(0.99, texture(TEXTURE, UV + vec2(0.0, px.y)).a));
		n = max(n, step(0.99, texture(TEXTURE, UV - vec2(0.0, px.y)).a));
		if (n > 0.0) {
			COLOR = vec4(rim_color.rgb, rim_alpha * v_mod.a);
		}
	}
}
