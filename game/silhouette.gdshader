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

// v0.17 the held tell's threat contour (art/v017/CONTRACT.md): lemon, vermilion, orchid, and the
// round-2 yellow, orange and lilac. A hit flash keeps it, and it gets no rim of its own.
bool is_contour(vec4 c) {
	vec3 k = c.rgb;
	return c.a > 0.99 && (distance(k, vec3(1.0, 0.941, 0.353)) < 0.06 || distance(k, vec3(1.0, 0.29, 0.169)) < 0.06
		|| distance(k, vec3(0.847, 0.588, 1.0)) < 0.06 || distance(k, vec3(1.0, 0.91, 0.329)) < 0.06
		|| distance(k, vec3(1.0, 0.604, 0.235)) < 0.06 || distance(k, vec3(0.788, 0.643, 1.0)) < 0.06);
}

float solid(vec4 c) {
	return is_contour(c) ? 0.0 : step(0.99, c.a);
}

void fragment() {
	vec4 tex = texture(TEXTURE, UV);
	// v0.17 a hit flash: a modulate of 3.0 or more (main.gd HIT_FLASH) turns the fill warm white,
	// but keeps the ink and the tell's contour, so the pose and the threat still read.
	if (v_mod.r > 2.4 && tex.a >= 0.01) {
		// Round 6: a red over 2.9 is the full flash, 2.4-2.9 the half one (bosses, wind-ups).
		float amt = v_mod.r > 2.9 ? 0.58 : 0.36;
		float luma = dot(tex.rgb, vec3(0.299, 0.587, 0.114));
		if (is_contour(tex) || luma < 0.22) {
			COLOR = vec4(tex.rgb, tex.a * v_mod.a);
		} else {
			COLOR = vec4(mix(tex.rgb, vec3(1.0, 0.97, 0.9), amt), tex.a * v_mod.a);
		}
	}
	// v0.17 round 4: the tell's pulse, at the aim lock and just before it goes, for every move kind:
	// a blue channel of 2 or more (main.gd contour_pulse) turns the threat contour white for those
	// ticks; the rest is drawn with the band tint (blue minus 2).
	if (v_mod.b > 1.9 && v_mod.r < 2.0 && tex.a >= 0.01) {
		vec4 tint = vec4(v_mod.rg, v_mod.b - 2.0, v_mod.a);
		COLOR = is_contour(tex) ? vec4(1.0, 1.0, 1.0, tex.a * v_mod.a) : tex * tint;
	}
	if (rim_alpha > 0.0 && tex.a < 0.01) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		float n = solid(texture(TEXTURE, UV + vec2(px.x, 0.0)));
		n = max(n, solid(texture(TEXTURE, UV - vec2(px.x, 0.0))));
		n = max(n, solid(texture(TEXTURE, UV + vec2(0.0, px.y))));
		n = max(n, solid(texture(TEXTURE, UV - vec2(0.0, px.y))));
		if (n > 0.0) {
			COLOR = vec4(rim_color.rgb, rim_alpha * v_mod.a);
		}
	}
}
