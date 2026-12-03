class_name TestCase
extends RefCounted
## Base class for test modules under res://tests/unit/ (picked up by tests/run_tests.gd).
## Every method whose name starts with `test_` is a test; it fails when it records a failure
## through check()/eq()/fail(). A test may be a coroutine (await tree.process_frame).
## A small in-repo runner instead of GUT/gdUnit4: see docs/reference/tests.md for why.

var failures: Array[String] = []
var args: PackedStringArray = []
var tree: SceneTree
## Callables set by the runner: the number of engine/script errors so far and the last one, so a
## test that loops over cases (the fuzzer) can pin an error on the case that raised it.
var error_count: Callable = func() -> int: return 0
var last_error: Callable = func() -> String: return ""


func check(cond: bool, msg: String) -> bool:
	if not cond:
		failures.append(msg)
	return cond


func eq(got, want, msg: String) -> bool:
	if typeof(got) != typeof(want) or got != want:
		failures.append("%s: got %s, want %s" % [msg, str(got), str(want)])
		return false
	return true


func fail(msg: String) -> void:
	failures.append(msg)


func has_flag(flag: String) -> bool:
	return ("--" + flag) in args


## The value of --name=value, or `default`.
func arg_value(arg_name: String, default: String) -> String:
	for a in args:
		if a.begins_with("--" + arg_name + "="):
			return a.substr(arg_name.length() + 3)
	return default
