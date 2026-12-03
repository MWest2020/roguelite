extends SceneTree
## Item schema validator for designers (spec §6.5: "Lever een item-editor of schema-validator
## mee, zodat er zonder programmeur items bij kunnen").
##   godot --headless --path . --script res://tools/validate_items.gd -- b_helpdesk
## Checks every items/*.json of the theme against the schema (docs/reference/item-schema.md),
## the theme's string table and its sprites. Prints one line per problem; exits 1 on any.


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var themes: Array[String] = []
	themes.assign(args if not args.is_empty() else DirAccess.get_directories_at("res://themes"))
	var problems := 0
	for theme_id in themes:
		if not FileAccess.file_exists("res://themes/%s/theme.json" % theme_id):
			printerr("%s: no such theme" % theme_id)
			problems += 1
			continue
		var pack := ThemePack.open(theme_id)
		if pack.item_dicts.is_empty() and pack.errors.is_empty():
			print("%s: no items" % theme_id)
			continue
		for e in pack.errors:
			printerr("%s: %s" % [theme_id, e])
		problems += pack.errors.size()
		print("%s: %d item files, %d valid, %d problem(s)" % [theme_id, pack.item_dicts.size(), pack.items.size(), pack.errors.size()])
	quit(1 if problems > 0 else 0)
