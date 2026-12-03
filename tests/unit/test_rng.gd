extends TestCase
## Seeded RNG streams (spec §3, AGENTS.md rule 5).


func test_same_code_same_draws() -> void:
	var a := RngStreams.new("K7QX2M9P")
	var b := RngStreams.new("K7QX2M9P")
	for stream in RngStreams.STREAMS:
		var ra: RandomNumberGenerator = a.get(stream)
		var rb: RandomNumberGenerator = b.get(stream)
		for k in 20:
			eq(ra.randi(), rb.randi(), "%s draw %d" % [stream, k])


func test_streams_are_independent() -> void:
	var a := RngStreams.new("K7QX2M9P")
	var b := RngStreams.new("K7QX2M9P")
	for k in 500:
		b.combat.randi()
	for k in 20:
		eq(a.layout.randi(), b.layout.randi(), "layout draw %d after extra combat draws" % k)
		eq(a.loot.randi(), b.loot.randi(), "loot draw %d after extra combat draws" % k)
	var c := RngStreams.new("K7QX2M9P")
	check(c.layout.randi() != c.loot.randi() or c.layout.randi() != c.loot.randi(), "layout and loot differ")


func test_codes() -> void:
	eq(RngStreams.normalize("k7qx2m9p"), "K7QX2M9P", "upper-cased")
	eq(RngStreams.normalize("ab"), "ABCDEFGH", "padded to 8")
	check(RngStreams.is_valid(RngStreams.code_from_entropy(12345)), "generated code is valid")
	check(not RngStreams.is_valid("K7QX2M9O"), "O is not in the alphabet")
	check(RngStreams.new("AAAAAAAA").layout.seed != RngStreams.new("AAAAAAAB").layout.seed, "codes differ -> seeds differ")


func test_stream_seed_is_stable() -> void:
	# A fixed value: if this changes, every shared seed changes meaning. Update only on purpose.
	eq(RngStreams.fnv1a32("abc", 2166136261), 0x1A47E90B, "FNV-1a 32 of abc")
