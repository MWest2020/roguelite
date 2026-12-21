extends TestCase
## v0.15c (Mark's mail of 18 Dec 2026: "The clicking on enemies shooting must drop. It's
## annoying."): the aimed shot's tell (<id>-tell-shot.ogg) ended in two dry cocking clicks for
## every type that shoots. The clicks are gone; tools/sfx/render.py --check (a CI step) measures
## that no shot tell adds a click over its type's own voice. Here: the files in the theme are the
## v0.15c render the check passed (version and hash from provenance.json), so a stale file with
## the old clicks cannot slip in beside it.

const PACK := "res://themes/b_helpdesk/"


func _provenance() -> Dictionary:
	var f := FileAccess.open(PACK + "audio/sfx/provenance.json", FileAccess.READ)
	if f == null:
		return {}
	var d = JSON.parse_string(f.get_as_text())
	return d if d is Dictionary else {}


func test_shot_tells_are_the_render_without_clicks() -> void:
	var prov := _provenance()
	check(not prov.is_empty(), "the sound effects have their provenance")
	# v0.15h re-rendered every file (softer frequent sounds); the shot tells still have no clicks,
	# which tools/sfx/render.py --check guards in CI.
	check(str(prov.get("version", "")) in ["v0.15c", "v0.15h", "v0.15l"], "the sound effects are a render without shot clicks (%s)" % prov.get("version", ""))
	var files: Dictionary = prov.get("files", {})
	var shots := 0
	for name in files:
		if not str(name).ends_with("-tell-shot.ogg"):
			continue
		shots += 1
		var path := PACK + "audio/sfx/" + str(name)
		var want := str(files[name].get("sha256", ""))
		check(FileAccess.file_exists(path) and not want.is_empty(), "%s exists and has its hash" % name)
		eq(FileAccess.get_sha256(path), want, "%s is the rendered file" % name)
		check(str(files[name].get("style", "")).ends_with("shot shape on top"), "%s is a move tell" % name)
	check(shots >= 20, "every type that aims a shot has its shot tell (%d)" % shots)


func test_the_generator_has_no_cocking_clicks() -> void:
	var src := FileAccess.get_file_as_string("res://tools/sfx/render.py")
	check(not src.is_empty(), "the sound generator is in the repository")
	check(src.contains("def hf_level_db("), "the generator measures the high band (the click check)")
	check(not src.contains("(d0 + 0.01, click, 1.0), (d0 + 0.07, click, 1.2)"), "the two cocking clicks are gone")
