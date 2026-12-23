extends TestCase
## v0.15l (Mark's answer on preview polish-3, 21 Dec 2026: "de SFX zijn echt major irritant. Ik wil
## geen pling alsof het een flipperkast is. Het slaat nergens op. Lore-wise is het echt gewoon
## bizar."): every gameplay sound is office foley (thuds, slaps, clicks, knocks, creaks, whirrs),
## low to mid, short, dry and not tonal. tools/sfx/render.py --check (CI) measures every file
## (tonality(): flatness, a ring, a ping; the high band) and tests its own check on a bell, a beep
## and a ping. Here: the files in the game are that render, and the generator keeps its check.

const SFX := "res://themes/b_helpdesk/audio/sfx/"


func test_every_sound_is_the_office_render() -> void:
	var prov = JSON.parse_string(FileAccess.get_file_as_string(SFX + "provenance.json"))
	check(prov is Dictionary, "provenance.json reads")
	if not prov is Dictionary:
		return
	eq(str(prov.get("version", "")), "v0.15l", "the sound effects are the v0.15l render")
	var files: Dictionary = prov.get("files", {})
	check(files.size() >= 230, "every sound is in it (%d)" % files.size())
	var stale := []
	for name in files:
		if FileAccess.get_sha256(SFX + str(name)) != str(files[name].get("sha256", "")):
			stale.append(name)
	eq(stale.size(), 0, "every file is the rendered one (stale: %s)" % str(stale.slice(0, 5)))


func test_the_generator_has_no_bells_and_checks_for_them() -> void:
	var src := FileAccess.get_file_as_string("res://tools/sfx/render.py")
	check(not src.is_empty(), "the sound generator is in the repository")
	check(src.contains("def tonality(") and src.contains("def selftest("), "the tonal check and its self-test")
	for gone in ["def bell(", "def t_bell(", "def t_ping(", "def t_gong(", "def t_jingle(", "def t_coins("]:
		check(not src.contains(gone), "no %s any more" % gone)
	var listing := FileAccess.get_file_as_string("res://docs/reference/sfx-list.md")
	check(listing.contains("| Old character") and listing.count("\n| ") >= 233, "the old-vs-new list has every sound")
