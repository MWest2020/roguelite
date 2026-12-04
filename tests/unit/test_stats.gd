extends TestCase
## Stats as (base + flat) x mult in a fixed order (spec §4, docs/reference/stats.md).


func test_flat_before_mult() -> void:
	var s := StatBlock.new()
	s.add_item_stats({"damage": {"mult": 2.0}})
	s.add_item_stats({"damage": {"flat": 1.0}})
	s.compute()
	eq(s.get_stat("damage"), (3.5 + 1.0) * 2.0, "(base + flat) x mult, whatever the pickup order")


func test_mults_multiply() -> void:
	var s := StatBlock.new()
	s.add_item_stats({"range": {"mult": 1.5}})
	s.add_item_stats({"range": {"mult": 0.5}})
	s.compute()
	eq(s.get_stat("range"), float(StatBlock.BASE["range"]) * 0.75, "mult product")


func test_caps_and_floors() -> void:
	var s := StatBlock.new()
	# Base fire rate + this flat = 20 shots/s before the soft cap.
	s.add_item_stats({"fireRate": {"flat": 20.0 - float(StatBlock.BASE["fireRate"])}, "moveSpeed": {"mult": 5.0}, "shotSpeed": {"mult": 0.01}})
	s.compute()
	eq(s.get_stat("fireRate"), 8.0 + sqrt(12.0), "fire rate soft cap: 8 + sqrt(20 - 8)")
	eq(s.get_stat("moveSpeed"), StatBlock.MOVE_SPEED_CAP, "move speed hard cap")
	eq(s.get_stat("shotSpeed"), 0.3, "shot speed floor")
	var big := StatBlock.new()
	for k in 40:
		big.add_item_stats({"damage": {"mult": 3.0}})
	big.compute()
	check(big.get_stat("damage") > 1e18, "damage has no cap")
	check(big.all_finite(), "3^40 is still finite")


func test_nan_is_visible() -> void:
	var s := StatBlock.new()
	s.add_item_stats({"luck": {"flat": NAN}})
	s.compute()
	check(not s.all_finite(), "a NaN stat is not hidden from the fuzzer")
