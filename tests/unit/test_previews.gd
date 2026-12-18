extends TestCase
## The preview mechanism (docs/how-to/polish-previews.md, Mark's mail of 18 Dec 2026: "start
## sending very exact previews for me to judge"): --audio lets the bot's run play the music and
## sound effects for a clip (tools/preview/capture.sh); the preview deploy goes to its own Pages
## branch, never the main site (tools/export/deploy-web.sh --preview=<topic>).

const GAME := preload("res://game/main.gd")


func test_audio_flag_is_parsed_and_only_with_it() -> void:
	var c: Dictionary = GAME._parse_args(PackedStringArray(["--bot", "--audio", "--seed=KANTRFGH"]))
	check(c.get("bot", false), "--bot")
	check(c.get("audio", false), "--audio turns the music and sound on for the bot's run")
	var plain: Dictionary = GAME._parse_args(PackedStringArray(["--bot"]))
	check(not plain.get("audio", false), "a bot run without --audio stays silent")


func test_a_preview_never_deploys_to_the_main_site() -> void:
	var src := FileAccess.get_file_as_string("res://tools/export/deploy-web.sh")
	check(src.contains("pages_branch=preview-$topic"), "a preview goes to the Pages branch preview-<topic>")
	check(src.contains("preview/$topic"), "only an export run of the branch preview/<topic>")
	check(src.contains("--branch \"$pages_branch\""), "the deploy uses that branch")


func test_capture_script_and_how_to_exist() -> void:
	var cap := FileAccess.get_file_as_string("res://tools/preview/capture.sh")
	check(cap.contains("--write-movie") and cap.contains("--audio"), "the capture records frames and sound")
	check(cap.contains("MemoryMax=2G"), "memory-capped like every Godot run on the host")
	var doc := FileAccess.get_file_as_string("res://docs/how-to/polish-previews.md")
	check(doc.contains("Answer"), "the how-to has the answer format for Mark")
