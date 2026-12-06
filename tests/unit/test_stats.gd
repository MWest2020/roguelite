extends TestCase
## Stats as (base + flat) x mult in a fixed order (spec §4, docs/reference/stats.md).


func test_flat_before_mult() -> void:
	var s := StatBlock.new()
	s.add_item_stats({"damage": {"mult": 1.5}})
	s.add_item_stats({"damage": {"flat": 1.0}})
	s.compute()
	eq(s.get_stat("damage"), (3.5 + 1.0) * 1.5, "(base + flat) x mult, whatever the pickup order (below the knee)")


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
	check(big.get_stat("damage") > 1e10, "damage has no hard cap (v0.4: a soft knee only)")
	check(big.all_finite(), "3^40 is still finite")


## v0.4 diminishing returns (Mark's playtest of 5 Dec 2026): above the knee a stat keeps growing,
## slower; below it nothing changes.
func test_soft_knees() -> void:
	var knee: float = 3.5 * float(StatBlock.SOFT_KNEES["damage"][0])
	var power: float = StatBlock.SOFT_KNEES["damage"][1]
	var s := StatBlock.new()
	s.add_item_stats({"damage": {"mult": 8.0}})
	s.compute()
	eq(s.get_stat("damage"), knee * pow(28.0 / knee, power), "damage x8 above the knee")
	check(s.get_stat("damage") > knee and s.get_stat("damage") < 28.0, "still more than the knee, less than x8")
	var more := StatBlock.new()
	more.add_item_stats({"damage": {"mult": 9.0}})
	more.compute()
	check(more.get_stat("damage") > s.get_stat("damage"), "every extra item still counts")
	var h := StatBlock.new()
	h.add_item_stats({"health": {"flat": 30.0}})
	h.compute()
	var hk: float = 6.0 * float(StatBlock.SOFT_KNEES["health"][0])
	eq(h.get_stat("health"), floorf(hk * pow(36.0 / hk, float(StatBlock.SOFT_KNEES["health"][1]))), "health above the knee, whole half-hearts")


func test_nan_is_visible() -> void:
	var s := StatBlock.new()
	s.add_item_stats({"luck": {"flat": NAN}})
	s.compute()
	check(not s.all_finite(), "a NaN stat is not hidden from the fuzzer")
