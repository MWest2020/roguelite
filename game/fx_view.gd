extends Node2D
## Visual-only effects, drawn from the simulation's per-tick events with the visual RNG stream:
## a freed colleague's glitch-pixel puff (teal and violet, no gore: style guide §1), explosion
## rings, status pips over enemies. Nothing here changes the simulation. Effects live in world units
## and are drawn on the game grid through GameView.

const PUFF := 14
const PUFF_LIFE := 0.5

var sim: CoreSim
var pal := {}
var status_colors: Array[Color] = []
## v0.16 (docs/plans/v0.16.md §5.4): an icon per status (the theme's status/<id>.png, null when it
## has none); over a colleague the two that last longest, 8 px, above the head.
var status_icons: Array = []
## Floor 7's gate round 2 ("cream cocktail glasses lie loose on the floor and float over heads": the
## Weekend icon 52 units over a colleague's middle sat two tiles above a style A colleague's head):
## in style A, enemy slot -> layout units from its middle up to the top of its drawing (0: unknown),
## set by main.gd; the icons sit right over the head.
var a_head: Callable
var _parts: Array = []
## v0.17 the hit sprite: [where (world), the shot's direction, age s, variant]; IMPACT_LIFE long.
var _impacts: Array = []
## Phase 3: whether enemy `e`'s stun is only the recovery after its own blow (CoreSim._end_move: the
## attack's `recover` seconds from recover_tick), with nothing longer on top (a stun from the player).
func _a_own_recover(e: int) -> bool:
	var en := sim.enemies
	var since := sim.tick - en.recover_tick[e]
	if since < 0:
		return false
	var rec := 0.35
	var t: int = en.type[e]
	if t < sim.enemy_defs.size():
		var attacks: Array = sim.enemy_defs[t].get("attacks", [])
		var a := int(en.mv_attack[e])
		if a < attacks.size() and attacks[a] is Dictionary:
			rec = float(attacks[a].get("recover", 0.35))
	var left := rec - float(since) / CoreSim.TICKS_PER_SECOND
	return left > -0.02 and en.stun[e] <= left + 0.05


## Phase 3 (f4 gate 2: "the purple pop of a freed colleague lands on a Notification that is just
## arriving"): the bodies of the colleagues still arriving (within main's A_ARRIVE ticks and A_ARRIVING_AFTER more),
## world units; a pop over one of them is not drawn (StyleFx.draw_puffs).
## (main.gd's A_ARRIVE, the rise, and a few ticks more: a pop that began over a rising colleague is
## not drawn over its first moments standing either; one constant, read from main)
const A_ARRIVING_AFTER := 6
var arrive_ticks := 24
func _a_arriving() -> Array[Rect2]:
	var out: Array[Rect2] = []
	var en := sim.enemies
	for e in en.count:
		if en.alive[e] != 0 and en.summoned[e] != 0 and sim.tick - en.born_tick[e] >= 0 and sim.tick - en.born_tick[e] <= arrive_ticks + A_ARRIVING_AFTER:
			var r: float = en.hurt_r[e]
			out.append(Rect2(en.pos[e].x - r, en.pos[e].y - en.hurt_up[e] - 8.0, r * 2.0, en.hurt_up[e] + en.hurt_down[e] + 8.0))
	return out


## Phase 3: world units of hurtbox height under which a target counts as a small thing (its hit's
## knot lands on its edge). A colleague's is 47 and more.
const A_SMALL_UP := 46.0
## v0.17 round 4: each colleague's movement sub-state last tick (by id), for launch and landing puffs.
var _mp_prev := {}
const IMPACT_LIFE := 0.14
## v0.17 the player's muzzle puff: [where (world), aim, age s].
var _muzzles: Array = []
const MUZZLE_LIFE := 0.09
var _rings: Array = []
## v0.2: dust bursts (the eraser's chalk cloud, a bursting screen): three frames from the theme.
var dust_frames: Array[Texture2D] = []
## True while the build carries an item tagged fx:dust: its explosions are dust clouds.
var dust_on := false
var _dust: Array = []
## SNORT's zaps: [from, to, seconds left].
var _zaps: Array = []
const DUST_LIFE := 0.3
## v0.3 exploding computers (Mark: "still lacking on explosive computers"): six burst frames by
## agy, three bursts per computer (the big one and two smaller, a moment later), sparks, a short
## white flash and a screen shake that main.gd applies. [centre, seconds until it starts, age].
var boom_frames: Array[Texture2D] = []
var spark_tex: Texture2D
var _booms: Array = []
var _flash := 0.0
var shake := 0.0
const BOOM_LIFE := 0.5
## v0.3 aura familiars: [centre, radius, seconds left].
var _auras: Array = []
const AURA_LIFE := 0.5
## v0.3 level-ups: [centre, seconds left] of a rising ring of teal and paper sparks.
var _levels: Array = []
const LEVEL_LIFE := 0.7


## v0.5 active items: a shockwave's expanding ring (two bands, a pixel-art pulse).
var _waves: Array = []
const WAVE_LIFE := 0.35


## v0.10 boss moves: [centre, radius, seconds left] of a slam's blast ring.
var _slams: Array = []
const SLAM_LIFE := 0.3
## v0.11 a rally's pulse: [centre, radius, seconds left].
var _rallies: Array = []
const RALLY_LIFE := 0.45
## v0.12 (Mark, 15 Dec 2026: "we don't want red hints"): the drawn telegraphs of v0.10-v0.11
## (lanes, aim lines, rings, the "!") are off; the colleagues act their moves out
## (game/enemy_pose.gd). `hints` (options menu, accessibility: "attack hints") draws them again.
var hints := false
## v0.12 the tentacle arm's lash: [from, to, seconds left, what].
var _lashes: Array = []
## v0.15 the Desk Hop's streaks: [from, to, seconds left].
var _hops: Array = []
const HOP_LIFE := 0.22
## v0.15 the Patch Cable's blue.
const CABLE := Color(0.27, 0.55, 0.95)
## v0.13 the melee swings: [from, angle, reach, arc, seconds left].
var _swings: Array = []
const SWING_LIFE := 0.16
const LASH_LIFE := 0.2
## v0.15i: the player wears the tentacle, so its lashes are drawn by the tentacle itself
## (game/tentacle_view.gd); only the sparks where it lands are drawn here.
var tentacle_worn := false


## Style A: where the hero was a step ago (a level-up's chips move with him).
var _a_hero := Vector2.ZERO


func shockwave(at: Vector2, radius: float) -> void:
	_waves.append([at, radius, WAVE_LIFE])
	_flash = maxf(_flash, 0.05)


func level_up(at: Vector2) -> void:
	_levels.append([at, LEVEL_LIFE])
	var rng := sim.rng.visual
	for k in 28:
		var a := TAU * k / 28.0
		var colour: Color = [pal["possessed"], pal["paper"], pal["fluorescent"]][rng.randi_range(0, 2)]
		# (style A, gate 1 of phase 1c: the ring of chips stays round the hero as he walks on: a
		# sixth field marks a chip that moves with him, `advance`)
		if GameView.style_a:
			_parts.append([at + Vector2(cos(a), sin(a) * 0.6) * 14.0, Vector2(cos(a) * 40.0, sin(a) * 22.0 - 70.0), 0.5, colour, 2, true])
			continue
		_parts.append([at + Vector2(cos(a), sin(a) * 0.6) * 14.0, Vector2(cos(a) * 70.0, sin(a) * 40.0 - 90.0), 0.6, colour, 2])
	_a_hero = at


## v0.17 (round-1 review, game feel): seconds of the red edge flash when the player is hit.
var hurt_flash := 0.0
const HURT_FLASH := 0.25
## v0.17 the enemy types drawn from a sheet (main.gd): their tells need no extra glint.
var anim_types := {}


func ingest() -> void:
	var rng := sim.rng.visual
	# v0.17 a shot lands: the hit sprite where it struck (on the side it came from) and a spray of
	# streaks thrown back the way the shot came (round 4: the 1 px sparks read as nothing).
	for ev in sim.ev_hits:
		var hp: Vector2 = ev[1]
		var dir: Vector2 = ev[2] if ev.size() > 2 else (hp - sim.player_pos).normalized()
		# Round 8: at the torso's height of this colleague (tall bosses too).
		var e_hit := sim.enemies.slot_of(int(ev[3])) if ev.size() > 3 else -1
		var up := float(sim.enemies.hurt_up[e_hit]) * 0.55 if e_hit >= 0 else 18.0
		var at := hp + Vector2(0, -maxf(up, 10.0)) - dir * 9.0
		# Phase 3 (style A, f4 gate: "a white impact puff covers most of a small figure"): on a
		# small thing (the Notification, the Fungus, the Printer: a hurtbox under a colleague's
		# height) the hit lands on its edge towards the shot, not on its face, and shows only its
		# sparks, without the knot (im[4], StyleFx.impacts).
		var small := GameView.style_a and e_hit >= 0 and float(sim.enemies.hurt_up[e_hit]) < A_SMALL_UP
		if small:
			at = hp + Vector2(0, -maxf(up, 6.0)) - dir * (float(sim.enemies.radius[e_hit]) + 6.0)
		if _impacts.size() < 24:
			_impacts.append([at, dir, 0.0, rng.randi_range(0, 1), small])
		for k in 6:
			if GameView.style_a:
				# Style A: three chips of 2 x 2 only, from the chest (where the hit is drawn), thrown
				# back the way the shot came: nothing stays on a face.
				if k < 3:
					var sa := (-dir).angle() + float(k - 1) * 0.75
					_parts.append([at + Vector2(0, 2.0 * StyleFx.HIT_DROP), Vector2(cos(sa), sin(sa)) * 190.0, 0.16, pal["player-shot"], 2])
				continue
			var a := (-dir).angle() + rng.randf_range(-0.9, 0.9)
			_parts.append([at, Vector2(cos(a), sin(a)) * rng.randf_range(90.0, 170.0), rng.randf_range(0.12, 0.2),
				[Color.WHITE, pal["paper"], pal["player-shot"]][k % 3], 2 if k < 2 else -2])
	# v0.17 a shot leaves the player: a two-frame puff at the hand (round 4, game feel).
	if sim.ev_fired > 0 and _muzzles.size() < 6:
		var ad := CoreSim.DIRS8[sim.aim] if sim.aim >= 0 else Vector2.RIGHT
		_muzzles.append([sim.player_pos + Vector2(0, -6) + ad * 14.0, ad, 0.0])
	# v0.17 round 4: the movement personalities shown: a dart's or a charge's launch kicks a puff
	# of carpet dust behind it, the Printer's hop lands in a small ring of dust.
	var men := sim.enemies
	for e in men.count:
		if men.alive[e] == 0:
			continue
		var id: int = men.id[e]
		var was: int = _mp_prev.get(id, -1)
		var now: int = men.mp_s[e]
		_mp_prev[id] = now
		var pat: int = men.move_pat[e]
		var feet: Vector2 = men.pos[e] + Vector2(0, 2)
		if was == 2 and now == 1 and (pat == EnemyPool.MP_DART or pat == EnemyPool.MP_PATROL):
			var back := (men.pos[e] - sim.player_pos).normalized()
			for k in 5:
				var a := back.angle() + rng.randf_range(-0.7, 0.7)
				_parts.append([feet, Vector2(cos(a), sin(a) * 0.6) * rng.randf_range(50.0, 95.0), rng.randf_range(0.18, 0.28), pal["paper"] if k % 2 == 0 else pal["wall"], 2])
		elif was == 1 and now == 0 and pat == EnemyPool.MP_ANCHOR:
			for k in 8:
				var a := TAU * float(k) / 8.0
				_parts.append([feet, Vector2(cos(a), sin(a) * 0.45) * 70.0, 0.22, pal["paper"] if k % 2 == 0 else pal["wall"], 2])
	if _mp_prev.size() > 512:
		_mp_prev.clear()
	if not sim.ev_defeated.is_empty():
		# Every free gets a beat: a micro shake.
		shake = maxf(shake, 0.05)
	for ev in sim.ev_defeated:
		var p: Vector2 = ev[0]
		if GameView.style_a and StyleFx.puffs.size() < 24:
			# Style A: what possessed it leaves in a small pop that starts on the top of the head.
			StyleFx.puffs.append([p + Vector2(0, -46), 0.0])
		# Round 6: every free throws a ring of paper chips in the glitch colours.
		for k in 10:
			if GameView.style_a:
				# Style A: six chips thrown out of the pop over the head; nothing across the face.
				if k < 6:
					var sa := TAU * float(k) / 6.0 + 0.5
					_parts.append([p + Vector2(0, -46), Vector2(cos(sa) * 120.0, sin(sa) * 90.0 - 30.0), 0.2, [pal["glitch-cyan"], pal["possessed"]][k % 2], 2])
				continue
			var a := TAU * float(k) / 10.0 + rng.randf_range(-0.15, 0.15)
			_parts.append([p + Vector2(0, -16), Vector2(cos(a) * 110.0, sin(a) * 75.0), 0.22,
				[pal["paper"], pal["glitch-cyan"], pal["possessed"]][k % 3], 2])
		for k in PUFF:
			if GameView.style_a:
				break
			var colour: Color = [pal["possessed"], pal["void"], pal["glitch-cyan"], pal["paper"]][rng.randi_range(0, 3)]
			_parts.append([p + Vector2(rng.randf_range(-6, 6), rng.randf_range(-14, 4)),
				Vector2(rng.randf_range(-40, 40), rng.randf_range(-60, 10)), PUFF_LIFE * rng.randf_range(0.6, 1.0), colour,
				rng.randi_range(1, 2)])
		if _parts.size() > 800:
			_parts = _parts.slice(_parts.size() - 800)
	for ev in sim.ev_explosions:
		if dust_on and not dust_frames.is_empty():
			if _dust.size() < 60:
				_dust.append([ev[0], DUST_LIFE, DUST_LIFE])
		elif _rings.size() < 40:
			_rings.append([ev[0], ev[1], 0.18])
	for z in sim.ev_zaps:
		_zaps.append([z[0], z[1], 0.12])
	# v0.4 infighting: a small burst of paper and office-light sparks where two rivals shoved.
	for ev in sim.ev_infights:
		for k in 10:
			var a := TAU * k / 10.0 + rng.randf_range(-0.2, 0.2)
			_parts.append([ev[0] + Vector2(0, -16), Vector2(cos(a) * 60.0, sin(a) * 40.0 - 50.0), 0.35, [pal["paper"], pal["fluorescent"]][k % 2], 1])
	for a in sim.ev_auras:
		_auras.append([a[0], a[1], AURA_LIFE])
	for l in sim.ev_lash:
		if not tentacle_worn or str(l[2]) == "whip":
			_lashes.append([l[0], l[1], LASH_LIFE, l[2]])
		# v0.14 a tentacle strike lands with a burst of teal and paper sparks where it hits.
		if str(l[2]) == "strike" or str(l[2]) == "enemy":
			for k in 8:
				var a := TAU * k / 8.0 + rng.randf_range(-0.3, 0.3)
				_parts.append([l[1] + Vector2(0, -10), Vector2(cos(a) * 70.0, sin(a) * 50.0 - 30.0), 0.25,
					[pal.get("glitch-cyan", pal["paper"]), pal["paper"]][k % 2], 1])
			shake = maxf(shake, 0.08)
	# v0.14 the Super Senior: a flash, a hard shake, the shockwave ring and a column of sparks.
	if sim.ev_senior > 0:
		shockwave(sim.player_pos, float(sim.senior_cfg.get("shock", 150.0)))
		_flash = maxf(_flash, 0.08)
		shake = maxf(shake, 0.45)
		for k in 36:
			var a := TAU * k / 36.0
			_parts.append([sim.player_pos + Vector2(cos(a) * 8.0, sin(a) * 4.0), Vector2(cos(a) * 30.0, -120.0 - 60.0 * rng.randf()), 0.7,
				[pal["fluorescent"], pal["player"], pal["paper"]][k % 3], 2])
	for w in sim.ev_swings:
		_swings.append([w[0], w[1], w[2], w[3], SWING_LIFE])
	# v0.15 the starting kits: Jonathan's hop leaves a cyan streak and a puff of carpet at both
	# ends, Hank's slam a shockwave ring and a jolt, Vera's cable a whip out to the colleague and
	# a spark along every jump of the chain.
	for k in sim.ev_kit:
		match str(k[0]):
			"dash":
				_hops.append([k[1], k[2], HOP_LIFE])
				for end in [k[1], k[2]]:
					for j in 5:
						var a := rng.randf() * TAU
						_parts.append([end + Vector2(0, 8), Vector2(cos(a) * 50.0, sin(a) * 20.0 - 20.0), 0.25, pal["wall"], 1])
			"shock":
				shockwave(k[1], float(k[2]))
				shake = maxf(shake, 0.25)
			"whip":
				_lashes.append([k[1], k[2], LASH_LIFE, "whip"])
			"chain":
				# The zap line lifts only its end to a body's middle (a guard's zap): lift both.
				_zaps.append([k[1] + Vector2(0, -24), k[2], 0.16])
			"cc":
				# v0.16 CC'd: the hit jumps once to the nearest other colleague in the CC.
				_zaps.append([k[1] + Vector2(0, -24), k[2], 0.14])
	# v0.16 Toxic on the player: olive wisps rise from the figure.
	var tk := sim.statuses.index_of("toxic")
	if tk >= 0 and sim.p_status[tk] > 0.0 and sim.tick % 5 == 0 and tk < status_colors.size():
		_parts.append([sim.player_pos + Vector2(rng.randf_range(-8, 8), -10), Vector2(rng.randf_range(-8, 8), -45), 0.6,
			status_colors[tk], 1])
	# v0.16 a parry: a shot batted back flashes white where it turned.
	for pp in sim.ev_parries:
		for n in 6:
			var a := rng.randf() * TAU
			_parts.append([pp, Vector2(cos(a) * 70.0, sin(a) * 70.0), 0.18, pal["paper"], 1])
	# v0.16 Paper Jam: an attack that failed ends in a puff of paper.
	for j in sim.ev_jams:
		for n in 9:
			var a := rng.randf() * TAU
			_parts.append([j + Vector2(0, -18), Vector2(cos(a) * 45.0, sin(a) * 30.0 - 25.0), 0.4, [pal["paper"], pal["desk"]][n % 2], 2])
	if sim.ev_beam:
		_flash = maxf(_flash, 0.06)
		shake = maxf(shake, 0.2)
	# v0.12 a colleague crouching for a dash scuffs the carpet (part of its pose).
	var en := sim.enemies
	for e in en.count:
		if en.alive[e] != 0 and en.mv_state[e] == EnemyPool.MV_WINDUP and sim.tick % 6 == e % 6:
			var pose := _pose_name(e)
			if pose == "crouch" or pose == "paw":
				var back: Vector2 = -en.mv_dir[e]
				_parts.append([en.pos[e] + Vector2(0, 14) + back * 6.0, Vector2(back.x * 40.0, -20.0), 0.3, pal["wall"], 1])
	# v0.10 boss moves: a slam's blast ring and a jolt; a dash into a wall, a puff and a jolt.
	for m in sim.ev_moves:
		match m[0]:
			"phase":
				# v0.12 a boss changes phase: a jolt and a spray of static (its pose: it shakes).
				shake = maxf(shake, 0.35)
				for k in 18:
					var a := rng.randf() * TAU
					_parts.append([m[1] + Vector2(0, -20), Vector2(cos(a) * 110.0, sin(a) * 80.0 - 40.0), 0.5,
						[pal.get("possessed", pal["paper"]), pal.get("glitch-cyan", Color(0.3, 0.9, 0.9))][k % 2], 2])
			"roar":
				_slams.append([m[1], 120.0, SLAM_LIFE * 1.5, SLAM_LIFE * 1.5])
				shake = maxf(shake, 0.3)
			"slam":
				_slams.append([m[1], m[2], SLAM_LIFE, SLAM_LIFE])
				shake = maxf(shake, 0.3)
			"rally":
				_rallies.append([m[1], m[2], RALLY_LIFE])
			"burrow", "rise", "erupt":
				# Lore phase 3: Nyarlathotep sinks into or rises out of the carpet: lifted tiles and
				# violet static; an eruption is also a slam's ring.
				if m[0] == "erupt":
					_slams.append([m[1], m[2], SLAM_LIFE, SLAM_LIFE])
					shake = maxf(shake, 0.35)
				for k in (16 if m[0] == "erupt" else 10):
					var a := rng.randf() * TAU
					_parts.append([m[1] + Vector2(0, 8), Vector2(cos(a) * 90.0, sin(a) * 50.0 - 50.0), 0.45,
						[pal.get("void", pal["wall"]), pal["carpet"], pal["ink"]][k % 3], 2])
			"wall":
				shake = maxf(shake, 0.2)
				for k in 12:
					var a := rng.randf() * TAU
					_parts.append([m[1] + Vector2(0, 6), Vector2(cos(a) * 90.0, sin(a) * 40.0 - 30.0), 0.35, [pal["paper"], pal["wall"]][k % 2], 2])
	# v0.11 a shot stopped by a raised shield: a small spray of paper-white sparks off its face.
	for b in sim.ev_shield_blocks:
		# (phase 3, style A: the bearer that stopped it, the nearest of its type with a shield up,
		# shows its arc for A_SHIELD_SHOW ticks, _a_shields)
		if GameView.style_a:
			var best := -1
			var bd := INF
			for e in sim.enemies.count:
				if sim.enemies.alive[e] != 0 and sim.enemies.type[e] == int(b[1]) and sim.enemies.has_shield(e) and sim.shield_up(e):
					var d: float = (sim.enemies.pos[e] as Vector2).distance_squared_to(b[0])
					if d < bd:
						bd = d
						best = e
			if best >= 0:
				_a_shield_lit[sim.enemies.id[best]] = sim.tick
		for k in 5:
			var a := rng.randf() * TAU
			_parts.append([b[0], Vector2(cos(a) * 70.0, sin(a) * 50.0 - 40.0), 0.2, [pal["paper"], pal["fluorescent"]][k % 2], 1])
	for c in sim.ev_broken:
		if not boom_frames.is_empty():
			_booms.append([c, 0.0, 0.0, true])
			for k in 2:
				# (style A: ONE mass that grows out of the wreck; the same draws from the stream)
				var side := [c + Vector2(rng.randf_range(-40, 40), rng.randf_range(-30, 20)), rng.randf_range(0.06, 0.16), 0.0, false]
				if not GameView.style_a:
					_booms.append(side)
			_flash = 0.08
			shake = maxf(shake, 0.25)
			for k in 26:
				var a := rng.randf() * TAU
				var sp := rng.randf_range(120.0, 320.0)
				var spark := [c, Vector2(cos(a) * sp, sin(a) * sp - 60.0), rng.randf_range(0.35, 0.7), [pal["paper"], pal["glitch-cyan"], pal["fluorescent"]][rng.randi_range(0, 2)], -1]
				# (style A: ten sparks, not twenty-six: the mass and the pieces of the case carry
				# the burst; the same draws from the stream)
				if not GameView.style_a or k % 5 < 2:
					_parts.append(spark)
			continue
		_dust.append([c, DUST_LIFE * 1.6, DUST_LIFE * 1.6])
		for k in PUFF * 3:
			var colour: Color = [pal["glitch-cyan"], pal["paper"], pal["possessed"]][rng.randi_range(0, 2)]
			_parts.append([c + Vector2(rng.randf_range(-10, 10), rng.randf_range(-20, 4)),
				Vector2(rng.randf_range(-120, 120), rng.randf_range(-140, 30)), PUFF_LIFE * rng.randf_range(0.6, 1.2), colour, 2])


func advance(dt: float) -> void:
	hurt_flash = maxf(hurt_flash - dt, 0.0)
	if GameView.style_a:
		StyleFx.step(dt)
		if sim != null:
			# (the chips of a level-up keep their place round the hero)
			var moved: Vector2 = sim.player_pos - _a_hero
			_a_hero = sim.player_pos
			if moved != Vector2.ZERO and moved.length() < 40.0:
				for p in _parts:
					if p.size() > 5:
						p[0] += moved
	var keep_sw := []
	for w in _swings:
		w[4] -= dt
		if w[4] > 0.0:
			keep_sw.append(w)
	_swings = keep_sw
	var keep_hop := []
	for hp in _hops:
		hp[2] -= dt
		if hp[2] > 0.0:
			keep_hop.append(hp)
	_hops = keep_hop
	var keep_lash := []
	for l in _lashes:
		l[2] -= dt
		if l[2] > 0.0:
			keep_lash.append(l)
	_lashes = keep_lash
	var keep := []
	for p in _parts:
		p[2] -= dt
		if p[2] > 0.0:
			p[0] += p[1] * dt
			p[1] *= 0.9
			keep.append(p)
	_parts = keep
	var keep_r := []
	for r in _rings:
		r[2] -= dt
		if r[2] > 0.0:
			keep_r.append(r)
	_rings = keep_r
	var keep_d := []
	for d in _dust:
		d[1] -= dt
		if d[1] > 0.0:
			keep_d.append(d)
	_dust = keep_d
	var keep_z := []
	for z in _zaps:
		z[2] -= dt
		if z[2] > 0.0:
			keep_z.append(z)
	_zaps = keep_z
	var keep_b := []
	for b in _booms:
		if b[1] > 0.0:
			b[1] -= dt
			keep_b.append(b)
			continue
		b[2] += dt
		if b[2] < BOOM_LIFE:
			keep_b.append(b)
	_booms = keep_b
	_flash = maxf(_flash - dt, 0.0)
	shake = maxf(shake - dt, 0.0)
	var keep_i := []
	for im in _impacts:
		im[2] += dt
		if im[2] < IMPACT_LIFE:
			keep_i.append(im)
	_impacts = keep_i
	var keep_m := []
	for mz in _muzzles:
		mz[2] += dt
		if mz[2] < MUZZLE_LIFE:
			keep_m.append(mz)
	_muzzles = keep_m
	var keep_a := []
	for a in _auras:
		a[2] -= dt
		if a[2] > 0.0:
			keep_a.append(a)
	_auras = keep_a
	var keep_w := []
	for w in _waves:
		w[2] -= dt
		if w[2] > 0.0:
			keep_w.append(w)
	_waves = keep_w
	var keep_s := []
	for sl in _slams:
		sl[2] -= dt
		if sl[2] > 0.0:
			keep_s.append(sl)
	_slams = keep_s
	var keep_ra := []
	for rl in _rallies:
		rl[2] -= dt
		if rl[2] > 0.0:
			keep_ra.append(rl)
	_rallies = keep_ra
	var keep_l := []
	for l in _levels:
		l[1] -= dt
		if l[1] > 0.0:
			keep_l.append(l)
	_levels = keep_l
	queue_redraw()
	if StyleFx.floor != null:
		StyleFx.floor.queue_redraw()


## v0.17 the hit sprite, drawn in whole game pixels: frame 0 a white burst with a cream ring of
## four rays, frame 1 the rays longer and thinner with a hot core, frame 2 four loose chips. The
## rays lean along the shot (variant 1 turns them 45 degrees), so it reads as struck from there.
func _impacts_draw() -> void:
	if GameView.style_a:
		# Style A: small strips of pixel puffs and sparks, on the buffer's pixels.
		StyleFx.impacts(self, _impacts, IMPACT_LIFE, _muzzles, MUZZLE_LIFE)
		return
	var white := Color.WHITE
	var cream: Color = pal["paper"]
	var cyan: Color = pal["player-shot"]
	for im in _impacts:
		var c := GameView.to_screen(im[0]).floor()
		var f := clampi(int(im[2] / IMPACT_LIFE * 3.0), 0, 2)
		var d: Vector2 = im[1]
		var diag := int(im[3]) == 1
		var rays := [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)] if diag else [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]
		if f == 0:
			# Round 6: a 7 px core and rays to 6 px (the 5 px burst read as a twinkle).
			draw_rect(Rect2(c - Vector2(3, 2), Vector2(7, 5)), cream)
			draw_rect(Rect2(c - Vector2(2, 3), Vector2(5, 7)), cream)
			draw_rect(Rect2(c - Vector2(1, 1), Vector2(3, 3)), white)
			for r in rays:
				for k in range(4, 7):
					draw_rect(Rect2(c + r * float(k), Vector2(1, 1)), white if k < 6 else cream)
		elif f == 1:
			draw_rect(Rect2(c, Vector2(1, 1)), white)
			for r in rays:
				# The ray against the shot is the long one (the spray goes back the way it came).
				var n := 6 if r.normalized().dot(-d) > 0.5 else 4
				for k in range(3, 3 + n):
					draw_rect(Rect2(c + r * float(k), Vector2(1, 1)), white if k < 4 else cyan)
		else:
			for r in rays:
				draw_rect(Rect2(c + r * 8.0, Vector2(2, 1)), cream)
	for mz in _muzzles:
		var c := GameView.to_screen(mz[0]).floor()
		var big: bool = mz[2] < MUZZLE_LIFE * 0.5
		var a: Vector2 = mz[1]
		if big:
			draw_rect(Rect2(c - Vector2(2, 2), Vector2(5, 5)), cyan)
			draw_rect(Rect2(c - Vector2(1, 1), Vector2(3, 3)), white)
			draw_rect(Rect2(c + (a * 3.0).round(), Vector2(1, 1)), white)
		else:
			draw_rect(Rect2(c + (a * 2.0).round() - Vector2(1, 1), Vector2(1, 1)), cream)
			draw_rect(Rect2(c + (a * 2.0).round() + Vector2(1, 1), Vector2(1, 1)), cream)


## Style A: what lies on the floor, drawn by StyleFx.FloorLayer under the figures (so a ring
## never crosses a face): every ring, and the light a bursting computer throws on the floor.
## DANGER HAS ONE COLOUR (gate 1 of phase 1c, Q2): whatever an ENEMY marks on the floor (a blow's
## ring, a rally, a hurried colleague's ring, its zone, every telegraph) is in the enemy pink
## ramp (StyleFx.DANGER), whatever colour the game's own look gives it; the alert red is only the
## fill of a slam about to land. The player's own rings are cyan (StyleFx.OWN and the shot's
## cyan); a bursting computer is nobody's: cyan, white and grey.
## Each ring is one baked quad (game/stylea/fx.gd).
## (the floor a ring may lie on: the room's inside, less the strip at its top that the north
## wall's face covers in style A's rooms)
const A_WALL_FACE := 18.0
func a_floor_rect() -> Rect2:
	if sim == null or sim.room == null:
		return Rect2(-4096, -4096, 8192, 8192)
	var inner := Rect2(sim.room.inner)
	# (phase 3, f4 gate 3: "the shockwave ring climbs over the back wall into the void above": in a
	# closet or a hall the floor is the Core's open box or band, read only; code review 4 M2: the box
	# built from the wall blocks stayed the whole room on a side with a door)
	if not sim.room.wall_blocks.is_empty():
		inner = Rect2(sim.room.open_rect)
	var r := GameView.rect(inner)
	return Rect2(r.position + Vector2(0, A_WALL_FACE), r.size - Vector2(0, A_WALL_FACE))


func a_floor_draw(ci: CanvasItem) -> void:
	if not visible:
		return
	for b in _booms:
		if b[1] <= 0.0 and b[3]:
			StyleFx.floor_light(ci, GameView.to_screen_f(b[0]) + Vector2(0, 5), b[2] / BOOM_LIFE)
	for a in _auras:
		StyleFx.ring(ci, GameView.to_screen(a[0]), a[1] * GameView.SCALE * (1.0 - a[2] / AURA_LIFE), pal["possessed"], 0.25 + 0.75 * a[2] / AURA_LIFE, 2)
	for r in _rings:
		StyleFx.ring(ci, GameView.to_screen(r[0]), r[1] * GameView.SCALE, pal["player-shot"], r[2] / 0.18, 2)
	for l in _levels:
		var t: float = 1.0 - l[1] / LEVEL_LIFE
		# (round the hero's feet where he is now, not where he levelled)
		StyleFx.ring(ci, GameView.to_screen(sim.player_pos if sim != null else l[0]) + Vector2(0, 20), 8.0 + 22.0 * t, pal["possessed"], 1.0 - t * t, 3, 0.45)
	for w in _waves:
		var t: float = 1.0 - w[2] / WAVE_LIFE
		var rad: float = w[1] * GameView.SCALE * (0.25 + 0.75 * t)
		StyleFx.ring(ci, GameView.to_screen(w[0]), rad, pal["player-shot"], 1.0 - t * t, 4)
		# (the ring behind it: two stages further gone)
		StyleFx.ring(ci, GameView.to_screen(w[0]), rad * 0.72, pal["player-shot"], 0.62 * (1.0 - t), 2)
	for sl in _slams:
		var t: float = 1.0 - sl[2] / sl[3]
		# (an enemy's blow: the enemy pink, white only as its first flash)
		# (phase 2: its first flash in the pink's light step, not white: three gate reviewers read the
		# white first frame as the player's, whose side white and cyan are)
		StyleFx.ring(ci, GameView.to_screen(sl[0]), sl[1] * GameView.SCALE * (0.6 + 0.4 * t), A_FLASH_PINK if sl[3] - sl[2] < 0.034 else StyleFx.DANGER, 1.0 - t * t, 4)
	for rl in _rallies:
		var t: float = 1.0 - rl[2] / RALLY_LIFE
		StyleFx.ring(ci, GameView.to_screen(rl[0]), rl[1] * GameView.SCALE * (0.3 + 0.7 * t), StyleFx.DANGER, 1.0 - t * t, 3)
	if sim == null:
		return
	_a_zones(ci)
	_a_shields(ci)
	_a_slam_dust(ci)
	if hints:
		_a_telegraphs(ci)
	var en := sim.enemies
	for e in en.count:
		# A hurried colleague (a rally's haste): a ring at its feet that steps wider and back. (Phase 2:
		# in the possession's violet, not the enemy shots' pink: both gate reviewers read pink loops
		# round a colleague's legs as stray shots; it marks a state, it does not hurt.)
		if en.alive[e] != 0 and en.haste[e] > 0.0:
			StyleFx.ring(ci, GameView.to_screen(en.pos[e]) + Vector2(0, 8), 7.0 + (1.5 if int(sim.tick / 8) % 2 == 0 else 0.0), A_HASTE, 1.0, 2, 0.6)
	# The Super Senior's aura: a ring on the floor at its reach, torn and whole by turns.
	if sim.senior_tier > 0 and sim.senior_tier <= (sim.senior_cfg.get("tiers", []) as Array).size():
		var tier: Dictionary = sim.senior_cfg.get("tiers", [])[sim.senior_tier - 1]
		if float(tier.get("aura", 0.0)) > 0.0:
			StyleFx.ring(ci, GameView.to_screen(sim.player_pos), float(tier.get("aura_reach", 90.0)) * GameView.SCALE, StyleFx.OWN, 1.0 if int(sim.tick / 10) % 3 != 0 else 0.6, 2)


## Style A: a zone (a patch of something on the floor) as a floor marking: a soft fill and a
## drawn edge with a darker inner side, the player's in its status colour. An enemy's zone is in
## the enemy pink and has a second ring inside the first: told apart by side AND by shape.
func _a_zones(ci: CanvasItem) -> void:
	for z in sim.zones:
		var k := int(z[5])
		var col: Color = status_colors[k] if k < status_colors.size() else Color(0.7, 0.7, 0.3)
		var c: Vector2 = GameView.to_screen(z[0])
		var r := float(z[1]) * GameView.SCALE
		var fade := clampf(float(z[2]) / 0.6, 0.0, 1.0)
		if int(z[8]) == 1:
			# (an enemy's zone: the pink rim and a sparse dark pink fill; what it is made of
			# shows in the fumes that rise from it, `_zones_draw`, in the status colour)
			col = StyleFx.DANGER
		if fade > 0.5:
			StyleFx.disc(ci, c, r - 1.0, col, 1, _a_bodies(c, r))
		StyleFx.ring(ci, c, r, col, fade, 3 if int(z[8]) == 1 else 2)
		if int(z[8]) == 1:
			StyleFx.ring(ci, c, r - 4.0, col, fade, 2)


## Phase 1d (the gate: "HR's filled pink disc lies over her"): the bodies, in layout units, of the
## colleagues that stand on a disc of radius `r` round `c`: a fill leaves them bare (StyleFx.disc),
## with a pixel of air round each, so a zone's dots never touch a figure. The hero is not one of
## them: a zone the hero stands in stays filled under him.
func _a_bodies(c: Vector2, r: float) -> Array:
	var out := []
	var en := sim.enemies
	for e in en.count:
		if en.alive[e] == 0:
			continue
		var feet := GameView.to_screen(en.pos[e]) + Vector2(0, 18.0)
		var h := (A_BOSS_H if en.rank[e] >= 2 else A_FOE_H) / GameView.A_K
		var box := Rect2(feet.x - h * 0.3, feet.y - h, h * 0.6, h + 2.0 / GameView.A_K).grow(1.0 / GameView.A_K)
		if box.intersects(Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0)):
			out.append(box)
	return out


## Buffer pixels a boss and a colleague stand (docs/reference/style-a.md §5).
## Phase 2: the ring of a hurried colleague (a rally's haste), the palette's violet.
const A_HASTE := Color("#B14DFF")
const A_SHIELD_EDGE := Color("#3F2578")
## Phase 2: the first flash of an enemy's slam ring, the pink ramp's light step.
## (floor 5 gate 1: "the shockwave flashes near-white on its first frame": the pink ramp's light
## step, #FF8CC0, a palette colour; #FFD0E4 was none and went to the near-white)
const A_FLASH_PINK := Color("#FF8CC0")
const A_SHIELD_RIM := Color("#7A1848")
const A_BOSS_H := 68.0
const A_FOE_H := 50.0


## Style A: a raised shield (the Developer, the Lawyer, the Ambassador): a drawn arc on the floor
## layer, under the figures, in the enemy's dark pink with a darker rim, two pixels: phase 2's gates
## read a white arc as the player's, a bright pink one as an attack that never came, a violet one as
## the door's and, drawn over the figures, as crossing their faces. It stops shots, it does not hurt.
## Phase 3 (f4 gate 3: "the Ambassador's arc is always on; a telegraph that never goes off teaches
## the player to ignore it"): at rest the shield is a quiet arc, one pixel of the dark pink and no
## rim (where it is stays readable, rule 8); for A_SHIELD_SHOW ticks after it stopped a shot
## (sim.ev_shield_blocks) it is the bold two-pixel arc.
const A_SHIELD_SHOW := 18
var _a_shield_lit := {}
var _a_shield_sim: Object = null
var _a_shield_tick := 0


func _a_shields(ci: CanvasItem) -> void:
	var en := sim.enemies
	# (a new run or a clock that went back: the last run's blocks go; code review L3)
	if _a_shield_lit.size() > 256 or sim != _a_shield_sim or sim.tick < _a_shield_tick:
		_a_shield_lit.clear()
		_a_shield_sim = sim
	_a_shield_tick = sim.tick
	for e in en.count:
		if en.alive[e] == 0 or not en.has_shield(e) or not sim.shield_up(e):
			continue
		var lit: int = sim.tick - int(_a_shield_lit.get(en.id[e], -1000))
		var bold := lit >= 0 and lit < A_SHIELD_SHOW
		var f: Vector2 = en.face[e]
		var mid: Vector2 = en.pos[e] + Vector2(0.0, (en.hurt_down[e] - en.hurt_up[e]) * 0.5)
		var reach: float = en.hurt_r[e] + absf(f.y) * (en.hurt_up[e] + en.hurt_down[e]) * 0.5 + CoreSim.SHIELD_PAD
		var half := acos(clampf(en.shield_cos[e], -1.0, 1.0))
		if bold:
			StyleFx.arc(ci, GameView.to_screen(mid), reach * GameView.SCALE, f.angle() - half, f.angle() + half, StyleFx.DANGER_DARK, 2, A_SHIELD_RIM)
		else:
			StyleFx.arc(ci, GameView.to_screen(mid), reach * GameView.SCALE, f.angle() - half, f.angle() + half, A_SHIELD_RIM, 1, A_SHIELD_RIM, true)


## Style A: what a boss is about to do (`_telegraphs`), drawn on the floor under the figures in
## the enemy pink: a slam's area with a soft fill that grows as its fuse runs down inside a bold
## ring that stays whole (never subtle: this is where not to stand); a lane as a dashed line
## that fills up, with an arrow head; a summon's and a seat's ring; a rally's reach.
func _a_telegraphs(ci: CanvasItem) -> void:
	var en := sim.enemies
	var red: Color = StyleFx.DANGER
	var alert: Color = pal.get("alert", Color(0.9, 0.28, 0.3))
	var blink := int(sim.tick / 5) % 2 == 0
	for e in en.count:
		if en.alive[e] == 0 or en.mv_state[e] != EnemyPool.MV_WINDUP:
			continue
		var t: int = en.type[e]
		if t >= sim.enemy_defs.size():
			continue
		var attacks: Array = sim.enemy_defs[t].get("attacks", [])
		var a := int(en.mv_attack[e])
		if a >= attacks.size():
			continue
		var at: Dictionary = attacks[a]
		var kind: String = at.get("kind", "dash")
		var p: Vector2 = en.pos[e]
		var c0 := GameView.to_screen(p)
		var dir: Vector2 = en.mv_dir[e]
		var fill := clampf(1.0 - en.mv_t[e] / maxf(en.mv_len[e], 0.001), 0.0, 1.0)
		match kind:
			"shot" when str(at.get("form", "")) == "audience":
				for spot in sim.audience_spots(t, int(at.get("count", 1))):
					if spot.distance_to(sim.player_pos) < CoreSim.AUDIENCE_CLEAR:
						continue
					StyleFx.ring(ci, GameView.to_screen(spot), 8.0 - 3.0 * fill, red, 1.0, 3 if blink else 2)
			"shot":
				var n := maxi(int(at.get("count", 1)), 1)
				var spread := deg_to_rad(float(at.get("spread", 0.0)))
				var ring := float(at.get("spread", 0.0)) >= 300.0
				var length := 54.0 if ring else 150.0
				for k in n:
					var ang := dir.angle() if n == 1 else dir.angle() + (k / float(n - 1) - 0.5) * spread
					var d := Vector2.RIGHT.rotated(ang)
					var from := c0 + d * 8.0
					var end := GameView.to_screen(p + d * length)
					StyleFx.line(ci, from, end, StyleFx.DANGER_DARK, 1.0, 2, 5, 4)
					StyleFx.line(ci, from, from.lerp(end, fill), red, 1.0, 2)
			"summon":
				StyleFx.ring(ci, c0 + Vector2(0, 6), 10.0 + 8.0 * fill, red, 0.6 if fill < 0.5 else 1.0, 2, 0.6)
			"rally":
				var rr := float(at.get("radius", 180.0)) * GameView.SCALE
				StyleFx.ring(ci, c0, rr, red, 0.6, 2)
				StyleFx.ring(ci, c0, rr * fill, red, 1.0, 3)
			"slam":
				var r := float(at.get("radius", 80.0)) * GameView.SCALE
				# (the fill: sparse dark pink while it grows, the alert red only when the slam is about to land)
				StyleFx.disc(ci, c0, r * fill, alert if fill > 0.66 else red, 2 if fill > 0.66 else 1, _a_bodies(c0, r * fill))
				StyleFx.ring(ci, c0, r, red, 1.0, 4)
				if blink:
					StyleFx.ring(ci, c0, r - 4.5, red, 1.0, 2)
			"burrow":
				pass
			"bounce":
				var end := GameView.to_screen(p + dir * 160.0)
				_a_lane(ci, c0, end, dir, red, 1.0, 1)
				StyleFx.ring(ci, c0 + Vector2(0, 6), 12.0 + 4.0 * fill, red, 1.0, 2, 0.6)
			_:
				var length := float(at.get("speed", 450.0)) * float(at.get("time", 0.4))
				_a_lane(ci, c0, GameView.to_screen(p + dir * length), dir, red, fill, 2)


## Phase 3 (floor 5 gate 1, agy: "speech bubbles clip the shockwaves"): the boxes of the rings on the
## floor now, a slam's blast and a rally's pulse, in view units (the HUD keeps its boxes off them).
func a_ring_rects() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for sl in _slams:
		var r: float = sl[1] * GameView.SCALE * GameView.vk()
		var c := GameView.to_view(sl[0])
		out.append(Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0))
	for rl in _rallies:
		var r: float = rl[1] * GameView.SCALE * GameView.vk()
		var c := GameView.to_view(rl[0])
		out.append(Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0))
	return out


## Phase 3 (floor 5 gate 1: "the CFO holds her windup 0.85 s with nothing on the floor; the ring and
## the invoices come in one frame"): a slam about to land marks where it will hit, without the red
## hints (Mark, 15 Dec 2026: no red hints by default; `hints` draws the danger zone and its fill).
## Floor 5 gate 2 ("a scatter of single white dots that reads as snow"): a drawn ring in the enemy's
## dark pink at the slam's reach that closes round its thrower as the fuse runs down, a twelfth at a
## time from the top, then the whole ring in the pink for its last quarter; under the figures. A
## colleague's slam the same, at its own reach. Nothing white, nothing that blinks.
const A_SLAM_STEPS := 12
## Phase 3 (floor 7's gate round 1: "the two bosses' ring telegraphs are identical, so two-boss rooms
## are hard to read", AGENTS.md rule 8): a boss's windup marks differ by SHAPE per boss, in the same
## danger pinks: the CFO's are coins (twelve beads that come one at a time round the ring), the
## CEO's a double ring (a second, inner arc that closes with the first), the CTO's brackets (four
## arcs with their ends turned in, a tag's < >); every other figure the single closing arc. A boss's
## ring of shots (eight and more over 250 degrees and more) gets the same mark round its feet while
## it winds up, at A_RING_TELL (the ring leaves the body: there it starts), where it had none.
## Phase 4: the three Greats of quarter 2 come two and three to a room (floor 14: all three): the Meeting's
## mark is ticks of an agenda (a short bar every twelfth, coming round one at a time, then the ring), the
## Deadline's a clock face (twelve ticks pointing in, the twelve-o'clock one long), the Deep-Sea
## Director's a ripple (the ring in waves, in and out every twelfth).
const A_TELL_STYLE := {"boss_cfo": "coins", "boss_ceo": "double", "boss_cto": "brackets",
	"great_meeting": "agenda", "great_deadline": "clock", "great_deepsea": "ripple"}
const A_RING_TELL := 30.0
const A_RING_TELL_COINS := 24.0
## Floor 7's gate round 2 and code review f7 M1: the CFO's coins are coins, a disc lying on the floor
## (half widths of its seven rows) with a rim; while the mark closes flat in the dark pink with the
## darkest rim, in its last quarter the pink with a light top; round a slam one every
## A_COIN_PITCH pixels of the reach (twelve at least) and, whole, the ring of the reach under them.
const A_COIN_ROWS: Array[int] = [2, 3, 4, 4, 4, 3, 2]
const A_COIN_PITCH := 18.0
const A_COIN_RIM_DARK := Color("#7A1848")
const A_COIN_LIGHT := Color("#FF8CC0")
func _a_slam_dust(ci: CanvasItem) -> void:
	if hints:
		return
	var en := sim.enemies
	for e in en.count:
		if en.alive[e] == 0 or en.mv_state[e] != EnemyPool.MV_WINDUP:
			continue
		var kind := EnemyPhase.move_kind(sim, e)
		var t: int = en.type[e]
		var style: String = A_TELL_STYLE.get(str(sim.enemy_defs[t].get("id", "")), "") if t < sim.enemy_defs.size() else ""
		# (a ring of shots is marked only for the bosses with a mark of their own: floors 1-4 as gated)
		if kind != "slam" and not (kind in ["shot", "ring"] and not style.is_empty()):
			continue
		var attacks: Array = sim.enemy_defs[t].get("attacks", []) if t < sim.enemy_defs.size() else []
		var a := int(en.mv_attack[e])
		if a >= attacks.size() or not attacks[a] is Dictionary:
			continue
		var at: Dictionary = attacks[a]
		var r := float(at.get("radius", 80.0)) * GameView.SCALE
		if kind != "slam":
			# (a boss's ring of shots only, not a fan: eight and more over 250 degrees and more)
			if int(at.get("count", 1)) < 8 or float(at.get("spread", 0.0)) < 250.0:
				continue
			# (floor 7's gate round 2: "the CFO's windup coins are tiny dots far from her, stray
			# pellets": her coins mark the ring closer in, A_RING_TELL_COINS)
			r = A_RING_TELL_COINS if style == "coins" else A_RING_TELL
		# (code review f5-2 L4: the Core's own fill of a windup)
		var fill := EnemyPhase.fill(sim, e)
		_a_tell(ci, GameView.to_screen(en.pos[e]), r, fill, style, kind == "slam")


## One windup mark round layout point `c` at radius `r`, `fill` 0..1 of the windup, in `style`
## (A_TELL_STYLE; "" the single arc): it closes from the top a twelfth at a time in the dark pink,
## then stands whole in the pink for the windup's last quarter. Under the figures, nothing white,
## nothing that blinks.
func _a_tell(ci: CanvasItem, c: Vector2, r: float, fill: float, style: String, slam := false) -> void:
	var whole := fill >= 0.75
	var k := A_SLAM_STEPS if whole else clampi(floori(fill / 0.75 * A_SLAM_STEPS) + 1, 1, A_SLAM_STEPS)
	var col := StyleFx.DANGER if whole else StyleFx.DANGER_DARK
	var top := -PI / 2.0
	var step := TAU / float(A_SLAM_STEPS)
	match style:
		"coins":
			# (a coin nine pixels across in the middle of each of its places round the ring, coming one
			# at a time from the top; a slam's reach has one every A_COIN_PITCH pixels, code review f7 M1)
			var n := A_SLAM_STEPS
			if slam:
				n = maxi(A_SLAM_STEPS, roundi(TAU * r * GameView.A_K / A_COIN_PITCH))
			var shown := n if whole else clampi(ceili(float(k) / float(A_SLAM_STEPS) * float(n)), 1, n)
			if whole and slam:
				StyleFx.ring(ci, c, r, col, 1.0, 2)
			var cstep := TAU / float(n)
			StyleFx.begin(ci)
			for i in shown:
				var m := top + cstep * (float(i) + 0.5)
				_a_coin(ci, StyleFx.bp(c + Vector2(cos(m), sin(m)) * r), whole)
			StyleFx.end(ci)
		"double":
			if whole:
				# (code review f7 L2: the outer ring three pixels as every whole windup ring, the inner
				# one a pixel, thinner, as the doc says)
				StyleFx.ring(ci, c, r, col, 1.0, 3)
				StyleFx.arc(ci, c, r - 5.0, top, top + TAU, col, 1, col, true, true)
			else:
				StyleFx.arc(ci, c, r, top, top + step * k, col, 2, col, true, true)
				StyleFx.arc(ci, c, r - 5.0, top, top + step * k, col, 1, col, true, true)
		"agenda":
			# (phase 4, the Meeting: a bar across the ring in each twelfth, one at a time from the top, the
			# arc under them; whole, the ring and all twelve)
			if whole:
				StyleFx.ring(ci, c, r, col, 1.0, 2)
			else:
				StyleFx.arc(ci, c, r, top, top + step * k, col, 1, col, true, true)
			for i in k:
				var m := top + step * (float(i) + 0.5)
				var d := Vector2(cos(m), sin(m))
				var s := Vector2(-d.y, d.x) * 3.0
				StyleFx.line(ci, c + d * r - s, c + d * r + s, col, 1.0, 2)
		"clock":
			# (phase 4, the Deadline: a clock face, twelve ticks pointing in, coming round clockwise from
			# twelve; the one at twelve twice as long; whole, the rim too)
			if whole:
				StyleFx.ring(ci, c, r, col, 1.0, 2)
			for i in k:
				var m := top + step * float(i)
				var d := Vector2(cos(m), sin(m))
				StyleFx.line(ci, c + d * r, c + d * (r - (8.0 if i == 0 else 4.0)), col, 1.0, 2)
		"ripple":
			# (phase 4, the Deep-Sea Director: the ring in waves, each twelfth an arc a little further out
			# or in than the one before)
			for i in k:
				var rr := r + (2.5 if i % 2 == 0 else -2.5)
				StyleFx.arc(ci, c, rr, top + step * float(i), top + step * float(i + 1), col, 3 if whole else 2, col, true, true)
		"brackets":
			# (four quarters, each a twelfth short at both ends, their ends turned in by a tick)
			var q := mini(int(ceil(float(k) / 3.0)), 4)
			for i in q:
				var a0 := top + PI / 2.0 * float(i) + step * 0.35
				var a1 := top + PI / 2.0 * float(i + 1) - step * 0.35
				StyleFx.arc(ci, c, r, a0, a1, col, 2, col, true, false)
				# (code review f7 L4: no array per tick and frame)
				var d0 := Vector2(cos(a0), sin(a0))
				var d1 := Vector2(cos(a1), sin(a1))
				StyleFx.line(ci, c + d0 * r, c + d0 * (r - 4.0), col, 1.0, 2)
				StyleFx.line(ci, c + d1 * r, c + d1 * (r - 4.0), col, 1.0, 2)
		_:
			# (floor 6's gate round 1: "the pink ring round a colleague is the same thin pink line as the
			# quiet shield arc": the whole ring of the last quarter is three pixels)
			if whole:
				StyleFx.ring(ci, c, r, col, 1.0, 3)
			else:
				StyleFx.arc(ci, c, r, top, top + step * k, col, 2, col, true, true)


## One of the CFO's windup coins, its middle at buffer pixel `q` (A_COIN_ROWS): flat in the dark pink
## with the darkest rim while the mark closes, `whole` the pink with a light top-left. Draws between
## the caller's StyleFx.begin and end; no allocation.
func _a_coin(ci: CanvasItem, q: Vector2i, whole: bool) -> void:
	var rim := StyleFx.DANGER_DARK if whole else A_COIN_RIM_DARK
	var face := StyleFx.DANGER if whole else StyleFx.DANGER_DARK
	var n := A_COIN_ROWS.size()
	for j in n:
		var half: int = A_COIN_ROWS[j]
		var y := q.y + j - n / 2
		if j == 0 or j == n - 1:
			ci.draw_rect(Rect2(q.x - half, y, 2 * half + 1, 1), rim)
			continue
		ci.draw_rect(Rect2(q.x - half, y, 1, 1), rim)
		ci.draw_rect(Rect2(q.x + half, y, 1, 1), rim)
		ci.draw_rect(Rect2(q.x - half + 1, y, 2 * half - 1, 1), face)
		if whole and j <= 2:
			ci.draw_rect(Rect2(q.x - half + 1, y, 3 if j == 1 else 1, 1), A_COIN_LIGHT)
	StyleFx.quads += 1


## A lane on the floor from `a` to `b`: dashes in the dark pink, filled up to `fill` in the pink,
## and an arrow head at its end.
func _a_lane(ci: CanvasItem, a: Vector2, b: Vector2, dir: Vector2, red: Color, fill: float, thick: int) -> void:
	StyleFx.line(ci, a, b, StyleFx.DANGER_DARK, 1.0, maxi(thick, 2), 5, 4)
	if fill < 1.0 or thick > 1:
		StyleFx.line(ci, a, a.lerp(b, fill), red, 1.0, thick)
	var side := Vector2(-dir.y, dir.x) * 4.0
	StyleFx.line(ci, b, b - dir * 6.0 + side, red, 1.0, 2)
	StyleFx.line(ci, b, b - dir * 6.0 - side, red, 1.0, 2)


func _draw() -> void:
	# v0.17 the player is hit: a red edge round the room for a moment.
	if hurt_flash > 0.0:
		var c: Color = pal.get("alert", Color(0.9, 0.2, 0.25))
		c.a = 0.55 * hurt_flash / HURT_FLASH
		# (phase 3: round what the screen shows of the zoomed world, under the band)
		var sz := GameView.view_size()
		var band := 18.0 / GameView.vk()
		for i in 4:
			var cc := c
			cc.a *= 1.0 - i * 0.22
			draw_rect(Rect2(GameView.cam + Vector2(i, band + i), sz - Vector2(2 * i, band + 2 * i)), cc, false, 1.0)
	var ring_c: Color = pal["player-shot"]
	for r in _rings:
		if GameView.style_a:
			# (style A: every ring lies on the floor, under the figures: `a_floor_draw`)
			continue
		var c := ring_c
		c.a = 0.35 * r[2] / 0.18
		PixelDraw.ring(self, GameView.to_screen(r[0]), r[1] * GameView.SCALE, c)
	for l in _levels:
		var t: float = 1.0 - l[1] / LEVEL_LIFE
		if GameView.style_a:
			continue
		var c: Color = pal["possessed"]
		c.a = 0.9 * (1.0 - t)
		PixelDraw.ring(self, GameView.to_screen(l[0]) + Vector2(0, -10 - 16 * t), 6.0 + 26.0 * t, c, 2)
	for w in _waves:
		var t: float = 1.0 - w[2] / WAVE_LIFE
		var c: Color = pal["fluorescent"]
		c.a = 0.9 * (1.0 - t)
		var rad: float = w[1] * GameView.SCALE * (0.25 + 0.75 * t)
		if GameView.style_a:
			continue
		PixelDraw.ring(self, GameView.to_screen(w[0]), rad, c, 2)
		c = pal["player-shot"]
		c.a = 0.5 * (1.0 - t)
		PixelDraw.ring(self, GameView.to_screen(w[0]), rad * 0.8, c)
	for z in _zaps:
		if GameView.style_a:
			StyleFx.zap(self, GameView.to_screen(z[0]), GameView.to_screen(z[1]) + Vector2(0, -12), pal["firewall"])
			continue
		draw_line(GameView.to_screen(z[0]), GameView.to_screen(z[1]) + Vector2(0, -12), pal["firewall"], 1.0)
	for d in (_dust if not dust_frames.is_empty() else []):
		var f: int = clampi(int((1.0 - d[1] / d[2]) * dust_frames.size()), 0, dust_frames.size() - 1)
		var t := dust_frames[f]
		if GameView.style_a:
			draw_texture(t, GameView.snap(GameView.to_screen(d[0]) - t.get_size() / 2.0))
			continue
		draw_texture(t, (GameView.to_screen(d[0]) - t.get_size() / 2.0).floor(), Color(1, 1, 1, 0.85))
	for b in _booms:
		if b[1] > 0.0:
			continue
		var f := clampi(int(b[2] / BOOM_LIFE * boom_frames.size()), 0, boom_frames.size() - 1)
		var t := boom_frames[f]
		if GameView.style_a:
			draw_texture(t, GameView.snap(GameView.to_screen(b[0]) - t.get_size() / 2.0 + Vector2(0, -8)))
			continue
		draw_texture(t, (GameView.to_screen(b[0]) - t.get_size() / 2.0 + Vector2(0, -8)).floor())
	for a in _auras:
		if GameView.style_a:
			continue
		var c: Color = pal["possessed"]
		c.a = 0.6 * a[2] / AURA_LIFE
		PixelDraw.ring(self, GameView.to_screen(a[0]), a[1] * GameView.SCALE * (1.0 - a[2] / AURA_LIFE), c)
	if GameView.style_a:
		StyleFx.parts(self, _parts, spark_tex)
		StyleFx.draw_puffs(self, _a_arriving())
	for p in _parts:
		if GameView.style_a:
			break
		if p[4] < 0 and p[4] != -2:
			# A spark (v0.3): the theme's spark sprite, or a 2-pixel square.
			if spark_tex != null:
				draw_texture(spark_tex, GameView.to_screen(p[0]).floor() - Vector2(1, 1))
			else:
				draw_rect(Rect2(GameView.to_screen(p[0]), Vector2(2, 2)), p[3])
			continue
		if p[4] == -2:
			# v0.17 a streak: two pixels along its flight.
			var v: Vector2 = p[1]
			var st := Vector2(2, 1) if absf(v.x) >= absf(v.y) else Vector2(1, 2)
			draw_rect(Rect2(GameView.to_screen(p[0]).floor(), st), p[3])
			continue
		draw_rect(Rect2(GameView.to_screen(p[0]), Vector2(p[4], p[4])), p[3])
	_impacts_draw()
	# (style A: no white sheet over the room, which the screen pass would turn into a pattern;
	# a burst lights the floor under it instead: `a_floor_draw`)
	if _flash > 0.0 and not GameView.style_a:
		draw_rect(Rect2(GameView.cam, Vector2(GameView.SIZE)), Color(1, 1, 1, 0.22 * _flash / 0.08))
	for sl in _slams:
		var t: float = 1.0 - sl[2] / sl[3]
		if GameView.style_a:
			continue
		# v0.12: the blow itself, in paper white (red is no hint colour any more).
		var c: Color = pal["paper"]
		c.a = 0.9 * (1.0 - t)
		PixelDraw.ring(self, GameView.to_screen(sl[0]), sl[1] * GameView.SCALE * (0.6 + 0.4 * t), c, 3)
	for rl in _rallies:
		var t: float = 1.0 - rl[2] / RALLY_LIFE
		if GameView.style_a:
			continue
		var c: Color = pal["fluorescent"]
		c.a = 0.8 * (1.0 - t)
		PixelDraw.ring(self, GameView.to_screen(rl[0]), rl[1] * GameView.SCALE * (0.3 + 0.7 * t), c, 2)
	if sim == null:
		return
	_zones_draw()
	_shields_and_haste()
	if hints:
		_telegraphs()
	_body_tells()
	_lash_draw()
	_powers_draw()
	var en := sim.enemies
	for e in en.count:
		if en.alive[e] == 0:
			continue
		# v0.16: the two statuses that last longest (an intensity status by its stacks first) as
		# icons; a status without an icon keeps its pip.
		var best := [-1, -1]
		var best_t := [0.0, 0.0]
		var x := 0
		for k in sim.statuses.count():
			if not en.has_status(e, k) or k >= status_colors.size():
				continue
			if k < status_icons.size() and status_icons[k] != null:
				var t: float = en.status[k * EnemyPool.MAX + e] + 10.0 * en.stacks[k * EnemyPool.MAX + e]
				if t > best_t[0]:
					best[1] = best[0]
					best_t[1] = best_t[0]
					best[0] = k
					best_t[0] = t
				elif t > best_t[1]:
					best[1] = k
					best_t[1] = t
				continue
			var at: Vector2 = GameView.to_screen(en.pos[e]) + Vector2(-4 + x * 4, -42)
			draw_rect(Rect2(at - Vector2(1, 1), Vector2(4, 4)), pal["ink"])
			draw_rect(Rect2(at, Vector2(2, 2)), status_colors[k])
			x += 1
		var shown := 0 if best[0] < 0 else (1 if best[1] < 0 else 2)
		for j in shown:
			var tex: Texture2D = status_icons[best[j]]
			var top: Vector2 = GameView.to_screen(en.pos[e]) + Vector2(-4.0 * shown + j * 9, -52)
			# (a style A status icon is 12 pixels, 9 layout units: 13 pixels apart, on whole pixels)
			if GameView.style_a:
				var up := 52.0
				var hy: float = float(a_head.call(e)) if a_head.is_valid() else 0.0
				if hy > 0.0:
					up = hy + 10.5
				top = GameView.snap(GameView.to_screen(en.pos[e]) + Vector2(-4.5 * shown + j * 9.75, -up))
				draw_texture(tex, top)
				continue
			draw_texture(tex, top.floor())


## v0.16 zones (docs/plans/v0.16.md §5.4): a patch in its status colour with an ink edge and slow
## fumes rising from it; Toxic olive-yellow (never the enemy magenta or the player's orange and
## white); a lure (the cake) shows its icon in the middle. An enemy's zone gets a dashed edge.
func _zones_draw() -> void:
	for z in sim.zones:
		var k := int(z[5])
		var col: Color = status_colors[k] if k < status_colors.size() else Color(0.7, 0.7, 0.3)
		var c: Vector2 = GameView.to_screen(z[0])
		var r := float(z[1]) * GameView.SCALE
		var fade := clampf(float(z[2]) / 0.6, 0.0, 1.0)
		# Phase 4 prep: on whole pixels (PixelDraw), the area a dither.
		# (style A: the patch and its edge are floor markings, under the figures: `_a_zones`)
		if not GameView.style_a:
			PixelDraw.dither_disc(self, c, r, Color(col, 0.3 * fade))
			var edge := Color(col, 0.55 * fade)
			PixelDraw.ring(self, c, r, edge, 1, 16 if int(z[8]) == 1 else 0)
		# Fumes: small puffs rising from fixed spots (the tick and the spot, no random draw).
		for j in 6:
			var a := TAU * j / 6.0 + float(j) * 0.7
			var rise := fmod(float(sim.tick + j * 17) * 0.4, 12.0)
			var at := c + Vector2(cos(a), sin(a) * 0.6) * r * 0.6 + Vector2(0, -rise)
			if GameView.style_a:
				if fade > 0.3:
					StyleFx.chip(self, at, col, 0.9 * (1.0 - rise / 12.0))
				continue
			draw_rect(Rect2(at.floor(), Vector2(2, 2)), Color(col.lightened(0.2), 0.6 * fade * (1.0 - rise / 12.0)))
		if int(z[7]) != 0 and k < status_icons.size() and status_icons[k] != null:
			draw_texture(status_icons[k], GameView.snap(c - Vector2(4.5, 4.5)) if GameView.style_a else (c - Vector2(4, 4)).floor())


## v0.10 (Mark, 14 Dec 2026: "visueal ques to avoid"): what a boss is about to do, drawn while it
## winds up (EnemyPool.mv_*), always in the alert red and never text: a dash shows its lane (dashed,
## filling up as the windup runs out), a slam the ring it will hit (filling from the centre), a
## bounce its first diagonal; every windup blinks a "!" over the head. A running dash or bounce
## leaves a short trail.
func _telegraphs() -> void:
	var en := sim.enemies
	var red: Color = pal.get("alert", Color(0.9, 0.28, 0.3))
	var blink := int(sim.tick / 5) % 2 == 0
	for e in en.count:
		if en.alive[e] == 0 or en.mv_state[e] == EnemyPool.MV_NONE:
			continue
		var t: int = en.type[e]
		# The sim's own enemy types (fresh after a tweak reload), with their resolved attacks.
		if t >= sim.enemy_defs.size():
			continue
		var attacks: Array = sim.enemy_defs[t].get("attacks", [])
		var a := int(en.mv_attack[e])
		if a >= attacks.size():
			continue
		var at: Dictionary = attacks[a]
		var kind: String = at.get("kind", "dash")
		var p: Vector2 = en.pos[e]
		var c0 := GameView.to_screen(p)
		var dir: Vector2 = en.mv_dir[e]
		if en.mv_state[e] == EnemyPool.MV_WINDUP:
			var fill := clampf(1.0 - en.mv_t[e] / maxf(en.mv_len[e], 0.001), 0.0, 1.0)
			# (style A: lanes, rings and danger areas are drawn on the floor, `_a_telegraphs`;
			# here only the "!" over the head)
			match ("-" if GameView.style_a else kind):
				"-":
					pass
				"shot" when str(at.get("form", "")) == "audience":
					# Arena pass 2: the Q&A: a blinking pixel ring over every seat that will ask
					# (CoreSim.audience_spots), not a lane from the boss.
					var cq := red
					cq.a = 0.55 + 0.4 * fill
					for spot in sim.audience_spots(t, int(at.get("count", 1))):
						if spot.distance_to(sim.player_pos) < CoreSim.AUDIENCE_CLEAR:
							continue
						var sc := GameView.to_screen(spot)
						PixelDraw.ring(self, sc, 7.0 - 3.0 * fill, cq, 1 if blink else 2, 0, Color(pal["ink"], 0.6))
				"shot":
					# v0.11 an aimed shot: a dashed line per bullet (or short spokes all round for a
					# ring), filling up as the windup runs out; fixed once the aim is locked.
					var n := maxi(int(at.get("count", 1)), 1)
					var spread := deg_to_rad(float(at.get("spread", 0.0)))
					var ring := float(at.get("spread", 0.0)) >= 300.0
					var length := 54.0 if ring else 150.0
					var ca := red
					ca.a = 0.6
					var cs := red
					cs.a = 0.95
					for k in n:
						var ang := dir.angle() if n == 1 else dir.angle() + (k / float(n - 1) - 0.5) * spread
						var d := Vector2.RIGHT.rotated(ang)
						var from := c0 + d * 8.0
						var end := GameView.to_screen(p + d * length)
						_dashed(from, end, ca, 1.0)
						draw_line(from, from.lerp(end, fill), cs, 2.0)
				"summon":
					# v0.11 a summon: a dashed circle on the floor where the newcomer appears.
					var cr := red
					cr.a = 0.5 + 0.4 * fill
					var feet := c0 + Vector2(0, 6)
					var rad := 10.0 + 8.0 * fill
					# Arena pass 2: on whole pixels (PixelDraw), not a smooth arc.
					PixelDraw.ring(self, feet, rad, cr, 1, 6)
				"rally":
					# v0.11 a rally: the ring it will reach, dashed, closing in as the windup runs.
					var rr := float(at.get("radius", 180.0)) * GameView.SCALE
					var cq: Color = pal["fluorescent"]
					cq.a = 0.25 + 0.5 * fill
					PixelDraw.ring(self, c0, rr, cq, 1, 16)
					cq.a = 0.7
					PixelDraw.ring(self, c0, rr * fill, cq)
				"slam":
					var r := float(at.get("radius", 80.0)) * GameView.SCALE
					var cf := red
					# Arena pass 2: a dithered danger area growing to a two-pixel ring (PixelDraw).
					cf.a = 0.3 + 0.35 * fill
					PixelDraw.dither_disc(self, c0, r * fill, cf)
					var co := red
					co.a = 0.85 if blink else 0.55
					PixelDraw.ring(self, c0, r, co, 2, 0, Color(pal["ink"], 0.5))
				"burrow":
					# Lore phase 3: a crawl's tell is the bow and the bulge (object_layer), no lane.
					pass
				"bounce":
					# The first diagonal it will take, and a ring: it will not stop at a wall.
					var cb := red
					cb.a = 0.8
					var end := GameView.to_screen(p + dir * 160.0)
					_dashed(c0, end, cb, 1.0)
					var side := Vector2(-dir.y, dir.x) * 4.0
					draw_line(end, end - dir * 6.0 + side, cb, 2.0)
					draw_line(end, end - dir * 6.0 - side, cb, 2.0)
					cb.a = 0.35 + 0.4 * fill
					PixelDraw.ring(self, c0 + Vector2(0, -8), 14.0 + 4.0 * fill, cb)
				_:
					var length := float(at.get("speed", 450.0)) * float(at.get("time", 0.4))
					var end := GameView.to_screen(p + dir * length)
					var cd := red
					cd.a = 0.45
					_dashed(c0, end, cd, 2.0)
					var cl := red
					cl.a = 0.9
					draw_line(c0, c0.lerp(end, fill), cl, 2.0)
					# The arrow head at the end of the lane.
					var side := Vector2(-dir.y, dir.x) * 4.0
					draw_line(end, end - dir * 6.0 + side, cl, 2.0)
					draw_line(end, end - dir * 6.0 - side, cl, 2.0)
			if blink:
				# A pixel "!" over the head (not text: two rectangles).
				var top := c0 + Vector2(0, -float(en.hurt_up[e]) * GameView.SCALE - 22.0)
				draw_rect(Rect2(top + Vector2(-2, -1), Vector2(5, 10)), pal["ink"])
				draw_rect(Rect2(top + Vector2(-1, 0), Vector2(3, 5)), red)
				draw_rect(Rect2(top + Vector2(-1, 6), Vector2(3, 2)), red)
		else:
			var ct := red
			for k in 3:
				ct.a = 0.35 - k * 0.1
				var back := GameView.to_screen(p - dir * (14.0 + 14.0 * k))
				if GameView.style_a:
					# (the wake of a run: three dots that shrink, whole pixels)
					StyleFx.dot(self, back + Vector2(0, -8), 3.0 - k, StyleFx.DANGER)
					continue
				draw_circle(back + Vector2(0, -8), 6.0 - k, ct)


func _pose_name(e: int) -> String:
	var t: int = sim.enemies.type[e]
	if t >= sim.enemy_defs.size():
		return ""
	var attacks: Array = sim.enemy_defs[t].get("attacks", [])
	var a := int(sim.enemies.mv_attack[e])
	return EnemyPose.pose_of(attacks[a]) if a < attacks.size() else ""


## v0.12 what the body tells besides the sprite's pose (game/enemy_pose.gd): the glint of an
## aimed shot at its hand just before it lets go, and two paper-white pixels circling the head of
## a colleague that is dazed or recovering (the moment to hit it back). A colleague held by the
## tentacle arm has the arm's coil round its middle.
func _body_tells() -> void:
	var en := sim.enemies
	var glint: Color = pal["paper"]
	var ink: Color = pal["ink"]
	for e in en.count:
		if en.alive[e] == 0:
			continue
		var c0 := GameView.to_screen(en.pos[e])
		var head := c0 + Vector2(0, -float(en.hurt_up[e]) * GameView.SCALE - 4.0)
		# v0.17 a drawn colleague tells with its sheet (the glint is the thing in its hand).
		if en.mv_state[e] == EnemyPool.MV_WINDUP and not anim_types.has(int(en.type[e])) and EnemyPose.of(sim, e)["glint"]:
			var d: Vector2 = en.mv_dir[e]
			var at := c0 + Vector2(signf(d.x) * 7.0, -10.0)
			draw_rect(Rect2(at - Vector2(2, 0), Vector2(5, 1)), glint)
			draw_rect(Rect2(at - Vector2(0, 2), Vector2(1, 5)), glint)
		# v0.17 a body hit (dash, slam) about to go: the feet scuff the carpet behind the line it
		# will take (a shape cue next to the contour's colour). Round 4: a dash kicks bright puffs
		# straight back along its line (an up or down dash too), more and further as it nears the
		# release; a slam presses a ring of dust out round both feet: line against circle.
		# Round 6: a dart's plant and a charge's spot are told dashes too (toward the player).
		var ready := en.mv_state[e] == EnemyPool.MV_NONE and en.mp_s[e] == 2 and en.move_pat[e] in [EnemyPool.MP_DART, EnemyPool.MP_PATROL]
		if (ready or (en.mv_state[e] == EnemyPool.MV_WINDUP and EnemyPhase.move_kind(sim, e) in ["dash", "slam"])) and anim_types.has(int(en.type[e])):
			var f := EnemyPhase.fill(sim, e) if not ready else clampf(1.0 - en.mp_t[e] / 0.45, 0.0, 1.0)
			if f > EnemyAnim.WINDUP_F1:
				var feet := c0 + Vector2(0, 16)
				var dust: Color = pal["paper"]
				var shade: Color = pal["wall"]
				var grow := clampf((f - EnemyAnim.WINDUP_F1) / (1.0 - EnemyAnim.WINDUP_F1), 0.0, 1.0)
				if ready or EnemyPhase.move_kind(sim, e) == "dash":
					var line: Vector2 = (sim.player_pos - en.pos[e]).normalized() if ready else en.mv_dir[e]
					var back: Vector2 = -line if line.length_squared() > 0.01 else Vector2.LEFT
					for k in 4:
						var ph := float((sim.tick / 3 + k * 3) % 8) / 8.0
						var at := feet + (back * (5.0 + (8.0 + 8.0 * grow) * ph) + back.orthogonal() * float(k % 3 - 1) * 3.0).round()
						dust.a = 0.85 * (1.0 - ph)
						shade.a = dust.a
						if GameView.style_a:
							# (style A: a chip that shrinks, never a fading square)
							StyleFx.chip(self, at, pal["paper"], 1.0 - ph)
							continue
						draw_rect(Rect2(at + Vector2(0, 1), Vector2(3, 2)), shade)
						draw_rect(Rect2(at, Vector2(3, 2)), dust)
				else:
					var r := 6.0 + 7.0 * grow
					# (style A, floor 5 gate 2: "white dots that read as snow": the slam's mark at the
					# reach, _a_slam_dust, tells it; no paper chips circling the feet)
					if GameView.style_a:
						continue
					for k in 8:
						var a := TAU * float(k) / 8.0 + float(sim.tick / 6) * 0.2
						var at := feet + Vector2(cos(a) * r, sin(a) * r * 0.45).round()
						dust.a = 0.45 + 0.4 * grow
						shade.a = dust.a
						draw_rect(Rect2(at + Vector2(0, 1), Vector2(2, 2)), shade)
						draw_rect(Rect2(at, Vector2(2, 2)), dust)
		# Round 8: a running dash, a dart's burst or a charge leaves short speed lines behind it
		# (neutral paper, not a floor hint), so a fast body reads as running, not sliding.
		var run_dir := Vector2.ZERO
		if en.mv_state[e] == EnemyPool.MV_DASH:
			run_dir = en.mv_dir[e]
		elif en.mv_state[e] == EnemyPool.MV_NONE and en.mp_s[e] == 1 and en.move_pat[e] == EnemyPool.MP_DART:
			run_dir = en.mp_v[e].normalized()
		elif en.mv_state[e] == EnemyPool.MV_NONE and en.mp_s[e] == 1 and en.move_pat[e] == EnemyPool.MP_PATROL:
			run_dir = (sim.player_pos - en.pos[e]).normalized()
		if run_dir.length_squared() > 0.01:
			var lc: Color = pal["paper"]
			lc.a = 0.55
			var mid := c0 + Vector2(0, -10)
			for j in 3:
				var o := run_dir.orthogonal() * float(j - 1) * 5.0
				var a0 := mid - run_dir * (8.0 + float((sim.tick + j * 2) % 4)) + o
				if GameView.style_a:
					StyleFx.line(self, a0, a0 - run_dir * (5.0 + float(j % 2) * 3.0), pal["paper"], 1.0, 1, 3, 2)
					continue
				draw_line(a0.round(), (a0 - run_dir * (5.0 + float(j % 2) * 3.0)).round(), lc, 1.0)
		if en.held[e] > 0.0:
			var tc: Color = pal.get("glitch-cyan", Color(0.3, 0.9, 0.9))
			var mid := c0 + Vector2(0, -4)
			if GameView.style_a:
				StyleFx.arc(self, mid, 9.0, 0.2, PI - 0.2, tc, 1)
				StyleFx.arc(self, mid + Vector2(0, -5), 8.0, 0.3, PI - 0.3, tc, 1)
				continue
			draw_arc(mid, 9.0, 0.2, PI - 0.2, 10, ink, 3.0)
			draw_arc(mid, 9.0, 0.2, PI - 0.2, 10, tc, 1.0)
			draw_arc(mid + Vector2(0, -5), 8.0, 0.3, PI - 0.3, 10, ink, 3.0)
			draw_arc(mid + Vector2(0, -5), 8.0, 0.3, PI - 0.3, 10, tc, 1.0)
		elif en.stun[e] > 0.2 and en.mv_state[e] == EnemyPool.MV_NONE and (not GameView.style_a or not _a_own_recover(e)):
			# (phase 3, style A, f4 gate 2: "two white specks over the Ring Light as it flashes": no
			# stars over a colleague that only stands still after its own blow; code review 2 M2: a
			# stun from the player, a card, a weapon, a status, still shows them)
			for k in 2:
				var a := sim.tick * 0.25 + PI * k
				if GameView.style_a:
					StyleFx.chip(self, head + Vector2(cos(a) * 6.0, sin(a) * 2.0), glint, 0.7)
					continue
				draw_rect(Rect2(head + Vector2(cos(a) * 6.0, sin(a) * 2.0).round(), Vector2(2, 2)), glint)


## v0.12 the tentacle arm's lash: a wavy arm from the player to where it struck, in ink with a
## teal core and pale suckers, snapping back over LASH_LIFE.
func _lash_draw() -> void:
	var ink: Color = pal["ink"]
	var core: Color = pal.get("glitch-cyan", Color(0.3, 0.9, 0.9))
	var sucker: Color = pal["paper"]
	for l in _lashes:
		# v0.15 Vera's Patch Cable: the same snap, a blue cable with an orange connector.
		var whip := str(l[3]) == "whip"
		var from := GameView.to_screen(l[0]) + Vector2(0, -10)
		var to := GameView.to_screen(l[1]) + Vector2(0, -8)
		var life: float = l[2] / LASH_LIFE
		var out := minf((1.0 - life) * 3.0, 1.0)
		var tip := from.lerp(to, out if life > 0.35 else life / 0.35)
		var dv := tip - from
		var length := dv.length()
		if length < 2.0:
			continue
		var n := Vector2(-dv.y, dv.x) / length
		var pts := PackedVector2Array()
		var segs := maxi(int(length / 4.0), 4)
		for k in segs + 1:
			var t := float(k) / segs
			pts.append(from + dv * t + n * sin(t * TAU * 1.5 + l[2] * 40.0) * 3.0 * (1.0 - t * 0.5))
		if GameView.style_a:
			# Style A: the arm as stepped pixels, three wide with its core, no smooth stroke.
			for k in pts.size() - 1:
				# (an enemy's lash has the enemy pink for its core)
				StyleFx.line(self, pts[k], pts[k + 1], ink, 1.0, 3, 0, 0, StyleFx.DANGER if str(l[3]) == "enemy" else (core if not whip else CABLE))
			if whip:
				StyleFx.line(self, tip - Vector2(1, 0), tip + Vector2(1, 0), pal["player"], 1.0, 3)
			continue
		draw_polyline(pts, ink, 4.0 if not whip else 3.0)
		draw_polyline(pts, core if not whip else CABLE, 2.0 if not whip else 1.0)
		if whip:
			draw_rect(Rect2((tip - Vector2(1, 1)).round(), Vector2(3, 3)), pal["player"])
			continue
		for k in range(2, pts.size() - 1, 3):
			draw_rect(Rect2(pts[k].round(), Vector2(1, 1)), sucker)


## v0.13 the player's powers: the swing (a bright sweep along the arc), the beam (its charge as a
## growing glow at the player, then a wide bright band with a white core that flickers) and the
## blade waves of a release (crescents facing where they fly). Player colours only (the
## player-shot cyan and white), never the enemy-shot pink.
func _powers_draw() -> void:
	var cyan: Color = pal["player-shot"]
	var white: Color = pal.get("paper", Color.WHITE)
	for w in _swings:
		var t: float = 1.0 - w[4] / SWING_LIFE
		var c := GameView.to_screen(w[0]) + Vector2(0, -8)
		var r: float = w[2] * GameView.SCALE
		var half: float = w[3] * 0.5
		var a0: float = w[1] - half
		var sweep: float = w[3] * minf(t * 1.6, 1.0)
		if GameView.style_a:
			StyleFx.swoosh(self, c, r, a0, sweep, 1.0 - t * 0.8)
			continue
		var col := cyan
		col.a = 1.0 - t * 0.7
		draw_arc(c, r, a0, a0 + sweep, 18, col, 4.0)
		var wc := white
		wc.a = 1.0 - t
		draw_arc(c, r - 3.0, a0, a0 + sweep, 18, wc, 1.0)
	for hp in _hops:
		var f: float = hp[2] / HOP_LIFE
		var a := GameView.to_screen(hp[0]) + Vector2(0, -10)
		var b := GameView.to_screen(hp[1]) + Vector2(0, -10)
		if GameView.style_a:
			StyleFx.line(self, a, b, pal["player-shot"], 0.7 * f, 5, 6, 3)
			StyleFx.line(self, a.lerp(b, 0.3), b, white, f, 1, 4, 2)
			continue
		var hc := cyan
		hc.a = 0.6 * f
		draw_line(a, b, hc, 8.0 * f + 1.0)
		var hw := white
		hw.a = f
		draw_line(a.lerp(b, 0.3), b, hw, 1.0)
	var p := GameView.to_screen(sim.player_pos) + Vector2(0, -10)
	# v0.14 the Super Senior's aura (tiers with `aura`): a flickering ring at its reach.
	if sim.senior_tier > 0 and sim.senior_tier <= (sim.senior_cfg.get("tiers", []) as Array).size():
		var tier: Dictionary = sim.senior_cfg.get("tiers", [])[sim.senior_tier - 1]
		if float(tier.get("aura", 0.0)) > 0.0:
			var ar := float(tier.get("aura_reach", 90.0)) * GameView.SCALE
			var ac: Color = pal["fluorescent"]
			ac.a = 0.35 + 0.2 * sin(sim.tick * 0.5)
			if not GameView.style_a:
				PixelDraw.ring(self, p, ar, ac)
			if not GameView.style_a:
				draw_arc(p, ar - 2.0, sim.tick * 0.08, sim.tick * 0.08 + PI, 20, Color(pal["player"], 0.5), 1.0)
	if not sim.beam_cfg.is_empty() and sim.beam_left <= 0.0 and sim.beam_charge > 0.0:
		var f := clampf(sim.beam_charge / float(sim.beam_cfg.get("charge", 3.0)), 0.0, 1.0)
		var gc := cyan
		gc.a = 0.25 + 0.5 * f
		if GameView.style_a:
			# (the charge: a dot that grows at the hand, and a small ring round it when full)
			StyleFx.dot(self, p, 1.0 + 3.0 * f, cyan)
			if f > 0.8:
				StyleFx.ring(self, p, 6.0 + (2.0 if int(sim.tick / 6) % 2 == 0 else 0.0), cyan, 1.0, 2)
		else:
			draw_circle(p, 1.0 + 4.0 * f, gc)
		if f > 0.8 and not GameView.style_a:
			draw_arc(p, 6.0 + 2.0 * sin(sim.tick * 0.9), 0.0, TAU, 16, white, 1.0)
	if sim.beam_left > 0.0:
		var to := GameView.to_screen(sim.beam_end()) + Vector2(0, -10)
		var wdt := float(sim.beam_cfg.get("width", 24.0)) * GameView.SCALE
		var flick := 0.85 + 0.15 * sin(sim.tick * 1.7)
		var bc := cyan
		bc.a = 0.55
		if GameView.style_a:
			# (the beam power: a band of whole pixels, the deep cyan outside, the cyan, a white
			# core; it flickers a pixel narrower and wider, never half-transparent)
			var wide := maxi(int(wdt * GameView.A_K) + (1 if int(sim.tick / 3) % 2 == 0 else -1), 5) | 1
			StyleFx.line(self, p, to, Color("#12A5B0"), 1.0, wide)
			StyleFx.line(self, p, to, Color("#2DE2C4"), 1.0, maxi(wide * 6 / 10, 3) | 1)
			StyleFx.line(self, p, to, Color("#A8F0FF"), 1.0, maxi(wide * 3 / 10, 1) | 1, 0, 0, Color.WHITE)
			StyleFx.dot(self, p, wdt * 0.4, Color.WHITE)
		else:
			draw_line(p, to, bc, wdt * flick)
			draw_line(p, to, cyan, wdt * 0.55 * flick)
			draw_line(p, to, white, maxf(wdt * 0.22, 1.0))
			draw_circle(p, wdt * 0.5, white)
	for bl in sim.blades:
		var c := GameView.to_screen(bl[0]) + Vector2(0, -8)
		var r := (float(bl[5]) if bl.size() > 6 else float(sim.release_cfg.get("radius", 30.0))) * GameView.SCALE
		var ang: float = (bl[1] as Vector2).angle()
		var fade := clampf(float(bl[2]) / 0.3, 0.0, 1.0)
		if GameView.style_a:
			StyleFx.swoosh(self, c, r, ang - 1.2, 1.2, fade)
			StyleFx.swoosh(self, c, r, ang + 1.2, -1.2, fade)
			continue
		var col := cyan
		col.a = fade
		draw_arc(c, r, ang - 1.2, ang + 1.2, 14, col, 4.0)
		var wc := white
		wc.a = fade
		draw_arc(c, r + 1.0, ang - 0.9, ang + 0.9, 12, wc, 1.5)


## v0.11 a raised shield: a bold arc in front of its bearer, where the Core stops shots
## (CoreSim._shield_block); gone while the bearer winds up, attacks or recovers (the opening).
## A hurried colleague (a rally's haste) gets a pulsing ring at its feet.
func _shields_and_haste() -> void:
	var en := sim.enemies
	var face_c: Color = pal["paper"]
	var ink: Color = pal["ink"]
	var hurry: Color = pal["fluorescent"]
	for e in en.count:
		if en.alive[e] == 0:
			continue
		if en.haste[e] > 0.0:
			var hc := hurry
			hc.a = 0.45 + 0.35 * sin(sim.tick * 0.5)
			if not GameView.style_a:
				PixelDraw.ring(self, GameView.to_screen(en.pos[e]) + Vector2(0, 8), 7.0, hc)
		if not en.has_shield(e) or not sim.shield_up(e):
			continue
		var f: Vector2 = en.face[e]
		var mid: Vector2 = en.pos[e] + Vector2(0.0, (en.hurt_down[e] - en.hurt_up[e]) * 0.5)
		var reach: float = en.hurt_r[e] + absf(f.y) * (en.hurt_up[e] + en.hurt_down[e]) * 0.5 + CoreSim.SHIELD_PAD
		var half := acos(clampf(en.shield_cos[e], -1.0, 1.0))
		var c := GameView.to_screen(mid)
		var rad := reach * GameView.SCALE
		if GameView.style_a:
			# (style A draws it on the floor layer, _a_shields)
			continue
		draw_arc(c, rad, f.angle() - half, f.angle() + half, 16, ink, 4.0)
		draw_arc(c, rad, f.angle() - half, f.angle() + half, 16, face_c, 2.0)


func _dashed(a: Vector2, b: Vector2, c: Color, width: float) -> void:
	var length := a.distance_to(b)
	if length < 1.0:
		return
	var d := (b - a) / length
	var x := 0.0
	while x < length:
		draw_line(a + d * x, a + d * minf(x + 5.0, length), c, width)
		x += 9.0
