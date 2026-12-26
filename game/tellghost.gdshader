// Anim pass round 5 (both reviewers of round 4: colleagues crowding round the player hid the held
// tells): a colleague's held tell, drawn again over the crowd while a colleague or the player
// stands in front of it (game/main.gd _update_tell_ghosts): only its threat contour (the 1 px
// lemon, vermilion, orchid, yellow, orange or lilac line of art/v017/CONTRACT.md), nothing else,
// so the pose in front stays as it is and the threat still reads. The pulse (a blue of 2 or more,
// silhouette.gdshader) turns it white here too. View only.
shader_type canvas_item;

varying vec4 v_mod;

void vertex() {
	v_mod = COLOR;
}

bool is_contour(vec4 c) {
	vec3 k = c.rgb;
	return c.a > 0.99 && (distance(k, vec3(1.0, 0.941, 0.353)) < 0.06 || distance(k, vec3(1.0, 0.29, 0.169)) < 0.06
		|| distance(k, vec3(0.847, 0.588, 1.0)) < 0.06 || distance(k, vec3(1.0, 0.91, 0.329)) < 0.06
		|| distance(k, vec3(1.0, 0.604, 0.235)) < 0.06 || distance(k, vec3(0.788, 0.643, 1.0)) < 0.06);
}

void fragment() {
	vec4 tex = texture(TEXTURE, UV);
	if (is_contour(tex)) {
		COLOR = (v_mod.b > 1.9 && v_mod.r < 2.0) ? vec4(1.0, 1.0, 1.0, 1.0) : vec4(tex.rgb, 1.0);
	} else {
		COLOR = vec4(0.0);
	}
}
