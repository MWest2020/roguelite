extends SceneTree
## Test runner: `godot --headless --path . --script res://tests/run_tests.gd [-- flags]`.
## Runs every `test_*` method of every res://tests/unit/test_*.gd module (alphabetical, then in
## declaration order). Exits 0 when all pass and prints "TESTS PASSED n/n"; 1 otherwise.
## Flags after `--`: --only=<module substring>, --long (synergy fuzzer: 10 000 runs),
## --fuzz-runs=N, --shard=k/n, --fuzz-case=N, --balance, --frame-budget-ms=N, --update-golden (rewrite the
## seed-regression goldens), --use-balance-file (play the theme's balance file, not the defaults).
## docs/reference/tests.md has the details.

const UNIT_DIR := "res://tests/unit"

var _passed := 0
var _failed := 0
var _errors := ErrorCounter.new()


## GDScript has no exceptions: a script error aborts the function and returns. The runner
## counts every engine and script error while a test runs and fails the test when any occurred.
class ErrorCounter:
	extends Logger
	var count := 0
	var last := ""
	var _mutex := Mutex.new()

	func _log_error(function: String, file: String, line: int, code: String, rationale: String,
			_editor_notify: bool, error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		if error_type == ERROR_TYPE_WARNING:
			return
		_mutex.lock()
		count += 1
		last = "%s (%s:%d %s)" % [rationale if not rationale.is_empty() else code, file, line, function]
		_mutex.unlock()


func _initialize() -> void:
	_main.call_deferred()


func _main() -> void:
	OS.add_logger(_errors)
	var args := OS.get_cmdline_user_args()
	# The tests play the game's own balance, not the theme's balance file: a tweak by hand must
	# not turn the seed goldens red. --use-balance-file runs them with the file (with the default
	# values in it, every test passes the same: the proof that the file changes nothing).
	Balance.force_defaults = not "--use-balance-file" in args
	var only := ""
	for a in args:
		if a.begins_with("--only="):
			only = a.substr(7)
	var t0 := Time.get_ticks_msec()
	for path in _modules():
		if not only.is_empty() and not path.contains(only):
			continue
		var before := _errors.count
		var script: GDScript = load(path)
		if script == null or not script.can_instantiate() or _errors.count != before:
			_report(path.get_file(), ["the script does not load: %s" % _errors.last])
			continue
		var inst: TestCase = script.new()
		inst.args = args
		inst.tree = self
		inst.error_count = func() -> int: return _errors.count
		inst.last_error = func() -> String: return _errors.last
		for m in script.get_script_method_list():
			var mname: String = m["name"]
			if not mname.begins_with("test_"):
				continue
			inst.failures.clear()
			var t := Time.get_ticks_msec()
			var errors_before := _errors.count
			await inst.call(mname)
			if _errors.count != errors_before:
				inst.failures.append("%d engine/script error(s), last: %s" % [_errors.count - errors_before, _errors.last])
			_report("%s %s (%d ms)" % [path.get_file().get_basename(), mname, Time.get_ticks_msec() - t], inst.failures)
	var total := _passed + _failed
	print("elapsed %.1f s" % ((Time.get_ticks_msec() - t0) / 1000.0))
	if _failed == 0 and total > 0:
		print("TESTS PASSED %d/%d" % [_passed, total])
		quit(0)
	else:
		printerr("TESTS FAILED %d/%d" % [_failed, total])
		quit(1)


func _report(test_name: String, failures: Array) -> void:
	if failures.is_empty():
		_passed += 1
		print("ok   - %s" % test_name)
	else:
		_failed += 1
		printerr("FAIL - %s" % test_name)
		for f in failures.slice(0, 20):
			printerr("       %s" % f)
		if failures.size() > 20:
			printerr("       ... %d more" % (failures.size() - 20))


func _modules() -> Array[String]:
	var out: Array[String] = []
	var dir := DirAccess.open(UNIT_DIR)
	if dir == null:
		return out
	for f in dir.get_files():
		if f.begins_with("test_") and f.ends_with(".gd"):
			out.append(UNIT_DIR.path_join(f))
	out.sort()
	return out
