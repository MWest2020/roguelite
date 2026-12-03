extends TestCase
## Spec §11 test 1, §12 M1 done-means: the synergy fuzzer is green.
## CI runs CI_RUNS cases (about 3-4 minutes); `-- --long` runs 10 000 (spec), `--fuzz-runs=N`
## any number, `--shard=k/n` the k-th of n slices (parallel local runs). Each case is a pure
## function of its index: a failure prints the index, seed and items, and `--fuzz-case=N`
## replays exactly that case.

const CI_RUNS := 60
const LONG_RUNS := 10000


func test_synergy_fuzzer() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var fz := SynergyFuzzer.new(pack.items, pack.enemy_defs())
	var runs := LONG_RUNS if has_flag("long") else int(arg_value("fuzz-runs", str(CI_RUNS)))
	var first := 0
	var last := runs
	var shard := arg_value("shard", "")
	if not shard.is_empty():
		var k := int(shard.split("/")[0])
		var n := int(shard.split("/")[1])
		first = runs * k / n
		last = runs * (k + 1) / n
	var only := int(arg_value("fuzz-case", "-1"))
	if only >= 0:
		first = only
		last = only + 1
	var t0 := Time.get_ticks_msec()
	var worst := 0.0
	var mean_sum := 0.0
	var max_proj := 0
	var merges := 0
	var flats := 0
	var freed := 0
	var rooms := 0
	var failed := 0
	var rechecked := 0
	var per_item := {}
	for r in range(first, last):
		var res := fz.run_case(r)
		worst = maxf(worst, res["worst_ms"])
		mean_sum += res["mean_ms"]
		max_proj = maxi(max_proj, res.get("max_projectiles", 0))
		merges += res.get("merges", 0)
		flats += res.get("flat", 0)
		freed += res.get("freed", 0)
		rooms += res.get("rooms", 0)
		if res.get("rechecked", false):
			rechecked += 1
		for id in res["items"]:
			if not id.begins_with("fuzz_"):
				var acc: Array = per_item.get(id, [0, 0])
				per_item[id] = [acc[0] + 1, acc[1] + res.get("freed", 0)]
		if not res["ok"]:
			failed += 1
			var msg := "run %d seed %s items [%s]: %s" % [r, res["seed"], ",".join(res["items"]), res["error"]]
			printerr("     FUZZ FAIL " + msg)
			fail(msg)
		if (r - first + 1) % 50 == 0:
			print("     fuzz %d/%d  failed %d  worst tick %.1f ms  %.0f s" % [r - first + 1, last - first, failed, worst, (Time.get_ticks_msec() - t0) / 1000.0])
	var n_runs := maxi(last - first, 1)
	print("FUZZ runs=%d failed=%d worst_tick_ms=%.2f mean_tick_ms=%.2f max_projectiles=%d merges=%d flat_conversions=%d freed=%d rooms=%d rechecked=%d seconds=%.0f" % [
		last - first, failed, worst, mean_sum / n_runs, max_proj, merges, flats, freed, rooms, rechecked, (Time.get_ticks_msec() - t0) / 1000.0])
	if has_flag("long") or has_flag("balance"):
		# Spec §11 test 4 (a signal, not a gate): colleagues freed per run with each item.
		var ids := per_item.keys()
		ids.sort_custom(func(a, b): return per_item[a][1] / float(per_item[a][0]) > per_item[b][1] / float(per_item[b][0]))
		for id in ids:
			print("BALANCE %-26s runs=%5d freed_per_run=%.1f" % [id, per_item[id][0], per_item[id][1] / float(per_item[id][0])])
