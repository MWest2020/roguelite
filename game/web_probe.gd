class_name WebProbe
extends Node
## A preview build on the Web tells its page how it runs (`window.gameFps`, `window.gameTicks`),
## in either look, so a browser probe can compare builds like for like
## (docs/plans/art-overhaul.md, "The preview and its frame rate"). Twice a second; nothing is
## sent anywhere.

var _web: JavaScriptObject
var _t := 0.0


## Adds the probe to `host` (the game scene) on the Web; nothing elsewhere.
static func attach(host: Node) -> void:
	if not OS.has_feature("web"):
		return
	var p := WebProbe.new()
	p.name = "WebProbe"
	p.process_mode = Node.PROCESS_MODE_ALWAYS
	host.add_child(p)


func _ready() -> void:
	_web = JavaScriptBridge.get_interface("window")


func _process(delta: float) -> void:
	if _web == null:
		return
	_t += delta
	if _t >= 0.5:
		_t = 0.0
		_web.gameFps = int(Engine.get_frames_per_second())
		var ticks = get_parent().get("ticks")
		_web.gameTicks = int(ticks) if ticks != null else 0
