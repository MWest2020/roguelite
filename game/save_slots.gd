class_name SaveSlots
extends RefCounted
## v0.12 (Mark, 15 Dec 2026: "Select 1/3 save games"): three save slots on the device. A slot is
## its own progress file (Progress: counters, earned achievements, meta), `<root>slot<k>.cfg`
## (k = 1..3; root "user://", the browser's storage on the Web). The settings (controls,
## language, volume) stay global in settings.cfg. Nothing here touches the simulation.
##
## Migration: before v0.12 there was one progress file, user://progress.cfg. The first time the
## slots are read it is copied into slot 1 (the old file stays where it is, as a backup) and the
## settings remember that, so deleting slot 1 later never brings the old progress back.

const COUNT := 3
const ROOT := "user://"
const LEGACY := "progress.cfg"


static func path(k: int, root := ROOT) -> String:
	return "%sslot%d.cfg" % [root, k + 1]


static func exists(k: int, root := ROOT) -> bool:
	return FileAccess.file_exists(path(k, root))


## Copies the pre-v0.12 progress file into slot 1 once. `settings` is the global settings file
## (where the "done" mark is kept); "" keeps no mark (tests). The mark is set only when there is
## nothing left to do: the copy worked, there is no old file, or slot 1 is already in use. A copy
## that failed (the old file could not be read, slot 1 could not be written) is tried again on
## the next start. Returns true when it copied.
static func migrate(root := ROOT, settings := "") -> bool:
	var cfg := ConfigFile.new()
	var has_settings := not settings.is_empty() and cfg.load(settings) == OK
	if has_settings and bool(cfg.get_value("slots", "migrated", false)):
		return false
	var copied := false
	var done := true
	var old := root + LEGACY
	if FileAccess.file_exists(old) and not exists(0, root):
		done = false
		var src := FileAccess.open(old, FileAccess.READ)
		if src != null:
			var bytes := src.get_buffer(src.get_length())
			var err := src.get_error()
			src.close()
			if err == OK or err == ERR_FILE_EOF:
				var f := FileAccess.open(path(0, root), FileAccess.WRITE)
				if f != null:
					f.store_buffer(bytes)
					var werr := f.get_error()
					f.close()
					if werr == OK:
						copied = true
						done = true
					else:
						# A half-written slot 1 must not block the next try.
						DirAccess.remove_absolute(ProjectSettings.globalize_path(path(0, root)))
	if done and not settings.is_empty():
		cfg.set_value("slots", "migrated", true)
		cfg.save(settings)
	return copied


## Deletes slot k's file (the confirmation is the menu's job). True when it is gone.
static func delete(k: int, root := ROOT) -> bool:
	if not exists(k, root):
		return true
	return DirAccess.remove_absolute(ProjectSettings.globalize_path(path(k, root))) == OK


## What the slot screen shows: {empty, runs, best_floor, earned, total, last_played, character}.
## `defs` are the theme's achievements (earned ones the theme no longer has do not count).
static func summary(k: int, defs: Array, root := ROOT) -> Dictionary:
	if not exists(k, root):
		return {"empty": true}
	var p := Progress.open(defs, path(k, root))
	return summary_of(p)


static func summary_of(p: Progress) -> Dictionary:
	return {"empty": false, "runs": p.get_count("runs_started"), "best_floor": p.get_count("floor_best"),
		"earned": p.earned.size(), "total": p.achievements.size(), "last_played": str(p.meta.get("last_played", "")),
		"character": int(str(p.meta.get("character", "0"))), "challenges": challenges_done(p)}


## The ids of the challenges this progress has finished (counter challenge_<id>).
static func challenges_done(p: Progress) -> Array:
	var out := []
	for c in p.counters:
		if str(c).begins_with("challenge_") and int(p.counters[c]) > 0:
			out.append(str(c).substr(10))
	out.sort()
	return out


## Today as YYYY-MM-DD (local), for `last_played`.
static func today() -> String:
	var d := Time.get_date_dict_from_system()
	return "%04d-%02d-%02d" % [d["year"], d["month"], d["day"]]
