extends Control
## The HUD band in the look of the approved style frame A (style guide §6): uptime segments,
## firewall shields, room and freed colleagues, the carried items (v0.17 the seed always, bottom right), and the
## cloud invoice as a paper slip with a torn edge, top right. Every string comes from the string
## tables through tr(); the pixel fonts (VT323 and Silkscreen, both OFL, theme.json "ui") are
## drawn without anti-aliasing on the game grid.

const BAND := 18
## Sizes at which the two faces land on whole game pixels: VT323 (the UI face, monospaced, so
## it is the tabular face too) at 16 and 20, Silkscreen (small capitals) at 8.
const FONT_SIZE := 20
const SMALL_SIZE := 8
## v0.13 the floor banner: wrap width (game pixels), line height and at most this many lines.
const BANNER_WRAP := 300.0
const BANNER_LINE := 10.0
const BANNER_MAX_LINES := 4
## v0.14 (Mark, 17 Dec 2026: "The red/white banner on entering a room is horrible: blocks view,
## sticks too long, no value. No room banners."): the floor banner and the title cards (a boss,
## a champion group, a room event) are one small ticker under the HUD band: a title and at most
## TICKER_LINES short lines, gone after a moment. Seconds on screen:
const TICKER_FLOOR := 2.6
const TICKER_CARD := 1.8
const TICKER_LINES := 2
const TICKER_TOAST := 2.2
## v0.15d (preview jokes-1, J4): a ticker line runs no wider than the room left of the petty-cash
## slip (SLIP_X), so the ticker never slides under it; the ticker stands centred when it fits and
## moves left when it does not.
const SLIP_X := 361.0
const TICKER_WRAP := 340.0
const TICKER_FADE := 0.35
## VT323 one step down: the invoice amount, so the slip fits the band.
const SMALL_FONT_UI := 16

var sim: CoreSim
var pal := {}
var pack: ThemePack
var show_debug := false
var tick_ms := 0.0
var _font: FontFile
var _small: FontFile
var _room_text := ""
## v0.2 floors: the object layer (prompts near a terminal, a chest or a pedestal), the theme's
## enemy types (bark keys, boss bar), and the text boxes.
var objects: Node2D
## v0.14 set by the game: a water cooler is in reach (the prompt).
var cooler_near := false
var _lore_text := ""
var _lore_time := 0.0
var _say_title := ""
var _say_line := ""
var _say_time := 0.0
## Phase 2: the room a two-line box was said in; it ends when the hero walks into a fight elsewhere
## (the canteen host's line stood over the next room's fight).
var _say_room := -1
var _intro_name := ""
var _intro_line := ""
var _intro_time := 0.0
## v0.3: the floor banner (department and the boss hint), a note being read, the level-up
## banner and the ending lines after the final boss.
var _banner_title := ""
var _banner_line := ""
var _banner_lines := PackedStringArray()
var _ending_lines: Array = []
var _banner_time := 0.0
var _note_title := ""
var _note_text := ""
var _note_time := 0.0
var _level_title := ""
var _level_line := ""
var _level_time := 0.0
var _ending: Array = []
var _ending_bill := ""
var _ending_time := 0.0
const ENDING_LINE := 3.0
## The pause menu (v0.3 start): -1 closed, 0 character sheet, 1 bestiary, 2 achievements.
var menu_page := -1
var menu_pick := 0
var menu_quip := 0
var progress: Progress
## v0.8 achievements page: the category shown (index into the theme's categories) and the
## selected line in it; the music line of the options (volume 0-10, muted).
var ach_cat := 0
var ach_pick := 0
var music_volume := 4
var music_muted := false
## v0.11 the sound effects' line of the options (volume 0-10, muted).
var sfx_volume := 5
var sfx_muted := false
## v0.12 accessibility: the drawn attack hints (off by default; game/fx_view.gd `hints`).
var hints := false
## v0.8 signature taunt: [enemy type, text, seconds left] over the first live enemy of that type.
var _taunts: Array = []
## v0.3: bubbles at a spot, not over an enemy (a suspicious monitor's excuse): [screen position,
## text, seconds left].
var _free_bubbles: Array = []
## Speech bubbles over enemies: [enemy id, text, seconds left].
var _barks: Array = []
## Per bark prefix, the line said last: never the same line twice in a row.
var _bark_last := {}
var _bark_wait := 2.0
const BARK_TIME := 2.8
## v0.14 the share of an ordinary colleague's moves that come with a line (a boss: every move).
const ATTACK_BARK_CHANCE := 0.35
## v0.14 at least this many seconds between two attack lines (a boss moves every second or two).
const ATTACK_BARK_GAP := 2.4
var _attack_bark_wait := 0.0
## v0.15j (Mark, 19 Dec 2026: "Ik denk heel af en toe gewoon 1-2 woorden per enemy type"): now and
## then a colleague says one or two words of its type (text.json WORD_<ID>_n), in a small bubble:
## rare (WORD_GAP seconds apart, drawn from the visual stream), short-lived (WORD_TIME), and never
## while another bubble is up; an attack line that comes in takes its place.
const WORD_GAP := Vector2(18.0, 32.0)
const WORD_TIME := 1.6
## --barks-often (preview clips only, game/main.gd): the gap drops to this, so a 40 s clip shows a few.
const WORD_GAP_OFTEN := Vector2(4.0, 6.0)
var words_often := false
var _word_wait := 10.0
## v0.4 rivals (Mark's playtest of 5 Dec 2026: "role types die elkaar niet mogen en comments over
## elkaar maken"): two roles that cannot stand each other (enemies.json `rivals`) and stand within
## RIVAL_REACH units bicker: one says RIVAL_<A>_VS_<B>_k, the other answers RIVAL_<A>_VS_<B>_Rk a
## moment later. Also right after they shove each other (CoreSim infighting). The reply waiting:
## [enemy id, key, seconds].
const RIVAL_REACH := 150.0
const RIVAL_CHANCE := 0.5
const REPLY_DELAY := 1.6
var _reply: Array = []
var _items_text := ""
var _seed_text := ""
## v0.17 replayable seeds (Mark, 28 Dec 2026: "Also need replayable seeds"): the run's seed is
## always on screen, small, bottom right before the version (seed_line()); the end-of-shift card
## carries it with how to replay it, and so does the moment the player goes down (down_seed(),
## at most DOWN_SEED_TIME s; it goes when the next run starts: reset_run()).
## `preview_floor` (set by the game; 0 for none): this run started on that floor through the Web
## address or a preview branch's preview.cfg and keeps no progress; a line over the seed says so.
var preview_floor := 0
## Set by the game: a preview session (nothing is saved, whatever floor this run started on, e.g.
## a challenge in it); the address's ?seed= was no seed and is ignored; a new run plays this seed
## again (a chosen seed, the address's, a challenge's own), so "go home" says so.
var not_saved := false
## v0.17 set by the game: the preview playtest kit this run plays with ("" for none), whether its
## god mode is on, and a preview build's id (StartParams.preview_build); the corner says so.
var kit_name := ""
var kit_god := false
var preview_build := ""
## The look the game is drawn in ("" its own, "a" style A; main.gd look_id).
var look := ""
var seed_ignored := false
var seed_kept := false
## Set by the game: this run is a seeded run (it draws from every item). Only then is "Replay
## it" true: a normal run drew from what the file unlocked, and the same code as a seeded run
## offers every item, so after a normal run the line says that instead (replay_line()).
var seeded := false
var _down_seed := ""
var _down_seed_time := 0.0
const DOWN_SEED_TIME := 5.0
## v0.5: money in and out, floating up from where it happened ([text, screen pos, seconds left]).
var _pops: Array = []
const POP_TIME := 1.1
var _toast_text := ""
var _toast_time := 0.0
var _toast_pending := ""
var _hint_time := 6.0
## True until the player starts the run: the controls hint stays up with the start prompt.
var waiting := false
## v0.12: the first screen shows the character pick only when no menu chose one; the pause
## menu's achievements page alone (from the main menu); the options' "back to the main menu" line.
var pick_on_intro := true
var ach_only := false
var title_line := false
## v0.12 the options row the gamepad has in focus (OPTION_Y index), -1 without a pad.
var option_focus := -1
## v0.9 (#51): the chosen character (main.gd) and where each name stands on the first screen.
var character := 0
var _char_rects: Array[Rect2] = []
## v0.9 (#40) the end-of-run choice card; (#69) HR's two-beat card and its clock.
var _shift_over := false
var _hr_setup := ""
var _hr_punch := ""
var _hr_time := 0.0
const HR_CARD_TIME := 6.0
const HR_PUNCH_AT := 1.6
## The control preset (main.gd SCHEMES): picks the hint line and the marked menu line.
var scheme := "mouse"
## The options menu (main.gd) is open: drawn over the room, the game waits.
var options_open := false
## v0.17 the pause menu is open: the banners, notes, tickers and barks wait with the room.
var paused := false
## Phase 1d: the title of the ticker (a floor banner, an introduction, a toast) the last draw put
## on screen, "" none (the tests read it).
var ticker_drawn := ""
## Phase 3: the ticker was kept off the fight in the last frame (its clock stands still), seconds
## it has stood still so far, and where it was drawn last (bubbles keep clear of it).
var _a_ticker_hidden := false
var _a_ticker_hold := 0.0
const A_TICKER_HOLD := 3.0
var _a_ticker_box := Rect2()
var _a_ticker_last := Rect2()
var _a_ticker_key := ""
var _a_bubbles_last: Array[Rect2] = []
## Phase 3: the bubbles drawn so far in this frame (the next one keeps clear of them: two barks
## lay over each other, f4 gate 3).
var _a_bubbles_drawn: Array[Rect2] = []
## Phase 3: layout units a speaker may move before its bubble follows it (a bubble that slid two
## or three pixels a frame with a marching group, f4 gate 3).
const A_BUBBLE_PIN := 20.0
## Floor 5 gate 1: layout units from the room's top to the back wall's foot (fx_view.A_WALL_FACE).
const A_WALL_FOOT := 18.0
## The touch controls are on (main.gd): the first screen and the options menu show touch help.
var touch_on := false
## Baselines of the menu's lines: the presets in SCHEMES order, then the languages in main.gd's
## LOCALES order (option_at hit-tests them).
## v0.11: a sixth line, the sound effects (the panel grew to fit it).
const OPTION_Y: Array[float] = [66.0, 83.0, 113.0, 130.0, 160.0, 194.0, 211.0, 227.0]
const OPTION_KEYS := {"mouse": "UI_SCHEME_MOUSE", "classic": "UI_SCHEME_CLASSIC"}
const LOCALE_KEYS := {"nl": "UI_LANG_NL", "en": "UI_LANG_EN"}
const OPTIONS_PANEL := Rect2(40, 20, 400, 246)
## The first screen's explainer panel (v0.2.1, Mark: "maybe a short explainer of lore and
## controls"): the theme's INTRO_LORE_ lines and the controls of this device.
const INTRO_WIDTH := 432.0
const INTRO_ROWS := {"mouse": "UI_INTRO_MOUSE_", "classic": "UI_INTRO_CLASSIC_", "touch": "UI_INTRO_TOUCH_"}
const HINT_KEYS := {"mouse": "UI_HINT_MOUSE", "classic": "UI_HINT_CLASSIC", "touch": "UI_HINT_TOUCH"}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(GameView.SIZE)
	var ui: Dictionary = pack.meta.get("ui", {}) if pack != null else {}
	_font = _pixel_font(ui.get("font", ""))
	_small = _pixel_font(ui.get("smallFont", ""))
	if _small != null:
		GameView.caps_face = _small


## A theme font set up for the pixel grid: no anti-aliasing, no hinting, whole-pixel positions.
func _pixel_font(rel: String) -> FontFile:
	if rel.is_empty() or pack == null:
		return null
	var f: FontFile = pack.dir_resource(rel)
	if f == null:
		return null
	f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	f.hinting = TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	# Art pass (lore-q3 section 25): no ligatures. VT323 sets "fl" and "fi" as one narrow glyph
	# each, which read as an n at this size ("floor by floor" as "noor by noor").
	var ts := TextServerManager.get_primary_interface()
	f.opentype_feature_overrides = {ts.name_to_tag("liga"): 0, ts.name_to_tag("dlig"): 0, ts.name_to_tag("clig"): 0}
	f.generate_mipmaps = false
	return f


## Screenshots show the game, not the controls hint.
func hide_hint() -> void:
	_hint_time = 0.0


func show_hint() -> void:
	_hint_time = 6.0


## The options menu's panel on the game grid (a click outside it closes the menu).
func options_panel() -> Rect2:
	return OPTIONS_PANEL_A if GameView.style_a else OPTIONS_PANEL


## The index (in OPTION_Y order) of the menu line under `p` (game pixels), or -1.
func option_at(p: Vector2) -> int:
	if GameView.style_a:
		var rows := _options_rows_a()
		for k in rows.size() if title_line else rows.size() - 1:
			if (rows[k]["rect"] as Rect2).has_point(p):
				return k
		return -1
	for k in OPTION_Y.size() if title_line else OPTION_Y.size() - 1:
		if p.y > OPTION_Y[k] - 13.0 and p.y <= OPTION_Y[k] + 4.0 and absf(p.x - GameView.SIZE.x / 2.0) < 200.0:
			return k
	return -1


## The x a volume line is split round (left of it quieter, right of it louder): the screen's
## middle in the game's own look, the middle of the line's own rect in style A (two columns).
func option_mid_x(k: int) -> float:
	if GameView.style_a:
		var rows := _options_rows_a()
		if k >= 0 and k < rows.size():
			return (rows[k]["rect"] as Rect2).get_center().x
	return GameView.SIZE.x / 2.0


func free_bubble(tip: Vector2, text: String, own := false) -> void:
	_drop_words()
	# Style A, phase 1c round 2: a line the hero says himself (`own`, said by its callers) stays
	# over his head while he walks: left where it began, he walked up into it.
	_free_bubbles.append([tip, text, BARK_TIME, own and GameView.style_a])


## v0.15j: a colleague's short word makes way for any other bubble that comes in.
func _drop_words() -> void:
	_barks = _barks.filter(func(b): return not str(b[1]).begins_with("WORD_"))


func money_pop(amount: int, at: Vector2) -> void:
	_pops.append([("+" if amount > 0 else "-") + tr("UI_BUDGET_AMOUNT") % str(absi(amount)), GameView.to_view(at) + Vector2(0, -26) * GameView.vk(), POP_TIME, amount > 0])


func toast(text: String, force := false, after_fight := false) -> void:
	# Azathoth round 3 (review): `after_fight` toasts (the certificates) wait until a boss fight is
	# over, in their own slot, so nothing else (a death line, the boss-down hint) is held or lost.
	if after_fight and _boss_up():
		_toast_later = text
		return
	# v0.13 (Mark: "unreadable due to overlap"): never on top of the floor banner or a title card;
	# it waits for them (the latest one waiting wins).
	if _banner_time > 0.0 or _intro_time > 0.0:
		_toast_pending = text
		return
	_toast_text = text
	_toast_time = TICKER_TOAST
	_a_ticker_key = ""


## v0.13: true while a banner, a title card, a toast, a note or a box is on screen (the intercom
## waits for a quiet moment instead of talking over them).
func busy() -> bool:
	return _banner_time > 0.0 or _intro_time > 0.0 or _toast_time > 0.0 or _note_time > 0.0 \
		or _say_time > 0.0 or _lore_time > 0.0 or _level_time > 0.0


func reset_run() -> void:
	# (v0.17: the down plate belongs to the run that ended; it never sits over the next one.)
	_down_seed_time = 0.0
	# (phase 3: what the style A ticker and bubbles kept of the last run)
	_a_ticker_hold = 0.0
	_a_ticker_key = ""
	_a_ticker_hidden = false
	_a_ticker_box = Rect2()
	_a_ticker_last = Rect2()
	_a_bubbles_drawn.clear()
	_a_bubbles_last.clear()
	_toast_pending = ""
	_toast_later = ""
	_taunts.clear()
	_pops.clear()
	_banner_time = 0.0
	_note_time = 0.0
	_level_time = 0.0
	_ending_time = 0.0
	_lore_time = 0.0
	_say_time = 0.0
	_intro_time = 0.0
	_hr_time = 0.0
	_attack_bark_wait = 0.0
	_barks.clear()
	_free_bubbles.clear()
	_reply = []
	_bark_wait = 2.0
	_word_wait = 10.0


## Drops the texts that were translated when they appeared (after a language switch).
func clear_texts() -> void:
	_toast_pending = ""
	_taunts.clear()
	_ending_time = 0.0
	_banner_time = 0.0
	_note_time = 0.0
	_level_time = 0.0
	_toast_time = 0.0
	_say_time = 0.0
	_lore_time = 0.0
	_intro_time = 0.0


## A two-line box (a chest's content and its joke).
func say(title: String, line: String) -> void:
	_say_hold = 0.0
	_say_title = title
	_say_line = line
	_say_room = sim.room_id if sim != null else -1
	# v0.17 round 4: shorter while colleagues are in the room (it sits in the field).
	_say_time = 2.5 if sim != null and sim.enemies.alive_count() > 0 else 4.5


## The current two-line box ([title, line], empty when none), so a restart can keep it.
func say_texts() -> Array:
	return [_say_title, _say_line] if _say_time > 0.0 else ["", ""]


## v0.3: the floor banner, shown for a few seconds when a floor starts.
func banner(title: String, line: String, quirk := "") -> void:
	_banner_title = title
	_banner_line = line
	_banner_lines = _wrap_words(_small, SMALL_SIZE, line, BANNER_WRAP)
	# v0.5: the floor's quirk as one more line under the boss hint.
	if not quirk.is_empty():
		_banner_lines.append_array(_wrap_words(_small, SMALL_SIZE, quirk, BANNER_WRAP))
	# v0.13 (Mark, 16 Dec 2026: "Floor messages sometimes too long / unreadable due to
	# overlap"): narrower lines, at most four of them, and a little longer on screen per line.
	if _banner_lines.size() > BANNER_MAX_LINES:
		_banner_lines = _banner_lines.slice(0, BANNER_MAX_LINES)
	# v0.14: the ticker shows the hint only (TICKER_LINES), briefly.
	_banner_lines = _wrap_words(_small, SMALL_SIZE, line if not line.is_empty() else quirk, TICKER_WRAP)
	if _banner_lines.size() > TICKER_LINES:
		_banner_lines = _banner_lines.slice(0, TICKER_LINES)
	_banner_time = TICKER_FLOOR
	_toast_time = 0.0
	_a_ticker_key = ""


## v0.3: a whiteboard, the fridge note or a sticky note, read with the action button.
func show_note(title: String, text: String) -> void:
	_note_title = title
	_note_text = text
	_note_time = 7.0
	_lore_time = 0.0


func level_up(title: String, line: String) -> void:
	_level_title = title
	_level_line = line
	_level_time = 2.6


## v0.3: the ending after the final boss, one line after another, then the bill.
## Lore phase 4: the Hold Queue's sign ("You are number N", queue_n; -1: no sign) and the finale's
## power-off (power_state 1: black and silent; 2: the "On?" prompt, power_t s into it).
var queue_n := -1
## Azathoth round 3: a toast held until the boss fight is over (toast's `after_fight`).
var _toast_later := ""
## Lore phase 4 improvement round: the ending's cinematic (no HUD, only the lines).
var cinematic := false
var power_state := 0
var power_t := 0.0
## The sign's plate (props/queue-sign.png) and the rectangle of its blank panel.
var queue_sign_tex: Texture2D = null
var now_serving_tex: Texture2D = null
## Your ticket on the now-serving board (the number served is this less the queue number).
const QUEUE_TICKET := 99
## The board's two blank panels (props/now-serving.png).
const SERVING_TOP := Rect2(4, 6, 96, 10)
const SERVING_BOTTOM := Rect2(4, 19, 96, 10)
const QUEUE_SIGN_AT := Vector2(52, 24)


## Lore phase 4: an ending is still rolling.
func ending_on() -> bool:
	return _ending_time > 0.0


func ending(lines: Array, bill: String) -> void:
	_ending = lines
	_ending_bill = bill
	_ending_lines = []
	for text in lines + [bill]:
		_ending_lines.append(_wrap_words(_font, FONT_SIZE, text, 420.0))
	_ending_time = ENDING_LINE * (lines.size() + 1)


func show_lore(text: String) -> void:
	_lore_text = text
	_lore_time = 12.0


func hide_lore() -> void:
	_taunts.clear()
	_lore_time = 0.0
	_free_bubbles.clear()
	_note_time = 0.0


## v0.8: a boss's signature line in a bubble over it, as the fight starts.
func taunt(type: int, text: String) -> void:
	_drop_words()
	_taunts.append([type, text, 4.5])


## v0.9 (#69): a two-beat HR joke as a memo card: the setup at once, the punch a beat later.
func hr_card(setup: String, punch: String) -> void:
	_hr_setup = setup
	_hr_punch = punch
	_hr_time = HR_CARD_TIME
	queue_redraw()


## The seed as the HUD shows it ("SEED ABCD2345"), "" without a run.
func seed_line() -> String:
	return tr("UI_SEED") % sim.rng.code if sim != null and sim.rng != null else ""


## The bottom right corner's lines, bottom line first: the seed and the version; over them, on a
## preview start, that this run began on a later floor and is not saved.
func corner_lines() -> Array:
	var version := tr("UI_VERSION") % str(ProjectSettings.get_setting("application/config/version", "?"))
	var out := [tr("UI_SEED_VERSION") % [seed_line(), version] if not seed_line().is_empty() else version]
	# (Not on the run's first screen: its card covers all but the line's last letters.)
	if waiting:
		return out
	if preview_floor > 1:
		out.append(tr("UI_PREVIEW_START") % preview_floor)
	elif not_saved:
		out.append(tr("UI_PREVIEW_NOT_SAVED"))
	if not kit_name.is_empty():
		out.append(tr("UI_KIT_LINE") % [kit_name.to_upper(), tr("UI_KIT_GOD_STATE_ON" if kit_god else "UI_KIT_GOD_STATE_OFF")])
	if look == "a" and not preview_build.is_empty():
		# A style A preview names its look and its build in the corner, on every floor.
		out.append(tr("UI_LOOK_A_BUILD") % preview_build)
	elif not preview_build.is_empty() and (preview_floor > 1 or not_saved):
		out.append(tr("UI_PREVIEW_BUILD") % preview_build)
	if seed_ignored:
		out.append(tr("UI_SEED_IGNORED"))
	return out


## Style A, phase 1c round 2 (the gate: "the seed label covers the play field": the hero and
## colleagues stood behind it in a fight): in play the corner's lines are not drawn. They show
## where the room is not played: under the pause menu, the settings, the sheet's pages, the first
## screen and the end-of-shift card (and the down card and the end-of-shift card name the seed
## themselves). The corner's other lines (a preview's start and build, "not saved", an ignored
## seed) stay in play. `corner_in_play` puts them back in play (for a still that has to name its seed
## and build: main.gd may set it from a flag).
var corner_in_play := false
func _a_corner_on() -> bool:
	return corner_in_play or waiting or options_open or menu_page >= 0 or paused or _shift_over


## How to play this run's seed again, as the end-of-shift card and the down plate say it.
func replay_line() -> String:
	return tr("UI_SEED_REPLAY" if seeded else "UI_SEED_REPLAY_ALL")


## The player went down on seed `code`: the seed and how to replay it, for DOWN_SEED_TIME s.
func down_seed(code: String) -> void:
	_down_seed = code
	_down_seed_time = DOWN_SEED_TIME
	queue_redraw()


## The lines of down_seed() while they show ([] when not).
func down_seed_lines() -> Array:
	if _down_seed_time <= 0.0 or _down_seed.is_empty():
		return []
	return [tr("UI_SEED") % _down_seed, replay_line()]


## v0.9 (#40): the end-of-run card (Overwerk or home) on or off.
func shift_over(on: bool) -> void:
	_shift_over = on
	queue_redraw()


func _hr_card() -> void:
	var w := 300.0
	# Under the toast line, clear of the player's door at the bottom (the floor banner only shows
	# in a floor's start room, where no HR card comes).
	var setup := _wrap_words(_small, SMALL_SIZE, _hr_setup, w - 42.0)
	var punch := _wrap_words(_small, SMALL_SIZE, _hr_punch, w - 42.0)
	# The card is as tall as both beats (agy's review: a wrapped punch overflowed a fixed card).
	var box := Rect2(floorf((GameView.SIZE.x - w) / 2.0), 84.0, w, 16.0 + (setup.size() + punch.size()) * 9.0 + 3.0)
	if GameView.style_a:
		box = AUi.sheet(self, box)
	else:
		draw_rect(box.grow(1.0), _c("ink"))
		draw_rect(box, _c("paper"))
	AUi.fill(self, Rect2(box.position.x, box.position.y, 26.0, box.size.y), _c("alert"))
	_say(_small, SMALL_SIZE, "HR", Vector2(box.position.x + 6.0, box.position.y + 20.0), _c("paper"))
	var x := box.position.x + 34.0
	var y := box.position.y + 12.0
	for l in setup:
		_say(_small, SMALL_SIZE, l, Vector2(x, y), _c("ink"))
		y += 9.0
	if HR_CARD_TIME - _hr_time >= HR_PUNCH_AT:
		for l in punch:
			_say(_small, SMALL_SIZE, l, Vector2(x, y + 3.0), Color("#9E2A36") if GameView.style_a else _c("alert"))
			y += 9.0


func _shift_card() -> void:
	var w := 300.0
	# v0.17: two more lines, the run's seed and how to replay it.
	var box := Rect2(floorf((GameView.SIZE.x - w) / 2.0), floorf(GameView.SIZE.y / 2.0 - 50.0), w, 102.0)
	AUi.veil(self, Rect2(0, 0 if GameView.style_a else BAND, GameView.SIZE.x, GameView.SIZE.y - (0 if GameView.style_a else BAND)), Color(_c("ink"), 0.55))
	if GameView.style_a:
		AUi.bezel(self, box, _c("night"), _c("slate"))
	else:
		_plate(box, _c("night"), _c("slate"))
	_say_centred(_font, FONT_SIZE, tr("UI_SHIFT_OVER"), box.position.y + 20.0, _c("player"))
	_say_centred(_small, SMALL_SIZE, tr("UI_OVERTIME_UNLOCKED"), box.position.y + 34.0, _c("uptime-on"))
	_say_centred(_small, SMALL_SIZE, tr("UI_SHIFT_OVERTIME_TOUCH" if touch_on else "UI_SHIFT_OVERTIME"), box.position.y + 50.0, _c("paper"))
	# (On a chosen seed going home plays the same seed again: the line says so.)
	var home := "UI_SHIFT_HOME_SEED" if seed_kept else "UI_SHIFT_HOME"
	_say_centred(_small, SMALL_SIZE, tr(home + "_TOUCH" if touch_on else home), box.position.y + 62.0, _c("desk"))
	AUi.fill(self, Rect2(box.position.x + 12.0, box.position.y + 69.0, w - 24.0, 1.0), _c("slate"))
	# The seed in the big face: there M and N, Z and 2 do not look alike (to copy it down).
	if GameView.style_a:
		_seed_plated(sim.rng.code if sim != null and sim.rng != null else "", box.position.y + 84.0, false)
	else:
		GameView.code_face = true
		_say_centred(_font, FONT_SIZE, seed_line(), box.position.y + 84.0, _c("fluorescent"))
		GameView.code_face = false
	_say_centred(_small, SMALL_SIZE, replay_line(), box.position.y + 95.0, AUi.HINT if GameView.style_a else _c("wall"))


## Style A, phase 1c (the gate's fifth round: "a second typeface"): a seed line centred on
## baseline `y`: the word ("SEED") in the HUD's caps face, the code in the same face at twice
## its size (round 2: no terminal face; digits in their own colour, AUi.code). `plate` puts it
## on an ink plate (over the room).
func _seed_plated(code: String, y: float, plate: bool) -> void:
	if _font == null or _small == null or code.is_empty():
		return
	var word := (tr("UI_SEED") % "").strip_edges().to_upper()
	var ww := GameView.text_size(_small, word, SMALL_SIZE).x
	var cw := AUi.code_w(_font, code, FONT_SIZE)
	var gap := 6.0
	var x := floorf((GameView.SIZE.x - ww - gap - cw) / 2.0)
	if plate:
		var p := AUi.to_px(Vector2(x, y))
		draw_rect(AUi.px_rect(p.x - 5, p.y - 19, ceilf((ww + gap + cw) * GameView.A_K) + 10, 24), _c("ink"))
	GameView.text(self, _small, Vector2(x, y), word, SMALL_SIZE, AUi.HINT)
	AUi.code(self, _font, Vector2(x + ww + gap, y), code, FONT_SIZE, _c("fluorescent"))


func boss_intro(boss_name: String, line: String) -> void:
	_intro_name = boss_name
	_intro_line = line
	_intro_time = TICKER_CARD
	_a_ticker_key = ""
	# One ticker at a time: a toast on screen waits until the card is gone.
	if _toast_time > 0.0:
		_toast_pending = _toast_text
		_toast_time = 0.0


## Enemy one-liners (v0.2: "Enemies mogen one liners dropper in text boxes"): now and then a
## random enemy says a line of its type (or a helpdesk classic), from the visual stream.
func _update_barks(dt: float) -> void:
	_barks_inner(dt)
	_voiceless_to_intercom()


## Azathoth round 3 (the blind idiot god is voiceless, "mindless"): a line picked for a type with
## `voiceless` comes over the intercom (the corner plate) instead of a bubble on its body; its
## short words are dropped.
func _voiceless_to_intercom() -> void:
	if pack == null or _barks.is_empty():
		return
	var keep := []
	for b in _barks:
		var e: int = sim.enemies.slot_of(int(b[0]))
		if e >= 0 and pack.enemy_defs()[sim.enemies.type[e]].get("voiceless", false):
			# (never over a panel already up: an item, a chest, the floor's own intercom)
			if not str(b[1]).begins_with("WORD_") and _say_time <= 0.0 and _note_time <= 0.0 and _lore_time <= 0.0:
				say(tr("UI_INTERCOM"), tr(str(b[1])))
			continue
		keep.append(b)
	_barks = keep


func _barks_inner(dt: float) -> void:
	var keep := []
	for b in _barks:
		b[2] -= dt
		if b[2] > 0.0 and sim.enemies.slot_of(b[0]) >= 0:
			keep.append(b)
	_barks = keep
	if pack == null:
		return
	var rng := sim.rng.visual
	if sim.ev_room:
		_reply = []
	if not _reply.is_empty():
		_reply[2] -= dt
		if _reply[2] <= 0.0:
			if sim.enemies.slot_of(_reply[0]) >= 0:
				# The opener's bubble makes way, so two bubbles of a pair never overlap.
				_barks = _barks.filter(func(b): return not str(b[1]).begins_with("RIVAL_"))
				_barks.append([_reply[0], _reply[1], BARK_TIME])
			_reply = []
	_attack_barks(rng, dt)
	if _words(rng, dt):
		return
	for ev in sim.ev_infights:
		if _reply.is_empty() and _barks.is_empty() and _banner_time <= 0.0:
			_rival_exchange(sim.enemies.slot_of(ev[3]), sim.enemies.slot_of(ev[4]), rng)
	_bark_wait -= dt
	# One bubble at a time, and none over a floor banner or a title card (readability).
	if _bark_wait > 0.0 or sim.enemies.alive_count() == 0 or not _barks.is_empty() or _banner_time > 0.0 or _intro_time > 0.0:
		return
	_bark_wait = rng.randf_range(3.0, 6.0)
	if _reply.is_empty() and rng.randf() < RIVAL_CHANCE and _rival_nearby(rng):
		return
	var live := []
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0:
			live.append(e)
	var e: int = live[rng.randi_range(0, live.size() - 1)]
	var def: Dictionary = pack.enemy_defs()[sim.enemies.type[e]]
	var prefix := "BARK_%s_" % str(def.get("id", "")).to_upper()
	# v0.10: a boss in its second phase (`phase_sprite`) has its own lines (BARK_<ID>_PHASE_n), and
	# the elder ones (`chant`) chant in R'lyehian half the time.
	var phase: Dictionary = def.get("phase_sprite", {})
	if not phase.is_empty() and sim.enemies.hp[e] <= sim.enemies.max_hp[e] * float(phase.get("below", 0.5)) \
			and pack.count_keys(prefix + "PHASE_") > 0:
		prefix += "PHASE_"
	elif def.get("chant", false) and pack.count_keys("ELDRITCH_CHANT_") > 0 and rng.randf() < 0.5:
		prefix = "ELDRITCH_CHANT_"
	if not def.get("boss", false) and rng.randf() < 0.3:
		prefix = "BARK_SUPPORT_"
		# v0.7 per-floor identity: half of those lines come from the floor's own set
		# (BARK_FLOOR_<BAND>_n): the marketing floor talks marketing.
		var floor_prefix := "BARK_FLOOR_%s_" % str(sim.band.get("id", "")).to_upper()
		if pack.count_keys(floor_prefix) > 0 and rng.randf() < 0.6:
			prefix = floor_prefix
	var n := pack.count_keys(prefix)
	if n > 0:
		var k := rng.randi_range(0, n - 1)
		if n > 1 and k == _bark_last.get(prefix, -1):
			k = (k + 1) % n
		_bark_last[prefix] = k
		# The key, translated when drawn (the language can change while a bubble is up).
		_barks.append([sim.enemies.id[e], "%s%d" % [prefix, k], BARK_TIME])


## v0.15j: a colleague's one or two words (WORD_<ID>_n), when one is due and the room is quiet:
## no bubble up, no exchange waiting, no banner, title card or boss taunt. Returns true when one
## started (the full lines wait their turn after it).
func _words(rng: RandomNumberGenerator, dt: float) -> bool:
	if words_often:
		_word_wait = minf(_word_wait, WORD_GAP_OFTEN.y)
	_word_wait -= dt
	if _word_wait > 0.0:
		return false
	if not _barks.is_empty() or not _reply.is_empty() or not _taunts.is_empty() or not _free_bubbles.is_empty() \
			or _banner_time > 0.0 or _intro_time > 0.0 or sim.enemies.alive_count() == 0:
		return false
	var live := []
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0 and pack.count_keys("WORD_%s_" % str(pack.enemy_defs()[sim.enemies.type[e]].get("id", "")).to_upper()) > 0:
			live.append(e)
	if live.is_empty():
		return false
	var gap := WORD_GAP_OFTEN if words_often else WORD_GAP
	_word_wait = rng.randf_range(gap.x, gap.y)
	var e: int = live[rng.randi_range(0, live.size() - 1)]
	var prefix := "WORD_%s_" % str(pack.enemy_defs()[sim.enemies.type[e]].get("id", "")).to_upper()
	var n := pack.count_keys(prefix)
	var k := rng.randi_range(0, n - 1)
	if n > 1 and k == _bark_last.get(prefix, -1):
		k = (k + 1) % n
	_bark_last[prefix] = k
	_barks.append([sim.enemies.id[e], "%s%d" % [prefix, k], WORD_TIME])
	# The full lines keep their distance from it.
	_bark_wait = maxf(_bark_wait, 3.0)
	return true


## v0.14 (Mark, 17 Dec 2026: "HR lady should say it's a safe space while attacking you"): when a
## colleague starts a move, it may say a line of that move (BARK_<ID>_<ATTACK>_n) or of its
## attacks in general (BARK_<ID>_ATTACK_n): a boss always, a colleague now and then. The line
## replaces whatever that colleague was saying, so the words land with the blow.
func _attack_barks(rng: RandomNumberGenerator, dt: float) -> void:
	_attack_bark_wait -= dt
	# Never over a boss's opening taunt (two bubbles on one head).
	if _attack_bark_wait > 0.0 or not _taunts.is_empty():
		return
	for ev in sim.ev_tells:
		if ev.size() < 5:
			continue
		var e := sim.enemies.slot_of(int(ev[3]))
		if e < 0:
			continue
		var def: Dictionary = pack.enemy_defs()[int(ev[0])]
		var id := str(def.get("id", "")).to_upper()
		var ids: Array = def.get("attackIds", [])
		var prefix := ""
		var k_at := int(ev[4])
		# A boss's phase change is no attack (its roar says enough).
		if k_at < 0:
			continue
		if k_at >= 0 and k_at < ids.size() and pack.count_keys("BARK_%s_%s_" % [id, str(ids[k_at]).to_upper()]) > 0:
			prefix = "BARK_%s_%s_" % [id, str(ids[k_at]).to_upper()]
		elif pack.count_keys("BARK_%s_ATTACK_" % id) > 0:
			prefix = "BARK_%s_ATTACK_" % id
		if prefix.is_empty() or (not def.get("boss", false) and rng.randf() >= ATTACK_BARK_CHANCE):
			continue
		var n := pack.count_keys(prefix)
		var k := rng.randi_range(0, n - 1)
		if n > 1 and k == _bark_last.get(prefix, -1):
			k = (k + 1) % n
		_bark_last[prefix] = k
		# v0.15j: a short word on another colleague makes way too (never two bubbles at once).
		_barks = _barks.filter(func(b): return int(b[0]) != int(ev[3]) and not str(b[1]).begins_with("WORD_"))
		_barks.append([int(ev[3]), "%s%d" % [prefix, k], BARK_TIME])
		_attack_bark_wait = ATTACK_BARK_GAP
		return


## Starts an exchange between the first pair of live rivals within RIVAL_REACH (slot order).
func _rival_nearby(rng: RandomNumberGenerator) -> bool:
	var en := sim.enemies
	var defs := pack.enemy_defs()
	for a in en.count:
		if en.alive[a] == 0:
			continue
		var rivals: Array = defs[en.type[a]].get("rivals", [])
		if rivals.is_empty():
			continue
		for b in range(a + 1, en.count):
			if en.alive[b] != 0 and str(defs[en.type[b]].get("id", "")) in rivals \
					and (en.pos[a] as Vector2).distance_to(en.pos[b]) <= RIVAL_REACH:
				return _rival_exchange(a, b, rng)
	return false


## Enemy slot `a` opens about slot `b` (or the other way round, drawn), and `b` answers later.
func _rival_exchange(a: int, b: int, rng: RandomNumberGenerator) -> bool:
	if a < 0 or b < 0:
		return false
	if rng.randf() < 0.5:
		var t := a
		a = b
		b = t
	var defs := pack.enemy_defs()
	var prefix := "RIVAL_%s_VS_%s_" % [str(defs[sim.enemies.type[a]].get("id", "")).to_upper(), str(defs[sim.enemies.type[b]].get("id", "")).to_upper()]
	var n := pack.count_keys(prefix)
	if n == 0:
		return false
	var k := rng.randi_range(0, n - 1)
	if n > 1 and k == _bark_last.get(prefix, -1):
		k = (k + 1) % n
	_bark_last[prefix] = k
	_barks.append([sim.enemies.id[a], "%s%d" % [prefix, k], BARK_TIME])
	_reply = [sim.enemies.id[b], "%sR%d" % [prefix, k], REPLY_DELAY]
	return true


func update_hud(dt: float, item_names: PackedStringArray) -> void:
	var keep_pops := []
	for pp in _pops:
		pp[2] -= dt
		if pp[2] > 0.0:
			keep_pops.append(pp)
	_pops = keep_pops
	_seed_text = seed_line()
	_down_seed_time = maxf(_down_seed_time - dt, 0.0)
	_room_text = "%s   %s" % [tr("UI_ROOM") % (sim.room_index + 1), tr("UI_FREED") % sim.defeated_total]
	# As many item names as fit on the line.
	_items_text = ""
	for n in item_names:
		var t := n if _items_text.is_empty() else _items_text + "  " + n
		# v0.14: narrower while the Super Senior prompt stands at the end of the line; v0.15n: and
		# clear of the active item's charge bar (x 340) when one is carried (agy's review of #106).
		var cap := 100 if sim.senior_ready() else (214 if sim.active_item != null else 228)
		if GameView.style_a:
			# (phase 1c: the line ends before the Super Senior bar, or before the map)
			cap = 56 if sim.senior_ready() else (116 if sim.senior_enabled() else 168)
		if _small != null and GameView.text_size(_small, t, SMALL_SIZE).x > cap:
			break
		_items_text = t
	if sim.floor_mode:
		_room_text = "%s   %s" % [tr("UI_FLOOR") % (sim.floor_index + 1), tr("UI_FREED") % sim.defeated_total]
		if not sim.level_cfg.is_empty():
			_room_text = "%s   %s   %s" % [tr("UI_FLOOR") % (sim.floor_index + 1), tr("UI_LEVEL") % sim.level, tr("UI_FREED") % sim.defeated_total]
	# Round 3: in the ending's cinematic only the ending runs; toasts, the achievement plate and
	# everything else wait (they show after the credits).
	if cinematic and not paused:
		_ending_time -= dt
		queue_redraw()
		return
	# Style A, phase 1c: while a dialogue or a text panel is open, the floor's banner, a
	# colleague's introduction and a toast wait (their clocks stand still) and show after it.
	var hold := _a_held()
	if hold and not waiting and not options_open and menu_page < 0 and not paused:
		_toast_time += dt
		_intro_time += dt
		_banner_time += dt
	# (phase 3: a ticker kept off the fight holds its clock, A_TICKER_HOLD at most)
	if _a_ticker_hidden and not waiting and not options_open and menu_page < 0 and not paused and _a_ticker_hold < A_TICKER_HOLD:
		_a_ticker_hold += dt
		if _toast_time > 0.0:
			_toast_time += dt
		if _intro_time > 0.0:
			_intro_time += dt
		elif _banner_time > 0.0:
			_banner_time += dt
	_a_ticker_hidden = false
	if not waiting and not options_open and menu_page < 0 and not paused:
		_toast_time -= dt
		# (lore round 3: and never in the dark, the "On?" or the ending: they wait for the light)
		if _toast_pending.is_empty() and not _toast_later.is_empty() and _toast_time <= 0.0 and not _boss_up() and power_state == 0 and not cinematic:
			_toast_pending = _toast_later
			_toast_later = ""
		if not _toast_pending.is_empty() and _banner_time <= 0.0 and _intro_time <= 0.0 and not hold:
			_toast_text = _toast_pending
			_toast_time = TICKER_TOAST
			_toast_pending = ""
			_a_ticker_key = ""
		_hint_time -= dt
		_lore_time -= dt
		# (phase 1d: a plate that waits for a clear corner holds its clock, A_SAY_HOLD at most, so
		# it never holds up the intercom, the banners and the prompts for a whole fight)
		if _say_time > 0.0 and sim != null and _say_room >= 0 and sim.room_id != _say_room and sim.enemies.alive_count() > 0:
			_say_time = 0.0
		if _say_held and _say_time > 0.0 and _say_hold < A_SAY_HOLD:
			_say_hold += dt
		else:
			_say_time -= dt
		_intro_time -= dt
		_hr_time -= dt
		for t in _taunts:
			t[2] -= dt
		_taunts = _taunts.filter(func(t): return t[2] > 0.0)
		_banner_time -= dt
		_note_time -= dt
		_level_time -= dt
		_ending_time -= dt
		_update_barks(dt)
		for b in _free_bubbles:
			b[2] -= dt
		_free_bubbles = _free_bubbles.filter(func(b): return b[2] > 0.0)
	queue_redraw()


func _c(token: String) -> Color:
	return pal.get(token, Color.MAGENTA)


## The colour of a keys hint or another quiet line: the wall grey, in style A two palette steps
## lighter (phase 1c: the grey was too weak at 1x on a phone).
func _dim() -> Color:
	return AUi.HINT if GameView.style_a else _c("wall")


## A panel: an ink line round `box`, `bg` inside, a one-pixel border of `edge`. In style A on
## the buffer's pixels and flat (game/stylea/ui.gd).
func _plate(box: Rect2, bg: Color, edge: Color) -> void:
	if GameView.style_a:
		AUi.panel(self, box, bg, edge, _c("ink"))
		return
	draw_rect(box.grow(1.0), _c("ink"))
	draw_rect(box, bg)
	draw_rect(box, edge, false, 1.0)


## The plate behind a text whose baseline starts at `at` and which is `w` wide. `old` is the
## plate of the game's own look; in style A the plate is counted from the text's own pixels:
## `pad` pixels left and right, `up` above the baseline, `down` under it.
func _text_plate(old: Rect2, at: Vector2, w: float, pad: int, up: int, down: int, col: Color) -> void:
	if not GameView.style_a:
		draw_rect(old, col)
		return
	var p := AUi.to_px(at)
	draw_rect(AUi.px_rect(p.x - pad, p.y - up, ceilf(w * GameView.A_K - 0.01) + 2 * pad, up + down), Color(col, 1.0))


## One pixel of the grid in use, in layout units.
func _u() -> float:
	return AUi.PX if GameView.style_a else 1.0


## v0.16 the statuses on the player (docs/plans/v0.16.md §5.4): under the uptime row, each its icon
## (8 px) with a bar under it that drains as it runs out, and a pip per extra stack.
var status_icons: Array = []


## v0.17 round 4: colleague slot e winds up, runs its move, strikes or recovers (no bubble on it).
func _acting(e: int) -> bool:
	return sim.enemies.mv_state[e] in [EnemyPool.MV_WINDUP, EnemyPool.MV_DASH] \
		or EnemyPhase.of(sim, e, false) in [EnemyPhase.STRIKE, EnemyPhase.RECOVER]


## v0.17 true when a colleague within 100 units of `p` acts out a tell (a bubble there would cover it).
func _near_tell(p: Vector2) -> bool:
	for o in sim.enemies.count:
		if sim.enemies.alive[o] != 0 and sim.enemies.mv_state[o] == EnemyPool.MV_WINDUP and sim.enemies.pos[o].distance_to(p) < 100.0:
			return true
	return false


## v0.17 a status's own colour (theme.json `statusColors`), paper when it has none.
func _status_colour(k: int) -> Color:
	var sc: Dictionary = pack.meta.get("statusColors", {}) if pack != null else {}
	var id: String = StatusTable.CORE_IDS[k] if k < StatusTable.CORE_IDS.size() else ""
	return _c(str(sc.get(id, "paper")))


var _held_badges: Array = []


## Round 8: the badges of the statuses that hold a heart, under their hearts, over everything else
## in the HUD (a floor banner or a toast never covers them).
func _draw_held_badges() -> void:
	var vio := Color(0.66, 0.6, 0.86)
	for b in _held_badges:
		var hx: float = b[0]
		var k: int = b[1]
		var left: float = b[2]
		var sc: Color = b[3]
		var ib := Vector2(hx + 1, BAND + 2)
		AUi.fill(self, Rect2(hx + 5, HEART_Y + HEART.y, 1, ib.y - HEART_Y - HEART.y - 1), vio)
		AUi.fill(self, Rect2(ib - Vector2(2, 2), Vector2(12, 16)), Color(0.11, 0.1, 0.16))
		AUi.frame(self, Rect2(ib - Vector2(1, 1), Vector2(10, 10)), vio)
		if k < status_icons.size() and status_icons[k] != null:
			draw_texture(status_icons[k], ib, Color(1.25, 1.25, 1.25))
		AUi.fill(self, Rect2(ib + Vector2(-1, 10), Vector2(10, 3)), Color(0.22, 0.2, 0.32))
		AUi.fill(self, Rect2(ib + Vector2(-1, 10), Vector2(floorf(10.0 * left), 3)), sc.lightened(0.35))
	_held_badges.clear()


## Style A: a status badge with its top left at buffer pixel `o`, 14 x 18 pixels: a border in
## `edge`, ink inside, the 12 x 12 icon, and under it a 12 x 2 bar in the status's colour.
func _status_badge(o: Vector2, k: int, left: float, sc: Color, edge: Color) -> void:
	draw_rect(AUi.px_rect(o.x, o.y, 14, 18), edge)
	draw_rect(AUi.px_rect(o.x + 1, o.y + 1, 12, 16), _c("ink"))
	if k < status_icons.size() and status_icons[k] != null:
		draw_texture(status_icons[k], Vector2(o.x + 1, o.y + 1) * AUi.PX)
	draw_rect(AUi.px_rect(o.x + 1, o.y + 14, 12, 3), _c("ink"))
	draw_rect(AUi.px_rect(o.x + 1, o.y + 15, 12, 2), _c("uptime-off"))
	draw_rect(AUi.px_rect(o.x + 1, o.y + 15, floorf(12.0 * left), 2), sc)


## Style A, phase 1c round 2 (the gate: the badges of the statuses that hold a heart hung under
## the band, over the back wall's left end): every status sits in the band. Its badge stands
## right of the hearts (18 pixels of the band's 24); the badge of a status that holds a heart
## has the held hearts' violet border, and under the heart it holds a two-pixel bar in the
## status's colour runs out with it (the same bar as in its badge). What does not fit before the
## room line is counted ("+2"), never hung under the band.
func _player_statuses_a() -> void:
	var on: Array = []
	for k in sim.p_status.size():
		if sim.p_status[k] > 0.0:
			on.append(k)
	var x := _hearts_end + 3.0
	var room := maxi(int(floorf((120.0 - x) / 12.0)), 0)
	var shown := on.size() if on.size() <= room else maxi(room - 1, 0)
	var held := 0
	for n in on.size():
		var k: int = on[n]
		var full := sim.statuses.player_value(k, "duration", sim.statuses.duration[k]) * float(sim.status_mods.get("self_time", {}).get(k, 1.0))
		var left := clampf(sim.p_status[k] / maxf(full, 0.01), 0.0, 1.0)
		var sc: Color = _status_colour(k)
		var holds := sim.statuses.player_value(k, "locksHeart", 0.0) > 0.0 and held < _held_x.size()
		if holds:
			var hx := AUi.to_px(Vector2(_held_x[held], 0)).x
			held += 1
			draw_rect(AUi.px_rect(hx + 1, 21, 13, 2), _c("uptime-off"))
			draw_rect(AUi.px_rect(hx + 1, 21, ceilf(13.0 * left), 2), sc)
		if n >= shown:
			continue
		var o := AUi.to_px(Vector2(x - 1.0, 3.0))
		_status_badge(o, k, left, sc, AUi.VIOLET_LIGHT if holds else sc)
		for j in maxi(int(sim.p_stacks[k]) - 1, 0):
			draw_rect(AUi.px_rect(o.x + 13, o.y + 2 + j * 3, 1, 2), _c("ink"))
		x += 12.0
	if on.size() > shown and room > 0:
		_say(_small, SMALL_SIZE, "+%d" % (on.size() - shown), Vector2(x, 14.0), AUi.HINT)


func _player_statuses() -> void:
	_held_badges.clear()
	if GameView.style_a:
		_player_statuses_a()
		return
	# v0.17 (round-2 review) in the band: a bad status's timer runs as a bar under the heart it
	# holds (its colour), and every status's icon sits right of the hearts with its own bar; what
	# does not fit before the room line hangs under the band as before.
	var x := _hearts_end + 3.0
	var held := 0
	for k in sim.p_status.size():
		var t: float = sim.p_status[k]
		if t <= 0.0:
			continue
		var full := sim.statuses.player_value(k, "duration", sim.statuses.duration[k]) * float(sim.status_mods.get("self_time", {}).get(k, 1.0))
		var left := clampf(t / maxf(full, 0.01), 0.0, 1.0)
		var sc: Color = _status_colour(k)
		if sim.statuses.player_value(k, "locksHeart", 0.0) > 0.0 and held < _held_x.size():
			# Round 4: the status that holds a heart hangs right under that heart: a violet tick
			# from the heart, its icon in a violet frame and one draining bar (no second badge).
			var hx := _held_x[held]
			held += 1
			# Round 8: drawn after the tickers and banners (_draw_held_badges), never under them.
			_held_badges.append([hx, k, left, _status_colour(k)])
			continue
		var at := Vector2(x, 4)
		if x + 10.0 > 120.0:
			at = Vector2(x - (_hearts_end + 3.0) + 5.0, BAND + 2)
		AUi.fill(self, Rect2(at - Vector2(1, 1), Vector2(10, 13)), _c("ink"))
		AUi.frame(self, Rect2(at - Vector2(1, 1), Vector2(10, 13)), Color(sc, 0.9))
		if k < status_icons.size() and status_icons[k] != null:
			draw_texture(status_icons[k], at)
		AUi.fill(self, Rect2(at + Vector2(0, 9), Vector2(8, 2)), _c("uptime-off"))
		AUi.fill(self, Rect2(at + Vector2(0, 9), Vector2(floorf(8.0 * left), 2)), sc)
		for j in maxi(int(sim.p_stacks[k]) - 1, 0):
			AUi.fill(self, Rect2(at + Vector2(9, 1 + j * 3), Vector2(1, 2)), _c("paper"))
		x += 12.0


## v0.17 health as hearts (docs/plans/v0.17.md §5; Mark 23 Dec 2026: "Uptime should just be health
## and hearts ... temporary hearts ... Gloom hearts for negative status"). The band's left: the red
## heart containers (two halves each; an odd maximum ends on a half container, drawn as half a
## heart with a closed edge), the rightmost ones a bad status holds drawn overworked
## (slate-violet, cracked, notched; their fill shows), then the backup hearts (battery amber with
## plug pins and a bright bolt). Shapes differ, not only colour (rule 8). Feedback: the heart that
## was lost flashes white and the row drops a pixel; a spent backup heart sparks apart
## (hud/backup-break.png); a heart taken hostage or set free pulses violet; at two hearts or less
## the last one beats (lub-dub), faster on the last half.
const HEART := Vector2i(11, 10)
const HEART_X := 5.0
const HEART_Y := 4.0
## Frames of hud/hearts.png, left to right.
const H_RED := 0
const H_RED_HALF := 1
const H_RED_EMPTY := 2
const H_BACKUP := 3
const H_BACKUP_HALF := 4
const H_OVER := 5
const H_OVER_HALF := 6
const H_OVER_EMPTY := 7
const H_RED_CAP := 8
const H_RED_CAP_EMPTY := 9
const H_OVER_CAP := 10
const H_OVER_CAP_EMPTY := 11
## Ticks a lost heart flashes, a spent backup heart breaks, a held heart pulses.
const HEART_FLASH := 14
const BREAK_TICKS := 12
const LOCK_PULSE := 18
var _hearts_tex: Texture2D = null
var _break_tex: Texture2D = null
var _hearts_tried := false
var _prev_hp := -1
var _prev_backup := -1
var _prev_locked := 0
var _drop := 0
## Per container index: ticks of its white flash left; per lost backup heart [x, ticks left].
var _flash := {}
var _breaks: Array = []
## Round 4: chips off a lost red heart [where, velocity px/tick, ticks left]; hearts just gained.
var _chips: Array = []
var _gain := {}
const CHIP_TICKS := 14
const GAIN_TICKS := 6
var _lock_pulse := 0
## The x of each held (overworked) heart, rightmost first, and where the row ends.
var _held_x: Array[float] = []
var _hearts_end := 0.0


## Style A: frame `k` of a hearts strip as the art laid it out (art/stylea/things/draw.py: a
## slot is 14 2/3 pixels, each heart drawn whole inside a 15 x 16 pixel window that starts on a
## pixel), in the texture's layout units.
func _heart_slot(k: int) -> Rect2:
	return Rect2(floorf(k * 44.0 / 3.0) * AUi.PX, 0, 15.0 * AUi.PX, 16.0 * AUi.PX)


func _heart(frame: int, at: Vector2, tint := Color.WHITE) -> void:
	if _hearts_tex == null:
		return
	if GameView.style_a and _hearts_tex.has_meta("native"):
		var slot := _heart_slot(frame)
		draw_texture_rect_region(_hearts_tex, Rect2(GameView.snap(at), slot.size), slot, tint)
		return
	var frames := _hearts_tex.get_width() / HEART.x
	if frame >= frames:
		# An older sheet without the half-container frames: the left half of the whole heart.
		var whole := {H_RED_CAP: H_RED, H_RED_CAP_EMPTY: H_RED_EMPTY, H_OVER_CAP: H_OVER, H_OVER_CAP_EMPTY: H_OVER_EMPTY}
		var src := Rect2(int(whole.get(frame, 0)) * HEART.x, 0, ceilf(HEART.x / 2.0), HEART.y)
		draw_texture_rect_region(_hearts_tex, Rect2(at, src.size), src, tint)
		return
	var r := Rect2(frame * HEART.x, 0, HEART.x, HEART.y)
	draw_texture_rect_region(_hearts_tex, Rect2(at, r.size), r, tint)


func _hearts() -> void:
	_held_x.clear()
	if not _hearts_tried:
		_hearts_tried = true
		if pack != null and ResourceLoader.exists(pack.dir + "hud/hearts.png"):
			_hearts_tex = pack.texture("hud/hearts.png")
		if pack != null and ResourceLoader.exists(pack.dir + "hud/backup-break.png"):
			_break_tex = pack.texture("hud/backup-break.png")
	var max_hp := int(sim.stats.get_stat("health"))
	var hp := int(ceil(sim.player_hp))
	var backup := int(ceil(sim.player_backup))
	var containers := (max_hp + 1) / 2
	var backs := (backup + 1) / 2
	var total := maxi(containers + backs, 1)
	# Twelve to the step; a long row (Hank with backup hearts, health items) closes up, never past
	# the room line's text at x = 122.
	# Round 4: never closer than 10 (the 11 px hearts overlapped at 7); what does not fit wraps
	# onto a second row just under the band.
	var step := clampf(floorf(112.0 / total), 10.0, 12.0)
	if GameView.style_a:
		# (whole pixels between two hearts: 16 as a rule, never under 14)
		step = clampf(floorf(112.0 * GameView.A_K / total), 14.0, 16.0) * AUi.PX
	var per_row := maxi(int(floorf(112.0 / step)), 1)
	var locked := sim.locked_hearts()
	# What changed since the last frame: the containers that lost fill flash, spent backup hearts break.
	if _prev_hp >= 0 and hp < _prev_hp:
		for i in containers:
			var was := clampi(_prev_hp - 2 * i, 0, 2)
			if clampi(hp - 2 * i, 0, 2) < was:
				_flash[i] = HEART_FLASH
				for c in 5:
					_chips.append([_slot(i, step, per_row) + Vector2(5, 4), Vector2(float(c - 2) * 0.5, -1.0 - 0.25 * float(c % 3)), CHIP_TICKS])
				_drop = 3
	if _prev_hp >= 0 and hp > _prev_hp:
		for i in containers:
			if clampi(hp - 2 * i, 0, 2) > clampi(_prev_hp - 2 * i, 0, 2):
				_gain[i] = GAIN_TICKS
	if _prev_backup >= 0 and backup < _prev_backup:
		var old_backs := (_prev_backup + 1) / 2
		for j in range((backup + 1) / 2, old_backs):
			_breaks.append([_slot(containers + j, step, per_row), BREAK_TICKS])
		if backup % 2 == 1 and _prev_backup > backup and (backup + 1) / 2 == old_backs:
			_flash[containers + backs - 1] = HEART_FLASH
	if locked != _prev_locked:
		_lock_pulse = LOCK_PULSE
	_prev_hp = hp
	_prev_backup = backup
	_prev_locked = locked
	# Round 6: the row dips a pixel for three ticks when red fill is lost (with the shake and chips).
	var u := _u()
	var dy := u if _drop > 0 else 0.0
	_drop = maxi(_drop - 1, 0)
	_lock_pulse = maxi(_lock_pulse - 1, 0)
	# Lub-dub at two hearts or less (four half-hearts), faster on the last half.
	var period := 36 if hp <= 1 else 60
	var ph := sim.tick % period
	# Round 6: not while backup hearts still stand in front of the red ones.
	var beat := hp + backup <= 4 and hp > 0 and not sim.player_dead and (ph < 4 or (ph >= 8 and ph < 11))
	var last_i := (hp - 1) / 2
	for i in containers:
		var at := _slot(i, step, per_row) + Vector2(0, dy)
		var cap := mini(2, max_hp - 2 * i)
		var fill := clampi(hp - 2 * i, 0, cap)
		var held := i >= containers - locked
		var frame := H_RED_EMPTY
		if cap == 1:
			frame = (H_OVER_CAP if fill > 0 else H_OVER_CAP_EMPTY) if held else (H_RED_CAP if fill > 0 else H_RED_CAP_EMPTY)
		elif held:
			frame = H_OVER if fill >= 2 else (H_OVER_HALF if fill == 1 else H_OVER_EMPTY)
		else:
			frame = H_RED if fill >= 2 else (H_RED_HALF if fill == 1 else H_RED_EMPTY)
		if held:
			_held_x.push_front(at.x)
		if cap == 1 and GameView.style_a:
			# Style A: an odd maximum ends on half a container; the half that is not there is
			# drawn as a dark shell, so the row does not end on a cut heart.
			_heart(H_RED_EMPTY, at, Color(0.8, 0.75, 0.95))
		var tint := Color.WHITE
		var f: int = _flash.get(i, 0)
		# Round 4: the heart that lost fill shakes on its own (the row stays put).
		if f > HEART_FLASH - 8:
			at.x += u if (f / 2) % 2 == 0 else -u
		var g: int = _gain.get(i, 0)
		if g > 0:
			at.y -= u
			tint = Color(1.6, 1.6, 1.6)
		if f > 0 and (f / 3) % 2 == 0:
			tint = Color(3.0, 3.0, 3.0)
		elif held and _lock_pulse > 0 and (_lock_pulse / 3) % 2 == 0:
			tint = Color(1.8, 1.5, 2.2)
		if beat and i == last_i:
			# The beat: a pale halo one pixel round the heart, and the heart lifts.
			at.y -= u
			for o in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1)]:
				_heart(frame, at + o * u, Color(3.0, 2.2, 2.2, 1.0 if GameView.style_a else 0.55))
			tint = tint * Color(1.3, 1.15, 1.15)
		_heart(frame, at, tint)
	for j in backs:
		var at := _slot(containers + j, step, per_row)
		var bf := clampi(backup - 2 * j, 0, 2)
		var f: int = _flash.get(containers + j, 0)
		if f > HEART_FLASH - 8:
			at.x += u if (f / 2) % 2 == 0 else -u
		_heart(H_BACKUP if bf >= 2 else H_BACKUP_HALF, at, Color(3.0, 3.0, 3.0) if f > 0 and (f / 3) % 2 == 0 else Color.WHITE)
	# A spent backup heart sparks apart where it was.
	var keep: Array = []
	for br in _breaks:
		var k := int((BREAK_TICKS - int(br[1])) * 3 / BREAK_TICKS)
		if _break_tex != null and GameView.style_a and _break_tex.has_meta("native"):
			var slot := _heart_slot(mini(k, 2))
			draw_texture_rect_region(_break_tex, Rect2(GameView.snap(br[0]), slot.size), slot)
		elif _break_tex != null:
			var r := Rect2(mini(k, 2) * HEART.x, 0, HEART.x, HEART.y)
			draw_texture_rect_region(_break_tex, Rect2(br[0], r.size), r)
		br[1] = int(br[1]) - 1
		if int(br[1]) > 0:
			keep.append(br)
	_breaks = keep
	# A red heart that lost fill throws three chips that fall away.
	var keep_c: Array = []
	for ch in _chips:
		var t := float(CHIP_TICKS - int(ch[2]))
		var p: Vector2 = ch[0] + Vector2(ch[1].x * t, ch[1].y * t + 0.06 * t * t)
		AUi.fill(self, Rect2(p.floor(), Vector2(2 if int(ch[2]) > CHIP_TICKS / 2 else 1, 1)), _c("alert") if GameView.style_a else Color(0.93, 0.24, 0.27))
		ch[2] = int(ch[2]) - 1
		if int(ch[2]) > 0:
			keep_c.append(ch)
	_chips = keep_c
	for key in _gain.keys():
		_gain[key] = int(_gain[key]) - 1
		if int(_gain[key]) <= 0:
			_gain.erase(key)
	for key in _flash.keys():
		_flash[key] = int(_flash[key]) - 1
		if int(_flash[key]) <= 0:
			_flash.erase(key)
	_hearts_end = HEART_X + mini(total, per_row) * step


## Round 4: where heart slot i sits (the second row, if any, just under the band).
func _slot(i: int, step: float, per_row: int) -> Vector2:
	return Vector2(HEART_X + (i % per_row) * step, HEART_Y + float(i / per_row) * (BAND - 1.0))


func _draw() -> void:
	ticker_drawn = ""
	_a_ticker_last = _a_ticker_box
	_a_ticker_box = Rect2()
	if sim == null:
		return
	# Lore phase 4 improvement round: while the quarter 3 ending rolls, only its lines (no HUD).
	if cinematic:
		# (the dark and "On?" belong to the cinematic too: the drain hands over to them)
		if power_state > 0:
			_power_overlay()
			return
		_ending_plates()
		return
	AUi.fill(self, Rect2(0, 0, GameView.SIZE.x, BAND), _c("ink"))
	AUi.fill(self, Rect2(0, BAND - 1, GameView.SIZE.x, 1), _c("slate"))
	# v0.3: the xp towards the next level as a teal line along the band's bottom edge.
	if not sim.level_cfg.is_empty() and sim.xp_next > 0:
		AUi.fill(self, Rect2(0, BAND - 1, floorf(GameView.SIZE.x * clampf(float(sim.xp) / sim.xp_next, 0.0, 1.0)), 1), _c("possessed"))
	_hearts()
	# The active item (the card): its icon left of the invoice slip, its charges as pips under it.
	if sim.active_item != null and pack != null:
		var cx := 344.0
		var rel: String = sim.active_item.visual.get("sprite", "")
		var icon := pack.texture(rel) if not rel.is_empty() else null
		# v0.15n: the icons are 16x16 (art/items-v15n), so the icon starts at the top and the
		# charge pips sit one pixel high under it, above the band's edge.
		var charges := mini(int(sim.active_item.active.get("charges", 1)), 6)
		var fill := sim.active_fill()
		if GameView.style_a:
			# Style A: the 24 px icon fills the band's height, one pixel clear of the slip; its
			# charges are a column of pips left of it, the way to the next charge a bar left of those.
			var x0 := AUi.to_px(Vector2(SLIP_X, 0)).x - 26.0
			if icon != null:
				draw_texture(icon, Vector2(x0, 0) * AUi.PX)
			for k in charges:
				draw_rect(AUi.px_rect(x0 - 4, 18 - k * 3, 2, 2), _c("possessed") if k < sim.active_charges else _c("uptime-off"))
			if fill < 1.0 and not sim.active_item.active.get("per_floor", false):
				draw_rect(AUi.px_rect(x0 - 8, 3, 2, 17), _c("uptime-off"))
				var fpx := floorf(17.0 * fill)
				draw_rect(AUi.px_rect(x0 - 8, 20 - fpx, 2, fpx), _c("possessed"))
			icon = null
			charges = 0
			fill = 1.0
		if icon != null:
			draw_texture(icon, Vector2(cx - 1, 0))
		for k in charges:
			AUi.fill(self, Rect2(cx - 2 + k * 3, 16, 2, 1), _c("possessed") if k < sim.active_charges else _c("uptime-off"))
		# v0.5: the way to the next charge as a thin bar left of the icon (rooms or freed
		# colleagues; an item saved for the boss shows none: it comes back on the next floor).
		if fill < 1.0 and not sim.active_item.active.get("per_floor", false):
			AUi.fill(self, Rect2(cx - 4, 2, 2, 13), _c("uptime-off"))
			var fh := floorf(13.0 * fill)
			AUi.fill(self, Rect2(cx - 4, 15 - fh, 2, fh), _c("possessed"))
	# Style A, phase 1c: under a menu that fills the screen (the settings, the sheet's pages,
	# the pause menu, the end-of-shift card) the slip and the map are left out: the band is
	# dimmed with the room, and a dimmed sheet of paper comes out as a pattern. On touch the
	# slip is the way back out of the settings and the sheet, so there it is drawn over the dim.
	var covered := GameView.style_a and (options_open or menu_page >= 0 or paused or _shift_over)
	if not covered:
		_invoice()
	if GameView.style_a and sim.floor_mode and not covered:
		# Phase 1c (the gate's fifth round: the slip hid the printer, the map sat on a plant):
		# the slip and the map are docked in the band, so nothing of the HUD hangs over the
		# back wall.
		_minimap()
	_senior_meter()
	_player_statuses()
	# Style A: a boss's bar is a slim bar in the band's second row (where the last item's name
	# stands otherwise), so nothing covers the back wall's furniture.
	var bosses := _bosses() if GameView.style_a and sim.floor_mode and _small != null else []
	# (phase 3, f4 gate 3: "the boss top bar differs between bosses": one boss's name stood right
	# of the room line, a longer one replaced it. Now one layout for every boss fight: the room
	# line makes way, each boss's name stands centred over its bar)
	var room_line := bosses.is_empty()
	if room_line:
		_say(_small, SMALL_SIZE, _room_text, Vector2(122, 7), _c("paper"))
	if bosses.is_empty():
		_say(_small, SMALL_SIZE, _items_text, Vector2(122, 16), _dim())
	else:
		_boss_band(bosses)
	# The build version, always visible (bottom right), so a screenshot says which build it is;
	# v0.17 the run's seed before it (never in the quarter 3 cinematic: that returned above), and
	# on a preview start a line over them.
	var corner := corner_lines()
	# (the seed's line is the first, drawn dim; the warnings over it in the bright colour)
	var first := 0
	if GameView.style_a and not _a_corner_on():
		# (in play only the seed's line goes: the preview's start, "not saved", the build and a
		# seed that was ignored still say what this run is)
		corner = corner.slice(1)
		first = 1
	for k in corner.size():
		var at := Vector2(GameView.SIZE.x - 3, GameView.SIZE.y - 2 - k * 10.0)
		if _small != null:
			# On an ink plate, so the lines read on any wall and (the preview line) a light floor.
			var cw := ceilf(GameView.text_size(_small, corner[k], SMALL_SIZE).x)
			_text_plate(Rect2(at.x - cw - 3, at.y - 7, cw + 6, 9), Vector2(floorf(at.x - GameView.text_size(_small, corner[k], SMALL_SIZE).x), at.y), cw, 4, 9, 3, Color(_c("ink"), 0.7 if k + first == 0 else 0.85))
		_say(_small, SMALL_SIZE, corner[k], at, (AUi.HINT if GameView.style_a else Color(_c("paper"), 0.75)) if k + first == 0 else _c("fluorescent"), true)
	_a_text_open = false
	if options_open:
		# (style A, phase 1c: the band is dimmed with the room, as under the pause menu, and the
		# slip is docked in it: nothing of the HUD crosses the panel)
		_options()
		if GameView.style_a and touch_on:
			_invoice()
		return
	if menu_page >= 0:
		_menu()
		if GameView.style_a and touch_on:
			_invoice()
		return
	_bubble_queue.clear()
	if sim.floor_mode:
		_floor_ui()
	# Toast and hint sit on a dark plate so they read on any floor.
	if waiting:
		_flush_bubbles()
		_intro()
		return
	if _shift_over:
		_flush_bubbles()
		_shift_card()
		return
	if _toast_time > 0.0 and not _toast_text.is_empty() and power_state == 0 and not _a_held():
		# v0.14 (Mark: "blocks view, sticks too long"): a toast (an item, the intercom, a
		# certificate) is the same small ticker under the HUD band, never in the middle of the room.
		var tl := _wrap_words(_small, SMALL_SIZE, _toast_text, TICKER_WRAP)
		if not tl.is_empty():
			_ticker(tl[0], tl.slice(1, 1 + TICKER_LINES), _toast_time, "paper")
	_draw_held_badges()
	if _hint_time > 0.0:
		var lines := _wrap(_small, SMALL_SIZE, tr(HINT_KEYS.get(scheme, "UI_HINT_MOUSE")), 440.0)
		var hint_y := 260.0
		if GameView.style_a and _small != null and not lines.is_empty():
			# (round 2: under the band while the hero stands at the bottom where it would be)
			var hw := 0.0
			for l in lines:
				hw = maxf(hw, GameView.text_size(_small, l, SMALL_SIZE).x + 8.0)
			var hh := lines.size() * 8.0 + 6.0
			var hx := floorf((GameView.SIZE.x - hw) / 2.0)
			hint_y = _a_clear("hint", [Rect2(hx, 264.0 - hh, hw, hh), Rect2(hx, maxf(BAND + 3.0, _a_panel_end + 3.0), hw, hh)]).end.y - 4.0
		for pass_ in 2:
			for k in lines.size():
				_plated(_small, SMALL_SIZE, lines[k], hint_y - (lines.size() - 1 - k) * 8.0, pass_ == 0, pass_ == 1)
	# v0.15d (Mark, 18 Dec 2026: "the top banner blocks talk balloons. I think it should be the
	# reverse"): the speech bubbles are the top layer of the room, over the floor banner, the
	# ticker and the panels; only a card (the HR card, the intro, the shift's end) covers them.
	_offscreen_marks()
	_flush_bubbles()
	if _hr_time > 0.0 and not _hr_setup.is_empty():
		_hr_card()
	# v0.17 down: the seed of the run that ended and how to replay it, on the top wall under the
	# ticker (the player's hitbox is drawn over the HUD, and the player stands in the room).
	var down := down_seed_lines()
	if GameView.style_a and not down.is_empty():
		# Phase 1c (one face everywhere but a seed's code): the word in the caps face, the code
		# alone in the terminal face, on one plate; the replay line under it.
		# (on the floor just under the back wall: clear of the door and the wall's furniture)
		# Round 2 (the gate: "loose black strips over an enemy, no panel"): one card in the
		# end-of-shift card's material, in the upper half of the room, or in the lower half
		# while the hero lies where it would be.
		var dw := maxf(GameView.text_size(_small, down[1], SMALL_SIZE).x + 24.0, 180.0)
		var dx := floorf((GameView.SIZE.x - dw) / 2.0)
		# (phase 1d, the gate: "the down card hides a colleague"): the first of five heights clear
		# of the hero and of every colleague, else the one over the fewest of them
		var downs := [Rect2(dx, 66.0, dw, 36.0), Rect2(dx, 176.0, dw, 36.0), Rect2(dx, 121.0, dw, 36.0), Rect2(dx, 226.0, dw, 36.0), Rect2(dx, BAND + 4.0, dw, 36.0)]
		var bodies := _a_bodies(true)
		var hits_of := func(cand: Rect2) -> int:
			var n := 0
			for r in bodies:
				if cand.grow(A_FIGHT_AIR).intersects(r):
					n += 1
			return n
		# (it keeps the height it has while that stays clear)
		var at := clampi(int(_a_spot.get("down#f", 0)), 0, downs.size() - 1)
		var db: Rect2 = downs[at]
		if hits_of.call(db) > 0:
			var fewest := 1 << 30
			for j in downs.size():
				var hits: int = hits_of.call(downs[j])
				if hits < fewest:
					fewest = hits
					db = downs[j]
					at = j
				if hits == 0:
					break
		_a_spot["down#f"] = at
		AUi.card(self, db, _c("night"), _c("slate"))
		_seed_plated(_down_seed, db.position.y + 18.0, false)
		_say_centred(_small, SMALL_SIZE, down[1], db.position.y + 30.0, AUi.HINT)
		down = []
	for pass_ in 2:
		for k in down.size():
			# (The seed in the big face, as on the end-of-shift card.)
			GameView.code_face = k == 0
			_plated(_font if k == 0 else _small, FONT_SIZE if k == 0 else SMALL_SIZE, down[k], 62.0 + k * 10.0, pass_ == 0, pass_ == 1)
			GameView.code_face = false
	if show_debug:
		_say(_small, SMALL_SIZE, tr("UI_DEBUG") % [sim.proj.count, sim.proj.merges, sim.proj.flat_conversions, tick_ms, Engine.get_frames_per_second()],
			Vector2(16, 30), _c("fluorescent"))


## v0.2 floor UI: speech bubbles, prompts, the pedestal label, the minimap, the boss bar, the
## terminal panel, the chest box and the boss title card.
func _floor_ui() -> void:
	_a_panel_end = 0.0
	for id in sim.carded:
		var e := sim.enemies.slot_of(id)
		if e >= 0 and sim.tick < sim.carded[id]:
			var key := "STATUS_ONBOARDING" if sim.active_item == null or "card" in sim.active_item.tags else "STATUS_STRIKE"
			if sim.active_item != null and sim.active_item.active.has("bubble"):
				key = str(sim.active_item.active["bubble"])
			_queue_bubble(GameView.to_view(sim.enemies.pos[e]) + Vector2(0, -44) * GameView.vk(), tr(key), true, "card%d" % id)
	for t in _taunts:
		for e in sim.enemies.count:
			if sim.enemies.alive[e] != 0 and sim.enemies.type[e] == t[0]:
				# Round 4: a boss's taunt waits while it acts out a move, like the barks.
				if not _acting(e):
					_queue_bubble(GameView.to_view(sim.enemies.pos[e]) + Vector2(0, -62) * GameView.vk(), t[1], false, "taunt%d" % int(t[0]))
				break
	for b in _barks:
		var e := sim.enemies.slot_of(b[0])
		# v0.17 a bubble never covers a tell: hidden while its colleague winds up or runs its move
		# (it shows once the blow has landed), and drawn above the taller drawn colleagues.
		if e >= 0 and (_acting(e) or sim.enemies.pos[e].distance_to(sim.player_pos) < 110.0 or _near_tell(sim.enemies.pos[e])):
			continue
		if e >= 0:
			# v0.10: a chant is already the deep's own words: never drifted or swapped for a cry.
			var said := tr(b[1]) if str(b[1]).begins_with("ELDRITCH_CHANT_") else speak(tr(b[1]), int(b[0]))
			_queue_bubble(GameView.to_view(sim.enemies.pos[e]) + Vector2(0, -50) * GameView.vk(), said, false, "bark%d" % int(b[0]))
	for b in _free_bubbles:
		if GameView.style_a and b.size() > 3 and b[3]:
			# (the hero's own line: three pixels over his hair, wherever he walks)
			_queue_bubble(Vector2(GameView.to_view(sim.player_pos).x, _a_hero_box().position.y - 1.0), b[1], false, "own")
			continue
		_queue_bubble(b[0], b[1])
	if objects != null:
		var prompt := ""
		var use = sim.interactable_near()
		if objects.chest_near() != null:
			prompt = tr("UI_USE_OPEN")
		elif use != null:
			match use.kind:
				"shop":
					prompt = tr("UI_USE_BUY") % (tr("UI_BUDGET_AMOUNT") % str(use.text))
				"vending":
					prompt = "" if use.text <= 0 else tr("UI_USE_VEND") % (tr("UI_BUDGET_AMOUNT") % str(int(sim.economy().get("vending_price", 2))))
				"envelope":
					prompt = tr("REVIEW_PROMPT") if not use.opened else ""
				"npc":
					prompt = tr("UI_USE_TALK")
		elif objects.terminal_near() and _lore_time <= 0.0:
			prompt = tr("UI_USE_READ")
		elif cooler_near and _say_time <= 0.0:
			prompt = tr("UI_USE_COOLER")
		if not prompt.is_empty() and GameView.style_a:
			# Style A: the prompt is a plate in the lower third, clear of what it is about
			# (over the player it hid the item for sale).
			_a_prompt = prompt
		elif not prompt.is_empty():
			_queue_bubble(GameView.to_view(sim.player_pos) + Vector2(0, -34) * GameView.vk(), prompt, true)
		var ped = objects.pedestal_near()
		if ped != null and ped.item != null:
			_panel(tr(ped.item.name), tr(ped.item.flavor), 214.0)
		elif use != null and use.kind == "shop" and use.item != null and _say_time <= 0.0:
			_panel(tr(use.item.name), tr(use.item.flavor), 214.0)
		# v0.5: the canteen's price tags under its stock.
		for p in sim.pickups:
			if p.kind == "shop":
				var tag := tr("UI_BUDGET_AMOUNT") % str(p.text)
				# (style A: on the plinth's front, not under it where the player stands)
				var at := GameView.to_view(p.pos) + Vector2(0, 9.75 if GameView.style_a else 16.0) * GameView.vk()
				var tw := GameView.text_size(_small, tag, SMALL_SIZE).x if _small != null else 0.0
				if GameView.style_a:
					# (the HUD is drawn over the figures: a tag the player stands in front of is
					# left out, the prompt names the price)
					if _a_hero_box().intersects(Rect2(at.x - tw / 2.0 - 3.0, at.y - 8.0, tw + 6.0, 11.0)):
						continue
				_text_plate(Rect2(floorf(at.x - tw / 2.0 - 2), at.y - 7, ceilf(tw) + 4, 9), Vector2(floorf(at.x - tw / 2.0), at.y), tw, 3, 8, 3, _c("ink"))
				_say(_small, SMALL_SIZE, tag, Vector2(floorf(at.x - tw / 2.0), at.y), _c("uptime-on") if sim.budget >= p.text else (AUi.HINT if GameView.style_a else _c("wall")))
	for pp in _pops:
		var t: float = 1.0 - pp[2] / POP_TIME
		var c := _c("uptime-on") if pp[3] else _c("alert")
		c.a = 1.0 if t < 0.7 else (1.0 - t) / 0.3
		if GameView.style_a:
			# (no fade through half-transparent pixels: it flickers out)
			c.a = 1.0 if t < 0.7 or int(t * 40.0) % 2 == 0 else 0.0
		var tw := GameView.text_size(_small, pp[0], SMALL_SIZE).x if _small != null else 0.0
		if GameView.style_a:
			# Style A (gate round 4: "green on a light shirt is unreadable"): it starts above the
			# head and has a one-pixel ink outline.
			var pat: Vector2 = pp[1] + Vector2(-tw / 2.0, -16.0 - 14.0 * t)
			if c.a > 0.0 and _small != null:
				for o in [Vector2(-0.75, 0), Vector2(0.75, 0), Vector2(0, -0.75), Vector2(0, 0.75)]:
					GameView.text(self, _small, pat + o, pp[0], SMALL_SIZE, _c("ink"))
				GameView.text(self, _small, pat, pp[0], SMALL_SIZE, c)
			continue
		_say(_small, SMALL_SIZE, pp[0], (pp[1] + Vector2(-tw / 2.0, -14.0 * t)).floor(), c)
	# Lore phase 4: the power switch's prompt while the player stands in reach.
	if sim != null and sim.finale_on and _small != null:
		var fin: Dictionary = pack.enemy_defs()[sim.floor.boss_type].get("finale", {}) if sim.floor != null and sim.floor.boss_type >= 0 else {}
		if sim.player_pos.distance_to(sim.finale_pos) <= float(fin.get("reach", 48.0)):
			# Improvement round: on touch it is three taps (each tap holds a second).
			_queue_bubble(GameView.to_view(sim.finale_pos) + Vector2(0, -32) * GameView.vk(), tr("FINALE_TAP" if touch_on else "FINALE_HOLD"), true, "finale")
	if not GameView.style_a:
		_minimap()
	_boss_bar()
	if _lore_time > 0.0:
		_panel(tr("UI_TERMINAL_TITLE"), _lore_text, 206.0, true)
	elif _say_time > 0.0:
		_corner_panel(_say_title, _say_line)
	if GameView.style_a and _note_time > 0.0 and _lore_time <= 0.0:
		_panel(_note_title, _note_text, 206.0)
	if not _a_prompt.is_empty():
		# (round 2: over the lower third where it was, or under the band, and under a text
		# panel that stands there, while the hero stands where it would be)
		var pw := GameView.text_size(_small, _a_prompt, SMALL_SIZE).x
		var px := floorf((GameView.SIZE.x - pw) / 2.0)
		var up := maxf(BAND + 4.0, _a_panel_end + 4.0)
		var pb := _a_clear("prompt", [Rect2(px - 6, 196, ceilf(pw) + 12, 13), Rect2(px - 6, up, ceilf(pw) + 12, 13)])
		AUi.panel(self, pb, _c("ink"), _c("player"), _c("ink"))
		_say(_small, SMALL_SIZE, _a_prompt, Vector2(px, pb.position.y + 9.5), _c("paper"))
		if pb.position.y < 100.0:
			# (a ticker that also steps under the band goes under the prompt, not over it)
			_a_panel_end = pb.end.y
		_a_prompt = ""
	if _a_held():
		# (style A, phase 1c: a banner waits its turn while a dialogue or a text panel is open)
		pass
	elif _intro_time > 0.0:
		_ticker(_intro_name, _wrap_words(_small, SMALL_SIZE, _intro_line, TICKER_WRAP).slice(0, TICKER_LINES), _intro_time)
	elif _banner_time > 0.0:
		_ticker(_banner_title, _banner_lines, _banner_time)
	# (the queue sign over the ticker: it sits in the band's corner and must stay readable)
	_queue_sign()
	if _note_time > 0.0 and _lore_time <= 0.0 and not GameView.style_a:
		_panel(_note_title, _note_text, 206.0)
	if _level_time > 0.0:
		# (style A, round 2: in the upper or the lower half while the hero stands in the middle)
		var ly := 140.0
		if GameView.style_a and _font != null and _small != null:
			var lw := maxf(GameView.text_size(_font, _level_title, FONT_SIZE).x, GameView.text_size(_small, _level_line, SMALL_SIZE).x) + 8.0
			var lx := floorf((GameView.SIZE.x - lw) / 2.0)
			ly = _a_clear("level", [Rect2(lx, 124, lw, 32), Rect2(lx, 62, lw, 32), Rect2(lx, 190, lw, 32)]).position.y + 16.0
		_plated(_font, FONT_SIZE, _level_title, ly)
		_plated(_small, SMALL_SIZE, _level_line, ly + 12.0)
	if power_state > 0:
		_power_overlay()
		return
	_ending_plates()


func _ending_plates() -> void:
	if _ending_time > 0.0 and not _ending.is_empty():
		var k := clampi(int((ENDING_LINE * (_ending.size() + 1) - _ending_time) / ENDING_LINE), 0, _ending_lines.size() - 1)
		var wrapped: PackedStringArray = _ending_lines[k]
		# Round 5: in the quarter 3 cinematic the lines sit in the lower third, clear of Rack 0.
		var top := 228.0 if cinematic else 80.0
		for j in wrapped.size():
			_plated(_font, FONT_SIZE, wrapped[j], top + j * 18.0)


## v0.14 the Super Senior meter: a thin bar in the band's top right corner (left of the card),
## the player's orange as it fills; full, it pulses; while transformed it runs down in white.
const SENIOR_BAR := Rect2(290, 2, 48, 3)
func _senior_meter() -> void:
	# v0.15b: no bar without the Twenty-Year Service Pin (CoreSim.senior_enabled).
	if not sim.senior_enabled():
		return
	# Style A: 64 x 4 pixels in a one-pixel slate border, clear of the active item's bars.
	var bar := AUi.px_rect(328, 3, 64, 4) if GameView.style_a else SENIOR_BAR
	if GameView.style_a:
		draw_rect(bar.grow(AUi.PX), _c("slate"))
	else:
		draw_rect(bar.grow(1.0), _c("ink"))
	AUi.fill(self, bar, _c("uptime-off"))
	if sim.senior_tier > 0:
		var left := clampf(sim.senior_left / maxf(sim.senior_time, 0.01), 0.0, 1.0)
		AUi.fill(self, Rect2(bar.position, Vector2(floorf(bar.size.x * left), bar.size.y)), _c("paper"))
		return
	var f := sim.senior_fill()
	var col := _c("player")
	if f >= 1.0 and (sim.tick / 10) % 2 == 0:
		col = _c("fluorescent")
	AUi.fill(self, Rect2(bar.position, Vector2(floorf(bar.size.x * f), bar.size.y)), col)
	if f >= 1.0:
		_say(_small, SMALL_SIZE, tr("UI_SENIOR_READY_TOUCH" if touch_on else "UI_SENIOR_READY"), Vector2(bar.end.x, bar.end.y + 9), col, true)


## v0.14 the ticker: the title (player orange) and its lines in the small font on one thin plate
## under the HUD band, fading out over the last TICKER_FADE s. Never over the middle of the room.
## Style A: layout units of floor in front of a door in the front wall that the ticker keeps clear
## (the open door's spill of violet, light.json look_geo falloff_side, about 24 pixels).
const A_DOOR_SPILL := 20.0
func _ticker(title: String, lines: PackedStringArray, left: float, title_colour := "player") -> void:
	ticker_drawn = title
	if _small == null:
		return
	var a := clampf(left / TICKER_FADE, 0.0, 1.0)
	# The title wraps too (a long band name in Dutch), so no row is wider than TICKER_WRAP.
	var rows := _wrap_words(_small, SMALL_SIZE, title, TICKER_WRAP)
	var title_rows := rows.size()
	rows.append_array(lines)
	var w := 0.0
	for r in rows:
		w = maxf(w, GameView.text_size(_small, r, SMALL_SIZE).x)
	var line_h := AUi.row(BANNER_LINE)
	var h := rows.size() * line_h + 3.0
	# Under the boss bars when a fight has them (one row of 14 px each).
	var bars := 0
	for e in sim.enemies.count:
		# Lore phase 3 (review of #136): a mid-boss's bar counts too (the toast covered its name).
		if sim.enemies.alive[e] != 0 and (sim.enemies.rank[e] == 2 or (sim.enemies.rank[e] == 1 \
				and pack != null and pack.enemy_defs()[sim.enemies.type[e]].get("midboss", false))):
			bars += 1
	var top := BAND + 2.0 + (mini(bars, 3) * 14.0 + 8.0 if bars > 0 else 0.0)
	if GameView.style_a:
		# Style A: a flat ink plate in a slate border, right under the band (the boss's bar is
		# in the band); it does not fade, it goes.
		# (third gate round: under the band it covered the back wall and the door: it sits at
		# the bottom of the room, over the front wall)
		# (phase 1c: and it never hangs under the band: while a dialogue plate or a text panel is
		# open down there it waits, see _a_held)
		# (round 2: and never over the hero: while he stands where it would be, as when he comes
		# in through the bottom door, it sits right under the band)
		# (floor 5's gate round 2: "the start room's floor banner sits over the open south door": with
		# a door in the front wall the low place stands above the door's sill and its spill of light)
		var low := GameView.SIZE.y - h - 13.0
		if sim != null and sim.room != null and sim.room.has_door(2):
			var dr := Rect2(sim.room.doors[2])
			var sill := GameView.to_view(dr.position).y
			low = minf(low, sill - A_DOOR_SPILL * GameView.vk() - h)
		var spots := [ticker_box(w, low, h), ticker_box(w, maxf(BAND + 3.0, _a_panel_end + 3.0), h)]
		if _a_fight_on():
			# (phase 3, f4 gate 3: "the floor's toast stays over the fight; the Fungus hidden under it
			# for 50 frames": in a fight the ticker takes a place clear of the whole fight, every
			# colleague, shot and zone, as a bubble does; with none clear it is not drawn and its
			# clock stands still, A_TICKER_HOLD at most)
			# (a new ticker, a new title, gets its own hold; code review M4: one that had used up the
			# hold left none for the next)
			if title != _a_ticker_key:
				_a_ticker_key = title
				_a_ticker_hold = 0.0
			# (and clear of the bubbles of this frame and the last, code review L2)
			var round_b: Array[Rect2] = []
			round_b.append_array(_a_bubbles_drawn)
			round_b.append_array(_a_bubbles_last)
			var kk := _a_fight_spot("ticker", spots, A_FIGHT_AIR, round_b)
			if kk < 0:
				_a_ticker_hidden = true
				ticker_drawn = ""
				return
			top = (spots[kk] as Rect2).position.y
		else:
			top = _a_clear("ticker", spots).position.y
		if top < 100.0:
			# (the hint, drawn after it, goes under it)
			_a_panel_end = top + h
		a = 1.0
	var box := ticker_box(w, top, h)
	if GameView.style_a:
		box = AUi.panel(self, box, _c("ink"), _c("slate"), _c("ink"))
		_a_ticker_box = box
	else:
		draw_rect(box, Color(_c("ink"), 0.72 * a))
	var mid := box.position.x + box.size.x / 2.0
	for k in rows.size():
		var tw := GameView.text_size(_small, rows[k], SMALL_SIZE).x
		var col := Color(_c(title_colour) if k < title_rows else _c("paper"), a)
		_say(_small, SMALL_SIZE, rows[k], Vector2(floorf(mid - tw / 2.0), top + 8.0 + k * line_h), col)


## The ticker's plate for text `w` px wide: centred on the screen, or as far right as it can stand
## without touching the petty-cash slip (SLIP_X).
static func ticker_box(w: float, top: float, h: float) -> Rect2:
	var bw := minf(ceilf(w) + 8.0, SLIP_X - 5.0)
	var x := floorf((GameView.SIZE.x - w) / 2.0) - 4.0
	x = maxf(2.0, minf(x, SLIP_X - 3.0 - bw))
	return Rect2(x, top, bw, h)


## v0.5 (Mark: "Speech van de enemies moet naarmate ze veranderen in Eldritch wezen verzinken in
## eldritch speech... enkel kreten overhouden"): a colleague's line as the band's `speech` level
## lets it out: 0 as written, 1 about a fifth of the words turned into eldritch syllables, 2 half
## of them and the sentence trailing off, 3 only a cry (ELDRITCH_SYL_n, ELDRITCH_CRY_n). Which
## words turn is a hash of the speaker and the line (no RNG: the same bubble stays the same).
func speak(line: String, speaker: int) -> String:
	var level := int(sim.band.get("speech", 0)) if sim != null and sim.floor_mode else 0
	if level <= 0 or pack == null or line.is_empty():
		return line
	var h := absi(hash(str(speaker) + line))
	var cries := pack.count_keys("ELDRITCH_CRY_")
	if level >= 3 and cries > 0:
		# v0.10 (Mark, 14 Dec 2026: "Eldritch character should chant stuff like ph'nglui mglw'nafh
		# Cthulhu R'lyeh wgah'nagl fhtagn ... or dagon"): every other cry is a chant in R'lyehian.
		var chants := pack.count_keys("ELDRITCH_CHANT_")
		if chants > 0 and (h / 7) % 2 == 0:
			return tr("ELDRITCH_CHANT_%d" % (h % chants))
		return tr("ELDRITCH_CRY_%d" % (h % cries))
	var out := drift(line, 20 if level == 1 else 50, h)
	return out + "..." if level == 2 else out


## v0.10: `share` percent of the words of `line` turned into syllables of the deep (ELDRITCH_SYL_n,
## R'lyehian since v0.10), chosen by a hash of `salt` (no RNG: the same line stays the same).
func drift(line: String, share: int, salt: int) -> String:
	var syl := pack.count_keys("ELDRITCH_SYL_") if pack != null else 0
	if syl == 0:
		return line
	var words := line.split(" ")
	for i in words.size():
		var hi := absi(hash(str(salt) + ":" + str(i)))
		if hi % 100 < share:
			words[i] = tr("ELDRITCH_SYL_%d" % ((hi / 100) % syl))
	return " ".join(words)


## v0.15d: the bubbles of this frame, drawn last (_flush_bubbles) so nothing in the room's HUD
## covers them: [tip, text, prompt].
var _bubble_queue: Array = []
## Style A: a dialogue plate or a text panel was drawn in the frame before this one (the
## tickers wait while one is open).
var _a_text_open := false


## Style A, phase 1c (the gate's fifth round: "queue the banner after dialogue"): true while
## the floor's banner, an introduction and a toast have to wait for a dialogue or a text panel.
func _a_held() -> bool:
	# (round 3: and while the game is paused: the floor's banner stood out above the pause menu)
	return GameView.style_a and (_a_text_open or _say_time > 0.0 or _lore_time > 0.0 or _note_time > 0.0 or paused)


## Style A: the buffer pixel where the band's middle part (the room line, a boss's bar and
## name) ends: before the Super Senior bar when the run has one, else before the map.
func _a_band_end() -> float:
	return 324.0 if sim.senior_enabled() else 394.0
## Style A: the player's prompt of this frame ("E: buy"), drawn as a plate in the lower third.
var _a_prompt := ""


## main.gd's FEET and PLAYER_FEET: a figure's feet point is that many layout units under the
## Core's position (the middle of its body).
const A_FEET := 18.0
const A_PLAYER_FEET := 21.0
## How far (layout units) the hero has to be clear of a box's own place before it comes back.
const A_BACK := 12.0
## Style A: the widest line of a speech bubble (the box is 110 buffer pixels at most).
const A_BUBBLE_WRAP := 76.0
## Style A: which of its places each box that makes way for the hero has now (_a_clear).
var _a_spot := {}
## The bubbles' keys of this frame (a place is forgotten with its bubble).
var _a_seen := {}
## Style A: the bottom of a text panel that stands under the band in this frame (0: none).
var _a_panel_end := 0.0


## Style A, phase 1c round 2 (the gate: "the hero is hidden by boxes"): the hero's body as the
## room draws it, in layout units: 26 x 47 buffer pixels at his feet point, his hair and a pixel
## of air round it. (Before this round the boxes counted from the Core's position, which is
## the middle of his body: 21 units too high, so a box "clear of him" lay over his legs.)
## (phase 3: while the world is zoomed, as large as the screen shows him, GameView.vk())
func _a_hero_box() -> Rect2:
	var k := GameView.vk()
	var feet := GameView.to_view(sim.player_pos) + Vector2(0, A_PLAYER_FEET * k)
	return Rect2(feet.x - 14.0 * AUi.PX * k, feet.y - 50.0 * AUi.PX * k, 28.0 * AUi.PX * k, 52.0 * AUi.PX * k)


## Style A: the body of colleague slot `e` (a boss is larger), as _a_hero_box.
func _a_enemy_box(e: int) -> Rect2:
	var k := GameView.vk()
	var feet := GameView.to_view(sim.enemies.pos[e]) + Vector2(0, A_FEET * k)
	if sim.enemies.rank[e] == 2:
		# (phase 1d: a boss stands 68, its tallest drawing 79, a pixel of air)
		# (phase 3, f4 gate 1: "a bubble sits across the boss's boots": its shadow and boots, eight
		# pixels under the feet, count too)
		return Rect2(feet.x - 30.0 * AUi.PX * k, feet.y - 81.0 * AUi.PX * k, 60.0 * AUi.PX * k, 89.0 * AUi.PX * k)
	return Rect2(feet.x - 16.0 * AUi.PX * k, feet.y - 52.0 * AUi.PX * k, 32.0 * AUi.PX * k, 58.0 * AUi.PX * k)


## Phase 1d (the gate: "speech bubbles and the dialogue plate cover the fight"): what of the
## fight a box of the HUD must never lie over, in layout units: the hero, every colleague that is
## still possessed, every enemy shot (a shot's picture with a pixel of air) and every enemy zone on
## the floor. Worked out once a frame.
var _a_fight_cache: Array[Rect2] = []
## Phase 3: seconds of an enemy shot's flight ahead that count as its lane, and world units of the
## hero's line of fire, both kept clear by the HUD's boxes.
const A_LANE_S := 0.4
const A_FIRE_LANE := 160.0
var _a_fight_frame := -1


func _a_fight() -> Array[Rect2]:
	var f := Engine.get_process_frames()
	if f == _a_fight_frame:
		return _a_fight_cache
	_a_fight_frame = f
	_a_fight_cache = [_a_hero_box()]
	if sim == null:
		return _a_fight_cache
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0:
			_a_fight_cache.append(_a_enemy_box(e))
	var es := sim.eshots
	var shot := 14.0 * AUi.PX * GameView.vk()
	# (a young shot is drawn on its way out of the hand, not where it is: both places count)
	var shifts: Dictionary = shot_shift.call() if shot_shift.is_valid() else {}
	for i in es.count:
		if es.dead[i] == 0:
			var v := GameView.to_view(es.pos[i])
			_a_fight_cache.append(Rect2(v.x - shot / 2.0, v.y - shot / 2.0, shot, shot))
			# (phase 3, f4 gate 2: "a bubble placed in the shot lane": and where it will be in
			# A_LANE_S seconds, the lane it flies down)
			_a_lane(v, GameView.to_view(es.pos[i] + es.vel[i] * A_LANE_S), shot)
			var sh: Vector2 = shifts.get(i, Vector2.ZERO)
			sh *= GameView.vk()
			if sh.length_squared() > 1.0:
				_a_fight_cache.append(Rect2(v.x + sh.x - shot / 2.0, v.y + sh.y - shot / 2.0, shot, shot))
	for z in sim.zones:
		if int(z[8]) == 1:
			var r := float(z[1]) * GameView.SCALE * GameView.vk()
			var c := GameView.to_view(z[0])
			_a_fight_cache.append(Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0))
	# (floor 5 gate 1: and the shockwaves on the floor, fx_view.a_ring_rects)
	if ring_rects.is_valid():
		_a_fight_cache.append_array(ring_rects.call())
	# (phase 3: and the hero's own line of fire, A_FIRE_LANE units along where he aims)
	if sim.aim >= 0:
		_a_lane(GameView.to_view(sim.player_pos), GameView.to_view(sim.player_pos + CoreSim.DIRS8[sim.aim] * A_FIRE_LANE), shot)
	# (and the area of a slam that is winding up: where not to stand)
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0 or sim.enemies.mv_state[e] != EnemyPool.MV_WINDUP or sim.enemies.type[e] >= sim.enemy_defs.size():
			continue
		var attacks: Array = sim.enemy_defs[sim.enemies.type[e]].get("attacks", [])
		var a := int(sim.enemies.mv_attack[e])
		if a < attacks.size() and str((attacks[a] as Dictionary).get("kind", "")) == "slam":
			var r := float(attacks[a].get("radius", 80.0)) * GameView.SCALE * GameView.vk()
			var c := GameView.to_view(sim.enemies.pos[e])
			_a_fight_cache.append(Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0))
	return _a_fight_cache


## Phase 3 (code review 3 L6): a lane from `a` to `b`, `w` wide, as a row of small boxes along it
## (a diagonal lane's bounding box blocked a whole square), at most A_LANE_BOXES.
const A_LANE_BOXES := 6
func _a_lane(a: Vector2, b: Vector2, w: float) -> void:
	var n := clampi(int(ceil(a.distance_to(b) / w)), 1, A_LANE_BOXES)
	for j in n:
		var c := a.lerp(b, (j + 0.5) / n)
		var half := maxf(w, a.distance_to(b) / n) / 2.0
		_a_fight_cache.append(Rect2(c - Vector2(half, half), Vector2(half, half) * 2.0))


## Floor 5 gate 1: the rings on the floor (fx_view.a_ring_rects), set by main.gd.
var ring_rects: Callable = Callable()


## Phase 1d: the shifts main.gd drew the young enemy shots with (by pool index), {} none.
var shot_shift: Callable = Callable()


## Phase 1d: the hero's body and every possessed colleague's (layout units); `freed`: and the
## colleagues just freed that still stand in the room (the game's own list, freed_feet).
var freed_feet: Callable = Callable()


func _a_bodies(freed := false) -> Array[Rect2]:
	var out: Array[Rect2] = [_a_hero_box()]
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0:
			out.append(_a_enemy_box(e))
	if freed and freed_feet.is_valid():
		for f in freed_feet.call():
			var v: Vector2 = GameView.l_to_view(f)
			var k := GameView.vk()
			out.append(Rect2(v.x - 16.0 * AUi.PX * k, v.y - 52.0 * AUi.PX * k, 32.0 * AUi.PX * k, 54.0 * AUi.PX * k))
	return out


## Phase 1d: true while a colleague is still possessed (the room's fight is on).
func _a_fight_on() -> bool:
	return sim != null and sim.enemies.alive_count() > 0


## Phase 1d: whether `box` lies clear of the fight (_a_fight), `air` layout units round it.
func _a_fight_clear(box: Rect2, air := 0.0, extra: Array[Rect2] = []) -> bool:
	var b := box.grow(air)
	for r in _a_fight():
		if b.intersects(r):
			return false
	for r in extra:
		if b.intersects(r):
			return false
	return true


## Phase 1d: the first of `spots` that is clear of the fight and has been so for A_CLEAR_TICKS
## ticks of the game (so a box does not blink while shots fly past it), else -1: the box is not
## drawn. A box not looked at for A_CLEAR_GAP ticks starts its count again.
## `key` names the box from frame to frame. The place it has is kept while it stays clear.
const A_CLEAR_TICKS := 6
## Layout units of air between a bubble and the fight.
const A_FIGHT_AIR := 3.0
const A_CLEAR_GAP := 10
var _a_clear_since := {}


func _a_fight_spot(key: String, spots: Array, air := 0.0, extra: Array[Rect2] = []) -> int:
	var f: int = sim.tick
	var k := int(_a_spot.get(key + "#f", -1))
	if k < 0 or k >= spots.size() or not _a_fight_clear(spots[k], air, extra):
		k = -1
		for j in spots.size():
			if _a_fight_clear(spots[j], air, extra):
				k = j
				break
	_a_spot[key + "#f"] = k
	if k < 0:
		_a_clear_since.erase(key)
		return -1
	if not _a_clear_since.has(key) or f - int(_a_clear_since[key][1]) > A_CLEAR_GAP or f < int(_a_clear_since[key][1]):
		_a_clear_since[key] = [f, f]
	_a_clear_since[key][1] = f
	return k if f - int(_a_clear_since[key][0]) >= A_CLEAR_TICKS else -1


## Style A: no box of the HUD covers the hero. `spots` are the places a box can have, its own
## first. It keeps the place it has while the hero is clear of it; when he walks into it, it
## takes the first place he is clear of; it comes back to its own place only once he is A_BACK
## clear of that (so it does not jump back and forth while he stands at the edge). With the
## look off: its own place.
func _a_clear(key: String, spots: Array) -> Rect2:
	if not GameView.style_a or sim == null:
		return spots[0]
	var pr := _a_hero_box()
	var k := clampi(int(_a_spot.get(key, 0)), 0, spots.size() - 1)
	if k != 0 and not (spots[0] as Rect2).grow(A_BACK).intersects(pr):
		k = 0
	if (spots[k] as Rect2).grow(AUi.PX).intersects(pr):
		for j in spots.size():
			if not (spots[j] as Rect2).grow(AUi.PX).intersects(pr):
				k = j
				break
	_a_spot[key] = k
	return spots[k]


## `key` names the bubble from frame to frame (style A: the place it took, see _bubble_a).
func _queue_bubble(tip: Vector2, text: String, prompt := false, key := "") -> void:
	_bubble_queue.append([tip, text, prompt, key if not key.is_empty() else text])


## Lore round 3 (the review: "the pipers in the corners go off screen with no indicator, though they
## halve the damage he takes"): in a hall larger than the screen, a small lilac arrow at the
## screen's edge points at each piper (an enemy with a `pool`) the camera does not show.
## Phase 3, style A's world zoomed (the screen shows 85% of the room, AGENTS.md rule 8: what is off
## the screen must still be read): every colleague the screen does not show gets the arrow (a
## piper lilac, the others the alert red), an enemy shot that is off the screen and flies into it
## within OFF_SHOT_S seconds a small red pip on the edge where it comes in, and once the doors are
## open a door the screen does not show a violet arrow.
const OFF_SHOT_S := 0.5
func _offscreen_marks() -> void:
	if pack == null or sim == null or sim.room == null:
		return
	if not GameView.zoom_on and sim.room.screen.size == RoomLayout.SCREEN.size:
		return
	# (inset, and below the invoice slip in the top right corner, so it never covers the HUD)
	var lo := Vector2(9, 44)
	var hi := Vector2(GameView.SIZE) - Vector2(9, 9)
	var seen := Rect2(0.0, BAND, GameView.SIZE.x, GameView.SIZE.y - BAND)
	# (zoomed, once the room's doors are open: a door the screen does not show, the way on's violet)
	if GameView.zoom_on and sim.doors_open:
		for d in sim.room.doors.size():
			if not sim.room.has_door(d):
				continue
			var dr := Rect2(sim.room.doors[d])
			var a := GameView.to_view(dr.position)
			var r := Rect2(a, GameView.to_view(dr.end) - a)
			if seen.intersects(r.grow(1.0)):
				continue
			_edge_arrow(r.get_center(), lo, hi, Color("#9558C0"))
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0:
			continue
		var piper := float(pack.enemy_defs()[sim.enemies.type[e]].get("pool", 0.0)) > 0.0
		if not piper and not GameView.zoom_on:
			continue
		var v := GameView.to_view(sim.enemies.pos[e]) + Vector2(0, -16) * GameView.vk()
		if GameView.zoom_on and GameView.style_a:
			if seen.intersects(_a_enemy_box(e)):
				continue
		elif v.x >= 0.0 and v.y >= BAND and v.x < GameView.SIZE.x and v.y < GameView.SIZE.y:
			continue
		_edge_arrow(v, lo, hi, (Color("#D9B0FF") if GameView.zoom_on else Color("#C9B2FF")) if piper else _c("alert"))
	if not GameView.zoom_on:
		return
	var es := sim.eshots
	var px := 1.0 / GameView.A_K
	for i in es.count:
		if es.dead[i] != 0:
			continue
		var v := GameView.to_view(es.pos[i])
		if seen.has_point(v):
			continue
		var ahead := GameView.to_view(es.pos[i] + es.vel[i] * OFF_SHOT_S)
		if not seen.has_point(ahead):
			continue
		# (where its line crosses into what is seen, a pixel inside)
		var at := v
		for j in 12:
			var mid := v.lerp(ahead, 0.5)
			if seen.has_point(mid):
				ahead = mid
			else:
				v = mid
			at = ahead
		at = GameView.snap(at.clamp(Vector2(2.0, BAND + 2.0), Vector2(GameView.SIZE) - Vector2(2.0, 2.0)))
		AUi.fill(self, Rect2(at - Vector2(3.0, 3.0) * px, Vector2(7.0, 7.0) * px), Color("#14121C"))
		AUi.fill(self, Rect2(at - Vector2(2.0, 2.0) * px, Vector2(5.0, 5.0) * px), _c("alert"))


## An arrow on the screen's edge (inside `lo`..`hi`) pointing at `v`, off the screen: an ink
## triangle with `col` inside.
func _edge_arrow(v: Vector2, lo: Vector2, hi: Vector2, col: Color) -> void:
	# (code review L2: unzoomed on the layout's whole units, as before the zoom)
	var at := GameView.snap(v.clamp(lo, hi)) if GameView.zoom_on else v.clamp(lo, hi).round()
	var dir := (v - at).normalized()
	if dir == Vector2.ZERO:
		return
	var side := dir.orthogonal()
	var pts := PackedVector2Array([at + dir * 8.0, at - dir * 3.0 + side * 6.0, at - dir * 3.0 - side * 6.0])
	draw_colored_polygon(pts, Color("#14121C"))
	var inner := PackedVector2Array([at + dir * 6.0, at - dir * 1.5 + side * 4.0, at - dir * 1.5 - side * 4.0])
	draw_colored_polygon(inner, col)


func _flush_bubbles() -> void:
	# Lore phase 4: nothing talks while the power is off.
	if power_state > 0:
		_bubble_queue.clear()
		return
	_a_seen.clear()
	_a_bubbles_last = _a_bubbles_drawn.duplicate()
	_a_bubbles_drawn.clear()
	for b in _bubble_queue:
		if GameView.style_a and sim != null:
			_bubble_a(b[0], b[1], b[2], "bubble:" + str(b[3]))
		else:
			_bubble(b[0], b[1], b[2])
	for key in _a_spot.keys():
		if str(key).begins_with("bubble:") and not _a_seen.has(str(key).get_slice("#", 0)):
			_a_spot.erase(key)
	_bubble_queue.clear()


## Style A, phase 1c round 2 (the gate: "speech bubbles cover the fight"): a speech bubble with
## its tail at `tip`. At most 110 buffer pixels wide. It never lies over the hero's body nor
## over a colleague that winds up or strikes: it takes the first of its places that is clear of
## them (over its speaker; beside the speaker on the side away from the hero; past the hero on
## that side; under the speaker; beside the speaker on the hero's side; over the hero's head),
## keeps that place while it stays clear, and comes back over its speaker once that place is
## clear with room to spare. With no clear place it is not drawn in that frame (never see-through
## over a figure). A sheet of the office's paper in an ink line, a prompt an ink plate in a
## slate line; the tail points at the speaker from the bottom or from the side.
func _bubble_a(tip: Vector2, text: String, prompt: bool, key: String) -> void:
	if _small == null:
		return
	_a_seen[key] = true
	var lines := _wrap_words(_small, SMALL_SIZE, text, A_BUBBLE_WRAP)
	var w := 0.0
	for l in lines:
		w = maxf(w, GameView.text_size(_small, l, SMALL_SIZE).x)
	var size := Vector2(ceilf(w) + 6.0, lines.size() * 8.25 + 3.75)
	var lo := Vector2(2.0, BAND + 2.0)
	# (floor 5 gate 1, agy: "bubbles overlap the back wall": a bubble stands on the floor, under the
	# back wall's foot)
	if sim != null and sim.room != null:
		lo.y = maxf(lo.y, GameView.l_to_view(Vector2(0.0, GameView.rect(Rect2(sim.room.inner)).position.y + A_WALL_FOOT)).y)
	var hi := Vector2(GameView.SIZE.x - size.x - 2.0, GameView.SIZE.y - size.y - 2.0)
	var hero := _a_hero_box()
	# (phase 1d: clear of the whole fight, every colleague, every enemy shot and zone, not only
	# of the hero and a colleague that acts)
	var avoid: Array[Rect2] = _a_fight().duplicate()
	# (phase 3: and clear of the bubbles drawn before it and of the ticker, a boss's name card:
	# two barks lay over each other and the first over the boss's card, f4 gate 3)
	avoid.append_array(_a_bubbles_drawn)
	for tb in [_a_ticker_box, _a_ticker_last]:
		if (tb as Rect2).has_area():
			avoid.append(tb)
	var home := Vector2(floorf(tip.x - w / 2.0 - 3.0), floorf(tip.y - size.y - 3.0))
	# (the side away from the hero: +1 right of the speaker, -1 left of it)
	var far := 1.0 if tip.x >= hero.get_center().x else -1.0
	var beside := tip.y + 22.0
	var spots: Array[Vector2] = [
		home,
		Vector2(tip.x + 16.0 if far > 0.0 else tip.x - 16.0 - size.x, beside),
		Vector2(hero.end.x + 4.0 if far > 0.0 else hero.position.x - size.x - 4.0, home.y),
		Vector2(home.x, tip.y + 74.0),
		Vector2(tip.x - 16.0 - size.x if far > 0.0 else tip.x + 16.0, beside),
		Vector2(home.x, hero.position.y - size.y - 4.0),
	]
	var clear := func(at: Vector2, air: float) -> bool:
		var r := Rect2(at.clamp(lo, hi), size).grow(air)
		for a in avoid:
			if r.intersects(a):
				return false
		return true
	var k := clampi(int(_a_spot.get(key, 0)), 0, spots.size() - 1)
	if k != 0 and clear.call(spots[0], 8.0):
		k = 0
	# (phase 1d: in a fight with a gap of air round the fight, not touching it)
	var air := A_FIGHT_AIR if _a_fight_on() else AUi.PX
	if not clear.call(spots[k], air):
		k = -1
		for j in spots.size():
			if clear.call(spots[j], air):
				k = j
				break
	if k < 0:
		_a_clear_since.erase(key)
		_a_spot.erase(key + "#at")
		return
	_a_spot[key] = k
	# (phase 3: a bubble stays where it was put while its speaker stays within A_BUBBLE_PIN of
	# where it spoke and that place is clear: it no longer slides along with a marching speaker)
	var at: Vector2 = spots[k].clamp(lo, hi)
	var pin = _a_spot.get(key + "#at", null)
	# (the place kept is clamped as it was checked, and only for a bubble of the same size: a new
	# line under the same key is placed anew, code review L1)
	if pin is Array and pin[2] == size and ((pin[1] as Vector2).distance_to(tip) <= A_BUBBLE_PIN) and clear.call(pin[0], air):
		at = (pin[0] as Vector2).clamp(lo, hi)
	else:
		_a_spot[key + "#at"] = [at, tip, size]
	# (phase 1d: and only once its place has been clear for a few frames, so it does not blink
	# while shots fly past)
	var f: int = sim.tick
	if not _a_clear_since.has(key) or f - int(_a_clear_since[key][1]) > A_CLEAR_GAP or f < int(_a_clear_since[key][1]):
		_a_clear_since[key] = [f, f]
	_a_clear_since[key][1] = f
	if f - int(_a_clear_since[key][0]) < A_CLEAR_TICKS:
		return
	var box := AUi.snap(Rect2(at, size))
	_a_bubbles_drawn.append(box.grow(AUi.PX))
	var bg := _c("ink") if prompt else AUi.FILE_SHEET
	draw_rect(box.grow(AUi.PX), _c("ink"))
	draw_rect(box, _c("slate") if prompt else bg)
	if prompt:
		draw_rect(box.grow(-AUi.PX), bg)
	if tip.y >= box.end.y and tip.x >= box.position.x and tip.x <= box.end.x:
		# (the tail under the box: three pixels, then one, closed with ink)
		var t := AUi.to_px(Vector2(clampf(tip.x, box.position.x + 4.0, box.end.x - 4.0), box.end.y))
		draw_rect(AUi.px_rect(t.x - 1, t.y, 3, 1), bg)
		draw_rect(AUi.px_rect(t.x - 1, t.y + 1, 3, 1), _c("ink"))
		draw_rect(AUi.px_rect(t.x, t.y + 1, 1, 1), bg)
		draw_rect(AUi.px_rect(t.x, t.y + 2, 1, 1), _c("ink"))
	elif tip.x < box.position.x or tip.x > box.end.x:
		# (beside its speaker: the same tail on the side that faces the speaker)
		var left := tip.x < box.position.x
		var t := AUi.to_px(Vector2(box.position.x if left else box.end.x, clampf(tip.y + 30.0, box.position.y + 4.0, box.end.y - 4.0)))
		var d := -1.0 if left else 1.0
		var x0 := t.x - 1.0 if left else t.x
		draw_rect(AUi.px_rect(x0, t.y - 1, 1, 3), bg)
		draw_rect(AUi.px_rect(x0 + d, t.y - 1, 1, 3), _c("ink"))
		draw_rect(AUi.px_rect(x0 + d, t.y, 1, 1), bg)
		draw_rect(AUi.px_rect(x0 + 2.0 * d, t.y, 1, 1), _c("ink"))
	var fg := _c("paper") if prompt else _c("ink")
	for j in lines.size():
		GameView.text(self, _small, Vector2(box.position.x + 3.0, box.position.y + 8.25 + j * 8.25), lines[j], SMALL_SIZE, fg)


## A speech bubble with its tail at `tip` (game pixels), clamped to the screen.
func _bubble(tip: Vector2, text: String, prompt := false) -> void:
	if _small == null:
		return
	var lines := _wrap_words(_small, SMALL_SIZE, text, 150.0)
	var w := 0.0
	for l in lines:
		w = maxf(w, GameView.text_size(_small, l, SMALL_SIZE).x)
	var h := lines.size() * 8.0 + 4.0
	var box := Rect2(floorf(tip.x - w / 2.0 - 3.0), floorf(tip.y - h - 3.0), ceilf(w) + 6.0, h)
	box.position.x = clampf(box.position.x, 2.0, GameView.SIZE.x - box.size.x - 2.0)
	# Round 6: never over a boss's bar and name (x 140-340, under the band).
	var top := BAND + 2.0
	if box.position.x < 342.0 and box.position.x + box.size.x > 138.0:
		for e in sim.enemies.count:
			if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
				top = BAND + 22.0
				break
	box.position.y = clampf(box.position.y, top, GameView.SIZE.y - box.size.y - 2.0)
	# Phase 4 prep (agy: "white boxes cover the player and the shots"): a bubble never sits on
	# the player: it steps aside, away from the player, or else below its speaker; if it still
	# touches the player it is drawn see-through. Prompts (the player's own) stay put.
	var see_through := false
	if not prompt and sim != null:
		var feet := GameView.to_view(sim.player_pos)
		var pr := Rect2(feet.x - 9.0, feet.y - 32.0, 18.0, 36.0)
		if box.intersects(pr):
			var side := box
			side.position.x = pr.end.x + 4.0 if tip.x >= feet.x else pr.position.x - box.size.x - 4.0
			side.position.x = clampf(side.position.x, 2.0, GameView.SIZE.x - box.size.x - 2.0)
			var below := box
			below.position.y = clampf(tip.y + 30.0, top, GameView.SIZE.y - box.size.y - 2.0)
			if not side.intersects(pr):
				box = side
			elif not below.intersects(pr):
				box = below
			else:
				see_through = true
	var bg := _c("ink") if prompt else _c("paper")
	var fg := _c("paper") if prompt else _c("ink")
	if see_through:
		bg.a = 0.45
		fg.a = 0.7
	draw_rect(box.grow(1.0), Color(_c("ink"), 0.5) if see_through else _c("ink"))
	draw_rect(box, bg)
	# The tail only when the bubble still sits over its speaker (a moved bubble has none).
	if tip.y >= box.end.y and tip.x >= box.position.x and tip.x <= box.end.x:
		var tx := clampf(tip.x, box.position.x + 3.0, box.end.x - 4.0)
		draw_rect(Rect2(tx - 1.0, box.end.y, 3.0, 1.0), bg)
		draw_rect(Rect2(tx, box.end.y + 1.0, 1.0, 1.0), bg)
	for k in lines.size():
		GameView.text(self, _small, Vector2(box.position.x + 3.0, box.position.y + 8.0 + k * 8.0), lines[k], SMALL_SIZE, fg)


## Splits text into lines of at most `width` pixels at spaces.
func _wrap_words(font: Font, font_size: int, text: String, width: float) -> PackedStringArray:
	var out := PackedStringArray()
	if font == null:
		return out
	var line := ""
	for word in text.split(" ", false):
		var t := word if line.is_empty() else line + " " + word
		if not line.is_empty() and GameView.text_size(font, t, font_size).x > width:
			out.append(line)
			line = word
		else:
			line = t
	if not line.is_empty():
		out.append(line)
	return out


## A text panel across the lower screen: a title and wrapped body text (the terminal panel in the
## terminal's green).
## v0.17 round 4 (the full-width plate covered the bottom of the room in a fight): the two-line
## box as a compact plate in the bottom left corner, as wide as its text (at most CORNER_W).
const CORNER_W := 200.0


## Phase 1d: the corner plate waits, unseen, for a corner clear of the fight (its clock stands still).
var _say_held := false
var _say_hold := 0.0
const A_SAY_HOLD := 3.0
## Phase 1d: where the corner plate was drawn last (an empty Rect2: not drawn; the tests read it).
var corner_drawn := Rect2()


func _corner_panel(title: String, body: String) -> void:
	_say_held = false
	corner_drawn = Rect2()
	if _small == null:
		return
	var lines := _wrap_words(_small, SMALL_SIZE, body, CORNER_W - 12.0)
	var w := GameView.text_size(_small, title, SMALL_SIZE).x
	for l in lines:
		w = maxf(w, GameView.text_size(_small, l, SMALL_SIZE).x)
	var h := 14.0 + lines.size() * 9.0
	_a_text_open = true
	var box := Rect2(6, GameView.SIZE.y - h - 6.0, ceilf(minf(w, CORNER_W - 12.0)) + 12.0, h)
	# Phase 4 prep: the plate moves to the other bottom corner while the player stands under it.
	if GameView.style_a and sim != null and _a_fight_on():
		# (phase 1d, the gate: "the dialogue plate covers 1/6 of the floor while enemies are
		# active"): in a fight it takes the bottom corner that is clear of the whole fight; with
		# neither clear it is not drawn and its clock stands still (_say_held) until one is.
		var spots := [box, Rect2(GameView.SIZE.x - box.size.x - 6.0, box.position.y, box.size.x, h)]
		var k := _a_fight_spot("corner", spots, A_FIGHT_AIR)
		_say_held = k < 0
		if k < 0:
			return
		box = spots[k]
	elif GameView.style_a and sim != null:
		# (round 2: by the hero's body as it is drawn, and it stays there until he is well clear)
		box = _a_clear("corner", [box, Rect2(GameView.SIZE.x - box.size.x - 6.0, box.position.y, box.size.x, h)])
	elif sim != null:
		var feet := GameView.to_view(sim.player_pos)
		if box.grow(10.0).has_point(feet) or box.grow(10.0).has_point(feet + Vector2(0, -24)):
			box.position.x = GameView.SIZE.x - box.size.x - 6.0
	corner_drawn = box
	_plate(box, Color(_c("night"), 0.92), _c("slate"))
	if not title.is_empty():
		GameView.text(self, _small, Vector2(box.position.x + 6, box.position.y + 10), title, SMALL_SIZE, _c("player"))
	for k in lines.size():
		GameView.text(self, _small, Vector2(box.position.x + 6, box.position.y + 20 + k * 9.0), lines[k], SMALL_SIZE, _c("paper"))


func _panel(title: String, body: String, y: float, terminal := false) -> void:
	if _small == null:
		return
	var lines := _wrap_words(_small, SMALL_SIZE, body, 380.0)
	var h := 14.0 + lines.size() * 9.0
	_a_text_open = true
	var box := Rect2(40, minf(y, GameView.SIZE.y - h - 8.0), GameView.SIZE.x - 80, h)
	if GameView.style_a and sim != null:
		# Round 2: under the band while the hero stands where the panel (or the prompt over it)
		# would be.
		box = _a_clear("panel", [box.grow_individual(0, 18.0 if not _a_prompt.is_empty() else 0.0, 0, 0), Rect2(40, BAND + 4.0, box.size.x, h)])
		if box.position.y > 100.0:
			box = Rect2(40, box.end.y - h, box.size.x, h)
		else:
			_a_panel_end = box.end.y
		# Phase 1d (the gate: "a tall text panel covers the hero"): a panel so tall that it lies
		# over the hero in both its places stands in a column beside him, on the side with more
		# room, its lines wrapped to that column (and cut where the screen ends).
		var hero := _a_hero_box()
		if box.grow(AUi.PX).intersects(hero):
			var col := panel_column(hero, BAND)
			lines = _wrap_words(_small, SMALL_SIZE, body, col.size.x - 12.0)
			var rows := mini(lines.size(), int((col.size.y - 14.0) / 9.0))
			lines = lines.slice(0, rows)
			box = Rect2(col.position.x, col.position.y, col.size.x, 14.0 + rows * 9.0)
			_a_panel_end = 0.0
	var panel_bg := (AUi.TERMINAL_BG if GameView.style_a else Color(0.06, 0.16, 0.1, 0.95)) if terminal else Color(_c("night"), 0.95)
	_plate(box, panel_bg, _c("uptime-on") if terminal else _c("slate"))
	var fg := _c("uptime-on") if terminal else _c("paper")
	if not title.is_empty():
		GameView.text(self, _small, Vector2(box.position.x + 6, box.position.y + 10), title, SMALL_SIZE, _c("player") if not terminal else fg)
	for k in lines.size():
		GameView.text(self, _small, Vector2(box.position.x + 6, box.position.y + 20 + k * 9.0), lines[k], SMALL_SIZE, fg)


## Phase 1d: the column a text panel takes beside the hero's body `hero` (layout units): the
## side of the screen with more room, from under the band (`band`) to the bottom.
static func panel_column(hero: Rect2, band: float) -> Rect2:
	var left := hero.position.x - 6.0 - 6.0
	var right := GameView.SIZE.x - 6.0 - (hero.end.x + 6.0)
	var top := band + 4.0
	var h := GameView.SIZE.y - 6.0 - top
	if left >= right:
		return Rect2(6.0, top, maxf(left, 60.0), h)
	return Rect2(hero.end.x + 6.0, top, maxf(right, 60.0), h)


## The floor's rooms in the top right corner of the room: visited rooms and their neighbours,
## the current one in the player's orange, the boss room marked once known.
func _minimap() -> void:
	var f := sim.floor
	if f == null:
		return
	if GameView.style_a:
		_minimap_a(f)
		return
	# Style A: a cell is 8 x 6 buffer pixels (7 x 5 of colour and a one-pixel ink line).
	var cell := Vector2(6, 4.5) if GameView.style_a else Vector2(6, 5)
	var u := _u()
	var shown := {}
	var lo := Vector2i(99, 99)
	var hi := Vector2i(-1, -1)
	for r in f.rooms:
		if r.visited:
			shown[r.id] = true
			for d in 4:
				var n := f.neighbour(r.id, d)
				if n >= 0:
					shown[n] = true
	for id in shown:
		lo = Vector2i(mini(lo.x, f.room(id).cell.x), mini(lo.y, f.room(id).cell.y))
		hi = Vector2i(maxi(hi.x, f.room(id).cell.x), maxi(hi.y, f.room(id).cell.y))
	# Right-aligned under the invoice slip, on a dark plate so it reads over the back wall.
	var size := Vector2(hi - lo + Vector2i.ONE) * cell
	var origin := Vector2(GameView.SIZE.x - 6 - size.x, _slip_height() + 6.0) - Vector2(lo) * cell
	if GameView.style_a:
		origin = GameView.snap(origin)
		AUi.panel(self, Rect2(origin + Vector2(lo) * cell - Vector2(3, 3) * u, size + Vector2(5, 5) * u), _c("ink"), _c("slate"), _c("ink"))
	else:
		draw_rect(Rect2(origin + Vector2(lo) * cell - Vector2(3, 3), size + Vector2(5, 5)), Color(_c("ink"), 0.8))
	for id in shown:
		var r: FloorMap.Room = f.room(id)
		var at := origin + Vector2(r.cell) * cell
		var c := _c("uptime-off")
		if r.visited:
			c = _c("wall")
		if r.kind == "boss":
			c = _c("alert")
		elif r.kind == "treasure":
			c = _c("desk")
		if id == sim.room_id:
			c = _c("player")
		AUi.fill(self, Rect2(at - Vector2(u, u), cell + Vector2(u, u)), _c("ink"))
		AUi.fill(self, Rect2(at, cell - Vector2(u, u)), c)


## Style A, phase 1c: the map in the band, left of the active item, 45 x 23 pixels. While
## what is known of the floor fits in 5 by 3 rooms a room is 7 x 5 pixels (as it was under the
## slip), in 6 by 4 rooms 6 x 4 pixels; after that 5 x 3 pixels in a window of 7 by 5 rooms that
## follows the player's room when the floor is larger still. A one-pixel ink line between two rooms; the map is centred.
const MAP_A := Rect2i(398, 0, 45, 23)
func _minimap_a(f: FloorMap) -> void:
	var shown := {}
	var lo := Vector2i(99, 99)
	var hi := Vector2i(-1, -1)
	for r in f.rooms:
		if r.visited:
			shown[r.id] = true
			for d in 4:
				var n := f.neighbour(r.id, d)
				if n >= 0:
					shown[n] = true
	for id in shown:
		lo = Vector2i(mini(lo.x, f.room(id).cell.x), mini(lo.y, f.room(id).cell.y))
		hi = Vector2i(maxi(hi.x, f.room(id).cell.x), maxi(hi.y, f.room(id).cell.y))
	draw_rect(AUi.px_rect(MAP_A.position.x, MAP_A.position.y, MAP_A.size.x, MAP_A.size.y), _c("slate"))
	draw_rect(AUi.px_rect(MAP_A.position.x + 1, MAP_A.position.y + 1, MAP_A.size.x - 2, MAP_A.size.y - 2), _c("ink"))
	if shown.is_empty():
		return
	var ext := hi - lo + Vector2i.ONE
	var cells := Vector2i(7, 5)
	var pitch := Vector2i(6, 4)
	if ext.x <= 5 and ext.y <= 3:
		cells = Vector2i(5, 3)
		pitch = Vector2i(8, 6)
	elif ext.x <= 6 and ext.y <= 4:
		cells = Vector2i(6, 4)
		pitch = Vector2i(7, 5)
	var here: Vector2i = f.room(sim.room_id).cell if sim.room_id >= 0 else lo
	var first := lo
	for a in 2:
		if ext[a] > cells[a]:
			first[a] = clampi(here[a] - cells[a] / 2, lo[a], hi[a] - cells[a] + 1)
	# (the rooms drawn, centred in the 41 x 19 pixels inside the border and its margin)
	var drawn := Vector2i(mini(ext.x, cells.x), mini(ext.y, cells.y))
	var o := Vector2i(MAP_A.position.x + 2 + (41 - (drawn.x * pitch.x - 1)) / 2, MAP_A.position.y + 2 + (19 - (drawn.y * pitch.y - 1)) / 2)
	for id in shown:
		var r: FloorMap.Room = f.room(id)
		var at := r.cell - first
		if at.x < 0 or at.y < 0 or at.x >= cells.x or at.y >= cells.y:
			continue
		var c := _c("uptime-off")
		if r.visited:
			c = _c("wall")
		if r.kind == "boss":
			c = _c("alert")
		elif r.kind == "treasure":
			c = _c("desk")
		if id == sim.room_id:
			c = _c("player")
		draw_rect(AUi.px_rect(o.x + at.x * pitch.x, o.y + at.y * pitch.y, pitch.x - 1, pitch.y - 1), c)


## The enemy slots that have a boss bar (a boss, or a `midboss` champion), at most three.
func _bosses() -> Array:
	var out: Array = []
	if pack == null:
		return out
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0 or out.size() >= 3:
			continue
		if sim.enemies.rank[e] == 2 or (sim.enemies.rank[e] == 1 and pack.enemy_defs()[sim.enemies.type[e]].get("midboss", false)):
			out.append(e)
	return out


## Style A: the bosses' bars in the HUD band, all in buffer pixels: the band's second row from
## the room line's start to the active item (or to the Super Senior bar), a bar each side by
## side, each name centred over its bar (phase 3: the room line makes way for one boss too).
func _boss_band(bosses: Array) -> void:
	var x0 := AUi.to_px(Vector2(122, 0)).x
	var x1 := _a_band_end()
	var n := bosses.size()
	var w := floorf((x1 - x0 - (n - 1) * 4.0) / n)
	for k in n:
		var e: int = bosses[k]
		var def: Dictionary = pack.enemy_defs()[sim.enemies.type[e]]
		var frac := clampf(sim.enemies.hp[e] / maxf(sim.enemies.max_hp[e], 1.0), 0.0, 1.0)
		var bx := x0 + k * (w + 4.0)
		# (a slate border, then five rows: a light one, three of the alert red, a dark one)
		draw_rect(AUi.px_rect(bx, 13, w, 7), _c("slate"))
		draw_rect(AUi.px_rect(bx + 1, 14, w - 2, 5), _c("uptime-off"))
		var fw := ceilf((w - 2.0) * frac) if frac > 0.0 else 0.0
		if fw > 0.0:
			draw_rect(AUi.px_rect(bx + 1, 14, fw, 5), _c("alert"))
			draw_rect(AUi.px_rect(bx + 1, 14, fw, 1), Color("#FF8A7A"))
			draw_rect(AUi.px_rect(bx + 1, 18, fw, 1), Color("#9E2A36"))
		var pat = def.get("pattern", null)
		if pat is Dictionary:
			for ph in pat.get("phases", []):
				if ph is Dictionary and ph.has("below"):
					draw_rect(AUi.px_rect(bx + 1 + floorf((w - 2.0) * float(ph["below"])), 13, 1, 7), _c("ink"))
		var label := tr(def["name"])
		while label.length() > 3 and GameView.text_size(_small, label, SMALL_SIZE).x > w * AUi.PX:
			label = label.substr(0, label.length() - 2) + "."
		var lw := GameView.text_size(_small, label, SMALL_SIZE).x
		_say(_small, SMALL_SIZE, label, Vector2(floorf((bx + w / 2.0) * AUi.PX - lw / 2.0), 7), _c("alert"))


## The floor's boss (v0.3: bosses, the board floor has two) with a bar each; elites and summoned
## bosses have none.
func _boss_bar() -> void:
	if GameView.style_a:
		return
	var row := 0
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0 or row >= 3:
			continue
		var def: Dictionary = pack.enemy_defs()[sim.enemies.type[e]]
		# Lore phase 2: a `midboss` (B.U.D.D.Y. 2.0) shows its bar as a champion too.
		if sim.enemies.rank[e] != 2 and not (sim.enemies.rank[e] == 1 and def.get("midboss", false)):
			continue
		var frac := clampf(sim.enemies.hp[e] / maxf(sim.enemies.max_hp[e], 1.0), 0.0, 1.0)
		var y := BAND + 12 + row * 14
		var r := Rect2(140, y, 200, 5)
		AUi.fill(self, r.grow(1.0), _c("ink"))
		AUi.fill(self, r, _c("uptime-off"))
		AUi.fill(self, Rect2(r.position, Vector2(floorf(r.size.x * frac), r.size.y)), _c("alert"))
		# Lore phase 3 (review): a notch at every phase of a patterned boss, so a mask swap is
		# seen coming.
		var pat = def.get("pattern", null)
		if pat is Dictionary:
			for ph in pat.get("phases", []):
				if ph is Dictionary and ph.has("below"):
					var nx := floorf(r.position.x + r.size.x * float(ph["below"]))
					AUi.fill(self, Rect2(nx, r.position.y - 1.0, 1.0, r.size.y + 2.0), _c("ink"))
		# Arena pass 2 (agy): a dark backing under the name, so busy walls (the hall's curtain
		# studs) do not run into its letters.
		if _small != null:
			var nw := GameView.text_size(_small, tr(def["name"]), SMALL_SIZE).x
			AUi.fill(self, Rect2(138, y - 9, nw + 4, 8), Color(_c("ink"), 0.7))
		_say(_small, SMALL_SIZE, tr(def["name"]), Vector2(140, y - 2), _c("paper"))
		row += 1


## The pause menu: the character sheet (the stats as tabletop ability scores, 10 is where the
## run starts, with their modifiers), the bestiary (who you have freed, with a short entry once
## met) and the achievements.
func _menu() -> void:
	if _small == null or _font == null:
		return
	AUi.veil(self, Rect2(0, 0 if GameView.style_a else BAND, GameView.SIZE.x, GameView.SIZE.y - (0 if GameView.style_a else BAND)), Color(_c("ink"), 0.8))
	var box := Rect2(24, BAND + 6, GameView.SIZE.x - 48, GameView.SIZE.y - BAND - 12)
	if GameView.style_a:
		# (phase 1c: the page names stand in a title bar, as every screen's title)
		AUi.title_bar(self, AUi.bezel(self, box.grow(4.0), _c("night"), _c("slate"), true), 15.75)
	else:
		draw_rect(box, _c("night"))
		draw_rect(box, _c("slate"), false, 1.0)
	var titles := ["UI_MENU_SHEET", "UI_MENU_BESTIARY", "UI_MENU_ACHIEVEMENTS"]
	var x := box.position.x + 8
	for k in 3:
		if ach_only and k != 2:
			continue
		var t := tr(titles[k])
		_say(_small, SMALL_SIZE, t, Vector2(x, box.position.y + 12), _c("player") if k == menu_page else _dim())
		x += GameView.text_size(_small, t, SMALL_SIZE).x + 16 if _small != null else 80
	var keys := tr("UI_ACH_KEYS") + "   " + tr("UI_MENU_KEYS") if menu_page == 2 else tr("UI_MENU_KEYS")
	if ach_only:
		keys = tr("UI_FRONT_ACH_KEYS_TOUCH" if touch_on else "UI_FRONT_ACH_KEYS")
	_say(_small, SMALL_SIZE, keys, Vector2(box.end.x - 8, box.end.y - 5), _dim(), true)
	var top := box.position.y + 26
	match menu_page:
		0:
			_say(_small, SMALL_SIZE, tr("UI_SHEET_LEVEL") % [sim.floor_index + 1, sim.defeated_total], Vector2(box.position.x + 8, top), _c("paper"))
			if not sim.level_cfg.is_empty():
				_say(_small, SMALL_SIZE, tr("UI_SHEET_XP") % [sim.level, sim.xp, sim.xp_next], Vector2(box.end.x - 8, top), _c("possessed"), true)
			var stats := ["moveSpeed", "damage", "range", "fireRate", "shotSpeed", "health"]
			for k in stats.size():
				var id: String = stats[k]
				var base: float = StatBlock.BASE.get(id, 1.0)
				var score := roundi(10.0 * sim.stats.get_stat(id) / maxf(base, 0.001))
				var mod := floori((score - 10) / 2.0)
				var y := top + 18 + k * AUi.row(16)
				# (style A: the labels in a lighter grey, 7:1 on the panel; both numbers on one baseline)
				_say(_small, SMALL_SIZE, tr("SHEET_STAT_" + id.to_upper()), Vector2(box.position.x + 8, y), AUi.LABEL if GameView.style_a else _c("wall"))
				_say(_font, FONT_SIZE, "%2d" % score, Vector2(box.position.x + 250, y + 3), _c("paper"))
				_say(_font, SMALL_FONT_UI, ("+%d" % mod) if mod >= 0 else str(mod), Vector2(box.position.x + 285, y + (3 if GameView.style_a else 2)),
					_c("uptime-on") if mod > 0 else (_c("alert") if mod < 0 else _dim()))
			if GameView.style_a:
				_sheet_extras(box, top)
			var q := _wrap_words(_small, SMALL_SIZE, tr("SHEET_QUIP_%d" % menu_quip), box.size.x - 16)
			for k in q.size():
				_say(_small, SMALL_SIZE, q[k], Vector2(box.position.x + 8, box.end.y - 22 - (q.size() - 1 - k) * 9), _c("desk"))
		1:
			var defs := pack.enemy_defs()
			# v0.4: 22 entries, so two columns (one column ran off the screen), each line cut to fit.
			var rows := ceili(defs.size() / 2.0)
			var col_w := (box.size.x - 16.0) / 2.0
			if GameView.style_a:
				# (phase 1c: 42 entries in two columns ran out of the screen's bottom: three)
				rows = ceili(defs.size() / 3.0)
				col_w = (box.size.x - 16.0) / 3.0
			for k in defs.size():
				var id := str(defs[k].get("id", ""))
				var n := progress.get_count("freed_" + id) if progress != null else 0
				var count := "  " + tr("UI_BESTIARY_FREED") % n
				var name_ := tr(defs[k]["name"]) if n > 0 else "???"
				var line := ("> " if k == menu_pick else "  ") + name_ + count
				while line.length() > 6 and GameView.text_size(_small, line, SMALL_SIZE).x > col_w - 6.0:
					name_ = name_.substr(0, name_.length() - 2) + "."
					line = ("> " if k == menu_pick else "  ") + name_ + count
				_say(_small, SMALL_SIZE, line, Vector2(box.position.x + 8 + (k / rows) * col_w, top + (k % rows) * AUi.row(11)),
					_c("player") if k == menu_pick else _c("paper"))
			var sel: Dictionary = defs[clampi(menu_pick, 0, defs.size() - 1)]
			var met := progress != null and progress.get_count("freed_" + str(sel.get("id", ""))) > 0
			var text := tr("BESTIARY_" + str(sel.get("id", "")).to_upper()) if met else tr("UI_BESTIARY_UNKNOWN")
			var lines := _wrap_words(_small, SMALL_SIZE, text, box.size.x - 16)
			for k in lines.size():
				_say(_small, SMALL_SIZE, lines[k], Vector2(box.position.x + 8, top + rows * AUi.row(11) + 10 + k * 9), _c("desk"))
		2:
			_achievements_page(box, top)


## Style A: what fills the character sheet under and beside the scores: the hero's portrait in
## a frame at the right, and a tray with the icons of every item the run holds (three rows).
func _sheet_extras(box: Rect2, top: float) -> void:
	var chars: Array = pack.meta.get("characters", {}).get("list", []) if pack != null else []
	if not chars.is_empty():
		var ch: Dictionary = chars[clampi(character, 0, chars.size() - 1)]
		var rel := str(ch.get("portrait", ""))
		if AUi.figures(pack) != null and AUi.bust(self, pack, ch, Vector2(box.end.x - 78.0, top + 10.0), 3, _c("slate"), _c("desk")) != Vector2.ZERO:
			pass
		elif not rel.is_empty() and ResourceLoader.exists(pack.dir + rel):
			var por := pack.texture(rel)
			var at := GameView.snap(Vector2(box.end.x - 12.0 - por.get_width(), top + 12.0))
			AUi.panel(self, Rect2(at, por.get_size()).grow(2.0 * AUi.PX), _c("ink"), _c("desk"), _c("ink"))
			draw_texture(por, at)
	# Phase 1c (the gate's fifth round: "a blank black box"): the tray has a heading and a slot
	# per place (26 x 26 pixels, two rows), an item's icon in its slot; with no item yet a line
	# says so.
	var with_icon := 0
	for it in sim.build.items:
		if not str(it.visual.get("sprite", "")).is_empty():
			with_icon += 1
	_say(_small, SMALL_SIZE, tr("UI_SHEET_ITEMS") % with_icon, Vector2(box.position.x + 8, top + 112), AUi.LABEL)
	var tray := AUi.panel(self, Rect2(box.position.x + 8, top + 117, box.size.x - 16, 64.5), _c("ink"), _c("slate"), _c("ink"))
	var per_row := int((tray.size.x * GameView.A_K - 5.0) / 27.0)
	var o := AUi.to_px(tray.position) + Vector2(floorf((tray.size.x * GameView.A_K - per_row * 27.0 + 1.0) / 2.0), 3)
	for j in per_row * 3:
		var sp := Vector2(o.x + (j % per_row) * 27, o.y + (j / per_row) * 27)
		draw_rect(AUi.px_rect(sp.x, sp.y, 26, 26), _c("slate"))
		draw_rect(AUi.px_rect(sp.x + 1, sp.y + 1, 24, 24), _c("night"))
	var k := 0
	for it in sim.build.items:
		var rel: String = it.visual.get("sprite", "")
		if rel.is_empty() or k >= per_row * 3:
			continue
		var icon := pack.texture(rel)
		if icon != null:
			draw_texture(icon, Vector2(o.x + (k % per_row) * 27 + 1, o.y + (k / per_row) * 27 + 1) * AUi.PX)
			k += 1
	if k == 0:
		var none := tr("UI_SHEET_NO_ITEMS")
		var nw := GameView.text_size(_small, none, SMALL_SIZE).x
		var np := AUi.to_px(Vector2((GameView.SIZE.x - nw) / 2.0, tray.position.y + tray.size.y / 2.0 + 3.0))
		draw_rect(AUi.px_rect(np.x - 5, np.y - 9, ceilf(nw * GameView.A_K) + 10, 13), _c("ink"))
		GameView.text(self, _small, np * AUi.PX, none, SMALL_SIZE, AUi.HINT)


## v0.8 achievements page (Mark's sheet D, about 1000): the job title and the total, one
## category at a time (left/right), a scrolling list (up/down: the selected line's description,
## flavor and reward at the bottom), the outfit (C).
func achievement_categories() -> Array:
	var cats: Array = pack.achievement_categories if pack != null and not pack.achievement_categories.is_empty() else [""]
	return cats.filter(func(c): return c == "" or progress == null or progress.category_counts(c).y > 0)


## How many lines the category on screen holds (for the scroll keys).
func ach_count() -> int:
	var cats := achievement_categories()
	return 0 if cats.is_empty() else achievements_in(cats[posmod(ach_cat, cats.size())]).size()


func achievements_in(category: String) -> Array:
	if progress == null:
		return []
	return progress.achievements.filter(func(a): return category == "" or a.get("category", "") == category)


func _achievements_page(box: Rect2, top: float) -> void:
	if progress == null:
		return
	var x := box.position.x + 8
	var title := tr(progress.title_key()) if not progress.title_key().is_empty() else ""
	_say(_small, SMALL_SIZE, tr("UI_ACH_TITLE") % [title, progress.earned.size(), progress.achievements.size()], Vector2(x, top), _c("player"))
	var outfit := str(progress.meta.get("outfit", ""))
	if not progress.outfits().is_empty():
		_say(_small, SMALL_SIZE, tr("UI_ACH_OUTFIT") % (tr("UI_WEAR_" + outfit.to_upper()) if not outfit.is_empty() else tr("UI_ACH_OUTFIT_NONE")),
			Vector2(box.end.x - 8, top), _dim(), true)
	var cats := achievement_categories()
	if cats.is_empty():
		return
	ach_cat = posmod(ach_cat, cats.size())
	var cat: String = cats[ach_cat]
	var cc := progress.category_counts(cat)
	_say_centred(_small, SMALL_SIZE, "<  %s  %d/%d  >" % [tr("ACH_CAT_" + cat.to_upper()), cc.x, cc.y], top + 12, _c("paper"))
	var list := achievements_in(cat)
	if list.is_empty():
		return
	ach_pick = clampi(ach_pick, 0, list.size() - 1)
	var rows := 13
	var first := clampi(ach_pick - rows / 2, 0, maxi(list.size() - rows, 0))
	var y := top + 26
	for k in range(first, mini(first + rows, list.size())):
		var a: Dictionary = list[k]
		var done: bool = progress.earned.has(a["id"])
		var name_ := Progress.text(a, "name")
		if a.get("provisional", false):
			name_ += " " + tr("ACH_PROVISIONAL")
		var line := ("> " if k == ach_pick else "  ") + name_
		var cnt := mini(progress.get_count(a["counter"]), int(a["goal"]))
		var right := tr("UI_ACH_PROGRESS") % [cnt, int(a["goal"])]
		var room := box.size.x - 24.0 - GameView.text_size(_small, right, SMALL_SIZE).x
		while line.length() > 6 and GameView.text_size(_small, line, SMALL_SIZE).x > room:
			line = line.substr(0, line.length() - 2) + "."
		_say(_small, SMALL_SIZE, line, Vector2(x, y), _c("player") if done else (_c("paper") if k == ach_pick else _dim()))
		_say(_small, SMALL_SIZE, right, Vector2(box.end.x - 8, y), _c("uptime-on") if done else _dim(), true)
		y += AUi.row(10)
	# The selected one: what to do, the flavor line and what it gives.
	var sel: Dictionary = list[ach_pick]
	var detail := Progress.text(sel, "desc")
	if sel.has("flavor"):
		detail += "  " + tr(str(sel["flavor"]))
	match Progress.reward(sel):
		"item":
			var it := pack.item(sel["unlocks"])
			if it != null:
				detail += "  " + tr("UI_UNLOCKED") % tr(it.name)
		"cosmetic":
			detail += "  " + tr("UI_ACH_COSMETIC") % tr("UI_WEAR_" + str(sel.get("wear", "")).to_upper())
		_:
			detail += "  " + tr("ACH_CERTIFICATE")
	var lines := _wrap_words(_small, SMALL_SIZE, detail, box.size.x - 16)
	for k in mini(lines.size(), 2):
		_say(_small, SMALL_SIZE, lines[k], Vector2(x, box.end.y - 26 + k * 9), _c("desk"))


## The first screen: a dark panel over the waiting room with the theme's two or three lines of
## lore, the controls of this device (keyboard and mouse in the chosen preset, or touch) as key
## and action columns, and the start prompt.
func _intro() -> void:
	if _small == null or _font == null:
		return
	var w := INTRO_WIDTH - 20.0
	# The lore in the UI face (mixed case reads as story), the controls in the small capitals.
	var lore: Array = []
	var n := pack.count_keys("INTRO_LORE_") if pack != null else 0
	for k in n:
		for line in _wrap_words(_small if GameView.style_a else _font, SMALL_SIZE if GameView.style_a else SMALL_FONT_UI, tr("INTRO_LORE_%d" % k), w):
			lore.append([line, k == n - 1])
	var rows := intro_rows("touch" if touch_on else scheme)
	var key_w := 0.0
	for r in rows:
		key_w = maxf(key_w, GameView.text_size(_small, r[0], SMALL_SIZE).x)
	# v0.5: one line on the budget under the controls (what the slip top right means).
	var money: PackedStringArray = _wrap_words(_small, SMALL_SIZE, tr("UI_BUDGET_EXPLAIN"), w) if pack != null and pack.string_keys.has("UI_BUDGET_EXPLAIN") else PackedStringArray()
	# v0.9 (#60): the game's name on top; (#51) the characters to choose from, under the lore.
	var title := tr("THEME_NAME") if pack != null and pack.string_keys.has("THEME_NAME") else ""
	var chars: Array = pack.meta.get("characters", {}).get("list", []) if pack != null and pick_on_intro else []
	var desc: PackedStringArray = PackedStringArray()
	if not chars.is_empty():
		desc = _wrap_words(_small, SMALL_SIZE, tr(str(chars[clampi(character, 0, chars.size() - 1)].get("desc", ""))), w)
	var char_h := 10.0 + 12.0 + 12.0 + desc.size() * 9.0 + 12.0 if not chars.is_empty() else 0.0
	# Style A (the gate's fourth round): the four heroes stand in the row as busts, the panel
	# is a screen in the menus' bezel with the HUD hidden behind it, and the gaps are tighter
	# so it all fits with a margin.
	var a := GameView.style_a
	var busts := a and not chars.is_empty() and AUi.figures(pack) != null
	if a and not chars.is_empty():
		char_h += (14.0 if busts else 0.0) - 2.0
	# The panel grows with its text and sits in the middle of the room.
	# (style A: the big face is a quarter taller; the panel is as tall as the screen allows, so the lines keep their 16 pixels)
	var lore_step := 9.75 if GameView.style_a else 12.0
	var h := (16.0 if not title.is_empty() else 0.0) + 15.0 + lore.size() * lore_step + char_h + (17.0 if a else 22.0) + rows.size() * (9.0 if a else 10.0) + (16.0 if a else 24.0) + (money.size() * 9.0 + 4.0 if not money.is_empty() else 0.0)
	var box := Rect2(floorf((GameView.SIZE.x - INTRO_WIDTH) / 2.0), floorf(BAND + (GameView.SIZE.y - BAND - h) / 2.0), INTRO_WIDTH, h)
	if a:
		box.position.y = floorf((GameView.SIZE.y - h) / 2.0)
		draw_rect(Rect2(Vector2.ZERO, Vector2(GameView.SIZE)), AUi.DEEP)
		var iscr := AUi.bezel(self, box, _c("night"), _c("slate"))
		if not title.is_empty():
			AUi.title_bar(self, iscr, 20.25)
	else:
		_plate(box, Color(_c("night"), 0.94), _c("slate"))
	var x := box.position.x + 10.0
	var y := box.position.y + 15.0
	if not title.is_empty():
		_say_centred(_font, SMALL_FONT_UI, title, y, _c("player"))
		y += AUi.row(16.0)
	for l in lore:
		if GameView.style_a:
			_say(_small, SMALL_SIZE, l[0], Vector2(x, y - 2.0), _c("player") if l[1] else _c("paper"))
		else:
			_say(_font, SMALL_FONT_UI, l[0], Vector2(x, y), _c("player") if l[1] else _c("paper"))
		y += lore_step
	_char_rects.clear()
	if not chars.is_empty():
		AUi.fill(self, Rect2(x, y - 3.0, w, 1), _c("slate"))
		y += AUi.row(8.0 if a else 10.0)
		_say(_small, SMALL_SIZE, tr("UI_CHARACTER"), Vector2(x, y), AUi.LABEL if a else _c("wall"))
		y += 12.0
		var cell := w / chars.size()
		for k in chars.size():
			var on := k == character
			var label := "%s %d %s" % [">" if on else " ", k + 1, tr(str(chars[k].get("name", "")))]
			var at := Vector2(x + k * cell, y)
			if busts:
				# (the bust in an orange frame when it is the chosen one, the name beside it)
				AUi.bust(self, pack, chars[k], at + Vector2(0, -8.0), 1, _c("slate") if on else _c("ink"), _c("player") if on else _c("slate"))
				_say(_small, SMALL_SIZE, "%d %s" % [k + 1, tr(str(chars[k].get("name", "")))], at + Vector2(28.0, 6.0), _c("player") if on else _c("desk"))
				_char_rects.append(Rect2(at.x, at.y - 10.0, cell, 26.0))
				continue
			_say(_small, SMALL_SIZE, label, at, _c("player") if on else _c("desk"))
			# Generous tap targets: the whole cell, a line above and below the name.
			_char_rects.append(Rect2(at.x, at.y - 12.0, cell, 18.0))
		y += AUi.row(26.0 if busts else 12.0)
		for line in desc:
			_say(_small, SMALL_SIZE, line, Vector2(x, y), _c("paper"))
			y += 9.0
		_say(_small, SMALL_SIZE, tr("UI_CHARACTER_TOUCH" if touch_on else "UI_CHARACTER_KEYS"), Vector2(x, y + 1.0), _dim())
		y += 12.0
	AUi.fill(self, Rect2(x, y - 3.0, w, 1), _c("slate"))
	y += AUi.row(8.0 if a else 10.0)
	_say(_small, SMALL_SIZE, tr("UI_CONTROLS"), Vector2(x, y), AUi.LABEL if a else _c("wall"))
	y += 9.0 if a else 12.0
	for r in rows:
		_say(_small, SMALL_SIZE, r[0], Vector2(x, y), _c("desk"))
		_say(_small, SMALL_SIZE, r[1], Vector2(x + key_w + 10.0, y), _c("paper"))
		y += AUi.row(9.0 if GameView.style_a else 10.0)
	if not money.is_empty():
		y += AUi.row(4.0)
		for line in money:
			_say(_small, SMALL_SIZE, line, Vector2(x, y), _c("uptime-on"))
			y += 9.0
	_say_centred(_font, FONT_SIZE, tr("UI_START_TOUCH" if touch_on else "UI_START"), box.end.y - 6.0, _c("player"))


## v0.9 (#51): the character whose name is at `p` on the first screen, or -1.
func character_at(p: Vector2) -> int:
	if not waiting:
		return -1
	for k in _char_rects.size():
		if _char_rects[k].has_point(p):
			return k
	return -1


## The first screen's control rows for `device` (a preset of main.gd SCHEMES, or "touch"):
## [key, action] pairs from the UI_INTRO_<DEVICE>_<n> strings, each "KEY: action".
static func intro_rows(device: String) -> Array:
	var prefix: String = INTRO_ROWS.get(device, INTRO_ROWS["mouse"])
	var rows: Array = []
	while true:
		var key := "%s%d" % [prefix, rows.size()]
		var text := TranslationServer.translate(key)
		if text == key:
			break
		var cut := text.find(": ")
		rows.append([text.substr(0, cut), text.substr(cut + 2)] if cut > 0 else ["", text])
	return rows


## The options menu: a dark panel with the title, the two control presets and the two languages
## (the chosen ones marked and in the player's orange) and the keys. The language heading is in
## both languages, so it can be found in either.
## Style A's settings (the gate's fourth round: "a plain text list"): rows from the left as in
## the pause menu, the row in focus on the amber bar, a box per choice (filled when it is the
## one in use), the two volumes as ten blocks, the headings small over their rows.
const BOX_OFF: Array[String] = ["ooooooooo", "o.......o", "o.......o", "o.......o", "o.......o", "o.......o", "o.......o", "o.......o", "ooooooooo"]
const BOX_ON: Array[String] = ["ooooooooo", "o.......o", "o.xxxxx.o", "o.xxxxx.o", "o.xxxxx.o", "o.xxxxx.o", "o.xxxxx.o", "o.......o", "ooooooooo"]
## Phase 1c (the gate's fifth round: "right half unused"): two columns in a lower panel. Left
## the two control presets and the two languages, right the two volumes, the attack hints and
## the way back to the main menu; a label that is wider than its column wraps.
const OPTIONS_PANEL_A := Rect2(40, 26, 400, 221)
const OPTION_LINE_A := 13.0


## Style A's settings rows, in OPTION_Y order: {x, y (the first baseline), lines, rect, head
## (a string key or ""), head_y}.
func _options_rows_a() -> Array:
	var box := OPTIONS_PANEL_A
	var xl := box.position.x + 22.0
	var xr := box.position.x + 236.0
	var wl := xr - 12.0 - xl - 14.0
	var wr := box.end.x - 12.0 - xr - 14.0
	var labels: Array = []
	for id in OPTION_KEYS:
		labels.append(tr(OPTION_KEYS[id]))
	for id in LOCALE_KEYS:
		labels.append(tr(LOCALE_KEYS[id]))
	labels.append("")
	labels.append("")
	labels.append(tr("UI_HINTS_ON" if hints else "UI_HINTS_OFF"))
	labels.append(tr("UI_OPTIONS_TO_TITLE_TOUCH" if touch_on else "UI_OPTIONS_TO_TITLE"))
	var heads := {0: "UI_CONTROLS", 2: "UI_LANGUAGE", 4: "UI_MUSIC", 5: "UI_SFX"}
	var out: Array = []
	var y := box.position.y + 41.0
	for k in labels.size():
		var left := k < 4
		if k == 4:
			y = box.position.y + 41.0
		var x := xl if left else xr
		var w := wl if left else wr
		var head_y := -1.0
		if heads.has(k):
			# (a heading: a little more air over it when it is not the column's first)
			if k != 0 and k != 4:
				y += AUi.row(2.0)
			head_y = y
			y += AUi.row(17.0)
		elif k >= 6:
			y += AUi.row(5.0)
		var lines := _wrap_words(_font, SMALL_FONT_UI, str(labels[k]), w) if not str(labels[k]).is_empty() else PackedStringArray([""])
		if lines.size() > 1 and str(labels[k]).count(": ") == 1:
			# (a "name: state" label that does not fit breaks after its colon, never mid-state)
			var cut := str(labels[k]).find(": ")
			lines = PackedStringArray([str(labels[k]).substr(0, cut + 1), str(labels[k]).substr(cut + 2)])
		var h := lines.size() * OPTION_LINE_A
		out.append({"x": x, "y": y, "lines": lines, "head": heads.get(k, ""), "head_y": head_y,
			"rect": Rect2(x - 8.0, y - 13.5, w + 14.0 + 12.0, h + 5.0)})
		y += h + (4.0 if k >= 2 and left else 6.0)
	return out


func _options_a(_box: Rect2) -> void:
	var box := OPTIONS_PANEL_A
	AUi.title_bar(self, AUi.bezel(self, box.grow(2.0), _c("night"), _c("slate"), true), 22.0)
	var rows := _options_rows_a()
	if option_focus >= 0 and option_focus < rows.size():
		var bar := AUi.snap(rows[option_focus]["rect"])
		draw_rect(bar, AUi.PICK)
		draw_rect(Rect2(bar.position, Vector2(3.0 * AUi.PX, bar.size.y)), _c("player"))
	_say(_font, FONT_SIZE, tr("UI_OPTIONS"), Vector2(box.position.x + 22.0, box.position.y + 19.0), _c("player"))
	# (a rule between the two columns)
	AUi.fill(self, Rect2(box.position.x + 226.0, box.position.y + 35.0, 1, 136), _c("slate"))
	var on_of := [scheme == OPTION_KEYS.keys()[0], scheme == OPTION_KEYS.keys()[1],
		TranslationServer.get_locale().begins_with(LOCALE_KEYS.keys()[0]), TranslationServer.get_locale().begins_with(LOCALE_KEYS.keys()[1]),
		false, false, hints, false]
	var vols := [[music_volume, music_muted or music_volume <= 0, "UI_MUSIC_OFF"], [sfx_volume, sfx_muted or sfx_volume <= 0, "UI_SFX_OFF"]]
	for k in rows.size():
		var r: Dictionary = rows[k]
		var x: float = r["x"]
		var y: float = r["y"]
		if not str(r["head"]).is_empty():
			_say(_small, SMALL_SIZE, tr(str(r["head"])), Vector2(x, r["head_y"]), AUi.LABEL)
		if k == 4 or k == 5:
			var v: Array = vols[k - 4]
			var off: bool = v[1]
			var o := AUi.to_px(Vector2(x, y)) - Vector2(0, 11)
			for b in 10:
				draw_rect(AUi.px_rect(o.x + b * 11, o.y, 9, 10), _c("ink"))
				draw_rect(AUi.px_rect(o.x + b * 11 + 1, o.y + 1, 7, 8), _c("player") if not off and b < int(v[0]) else _c("uptime-off"))
			# (the string's wide gaps closed up, so it ends inside the screen)
			var vt: String = tr(v[2]) if off else tr("UI_MUSIC_VOLUME") % (int(v[0]) * 10)
			while vt.contains("  "):
				vt = vt.replace("  ", " ")
			_say(_font, FONT_SIZE, vt, Vector2(box.end.x - 12.0, y), AUi.OFF if off else _c("player"), true)
			continue
		if k == 7 and not title_line:
			continue
		var on: bool = on_of[k]
		var col := _c("player") if on else _c("paper")
		if k == 7:
			col = _c("desk")
			AUi.stamp(self, Vector2(x + 1.0, y - 8.0), PackedStringArray(PixelUi.LINE_ICONS["title"]), {"o": col})
		else:
			AUi.stamp(self, Vector2(x, y - 9.0), PackedStringArray(BOX_ON if on else BOX_OFF), {"o": col, "x": col})
		var lines: PackedStringArray = r["lines"]
		for j in lines.size():
			_say(_font, SMALL_FONT_UI, lines[j], Vector2(x + 14.0, y + j * OPTION_LINE_A), col)
	var keys := _wrap(_small, SMALL_SIZE, tr("UI_OPTIONS_KEYS_TOUCH" if touch_on else "UI_OPTIONS_KEYS") + ("" if touch_on else "   " + tr("UI_OPTIONS_KEYS_MUSIC") + "   " + tr("UI_OPTIONS_KEYS_SFX") + "   " + tr("UI_OPTIONS_KEYS_HINTS")), box.size.x - 24.0)
	AUi.fill(self, Rect2(box.position.x + 12.0, box.end.y - 15.0 - keys.size() * 10.0, box.size.x - 24.0, 1), _c("slate"))
	for j in keys.size():
		_say_centred(_small, SMALL_SIZE, keys[j], box.end.y - 9.0 - (keys.size() - 1 - j) * 10.0, AUi.HINT)


func _options() -> void:
	var box := OPTIONS_PANEL
	if GameView.style_a:
		AUi.veil(self, Rect2(Vector2.ZERO, Vector2(GameView.SIZE)), Color(_c("ink"), 0.72))
		_options_a(box)
		return
	AUi.veil(self, Rect2(0, BAND, GameView.SIZE.x, GameView.SIZE.y - BAND), Color(_c("ink"), 0.7))
	if GameView.style_a:
		AUi.bezel(self, box.grow(2.0), _c("night"), _c("slate"), true)
	else:
		draw_rect(box, _c("night"))
		draw_rect(box, _c("slate"), false, 1.0)
	if option_focus >= 0 and option_focus < OPTION_Y.size():
		var fy: float = OPTION_Y[option_focus]
		AUi.fill(self, Rect2(box.position.x + 20, fy - 14, box.size.x - 40, 18), AUi.PICK if GameView.style_a else Color(_c("player"), 0.18))
		AUi.fill(self, Rect2(box.position.x + 20, fy - 14, 3, 18), _c("player"))
	_plated(_font, FONT_SIZE, tr("UI_OPTIONS"), box.position.y + 18.0, false)
	_plated(_small, SMALL_SIZE, tr("UI_CONTROLS"), OPTION_Y[0] - 18.0, false)
	var k := 0
	for id in OPTION_KEYS:
		var on: bool = id == scheme
		var text := "%s %d  %s" % [">" if on else " ", k + 1, tr(OPTION_KEYS[id])]
		_say_centred(_font, FONT_SIZE, text, OPTION_Y[k], _c("player") if on else _c("wall"))
		k += 1
	_plated(_small, SMALL_SIZE, tr("UI_LANGUAGE"), OPTION_Y[2] - 18.0, false)
	for id in LOCALE_KEYS:
		var on: bool = TranslationServer.get_locale().begins_with(id)
		var text := "%s %d  %s" % [">" if on else " ", k + 1, tr(LOCALE_KEYS[id])]
		_say_centred(_font, FONT_SIZE, text, OPTION_Y[k], _c("player") if on else _c("wall"))
		k += 1
	# v0.8 music: the volume in steps of 10 %, or off.
	_plated(_small, SMALL_SIZE, tr("UI_MUSIC"), OPTION_Y[4] - 18.0, false)
	var off := music_muted or music_volume <= 0
	var vol := tr("UI_MUSIC_OFF") if off else tr("UI_MUSIC_VOLUME") % (music_volume * 10)
	_say_centred(_font, FONT_SIZE, vol, OPTION_Y[4], _c("wall") if off else _c("player"))
	# v0.11 the sound effects, the same way.
	_plated(_small, SMALL_SIZE, tr("UI_SFX"), OPTION_Y[5] - 18.0, false)
	var sfx_off := sfx_muted or sfx_volume <= 0
	var svol := tr("UI_SFX_OFF") if sfx_off else tr("UI_MUSIC_VOLUME") % (sfx_volume * 10)
	_say_centred(_font, FONT_SIZE, svol, OPTION_Y[5], _c("wall") if sfx_off else _c("player"))
	# v0.12 accessibility: the drawn attack hints, off by default (learn the poses and sounds).
	_say_centred(_font, SMALL_FONT_UI, tr("UI_HINTS_ON" if hints else "UI_HINTS_OFF"), OPTION_Y[6], _c("player") if hints else _c("wall"))
	# v0.12: back to the main menu, from a run that came from it.
	if title_line:
		_say_centred(_font, SMALL_FONT_UI, tr("UI_OPTIONS_TO_TITLE_TOUCH" if touch_on else "UI_OPTIONS_TO_TITLE"), OPTION_Y[7], _c("desk"))
	var keys := _wrap(_small, SMALL_SIZE, tr("UI_OPTIONS_KEYS_TOUCH" if touch_on else "UI_OPTIONS_KEYS") + ("" if touch_on else "   " + tr("UI_OPTIONS_KEYS_MUSIC") + "   " + tr("UI_OPTIONS_KEYS_SFX") + "   " + tr("UI_OPTIONS_KEYS_HINTS")), box.size.x - 16.0)
	for j in keys.size():
		_plated(_small, SMALL_SIZE, keys[j], box.end.y - 8.0 - (keys.size() - 1 - j) * 10.0, false)


func _say_centred(font: Font, font_size: int, text: String, y: float, colour: Color) -> void:
	if font == null:
		return
	var w := GameView.text_size(font, text, font_size).x
	GameView.text(self, font, Vector2(floorf((GameView.SIZE.x - w) / 2.0), y), text, font_size, colour)


## Text with its baseline at `at` (right-aligned to `at` when `right`).
func _say(font: Font, font_size: int, text: String, at: Vector2, colour: Color, right := false) -> void:
	if font == null or text.is_empty():
		return
	var x := at.x
	if right:
		x -= GameView.text_size(font, text, font_size).x
	GameView.text(self, font, Vector2(floorf(x), at.y), text, font_size, colour)


## Splits a hint ("a   b   c", groups separated by three spaces) into lines that fit `width`.
func _wrap(font: Font, font_size: int, text: String, width: float) -> PackedStringArray:
	var out := PackedStringArray()
	if font == null:
		return out
	var line := ""
	for part in text.split("   ", false):
		var t := part if line.is_empty() else line + "   " + part
		if not line.is_empty() and GameView.text_size(font, t, font_size).x > width:
			out.append(line)
			line = part
		else:
			line = t
	if not line.is_empty():
		out.append(line)
	return out


## Centred text on an ink plate, baseline at y.
func _plated(font: Font, font_size: int, text: String, y: float, plate := true, words := true) -> void:
	if font == null:
		return
	var w := GameView.text_size(font, text, font_size).x
	var x := floorf((GameView.SIZE.x - w) / 2.0)
	var asc := ceilf(GameView.ascent(font, font_size))
	if plate:
		_text_plate(Rect2(x - 3, y - asc - 1, ceilf(w) + 6, asc + 4), Vector2(x, y), w, 4, int(round((asc + 1.0) * GameView.A_K)), 4, Color(_c("ink"), 0.85))
	if words:
		GameView.text(self, font, Vector2(x, y), text, font_size, _c("paper"))


func _text(font: Font, key: String, at: Vector2, colour: Color) -> void:
	if font != null:
		GameView.text(self, font, at, tr(key), SMALL_SIZE, colour)


## A firewall shield, 7x8 pixels: filled when up, hollow when there is none.
func _shield(at: Vector2, up: bool) -> void:
	var rows := [[0, 7], [0, 7], [0, 7], [0, 7], [1, 5], [1, 5], [2, 3], [3, 1]]
	for y in rows.size():
		var x0: int = rows[y][0]
		var w: int = rows[y][1]
		if up:
			AUi.fill(self, Rect2(at + Vector2(x0, y), Vector2(w, 1)), _c("firewall"))
		else:
			AUi.fill(self, Rect2(at + Vector2(x0, y), Vector2(1, 1)), _c("uptime-off"))
			AUi.fill(self, Rect2(at + Vector2(x0 + w - 1, y), Vector2(1, 1)), _c("uptime-off"))
			if y == 0:
				AUi.fill(self, Rect2(at, Vector2(7, 1)), _c("uptime-off"))
	if up:
		AUi.fill(self, Rect2(at + Vector2(1, 1), Vector2(5, 1)), Color(_c("firewall")).lightened(0.4))
		AUi.fill(self, Rect2(at + Vector2(3, 1), Vector2(1, 5)), Color(_c("firewall")).darkened(0.35))


## The cloud invoice: a paper slip in the band's right end with a torn bottom edge, the label
## and the amount in fixed-width digit cells (tabular, so digits do not jump).
func _invoice() -> void:
	var x := SLIP_X
	var w := 115.0
	var h := _slip_height()
	if GameView.style_a:
		_invoice_a()
		return
	if GameView.style_a:
		# Style A: the slip on the buffer's pixels: paper in a one-pixel ink line, its torn
		# bottom edge two-pixel teeth, a grey pixel row where it comes out of the band's top.
		var sx := AUi.to_px(Vector2(x, 0)).x
		var sw := AUi.to_px(Vector2(x + w, 0)).x - sx
		var sh := AUi.to_px(Vector2(0, h)).y
		draw_rect(AUi.px_rect(sx - 1, 0, sw + 2, sh + 1), _c("ink"))
		draw_rect(AUi.px_rect(sx, 0, sw, sh - 1), _c("paper"))
		var k := 0
		while k < sw:
			draw_rect(AUi.px_rect(sx + k, sh - 1, minf(2, sw - k), 1), _c("paper"))
			k += 4
		draw_rect(AUi.px_rect(sx, 0, sw, 1), AUi.PAPER_SHADE)
	else:
		draw_rect(Rect2(x - 1, 0, w + 2, h + 1), _c("ink"))
		draw_rect(Rect2(x, 0, w, h), _c("paper"))
		for k in int(w / 2):
			var dy := 1 if k % 2 == 0 else 0
			draw_rect(Rect2(x + k * 2, h - dy, 2, 1 + dy), _c("ink"))
		draw_rect(Rect2(x, 0, w, 1), Color(_c("paper")).darkened(0.12))
	# v0.5 (Mark: "Ik weet nog steeds niet wat monthly usage is"): the slip shows the budget, the
	# money of the run. While a fight runs, the room bonus shows under it, shrinking as the AI's
	# usage eats it (fast is rich). Under it the run's AI bill, red while it runs: the bill that
	# grows the final boss, so it is always in sight (it left the slip in v0.5 as "monthly usage").
	_text(_small, "UI_BUDGET_LABEL", Vector2(x + 4, 7), _c("ink"))
	if touch_on and GameView.style_a:
		var px := AUi.to_px(Vector2(x + w, 0)).x - 20.0
		draw_rect(AUi.px_rect(px, 0, 16, 10), _c("ink"))
		draw_rect(AUi.px_rect(px + 4, 2, 3, 6), _c("paper"))
		draw_rect(AUi.px_rect(px + 9, 2, 3, 6), _c("paper"))
	elif touch_on:
		# v0.17 on touch the slip is the pause button (the pause menu, with the settings in it): a
		# pause sign in its top right corner.
		draw_rect(Rect2(x + w - 15, 0, 12, 7), _c("ink"))
		draw_rect(Rect2(x + w - 12, 1, 2, 5), _c("paper"))
		draw_rect(Rect2(x + w - 8, 1, 2, 5), _c("paper"))
	if _font == null:
		return
	var bonus := sim.room_bonus() if not sim.doors_open and sim.enemies.alive_count() > 0 else -1
	if bonus >= 0 and not sim.economy().is_empty():
		_say(_small, SMALL_SIZE, tr("UI_ROOM_BONUS") % str(bonus), Vector2(x + 4, 17), _c("alert") if bonus == 0 else _c("slate"))
	var amount := tr("UI_BUDGET_AMOUNT") % str(sim.budget)
	var cell := ceilf(GameView.text_size(_font, "0", SMALL_FONT_UI).x)
	if GameView.style_a:
		# (a digit cell in whole buffer pixels, so the digits stand evenly)
		cell = ceilf(GameView.text_size(_font, "0", SMALL_FONT_UI).x * GameView.A_K - 0.01) * AUi.PX
	var cx := x + w - 3 - amount.length() * cell
	if GameView.style_a:
		cx = GameView.snap(Vector2(cx, 0)).x
	for ch in amount:
		var cw := GameView.text_size(_font, ch, SMALL_FONT_UI).x
		var inset := floorf((cell - cw) * GameView.A_K / 2.0) * AUi.PX if GameView.style_a else floorf((cell - cw) / 2.0)
		GameView.text(self, _font, Vector2(cx + inset, 18), ch, SMALL_FONT_UI, _c("ink"))
		cx += cell
	if _bill_line():
		var ticking := not sim.doors_open and not sim.player_dead and sim.enemies.alive_count() > 0
		var ink := _c("alert") if ticking else _c("ink")
		AUi.fill(self, Rect2(x + 4, 20, w - 8, 1), AUi.PAPER_EDGE if GameView.style_a else Color(_c("paper")).darkened(0.25))
		_text(_small, "UI_AI_BILL", Vector2(x + 4, 28), ink)
		_say(_small, SMALL_SIZE, money(sim.invoice), Vector2(x + w - 3, 28), ink, true)


## Style A, phase 1c: the slip docked in the band (the gate's fifth round: hanging under the
## band it hid the back wall's printer and cut the menus' frames). 153 x 23 pixels of the
## office's paper: at the right the budget in the big face, at the left two small rows: the label
## (while a room's bonus runs, the bonus in its place) and under it the AI bill.
func _invoice_a() -> void:
	var sx := AUi.to_px(Vector2(SLIP_X, 0)).x
	var sw := AUi.to_px(Vector2(SLIP_X + 115.0, 0)).x - sx
	draw_rect(AUi.px_rect(sx - 1, 0, sw + 2, 23), _c("ink"))
	draw_rect(AUi.px_rect(sx, 0, sw, 22), AUi.FILE_SHEET)
	draw_rect(AUi.px_rect(sx, 0, sw, 1), AUi.BEZEL)
	# Round 2 (the gate: the slip's toothed edge read as cutting the picture on the wall under
	# it): the slip ends on a straight ink line inside the band, and the band's own bottom line
	# runs on under it: one straight edge. The tear is a row of perforation dots on the paper.
	var k := 1
	while k < sw - 1:
		draw_rect(AUi.px_rect(sx + k, 20, 2, 1), AUi.PAPER_EDGE)
		k += 4
	if _font == null or _small == null:
		return
	var bonus := sim.room_bonus() if not sim.doors_open and sim.enemies.alive_count() > 0 and not sim.economy().is_empty() else -1
	var bill := _bill_line()
	var right := sx + sw - 4.0
	if touch_on:
		# (on touch the slip is the pause button: a pause sign at its right end)
		draw_rect(AUi.px_rect(sx + sw - 19, 4, 15, 14), _c("ink"))
		draw_rect(AUi.px_rect(sx + sw - 15, 7, 3, 8), AUi.FILE_SHEET)
		draw_rect(AUi.px_rect(sx + sw - 10, 7, 3, 8), AUi.FILE_SHEET)
		right -= 19.0
	# The budget in fixed digit cells (tabular, so the digits do not jump), in the middle of
	# the slip's height.
	var amount := tr("UI_BUDGET_AMOUNT") % str(sim.budget)
	var cell := ceilf(GameView.text_size(_font, "0", SMALL_FONT_UI).x * GameView.A_K - 0.01)
	var cx := right - amount.length() * cell
	for ch in amount:
		var cw := GameView.text_size(_font, ch, SMALL_FONT_UI).x * GameView.A_K
		GameView.text(self, _font, Vector2(cx + floorf((cell - cw) / 2.0), 16.0) * AUi.PX, ch, SMALL_FONT_UI, _c("ink"))
		cx += cell
	var first := tr("UI_BUDGET_LABEL")
	var first_col := _c("ink")
	if bonus >= 0:
		first = tr("UI_ROOM_BONUS") % str(bonus)
		# (the alert red is too pale on the paper: its dark step)
		first_col = Color("#9E2A36") if bonus == 0 else _c("slate")
	GameView.text(self, _small, Vector2(sx + 4.0, 9.0 if bill else 14.0) * AUi.PX, first, SMALL_SIZE, first_col)
	if bill:
		var ticking := not sim.doors_open and not sim.player_dead and sim.enemies.alive_count() > 0
		GameView.text(self, _small, Vector2(sx + 4.0, 18.0) * AUi.PX, tr("UI_AI_BILL") + " " + money(sim.invoice), SMALL_SIZE, Color("#9E2A36") if ticking else _c("ink"))


## The slip is one line taller when the floor bills the AI's usage (the AI bill line), in play
## only: the first screen, the options, the menu and the end-of-run card draw over the room from
## the band down, so under them the slip keeps its one-line height (the bill shows again once
## they close).
func _slip_height() -> float:
	if GameView.style_a:
		# (docked in the band: never under it)
		return float(BAND) - 1.0
	return 31.0 if _bill_line() else 21.0


func _bill_line() -> bool:
	return sim != null and sim.token_rate > 0.0 and not waiting and not options_open and menu_page < 0 and not _shift_over


## The bottom of the slip in game pixels, for the touch options zone (game/touch_controls.gd
## zone_at; main.gd passes it at the moment of the touch).
func slip_bottom() -> float:
	return _slip_height() + 1.0


## Euros with two decimals and the locale's decimal mark (NL: comma), from the string table.
func money(v: float) -> String:
	return tr("UI_INVOICE_AMOUNT") % _money(v)


func _money(v: float) -> String:
	var s := "%.2f" % v
	return s.replace(".", tr("UI_DECIMAL_MARK"))


## Lore phase 4: centred text at height `y` (game pixels).
func _centred_text(font: Font, size: int, text: String, y: float, col: Color) -> void:
	if font == null:
		return
	var tw := GameView.text_size(font, text, size).x
	_say(font, size, text, Vector2(floorf((GameView.SIZE.x - tw) / 2.0), y), col)


## Lore phase 4: the Hold Queue's sign on the back wall: "You are number N in the queue" (N rooms
## between you and the boss), "You are next" at 1, and in the boss room "Connecting you now".
func _queue_sign() -> void:
	if queue_n < 0 or _small == null:
		return
	# (round 3: never together with a ticker plate: the sign waits until the banner has gone)
	if _intro_time > 0.0 or _banner_time > 0.0 or _toast_time > 0.0:
		return
	# Round 4: the "now serving" board when the theme has it: the number being served (your ticket
	# less the rooms still between you and the boss) over your place in the queue.
	if now_serving_tex != null:
		_now_serving()
		return
	var key := "QUEUE_NOW" if queue_n == 0 else ("QUEUE_NEXT" if queue_n == 1 else "QUEUE_NUMBER")
	var text := tr(key) % queue_n if key == "QUEUE_NUMBER" else tr(key)
	var tw := GameView.text_size(_small, text, SMALL_SIZE).x
	var w := maxf(72.0, ceilf(tw) + 12.0)
	var at := QUEUE_SIGN_AT
	if queue_sign_tex != null and tw + 12.0 <= queue_sign_tex.get_width():
		AUi.tex(self, queue_sign_tex, at)
		w = queue_sign_tex.get_width()
	else:
		AUi.fill(self, Rect2(at, Vector2(w, 14)).grow(1.0), _c("desk"))
		AUi.fill(self, Rect2(at, Vector2(w, 14)), Color("#0E1A12"))
	var blink := queue_n == 1 and (Time.get_ticks_msec() / 500) % 2 == 0
	# (the sign's blank panel: x 4-67, y 7-18 of props/queue-sign.png)
	_say(_small, SMALL_SIZE, text, Vector2(floorf(at.x + (w - tw) / 2.0), at.y + (14.0 if queue_sign_tex != null else 10.0)), Color("#9DFFB2") if not blink else Color("#E9FFE9"))



func _now_serving() -> void:
	var at := QUEUE_SIGN_AT
	AUi.tex(self, now_serving_tex, at)
	var lines := [tr("QUEUE_SERVING") % (QUEUE_TICKET - queue_n), tr("QUEUE_NEXT") if queue_n == 1 else tr("QUEUE_NUMBER") % queue_n]
	var rects := [SERVING_TOP, SERVING_BOTTOM]
	var blink := queue_n == 1 and (Time.get_ticks_msec() / 500) % 2 == 0
	for k in 2:
		var r: Rect2 = rects[k]
		var tw := GameView.text_size(_small, lines[k], SMALL_SIZE).x
		var col := Color("#FFC36A") if k == 0 else (Color("#E9FFE9") if blink else Color("#9DFFB2"))
		_say(_small, SMALL_SIZE, lines[k], Vector2(floorf(at.x + r.position.x + (r.size.x - tw) / 2.0), at.y + r.position.y + 8.0), col)



## Azathoth round 3: a boss (rank 2) is in the room.
func _boss_up() -> bool:
	if sim == null:
		return false
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
			return true
	return false



## Lore phase 4: off. Black, nothing, then the question.
func _power_overlay() -> void:
	AUi.fill(self, Rect2(Vector2.ZERO, Vector2(GameView.SIZE)), Color(0, 0, 0, 1))
	if power_state == 2:
		var blink := int(power_t * 2.0) % 2 == 0
		_centred_text(_font, FONT_SIZE, tr("FINALE_ON") + (" _" if blink else "  "), 136.0, _c("paper"))
		if power_t >= 10.0:
			_centred_text(_small, SMALL_SIZE, tr("FINALE_INTERCOM"), 160.0, _c("wall"))
