class_name RngStreams
extends RefCounted
## Seeded random streams for one run (spec §3, AGENTS.md rule 5).
##
## A run has one 8-character seed code. Each stream gets its own RandomNumberGenerator, seeded
## from a hash of the code and the stream's name, so drawing more from one stream (say, combat,
## because the player fought differently) never changes another (layout or loot).
## Never use the global randi()/randf()/randomize(), Array.shuffle() or Array.pick_random():
## the test suite fails the build when code under core/, game/ or tools/ calls them.

## Characters a seed code may use: no 0/O, 1/I/L, so a code read aloud or typed is unambiguous.
const ALPHABET := "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
const CODE_LENGTH := 8
## v0.3: "levels" draws the level-up perks (only level-ups draw from it, so when they happen
## never moves the floors, the loot or the fights).
## v0.15b: "legendary" places the legendary items once at the start of a run (CoreSim), so
## adding one never moves a floor, an offer or a chest.
const STREAMS: Array[String] = ["layout", "loot", "combat", "visual", "levels", "legendary"]

var code: String
var layout := RandomNumberGenerator.new()
var loot := RandomNumberGenerator.new()
var combat := RandomNumberGenerator.new()
var visual := RandomNumberGenerator.new()
var levels := RandomNumberGenerator.new()
var legendary := RandomNumberGenerator.new()


func _init(seed_code: String) -> void:
	code = normalize(seed_code)
	layout.seed = stream_seed(code, "layout")
	loot.seed = stream_seed(code, "loot")
	combat.seed = stream_seed(code, "combat")
	visual.seed = stream_seed(code, "visual")
	levels.seed = stream_seed(code, "levels")
	legendary.seed = stream_seed(code, "legendary")


## Upper-cases the code and drops characters outside the alphabet; pads or cuts to 8.
static func normalize(seed_code: String) -> String:
	var out := ""
	for c in seed_code.to_upper():
		if ALPHABET.contains(c):
			out += c
	while out.length() < CODE_LENGTH:
		out += ALPHABET[out.length() % ALPHABET.length()]
	return out.substr(0, CODE_LENGTH)


static func is_valid(seed_code: String) -> bool:
	if seed_code.length() != CODE_LENGTH:
		return false
	for c in seed_code:
		if not ALPHABET.contains(c):
			return false
	return true


## Makes a new seed code from an entropy value (the caller passes e.g. the clock), without
## touching the global RNG.
static func code_from_entropy(entropy: int) -> String:
	var rng := RandomNumberGenerator.new()
	rng.seed = entropy
	var out := ""
	for i in CODE_LENGTH:
		out += ALPHABET[rng.randi_range(0, ALPHABET.length() - 1)]
	return out


## 64-bit seed from two 32-bit FNV-1a hashes (different offsets), stable across platforms.
static func stream_seed(seed_code: String, stream: String) -> int:
	var text := seed_code + ":" + stream
	var hi := fnv1a32(text, 2166136261)
	var lo := fnv1a32(text, 3735928559)
	return (hi << 32) | lo


static func fnv1a32(text: String, offset: int) -> int:
	var h := offset & 0xFFFFFFFF
	for b in text.to_utf8_buffer():
		h = ((h ^ b) * 16777619) & 0xFFFFFFFF
	return h
