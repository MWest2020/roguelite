class_name Blink
extends RefCounted
## v0.13 (Mark, 16 Dec 2026: "The second shadow pickup is nice, but should blink every once in a
## while; same for tentacle. Even larger eye size on explosions"): when a sprite with eyes shows
## its other looks (theme.json `blink`: blink = eyes shut, wide = eyes wide). View only: driven by
## the sim's tick and a fixed salt per sprite, never by a random generator, so two sprites do not
## blink in step and a replay looks the same.

## Ticks between two blinks: PERIOD plus up to SPREAD more, per salt.
const PERIOD := 170
const SPREAD := 130
## Ticks the eyes stay shut (about a tenth of a second at 60 ticks per second).
const SHUT := 7
## Ticks the eyes stay wide after an explosion nearby.
const WIDE := 36
## How close an explosion has to be (world units) to startle a sprite.
const STARTLE_RANGE := 320.0


## A stable, non-negative salt from a few ints (no engine hash, so it never changes between
## versions).
static func salt(a: int, b: int = 0, c: int = 0) -> int:
	return absi((a * 73856093) ^ (b * 19349663) ^ (c * 83492791)) % 1000003


## The look at `tick`: "wide" while startled (tick < wide_until), "blink" for SHUT ticks once per
## period (every third blink a double blink), else "".
static func look(tick: int, s: int, wide_until: int = -1) -> String:
	if tick < wide_until:
		return "wide"
	var period := PERIOD + s % SPREAD
	var t := (tick + s) % period
	if t < SHUT:
		return "blink"
	if (tick + s) / period % 3 == 0 and t >= SHUT + 6 and t < SHUT * 2 + 6:
		return "blink"
	return ""


## The tick until which a sprite at `at` (world units) stays wide-eyed, given this tick's
## explosions ([centre, radius] pairs) and the current value.
static func startle(explosions: Array, at: Vector2, tick: int, wide_until: int) -> int:
	for ev in explosions:
		if Vector2(ev[0]).distance_to(at) <= STARTLE_RANGE + float(ev[1]):
			return maxi(wide_until, tick + WIDE)
	return wide_until
