shader_type canvas_item;
render_mode unshaded;
// Lore round 3 (Mark, 27 Dec 2026: "Beter, maar mag groter en meer eldritch. Azathoth verwacht ik
// half scherm grootte"): Azathoth himself, drawn per game pixel (the game renders at 480x270, so
// every fragment is one pixel): a formless, bubbling mass with writhing pseudopods, blind voids
// that open and close (no pupils, no whites: not eyes), a chromatic edge, his amorphous dancers
// circling him and, in his third phase, the corporate AI's clamps half swallowed by him. Colours
// are snapped to a small palette with a 4x4 Bayer dither, so it stays pixel art. View only
// (game/god_view.gd feeds the uniforms from the sim); no gore, nothing for an all-ages game.

uniform vec2 size = vec2(460.0, 300.0);
uniform vec2 centre = vec2(230.0, 150.0);
uniform vec2 radii = vec2(150.0, 88.0);
uniform float t = 0.0;
uniform float awake = 0.0;
uniform float grow = 1.0;
uniform float clamped = 0.0;
uniform float flash = 0.0;
uniform float tell = 0.0;
uniform float alpha = 1.0;
// Art pass (lore-q3 section 25): `pull` 0-1, the drain as a pull-in: at the power-off his mass is
// drawn into `sink` (the rack, in pixels from his centre) along swirling arms, not shrunk; `vsq`:
// how far he is flattened so his body stays under the HUD band (his voids follow).
uniform float pull = 0.0;
uniform vec2 sink = vec2(0.0, 29.0);
uniform float vsq = 1.0;
uniform int dancer_n = 0;
uniform vec4 dancers[6];

const vec3 INK = vec3(7.0, 4.0, 13.0) / 255.0;
const vec3 D0 = vec3(10.0, 6.0, 19.0) / 255.0;
const vec3 D1 = vec3(17.0, 10.0, 30.0) / 255.0;
const vec3 D2 = vec3(27.0, 17.0, 45.0) / 255.0;
const vec3 D3 = vec3(40.0, 27.0, 66.0) / 255.0;
const vec3 D4 = vec3(58.0, 40.0, 94.0) / 255.0;
const vec3 RIM = vec3(132.0, 112.0, 196.0) / 255.0;
const vec3 RIM_HI = vec3(206.0, 190.0, 255.0) / 255.0;
const vec3 VOID = vec3(3.0, 2.0, 7.0) / 255.0;
const vec3 STAR = vec3(176.0, 168.0, 224.0) / 255.0;
const vec3 FRINGE_A = vec3(150.0, 64.0, 236.0) / 255.0;
const vec3 FRINGE_B = vec3(64.0, 196.0, 236.0) / 255.0;
const vec3 TEAL = vec3(78.0, 138.0, 136.0) / 255.0;
const vec3 TEAL_HI = vec3(122.0, 184.0, 176.0) / 255.0;
const vec3 TEAL_SH = vec3(42.0, 84.0, 88.0) / 255.0;
const vec3 CABLE_HI = vec3(190.0, 244.0, 232.0) / 255.0;
const vec3 DANCER = vec3(22.0, 14.0, 38.0) / 255.0;
const vec3 DANCER_RIM = vec3(201.0, 178.0, 255.0) / 255.0;

float bayer(vec2 px) {
	ivec2 q = ivec2(mod(px, 4.0));
	int i = q.x + q.y * 4;
	int m[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[i]) + 0.5) / 16.0;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float smin(float a, float b, float k) {
	float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
	return mix(b, a, h) - k * h * (1.0 - h);
}

float seg(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a;
	vec2 ba = b - a;
	float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
	return length(pa - ba * h);
}

// The body without its pseudopods: a wobbling ellipse with lumps that swell and sink.
float body(vec2 p, vec2 r) {
	float ang = atan(p.y, p.x);
	float wob = 5.0 * sin(ang * 5.0 + t * 1.1) + 3.0 * sin(ang * 9.0 - t * 1.7) + 2.0 * sin(ang * 14.0 + t * 2.6);
	wob *= mix(0.35, 1.0, awake);
	float d = (length(p / r) - 1.0) * min(r.x, r.y) - wob * grow;
	for (int i = 0; i < 6; i++) {
		float fi = float(i);
		float a = fi * 1.047 + 0.4 + 0.25 * sin(t * 0.3 + fi);
		vec2 c = r * vec2(cos(a), sin(a)) * 0.92;
		float lr = (11.0 + 9.0 * sin(t * (0.5 + 0.13 * fi) + fi * 1.9)) * grow;
		d = smin(d, length(p - c) - lr, 9.0);
	}
	return d;
}

// The pseudopods: eight limbs from his sides and lower flanks, each a chain of tapering capsules
// that writhes (a travelling wave along it) and reaches out and back.
float limbs(vec2 p, vec2 r, float reach) {
	float d = 1e5;
	if (reach <= 0.01) {
		return d;
	}
	float angs[8] = float[8](-0.21, 0.24, 0.66, 1.08, 2.06, 2.48, 2.90, 3.35);
	for (int i = 0; i < 8; i++) {
		float fi = float(i);
		float a = angs[i];
		vec2 dir = normalize(vec2(cos(a) / r.x, sin(a) / r.y));
		vec2 perp = vec2(-dir.y, dir.x);
		vec2 base = r * vec2(cos(a), sin(a)) * 0.8;
		float len = (58.0 + 34.0 * sin(t * 0.55 + fi * 2.1)) * reach;
		// (cheap reject: this limb's reach)
		if (length(p - base) > len + 16.0) {
			continue;
		}
		vec2 prev = base;
		for (int k = 1; k <= 5; k++) {
			float s = len * float(k) / 5.0;
			float sway = sin(s * 0.07 - t * 2.2 + fi * 1.3) * 11.0 * (s / max(len, 1.0));
			vec2 cur = base + dir * s + perp * sway;
			float th = mix(9.0, 1.6, float(k) / 5.0);
			d = min(d, seg(p, prev, cur) - th);
			prev = cur;
		}
	}
	return d;
}

// One dancer: a mindless amorphous shape that flops (its lobes swell and sink in turn); no face,
// no eyes, no outline but its own pale rim, which is how it reads as a thing that stops shots.
float dancer(vec2 q, vec4 dn) {
	float ph = dn.w;
	vec2 hs = dn.zz * vec2(1.0, 0.86);
	float d = (length(q / (hs * vec2(1.0 + 0.12 * sin(t * 4.0 + ph), 1.0 - 0.12 * sin(t * 4.0 + ph)))) - 1.0) * hs.y;
	for (int i = 0; i < 4; i++) {
		float fi = float(i);
		float a = ph + fi * 1.57 + t * (1.2 + 0.4 * fi);
		vec2 c = vec2(cos(a), sin(a) * 0.75) * hs * (0.7 + 0.25 * sin(t * 3.0 + fi));
		d = smin(d, length(q - c) - hs.y * (0.26 + 0.2 * sin(t * 5.0 + fi * 2.0 + ph)), 3.0);
	}
	// and a ragged, flopping outline
	d += 1.5 * sin(atan(q.y, q.x) * 4.0 + t * 3.0 + ph);
	return d;
}

// A dancer's colour: a filled body (lit from the upper left, darker below, dithered), a px of pale
// rim on its lit side, an ink edge, and one small blind void that drifts over it.
vec4 dancer_col(vec2 q, vec4 dn, float bx) {
	float dd = dancer(q, dn);
	if (dd >= 1.0) {
		return vec4(0.0);
	}
	if (dd >= 0.0) {
		return vec4(INK, 1.0);
	}
	vec2 hs = dn.zz;
	float lit = clamp(0.5 + (-q.x - q.y) / (hs.x * 2.4), 0.0, 1.0);
	vec3 c = lit > bx ? D4 : D3;
	if (q.y > hs.y * 0.35 && bx > 0.4) {
		c = D2;
	}
	if (dd > -1.5 && (q.x + q.y) < 0.0) {
		c = DANCER_RIM;
	}
	vec2 vp = vec2(sin(t * 0.9 + dn.w) * hs.x * 0.3, -hs.y * 0.15 + cos(t * 0.7 + dn.w) * hs.y * 0.15);
	if (length((q - vp) / vec2(3.0, 1.6)) < 1.0) {
		c = VOID;
	}
	return vec4(c, 1.0);
}

// The clamps of phase 3: three teal brackets, uneven, each half swallowed: the mass flows over
// its inner jaw. Returns colour in rgb and coverage in a.
vec4 clamps(vec2 p, vec2 r, float dbody) {
	vec4 out_c = vec4(0.0);
	// three, uneven: big on his left flank, a narrow one on his right, a small one low on the right
	vec2 spots[3] = vec2[3](vec2(-0.86, 0.18), vec2(0.9, -0.22), vec2(0.5, 0.74));
	vec2 sizes[3] = vec2[3](vec2(44.0, 34.0), vec2(40.0, 24.0), vec2(28.0, 22.0));
	for (int i = 0; i < 3; i++) {
		vec2 c = spots[i] * r;
		vec2 hs = sizes[i] * 0.5;
		vec2 q = p - c;
		vec2 aq = abs(q);
		float jaw = 6.0;
		// the opening faces into his body
		vec2 into = normalize(-c);
		float along = dot(q, into);
		float across = abs(dot(q, vec2(-into.y, into.x)));
		bool open = along > 0.0 && across < max(hs.x, hs.y) - jaw;
		bool in_out = aq.x <= hs.x && aq.y <= hs.y;
		bool in_in = aq.x <= hs.x - jaw && aq.y <= hs.y - jaw;
		// his mass flows over the inner half (half swallowed), wobbling
		float swallow = along - 2.0 + 4.0 * sin(t * 1.3 + float(i) * 2.0 + (q.x + q.y) * 0.25);
		bool metal = in_out && !in_in && !open;
		if (metal && swallow < 0.0) {
			float edge = min(hs.x - aq.x, hs.y - aq.y);
			float inner = min(aq.x - (hs.x - jaw), aq.y - (hs.y - jaw));
			vec3 col = TEAL;
			if (edge < 1.0 || (inner >= 0.0 && inner < 1.0)) {
				col = INK;
			} else if (edge < 2.0 && q.y < 0.0) {
				col = TEAL_HI;
			} else if (q.y > hs.y - jaw + 1.0) {
				col = TEAL_SH;
			}
			// a status light on the clamp, blinking
			if (length(q - vec2(-hs.x + 3.5, -hs.y + 3.5)) < 1.2 && mod(t * 2.0 + float(i), 2.0) < 1.0) {
				col = vec3(1.0, 0.82, 0.36);
			}
			out_c = vec4(col, 1.0);
		} else if (metal && swallow < 2.0) {
			// where his mass laps over it: a px of his rim
			out_c = vec4(RIM, 1.0);
		}
		// the cable up to the corporate cloud, sagging a little: a two px teal core in an ink edge
		// (four px in all, so it holds at a phone's 1.4x), with pale packets crawling up it: the
		// migration, seen
		float cx = floor(c.x + sin((p.y - c.y) * 0.05 + float(i)) * 3.0);
		float dxc = p.x - cx;
		if (dxc > -2.5 && dxc < 1.5 && p.y < c.y - hs.y + 1.0 && p.y > -centre.y) {
			if (dxc < -1.5 || dxc > 0.5) {
				out_c = vec4(INK, 1.0);
			} else {
				float run = mod(p.y + t * 26.0 + float(i) * 5.0, 14.0);
				out_c = vec4(run < 4.0 ? CABLE_HI : (dxc < -0.5 ? TEAL_HI : TEAL), 1.0);
			}
		}
	}
	return out_c;
}

void fragment() {
	vec2 px = floor(UV * size);
	vec2 p = px - floor(centre);
	vec2 r = radii * max(grow, 0.001);
	// his own edge bends with the space round him (whole pixels, a band at his edge)
	float eb = length(p / r);
	float kb = awake * clamp(1.0 - abs(eb - 1.0) * 2.5, 0.0, 1.0);
	p += vec2(round(sin(px.y * 0.33 + t * 2.6) * kb * 1.6), round(sin(px.x * 0.21 - t * 1.9) * kb * 0.9));
	// the pull-in: every pixel shows the mass from further out along its own line to the sink,
	// turned a little (the swirl), so he streams into the rack; some directions lag (the arms)
	vec2 p0 = p;
	float sc = 1.0;
	if (pull > 0.0) {
		vec2 q = p - sink;
		float rad = length(q);
		float ang = atan(q.y, q.x + 0.0001);
		// (the last arm is in by four fifths of the way, when the rack lights: object_layer HUSK_AT)
		float e = 3.4 * pow(min(pull / 0.8, 1.0), 2.4);
		sc = clamp(1.0 - e * (1.0 + 0.45 * sin(ang * 5.0 + 0.7) + 0.25 * sin(ang * 11.0 - 1.9)), 0.0, 1.0);
		float sw = pull * 1.8 * exp(-rad / 110.0);
		q = vec2(q.x * cos(sw) - q.y * sin(sw), q.x * sin(sw) + q.y * cos(sw));
		p = sc > 0.02 ? sink + q / sc : vec2(1e4);
	}
	// (cheap: far outside his reach only the dancers can be there)
	float d = 1e5;
	float db = 1e5;
	float dl = 1e5;
	if (grow > 0.0 && length(p / (r + vec2(104.0) * grow)) < 1.0) {
		db = body(p, r);
		dl = limbs(p, r, awake * grow);
		d = smin(db, dl, 6.0) * sc;
	}
	vec4 col = vec4(0.0);
	float bx = bayer(px);
	// dancers behind him (the far side of their ring)
	for (int i = 0; i < dancer_n; i++) {
		vec4 dn = dancers[i];
		if (dn.y >= 0.0 || length(p - dn.xy) > dn.z * 2.0) {
			continue;
		}
		vec4 dc = dancer_col(p - dn.xy, dn, bx);
		if (dc.a > 0.0) {
			col = vec4(dc.rgb * 0.8, 1.0);
		}
	}
	// the chromatic edge: a fringe just outside his edge, violet on the right, cyan on the left,
	// a px or two wide and flickering (only awake)
	if (d >= 0.0 && awake > 0.05) {
		vec2 n = normalize(p / (r * r) + vec2(0.0001));
		float w = 1.0 + 1.6 * awake * (0.5 + 0.5 * sin(t * 7.0 + p.y * 0.21));
		if (d < w) {
			col = vec4(n.x > 0.0 ? FRINGE_A : FRINGE_B, 0.9);
		}
	}
	if (d < 0.0) {
		float depth = -d;
		// the mass: darker inside, a lighter cast from the upper left, mottled
		float shade = clamp(0.55 - depth / 70.0 + (-p.x - p.y) / 900.0, 0.0, 1.0);
		shade += (hash(floor(px / 3.0) + floor(t * 2.0)) - 0.5) * 0.08;
		vec3 ramp[5] = vec3[5](D0, D1, D2, D3, D4);
		float sv = shade * 4.0;
		int i0 = int(clamp(floor(sv), 0.0, 3.0));
		vec3 c = (fract(sv) > bx) ? ramp[i0 + 1] : ramp[i0];
		// bubbling: two sizes of cells (big and slow, small and quick) whose bubble swells and
		// pops; a bubble shows as a darker hollow with a lit rim on its upper side only, and only
		// some cells have one, so the surface does not read as a pattern
		for (int s = 0; s < 2; s++) {
			float cs = s == 0 ? 23.0 : 11.0;
			vec2 drift = s == 0 ? vec2(t * 2.0, -t * 3.5) : vec2(-t * 3.0, -t * 6.0);
			vec2 q = (p + drift) / cs;
			vec2 cell = floor(q);
			vec2 f = q - cell;
			float h = hash(cell + float(s) * 17.0);
			if (h < 0.45 || depth < 4.0) {
				continue;
			}
			float br = fract(t * (0.15 + 0.22 * h) + h) * 0.4;
			vec2 bc = vec2(0.3 + 0.4 * h, 0.3 + 0.4 * fract(h * 7.3));
			vec2 bv = f - bc;
			float bd = length(bv);
			if (br > 0.07 && abs(bd - br) < 0.07 && bv.y < 0.0) {
				c = mix(D2, D4, awake * 0.8);
			} else if (bd < br) {
				c = D1;
			}
		}
		// the limbs are a shade lighter, with a dark core line
		if (dl < db && dl < -2.0 && dl > -3.5) {
			c = D3;
		}
		// the blind voids: they open as he wakes, close now and then, hold stars; no pupils
		vec4 voids[7] = vec4[7](vec4(-74.0, -22.0, 15.0, 8.0), vec4(-28.0, -50.0, 10.0, 6.0), vec4(26.0, -36.0, 17.0, 9.0),
			vec4(82.0, -8.0, 11.0, 7.0), vec4(-44.0, 18.0, 9.0, 6.0), vec4(52.0, 26.0, 13.0, 7.0), vec4(-2.0, -8.0, 7.0, 5.0));
		for (int k = 0; k < 7; k++) {
			vec4 v = voids[k];
			vec2 vc = v.xy * grow * vec2(1.0, vsq);
			if (abs(p.x - vc.x) > v.z + 6.0 || abs(p.y - vc.y) > v.w + 8.0) {
				continue;
			}
			float fk = float(k);
			float blink = smoothstep(0.0, 0.08, abs(fract(t * (0.09 + 0.017 * fk) + fk * 0.37) - 0.5) - 0.42);
			float open_k = mix(0.12, 1.0, awake * (1.0 - blink * 0.85));
			vec2 vr = vec2(v.z, max(v.w * open_k * vsq, 0.6)) * grow;
			vec2 dv = p - vc;
			// a ragged hollow, not an eye: its edge wavers
			float e = length(dv / vr) * (1.0 + 0.16 * sin(atan(dv.y, dv.x) * 5.0 + fk * 1.7 + t * 0.8));
			if (e < 1.0) {
				c = VOID;
				if (hash(floor(p) + fk * 3.1) > 0.993 && sin(t * 3.0 + fk + p.x) > 0.0) {
					c = STAR;
				}
			} else if (e < 1.0 + 1.5 / vr.y) {
				c = mix(D3, RIM, clamp(tell, 0.0, 1.0));
			} else if (e < 1.0 + 3.5 / vr.y && bx < 0.35 * awake) {
				c = D4;
			}
		}
		// his rim: a px of pale lilac (white on a hit)
		if (depth < 1.5) {
			c = flash > 0.0 ? vec3(1.0) : mix(D4, RIM, 0.35 + 0.65 * awake);
		}
		col = vec4(c, 1.0);
	}
	// the pull-in's streaks: outside what is left of him, thin pale dashes fly inwards along the
	// swirl's lines (a brighter head leading), and a last ring closes on the rack
	if (pull > 0.02 && pull < 1.0 && d >= 0.0) {
		vec2 q0 = p0 - sink;
		float rad0 = length(q0);
		float a0 = (atan(q0.y, q0.x + 0.0001) + pull * 1.8 * exp(-rad0 / 110.0)) * 28.0 / 6.2832;
		float lane = mod(floor(a0), 28.0);
		float h = hash(vec2(lane, 3.0));
		float ph = fract(rad0 / 46.0 + t * 2.4 + h * 7.0);
		float off = abs(fract(a0) - 0.5) * rad0 * 6.2832 / 28.0;
		if (h > 1.0 - 0.6 * smoothstep(0.0, 0.15, pull) + 0.6 * smoothstep(0.65, 0.85, pull) && ph < 0.24 && off < 0.9 && rad0 > 5.0 && rad0 < 175.0 * (1.0 - pull * 0.55)) {
			col = vec4(ph < 0.07 ? RIM_HI : RIM, 1.0);
		}
		// (the ring closes from well outside the rack onto its edge as it lights)
		float rr = mix(120.0, 50.0, clamp((pull - 0.4) / 0.4, 0.0, 1.0));
		if (pull > 0.4 && pull < 0.8 && abs(rad0 - rr) < 0.8 && mod(a0, 2.0) < 1.4) {
			col = vec4(RIM_HI, 1.0);
		}
	}
	// phase 3: the clamps, over his mass but under the mass that swallows them
	if (clamped > 0.0 && d < 30.0) {
		vec4 cl = clamps(p, r, d);
		if (cl.a > 0.0) {
			col = cl;
		}
	}
	// dancers in front (the near side of their ring)
	for (int i = 0; i < dancer_n; i++) {
		vec4 dn = dancers[i];
		if (dn.y < 0.0 || length(p - dn.xy) > dn.z * 2.0) {
			continue;
		}
		vec4 dc = dancer_col(p - dn.xy, dn, bx);
		if (dc.a > 0.0) {
			col = dc;
		}
	}
	COLOR = vec4(col.rgb, col.a * alpha);
}
