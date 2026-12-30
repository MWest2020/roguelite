extends Node2D
## M1 game scene: one room of the Core with Theme B's data and art. Twin-stick input in one of
## two control presets (SCHEMES, chosen in the options menu: O or Esc) feeds CoreSim one fixed
## tick per physics frame; this script only reads its arrays to draw. Shots go in 8 directions
## (spec §2); the gamepad is the same in both presets (left stick moves, right stick shoots).
##
## Command line (after `--`): --seed=XXXXXXXX --items=id,id,... --bot --locale=nl|en --controls=mouse|classic
## --waves=5,6 --god --frames=N --screenshot=path.png (render N ticks with the bot, save a frame at 4x, quit)
## --stress=N (with --screenshot: N enemy shots around the player shortly before the capture, for the
## readability check of style guide §3). --show-options (with --screenshot: the options menu over the frame).
## --show-intro[=touch] (with --screenshot: the first screen, the explainer the game waits on).
## --address=?floor=N&seed=CODE (v0.17: the Web address's query on a desktop, to try a preview start).
## --floor=N (start on floor N), --boom (with --screenshot or --record: a computer bursts just before the end).
## --hold-fire (v0.11, with --screenshot: the bot never shoots, so the colleagues' tells show).
## --barks-often (v0.15j, preview clips: the colleagues' one- or two-word lines every 4-6 s instead
## of every 18-32 s, so a short clip shows a few).
## --hints (v0.12: the drawn attack hints of the accessibility option, for this run).
## --senior=T (v0.14, screenshots: the Super Senior bar full, the next transformation tier T).
## --boss-hp=F (art pass: the room's boss starts at that share of its hit points), --boss-free=T
## (it is freed after T ticks): a late phase or the finale without the whole fight.
## --stand (v0.15f, with --bot: the player stands still at the start, for stills of the forms).
## --transform (v0.15b, with --senior=T: transformed at tier T from the first tick, for good; the
## bot stands still and holds fire, for a still of the character's form).
## --audio (v0.15c, with --bot: the music and sound effects play at their defaults, for the preview
## clips of tools/preview/capture.sh; docs/how-to/polish-previews.md).
## v0.12 the start flow (title, personnel files, main menu; game/title_menu.gd) shows on a normal
## start only: never for --bot, --screenshot, a test (no_settings) or --no-title. With
## --screenshot, --show-title, --show-slots, --show-confirm, --show-menu (bare: the main menu),
## --show-chars, --show-seed (v0.17 the seed screen) and --show-challenges draw that screen (with example files) over the frame; v0.17
## --show-credits the credits, --show-pause[=title|restart|touch|touch-button|touch-held] the pause menu.
## The Core works in world units; everything here is drawn on the 480x270 game grid (GameView).
## `config` can be set by a test before the node enters the tree instead.

const THEME_ID := "b_helpdesk"
const UI_STRINGS := "res://game/i18n/ui.csv"
## One wave per room since v0.2 (Mark's playtest of 4 Dec 2026: "Rooms 1 wave. werkt beter");
## two waves of 6 and 8 before. The default: the game takes the balance file's
## [rooms] wave_size (Balance.waves(), the same 12 unless Mark changes it).
const WAVES := [12]
## Seconds from "system down" to the restart of the same seed (2.0 before the tempo pass).
const RESTART_SECONDS := 1.0
## Game pixels from a character's body centre (the Core's position) down to its feet: the
## collision circle sits on the waist and lower torso of a 42-50 px sprite.
const FEET := 18
## v0.17 round 4: 21 (was 16): the redrawn players are taller, the hitbox sits on the belly.
const PLAYER_FEET := 21
## Ticks per walk-cycle frame (8 before the tempo pass: faster feet for the faster walk).
const WALK_TICKS := 6
## v0.15r: an enemy that stands still stops walking and breathes (a 1-pixel rise every IDLE_BOB
## ticks, phased per enemy); a hit squashes it and knocks it back a little for HIT_TICKS; a freed
## colleague switches off like an old screen (a white flash, then it collapses to a line and a dot)
## in FREED_SECONDS (a boss in FREED_BOSS).
const IDLE_BOB := 26
const HIT_TICKS := 9
## v0.17 a hit's flash: the rim shader draws a sprite with this modulate flat warm white.
const HIT_FLASH := Color(3.0, 3.0, 3.0)
## v0.17 a freed colleague's walk off, game units per second.
const FREED_WALK := 45.0      # (anim pass round 4: 70 read as a scurry; a dazed colleague shambles off)
## A boss's glitch runs at this share of the colleagues' speed (it takes longer to let go).
const BOSS_GLITCH_RATE := 0.4
## v0.17 hit-stop frames: a hit on the player, a boss or champion freed.
## v0.17 round 4: the player's shots at this opacity (style guide B section 4: 75 % on the old light
## floor; on the dark floor they read dim).
const SHOT_ALPHA := 0.95
const HITSTOP_HURT := 4
const HITSTOP_BIG := 6
const HITSTOP_FREE := 3
const HITSTOP_LAST := 5
## Round 4: a hit in a colleague's opening (its recovery) holds the world this many ticks.
const HITSTOP_PUNISH := 3
const PUNISH_GAP := 20
var _hitstop := 0
var _shake_n := 0
var _punish_tick := -1000
var _last_hit_tick := -1000
const FIRST_HIT_GAP := 10
var _recoil := 0
## v0.17 the tick each colleague's aim lock was last heard (by enemy id).
var _lock_tick := {}
## Round 6: the tick each colleague last turned round (by id).
var _turn_tick := {}
var _player_ghost: Sprite2D
## Round 10: rows in each animated type's sheet (by type index), for the optional rows.
var _anim_rows := {}
## Round 9: each colleague's walk phase (frames walked, by id).
var _walk_phase := {}
## Anim pass: the row each colleague showed last tick (a walk restarts from contact after a stand).
var _walk_row := {}
var _walk_stop := {}
const WALK_RESTART := 6
const STRIDE_UNITS := 7.0
## Round 8: the direction of the last shot that landed on each colleague (by id).
var _hit_dir := {}
var _recoil_dir := Vector2.ZERO
var _small_stop_tick := -100
const FREED_SECONDS := 0.45
const FREED_BOSS := 0.9
const FREED_POOL := 24
## Anim pass round 5: the freed colleague eases from the glitch's look (bright, rimmed, solid) to
## the calm one (lifted, no rim, see-through) over CALM_RAMP s, instead of switching in a tick.
const CALM_RAMP := 0.2
## Anim pass round 5: what a freed colleague dropped (the sheet's `prop` cell, row 11 frame 6)
## lies on the floor where it fell, under every character, until the room changes; at most
## DROP_POOL at once (the oldest goes), a little dimmer than the colleagues (DROP_TINT).
const DROP_CELL := Vector2i(5, 11)
const DROP_POOL := 16
const DROP_TINT := Color(0.94, 0.94, 0.98, 1.0)      # (round 5, Opus: 0.84 melted into the dark floor)
## Anim pass round 5: a held tell covered by a colleague or the player in front of it shows its
## threat contour over the crowd (TELL_GHOSTS at once): the tell is never hidden in a scrum.
const TELL_GHOSTS := 8
const GHOST_TINT := Color(0.42, 0.93, 1.0)
## v0.15q (Mark, 21 Dec 2026: "Death animations, hit animations etc. Dit brengt een game tot leven.
## Niet lopen, bij stilstaan."): standing still, the character breathes and blinks instead of
## holding a walk frame: its `<sprite>-idle.png` (art/chibi-v15q/build.py), 8 frames: 0-3 the
## breath (IDLE_TICKS each), 4-7 the same with the eyes shut (BLINK_TICKS every BLINK_EVERY).
const IDLE_FRAMES := 8
const IDLE_TICKS := 14
const BLINK_EVERY := 197
const BLINK_TICKS := 7
## The worn pieces' frame for the idle breath (the walk strip's frame 1 is the body a row up).
## Anim pass round 5: a worn piece's strip is the player's walk frames and the idle's two breath
## poses (art/v017/wear_remap.py). Since the eight-frame walk (28 Dec 2026) that is ten frames: the
## walk's 0-7, the breath's two poses 8 and 9; the breath frames 0-3 show wear frames 8, 9, 9, 8.
const IDLE_WEAR := [8, 9, 9, 8]
const WEAR_FRAMES := 10
## Control presets (docs/how-to/playtest.md, Mark's mail of 4 Dec 2026):
## "mouse" (default): WASD or the arrow keys move, the held left mouse button shoots towards the
##   pointer;
## "classic": WASD moves, the arrow keys shoot (the held left mouse button shoots too).
## The choice is kept in SETTINGS_PATH (the browser's storage on the Web).
const SCHEMES: Array[String] = ["mouse", "classic"]
const SETTINGS_PATH := "user://settings.cfg"
## v0.11 audio defaults (0-10): the music lower than v0.8's 7 (Mark, 15 Dec 2026: "De muziek mag
## ook zachter"), the sound effects on their own line.
const MUSIC_DEFAULT := 4
const MUSIC_DEFAULT_V8 := 7
## v0.13 (Mark, 16 Dec 2026: "Sounds need to supplement, not be in the foreground"): 5 (was 7).
const SFX_DEFAULT := 5
const SFX_DEFAULT_V11 := 7
## Languages (v0.2.1, Mark's mail of 4 Dec 2026: "language afhankelijk van browser? en
## aanpasbaar?"). The default follows the system language, which on the Web is the browser's
## (navigator.language), English for anything but Dutch; the options menu switches it, and the
## choice is kept in SETTINGS_PATH next to the control preset.
const LOCALES: Array[String] = ["nl", "en"]
const TOUCH := preload("res://game/touch_controls.gd")

var config := {}
var pack: ThemePack
## The look the game is drawn in: "" its own, "a" style A (StartParams.look).
var look_id := ""
var sim: CoreSim
var bot := SimBot.new()
var held: Array[ItemDef] = []
var pal := {}
var ticks := 0
var tick_ms := 0.0

var _room_view: Node2D
var _room_front: Node2D
var _props: Node2D
var _objects: Node2D
var _shots: ProjectileLayer
var _trails: ProjectileLayer
var _enemy_root: Node2D
var _enemy_sprites: Array[Sprite2D] = []
## v0.15r (Mark, 21 Dec 2026: "Death animations, hit animations etc. Dit brengt een game tot leven.
## Niet lopen, bij stilstaan."): where each enemy slot stood last frame (it walks only when it
## moved), and the freed colleagues' last moments: [sprite, seconds left, length, feet, rank].
var _enemy_last := PackedVector2Array()
var _freed_sprites: Array[Sprite2D] = []
var _freed: Array = []
## Anim pass round 5: each freed sprite's own rim material (its rim fades out as it calms down).
var _freed_mats: Array[ShaderMaterial] = []
var _drops: Node2D
var _drop_sprites: Array[Sprite2D] = []
var _drop_next := 0
var _drop_room: Object = null
var _drop_has := {}
var _freed_room: Object = null
var _drop_mid := {}
var _tell_root: Node2D
var _tell_ghosts: Array[Sprite2D] = []
var _held_now: Array[int] = []
## The player's downs in a row on the same seed (the CEO's memo from the second one).
var _down_seed := ""
## v0.15r: the player's own hit reaction (a squash for a few ticks when a hit lands).
var _player_hits := -1
var _player_hurt := 0
var _down_count := 0
var _enemy_textures: Array[Texture2D] = []
var _enemy_frames: Array[int] = []
## Per enemy type: the glow of its possessed teal eyes (additive), or null when the theme has none.
var _glow_textures: Array = []
## v0.17 per type its drawn sheet for this stage (enemies.json `anim`; null: the walk strip and the
## procedural poses), its eye glow and its cell size.
var _anim_textures: Array = []
var _anim_glows: Array = []
## Lore phase 2-3: [stage, type] -> [[below, sheet], ...] sorted by below (anim.phase_sheet, anim.phase_sheets).
## Lore phase 3: per enemy id the pattern phase whose look it shows (it changes under the carpet).
var _shown_phase: Dictionary = {}
var _phase_sheets: Dictionary = {}
var _anim_cells: Array[Vector2i] = []
## v0.17 per type the aim things (a SpriteAtlas per row set, or empty), per slot their sprite and
## the last drawn position; per enemy id its facing [left, tick].
var _aim_atlases: Array = []
var _aim_sprites: Array[Sprite2D] = []
var _enemy_last_anim: Array[Vector2] = []
var _face := {}
## Facing: the dead zone (game units) and the least ticks between two turns.
const FACE_DEAD := 10.0
const FACE_HOLD := 12
## The drawn sheets' eye glow, on top of the theme's strength (their eyes are small).
const ANIM_GLOW := 0.6
## v0.17 round 2: pixels a tell coils back along its line; the least ticks between two hit flashes.
## Round 8: the coil is mostly in the drawn crouch now; the sprite itself slides back only 3 px.
const COIL_PX := 3.0
const FLASH_GAP := 6
## Round 6: the flash of a boss, a champion or a colleague in its windup (silhouette.gdshader reads
## a red between 2.4 and 2.9 as the half-strength flash).
const FLASH_GAP_BIG := 12
const TURN_TICKS := 4
## Round 8: above this speed (units/s) a colleague faces the way it walks.
const WALK_FACE_SPEED := 18.0
const SOFT_FLASH := Color(2.6, 2.6, 2.6)
var _flash_tick := {}
var _shadow_tex: Dictionary = {}
## Pixels from an aim thing's grip to its centre (the aim sheet's cells grip at x 3 of 16).
const AIM_GRIP := 5.0
var _glow_sprites: Array[Sprite2D] = []
var _glow_strength := 0.0
var _light: Node2D
var _fx: Node2D
var _eshot_layers: Array[ProjectileLayer] = []
var _eshot_orient: Array[String] = []
## v0.13 per enemy type, the layer index of each shot shape (theme.json enemyShotLooks).
var _eshot_look: Array[PackedInt32Array] = []
var _player: Sprite2D
## v0.15i the worn tentacle that moves (game/tentacle_view.gd): rises at a colleague, whips out.
var _tentacle: TentacleView = null
## Lore round 3: Azathoth at his own size (game/god_view.gd).
var _god: GodView
## Familiars (v0.3 start), drawn y-sorted with the characters; frames bob on the tick.
var _familiar_sprites: Array[Sprite2D] = []
## v0.14 readable silhouettes: one rim-light material for every character sprite (game/silhouette.gdshader,
## theme.json `silhouette`: stronger on the dark floors).
var _rim_mat: ShaderMaterial
var _player_last := Vector2.ZERO
var _player_walk := 0.0
var _player_back := false
## Anim pass: screen pixels the player covers per walk frame (the drawn stride: a contact to a passing).
const PLAYER_STRIDE := 5.5
## v0.15q: the player stands still (the idle strip shows) and the wearables' frame to match.
var _player_idle := false
## The player's sprite shows the idle strip right now (_apply_character_look), not a walk strip.
var _player_idle_strip := false
var _wear_frame := 0
var _hitbox: Node2D
var _hud: Control
var _touch: Control
var _atlas_cache := {}
var _skin_key := ""
var _skin_orient := "velocity"
var _laser_offset := 0.0
var _trail_on := false
var _loot_given := false
var _dead_time := 0.0
var _seed := ""
## A human run waits for the first key, click or pad button (a browser tab starts before the
## player looks at it); the bot, tests and screenshots start at once.
var _started := false
## v0.9 (#51): the playable character, an index into the theme's characters (theme.json
## "characters"), chosen on the first screen and kept in the settings.
var character := 0
## v0.9 (#40): the run's last floor is done and the game asks: Overwerk, or home.
var _shift_choice := false
## v0.9 (#69): seconds until the HR floor may show its next two-beat card.
var _hr_card_wait := 0.0
## v0.9 (#66): the developer text panel (F10), debug builds only; null in an export.
var _dev: DevTextPanel = null
var scheme := "mouse"
var locale := "en"
var _options_open := false
## The frame the options menu closed in: the other events of that same press (a touch and the
## click Godot makes from it) are swallowed, so closing never also starts the run.
var _options_closed_frame := -1
## v0.3 start: achievements and counters on the device (game/progress.gd), and the pause menu
## (character sheet, bestiary, achievements) on Tab.
var progress: Progress
var _menu_open := false
## v0.17 the pause menu (game/pause_menu.gd; Mark, 26 Dec 2026: "geen manier om terug te gaan naar
## main menu"): Esc, the pad's Start or Back, or a tap on the invoice slip (touch). The settings
## and the character sheet open over it and close back to it.
var _pause: PauseMenu
var _pause_open := false
## Set when a menu closes: until every button is let go the room gets no use, card or click.
var _hold_release := false
## v0.8: the counters' bookkeeping (game/achievement_feed.gd), the music (game/music.gd), the
## turrets on screen, and the certificates of this room (announced together).
var _feed: AchievementFeed
var _music: MusicPlayer
## v0.11 the enemies' sound effects (game/sfx.gd), on their own bus and volume.
var _sfx: SfxPlayer
var _turret_sprites: Array[Sprite2D] = []
var _certs: Array = []
var _cert_wait := 0.0
## v0.15j (M5 of 18 Dec 2026, default TRIM: "Certificate toasts crowd the first ~10 s of a run"):
## the certificates of a run's first CERT_START_WINDOW seconds come as one toast at its end.
const CERT_START_WINDOW := 10.0
## v0.3: the band's enemy tint and the player's wearables (layered sprites from the items).
var _enemy_tint := Color.WHITE
## Lore phase 4: per enemy type its colour this band (PartyTint: `untinted`, the band's
## `type_tints`, else the band's wash), cached until the band changes.
var _tints := {}


func _tint_of(t: int) -> Color:
	if not _tints.has(t):
		var def: Dictionary = pack.enemy_defs()[t] if t >= 0 and t < pack.enemy_defs().size() else {}
		_tints[t] = PartyTint.of(def, sim.band if sim != null and sim.floor_mode else {}, _enemy_tint)
	return _tints[t]
var _wear_sprites: Array[Sprite2D] = []
var _wear_key := ""
## v0.13 the wearables with eyes (theme.json `blink`) stay wide-eyed until this tick after an
## explosion near the player.
var _wear_wide_until := -1
## v0.4 corruption (Mark's playtest of 5 Dec 2026: "floor 1-3 menselijk, vanaf floor 5-7 elder
## being trekjes ... think tentacles, more eyes"): the band's stage (floors.json `corruption`) and,
## per stage, the enemy textures and their eye glow (enemies.json `variants`), built when a stage
## is first needed.
var _stage := -1
var _stage_cache := {}
## The eye glow per stage: the corrupted variants have many more teal pixels (eyes, seams), and
## a full glow on all of them turned the enemies into blue blurs; the outline must stay readable.
const STAGE_GLOW: Array[float] = [1.0, 0.8, 0.45, 0.25]
## v0.4 low gravity: floating office equipment (game/drift_layer.gd).
var _drift: Node2D
## v0.4 congregation lore rooms: the Greats standing around the lectern (visual only), and the
## seconds until one of them murmurs.
var _greats: Array[Sprite2D] = []
var _murmur_wait := 2.0
## v0.7: seconds until a wall crash may show its line again.
var _crash_wait := 0.0
## v0.10 the canteen host (Mark, 14 Dec 2026: "Canteen lady everytime a new joke ( like 15 in
## store ), may show Eldritch characteristics later ons"): the jokes not told yet this run (a
## shuffled bag, drawn from the visual stream; refilled when empty, never the same twice in a row).
var _kantine_bag: Array = []
var _kantine_last := -1
## v0.10: the items carried at the last frame (new ones get their pickup line), the bosses whose
## phase card was shown (enemy ids) and the transformations already announced.
var _held_seen := 0
var _phase_shown := {}
var _transforms_seen := 0
## v0.5: seconds until the floor's intercom speaks (PA_<BAND>_n, a toast).
var _pa_wait := 25.0
## v0.13: the floor intercom's first line comes 60-100 s into a floor, then every 120-200 s.
const PA_FIRST := Vector2(60.0, 100.0)
const PA_GAP := Vector2(120.0, 200.0)
## v0.12 the start flow: the title and menu screens (null when the game starts straight into a
## run), the open personnel file (0..2, -1 for none), where the files live, the running
## challenge (theme.json challenges; {} for a normal run) and whether it was done this run.
var _front: TitleMenu = null
var _front_on := false
var slot := -1
var slot_root := SaveSlots.ROOT
var _keep_progress := false
var _challenge := {}
var _challenge_done := false
## v0.17 replayable seeds: the seed the player chose for this run on the menu's seed screen
## (typed or the day's; "" for none). While it stands, every new run (R, the restart, going home)
## plays it again, as a challenge keeps its seed; back at the main menu it is dropped.
var _run_seed := ""
## v0.17 the Web address's `?seed=CODE` (normalised; "" for none): every new run that has no
## challenge's or chosen seed starts with it. `?floor=N` or a preview branch's res://preview.cfg
## give `_preview_floor` (game/start_params.gd; 1: no preview start): new runs start on that
## floor, the session writes no progress (`_keep_progress`) and the HUD says so.
var _addr_seed := ""
var _addr_seed_bad := false
var _preview_floor := 1
## v0.17 the preview playtest kit (game/playtest_kit.gd, StartParams.kit): "" or a kit name, only
## ever set in a build that carries preview.cfg. A run that starts on a later floor gets it.
var _kit := ""
## The build id of a preview build (StartParams.preview_build), shown in its corner.
var _preview_build := ""
## True in a preview session (its runs start on a later floor): nothing is saved, also not for a
## challenge started in it.
var _preview_session := false
## The pad's left stick as menu steps: one step per push past half way.
var _front_axis := Vector2.ZERO


func _ready() -> void:
	if config.is_empty():
		config = _parse_args(OS.get_cmdline_user_args())
	_load_locale()
	StringTables.install(UI_STRINGS)
	_setup_input()
	_load_scheme()
	pack = ThemePack.open(THEME_ID)
	# The style slices (docs/plans/art-overhaul.md): `--style=a|b`, on the Web `?style=a|b`,
	# open one room in that look instead of the game (`?fps=1` shows the frame rate there,
	# `?light=0` draws the figures without the room's painted light on them).
	# Without it nothing here changes.
	# A preview build names its look in preview.cfg (a test, no_settings, never reads that file).
	var slice_style := StyleSlice.wanted(config, _web_param("style"), "" if config.get("no_settings", false) else StartParams.preview_style())
	if not slice_style.is_empty():
		if _web_param("fps") == "1":
			config["fps"] = true
		if _web_param("light") == "0":
			config["no_light"] = true
		StyleSlice.open(self, slice_style, config, pack)
		return
	# Style A (docs/reference/style-a.md): the game itself on the 640x360 pixel grid, with the art
	# the look has so far (themes/<theme>/stylea/) and the game's own for the rest. Behind
	# `--look=a` / `?look=a` / preview.cfg `look=a` until Mark's go.
	look_id = StartParams.look(str(config.get("look", "")), _web_param("look"), "" if config.get("no_settings", false) else StartParams.preview_text())
	if look_id == "a":
		pack.style = "a"
		GameView.set_style_a(get_window(), true)
	_load_character()
	for e in pack.errors:
		push_warning("theme data: " + e)
	# v0.17 the address (?floor=N, ?seed=CODE) and a preview branch's preview.cfg. A test
	# (no_settings) never reads the build's preview file; it passes "preview_floor" itself.
	# A ?seed= that is no seed (not 8 seed characters) is ignored, and the HUD says so.
	_addr_seed = StartParams.address_seed(_web_param("seed"))
	_addr_seed_bad = _addr_seed.is_empty() and not _web_param("seed").is_empty()
	var preview_cfg: int = int(config.get("preview_floor", 0 if config.get("no_settings", false) else StartParams.preview_floor()))
	_preview_floor = StartParams.start_floor(_web_param("floor"), preview_cfg, 1)
	_preview_session = StartParams.is_preview_start(_web_param("floor"), preview_cfg)
	# A test (no_settings) never reads the build's preview file, so it never opens the kit either;
	# it passes "preview_text" (the file's text, as if the build carried it) itself. No command-line
	# flag or address sets that key.
	if config.has("preview_text") or not config.get("no_settings", false):
		var present: bool = config.has("preview_text") or FileAccess.file_exists(StartParams.PREVIEW_PATH)
		var preview_text: String = str(config.get("preview_text", StartParams.preview_text()))
		_kit = StartParams.kit(_web_param("kit"), preview_text, present)
		_preview_build = StartParams.preview_build(preview_text)
	# The bot, tests and screenshots never touch the player's progress files (v0.12: the save
	# slots; a test run, no_settings, neither). v0.17: nor does a session that starts on a later
	# floor through the address or preview.cfg (a preview is no career).
	_keep_progress = StartParams.keeps_progress(config, _web_param("floor"), preview_cfg) and _kit.is_empty()
	if not _kit.is_empty():
		_preview_session = true
	if _keep_progress:
		SaveSlots.migrate(slot_root, SETTINGS_PATH)
	var front: bool = config.has("show_front") or not (config.get("bot", false) or config.has("screenshot") \
		or config.get("no_settings", false) or config.get("no_title", false))
	if _keep_progress and not front:
		# Straight into a run (--no-title): the file used last.
		slot = _last_slot()
		progress = Progress.open(pack.achievements, SaveSlots.path(slot, slot_root), pack.promotions)
	else:
		progress = Progress.open(pack.achievements, "", pack.promotions)
	_feed = AchievementFeed.new(progress, pack)
	for key in pack.meta.get("palette", {}):
		pal[key] = Color(pack.meta["palette"][key])
	_build_nodes()
	if look_id == "a":
		_a_setup()
	if not _preview_build.is_empty():
		WebProbe.attach(self)
	_hud.character = character
	if front:
		_build_front()
	if OS.is_debug_build() and not config.get("bot", false) and not config.has("screenshot"):
		_dev = DevTextPanel.new()
		add_child(_dev)
		_dev.setup(pack.string_keys)
		_dev.said.connect(func(t): _hud.toast(t))
	_prebuild_atlases()
	_started = config.get("bot", false)
	_seed = config.get("seed", _fresh_seed())
	_new_run(_seed)
	if config.has("screenshot") or _preview_audio() or config.get("bot", false):
		_hud.hide_hint()
		if config.get("show_card", "") == "hr" and pack.count_keys("HRCARD_SETUP_") > 0:
			_hud.hr_card(tr("HRCARD_SETUP_0"), tr("HRCARD_PUNCH_0"))
	_hud.waiting = not _started and _front == null
	_apply_scheme()
	if not pack.errors.is_empty():
		_hud.toast(tr("UI_THEME_ERRORS") % pack.errors.size())
	_report_balance()
	_set_title()


func _exit_tree() -> void:
	if look_id == "a":
		GameView.set_style_a(get_window(), false)


## v0.9 (#60, Mark: "Have You Tried Turning It On and Off Again?"): the game's name in the window
## and the browser tab (on the Web this sets the page title). The project's config/name stays
## "Roguelite": it names the folder of the saved progress and settings.
func _set_title() -> void:
	if pack != null and pack.string_keys.has("THEME_NAME") and not config.has("screenshot"):
		DisplayServer.window_set_title(tr("THEME_NAME"))


## The balance file's warnings (game/balance.gd) in Godot's Output and as a toast: a value that
## was not used must not go unnoticed.
func _report_balance() -> void:
	for w in pack.balance.warnings:
		push_warning("balance: " + w)
	if not pack.balance.warnings.is_empty():
		_hud.toast(tr("UI_BALANCE_WARNINGS") % pack.balance.warnings.size())


## F9 in a debug build (docs/how-to/tweak-and-run.md): reads the balance file, text.json and
## enemies.json again and restarts the run on the same seed, so a tweak shows without
## restarting the game.
func reload_tweaks() -> void:
	pack.reload_tweaks()
	if _dev != null:
		_dev.keys = pack.string_keys
		_dev._load()
	for e in pack.errors:
		push_warning("theme data: " + e)
	_new_run(_seed)
	_hud.toast(tr("UI_TWEAKS_RELOADED"))
	_report_balance()
	if not pack.errors.is_empty():
		_hud.toast(tr("UI_THEME_ERRORS") % pack.errors.size())


func _new_run(seed_code: String) -> void:
	# Lore phase 4: a power-off or a quarter 3 ending never carries into the next run.
	_power_state = 0
	_power_t = 0.0
	_q3_ending = false
	if _objects != null:
		_objects.drain_t = -1.0
	AudioServer.set_bus_mute(0, false)
	if _music != null:
		_music.set_silent(false)
	for f in _freed:
		f[0].visible = false
	_freed.clear()
	_a_clear_freed()
	# (a new run numbers its colleagues and its ticks from the start again: what a figure was
	# doing in the last run says nothing here)
	_a_state.clear()
	_a_gap.clear()
	_a_wind_t0.clear()
	_a_swing = 0
	_a_throw = 0
	_a_pface = StyleFigures.facing()
	_a_pgo = Vector2.ZERO
	_a_recover = 0
	_a_pwalk = 0.0
	_hitstop = 0
	_clear_drops()
	_player_hits = -1
	_player_hurt = 0
	# v0.15b: the touch SENIOR button never carries over from the last run (agy's review of #89).
	if _touch != null:
		_touch.power_ready = false
	_bark_started = false
	_bark_hp = -1.0
	_bark_wait = 0.0
	_bark_boss = false
	# Items from the command line, also after a restart.
	var start: Array[ItemDef] = []
	for id in config.get("items", []):
		var it := pack.item(id)
		if it != null:
			start.append(it)
	# v0.9 (#51): the character's start items (not for the bot or a run with --items=) and its
	# stats; only a character with random_active draws a random active item.
	var ch := current_character()
	if not config.get("bot", false) and not config.has("items"):
		for id in ch.get("start", []):
			var it := pack.item(str(id))
			if it != null:
				start.append(it)
	var random_active: bool = ch.get("random_active", ch.is_empty())
	# v0.2: a run is a floor of connected rooms with a boss (CoreSim floor mode); --endless gives
	# the M1 endless rooms with an item after every room.
	# v0.12 a challenge: its stats on top of the character's, its enemy speed and attack rate.
	sim = CoreSim.new({"seed": seed_code, "items": start, "enemy_defs": Challenges.enemy_defs(pack.enemy_defs(), _challenge), "wave_sizes": config.get("waves", pack.balance.waves()),
		"room_templates": pack.room_templates, "band_templates": pack.band_templates, "god_mode": config.get("god_mode", false) or pack.balance.debug("god_mode"),
		"floor": not config.get("endless", false), "item_pool": run_items(seed_code),
		"floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
		"levels": pack.level_config(), "character_stats": Challenges.merge_stats(ch.get("stats", {}), _challenge),
		"start_actives": [] if config.get("bot", false) or config.has("items") or not random_active else start_actives(seed_code)})
	_apply_character_look()
	_hr_card_wait = 0.0
	_challenge_done = false
	_kantine_bag.clear()
	_kantine_last = -1
	_held_seen = 0
	_phase_shown.clear()
	_transforms_seen = 0
	_shift_choice = false
	_hud.shift_over(false)
	# v0.9 (#40): the lift out of the last band's floor waits for a choice (not for the bot).
	if sim.floor_mode and not config.get("bot", false):
		sim.exit_hold = sim.floor_cfg.get("floors", []).size() - 1
	held = sim.held
	_feed.reset(sim)
	_certs.clear()
	_cert_wait = 0.0
	# --floor=N (screenshots, tests), a challenge's own start floor, the address's ?floor=N or the
	# build's preview.cfg (v0.17, StartParams), or the balance file's start_floor (a debug build
	# only): start on floor N (1-based). A challenge keeps its own rule: no preview start.
	var first := int(pack.balance.debug("start_floor"))
	var preview_start := false
	if config.has("floor"):
		first = int(config["floor"])
	elif not _challenge.is_empty():
		first = int(_challenge.get("start_floor", first))
	elif _preview_floor > 1:
		first = _preview_floor
		preview_start = sim.floor_mode
	_hud.preview_floor = first if preview_start else 0
	_hud.not_saved = _preview_session
	_hud.seed_ignored = _addr_seed_bad
	_hud.seed_kept = _seed_is_kept()
	_hud.seeded = is_seeded_run(seed_code)
	if sim.floor_mode and first > 1:
		sim.start_floor(first - 1)
	# v0.17 the preview playtest kit: only a preview start (a later floor through the address or
	# preview.cfg) gets it, never a challenge or a --floor= screenshot. God mode starts off.
	var kit_on := preview_start and not _kit.is_empty()
	if kit_on:
		PlaytestKit.apply(sim, pack, _kit)
	_hud.kit_name = _kit if kit_on else ""
	_hud.kit_god = sim.god_mode
	_hud.preview_build = _preview_build
	_hud.look = look_id
	if _touch != null:
		_touch.god_button = kit_on
		_touch.god_on = sim.god_mode
	# v0.17 --status=monday,toxic (screenshots of the heart row): these statuses on the player.
	for id in config.get("status", []):
		sim.apply_player_status(sim.statuses.index_of(str(id)), 9999.0)
	# v0.17 --types=a,b (clips, screenshots): every wave is made of these types, in turn.
	if config.has("types"):
		var ids: Array = pack.enemy_defs().map(func(d): return str(d.get("id", "")))
		for id in config["types"]:
			if ids.has(str(id)):
				sim.force_types.append(ids.find(str(id)))
	# --room=treasure|boss|normal|congregation (screenshots, tests): start in that room of the
	# floor (v0.4: congregation, a calm room of the Greats, when the floor has one).
	if sim.floor_mode and config.has("room"):
		for r in sim.floor.rooms:
			# v0.13: closet|hall, a shaped fight room.
			# Lore phase 2: testlab, the band's fixed champion room (B.U.D.D.Y. 2.0); vents, a room with floor vents.
			var fixed := int(sim.band.get("elite", {}).get("fixed", {}).get("group", -1))
			if (config["room"] == "testlab" and fixed >= 0 and r.elite == fixed) or (config["room"] == "vents" and r.layout != null and not r.layout.vents.is_empty()) \
					or (config["room"] == "lore" and r.congregation) \
					or r.kind == config["room"] or (config["room"] == "congregation" and r.congregation) or (config["room"] == "spawner" and r.spawners) \
					or (r.layout != null and r.layout.shape == config["room"]):
				sim.enter_room(r.id, -1)
				break
	# Art pass --boss-hp=F (screenshots, clips): the boss of the room starts with that share of its
	# hit points, so a late phase or the finale can be filmed without the whole fight;
	# --boss-free=T frees it after T ticks (the bot's start weapon does not reach it from a corner).
	if config.has("boss_hp"):
		for e in sim.enemies.count:
			if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
				sim.enemies.hp[e] = maxf(sim.enemies.hp[e] * clampf(float(config["boss_hp"]), 0.0, 1.0), 0.5)
	# v0.14 --senior=T (screenshots): the Super Senior bar full, the next transformation tier T
	# (the bot presses the power button with two colleagues about).
	# v0.15b: the bar needs the Twenty-Year Service Pin; a screenshot with --senior is given it.
	if config.has("senior") and not sim.senior_cfg.is_empty():
		if not sim.senior_enabled():
			for it in pack.items:
				if float(it.senior.get("bar", 0.0)) > 0.0:
					sim.give_item(it)
					break
		sim.senior_count = maxi(int(config["senior"]) - 1, 0)
		sim.senior_meter = sim.senior_need()
		# v0.15b --transform (with --senior=T, screenshots): transformed at tier T from the start,
		# and it lasts, so a still frame shows the character's form for that tier.
		if config.get("transform", false):
			sim._transform()
			sim.senior_left = 1.0e6
			sim.senior_time = sim.senior_left
			# No blink of the transformation's untouchable moment on the still frame.
			sim.player_iframes = 0.0
	_loot_given = false
	_dead_time = 0.0
	for n in [_room_view, _room_front, _props, _fx, _hitbox, _hud, _objects, _drift, _god]:
		n.sim = sim
	_god.reset()
	_hitbox.show_enemies = pack.balance.debug("show_hitboxes")
	_wear_key = ""
	_objects.computer_sprites = sim.floor_cfg.get("computer_sprites", [])
	_room_view._room_index = -1
	_room_front._room_index = -1
	# (code review 2, L4: a new run hangs its walls anew)
	_room_view._hang_room = -1
	_drift.reset()
	if _tentacle != null:
		_tentacle.reset()
		_fx.tentacle_worn = false
	_hud.reset_run()
	_objects.invalidate()
	_apply_look()
	_floor_events()


## The items a run may offer: unlocked by default or by an earned achievement.
func unlocked_items() -> Array[ItemDef]:
	var out: Array[ItemDef] = []
	for it in pack.items:
		if progress == null or progress.is_unlocked(it.unlock):
			out.append(it)
	return out


## v0.17 is a run on `seed_code` a seeded run: the seed the player chose on the seed screen
## (typed or the day's) or the address's ?seed=. Never a challenge (its own rules) and never a
## run on a fresh or a command-line seed.
func is_seeded_run(seed_code: String) -> bool:
	if not _challenge.is_empty() or not RngStreams.is_valid(seed_code):
		return false
	return seed_code == _run_seed or seed_code == _addr_seed


## The items a run on `seed_code` draws from. A normal run: what the file has unlocked. A seeded
## run (v0.17, decision in PR #154): every item, whatever the file has unlocked, so the same seed
## with the same character is the same run for everybody (34 items sit behind achievements; with
## the file's own pool a new file and an old one would get different offers on one seed).
func run_items(seed_code: String) -> Array[ItemDef]:
	if is_seeded_run(seed_code):
		var all: Array[ItemDef] = []
		all.append_array(pack.items)
		return all
	return unlocked_items()


## v0.5: the active items a run may start with (the card button's pool): from the run's items.
func start_actives(seed_code := "") -> Array:
	# v0.15b: never a legendary item (they come only from their own draw, CoreSim._plan_legendaries).
	return run_items(seed_code).filter(func(it): return not it.active.is_empty() and it.legendary.is_empty())


## Does a new run (R, the restart, going home) play the same seed again: a challenge with a seed
## of its own, a chosen seed or the address's. The end-of-shift card says so.
func _seed_is_kept() -> bool:
	return not Challenges.seed_for(_challenge, int(Time.get_unix_time_from_system())).is_empty() \
		or RngStreams.is_valid(_run_seed) or RngStreams.is_valid(_addr_seed)


## v0.9 (#69): an HR card for this room? On the HR band, when the balance file allows it, at most
## one per 20 s of play and in about half the rooms (the visual stream: never the run's dice).
func _hr_card_due() -> bool:
	if str(sim.band.get("id", "")) != "hr" or not bool(pack.balance.get_value("humour", "hr_card")):
		return false
	if pack.count_keys("HRCARD_SETUP_") == 0 or pack.count_keys("HRCARD_SETUP_") != pack.count_keys("HRCARD_PUNCH_"):
		return false
	if sim.tick < _hr_card_wait:
		return false
	if sim.rng.visual.randf() >= 0.55:
		return false
	_hr_card_wait = sim.tick + 20 * CoreSim.TICKS_PER_SECOND
	return true


## v0.9 (#40): the end of the run's last floor. Use (E, space, the touch USE) works overtime: the
## lift opens and the run goes on into Overwerk; the card (Q, the right mouse, the touch CARD) or R
## goes home: a new run (R restarts as always, in _unhandled_input).
func _shift_input() -> void:
	var touch_use: bool = _touch.take_action()
	var touch_card: bool = _touch.take_card()
	if Input.is_action_just_pressed("use") or touch_use:
		_shift_choice = false
		_hud.shift_over(false)
		sim.exit_hold = -1
	elif Input.is_action_just_pressed("card") or touch_card:
		_seed = _fresh_seed()
		_new_run(_seed)


## v0.9 (#51): the theme's playable characters (theme.json "characters" "list").
func characters() -> Array:
	return pack.meta.get("characters", {}).get("list", []) if pack != null else []


func current_character() -> Dictionary:
	var list := characters()
	return list[clampi(character, 0, list.size() - 1)] if not list.is_empty() else {}


## --character=N (1-based) for this run only, else the saved choice, else the first.
func _load_character() -> void:
	var n := characters().size()
	if config.has("character"):
		character = clampi(int(config["character"]) - 1, 0, maxi(n - 1, 0))
	elif not config.get("bot", false) and not config.get("no_settings", false):
		var cfg := ConfigFile.new()
		if cfg.load(SETTINGS_PATH) == OK:
			character = clampi(int(str(cfg.get_value("game", "character", "0"))), 0, maxi(n - 1, 0))
	if _hud != null:
		_hud.character = character


## Picks character `k` on the first screen: a new run on the same seed with that character.
func pick_character(k: int) -> void:
	if k < 0 or k >= characters().size() or _started or _front != null:
		return
	character = k
	_hud.character = k
	if not config.has("character"):
		_save_setting("game", "character", str(k))
	_new_run(_seed)


## v0.12 the start flow ----------------------------------------------------------------------

func _last_slot() -> int:
	var cfg := ConfigFile.new()
	if not config.get("no_settings", false) and cfg.load(SETTINGS_PATH) == OK:
		return clampi(int(str(cfg.get_value("slots", "last", "0"))), 0, SaveSlots.COUNT - 1)
	return 0


## The title and menu screens over the waiting room, between the touch controls and the hitbox.
func _build_front() -> void:
	_front = TitleMenu.new()
	_front.pack = pack
	_front.pal = pal
	_front.characters = characters()
	_front.challenges = Challenges.list(pack.meta)
	_front.weekly_code = Challenges.weekly_seed(int(Time.get_unix_time_from_system()))
	_front.daily_code = Challenges.daily_seed(int(Time.get_unix_time_from_system()))
	# v0.17 the title: Continue opens the file used last; a desktop build can clock out (quit).
	_front.last_slot = _last_slot() if _keep_progress else (0 if config.has("show_front") else -1)
	_front.can_quit = OS.has_feature("pc") and not OS.has_feature("web") and not config.get("no_settings", false)
	var glow_col: Color = pal.get("possessed", Color.CYAN)
	_front.glow_fn = func(tex: Texture2D) -> Texture2D: return _glow_texture(tex, glow_col, 1, 0.55)
	add_child(_front)
	move_child(_front, _hitbox.get_index())
	_front_on = true
	_started = false
	if config.has("show_front"):
		_front.summaries = _example_files()
		_show_front(str(config["show_front"]))
	else:
		_refresh_files()


func _front_up() -> bool:
	return _front_on and _front != null and _front.state != TitleMenu.S.ACHIEVEMENTS


func _refresh_files() -> void:
	for k in SaveSlots.COUNT:
		_front.summaries[k] = SaveSlots.summary(k, pack.achievements, slot_root) if _keep_progress else {"empty": true}


## Screenshots: the screen to show, with example files (nothing is read or written).
func _show_front(which: String) -> void:
	match which:
		"slots":
			_front.state = TitleMenu.S.SLOTS
		"confirm":
			_front.state = TitleMenu.S.CONFIRM
		"menu":
			_front.opened(0, _front.summaries[0])
		"chars":
			_front.opened(0, _front.summaries[0])
			_front.state = TitleMenu.S.CHARS
		"seed":
			_front.opened(0, _front.summaries[0])
			_front.state = TitleMenu.S.SEED
			_front.seed_type(str(config.get("seed", "KANTRF")).substr(0, 6))
			_front.seed_cur = Vector2i(2, 1)
		"challenges":
			_front.opened(0, _front.summaries[0])
			_front.chal_pick = 1
			_front.state = TitleMenu.S.CHALLENGES
		"credits":
			_front.state = TitleMenu.S.CREDITS
		"licences":
			_front.state = TitleMenu.S.CREDITS
			_front.credits_page = 1
		_:
			_front.state = TitleMenu.S.TITLE


func _example_files() -> Array:
	var total := pack.achievements.size()
	var chal: Array = Challenges.list(pack.meta)
	return [{"empty": false, "runs": 23, "best_floor": 7, "earned": 61, "total": total, "last_played": SaveSlots.today(),
			"character": 2, "challenges": [str(chal[0].get("id", ""))] if not chal.is_empty() else []},
		{"empty": true},
		{"empty": false, "runs": 4, "best_floor": 2, "earned": 9, "total": total, "last_played": "2026-12-12", "character": 1, "challenges": []}]


## Keys, pad, mouse and touch on the menus, as TitleMenu actions.
func _front_input(event: InputEvent) -> void:
	var action := ""
	# (v0.17: a held Backspace on the seed screen repeats; every other key acts once.)
	var repeat: bool = event is InputEventKey and event.echo and _front.state == TitleMenu.S.SEED \
		and event.keycode in [KEY_BACKSPACE, KEY_DELETE]
	if event is InputEventKey and event.pressed and (not event.echo or repeat):
		if event.keycode in [KEY_F11, KEY_F3]:
			if event.keycode == KEY_F11:
				var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
			return
		if _front.state == TitleMenu.S.SEED:
			# v0.17 the seed screen: letters and digits type (W, A, S, D, E and X are no menu keys
			# here), the arrows pick a key, Space presses it, Enter presses it too once the arrows
			# moved the pick and starts otherwise, Backspace erases.
			action = seed_action_for_key(event.keycode)
			if action.is_empty():
				if event.keycode == KEY_V and (event.ctrl_pressed or event.meta_pressed):
					_front.seed_paste(DisplayServer.clipboard_get().substr(0, 64))
				elif not (event.ctrl_pressed or event.meta_pressed or event.alt_pressed):
					_front.seed_type(seed_char_for_key(event))
				return
		else:
			action = front_action_for_key(event.keycode)
		if action.is_empty() and _front.state == TitleMenu.S.CREDITS:
			action = "back"
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_DPAD_UP:
				action = "up"
			JOY_BUTTON_DPAD_DOWN:
				action = "down"
			JOY_BUTTON_DPAD_LEFT:
				action = "left"
			JOY_BUTTON_DPAD_RIGHT:
				action = "right"
			JOY_BUTTON_A, JOY_BUTTON_START:
				action = "ok"
			JOY_BUTTON_B, JOY_BUTTON_BACK:
				action = "back"
			JOY_BUTTON_Y:
				action = "delete"
		# v0.17 the seed screen: A presses the picked key, Start starts, X (or Y) erases.
		if _front.state == TitleMenu.S.SEED:
			if event.button_index == JOY_BUTTON_START:
				action = "submit"
			elif event.button_index == JOY_BUTTON_X:
				action = "backspace"
		if action.is_empty() and _front.state == TitleMenu.S.CREDITS:
			action = "back"
	elif event is InputEventScreenTouch and event.pressed:
		_front_do(_front.click(event.position))
		return
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT \
			and event.device != InputEvent.DEVICE_ID_EMULATION:
		# A touch also sends an emulated click: the touch itself is handled above.
		_front_do(_front.click(event.position))
		return
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		action = "back"
	elif event is InputEventMouseMotion and not _touch.active and event.relative.length() > 2.0:
		_front.hover(event.position)
	if not action.is_empty():
		_front_do(_front.press(action))


## Runs a TitleMenu command; back on the files screen, their summaries are read again from disk
## (a file opened but never played is still empty there).
func _front_do(cmd: Dictionary) -> void:
	# The state before the press: press()/click() already moved _front.state when they built `cmd`
	# (agy's re-review), so the state after the last command is kept here.
	var was: int = _front_last
	_front_command(cmd)
	if _front.state == TitleMenu.S.SLOTS and was != TitleMenu.S.SLOTS and was != TitleMenu.S.CONFIRM and _keep_progress:
		_refresh_files()
	# v0.17 the seed screen opens: today's seed, also in a game left open past midnight (UTC).
	if _front.state == TitleMenu.S.SEED and was != TitleMenu.S.SEED:
		_front.daily_code = Challenges.daily_seed(int(Time.get_unix_time_from_system()))
	_front_last = _front.state


## The front-end state after the last command (_front_do).
var _front_last := -1


static func front_action_for_key(code: int) -> String:
	match code:
		KEY_UP, KEY_W:
			return "up"
		KEY_DOWN, KEY_S:
			return "down"
		KEY_LEFT, KEY_A:
			return "left"
		KEY_RIGHT, KEY_D:
			return "right"
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_E:
			return "ok"
		KEY_ESCAPE, KEY_BACKSPACE:
			return "back"
		KEY_DELETE, KEY_X:
			return "delete"
	return ""


## v0.17 the seed screen's keys that are no characters ("" for a key that may type one).
static func seed_action_for_key(code: int) -> String:
	match code:
		KEY_UP:
			return "up"
		KEY_DOWN:
			return "down"
		KEY_LEFT:
			return "left"
		KEY_RIGHT:
			return "right"
		KEY_ENTER, KEY_KP_ENTER:
			return "enter"
		KEY_SPACE:
			return "ok"
		KEY_ESCAPE:
			return "back"
		KEY_BACKSPACE, KEY_DELETE:
			return "backspace"
	return ""


## The character a key press types on the seed screen: its unicode, else (an event without one,
## as a test's) the key's own name when that is one character; "" for anything else.
static func seed_char_for_key(event: InputEventKey) -> String:
	if event.unicode > 32:
		return char(event.unicode)
	var name_ := OS.get_keycode_string(event.keycode)
	return name_ if name_.length() == 1 else ""


## The pad's left stick steps through the menus (one step per push).
func _front_stick() -> void:
	var on_pause := _pause_open and not _options_open and not _menu_open
	if not (_front_up() and not _options_open) and not on_pause:
		return
	var dir := _stick_dir()
	if dir != _front_axis and dir != Vector2.ZERO:
		var step: String = {Vector2.UP: "up", Vector2.DOWN: "down", Vector2.LEFT: "left", Vector2.RIGHT: "right"}[dir]
		if on_pause:
			_pause_do(_pause.press(step))
		else:
			_front_do(_front.press(step))
	_front_axis = dir


## The pad's left stick as one of the four directions (past half way), or zero.
static func _stick_dir() -> Vector2:
	var pads := Input.get_connected_joypads()
	var v := Vector2.ZERO
	if not pads.is_empty():
		v = Vector2(Input.get_joy_axis(pads[0], JOY_AXIS_LEFT_X), Input.get_joy_axis(pads[0], JOY_AXIS_LEFT_Y))
	if v.length() <= 0.6:
		return Vector2.ZERO
	return Vector2(signf(v.x), 0) if absf(v.x) > absf(v.y) else Vector2(0, signf(v.y))


## The achievements page from the main menu: the pause menu's page 2 keys; Esc, B or a tap on
## the band goes back.
func _front_achievements_input(event: InputEvent) -> void:
	var back := false
	var step := ""
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE, KEY_BACKSPACE, KEY_TAB, KEY_O:
				back = true
			KEY_UP, KEY_W:
				step = "up"
			KEY_DOWN, KEY_S:
				step = "down"
			KEY_PAGEUP:
				step = "page_up"
			KEY_PAGEDOWN:
				step = "page_down"
			KEY_LEFT, KEY_A:
				step = "left"
			KEY_RIGHT, KEY_D:
				step = "right"
			KEY_C:
				step = "outfit"
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_B, JOY_BUTTON_BACK, JOY_BUTTON_A:
				back = true
			JOY_BUTTON_DPAD_UP:
				step = "up"
			JOY_BUTTON_DPAD_DOWN:
				step = "down"
			JOY_BUTTON_DPAD_LEFT:
				step = "left"
			JOY_BUTTON_DPAD_RIGHT:
				step = "right"
	elif event is InputEventMouseButton and event.pressed and event.device != InputEvent.DEVICE_ID_EMULATION:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP:
				step = "up"
			MOUSE_BUTTON_WHEEL_DOWN:
				step = "down"
			MOUSE_BUTTON_RIGHT:
				back = true
			MOUSE_BUTTON_LEFT:
				step = _ach_tap(event.position)
	elif event is InputEventScreenTouch and event.pressed:
		step = _ach_tap(event.position)
	if step == "back":
		back = true
	elif not step.is_empty():
		_ach_step(step)
	if back:
		_hud.menu_page = -1
		_hud.ach_only = false
		_front.press("back")


## A tap or left click on the achievements page: the band goes back, the left and right edges
## turn the category, the top half scrolls up and the bottom half down.
func _ach_tap(p: Vector2) -> String:
	if p.y < _hud.BAND:
		return "back"
	if p.x < 60:
		return "left"
	if p.x > GameView.SIZE.x - 60:
		return "right"
	return "page_up" if p.y < GameView.SIZE.y / 2.0 else "page_down"


func _ach_step(step: String) -> void:
	var last := maxi(_hud.ach_count() - 1, 0)
	match step:
		"up":
			_hud.ach_pick = maxi(_hud.ach_pick - 1, 0)
		"down":
			_hud.ach_pick = mini(_hud.ach_pick + 1, last)
		"page_up":
			_hud.ach_pick = maxi(_hud.ach_pick - 6, 0)
		"page_down":
			_hud.ach_pick = mini(_hud.ach_pick + 6, last)
		"left":
			_hud.ach_cat -= 1
			_hud.ach_pick = 0
		"right":
			_hud.ach_cat += 1
			_hud.ach_pick = 0
		"outfit":
			if progress != null:
				var fits := progress.outfits()
				if not fits.is_empty():
					var k := fits.find(str(progress.meta.get("outfit", "")))
					progress.meta["outfit"] = fits[k + 1] if k + 1 < fits.size() else ""
					progress.save()
					_wear_key = "?"


## Carries out a TitleMenu command.
func _front_command(cmd: Dictionary) -> void:
	match str(cmd.get("do", "")):
		"slot":
			_open_slot(int(cmd["slot"]))
		"delete":
			var k := int(cmd["slot"])
			if _keep_progress:
				SaveSlots.delete(k, slot_root)
			_front.summaries[k] = {"empty": true}
			if k == slot:
				slot = -1
				progress = Progress.open(pack.achievements, "", pack.promotions)
				_feed = AchievementFeed.new(progress, pack)
			_front.notice(tr("UI_FRONT_SHREDDED") % (k + 1))
		"achievements":
			_hud.progress = progress
			_hud.ach_only = true
			_hud.menu_page = 2
			_hud.ach_pick = 0
		"options":
			_set_options_open(true)
		"start":
			_front_start(int(cmd["character"]), str(cmd.get("challenge", "")), str(cmd.get("seed", "")))
		"continue":
			_open_slot(int(cmd["slot"]))
		"quit":
			get_tree().quit()


func _open_slot(k: int) -> void:
	slot = k
	progress = Progress.open(pack.achievements, SaveSlots.path(k, slot_root) if _keep_progress else "", pack.promotions)
	if not progress.meta.has("character"):
		progress.meta["character"] = str(character)
	_feed = AchievementFeed.new(progress, pack)
	_hud.progress = progress
	var summary := SaveSlots.summary_of(progress)
	# A new file stays empty on the files screen until its first run saves it.
	summary["empty"] = _keep_progress and not SaveSlots.exists(k, slot_root)
	_front.opened(k, summary)


## Starts a run from the character pick: the file remembers the character and the day.
## v0.17 `seed_code`: the seed chosen on the seed screen (typed or the day's); the run plays
## exactly that seed. Such a run counts like any other (achievements, the file's runs): the seed
## changes which floors and offers come, not how hard they are. A challenge keeps its own seed.
func _front_start(c: int, challenge_id: String, seed_code := "") -> void:
	character = clampi(c, 0, maxi(characters().size() - 1, 0))
	_hud.character = character
	_challenge = Challenges.find(pack.meta, challenge_id)
	_run_seed = seed_code if RngStreams.is_valid(seed_code) and _challenge.is_empty() else ""
	progress.meta["character"] = str(character)
	progress.meta["last_played"] = SaveSlots.today()
	progress.save()
	# The file used last (for --no-title), now that it is on disk.
	if _keep_progress and slot >= 0:
		_save_setting("slots", "last", str(slot))
		_front.last_slot = slot
	_seed = _fresh_seed()
	_front_on = false
	_front.visible = false
	_hud.pick_on_intro = false
	_new_run(_seed)
	_started = false
	_hud.waiting = true
	if not _challenge.is_empty():
		_hud.toast(tr("UI_FRONT_CHALLENGE_ON") % tr(str(_challenge.get("name", ""))))
	elif not _run_seed.is_empty():
		_hud.toast(tr("UI_FRONT_SEED_ON") % _run_seed)


## A new run's seed: a challenge's own (the week's), else the one the player chose on the seed
## screen, else the address's (?seed=), else a fresh one.
func _fresh_seed() -> String:
	var code := Challenges.seed_for(_challenge, int(Time.get_unix_time_from_system()))
	if not code.is_empty():
		return code
	if RngStreams.is_valid(_run_seed):
		return _run_seed
	if RngStreams.is_valid(_addr_seed):
		return _addr_seed
	return RngStreams.code_from_entropy(Time.get_ticks_usec())


## Back to the main menu from a run (the options' last line): the run is left as it is.
func to_title() -> void:
	if _front == null:
		return
	progress.save()
	_set_options_open(false)
	if _menu_open:
		set_menu_open(false)
	set_pause_open(false)
	_started = false
	_challenge = {}
	_run_seed = ""
	_shift_choice = false
	_hud.shift_over(false)
	_hud.waiting = false
	# v0.17 a fresh room waits behind the menus, as at the start: the music of floor 1, not the
	# boss loop of the run that was left; no shake, no freed colleagues carried over.
	_seed = _fresh_seed()
	_new_run(_seed)
	_started = false
	_hitstop = 0
	_fx.shake = 0.0
	_front_axis = _stick_dir()
	_front_on = true
	if slot >= 0:
		_front.opened(slot, SaveSlots.summary_of(progress))
	else:
		_front.state = TitleMenu.S.SLOTS
		_refresh_files()


## v0.12: a challenge is done when its run reaches the floor after its goal (or wins).
func _check_challenge() -> void:
	if _challenge.is_empty() or _challenge_done or not _started:
		return
	if (sim.ev_floor and Challenges.done_at(_challenge, sim.floor_index)) or sim.ev_final:
		_challenge_done = true
		var got := progress.add("challenge_" + str(_challenge.get("id", "")))
		progress.save()
		_hud.say(tr("UI_FRONT_CHALLENGE_DONE"), tr(str(_challenge.get("name", ""))))
		if not got.is_empty():
			_certs.append_array(got)


## The player's walk strip: the character's own sprite, else the theme's player sprite.
func _apply_character_look() -> void:
	if _player == null:
		return
	var rel := str(current_character().get("sprite", pack.meta["player"]["sprite"]))
	# v0.15b (design v0.15 topic 1; Mark: "a different transformation for every sprite"): while
	# transformed, the character's own strip for the tier (theme.json characters `senior.sprites`).
	var tier := sim.senior_tier if sim != null else 0
	var tiers: Array = current_character().get("senior", {}).get("sprites", [])
	if tier > 0 and tier <= tiers.size():
		rel = str(tiers[tier - 1])
	if not ResourceLoader.exists(pack.dir + rel):
		rel = pack.meta["player"]["sprite"]
	# v0.15q: standing still (not transformed), the idle strip beside the walk strip.
	var idle := false
	if _player_idle and tier <= 0:
		var irel := rel.get_basename() + "-idle.png"
		if ResourceLoader.exists(pack.dir + irel):
			rel = irel
			idle = true
	var tex := pack.texture(rel)
	if _player.texture == tex:
		return
	_player.frame = 0
	_player.texture = tex
	_player_idle_strip = idle
	_player.hframes = IDLE_FRAMES if idle else int(pack.meta["player"].get("frames", 1))
	_player.offset = Vector2(-_player.texture.get_width() / _player.hframes / 2.0, -_player.texture.get_height()).floor()
	_align_wear()


## v0.13 every wearable stands bottom-centred over the player's feet, whatever the width of the
## character's strip (the overlays are drawn on speler's frame; the other characters' strips are
## a few pixels wider).
## v0.17 round 10: the player's silhouette over the crowd while a colleague stands in front of it
## (its feet lower on screen and its sprite over the player's).
func _update_ghost() -> void:
	if _player_ghost == null or _player == null or sim == null:
		return
	var covered := false
	var en := sim.enemies
	var pf := _player.position
	for k in mini(_enemy_sprites.size(), en.count):
		var s := _enemy_sprites[k]
		if en.alive[k] == 0 or not s.visible:
			continue
		var d := s.position - pf
		# (round 5, agy: by the colleague's own cell, so a boss in front shows it too)
		var c: Vector2i = _anim_cells[en.type[k]] if en.type[k] < _anim_cells.size() and _anim_cells[en.type[k]].x > 0 else Vector2i(44, 50)
		if d.y > 0.0 and d.y < maxf(30.0, c.y * 0.6) and absf(d.x) < maxf(20.0, c.x * 0.45):
			covered = true
			break
	_player_ghost.visible = covered
	if covered:
		_player_ghost.texture = _player.texture
		_player_ghost.hframes = _player.hframes
		_player_ghost.frame = _player.frame
		_player_ghost.flip_h = _player.flip_h
		_player_ghost.offset = _player.offset
		_player_ghost.position = _player.position
		_player_ghost.scale = _player.scale


func _align_wear() -> void:
	# v0.15f: a strip may reach below the feet (theme.json `wear_below`: rows under the feet, the
	# mutations' floor parts: the second shadow, the tentacle).
	var below: Dictionary = pack.meta.get("wear_below", {}) if pack != null else {}
	for w in _wear_sprites:
		if w.texture != null:
			var under := float(below.get(str(w.get_meta("wear", "")), 0))
			w.offset = Vector2(-w.texture.get_width() / w.hframes / 2.0, -w.texture.get_height() + under).floor()
			w.set_meta("x0", w.offset.x)
			w.set_meta("y0", w.offset.y)
			_place_wear(w)


## v0.15f: a wearable's offset from its resting place (x0, y0; _align_wear) for this frame: lifted
## while another wearable is worn (wear_lift, the halo over the third eye: `lift` meta, set by
## _update_wear), and, when mirrored, nudged by the difference in frame-width parity so a strip
## wider than the player (the mutations) mirrors round the same axis as the player (agy's review).
func _place_wear(w: Sprite2D) -> void:
	if not w.has_meta("x0") or _player == null or _player.texture == null:
		return
	var pw := _player.texture.get_width() / _player.hframes
	var ww := w.texture.get_width() / w.hframes
	w.offset.x = float(w.get_meta("x0")) + (float((ww & 1) - (pw & 1)) if w.flip_h else 0.0)
	w.offset.y = float(w.get_meta("y0")) - float(w.get_meta("lift", 0.0))


## Builds every skin's rotation atlas up front (GDScript rotation takes 50-100 ms per skin, a
## visible hitch if it happened at pickup).
func _prebuild_atlases() -> void:
	for it in pack.items:
		var ps := it.projectile_sprite()
		if not ps.is_empty() and not ps.get("fits", []).has("laser"):
			_atlas(ps["skin"], ps.get("orient", "velocity") != "fixed")
	var defaults: Dictionary = pack.meta["projectileDefaults"]
	for mode in defaults:
		if mode != "laser":
			_atlas(defaults[mode], true)
	for tr_name in pack.meta.get("trails", {}):
		_atlas(pack.meta["trails"][tr_name], true)


func _build_nodes() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_room_view = preload("res://game/room_view.gd").new()
	_room_view.pal = pal
	_room_view.pack = pack
	add_child(_room_view)
	_trails = ProjectileLayer.new()
	add_child(_trails)
	_shots = ProjectileLayer.new()
	add_child(_shots)
	# Enemies sort by their feet (lower on screen = in front); the player is drawn above them all
	# (readability first, style guide §3).
	_enemy_root = Node2D.new()
	_enemy_root.y_sort_enabled = true
	add_child(_enemy_root)
	var glow: Dictionary = pack.meta.get("lighting", {}).get("eyeGlow", {})
	_glow_strength = float(glow.get("strength", 0.0))
	for def in pack.enemy_defs():
		_enemy_frames.append(int(def.get("frames", 1)))
		var cell = def.get("anim", {}).get("cell", [0, 0]) if def.get("anim", null) is Dictionary else [0, 0]
		_anim_cells.append(Vector2i(int(cell[0]), int(cell[1])))
		_aim_atlases.append(_aim_sets(def))
	_set_stage(0)
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_rim_mat = ShaderMaterial.new()
	_rim_mat.shader = preload("res://game/silhouette.gdshader")
	_apply_rim("")
	for k in EnemyPool.MAX:
		var s := Sprite2D.new()
		s.visible = false
		s.centered = false
		s.material = _rim_mat
		_enemy_root.add_child(s)
		_enemy_sprites.append(s)
		_enemy_last.append(Vector2.ZERO)
		var g := Sprite2D.new()
		g.centered = false
		g.material = add
		g.visible = false
		s.add_child(g)
		_glow_sprites.append(g)
		var am := Sprite2D.new()
		am.centered = true
		am.visible = false
		am.z_index = 1
		am.material = _rim_mat
		_enemy_root.add_child(am)
		_aim_sprites.append(am)
		_enemy_last_anim.append(Vector2.ZERO)
	for k in FREED_POOL:
		var fs := Sprite2D.new()
		fs.visible = false
		fs.centered = false
		var fm := ShaderMaterial.new()
		fm.shader = _rim_mat.shader
		fs.material = fm
		_enemy_root.add_child(fs)
		_freed_sprites.append(fs)
		_freed_mats.append(fm)
	_fx = preload("res://game/fx_view.gd").new()
	_fx.pal = pal
	_fx.arrive_ticks = A_ARRIVE
	for t in pack.enemy_defs().size():
		if pack.enemy_defs()[t].get("anim", null) is Dictionary:
			_fx.anim_types[t] = true
	var status_colors: Array[Color] = []
	var sc: Dictionary = pack.meta.get("statusColors", {})
	for id in StatusTable.CORE_IDS:
		status_colors.append(pal.get(sc.get(id, "paper"), Color.WHITE))
	_fx.status_colors = status_colors
	# v0.16 status icons (the theme's status/<id>.png), shared by the colleagues' heads and the HUD.
	var icons: Array = []
	for id in StatusTable.CORE_IDS:
		var rel := "status/%s.png" % id
		icons.append(pack.texture(rel) if ResourceLoader.exists(pack.dir + rel) else null)
	_fx.status_icons = icons
	# (floor 7's gate round 2: a status icon right over a style A figure's head, fx_view a_head)
	_fx.a_head = func(e: int) -> float:
		if _afig == null or e < 0 or e >= sim.enemies.count:
			return 0.0
		var t: int = sim.enemies.type[e]
		var fid: String = _afig_ids[t] if t >= 0 and t < _afig_ids.size() else ""
		if fid.is_empty() or not _afig.has(fid):
			return 0.0
		return float(_a_head_up.get(e, _afig.height(fid) - FEET))
	add_child(_fx)
	var shots: Dictionary = _enemy_shot_specs()
	# A shape the theme does not draw falls back to its first enemy-shot sprite.
	var fallback: Dictionary = shots.values()[0] if not shots.is_empty() else {"sprite": pack.meta["projectileDefaults"]["bullet"], "orient": "fixed"}
	for shape in EnemyShotPool.SHAPES:
		_add_eshot_layer(shots.get(shape, fallback))
	# v0.13 what each colleague throws (theme.json enemyShotLooks: enemy id -> {shape: look}):
	# a layer per look, and per enemy type the layer of each shape (the shape's own by default).
	var looks: Dictionary = _enemy_shot_looks()
	var look_layer := {}
	_eshot_look.clear()
	for def in pack.enemy_defs():
		var row := PackedInt32Array()
		var mine: Dictionary = looks.get(str(def.get("id", "")), {})
		for s in EnemyShotPool.SHAPES.size():
			var look := str(mine.get(EnemyShotPool.SHAPES[s], ""))
			if look.is_empty() or not shots.has(look):
				row.append(s)
				continue
			if not look_layer.has(look):
				look_layer[look] = _eshot_layers.size()
				_add_eshot_layer(shots[look])
			row.append(int(look_layer[look]))
		_eshot_look.append(row)
	for k in CoreSim.MAX_FAMILIARS:
		var fs := Sprite2D.new()
		fs.centered = false
		fs.material = _rim_mat
		fs.visible = false
		_enemy_root.add_child(fs)
		_familiar_sprites.append(fs)
	_player = Sprite2D.new()
	_player.material = _rim_mat
	_player.texture = pack.texture(pack.meta["player"]["sprite"])
	_player_idle_strip = false
	_player.hframes = int(pack.meta["player"].get("frames", 1))
	_player.centered = false
	_player.offset = Vector2(-_player.texture.get_width() / _player.hframes / 2.0, -_player.texture.get_height()).floor()
	# v0.17 round 10: the player stands in the y-sorted crowd (who is in front reads as depth), and
	# a flat silhouette shows it through a colleague in front of it (_update_ghost).
	_enemy_root.add_child(_player)
	_player_ghost = Sprite2D.new()
	_player_ghost.centered = false
	_player_ghost.visible = false
	var gm := ShaderMaterial.new()
	gm.shader = preload("res://game/ghost.gdshader")
	# Anim pass round 5 (both reviewers of round 4: the warm outline read like a threat contour or
	# merged with warm coats): ice cyan, apart from every tell colour (lemon, vermilion, orchid,
	# yellow, orange, lilac) and from the warm-white hit flash.
	gm.set_shader_parameter("tint", GHOST_TINT)
	_player_ghost.material = gm
	add_child(_player_ghost)
	# Anim pass round 5: the held tells' contours over the crowd (under the player's see-through
	# outline, the front furniture and the effects).
	_tell_root = Node2D.new()
	add_child(_tell_root)
	var tm := ShaderMaterial.new()
	tm.shader = preload("res://game/tellghost.gdshader")
	for k in TELL_GHOSTS:
		var tg := Sprite2D.new()
		tg.centered = false
		tg.visible = false
		tg.material = tm
		_tell_root.add_child(tg)
		_tell_ghosts.append(tg)
	_room_front = preload("res://game/room_view.gd").new()
	_room_front.pal = pal
	_room_front.pack = pack
	_room_front.front = true
	add_child(_room_front)
	# Draw order: room, player shots, enemies and template furniture (y-sorted), player, the
	# furniture in front of the player, front props, light and vignette, effects, enemy shots, HUD,
	# hitbox. Enemy shots stay above every sprite (readability, style guide §3).
	move_child(_tell_root, _fx.get_index())
	move_child(_player_ghost, _fx.get_index())
	move_child(_room_front, _fx.get_index())
	# The template furniture: sprites in the y-sorted root, and its occluding part over the player.
	_drift = preload("res://game/drift_layer.gd").new()
	_drift.pack = pack
	add_child(_drift)
	move_child(_drift, _trails.get_index())
	for k in 3:
		var g := Sprite2D.new()
		g.centered = false
		g.visible = false
		g.material = _rim_mat
		_enemy_root.add_child(g)
		_greats.append(g)
	_props = preload("res://game/prop_layer.gd").new()
	_props.pack = pack
	_props.sort_root = _enemy_root
	_props.player = _player
	add_child(_props)
	move_child(_props, _room_front.get_index())
	_objects = preload("res://game/object_layer.gd").new()
	_objects.pack = pack
	_objects.rim_mat = _rim_mat
	_objects.sort_root = _enemy_root
	# (phase 3: the wall pieces keep clear of the objects and the furniture in the back-wall row)
	# (code review 3 L3: everything the objects and the template stand in the room, read once per
	# room when both layers are built for it; null until then)
	_room_view.a_more = func():
		if not _objects.ready_for(sim.room) or not _props.ready_for(sim.room):
			return null
		var out: Array = []
		for sp in _objects.a_standing() + _props.a_standing():
			out.append(Rect2((sp as Sprite2D).position + (sp as Sprite2D).offset, (sp as Sprite2D).texture.get_size()))
		return out
	add_child(_objects)
	# Floor-level objects (screen debris) draw over the room and under shots and characters.
	move_child(_objects, _trails.get_index())
	# Lore round 3: Azathoth himself (game/god_view.gd), over the floor, under the object layer.
	_god = GodView.new()
	_god.pack = pack
	_god.floor_node = _room_view
	add_child(_god)
	move_child(_god, _objects.get_index())
	# Anim pass round 5: the things freed colleagues dropped, on the floor over the debris.
	_drops = Node2D.new()
	add_child(_drops)
	move_child(_drops, _trails.get_index())
	for k in DROP_POOL:
		var ds := Sprite2D.new()
		ds.centered = false
		ds.visible = false
		_drops.add_child(ds)
		_drop_sprites.append(ds)
		# (round 5, Opus: a contact shadow under it, so it lies on the floor and reads at 1x)
		var dsh := Sprite2D.new()
		dsh.name = "shadow"
		dsh.show_behind_parent = true
		dsh.centered = true
		ds.add_child(dsh)
	_fx.dust_frames.assign(pack.meta.get("props", {}).get("dust", []).map(func(rel): return pack.texture(rel)))
	_fx.boom_frames.assign(pack.meta.get("props", {}).get("boom", []).map(func(rel): return pack.texture(rel)))
	var spark_rel: String = pack.meta.get("props", {}).get("spark", "")
	_fx.spark_tex = pack.texture(spark_rel) if not spark_rel.is_empty() else null
	# v0.3 wearables: one overlay per theme wearable, over the player in theme.json order.
	for key in pack.meta.get("wear", {}):
		if str(key).begins_with("_"):
			continue
		var w := Sprite2D.new()
		w.texture = pack.texture(pack.meta["wear"][key])
		w.hframes = WEAR_FRAMES
		w.centered = false
		w.offset = _player.offset
		w.visible = false
		w.set_meta("wear", key)
		w.set_meta("rel", str(pack.meta["wear"][key]))
		# v0.15f (Mark, 18 Dec 2026, preview forms-1: "Mutations need to be more clear ...
		# everything cramped together is not an option"): the mutations grow behind the body
		# (theme.json `wear_behind`), so no face, hair, beard, glasses or Super Senior form is
		# ever covered; only what reaches out past the figure shows.
		w.show_behind_parent = (pack.meta.get("wear_behind", []) as Array).has(key)
		_player.add_child(w)
		_wear_sprites.append(w)
	_align_wear()
	# v0.15i (Mark, 19 Dec 2026: "Tentacles beweegt ook als er een enemy komt? (it lashed out)"):
	# the tentacle drawn by code while it rises or whips, behind the body like its strip.
	_tentacle = TentacleView.new()
	_tentacle.setup(pack.meta.get("tentacle", {}))
	_player.add_child(_tentacle)
	# v0.15m: it grows from the back, behind the wings and the gills: drawn right after its strip
	# (theme.json `wear` order: m_tentacle before m_wings), not over the other mutations.
	for w in _wear_sprites:
		if str(w.get_meta("wear")) == str(_tentacle.cfg.get("wear", "")):
			_player.move_child(_tentacle, w.get_index() + 1)
			break
	# Light pools and vignette over the room, the player shots and the characters, under effects,
	# enemy shots, the HUD and the hitbox.
	_light = preload("res://game/light_view.gd").new()
	_light.pack = pack
	_light.pal = pal
	add_child(_light)
	move_child(_light, _fx.get_index())
	# Anim pass round 2: the light-and-particle overlay trial, off unless asked for (--light-fx, or
	# ?lightfx=1 on the Web); game/light_fx.gd.
	if config.get("light_fx", false) or _web_flag("lightfx"):
		var lfx: Node2D = preload("res://game/light_fx.gd").new()
		lfx.pack = pack
		lfx.pal = pal
		lfx.host = self
		add_child(lfx)
		move_child(lfx, _fx.get_index())
	_hud = preload("res://game/hud.gd").new()
	_hud.pal = pal
	_hud.pack = pack
	_hud.status_icons = _fx.status_icons
	_hud.words_often = config.get("barks_often", false)
	_hud.objects = _objects
	add_child(_hud)
	# v0.8 music: not for the bot, tests and screenshots (and nothing to hear headless).
	_music = MusicPlayer.new()
	add_child(_music)
	_sfx = SfxPlayer.new()
	add_child(_sfx)
	if not config.get("bot", false) and not config.has("screenshot") and DisplayServer.get_name() != "headless":
		_music.setup(pack)
		_sfx.setup(pack)
		_load_music_settings()
	elif config.get("bot", false) and config.get("audio", false) and DisplayServer.get_name() != "headless":
		# v0.15c --audio (preview clips, docs/how-to/polish-previews.md): the bot's run with the
		# music and the sound effects at their defaults; the player's settings are never read or
		# written. Both start live at once (nobody clicks in a capture).
		_music.setup(pack)
		_sfx.setup(pack)
		_music.apply_volume()
		_sfx.apply_volume()
		_sfx.live = true
	_load_hints()
	# v0.8 turrets (tray 2): the printer standing where the player put it.
	for k in 4:
		var ts := Sprite2D.new()
		ts.texture = pack.texture(str(pack.meta.get("room", {}).get("printer", "")))
		ts.centered = false
		ts.visible = false
		_turret_sprites.append(ts)
		_enemy_root.add_child(ts)
	# The touch controls (v0.2), see-through, over the room and the HUD.
	_touch = preload("res://game/touch_controls.gd").new()
	_touch.pal = pal
	_touch.font = _hud._small
	_touch.slip_bottom_fn = _hud.slip_bottom
	add_child(_touch)
	_pause = PauseMenu.new()
	_pause.pack = pack
	_pause.pal = pal
	_pause.visible = false
	add_child(_pause)
	# The hitbox is drawn last, on top of everything including HUD text (style guide §3 rule 1).
	_hitbox = preload("res://game/hitbox_view.gd").new()
	_hitbox.pal = pal
	add_child(_hitbox)


## v0.17 the aim things of a type with an `anim.aim` sheet: a SpriteAtlas per 16 px cell (A, B, C),
## null for an empty cell; [] without one.
func _aim_sets(def: Dictionary) -> Array:
	var anim = def.get("anim", null)
	if not anim is Dictionary or str(anim.get("aim_sheet", "")).is_empty():
		return []
	var rel := str(anim["aim_sheet"])
	if not ResourceLoader.exists(pack.dir + rel):
		return []
	var img := pack.texture(rel).get_image()
	img.decompress()
	var out := []
	for i in img.get_width() / 16:
		var cellimg := img.get_region(Rect2i(i * 16, 0, 16, mini(16, img.get_height())))
		out.append(null if cellimg.is_invisible() else SpriteAtlas.build(cellimg, true))
	return out


## v0.4: the enemy textures of corruption stage `stage` (0 human .. 3 eldritch): per type the
## highest variant at or below the stage (enemies.json `variants`), else its own sprite.
func _set_stage(stage: int) -> void:
	if stage == _stage:
		return
	_stage = stage
	if not _stage_cache.has(stage):
		var glow: Dictionary = pack.meta.get("lighting", {}).get("eyeGlow", {})
		var colour: Color = pal.get(glow.get("color", "possessed"), Color(0.18, 0.89, 0.77))
		var textures: Array[Texture2D] = []
		var glows: Array = []
		var anims: Array = []
		var anim_glows: Array = []
		for def in pack.enemy_defs():
			var anim: Dictionary = def.get("anim", {}) if def.get("anim", null) is Dictionary else {}
			var arel := EnemyAnim.sheet_for(anim, stage) if not anim.is_empty() else ""
			var atex: Texture2D = pack.texture(arel) if not arel.is_empty() and ResourceLoader.exists(pack.dir + arel) else null
			# Lore phase 2: a sheet for the type's last phase (anim.phase_sheet {below, sheet,
			# variants}: B.U.D.D.Y. 2.0's cracked screen), swapped in under `below` of its hit points.
			# Lore phase 3: or a list of them (anim.phase_sheets: Nyarlathotep's masks), each under its own `below`.
			var phs: Array = []
			if anim.get("phase_sheet", null) is Dictionary:
				phs.append(anim["phase_sheet"])
			for e in anim.get("phase_sheets", []):
				if e is Dictionary:
					phs.append(e)
			var built: Array = []
			for ph in phs:
				var prel := EnemyAnim.sheet_for(ph, stage)
				if not prel.is_empty() and ResourceLoader.exists(pack.dir + prel):
					built.append([float(ph.get("below", 0.5)), pack.texture(prel)])
			if not built.is_empty():
				built.sort_custom(func(a, b): return a[0] < b[0])
				_phase_sheets[[stage, anims.size()]] = built
			anims.append(atex)
			# v0.17 the drawn sheets' eyes are small: a 1 px halo, softer, so the face still reads.
			anim_glows.append(_glow_texture(atex, colour, 1, 0.55) if _glow_strength > 0.0 and atex != null else null)
			var rel: String = def["sprite"]
			var variants: Dictionary = def.get("variants", {})
			for k in range(stage, 0, -1):
				if variants.has(str(k)):
					rel = variants[str(k)]
					break
			var tex := pack.texture(rel)
			textures.append(tex)
			# Enemy unify pass (28 Dec 2026): a strip's eyes glow as a sheet's do (a 1 px halo, the
			# same peak and ANIM_GLOW below); the 2 px halo at 0.9 out-shone the redrawn colleagues.
			glows.append(_glow_texture(tex, colour, 1, 0.55) if _glow_strength > 0.0 and tex != null else null)
		_stage_cache[stage] = [textures, glows, anims, anim_glows]
	_enemy_textures = _stage_cache[stage][0]
	_glow_textures = _stage_cache[stage][1]
	_anim_textures = _stage_cache[stage][2]
	_anim_glows = _stage_cache[stage][3]


## The glow around the possessed teal pixels (eyes, earpieces) of a character strip: each teal
## pixel lights its neighbours within 2 px, fading out, in `colour`. Drawn additively on top.
static func _glow_texture(tex: Texture2D, colour: Color, radius := 2, peak := 0.9) -> Texture2D:
	var img := tex.get_image()
	img.decompress()
	var w := img.get_width()
	var h := img.get_height()
	var glow := PackedFloat32Array()
	glow.resize(w * h)
	var found := false
	for y in h:
		for x in w:
			var c := img.get_pixel(x, y)
			if c.a < 0.5 or not (c.g > 0.59 and c.b > 0.51 and c.r < 0.59 and c.g - c.r > 0.23):
				continue
			found = true
			for dy in range(-radius, radius + 1):
				for dx in range(-radius, radius + 1):
					var nx := x + dx
					var ny := y + dy
					if nx < 0 or ny < 0 or nx >= w or ny >= h:
						continue
					var v := 1.0 - sqrt(float(dx * dx + dy * dy)) / float(radius + 1)
					glow[ny * w + nx] = maxf(glow[ny * w + nx], v)
	if not found:
		return null
	var out := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for i in glow.size():
		var v := glow[i]
		if v > 0.0:
			# Two steps, so the glow stays a pixel-art halo instead of a smooth blur.
			var q := peak if v > 0.6 else peak * 0.5
			out.set_pixel(i % w, i / w, Color(colour.r, colour.g, colour.b, q))
	return ImageTexture.create_from_image(out)


func _atlas(rel: String, rotate: bool, beam_length: int = 0, tint: Color = Color.WHITE) -> SpriteAtlas:
	var key := "%s|%s|%d|%s" % [rel, rotate, beam_length, tint.to_html()]
	if not _atlas_cache.has(key):
		var tex := pack.texture(rel)
		# (a style A picture's pixels are the buffer's: 4/3 to a layout unit)
		var native: bool = tex.has_meta("native")
		# (not by `native`: the beam's picture is asked for before the look is set, so the pack
		# hands back the game's own; that is why a style A beam was the game's white bar)
		if beam_length > 0 and pack.has_style(rel):
			# Style A draws a beam's sixteen directions itself (rim, pale core, a tail that
			# tapers and breaks; the tint on the core only): game/stylea/shots.gd.
			var ba := StyleShots.beam_atlas(pack, rel, maxi(1, roundi(beam_length * GameView.SCALE * GameView.A_K)), tint)
			if ba != null:
				_atlas_cache[key] = ba
				return ba
		var img := tex.get_image()
		if beam_length > 0:
			img = SpriteAtlas.stretch_beam(img, maxi(1, roundi(beam_length * GameView.SCALE * (GameView.A_K if native else 1.0))))
		if tint != Color.WHITE:
			img = SpriteAtlas.tinted(img, tint, pal.get("player-shot", Color(0.66, 0.94, 1.0)))
		_atlas_cache[key] = SpriteAtlas.build(img, rotate)
		if native:
			_atlas_cache[key].unit = 1.0 / GameView.A_K
	return _atlas_cache[key]


## The projectile look from the build (style guide §4.3): skin, orientation, trail, tint.
func _apply_look() -> void:
	if sim == null or _shots == null:
		return
	_fx.dust_on = held.any(func(it): return "fx:dust" in it.tags)
	var b := sim.build
	var rel := ""
	if b.skin.has("item"):
		rel = b.skin["skin"]
		_skin_orient = b.skin.get("orient", "velocity")
	else:
		rel = pack.meta["projectileDefaults"].get(b.render_mode, pack.meta["projectileDefaults"]["bullet"])
		_skin_orient = "velocity"
	var beam_len := 0
	if b.render_mode == "laser":
		for m in b.shape_sources:
			if m.id == "laser":
				beam_len = maxi(beam_len, int(m.params["length"]))
	_laser_offset = beam_len / 2.0
	# projectileTint only tints the theme default skin and the beam, never the rim and never an
	# object skin (style guide §4.2); highest quality wins, ties to the item picked up last.
	var tint := Color.WHITE
	if not b.skin.has("item") or b.render_mode == "laser":
		var best_q := -1
		for it in b.items:
			var t = it.visual.get("projectileTint", null)
			if t is String and it.quality >= best_q:
				best_q = it.quality
				tint = Color(t)
	var key := "%s|%d|%s|%s|%s" % [rel, beam_len, _skin_orient, b.trail, tint.to_html()]
	if key == _skin_key:
		return
	_skin_key = key
	# v0.17 round 4 (on the dark floor the 75 % shot read dim): SHOT_ALPHA.
	_shots.setup(_atlas(rel, _skin_orient != "fixed", beam_len, tint), ProjectileManager.MAX_ACTIVE, SHOT_ALPHA)
	_trail_on = not b.trail.is_empty() and pack.meta.get("trails", {}).has(b.trail)
	if _trail_on:
		_trails.setup(_atlas(pack.meta["trails"][b.trail], true), ProjectileManager.MAX_ACTIVE, 0.75)
	_trails.visible = _trail_on


func _physics_process(_delta: float) -> void:
	# The hint and start line follow the touch controls when they are on (v0.2); the options and
	# pause menus keep showing the chosen keyboard preset.
	_hud.scheme = "touch" if _touch.active and not _options_open and not _menu_open else scheme
	_hud.touch_on = _touch.active
	# The hitbox is drawn above the HUD (style guide §3 rule 1), but not above a menu or the
	# first screen's explainer.
	_hitbox.visible = not _hud.waiting and not _hud.options_open and _hud.menu_page < 0 and not _shift_choice and not _front_up() and not _pause_open \
		and _power_state == 0 and not _q3_ending
	_pause.visible = _pause_open and not _options_open and not _menu_open
	_pause.touch_on = _touch.active
	if _front != null:
		# v0.12: the touch sticks only in a run (or on its first screen), never over the menus.
		_touch.visible = _touch.active and not _front_on and not _options_open and not _menu_open and not _pause_open \
			and _power_state != 1 and not _q3_ending
		_front.touch_on = _touch.active
		_front.visible = _front_up() and not _options_open
	_touch.accept_input = _started and not _options_open and not _menu_open and not _pause_open
	# The pad's left stick steps through the front menus and the pause menu.
	_front_stick()
	# Touch: a tap on the uptime corner opens the character sheet (v0.17: its pages turn and it
	# closes in _menu_input, on any tap, also when it was opened from the pause menu).
	if _touch.take_menu() and _started and not _options_open and not _pause_open and not _menu_open:
		set_menu_open(true)
	if _music != null and not _music.live and _preview_audio():
		_music.start(sim)
	if _music != null and _music.live:
		_music.follow(sim, _delta)
	_phase4_frame(_delta)
	# Lore phase 4: while Rack 0 is off (black, then "On?") the office stands still, and it stays
	# still while the quarter's ending and the credits roll (the hall is cleared).
	if _q3_ending and not _hud.ending_on():
		_q3_ending = false
	# (also during the drain at the power-off: the cleared room, its rewards and the achievement
	# plate stay hidden until after the ending)
	var cine := _q3_ending or _power_state == 1
	_hud.cinematic = cine
	_objects.set_cinematic(cine)
	_god.cinematic = _q3_ending or (_power_state > 0 and _objects.drain_t < 0.0)
	_drops.visible = not cine
	# Round 3: in the dark and in the ending, nothing of the fight shows: no touch controls, no
	# drifting junk, no familiars.
	var cin := _q3_ending or _power_state > 0
	# (and a boss hall with `arena.still`, Rack 0's machine room, has no drifting office junk)
	var still := false
	if sim.floor_mode and sim.floor != null and sim.floor.room(sim.room_id).kind == "boss" and sim.floor.boss_type >= 0:
		var ar = pack.enemy_defs()[sim.floor.boss_type].get("arena", null)
		still = ar is Dictionary and bool(ar.get("still", false))
	_drift.visible = not cin and not still
	# Art pass (lore-q3 section 25): nor the fight's effects. The room stands still from the
	# power-off (the effects do not step), so a ring or a swing caught mid-air stayed on screen
	# through the whole ending (the "stray aura ring" of the reviews).
	_fx.visible = not cin
	# (the touch buttons come back for "On?": a tap on USE turns it on)
	if _q3_ending or _power_state == 1:
		_touch.visible = false
	if _power_state > 0 or _q3_ending:
		_render(false)
		return
	if not _started or _options_open or _menu_open or _pause_open or (_dev != null and _dev.visible) or (_front_up() and not config.has("screenshot")):
		_render(false)
		return
	if _shift_choice:
		_shift_input()
		_render(false)
		return
	# v0.17 hit-stop: a hit on the player or a boss or champion freed holds the world a few frames
	# (the sim simply does not step; nothing is skipped or drawn from an RNG).
	if _hitstop > 0:
		_hitstop -= 1
		_render(false)
		return
	var move := Vector2.ZERO
	var aim := -1
	if config.get("bot", false):
		bot.decide(sim)
		move = bot.move
		aim = bot.aim
		# v0.11 --hold-fire (screenshots): the bot walks but never shoots, so the colleagues live
		# long enough to show their tells.
		if config.get("hold_fire", false):
			aim = -1
		# v0.15b --transform (screenshots of the forms): the player stands still; v0.15f --stand
		# does the same without a transformation (the forms-2 preview's stills of the mutations).
		if config.get("transform", false) or config.get("stand", false):
			move = Vector2.ZERO
			aim = -1
	else:
		var touch_on: bool = _touch.active
		var r := read_controls(scheme,
			Input.get_vector("move_left", "move_right", "move_up", "move_down") + (_touch.move if touch_on else Vector2.ZERO),
			Input.get_vector("arrow_left", "arrow_right", "arrow_up", "arrow_down"),
			# Any push of the aim stick past its dead zone shoots (full length for read_controls).
			Input.get_vector("shoot_left", "shoot_right", "shoot_up", "shoot_down") + (_touch.aim_vec.normalized() if touch_on else Vector2.ZERO),
			# A touch also arrives as an emulated left click: with the touch controls on, the
			# mouse never aims (it would shoot at the thumb on the move stick).
			Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and not touch_on,
			_mouse_world() - sim.player_pos)
		move = r[0]
		aim = r[1]
	var use := false
	var card := false
	var power := false
	if config.get("bot", false):
		power = bot.power
		# Lore phase 4: the bot holds the power switch (only there: elsewhere the game's bot runs
		# have always played without the use button).
		use = bot.use and sim.finale_on
	else:
		# The touch USE and CARD buttons hand out one press each: held for this one tick (the sim
		# acts on the press).
		var touch_use: bool = _touch.take_action()
		var touch_card: bool = _touch.take_card()
		use = Input.is_action_pressed("use") or touch_use
		# Lore phase 4: a touch tap on USE holds the power switch for half a second (a tap is one
		# press; the switch wants a hold).
		if touch_use:
			# Each tap adds a third of the hold (three taps switch it off, quick or slow).
			_touch_hold_t = minf(_touch_hold_t + 1.0, 3.0)
		_touch_hold_t = maxf(_touch_hold_t - _delta, 0.0)
		if sim.finale_on and _touch_hold_t > 0.0:
			use = true
		card = Input.is_action_pressed("card") or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) or touch_card
		power = Input.is_action_pressed("power") or _touch.take_power()
		if _touch.take_god():
			toggle_kit_god()
		# v0.17 after a menu closes, a button still held from it (A or Space on "Resume", the click
		# on a line) is not a fresh press in the room: nothing is used, shot or played until all of
		# them are let go.
		if _hold_release:
			# (A finger resting on the screen also holds the emulated left button: not with touch.)
			var mouse_held: bool = not _touch.active and (Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT))
			if use or card or power or mouse_held:
				use = false
				card = false
				power = false
				if mouse_held:
					aim = -1
			else:
				_hold_release = false
		# v0.14 a water cooler in reach and nothing else to use: a fact or a joke.
		var pressed := use and not _use_was
		_use_was = use
		if pressed and sim.floor_mode and not sim.player_dead and _cooler_near() and sim.interactable_near() == null \
				and _objects.chest_near() == null and not _objects.terminal_near() and _objects.note_near() == null:
			_hud.say(tr("COOLER_NAME"), _line("COOLER_"))
			_cooler_hold = true
		# The cooler took the press: the sim sees no use until the button is let go (the tentacle
		# does not lash at a cooler).
		if not use:
			_cooler_hold = false
		if _cooler_hold:
			use = false
	_hud.cooler_near = sim.floor_mode and _cooler_near()
	_touch.power_ready = sim.senior_ready()
	var t0 := Time.get_ticks_usec()
	sim.step(move, aim, use, card, power)
	tick_ms = lerpf(tick_ms, (Time.get_ticks_usec() - t0) / 1000.0, 0.1)
	ticks += 1
	if config.has("boss_free") and ticks == int(config["boss_free"]):
		for e in sim.enemies.count:
			if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
				sim.damage_enemy(e, sim.enemies.hp[e] * 100.0 + 1.0, 0)
				break
	if _sfx != null:
		_sfx.follow(sim)
	_after_step()
	# --boom (screenshots): sets off the computer nearest the room's centre a few ticks before the
	# capture, so the picture shows a chain reaction.
	# (with --record: 60 ticks before the end, so the recording holds the whole burst)
	if config.get("boom", false) and (config.has("screenshot") or config.has("record")) and ticks == int(config.get("frames", 300)) - (60 if config.has("record") else 14):
		var best := -1
		for k in sim.room.breakable.size():
			if sim.room.breakable[k] != 0 and (best < 0 or Vector2(sim.room.obstacles[k].get_center()).distance_to(Vector2(480, 300)) < Vector2(sim.room.obstacles[best].get_center()).distance_to(Vector2(480, 300))):
				best = k
		if best >= 0:
			sim._hit_obstacle(best, CoreSim.SCREEN_HP)
	_render()
	if config.has("stress") and config.has("screenshot") and ticks == int(config.get("frames", 300)) - 24:
		_stress(int(config["stress"]))
	# `--record=<folder>` (with `--fixed-fps 60` and `--bot`): every third tick as a picture at the
	# buffer's own size, until `--frames` (the movie writer only knows the game's 480x270, which
	# is no use for style A's 640x360).
	if config.has("record") and ticks % 3 == 0:
		_record.call_deferred("%s/f%05d.png" % [str(config["record"]), ticks / 3], ticks >= int(config.get("frames", 300)))
	if config.has("screenshot") and ticks == int(config.get("frames", 300)):
		_capture.call_deferred(config["screenshot"])


## v0.14 true when a water cooler stands within reach of the player (game view only).
var _use_was := false
var _cooler_hold := false
func _cooler_near() -> bool:
	if _room_view == null or not sim.doors_open:
		return false
	for f in _room_view.coolers:
		if GameView.to_world(f).distance_to(sim.player_pos) <= CoreSim.USE_REACH + 20.0:
			return true
	return false


## v0.14 the frame of pose `pose` for enemy type `t` (<sprite base>-<pose>.png), or null.
var _pose_textures := {}
func _pose_texture(t: int, pose: String) -> Texture2D:
	var key := "%d:%s" % [t, pose]
	if not _pose_textures.has(key):
		var rel := str(pack.enemy_defs()[t].get("sprite", "")).replace(".png", "-%s.png" % pose)
		_pose_textures[key] = pack.texture(rel) if not rel.is_empty() and ResourceLoader.exists(pack.dir + rel) else null
	return _pose_textures[key]


## Lore round 3 (Mark, 27 Dec 2026: "Misschien de kamer groter"): the camera of a room larger than
## the screen. It follows the player, pulled a little towards the boss (arena `camera` {focus_dy:
## world units above the boss's feet, pull: 0-1}) so the god stays in view, eased, on whole pixels,
## and stops at the room's edges. An ordinary room: no camera (0, 0).
var _cam_f := Vector2.ZERO
var _cam_room: Object = null
func _update_cam() -> void:
	var room := sim.room
	if GameView.zoom_on:
		_update_zoom_cam()
		return
	var span := GameView.room_px(room) - Vector2(GameView.SIZE)
	if room == null or (span.x <= 0.0 and span.y <= 0.0) or _front_on:
		_cam_f = Vector2.ZERO
		GameView.cam = Vector2.ZERO
		_cam_room = room
		return
	span = span.max(Vector2.ZERO)
	var focus := GameView.to_screen_f(sim.player_pos)
	if sim.floor_mode and sim.floor != null and sim.floor.boss_type >= 0 and sim.floor.room(sim.room_id).kind == "boss":
		var cam_cfg = sim.enemy_defs[sim.floor.boss_type].get("arena", {}).get("camera", null)
		if cam_cfg is Dictionary:
			for e in sim.enemies.count:
				if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
					var god: Vector2 = GameView.to_screen_f(sim.enemies.pos[e] + Vector2(0.0, float(cam_cfg.get("focus_dy", 0.0))))
					# (up and down it leans harder on him, `pull_y`, so his top stays clear of the HUD
					# as long as the player is not at the very front)
					var pull := float(cam_cfg.get("pull", 0.3))
					focus = Vector2(lerpf(focus.x, god.x, pull), lerpf(focus.y, god.y, float(cam_cfg.get("pull_y", pull))))
					break
	var want := (focus - Vector2(GameView.SIZE) / 2.0).clamp(Vector2.ZERO, span)
	if _cam_room != room:
		_cam_f = want
		_cam_room = room
	else:
		_cam_f = _cam_f.lerp(want, 0.12)
	GameView.cam = _cam_f.round()


## The pointer in world units (phase 3: through the zoomed world's camera while it is zoomed; the
## node's own position is the screen shake there, the camera is the world buffer's).
func _mouse_world() -> Vector2:
	if GameView.zoom_on:
		# (code review L1: the world's nodes draw at the shake `position` inside the zoomed buffer)
		return GameView.to_world(GameView.view_to_l(get_local_mouse_position() + position) - position)
	return GameView.to_world(get_local_mouse_position())


## Phase 3, style A's world zoomed (GameView.A_ZOOM): the screen shows a window of the room's frame
## (the 640 x 360 picture of an ordinary room, a hall's own larger one) 1 / A_ZOOM as large, in
## every room. The camera keeps the hero in the middle of what is seen across and 60% of the way
## down under the HUD's band, pulled towards a boss as the hall camera is (arena `camera`), eased, stops at the frame's edges
## (so a wall, a door at the edge, is on the screen whenever the hero is near it) and moves on whole
## buffer pixels. On the title screen and in the first frame of a room it stands where it wants.
const ZOOM_EASE := 0.12
func _update_zoom_cam() -> void:
	var room := sim.room
	var frame := Vector2(GameView.SIZE)
	if room != null:
		frame = frame.max(GameView.room_px(room))
	var vs := GameView.view_size()
	var focus := GameView.to_screen_f(sim.player_pos) if room != null else frame / 2.0
	if room != null and sim.floor_mode and sim.floor != null and sim.floor.boss_type >= 0 and sim.floor.room(sim.room_id).kind == "boss":
		var cam_cfg = sim.enemy_defs[sim.floor.boss_type].get("arena", {}).get("camera", null)
		if cam_cfg is Dictionary:
			for e in sim.enemies.count:
				if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
					var god: Vector2 = GameView.to_screen_f(sim.enemies.pos[e] + Vector2(0.0, float(cam_cfg.get("focus_dy", 0.0))))
					var pull := float(cam_cfg.get("pull", 0.3))
					focus = Vector2(lerpf(focus.x, god.x, pull), lerpf(focus.y, god.y, float(cam_cfg.get("pull_y", pull))))
					break
	# (a figure's reel, --reel-of: the camera keeps that figure in the middle, so its crop, cut from
	# the world's own buffer, _record, never runs off what the buffer holds)
	var reel := _reel_world()
	if room != null and reel.x > -1000.0:
		focus = GameView.to_screen_f(reel)
	# (the sums, with the band in the world's units: StyleZoom.cam_want)
	var want := StyleZoom.cam_want(room, focus, frame, vs, StyleZoom.BAND / GameView.vk())
	if _cam_room != room or _front_on:
		_cam_f = want
		_cam_room = room
	else:
		# (code review L9: as fast per second at 30 fps on the Web or at 144 Hz as at 60; at 60, and
		# so under --fixed-fps, the ease is ZOOM_EASE itself)
		var ease := ZOOM_EASE
		var n := get_process_delta_time() * 60.0
		if n > 0.0 and absf(n - 1.0) > 0.01:
			ease = 1.0 - pow(1.0 - ZOOM_EASE, minf(n, 10.0))
		_cam_f = _cam_f.lerp(want, ease)
	GameView.cam = (_cam_f * GameView.A_K).round() / GameView.A_K


## Where the figure of `--reel-of` stands (world units; x -10000 without one, or none of its type
## alive): the hero, or the first live enemy of that id.
func _reel_world() -> Vector2:
	var who := str(config.get("reel_of", ""))
	if who == "player":
		return sim.player_pos
	if not who.is_empty():
		for k in sim.enemies.count:
			if sim.enemies.alive[k] != 0 and str(pack.enemy_defs()[sim.enemies.type[k]].get("id", "")) == who:
				return sim.enemies.pos[k]
	return Vector2(-10000.0, -10000.0)


## One drawing layer of enemy shots (a sprite and how it turns: fixed, velocity, velocity4).
func _add_eshot_layer(spec: Dictionary) -> void:
	var layer := ProjectileLayer.new()
	var orient: String = spec.get("orient", "fixed")
	layer.setup(_atlas(spec["sprite"], orient != "fixed"), EnemyShotPool.MAX)
	add_child(layer)
	_eshot_layers.append(layer)
	_eshot_orient.append(orient)


## v0.5 per-floor identity: now and then the intercom of the floor (PA_<BAND>_n) as a toast.
func _intercom() -> void:
	if not sim.floor_mode or sim.player_dead:
		return
	_pa_wait -= CoreSim.DT
	if _pa_wait > 0.0:
		return
	# v0.13 (Mark, 16 Dec 2026: "PA announcements should be infrequent"): two to three minutes
	# apart (35-60 s before), and only between fights with nothing else on screen; else it waits.
	if not sim.doors_open or _hud.busy():
		_pa_wait = 6.0
		return
	_pa_wait = sim.rng.visual.randf_range(PA_GAP.x, PA_GAP.y)
	var line := _line("PA_%s_" % str(sim.band.get("id", "")).to_upper())
	if not line.is_empty():
		_hud.toast(line)


func _after_step() -> void:
	# v0.14 the Super Senior: the tier's name in the ticker and a shout over the player.
	if sim.ev_senior > 0:
		var key := "SENIOR_TIER_%d" % sim.ev_senior
		_hud.boss_intro(tr(key), tr(key + "_SUB"))
		# v0.15 the character's own shout, else the general one.
		var shout := _char_line("SENIOR_")
		if shout.is_empty():
			shout = _line("SENIOR_SHOUT_")
		if not shout.is_empty():
			_hud.free_bubble(GameView.to_view(sim.player_pos) + Vector2(0, -40) * GameView.vk(), shout, true)
	_char_barks()
	_intercom()
	_check_challenge()
	if not sim.floor_mode and sim.doors_open and not _loot_given:
		_loot_given = true
		_grant_item()
	# Through a door first, so the new room's entry events (title card, hints) are seen this tick.
	if sim.exit_door >= 0:
		sim.next_room()
		_loot_given = false
	_floor_events()
	if sim.ev_exit_held and not _shift_choice:
		_shift_choice = true
		_hud.shift_over(true)
	if sim.player_dead:
		_dead_time += CoreSim.DT
		if _dead_time >= RESTART_SECONDS:
			# The last run's bill stays on screen into the new run (the restart is quick).
			var bill: Array = _hud.say_texts()
			_new_run(_seed)
			if sim.token_rate > 0.0 and not bill[0].is_empty():
				_hud.say(bill[0], bill[1])
		elif _dead_time <= CoreSim.DT:
			_hud.toast(_down_line())
			# v0.17 the seed of the run that just ended, and that it can be played again.
			_hud.down_seed(_seed)
			if sim.token_rate > 0.0:
				_hud.say(tr("UI_FINAL_BILL") % _hud.money(sim.invoice), tr("UI_BILL_REACHED") % [sim.floor_index + 1, sim.level])


## v0.15r (Mark, 21 Dec 2026: "The shiterating joke. I still need it somewhere." and "Printer death
## scale issue"): the toast when the player goes down. Whoever took you down may have the last word
## (theme text DOWN_BY_<family>, else DOWN_BY_<id>: the printers say "Scale issue", the CEO his
## line); from the second down in a row on the same seed the CEO sends a memo (DOWN_AGAIN_).
func _down_line() -> String:
	_down_count = _down_count + 1 if _down_seed == _seed else 1
	_down_seed = _seed
	if sim.last_hit_by >= 0 and sim.last_hit_by < pack.enemy_defs().size():
		var killer: Dictionary = pack.enemy_defs()[sim.last_hit_by]
		for key in ["DOWN_BY_" + str(killer.get("family", "")).to_upper(), "DOWN_BY_" + str(killer.get("id", "")).to_upper()]:
			if key != "DOWN_BY_" and pack.string_keys.has(key):
				return tr(key)
	if _down_count >= 2 and pack.count_keys("DOWN_AGAIN_") > 0:
		return _line("DOWN_AGAIN_")
	return tr("UI_DOWN")


## v0.17 enemy slot k drawn from its sheet: the row and frame of its phase (EnemyAnim.pick), facing
## the player (or the way its move goes, with a dead zone so it does not flicker), its held tell
## coiled back along the line it will take (also up and down: the sprites face only left and
## right), the thrown thing in its hand turned to the aim (pre-rendered rotations), a flash when
## the line locks and just before it goes, a hit's flat white flash and knock-back in whole pixels.
func _draw_anim(k: int, t: int, sheet: Texture2D, moved: bool) -> void:
	var s := _enemy_sprites[k]
	var en := sim.enemies
	var cell: Vector2i = _anim_cells[t]
	if s.texture != sheet:
		s.texture = sheet
		s.hframes = EnemyAnim.COLS
		s.vframes = maxi(sheet.get_height() / maxi(cell.y, 1), 1)
		_anim_rows[t] = s.vframes
		s.offset = Vector2(-cell.x / 2.0, -cell.y).floor()
	var anim: Dictionary = pack.enemy_defs()[t]["anim"]
	var mvec: Vector2 = en.pos[k] - _enemy_last_anim[k] if _enemy_last_anim[k] != Vector2.ZERO else Vector2.ZERO
	var speed := mvec.length() / CoreSim.DT
	_enemy_last_anim[k] = en.pos[k]
	var id_k: int = en.id[k]
	# Round 9: the walk cycle advances with the ground covered (STRIDE_UNITS a frame).
	# Round 10: per type (enemies.json anim.stride: [walk, run] pixels a frame; the Core's units are
	# two to a pixel), and the run row when the sheet has one (_anim_rows).
	var has_run: bool = int(_anim_rows.get(t, 0)) > int(EnemyAnim.ROWS["run"][0])
	var strides: Array = anim.get("stride", [STRIDE_UNITS / 2.0, STRIDE_UNITS / 2.0 * 1.6])
	var run_now := has_run and EnemyAnim.running(sim, k, speed)
	var stride_u: float = maxf(float(strides[1 if run_now else 0]) * 2.0, 1.0)
	# Anim pass (25 Dec, agy round 10): the cycle is kept as a fraction of a whole cycle (0..1), so a
	# switch between the 6-frame walk and the 4-frame run keeps the foot that is forward (both rows
	# start their first half on the same foot); a colleague that stood, wound up or was hit starts
	# again from the contact frame instead of mid-stride.
	var nfr: int = int(EnemyAnim.ROWS["run"][1]) if run_now else int(anim.get("frames", {}).get("walk", EnemyAnim.ROWS["walk"][1]))
	var cyc: float = float(_walk_phase.get(id_k, 0.0))
	if str(_walk_row.get(id_k, "")) in ["walk", "run"]:
		_walk_stop[id_k] = -1
	elif int(_walk_stop.get(id_k, -1)) < 0:
		_walk_stop[id_k] = sim.tick
	elif sim.tick - int(_walk_stop[id_k]) >= WALK_RESTART:
		cyc = 0.0                                   # (round 2: only after a real stand, not a tick's push in a crowd)
	cyc = fposmod(cyc + speed * CoreSim.DT / (stride_u * float(nfr)), 1.0)
	_walk_phase[id_k] = cyc
	var wph: float = cyc * float(nfr)
	var got := EnemyAnim.pick(sim, k, anim, moved, speed, pack.enemy_defs()[t].get("attackIds", []), wph, has_run)
	_walk_row[id_k] = str(got[0])
	s.frame = mini(EnemyAnim.frame_index(str(got[0]), int(got[1])), s.hframes * s.vframes - 1)
	var base := GameView.to_screen(en.pos[k]) + Vector2(0, FEET)
	var off := Vector2.ZERO
	s.scale = Vector2.ONE
	s.rotation = 0.0
	# Facing: towards the player, held for FACE_HOLD ticks and only past a FACE_DEAD dead zone.
	var id: int = en.id[k]
	var want_left := sim.player_pos.x < en.pos[k].x
	var state: int = en.mv_state[k]
	var dir: Vector2 = en.mv_dir[k]
	# Round 8: the Stagiair's plant shows the line it picked: it faces it and coils back along it.
	var plant := state == EnemyPool.MV_NONE and en.mp_s[k] == 2 and en.move_pat[k] == EnemyPool.MP_DART
	if plant and en.mp_v[k].length_squared() > 1.0:
		dir = en.mp_v[k].normalized()
	if (state == EnemyPool.MV_WINDUP or state == EnemyPool.MV_DASH or plant) and absf(dir.x) > 0.05:
		want_left = dir.x < 0.0
		_face[id] = [want_left, sim.tick]
	elif state == EnemyPool.MV_NONE and speed > WALK_FACE_SPEED and absf(mvec.x) > absf(mvec.y) * 0.35 \
			and not (en.mp_s[k] == 2 and en.move_pat[k] in [EnemyPool.MP_DART, EnemyPool.MP_PATROL]) \
			and (not _face.has(id) or sim.tick - int(_face[id][1]) >= FACE_HOLD or _face[id][0] == (mvec.x < 0.0)):
		# Round 8 (Mark: the movement made no sense; it walked backwards at you): walking, it
		# faces where it goes; standing, winding up or striking, it faces you.
		want_left = mvec.x < 0.0
		_face[id] = [want_left, sim.tick]
	elif absf(sim.player_pos.x - en.pos[k].x) < FACE_DEAD or (_face.has(id) and sim.tick - int(_face[id][1]) < FACE_HOLD):
		want_left = _face[id][0] if _face.has(id) else want_left
	# Anim pass round 2: the hit row folds away from the player, so a colleague that is hit faces
	# the shot that landed (it may have been walking away), else the fold and the knock contradict.
	if str(got[0]) == "hit" and _hit_dir.has(id) and absf(Vector2(_hit_dir[id]).x) > 0.3:
		want_left = Vector2(_hit_dir[id]).x > 0.0
	if not _face.has(id) or _face[id][0] != want_left:
		_face[id] = [want_left, sim.tick]
	# Round 6: a turn reads as a turn: two ticks squashed after the facing changes.
	if s.flip_h != want_left:
		_turn_tick[id] = sim.tick
	s.flip_h = want_left
	# Round 9: a turn shows the drawn turn frame (row 11) for TURN_TICKS when the sheet has it.
	var since_turn := sim.tick - int(_turn_tick.get(id, -100))
	if since_turn >= 0 and since_turn < TURN_TICKS and state == EnemyPool.MV_NONE and s.vframes > int(EnemyAnim.ROWS["turn"][0]) \
			and str(got[0]) in ["idle", "walk", "run"]:
		s.frame = EnemyAnim.frame_index("turn", 0)
	var side := -1.0 if want_left else 1.0
	var fill := EnemyPhase.fill(sim, k) if state == EnemyPool.MV_WINDUP else 0.0
	var tell := str(got[0]).begins_with("windup") and state == EnemyPool.MV_WINDUP
	var glint := false
	if tell:
		# Coil back along the line, 2D: the body says which way, also straight up or down.
		var coil := clampf(fill / EnemyAnim.WINDUP_HELD, 0.0, 1.0)
		off -= (dir * COIL_PX * coil).round()
		if fill > EnemyAnim.WINDUP_HELD:
			# The held tell trembles across the line, faster towards the release.
			var rate := 3 if fill < 0.85 else 1
			off += (dir.orthogonal() * float((sim.tick / rate + id) % 3 - 1)).round()
		# The line locks (the aim stops following) and the last moment before it goes: the thing
		# in the hand glints white.
		var at_idx := int(en.mv_attack[k])
		var defs_at: Array = pack.enemy_defs()[t].get("attacks", [])
		var track := float(defs_at[at_idx].get("track", CoreSim.TRACK)) if at_idx < defs_at.size() else CoreSim.TRACK
		glint = absf(fill - track) * en.mv_len[k] < 0.035 or en.mv_t[k] < 0.05
	# Round 8: a plant or a spot pulses just before it goes, like a wind-up.
	if state == EnemyPool.MV_NONE and en.mp_s[k] == 2 and en.move_pat[k] in [EnemyPool.MP_DART, EnemyPool.MP_PATROL] and en.mp_t[k] < 0.08:
		glint = true
	elif plant:
		off -= (dir * COIL_PX).round()
	elif state == EnemyPool.MV_DASH:
		off += (dir * 2.0).round()
	elif state == EnemyPool.MV_PHASE:
		off += Vector2(float((sim.tick + id) % 3 - 1) * 2.0, float((sim.tick / 2) % 2))
	# v0.17 hops: a dodge, the Printer's scoot (anchor pattern) lift the drawn frame.
	var hop := sim.dodge_fill(k)
	if hop >= 0.0 and state == EnemyPool.MV_NONE:
		off.y -= roundf(5.0 * sin(hop * PI))
	elif en.move_pat[k] == EnemyPool.MP_ANCHOR and en.mp_s[k] == 1 and state == EnemyPool.MV_NONE:
		var mv: Dictionary = pack.enemy_defs()[t].get("move", {})
		var h := clampf(1.0 - en.mp_t[k] / maxf(float(mv.get("hop", 0.35)), 0.01), 0.0, 1.0)
		off.y -= roundf(6.0 * sin(h * PI))
	var since := sim.tick - en.hurt_tick[k]
	if en.hurt_tick[k] >= 0 and since >= 0 and since < HIT_TICKS:
		var u := 1.0 - float(since) / HIT_TICKS
		var amp := 0.5 if en.rank[k] >= 1 else 1.0
		# Round 8: along the shot that landed (sim ev_hits), 5 px easing out (a boss half).
		var away: Vector2 = _hit_dir.get(id, (en.pos[k] - sim.player_pos).normalized())
		off += (away * 6.0 * u * u * amp).round()
		# v0.17 round 4: the body gives: squashed wide and low for two ticks, then a tick stretched
		# tall, then back (scaled about the feet; a boss gives half as much).
		# Round 8: the give is a whole-pixel dip (a scaled squash broke the 1 px outline); the hit
		# row draws the squash itself.
		if since < 2:
			off.y += 1.0
	s.position = base + off
	# The flash: two ticks, at most once every FLASH_GAP ticks (under fire it never stays white).
	# Round 6: a boss, a champion and anyone winding up flash one tick, half strength, at most
	# every FLASH_GAP_BIG ticks: under fire their pose and their tell stay readable.
	var big: bool = en.rank[k] >= 1 or pack.enemy_defs()[t].get("boss", false) or state == EnemyPool.MV_WINDUP
	var span := 1                                   # anim pass round 2: one white tick, so the hit pose shows in colour
	var gap := FLASH_GAP_BIG if big else FLASH_GAP
	var flash := false
	if en.hurt_tick[k] >= 0 and since >= 0 and since < span:
		var last: int = _flash_tick.get(id, -1000)
		if sim.tick - last >= gap or sim.tick - last < span:
			if sim.tick - last >= gap:
				_flash_tick[id] = sim.tick
			flash = true
	var tn: Color = _tint_of(en.type[k])
	s.modulate = (SOFT_FLASH if big else HIT_FLASH) if flash else tn
	# v0.17 round 4: every tell's contour pulses white at the lock and just before it goes (the
	# shader reads a blue of 2 or more as the pulse; silhouette.gdshader).
	if glint and not flash:
		s.modulate = Color(tn.r, tn.g, tn.b + 2.0, tn.a)
	# (Round 3: no z lift for a colleague in a tell: it drew it over the player and the front walls;
	# the crowd keeps its distance instead, CoreSim SPACE.)
	s.z_index = 0
	if str(got[0]).begins_with("windup") and int(got[1]) == 2:      # (also the Stagiair's plant: a told dash)
		_held_now.append(k)
	_draw_aim(k, t, s, str(got[0]), int(got[1]), dir, want_left)
	var dash_lock := glint and state == EnemyPool.MV_WINDUP and EnemyPhase.move_kind(sim, k) == "dash"
	if dash_lock and _sfx != null and absi(sim.tick - int(_lock_tick.get(id, -1000))) > 30:
		# Round 8: a dash's lock is heard too (it tracks you until then).
		_lock_tick[id] = sim.tick
		_sfx.lock_at(en.pos[k])
	if glint and _aim_sprites[k].visible:
		_aim_sprites[k].modulate = HIT_FLASH
		# v0.17 round 4: the lock is heard too, a dull click from that side (once per wind-up).
		if _sfx != null and absi(sim.tick - int(_lock_tick.get(id, -1000))) > 30:
			_lock_tick[id] = sim.tick
			_sfx.lock_at(en.pos[k])
	_shadow(k, cell, off)
	var g := _glow_sprites[k]
	var gt: Texture2D = _anim_glows[t] if t < _anim_glows.size() else null
	g.visible = gt != null
	if gt != null:
		if g.texture != gt:
			g.texture = gt
			g.hframes = s.hframes
			g.vframes = s.vframes
			g.offset = s.offset
		g.frame = s.frame
		g.flip_h = s.flip_h
		g.self_modulate.a = _glow_strength * ANIM_GLOW * STAGE_GLOW[clampi(_stage, 0, 3)] * (0.75 + 0.25 * sin(sim.tick * 0.08 + en.id[k]))


## v0.17 a contact shadow under a drawn colleague (the sheets have none baked in): a dark ellipse
## under the feet that stays on the floor and shrinks while it is off the ground.
func _shadow(k: int, cell: Vector2i, off: Vector2, only_w := 0) -> void:
	if only_w > 0:                      # (round 5: only build the shadow texture of that width)
		_shadow_tex[only_w] = _shadow_texture(only_w)
		return
	var s := _enemy_sprites[k]
	var sh: Sprite2D = s.get_node_or_null("shadow")
	if sh == null:
		sh = Sprite2D.new()
		sh.name = "shadow"
		sh.show_behind_parent = true
		sh.centered = true
		s.add_child(sh)
	var w := 26 if cell.x >= 56 else 20
	if not _shadow_tex.has(w):
		_shadow_tex[w] = _shadow_texture(w)
	sh.texture = _shadow_tex[w]
	sh.visible = true
	# The shadow stays on the floor: undo the lift, keep the sideways shift.
	sh.position = Vector2(0, -2 - minf(off.y, 0.0))
	sh.rotation = 0.0                  # (a strip type's pose may have turned it: `_strip_shadow`)
	var lift := clampf(-off.y / 6.0, 0.0, 0.5)
	sh.scale = Vector2(1.0 - lift, 1.0 - lift)


## Enemy unify pass (28 Dec 2026): the same contact shadow under a type that still walks on an old
## strip, so a room of old and new colleagues stands on one floor. The strips had a dithered shadow
## baked into their bottom rows; art/v017/unify.py took it out, so this is the only one (it would
## have lifted, turned and flashed with the sprite). `feet`: where its feet are when it stands. The
## strip's pose (game/enemy_pose.gd) scales, turns and lifts the sprite; the shadow is its child, so
## that is undone here: it stays flat on the floor under the feet and only shrinks while the figure
## is off the ground.
func _strip_shadow(k: int, feet: Vector2) -> void:
	var s := _enemy_sprites[k]
	var sh := _shadow_child(s)
	var sc := Vector2(maxf(absf(s.scale.x), 0.01), maxf(absf(s.scale.y), 0.01))
	var lift := clampf((feet.y - s.position.y) / 6.0, 0.0, 0.5)
	# On the floor under the soles (which stand `_strip_gap` rows above the cell's bottom, where
	# the baked shadow was), under the sprite's own x (as `_shadow` does).
	var at := Vector2(0.0, feet.y - s.position.y - 2.0 - _strip_gap(s.texture, s.hframes))
	sh.position = at.rotated(-s.rotation) / sc
	sh.rotation = -s.rotation
	sh.scale = Vector2(1.0 - lift, 1.0 - lift) / sc


## The contact shadow node of a strip's sprite (made on first use), at the width for its cell.
func _shadow_child(s: Sprite2D) -> Sprite2D:
	var sh: Sprite2D = s.get_node_or_null("shadow")
	if sh == null:
		sh = Sprite2D.new()
		sh.name = "shadow"
		sh.show_behind_parent = true
		sh.centered = true
		s.add_child(sh)
	var cw := s.texture.get_width() / maxi(s.hframes, 1)
	# (a style A figure shows one cell of its sheet; its shadow is as wide as its class)
	if s.region_enabled:
		cw = 60 if s.region_rect.size.y >= 57.0 else 44
	var w := 40 if cw >= 80 else (26 if cw >= 56 else (20 if cw >= 30 else 12))
	if not _shadow_tex.has(w):
		_shadow_tex[w] = _shadow_texture(w)
	sh.texture = _shadow_tex[w]
	sh.visible = true
	return sh


## Empty rows under the lowest opaque pixel of a strip's first frame, the standing one (the old
## strips stand 2 px above their cell's bottom, where their baked shadow used to be; the walk's
## dip frame sinks into those rows). Read once per texture.
var _strip_gaps := {}
func _strip_gap(tex: Texture2D, frames := 1) -> float:
	if not _strip_gaps.has(tex):
		var img := tex.get_image()
		if img.is_compressed():
			img.decompress()
		var gap := 0
		var found := false
		for y in range(img.get_height() - 1, maxi(img.get_height() - 9, -1), -1):
			for x in img.get_width() / maxi(frames, 1):
				if img.get_pixel(x, y).a > 0.99:
					found = true
					break
			if found:
				break
			gap += 1
		_strip_gaps[tex] = float(gap) if found else 0.0
	return _strip_gaps[tex]


## Style A, phase 2 (the gate of floor 2: "the shadows show as a dot mesh on the carpet"): on a
## department's floor a shadow is that floor's darkest tone, flat; the Helpdesk's translucent
## black lands on its teal's own dark, a department's floor it does not.
const A_SHADOW := {"open": "#1E2230", "hr": "#302A2F", "marketing": "#0E1B23",
	"service": "#14121C", "server": "#14121C", "board": "#0B0E14"}
func _shadow_texture(w: int) -> ImageTexture:
	var img := Image.create(w, 6, false, Image.FORMAT_RGBA8)
	var flat := str(A_SHADOW.get(_room_view.look, "")) if GameView.style_a and _room_view != null else ""
	for y in 6:
		for x in w:
			var dx := (x + 0.5 - w / 2.0) / (w / 2.0)
			var dy := (y + 0.5 - 3.0) / 3.0
			if dx * dx + dy * dy <= 1.0:
				img.set_pixel(x, y, Color(flat) if not flat.is_empty() else Color(0.043, 0.039, 0.07, 0.62))      # (round 4: 0.45 hardly showed; the feet plant)
	return ImageTexture.create_from_image(img)


## v0.17 the thrown thing in the hand of a directional tell (enemies.json `anim.aim`: the sheet of
## things pointing right, one cell per row set, and the hand per set in the held tell and the
## strike frame), turned to the aim with the pre-rendered rotations of SpriteAtlas.
func _draw_aim(k: int, t: int, s: Sprite2D, row: String, frame: int, dir: Vector2, left: bool) -> void:
	var a := _aim_sprites[k]
	a.visible = false
	var held := row.begins_with("windup") and frame == 2
	var strike := row.begins_with("attack") and frame == 0
	if not (held or strike) or t >= _aim_atlases.size() or _aim_atlases[t].is_empty():
		return
	var rs := row.substr(row.find("_") + 1) if row.contains("_") else "a"
	var set_i: int = {"a": 0, "b": 1, "c": 2}.get(rs, 0)
	var atlas: SpriteAtlas = _aim_atlases[t][set_i] if set_i < _aim_atlases[t].size() else null
	var hands: Dictionary = pack.enemy_defs()[t]["anim"].get("aim", {}).get(["A", "B", "C"][set_i], {})
	if atlas == null or hands.is_empty():
		return
	var hand: Array = hands.get("tell" if held else "strike", [0, 0])
	var hx := float(hand[0]) * (-1.0 if left else 1.0)
	var d := dir if dir.length_squared() > 0.01 else Vector2(-1.0 if left else 1.0, 0.0)
	a.texture = atlas.texture
	a.hframes = SpriteAtlas.FRAMES
	a.frame = SpriteAtlas.frame_for(d)
	# The grip sits AIM_GRIP px behind the thing's centre along the aim.
	a.position = s.position + Vector2(hx, float(hand[1])) + (d.normalized() * AIM_GRIP).round()
	a.modulate = _tint_of(t)
	a.z_index = s.z_index + 1
	a.visible = true


## v0.15r: a freed colleague's last moment on screen: its sprite at the spot, facing the player.
func _free_anim(at: Vector2, t: int, rank: int) -> void:
	if t < 0 or t >= _enemy_textures.size() or _enemy_textures[t] == null:
		return
	if _afig != null and t < _afig_ids.size() and not _afig_ids[t].is_empty():
		_a_free(at, _afig_ids[t], rank)
		return
	var fs: Sprite2D = null
	for c in _freed_sprites:
		if not c.visible:
			fs = c
			break
	if fs == null:
		return
	# v0.17 a type with a sheet plays its death row: the jolt, the AI glitching out, the plain
	# colleague, who then walks off away from the player (EnemyAnim.death_frame).
	var sheet: Texture2D = _anim_textures[t] if t < _anim_textures.size() else null
	# Lore round 3 (agy's review: "the shattered rack reassembles"): a god-sized boss is freed in
	# its last phase, so its death row comes from that phase's sheet (Rack 0's shards, not the
	# whole rack); other bosses keep their first sheet's death row.
	if sheet != null and rank >= 2 and _phase_sheets.has([_stage, t]) and pack.enemy_defs()[t].get("god", null) is Dictionary:
		var lowest := 2.0
		for ph in _phase_sheets[[_stage, t]]:
			if float(ph[0]) < lowest and ph[1] != null:
				lowest = float(ph[0])
				sheet = ph[1]
	var old_fsh: Node = fs.get_node_or_null("shadow")
	if old_fsh != null:
		old_fsh.visible = false
	if sheet != null:
		var cell: Vector2i = _anim_cells[t]
		fs.texture = sheet
		fs.hframes = EnemyAnim.COLS
		fs.vframes = maxi(sheet.get_height() / maxi(cell.y, 1), 1)
		fs.frame = EnemyAnim.frame_index("death", 0)
		fs.offset = Vector2(-cell.x / 2.0, -cell.y).floor()
		fs.flip_h = sim.player_pos.x < at.x
		fs.modulate = _tint_of(t)
		fs.scale = Vector2.ONE
		fs.z_index = 0
		fs.visible = true
		var fm := _own_rim(fs)
		var span := EnemyAnim.death_span() + (EnemyAnim.DEATH_GLITCH / BOSS_GLITCH_RATE - EnemyAnim.DEATH_GLITCH if rank >= 2 else 0.0)
		# [sprite, left, span, feet, rank, sheet, away, where, dropped, rim alpha, type]
		_freed.append([fs, span, span, GameView.to_screen(at) + Vector2(0, FEET), rank, true, 1.0 if at.x >= sim.player_pos.x else -1.0, at,
			false, float(fm.get_shader_parameter("rim_alpha")), t])
		return
	fs.texture = _enemy_textures[t]
	fs.hframes = _enemy_frames[t]
	fs.vframes = 1
	fs.frame = 0
	fs.offset = Vector2(-fs.texture.get_width() / fs.hframes / 2.0, -fs.texture.get_height()).floor()
	fs.flip_h = sim.player_pos.x < at.x
	fs.z_index = 0
	fs.visible = true
	_own_rim(fs)
	# Enemy unify pass: the strip's shadow goes on under the freed figure (`_freed_step` shrinks it
	# away as the figure collapses), so it neither pops nor vanishes at the moment it is freed.
	fs.scale = Vector2.ONE
	fs.rotation = 0.0
	_shadow_child(fs).position = Vector2(0.0, -2.0 - _strip_gap(fs.texture, fs.hframes))
	var life := FREED_BOSS if rank >= 2 else FREED_SECONDS
	_freed.append([fs, life, life, GameView.to_screen(at) + Vector2(0, FEET), rank, false])


## v0.15r: the freed colleagues switch off like an old screen: a white pop (0-20 %), then the
## sprite collapses to a bright line at its middle (to 75 %) and the line to a dot; it jitters a
## pixel while it goes (the AI's static). A boss takes twice as long. View only, no RNG.
func _freed_step(dt: float) -> void:
	var keep: Array = []
	for f in _freed:
		var fs: Sprite2D = f[0]
		f[1] -= dt
		if f[1] <= 0.0 or _enemy_root == null:
			fs.visible = false
			fs.scale = Vector2.ONE
			continue
		if f.size() > 5 and f[5]:
			var age := float(f[2]) - float(f[1])
			# A boss is freed slowly: its glitch runs at BOSS_GLITCH speed, with a shake.
			if int(f[4]) >= 2:
				var slow := EnemyAnim.DEATH_GLITCH / BOSS_GLITCH_RATE
				age = age * BOSS_GLITCH_RATE if age < slow else EnemyAnim.DEATH_GLITCH + (age - slow)
				if age < EnemyAnim.DEATH_GLITCH:
					_fx.shake = maxf(_fx.shake, 0.06)
			var df := EnemyAnim.death_frame(age)
			if int(df[0]) < 0:
				fs.visible = false
				continue
			fs.frame = EnemyAnim.frame_index("death", int(df[0]))
			# Round 5: the prop lands (death frame 3, drawn without it): from here it is a thing on
			# the floor of the room, steady, out of the glitch; the colleague walks off without it.
			if int(df[0]) >= 2 and f.size() > 10 and not f[8]:
				f[8] = true
				_drop_prop(fs, int(f[10]), GameView.to_screen(f[7]) + Vector2(0, FEET))
			# It faces the player while the AI leaves, stands dazed, then turns and walks off, away
			# from the player and round the furniture (the room's own collision), behind the
			# colleagues still in the fight, a little faded: no longer a threat.
			var away: float = f[6]
			var gone := age >= EnemyAnim.DEATH_GLITCH + EnemyAnim.DEATH_DAZED
			fs.flip_h = away > 0.0 if not gone else away < 0.0
			if gone:
				var w: Vector2 = f[7]
				# Round 4: away from the player in 2D (straight sideways walked into desks in place).
				var dir2 := (w - sim.player_pos).normalized() if w.distance_squared_to(sim.player_pos) > 1.0 else Vector2(away, 0.0)
				dir2 = (dir2 + Vector2(away * 0.6, 0.0)).normalized()
				f[7] = sim.room.resolve_circle(w + dir2 * FREED_WALK * dt, 10.0, false)
			# The jolt: a flat white flash first, a pixel of static while the AI leaves.
			var calm := age >= EnemyAnim.DEATH_GLITCH
			fs.z_index = 0      # (anim pass round 3: -1 put the freed colleague under the room floor: unseen)
			# Freed: no rim, faded and grey, so it never reads as one still in the fight.
			# Round 5 (both reviewers of round 4: a pop where the glitch ends): the rim, the
			# brightness and the alpha ease to the calm look over CALM_RAMP s.
			var ramp := clampf((age - EnemyAnim.DEATH_GLITCH) / CALM_RAMP, 0.0, 1.0) if calm else 0.0
			var fm := fs.material as ShaderMaterial
			if fm != null and f.size() > 9:
				fm.set_shader_parameter("rim_alpha", float(f[9]) * (1.0 - ramp))
			if age < 0.06:
				fs.modulate = HIT_FLASH
			else:
				# Round 4: lifted, not darkened (a grey multiply made it a dim live colleague on the
				# dark floor); see-through, so it never covers a live one's tell for long.
				var a := float(df[1]) * lerpf(1.0, 0.72, ramp)
				fs.modulate = Color(lerpf(1.3, 1.12, ramp), lerpf(1.3, 1.12, ramp), lerpf(1.3, 1.18, ramp), a)
			var jit := float((int(age * 60.0) % 3) - 1) if not calm and age > 0.06 else 0.0
			fs.position = GameView.to_screen(f[7]) + Vector2(jit, FEET)
			# (v0.17 round 5 once had a pop, 1.12 down to 1; a scale breaks the 1 px outline: whole size)
			fs.scale = Vector2.ONE
			keep.append(f)
			continue
		var p: float = 1.0 - float(f[1]) / float(f[2])
		var h := float(fs.texture.get_height())
		var sx := 1.0
		var sy := 1.0
		if p < 0.2:
			var q: float = p / 0.2
			sx = 1.0 + 0.18 * sin(q * PI)
			sy = 1.0 - 0.12 * sin(q * PI)
			fs.modulate = Color(2.4, 2.4, 2.4, 1.0)
		elif p < 0.75:
			var q: float = (p - 0.2) / 0.55
			sx = 1.0 + 0.35 * q
			sy = maxf(1.0 - q, 0.04)
			fs.modulate = Color(1.6 + q, 1.6 + q, 2.0 + q, 1.0)
		else:
			var q: float = (p - 0.75) / 0.25
			sx = maxf(1.35 * (1.0 - q), 0.06)
			sy = 0.04
			fs.modulate = Color(3.0, 3.0, 3.0, 1.0 - q * 0.6)
		fs.scale = Vector2(sx, sy)
		var jitter: float = float((int(float(f[1]) * 60.0) % 3) - 1) if p > 0.2 else 0.0
		fs.position = (f[3] as Vector2) - Vector2(-jitter, h * 0.5 * (1.0 - sy))
		# Its contact shadow stays flat on the floor and shrinks away with the collapse.
		var fsh: Sprite2D = fs.get_node_or_null("shadow")
		if fsh != null:
			var left := 1.0 if p < 0.2 else clampf(1.0 - (p - 0.2) / 0.55, 0.0, 1.0)
			fsh.visible = left > 0.05
			fsh.scale = Vector2(left / sx, left / sy)
			fsh.position = Vector2(0.0, ((f[3] as Vector2).y - fs.position.y - 2.0 - _strip_gap(fs.texture, fs.hframes)) / sy)
		keep.append(f)
	_freed = keep


## Round 5: a freed sprite's own copy of the rim (the room's rim colour and strength now).
func _own_rim(fs: Sprite2D) -> ShaderMaterial:
	var fm := fs.material as ShaderMaterial
	if fm == null or fm == _rim_mat:
		fm = ShaderMaterial.new()
		fm.shader = _rim_mat.shader
		fs.material = fm
	fm.set_shader_parameter("rim_color", _rim_mat.get_shader_parameter("rim_color"))
	var ra = _rim_mat.get_shader_parameter("rim_alpha")
	fm.set_shader_parameter("rim_alpha", float(ra) if ra != null else 0.3)
	return fm


## Round 5: true when `sheet` draws a dropped prop (its `prop` cell is not empty); asked once a sheet.
func _sheet_drops(sheet: Texture2D, cell: Vector2i) -> bool:
	var key := sheet.get_rid()
	if not _drop_has.has(key):
		var has := false
		var r := Rect2i(DROP_CELL.x * cell.x, DROP_CELL.y * cell.y, cell.x, cell.y)
		if r.end.x <= sheet.get_width() and r.end.y <= sheet.get_height():
			var img := sheet.get_image()
			if img != null:
				if img.is_compressed():
					img.decompress()
				var reg := img.get_region(r)
				has = not reg.is_invisible()
				if has:          # where the prop's pixels are, from the cell's bottom centre (its shadow goes there)
					var u := reg.get_used_rect()
					_drop_mid[key] = Vector2(u.get_center().x - cell.x / 2.0, u.end.y - cell.y)
		_drop_has[key] = has
	return bool(_drop_has[key])


## Round 5: what freed colleague sprite `fs` (type t) dropped, on the floor at `feet`, facing as
## it faced when it fell.
func _drop_prop(fs: Sprite2D, t: int, feet: Vector2) -> void:
	if _drop_sprites.is_empty() or t < 0 or t >= _anim_cells.size() or fs.texture == null:
		return
	var cell: Vector2i = _anim_cells[t]
	if cell.x <= 0 or not _sheet_drops(fs.texture, cell):
		return
	if _drop_room != sim.room:
		_clear_drops()
		_drop_room = sim.room
	var ds := _drop_sprites[_drop_next % _drop_sprites.size()]
	_drop_next += 1
	ds.texture = fs.texture
	ds.hframes = fs.hframes
	ds.vframes = fs.vframes
	ds.frame = DROP_CELL.y * EnemyAnim.COLS + DROP_CELL.x
	ds.offset = fs.offset
	ds.flip_h = fs.flip_h
	ds.position = feet.floor()
	var dt_c := _tint_of(t)
	ds.modulate = Color(dt_c.r * DROP_TINT.r, dt_c.g * DROP_TINT.g, dt_c.b * DROP_TINT.b, 1.0)
	ds.visible = true
	var dsh: Sprite2D = ds.get_node_or_null("shadow")
	if dsh != null:
		# under the prop's own pixels: the prop cell lies beside the front foot, its centre about
		# cell.x / 4 in front of the feet (mirrored with the sprite)
		var w := 14 if cell.x >= 56 else 12
		if not _shadow_tex.has(w):
			_shadow(-1, cell, Vector2.ZERO, w)
		dsh.texture = _shadow_tex[w]
		var mid: Vector2 = _drop_mid.get(fs.texture.get_rid(), Vector2(cell.x * 0.25, 0.0))
		dsh.position = Vector2((-1.0 if ds.flip_h else 1.0) * roundf(mid.x), mid.y - 1.0)


func _clear_drops() -> void:
	for ds in _drop_sprites:
		ds.visible = false
	_drop_room = null


## Round 5: the dropped things belong to their room: gone when the room changes.
func _drops_step() -> void:
	if _drop_room != null and sim != null and _drop_room != sim.room:
		_clear_drops()
	# (round 5, agy: a freed colleague still walking off carried over into the next room)
	if sim != null and _freed_room != sim.room:
		if _freed_room != null:
			for f in _freed:
				f[0].visible = false
				f[0].scale = Vector2.ONE
			_freed.clear()
		_freed_room = sim.room


## Round 5: a colleague in its held tell (its threat contour drawn) with a colleague or the player
## standing in front of it gets its contour drawn again over the crowd (game/tellghost.gdshader).
func _update_tell_ghosts() -> void:
	var n := 0
	var en := sim.enemies
	for k in _held_now:
		if n >= _tell_ghosts.size():
			break
		var s := _enemy_sprites[k]
		if not s.visible or s.texture == null:
			continue
		var cell: Vector2i = _anim_cells[en.type[k]] if en.type[k] < _anim_cells.size() else Vector2i(44, 64)
		var covered := false
		var p := _player.position - s.position
		if p.y > 0.0 and p.y < cell.y * 0.8 and absf(p.x) < cell.x * 0.6:
			covered = true
		if not covered:
			for j in mini(_enemy_sprites.size(), en.count):
				var o := _enemy_sprites[j]
				if j == k or en.alive[j] == 0 or not o.visible:
					continue
				var d := o.position - s.position
				if d.y > 0.0 and d.y < cell.y * 0.8 and absf(d.x) < cell.x * 0.6:
					covered = true
					break
		if not covered:
			continue
		var g := _tell_ghosts[n]
		n += 1
		g.texture = s.texture
		g.hframes = s.hframes
		g.vframes = s.vframes
		g.frame = s.frame
		g.flip_h = s.flip_h
		g.offset = s.offset
		g.position = s.position
		g.modulate = s.modulate
		g.visible = true
	for i in range(n, _tell_ghosts.size()):
		_tell_ghosts[i].visible = false


## v0.17 the playtest kit's god mode (G, or the touch GOD button): on and off, only while the run
## plays with the kit (a preview build); off at the start of every run. Hits still show.
func toggle_kit_god() -> void:
	if sim == null or _hud.kit_name.is_empty():
		return
	sim.god_mode = not sim.god_mode
	_hud.kit_god = sim.god_mode
	_hud.toast(tr("UI_KIT_GOD_ON" if sim.god_mode else "UI_KIT_GOD_OFF"))
	if _touch != null:
		_touch.god_on = sim.god_mode


## The M1 item after every room (endless mode), and the I/Y debug key.
func _grant_item() -> void:
	var held_ids := []
	for it in held:
		held_ids.append(it.id)
	var it := LootTable.draw(sim.rng.loot, pack.items, "treasure", held_ids)
	if it == null:
		return
	sim.give_item(it)
	_apply_look()
	_hud.toast(tr("UI_NEW_ITEM") % tr(it.name))


## v0.2: what the floor's events mean on screen: pickups, chests, terminals, screens, bosses.
func _floor_events() -> void:
	for ev in sim.ev_pickups:
		match ev[0]:
			"heal":
				_hud.toast(tr("UI_PICKUP_HEAL"))
			"shield":
				_hud.toast(tr("UI_PICKUP_SHIELD"))
			"pedestal":
				_apply_look()
				# v0.15b a legendary item says so, with what it does.
				if ev[1] != null and not ev[1].legendary.is_empty():
					_hud.say(tr("UI_LEGENDARY") % tr(ev[1].name), tr(ev[1].flavor))
				else:
					_hud.toast(tr("UI_NEW_WEAPON") % tr(ev[1].name))
	for ev in sim.ev_opened:
		var line := tr("CHEST_LINE_%d" % sim.rng.visual.randi_range(0, maxi(pack.count_keys("CHEST_LINE_") - 1, 0)))
		if ev[1] != null:
			_apply_look()
			_hud.say(tr("UI_NEW_PASSIVE") % tr(ev[1].name), line)
		else:
			_hud.say("", line)
	if sim.ev_read >= 0:
		_hud.show_lore(tr("LORE_%d" % sim.ev_read))
	if not sim.ev_note.is_empty():
		var kind: String = sim.ev_note[0]
		# v0.5: the band's own notes and screens (FLOORNOTE_<BAND>_n, SCREEN_<BAND>_n).
		var band_id := str(sim.band.get("id", "helpdesk")).to_upper()
		var key := "NOTE_%s_%d" % [kind.to_upper(), sim.ev_note[1]]
		if kind == "floor":
			key = "FLOORNOTE_%s_%d" % [band_id, sim.ev_note[1]]
		elif kind == "monitor":
			key = "SCREEN_%s_%d" % [band_id, sim.ev_note[1]]
		elif kind == "poster":
			# v0.7: every floor's own posters (POSTER_<BAND>_n).
			key = "POSTER_%s_%d" % [band_id, sim.ev_note[1]]
		_hud.show_note(tr("UI_NOTE_" + kind.to_upper()), tr(key))
	if sim.ev_floor and sim.floor_mode:
		_floor_banner()
	if sim.ev_room:
		_hud.hide_lore()
		# v0.14 the new room's coolers are found when it is drawn.
		_room_view.coolers.clear()
		_apply_band_look()
		var r := sim.floor.room(sim.room_id) if sim.floor_mode else null
		if r != null and r.kind == "boss" and not r.cleared and sim.floor.boss_type >= 0:
			var names := PackedStringArray()
			for b in sim.floor.bosses:
				names.append(tr(pack.enemy_defs()[b]["name"]))
			var boss: Dictionary = pack.enemy_defs()[sim.floor.boss_type]
			if sim.band.has("intro"):
				# v0.4: a band's own title card (the three Greats on floor 14: their names do not fit).
				_hud.boss_intro(tr(str(sim.band["intro"]) + "_NAME"), tr(str(sim.band["intro"]) + "_SUB"))
			else:
				var intro := "BOSS_INTRO_" + str(boss["id"]).to_upper()
				# v0.8 (Mark, 12 Dec 2026: "This is not improvement. Stop shiterating!"): a boss with
				# a signature taunt says it as the fight starts; when it also ended the last run, its
				# title card says it too.
				if progress != null and str(progress.meta.get("last_down_boss", "")) == str(boss["id"]) and pack.string_keys.has(intro + "_AGAIN"):
					intro += "_AGAIN"
				_hud.boss_intro(" & ".join(names), tr(intro) if names.size() == 1 else tr("BOSS_INTRO_BOARD"))
				for b in sim.floor.bosses:
					var taunt := "BOSS_TAUNT_" + str(pack.enemy_defs()[b]["id"]).to_upper()
					if pack.string_keys.has(taunt):
						_hud.taunt(b, tr(taunt))
		elif r != null and r.kind == "normal" and r.congregation and sim.ev_lore_room:
			var lg: Dictionary = sim.band["elite"]["groups"][r.elite]
			_hud.boss_intro(tr(str(lg.get("name", "")) + "_NAME"), tr(str(lg.get("name", "")) + "_SUB"))
		elif r != null and r.kind == "normal" and r.elite >= 0 and not r.cleared:
			var g: Dictionary = sim.band["elite"]["groups"][r.elite]
			_hud.boss_intro(tr(str(g.get("name", "")) + "_NAME"), tr(str(g.get("name", "")) + "_SUB"))
		# v0.14 (Mark, 17 Dec 2026: "No room banners. Only show messages like the all-hands
		# meeting or the manager one when 3 happen at the same time"): an ordinary room no longer
		# says its name, HR's memo card no longer drops over the door (balance.cfg humour hr_card,
		# off by default), the canteen and the review room no longer put up a title card; the
		# champion groups above, a boss and a room event keep a small, brief ticker.
		elif r != null and r.kind == "normal" and not r.cleared and sim.ev_event.is_empty() and _hr_card_due():
			# v0.9 (#69): HR's two-beat jokes as a card: the setup, then the punch.
			var k := sim.rng.visual.randi_range(0, pack.count_keys("HRCARD_SETUP_") - 1)
			_hud.hr_card(tr("HRCARD_SETUP_%d" % k), tr("HRCARD_PUNCH_%d" % k))
		elif r != null and r.kind == "canteen":
			# v0.10: every visit the host tells a joke she has not told this run.
			_hud.say(tr(_hk("NAME")), _kantine_line())
	# Lore phase 4: a boss with `pattern.phase_ticker` names each new phase as it roars (Azathoth's
	# "Your call is important to us").
	for tl in sim.ev_tells:
		if tl[2] == "phase" and int(tl[0]) < pack.enemy_defs().size():
			var tpat = pack.enemy_defs()[int(tl[0])].get("pattern", null)
			if tpat is Dictionary and tpat.has("phase_ticker"):
				for e in sim.enemies.count:
					if sim.enemies.alive[e] != 0 and sim.enemies.type[e] == int(tl[0]):
						var tkey := str(tpat["phase_ticker"]) + str(int(sim.enemies.pat_phase[e]))
						if pack.string_keys.has(tkey):
							_hud.toast(tr(tkey), true)
						break
	# Lore phase 3: Nyarlathotep rises with a new mask: its name on the ticker (NYARL_MASK_<phase>).
	for m in sim.ev_moves:
		if m[0] == "rise" or m[0] == "erupt":
			for e in sim.enemies.count:
				if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2 and pack.enemy_defs()[sim.enemies.type[e]].get("audience", false):
					var key := "NYARL_MASK_%d" % int(sim.enemies.pat_phase[e])
					if m[0] == "rise" and pack.string_keys.has(key):
						_hud.toast(tr(key), true)
					break
	for ev in sim.ev_defeated:
		var def: Dictionary = pack.enemy_defs()[ev[1]]
		_free_anim(ev[0], int(ev[1]), int(ev[2]))
		if int(ev[2]) >= 1:
			_hitstop = maxi(_hitstop, HITSTOP_BIG)
		elif sim.enemies.alive_count() == 0:
			# v0.17 round 4: the last one of a room always lands with a beat and a small shake.
			_hitstop = maxi(_hitstop, HITSTOP_LAST)
			_fx.shake = maxf(_fx.shake, 0.12)
		elif sim.tick - _small_stop_tick >= 10:
			# Every free gets a beat (at most one in ten ticks, so a sweep does not stutter).
			_small_stop_tick = sim.tick
			_hitstop = maxi(_hitstop, HITSTOP_FREE)
		# v0.5 feel: a short shake for a freed champion or boss (never for ordinary ones).
		if ev[2] >= 1:
			_fx.shake = maxf(_fx.shake, 0.32 if ev[2] == 2 else 0.14)
		if ev[2] == 2 and not sim.ev_final:
			# Lore phase 4: Rack 0 down is not the way out yet: the switch first.
			_hud.toast(tr("FINALE_DOWN") if sim.finale_on else tr("UI_BOSS_DOWN") % tr(def["name"]))
	if sim.ev_power_off:
		# Lore phase 4: Rack 0 is switched off: black and silence first; the ending waits for "On?".
		_power_state = 1
		_power_t = 0.0
		# (the drain starts on this very frame: the god's mass is still known to the object layer,
		# and the cleared room is hidden from this frame on)
		_objects.drain_t = 0.0
		_hud.cinematic = true
		_objects.set_cinematic(true)
		_drops.visible = false
		# Round 4: the freed colleagues' animations step only with the sim, which now stands still:
		# off with them, or their first frame stays in the dark and the ending.
		for f in _freed:
			f[0].visible = false
		_freed.clear()
		_a_clear_freed()
	elif sim.ev_final and (sim.floor_index < sim.floor_cfg.get("floors", []).size() or not sim.band.has("quarter")):
		# v0.4: each final band names its ending (floor 8 ends the first quarter, floor 14 the run);
		# in overtime the hall of the Greats comes back, its ending does not.
		var end_key := str(sim.band.get("ending", "END_"))
		_hud.ending([tr(end_key + "0"), tr(end_key + "1"), tr(end_key + "2")], tr("UI_FINAL_BILL") % _hud.money(sim.invoice))
	if not sim.ev_level_up.is_empty():
		# Several levels in one tick (a boss's xp) show every perk on one banner.
		var perk_names := PackedStringArray()
		for id in sim.ev_level_up:
			perk_names.append(tr("PERK_" + str(id).to_upper()))
		# v0.13 (Mark, 16 Dec 2026: "Mutation messages and level-up messages don't need to be
		# shown (leave mystery)"): only the sparkle; the perks still apply, unannounced.
		if config.get("level_text", false):
			_hud.level_up(tr("UI_LEVEL_UP") % sim.level, "  ·  ".join(perk_names))
		_fx.level_up(sim.player_pos)
	if sim.ev_card:
		# v0.5: each active effect has its own toast (the onboarding card keeps its line).
		var key := "UI_ACTIVE_" + ("FREEZE" if sim.ev_active == "freeze_enemies" else sim.ev_active.to_upper())
		var card := sim.active_item != null and "card" in sim.active_item.tags
		_hud.toast(tr(key) if pack.string_keys.has(key) and not card else tr("UI_CARD_USED"))
		_fx.shake = maxf(_fx.shake, 0.2 if sim.ev_active in ["shockwave", "nuke"] else 0.0)
	if not sim.ev_shockwave.is_empty():
		_fx.shockwave(sim.ev_shockwave[0], sim.ev_shockwave[1])
	_movement_events()
	_economy_events()
	_v010_events()
	_count_progress()


## v0.7 movement items and room events on screen: rams (a ring and a jolt), the fire alarm, a
## crash into a wall or out of the deploy juice, and a room's event card.
func _movement_events() -> void:
	_crash_wait = maxf(_crash_wait - CoreSim.DT, 0.0)
	for at in sim.ev_rams:
		_fx.shockwave(at, 26.0)
		_fx.shake = maxf(_fx.shake, 0.08)
	if sim.ev_alarm:
		_fx.shake = maxf(_fx.shake, 0.2)
		_hud.toast(_line("ALARM_"))
	match sim.ev_crash:
		"wall":
			_fx.shake = maxf(_fx.shake, 0.22)
			# A skater meets many walls: a line at most every few seconds, the jolt every time.
			if _crash_wait <= 0.0:
				_crash_wait = 4.0
				_hud.toast(_line("CRASH_WALL_"))
		"rush":
			_hud.toast(_line("CRASH_RUSH_"))
	if sim.ev_hosts:
		_fx.shake = maxf(_fx.shake, 0.25)
		_hud.toast(tr("ITEM_B_HOSTS_BESTAND_FIRED"))
	if sim.ev_borrow and _crash_wait <= 0.0:
		_crash_wait = 2.0
		_hud.toast(tr("ITEM_B_BORROW_CHECKER_REFUSED"))
	if not sim.ev_event.is_empty():
		var key := "EVENT_%s_" % sim.ev_event.to_upper()
		if pack.string_keys.has(key + "NAME"):
			_hud.boss_intro(tr(key + "NAME"), tr(key + "SUB"))


## v0.5 economy and NPCs on screen: money pops, the canteen host, vending machines, the envelope,
## the concierge and the holdout. Lines come from the theme's string table (a random one of each
## set from the visual stream).
func _economy_events() -> void:
	for ev in sim.ev_money:
		_hud.money_pop(int(ev[0]), ev[1])
	for ev in sim.ev_shop:
		var host := tr(_hk("NAME"))
		if ev[0] == "full":
			_hud.say(host, tr(_hk("FULL")))
			continue
		if ev[0] == "bought":
			if ev[1] != null:
				_apply_look()
				_hud.say(tr("UI_NEW_PASSIVE") % tr(ev[1].name), _line(_hk("BUY_")))
			else:
				_hud.say(host, _line(_hk("BUY_")))
		else:
			_hud.say(host, _line(_hk("BROKE_")))
	for ev in sim.ev_vending:
		var line := ""
		match ev[0]:
			"broke":
				line = tr("VENDING_BROKE")
			"empty":
				line = tr("VENDING_EMPTY")
			"dud":
				line = _line("VENDING_DUD_")
			_:
				line = _line("VENDING_")
		_hud.say(tr("VENDING_NAME"), line)
	for ev in sim.ev_review:
		if ev[1] == "ambush_start":
			continue
		var line := _line("REVIEW_GOOD_" if ev[0] else "REVIEW_BAD_")
		if ev[0] and ev[2] != null:
			_apply_look()
			_hud.say(tr("UI_NEW_PASSIVE") % tr(ev[2].name), line)
		else:
			_hud.say(tr("ROOM_REVIEW_NAME"), line)
	for ev in sim.ev_npc:
		var npc: String = ev[0]
		# The Core's neutral NPC ids, this theme's names: host = the canteen host, holdout = the
		# colleague in hiding.
		var title := tr("NPC_%s_NAME" % {"host": "KANTINE", "holdout": "COLLEGA"}.get(npc, npc.to_upper()))
		var line := ""
		match [npc, ev[1]]:
			["concierge", "quest"]:
				line = tr("NPC_CONCIERGE_QUEST") % int(ev[2])
			["concierge", "wait"]:
				line = tr("NPC_CONCIERGE_WAIT") % int(ev[2])
			["concierge", "done"]:
				line = tr("NPC_CONCIERGE_DONE")
				if ev[2] != null:
					_apply_look()
					title = tr("UI_NEW_PASSIVE") % tr(ev[2].name)
			["concierge", "already"]:
				# v0.7: met on a floor with nobody left to free: the reward at once.
				line = _line("NPC_CONCIERGE_ALREADY_")
				if ev[2] != null:
					_apply_look()
					title = tr("UI_NEW_PASSIVE") % tr(ev[2].name)
			["concierge", "ready"]:
				# v0.7: the floor ran out before the quest did: he calls you back for the reward.
				line = _line("NPC_CONCIERGE_READY_")
			["concierge", "talk"]:
				line = _line("NPC_CONCIERGE_TALK_")
			["holdout", "offer"]:
				line = tr("NPC_COLLEGA_TRADE") % int(ev[2])
			["holdout", "traded"]:
				line = tr("NPC_COLLEGA_TRADED")
			["holdout", "notrade"]:
				line = tr("NPC_COLLEGA_NOTRADE")
			["holdout", "talk"]:
				line = _line("NPC_COLLEGA_TALK_")
			["host", _]:
				line = _kantine_line()
			_:
				line = _line(_hk("HELLO_"))
		_hud.say(title, line)


## v0.10 on screen: a boss's phase card, the rubber duck, the pickup line of a new item (the
## mutations' "something grows" card) and a finished transformation.
func _v010_events() -> void:
	var en := sim.enemies
	for e in en.count:
		if en.alive[e] == 0 or en.rank[e] != 2 or _phase_shown.has(en.id[e]):
			continue
		var def: Dictionary = pack.enemy_defs()[en.type[e]]
		var phase: Dictionary = def.get("phase_sprite", {})
		if not phase.is_empty() and en.hp[e] <= en.max_hp[e] * float(phase.get("below", 0.5)):
			_phase_shown[en.id[e]] = true
			var key := "PHASE_" + str(def.get("id", "")).to_upper()
			if pack.string_keys.has(key + "_NAME"):
				_hud.boss_intro(tr(key + "_NAME"), tr(key + "_SUB"))
				_fx.shake = maxf(_fx.shake, 0.25)
	if sim.ev_duck:
		_hud.toast(_line("DUCK_HEARD_"))
		_fx.shockwave(sim.player_pos, 30.0)
	while _held_seen < held.size():
		var it: ItemDef = held[_held_seen]
		_held_seen += 1
		var key := it.name.trim_suffix("_NAME") + "_PICKUP"
		if "mutation" in it.tags:
			# v0.13 (Mark: "leave mystery"): no card; the body changes and that is all. Only a
			# mutation that acts on its own says so in one line (the tentacle: "It lashes out.").
			var act := it.name.trim_suffix("_NAME") + "_ACTS"
			if pack.string_keys.has(act):
				_hud.toast(tr(act))
			_fx.shake = maxf(_fx.shake, 0.3)
			_fx.level_up(sim.player_pos)
		elif pack.string_keys.has(key):
			_hud.say(tr(it.name), tr(key))
	if sim.transforms.size() > _transforms_seen:
		var tf: ItemDef = sim.transforms[sim.transforms.size() - 1]
		_transforms_seen = sim.transforms.size()
		_apply_look()
		var sub := tf.name.trim_suffix("_NAME") + "_PICKUP"
		# v0.13: the mutation set's transformation stays a mystery too (no card, only the look).
		if not "transform:mutation" in tf.tags:
			_hud.boss_intro(tr(tf.name), tr(sub) if pack.string_keys.has(sub) else "")
		_fx.shake = maxf(_fx.shake, 0.5)
		_fx.shockwave(sim.player_pos, 120.0)
		_fx.level_up(sim.player_pos)


## v0.10 the canteen host's line: a joke not told yet this run (the bag), and later in the run the
## deep shows through (her stage, ObjectLayer.kantine_stage): from floor 9 some of her words turn
## R'lyehian or a line comes from the deep, from floor 13 she chants.
func _kantine_line() -> String:
	# Lore phase 2: a band's own host (the Head of R&D) has its own jokes and no deep.
	if _hk("") != "NPC_KANTINE_" and pack.count_keys(_hk("JOKE_")) > 0:
		return _line(_hk("JOKE_"))
	var n := pack.count_keys("NPC_KANTINE_JOKE_")
	if n == 0:
		return _line(_hk("HELLO_"))
	var rng := sim.rng.visual
	if _kantine_bag.is_empty():
		for k in n:
			_kantine_bag.append(k)
		for k in range(n - 1, 0, -1):
			var j := rng.randi_range(0, k)
			var tmp = _kantine_bag[k]
			_kantine_bag[k] = _kantine_bag[j]
			_kantine_bag[j] = tmp
		# Never the last joke of the old bag first.
		if _kantine_bag.size() > 1 and _kantine_bag[_kantine_bag.size() - 1] == _kantine_last:
			_kantine_bag.push_front(_kantine_bag.pop_back())
	var k: int = _kantine_bag.pop_back()
	_kantine_last = k
	var line := tr("NPC_KANTINE_JOKE_%d" % k)
	var stage := ObjectLayer.kantine_stage(sim.floor_index if sim.floor_mode else 0)
	if stage >= 3:
		var chants := pack.count_keys("ELDRITCH_CHANT_")
		var deep := pack.count_keys("NPC_KANTINE_DEEP_")
		if rng.randf() < 0.5 and deep > 0:
			return tr("NPC_KANTINE_DEEP_%d" % rng.randi_range(0, deep - 1))
		return tr("ELDRITCH_CHANT_%d" % rng.randi_range(0, chants - 1)) + " " + tr("NPC_KANTINE_LOVE") if chants > 0 else line
	if stage == 2:
		var deep := pack.count_keys("NPC_KANTINE_DEEP_")
		if deep > 0 and rng.randf() < 0.35:
			return tr("NPC_KANTINE_DEEP_%d" % rng.randi_range(0, deep - 1))
		return _hud.drift(line, 25, k)
	return line


## A random line of a numbered set (PREFIX0, PREFIX1, ...), from the visual stream.
## v0.15 a line of the character's own (theme.json character `lines` + kind, e.g. START_), or "".
func _char_line(kind: String) -> String:
	var prefix := str(current_character().get("lines", ""))
	return _line(prefix + kind) if not prefix.is_empty() else ""


## v0.15 (Mark's design sheets: names and personalities): the character speaks over their head:
## a line as the run starts, now and then when hit (at most one in BARK_HURT_GAP s, one hit in
## three), and as a boss fight opens. The visual stream picks, so the run's draws stay the same.
const BARK_HURT_GAP := 14.0
var _bark_started := false
var _bark_hp := -1.0
var _bark_wait := 0.0
var _bark_boss := false


func _char_barks() -> void:
	# The bot's runs stay quiet, except a preview clip (--audio): there the lines are the point.
	if (config.get("bot", false) and not _preview_audio()) or not _started or sim.player_dead:
		_bark_hp = sim.player_hp
		return
	_bark_wait = maxf(_bark_wait - CoreSim.DT, 0.0)
	var line := ""
	if not _bark_started:
		if sim.tick > 40:
			_bark_started = true
			line = _char_line("START_")
	elif _bark_hp >= 0.0 and sim.player_hp < _bark_hp and _bark_wait <= 0.0 and sim.rng.visual.randi_range(0, 2) == 0:
		_bark_wait = BARK_HURT_GAP
		line = _char_line("HURT_")
	var r := sim.floor.room(sim.room_id) if sim.floor_mode else null
	var boss := r != null and r.kind == "boss" and not r.cleared
	if boss and not _bark_boss and sim.tick > 40:
		_bark_boss = true
		line = _char_line("BOSS_")
	elif not boss:
		_bark_boss = false
	_bark_hp = sim.player_hp
	if not line.is_empty():
		_hud.free_bubble(GameView.to_view(sim.player_pos) + Vector2(0, -40) * GameView.vk(), line, true)


## v0.15c --audio with --bot, on a real display: a preview clip (tools/preview/capture.sh).
func _preview_audio() -> bool:
	return config.get("bot", false) and config.get("audio", false) and DisplayServer.get_name() != "headless"


func _line(prefix: String) -> String:
	var n := pack.count_keys(prefix)
	return tr("%s%d" % [prefix, sim.rng.visual.randi_range(0, n - 1)]) if n > 0 else ""


## v0.3: the floor's banner (Mark: "Every floor says the ai is waiting, better give a hint about
## that floors boss"): the floor number, the department, the quarter after the first cycle, and a
## line that teases this floor's boss (the board floor: its own lines).
func _floor_banner() -> void:
	var band_list: Array = sim.floor_cfg.get("floors", [])
	var bands: int = maxi(band_list.size(), 1)
	var title := "%s  ·  %s" % [tr("UI_FLOOR") % (sim.floor_index + 1), tr(str(sim.band.get("name", "DEPT_HELPDESK")))]
	# v0.4: quarter 2 is the climb towards space; after the last band, overtime rounds. The
	# quarter takes the floor number's place (the HUD band shows the floor; the line must fit).
	var dept := tr(str(sim.band.get("name", "DEPT_HELPDESK")))
	if sim.floor_index >= bands and sim.band.has("quarter"):
		var last_q := int(band_list[bands - 1].get("quarter", 1)) - 1
		title = "%s  ·  %s" % [tr("OVERTIME_BANNER") % (sim.quarter - last_q), dept]
	elif sim.quarter > 0 and pack.string_keys.has("QUARTER_%d" % (sim.quarter + 1)):
		title = "%s  ·  %s" % [tr("QUARTER_%d" % (sim.quarter + 1)), dept]
	elif sim.quarter > 0:
		title = "%s  ·  %s" % [tr("LOOP_BANNER") % (sim.quarter + 1), title]
	var key := ""
	if sim.band.has("hint"):
		key = str(sim.band["hint"])
	elif sim.floor.bosses.size() > 1:
		key = "BOSS_HINT_BOARD_"
	elif sim.floor.boss_type >= 0:
		key = "BOSS_HINT_%s_" % str(pack.enemy_defs()[sim.floor.boss_type]["id"]).to_upper()
	var n := pack.count_keys(key) if not key.is_empty() else 0
	var hint := tr("%s%d" % [key, sim.rng.visual.randi_range(0, n - 1)]) if n > 0 else ""
	# v0.5: the floor's quirk (QUIRK_<BAND>) under the hint, and the intercom starts again.
	var quirk_key := "QUIRK_" + str(sim.band.get("id", "")).to_upper()
	# v0.13 (Mark: "Floor messages sometimes too long"): a band without a quirk says nothing about
	# it (an empty `quirk` and no drift: the Helpdesk's "no floor effect" line is gone).
	var has_quirk: bool = not (sim.band.get("quirk", {}) as Dictionary).is_empty() or float(sim.band.get("drift", 0.0)) > 0.0
	var quirk := tr(quirk_key) if pack.string_keys.has(quirk_key) and has_quirk else ""
	_hud.banner(title, hint, quirk)
	_pa_wait = sim.rng.visual.randf_range(PA_FIRST.x, PA_FIRST.y)


## The department's room bases and the band's enemy tint (deeper floors look more taken over).
func _apply_band_look() -> void:
	var look := str(sim.band.get("look", "")) if sim.floor_mode else ""
	if look != _room_view.look:
		# (style A, phase 2: the shadows are the department's own flat tone, _shadow_texture)
		_shadow_tex.clear()
	_room_view.look = look
	_room_front.look = look
	var tint := Color(str(sim.band.get("tint", "#FFFFFF"))) if sim.floor_mode else Color.WHITE
	# Later quarters drain a little more colour towards the void.
	var cycle := sim.quarter if sim.floor_mode else 0
	_enemy_tint = tint.lerp(pal.get("void", Color(0.42, 0.25, 0.85)), minf(0.08 * cycle, 0.3))
	_tints.clear()
	# v0.4: how far the enemies have turned (sprite variants) and the low gravity of the band.
	_set_stage(int(sim.band.get("corruption", 0)) if sim.floor_mode else 0)
	_apply_rim(look)
	var drift := float(sim.band.get("drift", 0.0)) if sim.floor_mode else 0.0
	_drift.drift = drift
	_props.drift = drift
	_place_greats()


## v0.14 the characters' rim light for the band's floor (theme.json `silhouette`: `alpha` by look,
## `default` otherwise, `color`).
func _apply_rim(look: String) -> void:
	if _rim_mat == null:
		return
	var sil: Dictionary = pack.meta.get("silhouette", {})
	var by_look: Dictionary = sil.get("alpha", {})
	_rim_mat.set_shader_parameter("rim_alpha", float(by_look.get(look, sil.get("default", 0.3))))
	if sil.has("color"):
		_rim_mat.set_shader_parameter("rim_color", Color(str(sil["color"])))


## v0.4 congregation lore rooms: the Greats of the room's group stand around the lectern (the
## note) as still figures, hovering on the tick; outside such a room they are hidden.
func _place_greats() -> void:
	for g in _greats:
		g.visible = false
	if not sim.floor_mode:
		return
	var r := sim.floor.room(sim.room_id)
	if not r.congregation or r.notes.is_empty():
		return
	var groups: Array = sim.band.get("elite", {}).get("groups", [])
	if r.elite < 0 or r.elite >= groups.size():
		return
	var group: Dictionary = groups[r.elite]
	var types: Array = group.get("types", [])
	var lore := str(group.get("lore", ""))
	var at := Vector2.INF
	for n in r.notes:
		if str(n[0]) == lore:
			at = n[1]
	if at == Vector2.INF:
		return
	for k in mini(types.size(), _greats.size()):
		var t: int = types[k]
		var g := _greats[k]
		if _enemy_textures[t] == null:
			continue
		g.texture = _enemy_textures[t]
		g.hframes = _enemy_frames[t]
		g.offset = Vector2(-g.texture.get_width() / g.hframes / 2.0, -g.texture.get_height()).floor()
		# Left of the lectern, behind it and right of it.
		var a: float = [PI, PI * 1.5, 0.0][k % 3]
		var p := (at + Vector2(cos(a) * 120.0, sin(a) * 56.0 - 6.0)).clamp(Vector2(sim.room.inner.position) + Vector2(40, 90), Vector2(sim.room.inner.end) - Vector2(40, 10))
		g.position = GameView.to_screen(p)
		g.flip_h = p.x > at.x
		g.modulate = _enemy_tint
		g.visible = true


## Feeds the achievement counters from this tick's events (game/achievement_feed.gd) and
## announces what was earned. Visual and bookkeeping only: the sim never sees it. v0.8 (Mark's
## sheet, F: "Als elke run tien dingen ontgrendelt, voelt niets meer speciaal"): an unlock (an
## item or a cosmetic) and a new job title get the box; plain certificates are gathered and
## shown as one toast a moment later, so a first run's dozen certificates do not bury the game.
func _count_progress() -> void:
	# The first screen is not a run yet.
	if not _started:
		return
	var before := progress.earned.size()
	var got := _feed.tick(sim)
	for a in got:
		match Progress.reward(a):
			"item":
				var line := Progress.text(a, "desc")
				if pack.item(a["unlocks"]) != null:
					line = tr("UI_UNLOCKED") % tr(pack.item(a["unlocks"]).name)
				_hud.say(tr("UI_ACHIEVEMENT") % Progress.text(a, "name"), line)
			"cosmetic":
				_hud.say(tr("UI_ACHIEVEMENT") % Progress.text(a, "name"), tr("UI_ACH_COSMETIC") % tr("UI_WEAR_" + str(a.get("wear", "")).to_upper()))
			_:
				_certs.append(a)
				_cert_wait = 1.2
	var title := progress.title_key()
	if not title.is_empty() and title != progress.title_key(before):
		_hud.say(tr("UI_ACH_NEW_TITLE") % tr(title), tr("ACH_CERTIFICATE"))
	_cert_wait -= CoreSim.DT
	# A run that ends inside the window still shows what it earned (agy's review).
	if cert_toast_due(sim.tick, _cert_wait, _certs.size(), sim.player_dead and _dead_time == 0.0):
		_hud.toast(tr("UI_ACH_CERTIFICATE") % Progress.text(_certs[0], "name") if _certs.size() == 1 else tr("UI_ACH_CERTIFICATES") % _certs.size(), false, true)
		_certs.clear()
	var dying := sim.player_dead and _dead_time == 0.0
	if not got.is_empty() or sim.room_cleared_tick == sim.tick or sim.ev_floor or dying or sim.ev_read >= 0 \
			or not sim.ev_opened.is_empty() or not sim.ev_pickups.is_empty():
		progress.save()


## v0.15j (M5): the gathered certificates get their toast now: some are waiting, the last one came
## a moment ago, and the run's first CERT_START_WINDOW seconds are over (those gather into one).
static func cert_toast_due(tick: int, wait: float, pending: int, flush := false) -> bool:
	return pending > 0 and (flush or (wait <= 0.0 and tick * CoreSim.DT >= CERT_START_WINDOW))


## v0.8.1: the first key, click, tap or button starts the music, on the first screen too and
## also when it only opens the options; the event itself goes on to _unhandled_input. On the web
## the browser lets sound out only after a key, click or tap (a gamepad button does not count),
## and Godot resumes its audio on those.
func _input(event: InputEvent) -> void:
	if _music != null and not _music.live and _is_start(event):
		_music.start(sim)
	if _sfx != null and not _sfx.live and _is_start(event):
		_sfx.live = true


func _unhandled_input(event: InputEvent) -> void:
	if _dev != null and event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F10:
		_dev.toggle()
		return
	if _dev != null and _dev.visible:
		return
	if _options_open:
		_options_input(event)
		return
	if Engine.get_process_frames() == _options_closed_frame:
		return
	if _front_on:
		if _front.state == TitleMenu.S.ACHIEVEMENTS:
			_front_achievements_input(event)
		else:
			_front_input(event)
		return
	if _pause_open and not _menu_open:
		_pause_input(event)
		return
	# Touch: a tap on the invoice slip (the right of the HUD band) opens the options, also on
	# the first screen, without starting the run. The click a touch also sends comes first and
	# is ignored there. v0.17: the pause menu (the settings are one of its lines; the HUD draws
	# a pause sign on the slip on touch).
	if _in_options_zone(event):
		if event is InputEventScreenTouch and not _menu_open:
			set_pause_open(true)
		return
	if _menu_open or (event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_TAB and _started):
		_menu_input(event)
		return
	# v0.17 Esc or P, or the pad's Start or Back: the pause menu; O still opens the settings at
	# once. On the run's first screen ("press any key or button") Start starts the run.
	var pad_pause: bool = event is InputEventJoypadButton and event.pressed and (event.button_index == JOY_BUTTON_BACK \
		or (event.button_index == JOY_BUTTON_START and _started))
	if not config.get("bot", false) and (_is_key(event, KEY_ESCAPE) or _is_key(event, KEY_P) or pad_pause):
		set_pause_open(true)
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_O \
			and not config.get("bot", false):
		_set_options_open(true)
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_M and _started:
		set_music(_hud.music_volume, not _hud.music_muted)
		_hud.toast(tr("UI_MUSIC_OFF") if _hud.music_muted or _hud.music_volume <= 0 else tr("UI_MUSIC_VOLUME") % (_hud.music_volume * 10))
		return
	if not _started and not config.get("bot", false):
		var pick_keys := [KEY_1, KEY_2, KEY_3, KEY_4, KEY_KP_1, KEY_KP_2, KEY_KP_3, KEY_KP_4]
		if event is InputEventKey and event.pressed and event.keycode in pick_keys:
			# A held key repeats (echo): it never starts the run either.
			if not event.echo:
				pick_character(pick_keys.find(event.keycode) % 4)
			return
		if (event is InputEventScreenTouch or event is InputEventMouseButton) and event.pressed:
			var k: int = _hud.character_at(event.position)
			if k >= 0:
				pick_character(k)
				return
	if not _started and _is_start(event):
		_started = true
		_hud.waiting = false
		# The first input only starts the run, except the harmless F3 and F11 (F11 is how to
		# leave full screen, so it must work on the first press).
		if not (event is InputEventKey and event.keycode in [KEY_F3, KEY_F11]):
			return
	if event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_Y:
				_grant_item()
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_I:
				_grant_item()
			KEY_G:
				toggle_kit_god()
			KEY_R:
				_seed = _fresh_seed()
				_new_run(_seed)
			KEY_F3:
				_hud.show_debug = not _hud.show_debug
			KEY_F9:
				if OS.is_debug_build():
					reload_tweaks()
			KEY_F11:
				var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)


## A press on the touch options zone (the invoice slip): a touch, or the click it sends.
func _in_options_zone(event: InputEvent) -> bool:
	if event is InputEventScreenTouch or (event is InputEventMouseButton and event.device == InputEvent.DEVICE_ID_EMULATION):
		return event.pressed and TOUCH.zone_at(event.position, _hud.slip_bottom()) == "options"
	return false


## Any key, mouse button, pad button or a stick pushed past half way starts the run.
static func _is_start(event: InputEvent) -> bool:
	if event is InputEventKey:
		return event.pressed and not event.echo
	if event is InputEventMouseButton or event is InputEventJoypadButton or event is InputEventScreenTouch:
		return event.pressed
	if event is InputEventJoypadMotion:
		return absf(event.axis_value) > 0.5
	return false


## [move, aim] for CoreSim.step from the raw input of one tick, by control preset (SCHEMES):
## `wasd` and `arrows` are the two key vectors, `stick` the right stick, `to_mouse` the pointer
## relative to the player in world units. The right stick wins over the keys and the mouse.
static func read_controls(preset: String, wasd: Vector2, arrows: Vector2, stick: Vector2, mouse_held: bool, to_mouse: Vector2) -> Array:
	var move := wasd
	var shoot := stick
	if preset == "classic":
		if shoot.length() < 0.5:
			shoot = arrows
	else:
		move += arrows
	if shoot.length() < 0.5 and mouse_held:
		shoot = to_mouse
	var aim := -1 if shoot.length() < 0.5 else posmod(roundi(shoot.angle() / (PI / 4.0)), 8)
	return [move.limit_length(1.0), aim]


## The pause menu (v0.3 start): Tab opens the character sheet and turns the page (sheet,
## bestiary, achievements), up/down picks a bestiary entry, Esc closes.
func _menu_input(event: InputEvent) -> void:
	# v0.17 touch, the pad and the mouse work the sheet too (it opens from the pause menu): a tap
	# or a left click turns the page and closes after the last; the pad's B, Back or Start and a
	# right click close it; A, RB or right turn the page, LB or left go back.
	if _menu_open and not event is InputEventKey:
		var next := false
		var close := false
		var back := false
		if event is InputEventScreenTouch and event.pressed:
			next = true
		elif event is InputEventMouseButton and event.pressed and event.device != InputEvent.DEVICE_ID_EMULATION:
			next = event.button_index == MOUSE_BUTTON_LEFT
			close = event.button_index == MOUSE_BUTTON_RIGHT
		elif event is InputEventJoypadButton and event.pressed:
			match event.button_index:
				JOY_BUTTON_B, JOY_BUTTON_BACK, JOY_BUTTON_START:
					close = true
				JOY_BUTTON_A, JOY_BUTTON_RIGHT_SHOULDER:
					next = true
				JOY_BUTTON_LEFT_SHOULDER:
					back = true
				JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_LEFT:
					# On the achievements page left/right change the category, as the keys do.
					if _hud.menu_page == 2:
						_menu_input(_key_event(KEY_RIGHT if event.button_index == JOY_BUTTON_DPAD_RIGHT else KEY_LEFT))
					elif event.button_index == JOY_BUTTON_DPAD_RIGHT:
						next = true
					else:
						back = true
				JOY_BUTTON_DPAD_UP:
					_menu_input(_key_event(KEY_UP))
				JOY_BUTTON_DPAD_DOWN:
					_menu_input(_key_event(KEY_DOWN))
		if close or (next and _hud.menu_page >= 2):
			set_menu_open(false)
		elif next:
			_hud.menu_page += 1
		elif back:
			_hud.menu_page = maxi(_hud.menu_page - 1, 0)
		return
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	match event.keycode:
		KEY_TAB:
			if not _menu_open:
				set_menu_open(true)
			else:
				_hud.menu_page = (_hud.menu_page + 1) % 3
		KEY_ESCAPE, KEY_O:
			set_menu_open(false)
		KEY_UP, KEY_W:
			if _hud.menu_page == 2:
				_hud.ach_pick = maxi(_hud.ach_pick - 1, 0)
			else:
				_hud.menu_pick = posmod(_hud.menu_pick - 1, pack.enemy_defs().size())
		KEY_DOWN, KEY_S:
			if _hud.menu_page == 2:
				_hud.ach_pick = mini(_hud.ach_pick + 1, maxi(_hud.ach_count() - 1, 0))
			else:
				_hud.menu_pick = posmod(_hud.menu_pick + 1, pack.enemy_defs().size())
		KEY_PAGEUP:
			if _hud.menu_page == 2:
				_hud.ach_pick = maxi(_hud.ach_pick - 12, 0)
		KEY_PAGEDOWN:
			if _hud.menu_page == 2:
				_hud.ach_pick = mini(_hud.ach_pick + 12, maxi(_hud.ach_count() - 1, 0))
		KEY_LEFT, KEY_A:
			if _hud.menu_page == 2:
				_hud.ach_cat -= 1
				_hud.ach_pick = 0
		KEY_RIGHT, KEY_D:
			if _hud.menu_page == 2:
				_hud.ach_cat += 1
				_hud.ach_pick = 0
		KEY_C:
			# v0.8 cosmetics: the next earned outfit, then none.
			if _hud.menu_page == 2 and progress != null:
				var fits := progress.outfits()
				if not fits.is_empty():
					var k := fits.find(str(progress.meta.get("outfit", "")))
					progress.meta["outfit"] = fits[k + 1] if k + 1 < fits.size() else ""
					progress.save()
					_wear_key = "?"


func set_menu_open(open: bool) -> void:
	_menu_open = open
	if not open:
		_hold_release = true
		# The tap that closed it (on the hearts) must not open it again.
		_touch.take_menu()
	_touch.visible = _touch.active and not open and not _front_on and not _options_open and not _pause_open
	_hud.menu_page = 0 if open else -1
	_hud.progress = progress
	_hitbox.visible = not open and not _pause_open
	if open:
		_hud.menu_quip = sim.rng.visual.randi_range(0, maxi(pack.count_keys("SHEET_QUIP_") - 1, 0))


## v0.17 a run pauses itself when the window or the browser tab loses focus (alt-tab, a call).
func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_WM_WINDOW_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED]:
		if is_inside_tree() and _pause != null and DisplayServer.get_name() != "headless" and _started and not _front_on and not _pause_open and not _options_open \
				and not _menu_open and not config.get("bot", false) and not config.has("screenshot"):
			set_pause_open(true)


## v0.17 opens or closes the pause menu (game/pause_menu.gd); the room waits while it is open.
func set_pause_open(open: bool) -> void:
	# Lore phase 4: no pause in the dark (the power-off is a beat, not a menu).
	if open and _power_state > 0:
		return
	_pause_open = open
	_hud.paused = open
	# Style A, phase 1d (the gate: "the floor banner peeks out above the pause menu"): the HUD
	# keeps what it drew last until it draws again, and a pause opened after its draw of this
	# frame (a deferred call, the window losing focus, a screenshot) showed the banner it had
	# drawn before. It draws again with the pause in this same frame.
	_hud.queue_redraw()
	if open:
		# Nothing to lose once the player is down or on the end-of-run card.
		_pause.open(_front != null, _started and sim != null and not sim.player_dead and not _shift_choice)
		_pause.floor_no = sim.floor_index + 1 if sim != null else 1
		_pause.seed_code = _seed
		# The stick held while walking is no step in the menu: a step needs a return to neutral.
		_front_axis = _stick_dir()
		# A hit-stop or a shake would hold the frozen room off centre under the menu.
		_hitstop = 0
		_fx.shake = 0.0
		_touch.accept_input = false
		_touch._release_all()
		_hitbox.visible = false
	_pause.visible = open and not _options_open and not _menu_open
	_touch.visible = _touch.active and not open and not _front_on and not _options_open and not _menu_open
	if not open:
		_options_closed_frame = Engine.get_process_frames()
		_touch.take_menu()
		# A finger that slid on the menu does not own a stick in the room.
		_touch._release_all()
		_hold_release = true


## Keys, pad, mouse and touch on the pause menu, as PauseMenu actions.
func _pause_input(event: InputEvent) -> void:
	var action := ""
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_P:
				action = "back"
			KEY_TAB, KEY_O:
				# Not over the question (it is answered first).
				if _pause.confirm.is_empty():
					_pause_do({"do": "sheet" if event.keycode == KEY_TAB else "options"})
				return
			KEY_F11:
				var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
				return
			_:
				action = front_action_for_key(event.keycode)
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_DPAD_UP:
				action = "up"
			JOY_BUTTON_DPAD_DOWN:
				action = "down"
			JOY_BUTTON_DPAD_LEFT:
				action = "left"
			JOY_BUTTON_DPAD_RIGHT:
				action = "right"
			JOY_BUTTON_A:
				action = "ok"
			JOY_BUTTON_B, JOY_BUTTON_BACK, JOY_BUTTON_START:
				action = "back"
	elif event is InputEventScreenTouch and event.pressed:
		_pause_do(_pause.click(event.position))
		return
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT \
			and event.device != InputEvent.DEVICE_ID_EMULATION:
		# A touch also sends an emulated click: the touch itself is handled above.
		_pause_do(_pause.click(event.position))
		return
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		action = "back"
	elif event is InputEventMouseMotion and not _touch.active and event.relative.length() > 2.0:
		_pause.hover(event.position)
	if not action.is_empty():
		_pause_do(_pause.press(action))


## Carries out a PauseMenu command.
func _pause_do(cmd: Dictionary) -> void:
	match str(cmd.get("do", "")):
		"resume":
			set_pause_open(false)
		"restart":
			progress.save()
			set_pause_open(false)
			_seed = _fresh_seed()
			_new_run(_seed)
		"sheet":
			set_menu_open(true)
		"options":
			_set_options_open(true)
		"title":
			to_title()


## The settings' "back to the main menu" line: straight back before the run started, else the
## pause menu's question (a run in progress is lost).
func _ask_title() -> void:
	_set_options_open(false)
	if not _started:
		to_title()
		return
	if not _pause_open:
		set_pause_open(true)
	_pause.pick = _pause.items.find("title")
	# (Asks while a run is going; once the player is down it goes straight back.)
	_pause_do(_pause.press("ok"))


static func _key_event(code: int) -> InputEventKey:
	var k := InputEventKey.new()
	k.keycode = code
	k.pressed = true
	return k


static func _is_key(event: InputEvent, code: int) -> bool:
	return event is InputEventKey and event.pressed and not event.echo and event.keycode == code


## The options menu, two choices that take effect at once: the control preset (up/down or W/S,
## 1/2) and the language (left/right or A/D, 3/4); a click or tap on a line picks it. Enter, Esc
## or O closes; on touch a tap outside the panel or on the invoice slip again.
func _options_input(event: InputEvent) -> void:
	var pick := -1
	var k := SCHEMES.find(scheme)
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_UP, KEY_W, KEY_DOWN, KEY_S:
				pick = (k + 1) % SCHEMES.size()
			KEY_LEFT, KEY_A, KEY_RIGHT, KEY_D, KEY_L:
				pick = SCHEMES.size() + (LOCALES.find(locale) + 1) % LOCALES.size()
			KEY_1, KEY_KP_1:
				pick = 0
			KEY_2, KEY_KP_2:
				pick = 1
			KEY_3, KEY_KP_3:
				pick = 2
			KEY_4, KEY_KP_4:
				pick = 3
			KEY_5, KEY_KP_5, KEY_M:
				set_music(_hud.music_volume, not _hud.music_muted)
			KEY_MINUS, KEY_KP_SUBTRACT:
				set_music(_hud.music_volume - 1, false)
			KEY_EQUAL, KEY_PLUS, KEY_KP_ADD:
				set_music(_hud.music_volume + 1, false)
			KEY_6, KEY_KP_6, KEY_N:
				_toggle_sfx()
			KEY_7, KEY_KP_7:
				set_hints(not _hud.hints)
			KEY_9, KEY_KP_9, KEY_BRACKETLEFT:
				set_sfx(_hud.sfx_volume - 1, false)
			KEY_0, KEY_KP_0, KEY_BRACKETRIGHT:
				set_sfx(_hud.sfx_volume + 1, false)
			KEY_ENTER, KEY_KP_ENTER, KEY_ESCAPE, KEY_O, KEY_SPACE:
				_set_options_open(false)
			KEY_T:
				# v0.12: back to the main menu (only from a run that came from it); v0.17 through
				# the pause menu's question while a run is going.
				if _hud.title_line:
					_ask_title()
	elif event is InputEventJoypadButton and event.pressed:
		# v0.12 the pad (the options open from the main menu too): up/down moves the focus over
		# the rows, A works the row in focus, left/right sets a volume, B, Back or Start closes.
		var rows: int = _hud.OPTION_Y.size() if _hud.title_line else _hud.OPTION_Y.size() - 1
		var f: int = _hud.option_focus
		match event.button_index:
			JOY_BUTTON_DPAD_UP:
				_hud.option_focus = rows - 1 if f <= 0 else f - 1
			JOY_BUTTON_DPAD_DOWN:
				_hud.option_focus = 0 if f < 0 or f >= rows - 1 else f + 1
			JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT:
				var d := -1 if event.button_index == JOY_BUTTON_DPAD_LEFT else 1
				if f == SCHEMES.size() + LOCALES.size():
					set_music(_hud.music_volume + d, false)
				elif f == SCHEMES.size() + LOCALES.size() + 1:
					set_sfx(_hud.sfx_volume + d, false)
			JOY_BUTTON_A:
				pick = f
			JOY_BUTTON_B, JOY_BUTTON_BACK, JOY_BUTTON_START:
				_set_options_open(false)
	elif event is InputEventScreenTouch:
		if event.pressed and (TOUCH.zone_at(event.position, _hud.slip_bottom()) == "options" or not _hud.options_panel().has_point(event.position)):
			_set_options_open(false)
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		# The event's own position (the game grid: the scene has no canvas transform), so an
		# emulated click from a touch hit-tests where the finger was.
		var at: Vector2 = event.position
		pick = _hud.option_at(at)
		if pick < 0 and not _hud.options_panel().has_point(at) and not _in_options_zone(event):
			_set_options_open(false)
	if pick == SCHEMES.size() + LOCALES.size():
		# The music line: the left third quieter, the right third louder, the middle on/off.
		var dx: float = event.position.x - _hud.option_mid_x(pick) if event is InputEventMouseButton else 0.0
		if dx < -22.0:
			set_music(_hud.music_volume - 1, false)
		elif dx > 22.0:
			set_music(_hud.music_volume + 1, false)
		else:
			set_music(_hud.music_volume, not _hud.music_muted)
		return
	if pick == SCHEMES.size() + LOCALES.size() + 1:
		# v0.11 the sound-effects line, the same way.
		var dx: float = event.position.x - _hud.option_mid_x(pick) if event is InputEventMouseButton else 0.0
		if dx < -22.0:
			set_sfx(_hud.sfx_volume - 1, false)
		elif dx > 22.0:
			set_sfx(_hud.sfx_volume + 1, false)
		else:
			_toggle_sfx()
		return
	if pick == SCHEMES.size() + LOCALES.size() + 2:
		set_hints(not _hud.hints)
		return
	if pick == SCHEMES.size() + LOCALES.size() + 3:
		if _hud.title_line:
			_ask_title()
		return
	if pick < 0:
		return
	if pick < SCHEMES.size():
		if SCHEMES[pick] != scheme:
			scheme = SCHEMES[pick]
			_save_scheme()
			_apply_scheme()
	elif LOCALES[pick - SCHEMES.size()] != locale:
		set_locale(LOCALES[pick - SCHEMES.size()])
		_save_setting("ui", "locale", locale)


## v0.8 music volume (0-10) and mute, at once and kept in the settings.
func set_music(volume: int, muted: bool) -> void:
	# Turning music on at volume 0 brings it back at the default.
	if not muted and volume <= 0 and _hud.music_muted:
		volume = MUSIC_DEFAULT
	_hud.music_volume = clampi(volume, 0, 10)
	_hud.music_muted = muted
	if _music != null:
		_music.volume = _hud.music_volume
		_music.muted = muted
		_music.apply_volume()
	_save_setting("audio", "music_volume", str(_hud.music_volume))
	_save_setting("audio", "music_muted", "1" if muted else "0")


## v0.11 sound-effects volume (0-10) and mute, apart from the music's, kept in the settings.
func set_sfx(volume: int, muted: bool) -> void:
	if not muted and volume <= 0 and _hud.sfx_muted:
		volume = SFX_DEFAULT
	_hud.sfx_volume = clampi(volume, 0, 10)
	_hud.sfx_muted = muted
	if _sfx != null:
		_sfx.volume = _hud.sfx_volume
		_sfx.muted = muted
		_sfx.apply_volume()
	_save_setting("audio", "sfx_volume", str(_hud.sfx_volume))
	_save_setting("audio", "sfx_muted", "1" if muted else "0")


## v0.11 on/off for the sound effects: what shows OFF (muted, or turned down to 0) comes back on
## at the default in one press (agy's review: at volume 0 it took two).
## v0.12 accessibility (Mark, 15 Dec 2026: "we don't want red hints"; off by default): the drawn
## attack telegraphs of v0.10-v0.11 for players who need them. Saved with the settings.
func set_hints(on: bool) -> void:
	_hud.hints = on
	_fx.hints = on
	_save_setting("access", "hints", "1" if on else "0")


func _load_hints() -> void:
	var on := false
	if not config.get("bot", false) and not config.get("no_settings", false):
		var cfg := ConfigFile.new()
		if cfg.load(SETTINGS_PATH) == OK:
			on = str(cfg.get_value("access", "hints", "0")) == "1"
	on = on or config.get("hints", false)
	_hud.hints = on
	_fx.hints = on


func _toggle_sfx() -> void:
	if _hud.sfx_muted or _hud.sfx_volume <= 0:
		set_sfx(_hud.sfx_volume if _hud.sfx_volume > 0 else SFX_DEFAULT, false)
	else:
		set_sfx(_hud.sfx_volume, true)


## v0.11 (Mark, 15 Dec 2026: "De muziek mag ook zachter"): the music starts at MUSIC_DEFAULT (4,
## about -16 dB; 7 before). A saved volume of exactly the old default moves down once
## (`audio/defaults` 11 marks it), a volume someone chose stays.
func _load_music_settings() -> void:
	var cfg := ConfigFile.new()
	_hud.music_volume = MUSIC_DEFAULT
	_hud.sfx_volume = SFX_DEFAULT
	if not config.get("no_settings", false) and cfg.load(SETTINGS_PATH) == OK:
		_hud.music_volume = clampi(int(str(cfg.get_value("audio", "music_volume", str(MUSIC_DEFAULT)))), 0, 10)
		if int(str(cfg.get_value("audio", "defaults", "0"))) < 11 and _hud.music_volume == MUSIC_DEFAULT_V8:
			_hud.music_volume = MUSIC_DEFAULT
			_save_setting("audio", "music_volume", str(MUSIC_DEFAULT))
		_hud.music_muted = str(cfg.get_value("audio", "music_muted", "0")) == "1"
		_hud.sfx_volume = clampi(int(str(cfg.get_value("audio", "sfx_volume", str(SFX_DEFAULT)))), 0, 10)
		# v0.13: a saved sound volume of exactly the old default moves down once, like the music.
		if int(str(cfg.get_value("audio", "defaults", "0"))) < 13 and _hud.sfx_volume == SFX_DEFAULT_V11:
			_hud.sfx_volume = SFX_DEFAULT
			_save_setting("audio", "sfx_volume", str(SFX_DEFAULT))
		_hud.sfx_muted = str(cfg.get_value("audio", "sfx_muted", "0")) == "1"
		if int(str(cfg.get_value("audio", "defaults", "0"))) < 13:
			_save_setting("audio", "defaults", "13")
	elif not config.get("no_settings", false) and not FileAccess.file_exists(SETTINGS_PATH):
		# A first start: the defaults are already v0.13's.
		_save_setting("audio", "defaults", "13")
	_music.volume = _hud.music_volume
	_music.muted = _hud.music_muted
	_music.apply_volume()
	if _sfx != null:
		_sfx.volume = _hud.sfx_volume
		_sfx.muted = _hud.sfx_muted
		_sfx.apply_volume()


func _set_options_open(open: bool) -> void:
	if open and _power_state > 0:
		return
	_options_open = open
	_hud.options_open = open
	_hud.title_line = open and _front != null and not _front_on
	_hud.option_focus = -1
	# The touch controls stay out of the way of the menu (and of the front screens and the pause menu).
	_touch.visible = _touch.active and not open and not _front_on and not _menu_open and not _pause_open
	# The hitbox is drawn above the HUD (style guide §3 rule 1); not above the menu.
	_hitbox.visible = not open and not _pause_open
	if not open:
		_hold_release = true
		_options_closed_frame = Engine.get_process_frames()
		# A closing tap on the uptime corner must not also open the pause menu.
		_touch.take_menu()
		_hud.show_hint()


## The language: --locale= for this run only, else the saved choice, else the system (browser)
## language when it is one of LOCALES, else English.
func _load_locale() -> void:
	var saved := ""
	if not config.get("bot", false) and not config.get("no_settings", false):
		var cfg := ConfigFile.new()
		if cfg.load(SETTINGS_PATH) == OK:
			saved = str(cfg.get_value("ui", "locale", ""))
	locale = pick_locale(str(config.get("locale", "")), saved, OS.get_locale_language())
	TranslationServer.set_locale(locale)


## The first of `override` (--locale=), `saved` (the options menu) and `system` (the OS or
## browser language) that is one of LOCALES; English when none is.
static func pick_locale(override: String, saved: String, system: String) -> String:
	for lang in [override, saved, system]:
		if lang in LOCALES:
			return lang
	return "en"


## Switches the language at once: the HUD and the touch controls read their strings through tr()
## when they draw; the short-lived texts already on screen (toast, speech bubbles, boxes) go.
func set_locale(lang: String) -> void:
	locale = lang
	TranslationServer.set_locale(lang)
	if _hud != null:
		_hud.clear_texts()
	if _touch != null:
		_touch.queue_redraw()
	if _hud != null:
		_hud.queue_redraw()


## The hint line and the pointer follow the preset: a cross-hair while the mouse aims.
func _apply_scheme() -> void:
	_hud.scheme = scheme
	if DisplayServer.get_name() != "headless":
		Input.set_default_cursor_shape(Input.CURSOR_CROSS if scheme == "mouse" else Input.CURSOR_ARROW)


func _load_scheme() -> void:
	if config.has("controls"):
		scheme = config["controls"]
	elif not config.get("bot", false) and not config.get("no_settings", false):
		var cfg := ConfigFile.new()
		if cfg.load(SETTINGS_PATH) == OK:
			scheme = str(cfg.get_value("controls", "scheme", scheme))
	if not scheme in SCHEMES:
		scheme = SCHEMES[0]


## Not for the bot, and not when --controls= set the preset (a one-off, like a test).
func _save_scheme() -> void:
	if config.has("controls"):
		return
	_save_setting("controls", "scheme", scheme)


## Keeps one setting in SETTINGS_PATH (the browser's storage on the Web). Never for the bot, a
## test (no_settings) or a run whose language came from --locale=.
func _save_setting(section: String, key: String, value: String) -> void:
	if config.get("bot", false) or config.get("no_settings", false) or (section == "ui" and config.has("locale")):
		return
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)
	cfg.set_value(section, key, value)
	if cfg.save(SETTINGS_PATH) != OK:
		push_warning("could not save %s" % SETTINGS_PATH)


## `stepped`: the simulation stepped this frame. While the game waits (start screen, options
## menu) the frame is redrawn but the per-tick work is skipped: the tick's events would be fed to
## the effects again every frame, effects would run on, and the walk cycle would reset.
func _render(stepped := true) -> void:
	_room_view.refresh_if_needed()
	_room_front.refresh_if_needed()
	_props.refresh_if_needed()
	_objects.refresh()
	_god.drain = _objects.drain_t
	_god.drain_time = ObjectLayer.DRAIN_TIME
	_god.update_view()
	var pm := sim.proj
	_shots.begin()
	_trails.begin()
	# Style A (game/stylea/shots.gd): a skin the look has is drawn from its own sixteen directions,
	# and every shot leaves its trail; the game's own layer draws only a skin not yet converted.
	var a_skin := false
	if _ashots != null:
		_ashots.begin()
		var sk := _skin_key.split("|")
		# (a beam is the game's own stretched picture: no sheet of directions, no trail)
		a_skin = sk.size() >= 5 and _ashots.player_skin(_skin_key, sk[0] if int(sk[1]) == 0 else "", Color(sk[4]))
		# (nothing half-transparent in style A: the screen pass would dither it)
		_shots.modulate.a = 1.0
	for i in pm.count:
		var v: Vector2 = pm.vel[i]
		var dir := v.normalized() if v.length_squared() > 0.0001 else pm.dir0[i]
		var frame := 0
		match _skin_orient:
			"velocity":
				frame = SpriteAtlas.frame_for(dir)
			"spin":
				frame = int(pm.age[i] * 32.0) % SpriteAtlas.FRAMES
			"tumble":
				frame = (SpriteAtlas.frame_for(pm.dir0[i]) + 4 * pm.bounces[i]) % SpriteAtlas.FRAMES
		var scale_ := 2 if pm.flags[i] & ProjectileManager.F_MERGED else 1
		var at: Vector2 = pm.pos[i]
		if pm.length[i] > 0.0:
			at -= dir * _laser_offset
		# v0.16 a lobbed shot flies in an arc over the room (its height from the flight left).
		if pm.arc0[i] > 0.0 and pm.flags[i] & ProjectileManager.F_AIRBORNE:
			var t := clampf(1.0 - pm.travel[i] / pm.arc0[i], 0.0, 1.0)
			at.y -= 4.0 * clampf(pm.arc0[i] * 0.3, 12.0, 48.0) * t * (1.0 - t)
		if _ashots != null:
			_ashots.player(GameView.to_screen(at), dir, frame, scale_, pm.age[i], v.length(), i, sim.tick, pm.length[i] <= 0.0)
			if a_skin:
				continue
		_shots.put(GameView.to_screen(at), frame, scale_)
		if _trail_on:
			_trails.put(GameView.to_screen(at - dir * 14.0 * scale_), SpriteAtlas.frame_for(dir), scale_)
	_shots.finish()
	_trails.finish()
	var en := sim.enemies
	_held_now.clear()
	# (phase 3: an outline over furniture is shown anew each frame by _a_ghost, for whom it is due)
	for gs in _a_ghosts:
		if gs != null:
			gs.visible = false
	# (the room's solid objects, once a frame, for the outlines)
	_a_solid_now.clear()
	if _afig != null and _objects != null:
		_objects.a_solid(_a_solid_now)
	for k in _enemy_sprites.size():
		var s := _enemy_sprites[k]
		_aim_sprites[k].visible = false
		if k >= en.count or en.alive[k] == 0:
			s.visible = false
			_enemy_last_anim[k] = Vector2.ZERO
			continue
		# Lore phase 3: under the carpet only the bulge shows (game/object_layer.gd draws it).
		# (the first 0.3 s of the crawl the sink still shows: the strike of its attack_c row)
		if en.mv_state[k] == EnemyPool.MV_BURROW and en.mv_len[k] - en.mv_t[k] > 0.3:
			s.visible = false
			if k < _glow_sprites.size():
				_glow_sprites[k].visible = false
			continue
		s.visible = true
		var t: int = en.type[k]
		# Style A: a type with a figure sheet is drawn from it (the row it faces, the clip of its
		# phase); every other type keeps the game's own drawing below.
		if _afig != null:
			if t < _afig_ids.size() and not _afig_ids[t].is_empty():
				_a_enemy(k, t, _afig_ids[t], stepped)
				_a_ghost(k, s, _afig_ids[t])
				continue
			if s.region_enabled:
				StyleFigures.release(s)
				s.material = _rim_mat
				if k < _glow_sprites.size():
					_glow_sprites[k].region_enabled = false
					_glow_sprites[k].texture = null
		var want: Texture2D = _enemy_textures[t]
		# v0.10: a boss with a `phase_sprite` changes its look under that share of its hit points
		# (De Chief Purpose Officer's rainbow goes grey on 1 July).
		var phase: Dictionary = pack.enemy_defs()[t].get("phase_sprite", {})
		if not phase.is_empty() and en.hp[k] <= en.max_hp[k] * float(phase.get("below", 0.5)):
			var prel := str(phase.get("sprite", ""))
			if not prel.is_empty() and ResourceLoader.exists(pack.dir + prel):
				want = pack.texture(prel)
		# v0.17 a type with a drawn sheet: the row of its phase (game/enemy_anim.gd), no procedural
		# pose but a small shake, the eye glow from the sheet's own frame.
		var sheet: Texture2D = _anim_textures[t] if t < _anim_textures.size() else null
		if sheet != null and _phase_sheets.has([_stage, t]):
			# The lowest `below` the hit points are under (the sheets sorted by `below`); a patterned
			# boss shows the phase it last rose with (Nyarlathotep's new mask appears after the crawl,
			# not during the bow): its phase's `below`, taken over while it is under the carpet.
			var frac: float = en.hp[k] / maxf(en.max_hp[k], 1.0)
			var pat = pack.enemy_defs()[t].get("pattern", null)
			if pat is Dictionary and pat.get("phases", []).size() > 1:
				# Arena pass 2: a phase with `reveal` (the unmasking) shows at once, from the bow on:
				# the mask comes off as he bows, not after the crawl.
				var cur_ph: Dictionary = pat["phases"][clampi(int(en.pat_phase[k]), 0, pat["phases"].size() - 1)]
				# Lore redesign (§22): only a boss whose new phase opens with a crawl under the carpet
				# waits for it (Nyarlathotep); any other shows its new phase's sheet at once (Rack 0
				# bursts at the roar; until now it kept its first sheet all fight).
				var atk: Array = pack.enemy_defs()[t].get("attacks", [])
				var fi = cur_ph.get("first", -1)
				var crawls: bool = fi is int and fi >= 0 and fi < atk.size() and str(atk[fi].get("kind", "")) == "burrow"
				if en.mv_state[k] == EnemyPool.MV_BURROW or not _shown_phase.has(en.id[k]) or cur_ph.get("reveal", false) or not crawls:
					_shown_phase[en.id[k]] = int(en.pat_phase[k])
				var shown: int = _shown_phase[en.id[k]]
				frac = 1.0 if shown <= 0 else float(pat["phases"][mini(shown, pat["phases"].size() - 1)].get("below", 1.0)) - 0.0001
			for ph in _phase_sheets[[_stage, t]]:
				if frac <= float(ph[0]):
					sheet = ph[1]
					break
		if sheet != null and phase.is_empty():
			var moved_a := en.pos[k].distance_squared_to(_enemy_last[k]) > 0.04
			_enemy_last[k] = en.pos[k]
			_draw_anim(k, t, sheet, moved_a)
			continue
		_enemy_last_anim[k] = Vector2.ZERO
		s.z_index = 0
		if _face.size() > 512:
			_face.clear()
			_flash_tick.clear()
			_lock_tick.clear()
			_turn_tick.clear()
			_walk_phase.clear()
			_walk_row.clear()
			_walk_stop.clear()
		if s.texture != want:
			s.texture = want
			s.hframes = _enemy_frames[t]
			s.vframes = 1
			s.offset = Vector2(-s.texture.get_width() / s.hframes / 2.0, -s.texture.get_height()).floor()
		# The feet stand FEET px below the body centre; the walk cycle runs on the tick, phased per enemy.
		s.position = GameView.to_screen(en.pos[k]) + Vector2(0, FEET)
		# v0.15r: it walks only while it moves; standing, it holds the first frame and breathes.
		var moved := en.pos[k].distance_squared_to(_enemy_last[k]) > 0.04
		_enemy_last[k] = en.pos[k]
		if moved or en.mv_state[k] != EnemyPool.MV_NONE:
			s.frame = (sim.tick / WALK_TICKS + en.id[k]) % s.hframes
		else:
			s.frame = 0
			if ((sim.tick + en.id[k] * 11) / IDLE_BOB) % 2 == 1:
				s.position.y -= 1.0
		s.flip_h = sim.player_pos.x < en.pos[k].x
		s.modulate = HIT_FLASH if sim.tick - en.hurt_tick[k] < 3 else _tint_of(en.type[k])
		# v0.12 (Mark, 15 Dec 2026: "we don't want red hints"): no red blink; the colleague acts
		# its move out with its body (game/enemy_pose.gd), so the player learns the poses.
		var pose := EnemyPose.of(sim, k)
		# v0.14 a pose with a drawn frame (Karen's hand in the air): that one frame, when the theme
		# has it (<sprite base>-<pose>.png), for the length of the windup.
		var posed := false
		if not str(pose["frame"]).is_empty():
			var ptex := _pose_texture(t, str(pose["frame"]))
			if ptex != null:
				posed = true
				if s.texture != ptex:
					s.texture = ptex
					s.hframes = 1
					s.vframes = 1
					s.offset = Vector2(-ptex.get_width() / 2.0, -ptex.get_height()).floor()
				s.frame = 0
		s.position += pose["off"]
		s.scale = pose["scale"]
		s.rotation = pose["rot"]
		# v0.15r: a hit squashes it and knocks it back from the player, less for a boss.
		var since := sim.tick - en.hurt_tick[k]
		if en.hurt_tick[k] >= 0 and since >= 0 and since < HIT_TICKS:
			var u := 1.0 - float(since) / HIT_TICKS
			var amp := 0.5 if en.rank[k] >= 1 else 1.0
			s.scale *= Vector2(1.0 + 0.16 * u * amp, 1.0 - 0.14 * u * amp)
			s.position.x += signf(en.pos[k].x - sim.player_pos.x) * roundf(2.0 * u * amp)
		if int(pose["flip"]) >= 0:
			s.flip_h = int(pose["flip"]) == 1
		_strip_shadow(k, GameView.to_screen(en.pos[k]) + Vector2(0, FEET))
		var g := _glow_sprites[k]
		var gt: Texture2D = _glow_textures[t]
		# v0.14 the walk strip's eye glow does not fit a pose's own frame: off while it shows.
		g.visible = gt != null and not posed
		if gt != null:
			if g.texture != gt:
				g.texture = gt
				g.hframes = _enemy_frames[t]
				g.vframes = 1
				g.offset = Vector2(-gt.get_width() / g.hframes / 2.0, -gt.get_height()).floor()
			g.frame = s.frame
			g.flip_h = s.flip_h
			# A slow pulse, phased per enemy (visual only, no RNG).
			g.self_modulate.a = _glow_strength * ANIM_GLOW * STAGE_GLOW[clampi(_stage, 0, 3)] * (0.75 + 0.25 * sin(sim.tick * 0.08 + en.id[k]))
	for layer in _eshot_layers:
		layer.begin()
	var es := sim.eshots
	var rel := _a_release() if _ashots != null and _afig != null else {}
	for i in es.count:
		var sh: int = es.shape[i]
		var src: int = es.src[i]
		if src >= 0 and src < _eshot_look.size():
			sh = _eshot_look[src][sh]
		if _ashots != null and _ashots.enemy(sh, GameView.to_screen(es.pos[i]) + (_a_wall_pull.get(i, Vector2.ZERO) as Vector2), es.vel[i], es.age[i], i, sim.tick, es.pos[i].distance_squared_to(sim.player_pos) < A_SHOT_NEAR * A_SHOT_NEAR, rel.get(i, null), _a_wall_under.has(i), _a_shot_over.has(i), _a_parity(i), _a_behind.has(i)):
			continue
		var frame := 0
		match _eshot_orient[sh]:
			"velocity":
				frame = SpriteAtlas.frame_for(es.vel[i])
			"velocity4":
				# Right angles only: the pre-rendered right-angle frames are exact pixel copies,
				# so 1-pixel details (the bad ticket's torn ends) always survive.
				frame = (int(round(SpriteAtlas.frame_for(es.vel[i]) / 4.0)) * 4) % SpriteAtlas.FRAMES
		_eshot_layers[sh].put(GameView.to_screen(es.pos[i]), frame)
	for layer in _eshot_layers:
		layer.finish()
	if _ashots != null:
		_ashots.finish()
	for k in _familiar_sprites.size():
		var fs := _familiar_sprites[k]
		if k >= sim.familiars.size() or _q3_ending or _power_state > 0:
			fs.visible = false
			continue
		var it: ItemDef = sim.familiars[k][0]
		var frel: String = it.familiar.get("sprite", "")
		var tex := pack.texture(frel) if not frel.is_empty() else null
		if tex == null:
			fs.visible = false
			continue
		if fs.texture != tex:
			fs.texture = tex
			fs.hframes = 4
			fs.offset = Vector2(-tex.get_width() / 8.0, -tex.get_height()).floor()
			if GameView.style_a:
				fs.offset = GameView.snap(Vector2(-tex.get_width() / 8.0, -tex.get_height()))
		fs.visible = true
		fs.position = GameView.to_screen(sim.familiars[k][1]) + Vector2(0, 8)
		if GameView.style_a:
			# (no rim light round a familiar: its ink outline is enough)
			fs.material = null
			# (view only: clear of the hero and of each other, game/stylea/fx.gd)
			# and on the floor beside him (his feet are PLAYER_FEET under his middle), not at his chest
			fs.position = GameView.snap(StyleFx.familiar_spot(k, fs.position, GameView.to_screen(sim.player_pos) + Vector2(0, 8)) + Vector2(0, 10))
		fs.frame = (sim.tick / WALK_TICKS + k) % 4
	for k in _turret_sprites.size():
		var ts := _turret_sprites[k]
		ts.visible = k < sim.turrets.size() and ts.texture != null
		if ts.visible:
			ts.position = GameView.to_screen(sim.turrets[k][0])
			ts.offset = Vector2(-ts.texture.get_width() / 2.0, -ts.texture.get_height()).floor()
			# The last second it blinks: the jam is clearing.
			ts.modulate.a = 0.5 if sim.turrets[k][1] < 1.0 and sim.tick % 8 < 4 else 1.0
	for k in _greats.size():
		if _greats[k].visible:
			_greats[k].frame = (sim.tick / (WALK_TICKS * 2) + k) % _greats[k].hframes
	if stepped and _greats[0].visible:
		_murmur_wait -= CoreSim.DT
		var n := pack.count_keys("CONGREGATION_BUBBLE_")
		if _murmur_wait <= 0.0 and n > 0:
			_murmur_wait = sim.rng.visual.randf_range(2.5, 4.5)
			var g := _greats[sim.rng.visual.randi_range(0, _greats.size() - 1)]
			if g.visible:
				_hud.free_bubble(g.position + Vector2(0, g.offset.y - 2), tr("CONGREGATION_BUBBLE_%d" % sim.rng.visual.randi_range(0, n - 1)))
	_drift.refresh(stepped)
	if stepped:
		_freed_step(CoreSim.DT)
		_a_freed_step(CoreSim.DT)
	_drops_step()
	_player.position = GameView.to_screen(sim.player_pos) + Vector2(0, PLAYER_FEET)
	# v0.17 round 4: a shot kicks the player back a pixel for two ticks.
	if stepped and sim.ev_fired > 0 and sim.aim >= 0:
		_recoil = 2
		_recoil_dir = -CoreSim.DIRS8[sim.aim]
	elif stepped:
		_recoil = maxi(_recoil - 1, 0)
	if _recoil > 0:
		_player.position += _recoil_dir.round()
	var moved := sim.player_pos - _player_last
	_player_last = sim.player_pos
	if stepped:
		if moved.length_squared() > 0.01:
			# Anim pass (25 Dec, agy round 10): the walk frame follows the ground covered
			# (PLAYER_STRIDE pixels a frame), not the ticks, so the feet keep to the floor at any speed.
			# Anim pass round 5: per character (theme.json characters `stride`: the drawn foot's
			# travel per frame of the walk: eight frames since 28 Dec 2026).
			var stride := float(current_character().get("stride", PLAYER_STRIDE))
			_player_walk += maxf(GameView.to_screen(sim.player_pos).distance_to(GameView.to_screen(sim.player_pos - moved)), 0.0) / maxf(stride, 1.0)
			_player_walk = maxf(_player_walk, 0.001)
			if absf(moved.x) > 0.05:
				_player.flip_h = moved.x < 0.0
		else:
			_player_walk = 0.0
	_player_back = false
	if sim.aim >= 0:
		var ax := CoreSim.DIRS8[sim.aim].x
		if absf(ax) > 0.1:
			_player.flip_h = ax < 0.0
			# Walking away from where you shoot: the steps run backwards (a backpedal, no moonwalk).
			_player_back = _player_walk > 0.0 and moved.x * ax < -0.05
	_player_idle = _player_walk == 0.0
	# Style A: a character with a figure sheet is drawn from it; worn items wait for their own
	# style A strips (docs/reference/style-a.md).
	var a_hero := _a_hero_id()
	if not a_hero.is_empty():
		_a_player(a_hero, moved, stepped)
	else:
		if _player.region_enabled:
			StyleFigures.release(_player)
			_player.material = _rim_mat
			var psh: Node = _player.get_node_or_null("shadow")
			if psh != null:
				psh.visible = false
			if _tentacle != null:
				_tentacle.visible = true
		_apply_character_look()
		# (the walk has eight frames too since 28 Dec 2026: the strip shown says which it is, not its frame count)
		if _player_idle_strip:
			var breath := (sim.tick / IDLE_TICKS) % 4
			_player.frame = breath + (4 if sim.tick % BLINK_EVERY < BLINK_TICKS else 0)
			_wear_frame = IDLE_WEAR[breath]
		else:
			if _player_walk == 0.0:
				_player.frame = 0
			else:
				var pf := int(_player_walk) % _player.hframes      # (round 2: the first step starts on the contact frame)
				_player.frame = (_player.hframes - pf) % _player.hframes if _player_back else pf
			_wear_frame = _player.frame
		# v0.15i: the tentacle moves first, so its strip hides in the same frame the drawn one shows.
		_sync_tentacle()
		if stepped and _tentacle != null:
			_tentacle.ingest()
			_tentacle.advance(CoreSim.DT)
		_update_wear()
		_update_senior_look()
		_update_mood_look()
	# Round 6: never invisible while invulnerable (you lost yourself in the crowd): it blinks to 45 %.
	_player.visible = true
	_player.modulate.a = 1.0 if sim.player_iframes <= 0.0 or int(sim.player_iframes * 20.0) % 2 == 0 else 0.45
	# (style A: the blink is a lighter drawing, never see-through: `_a_player`)
	if not a_hero.is_empty():
		_player.modulate.a = 1.0
	elif GameView.style_a and _a_lit != null:
		# (style A on the game's own strips, a Senior form: the same pale-outline blink, never
		# see-through; at 45 % over the dark floor the palette pass dithered the form into a brown
		# double exposure: mechanics audit, 30 Dec 2026)
		var blink_on := _player.modulate.a < 1.0
		_player.modulate.a = 1.0
		_player.material = _a_lit if blink_on else _rim_mat
	if a_hero.is_empty():
		_update_ghost()
	else:
		_player_ghost.visible = false
	_update_tell_ghosts()
	# v0.15r: a hit lands: the character flinches (squashed, then back) for HIT_TICKS.
	if stepped:
		if _player_hits >= 0 and sim.hits_taken > _player_hits:
			_player_hurt = HIT_TICKS
			# v0.17 a hit on you lands hard: a shake, a red edge, a short freeze (hit-stop).
			_fx.shake = maxf(_fx.shake, 0.22)
			_fx.hurt_flash = _fx.HURT_FLASH
			_hitstop = maxi(_hitstop, HITSTOP_HURT)
		else:
			_player_hurt = maxi(_player_hurt - 1, 0)
		_player_hits = sim.hits_taken
		# v0.17 round 8: opening fire lands: the first hit after a pause of FIRST_HIT_GAP ticks
		# holds the world one tick.
		for ev in sim.ev_hits:
			if ev.size() > 3:
				_hit_dir[int(ev[3])] = ev[2]
		if _hit_dir.size() > 512:
			_hit_dir.clear()
		if not sim.ev_hits.is_empty():
			if absi(sim.tick - _last_hit_tick) >= FIRST_HIT_GAP:
				_hitstop = maxi(_hitstop, 1)
			_last_hit_tick = sim.tick
		# v0.17 round 4: a hit that lands in a colleague's opening (the recovery after its blow)
		# gets a short beat: the punish is felt (at most one in PUNISH_GAP ticks).
		if absi(sim.tick - _punish_tick) >= PUNISH_GAP:
			var pen := sim.enemies
			for k in pen.count:
				if pen.alive[k] != 0 and pen.hurt_tick[k] == sim.tick and EnemyPhase.of(sim, k, false) == EnemyPhase.RECOVER:
					_punish_tick = sim.tick
					_hitstop = maxi(_hitstop, HITSTOP_PUNISH)
					break
	var flinch := float(_player_hurt) / HIT_TICKS
	# Round 9: the flinch in whole pixels (a scaled squash broke the outline): a 1 px drop and back.
	_player.scale = Vector2.ONE
	if flinch > 0.4:
		_player.position.y += 1.0
	if stepped:
		_fx.ingest()
		_fx.advance(CoreSim.DT)
		# v0.3: a suspicious monitor that just minimised says its excuse.
		for c in _objects.sus_events:
			var n := pack.count_keys("SUS_BUBBLE_")
			if n > 0:
				_hud.free_bubble(GameView.to_view(c) + Vector2(0, -20) * GameView.vk(), tr("SUS_BUBBLE_%d" % sim.rng.visual.randi_range(0, n - 1)))
	# A computer burst shakes the room a little (never the HUD band, which stays put).
	var sh := Vector2.ZERO
	_shake_n += 1
	if _hitstop > 0:
		# v0.17 round 4: during a hit-stop the world holds but the room trembles a pixel (from the
		# frame count: the tick stands still, so a shake from it froze the room off centre).
		sh = Vector2(float(_shake_n % 2) * 2.0 - 1.0, 0.0)
	elif _fx.shake > 0.0:
		# Eased out: the amplitude falls with the square of what is left.
		var q := minf(_fx.shake / 0.3, 1.0)
		var amp := ceilf(q * q * 4.0)
		sh = Vector2(float((_shake_n * 7) % 3 - 1), float((_shake_n * 5) % 3 - 1)) * amp
	# Lore round 3: in a hall larger than the screen the world moves under a fixed HUD.
	_update_cam()
	# (phase 3: the zoomed world's camera moves the world's own buffer, not the nodes)
	position = sh - (Vector2.ZERO if GameView.zoom_on else GameView.cam)
	if _zoom != null:
		_zoom.place()
	_hud.position = -position
	_touch.position = -position
	if _pause != null:
		_pause.position = -position
	if _light != null:
		_light.position = GameView.cam
	_hitbox.queue_redraw()
	var names := PackedStringArray()
	var counted := {}
	for it in held:
		counted[it.id] = counted.get(it.id, 0) + 1
	for it in held:
		if counted.has(it.id):
			var n: int = counted[it.id]
			names.append(tr(it.name) if n == 1 else tr("UI_ITEM_COPIES") % [tr(it.name), n])
			counted.erase(it.id)
	_hud.tick_ms = tick_ms
	_hud.update_hud(CoreSim.DT, names)


## v0.3 wearables: the overlays of the carried items' `visual.wear`, following the player's frame
## and facing (Mark: "Changes in appearance on the main character").
## v0.15i: the wearables shown now: the carried items', the outfit, the Super Senior's tier, minus
## what a Senior form redraws (shared by _update_wear and _sync_tentacle).
func _worn_now() -> Dictionary:
	var worn := {}
	# v0.16 one look per body zone (WearZones, theme.json `wear_zones`).
	var wz: Dictionary = pack.meta.get("wear_zones", {}) if pack != null else {}
	WearZones.pick(held + sim.transforms if sim != null else held, wz, worn)
	# A Super Senior form redraws the body: a shirt cut from the walk frames would not fit it.
	if sim != null and sim.senior_tier > 0:
		for k in worn.keys():
			if str(wz.get(k, "")) == "torso":
				worn.erase(k)
	# v0.8 cosmetics: the outfit chosen on the achievements page (C).
	var outfit := str(progress.meta.get("outfit", "")) if progress != null else ""
	if not outfit.is_empty() and progress.outfits().has(outfit):
		worn[outfit] = true
	# v0.14 the Super Senior's tier as a wearable (theme.json wear senior_<tier>), only for a
	# character without its own tier strips (v0.15b: all four have them; _apply_character_look,
	# and Theme B has no senior_<tier> wearables any more).
	if sim != null and sim.senior_tier > 0 and current_character().get("senior", {}).get("sprites", []).is_empty():
		worn["senior_%d" % sim.senior_tier] = true
	# v0.15b: a form that redraws a worn piece (Hank's keyboard as a staff, Mike's headset) hides
	# that wearable while transformed (characters `senior.hide_wear`; agy's review of #89).
	if sim != null and sim.senior_tier > 0:
		for k in current_character().get("senior", {}).get("hide_wear", []):
			worn.erase(str(k))
	return worn


## v0.15i: the moving tentacle learns, before it reads this tick's lashes, whether it is worn (also
## not while a Senior form hides it), which way the player faces and which sim it follows; fx_view
## draws the plain lash only when it is not (agy's review: in _update_wear this came a tick late).
func _sync_tentacle() -> void:
	if _tentacle == null:
		return
	var on := sim != null and _worn_now().has(str(_tentacle.cfg.get("wear", "")))
	if on != _tentacle.worn or _player.flip_h != _tentacle.flip:
		_tentacle.queue_redraw()
	_tentacle.sim = sim
	_tentacle.worn = on
	_tentacle.flip = _player.flip_h
	_fx.tentacle_worn = on


## v0.16 a look drawn per character (theme.json `wear_variants`: key -> {character id: strip}; the
## shirts, poured into each figure's torso) swaps in for the character being played.
func _wear_variant(w: Sprite2D) -> void:
	var variants: Dictionary = pack.meta.get("wear_variants", {}).get(str(w.get_meta("wear", "")), {})
	if variants.is_empty():
		return
	var rel := str(variants.get(str(current_character().get("id", "")), w.get_meta("rel", "")))
	if w.get_meta("shown_rel", "") != rel and ResourceLoader.exists(pack.dir + rel):
		w.texture = pack.texture(rel)
		w.set_meta("shown_rel", rel)


func _update_wear() -> void:
	var keys := ""
	var worn := _worn_now()
	for k in worn:
		keys += k
	# v0.13 eyes on the mutations: a blink now and then, wide after an explosion nearby.
	if sim != null:
		# A new run starts its ticks at 0 again: a startle of the last run does not carry over
		# (agy's review of #80).
		if _wear_wide_until > sim.tick + Blink.WIDE:
			_wear_wide_until = -1
		_wear_wide_until = Blink.startle(sim.ev_explosions, sim.player_pos, sim.tick, _wear_wide_until)
	var blinks: Dictionary = pack.meta.get("blink", {})
	# v0.15f: a wearable that makes way for another (theme.json wear_lift: key -> [other, rows]):
	# the halo rises over the third eye when both are worn.
	var lifts: Dictionary = pack.meta.get("wear_lift", {})
	# v0.15i: while the tentacle rises or whips, the drawn one stands in for its strip.
	var tentacle_key := str(_tentacle.cfg.get("wear", "")) if _tentacle != null else ""
	for w in _wear_sprites:
		w.visible = worn.has(w.get_meta("wear"))
		if w.visible and _tentacle != null and str(w.get_meta("wear")) == tentacle_key and _tentacle.active():
			w.visible = false
		var lift: Array = lifts.get(str(w.get_meta("wear")), [])
		w.set_meta("lift", float(lift[1]) if w.visible and lift.size() == 2 and worn.has(str(lift[0])) else 0.0)
		if w.visible:
			_wear_variant(w)
			var rel := str(w.get_meta("rel", ""))
			if blinks.has(rel) and sim != null:
				var look := Blink.look(sim.tick, Blink.salt(rel.length(), w.get_index()), _wear_wide_until)
				var alt := str(blinks[rel].get(look, "")) if not look.is_empty() else ""
				var tex := pack.texture(alt if not alt.is_empty() else rel)
				if tex != null and w.texture != tex:
					w.texture = tex
			w.frame = _wear_frame
			w.flip_h = _player.flip_h
		_place_wear(w)
	_wear_key = keys


## v0.14 the Super Senior on the player (v0.15b: the character's own tier strip, swapped in by
## _apply_character_look; the v0.14 overlay senior_<tier> only for a character without strips,
## _update_wear); here the glow in the tier's colour that pulses (theme.json `senior_looks`: per
## tier [overlay, colour]).
func _update_senior_look() -> void:
	var tier := sim.senior_tier if sim != null else 0
	_apply_character_look()
	_player.self_modulate = Color.WHITE
	if tier <= 0:
		return
	# v0.15b: the character's own glow per tier (characters `senior.glow`), else the theme's.
	var glow: Array = current_character().get("senior", {}).get("glow", [])
	var looks: Array = pack.meta.get("senior_looks", [])
	var look: Array = looks[tier - 1] if tier <= looks.size() else []
	var col := Color(str(look[1])) if look.size() > 1 else Color(1.0, 0.75, 0.2)
	if tier <= glow.size():
		col = Color(str(glow[tier - 1]))
	var pulse := 0.5 + 0.5 * sin(sim.tick * 0.35)
	_player.self_modulate = Color.WHITE.lerp(col, 0.18 + 0.12 * pulse) * 1.15


## v0.16 mood looks (docs/plans/v0.16.md §4.2, Mark's V4: YES): while a status is on the player
## the whole figure changes a little, drawn by the game: Monday greyer and a pixel lower, Weekend a
## warm glow, Deadline Panic a jitter; Toxic's olive wisps rise from the fx layer (fx_view).
func _update_mood_look() -> void:
	if sim == null:
		return
	var mk := sim.statuses.index_of("monday")
	var wk := sim.statuses.index_of("weekend")
	var dk := sim.statuses.index_of("deadline")
	if mk >= 0 and sim.p_status[mk] > 0.0:
		_player.self_modulate = _player.self_modulate.lerp(Color(0.62, 0.66, 0.74), 0.45)
		_player.position.y += 1.0
	if wk >= 0 and sim.p_status[wk] > 0.0:
		var pulse := 0.5 + 0.5 * sin(sim.tick * 0.25)
		_player.self_modulate = _player.self_modulate.lerp(Color(1.0, 0.86, 0.45), 0.16 + 0.08 * pulse * sim.p_stacks[wk]) * 1.08
	if dk >= 0 and sim.p_status[dk] > 0.0 and sim.tick % 8 < 2:
		_player.position.x += 1.0 if sim.tick % 16 < 8 else -1.0


## Readability check only: N bad tickets in a ring around the player, drifting outward. A local,
## fixed-seed generator (never the global RNG), so the check image is the same every time.
func _stress(n: int) -> void:
	var g := RandomNumberGenerator.new()
	g.seed = 20261203
	var shape := maxi(0, EnemyShotPool.SHAPES.find("card"))
	for k in n:
		var a := g.randf() * TAU
		var r := g.randf_range(40.0, 420.0)
		var p := sim.player_pos + Vector2(cos(a), sin(a) * 0.8) * r
		p = p.clamp(Vector2(sim.room.inner.position) + Vector2(8, 8), Vector2(sim.room.inner.end) - Vector2(8, 8))
		sim.eshots.add(p, Vector2(cos(a), sin(a)) * g.randf_range(20.0, 60.0), shape)


func _record(path: String, last: bool) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	# `--reel-of=player|<enemy id>` (with --record): only a 128 x 128 crop of the buffer round that
	# figure (the first one of that type alive), for a clip of one figure's motion in the game.
	# Phase 3, the world zoomed (code review M4): the crop is cut from the world's own 544 x 306 after
	# the look-up (PalettePass.world_shot), so a reel is whole world pixels, 128 x 128 of them, as
	# before the zoom (the screen's 3- and 4-pixel blocks would read as jitter); without the HUD. The
	# camera keeps that figure in the middle meanwhile (_update_zoom_cam).
	# A clip without --reel-of is the screen as the player sees it, 1280 x 720 (comp_scale 2).
	var who := str(config.get("reel_of", ""))
	var at := Vector2(-1, -1)
	if who == "player":
		at = _player.position + position
	elif not who.is_empty():
		for k in sim.enemies.count:
			if sim.enemies.alive[k] != 0 and str(pack.enemy_defs()[sim.enemies.type[k]].get("id", "")) == who:
				at = _enemy_sprites[k].position + position
				break
	# (zoomed: where the node draws on the world's buffer, which looks through the camera)
	var zoomed := GameView.zoom_on and at.x >= 0.0
	if zoomed:
		at = (at - GameView.cam) * GameView.A_K
	await RenderingServer.frame_post_draw
	if not is_inside_tree():
		return
	if not who.is_empty():
		if at.x >= 0.0:
			# (in style A the picture after the palette pass, which the window's own is not)
			var img: Image = PalettePass.world_shot(self) if zoomed else null
			var k := 1.0
			if img == null:
				img = PalettePass.shot(self)
				k = float(img.get_width()) / GameView.SIZE.x
			var c := Vector2i((at * k).round()) - Vector2i(64, 96)
			var crop := Image.create_empty(128, 128, false, img.get_format())
			crop.blit_rect(img, Rect2i(c, Vector2i(128, 128)), Vector2i.ZERO)
			crop.save_png(path)
	else:
		PalettePass.shot(self).save_png(path)
	if last:
		get_tree().quit()


func _capture(path: String) -> void:
	# The invulnerability blink may hide the player sprite on the captured tick; a screenshot
	# shows the player (the hitbox is drawn either way).
	_player.visible = true
	if config.has("show_menu"):
		set_menu_open(true)
		_hud.menu_page = int(config["show_menu"])
		_hud.queue_redraw()
	if config.get("show_options", false):
		_hud.options_open = true
		_hud.queue_redraw()
		_hitbox.visible = false
	# v0.17 --show-pause[=title|restart|touch|touch-button|touch-held]: the pause menu over the frame (its
	# question, or with the touch controls behind it; touch-button: only the slip's pause sign).
	if config.has("show_pause"):
		_started = true
		var how := str(config["show_pause"])
		if how == "touch-button" or how == "touch-held":
			_touch.set_active(true)
			_touch.visible = true
			_hud.touch_on = true
			_hitbox.visible = false
			# (phase 1d, touch-held: and a thumb on the aim stick, the stick drawn as it is held)
			if how == "touch-held":
				_touch._owner["aim"] = 7
				_touch._aim_origin = Vector2(400, 200)
				_touch._aim_at = Vector2(414, 192)
				_touch.queue_redraw()
		else:
			if how == "touch":
				_touch.set_active(true)
				_hud.touch_on = true
			set_pause_open(true)
			# A screenshot has no title screen behind it; the menu shows as it does in a real run.
			_pause.open(true, true)
			_pause.touch_on = how == "touch"
			_pause.visible = true
			if how in ["title", "restart"]:
				_pause.pick = _pause.items.find(how)
				_pause.press("ok")
			_pause.queue_redraw()
	# v0.9 screenshots: --show-card=shift (the end-of-run choice) or hr (an HR card, set early in
	# _new_run's caller below so its punch has come).
	if config.get("show_card", "") == "shift":
		_hud.shift_over(true)
	# v0.17 --show-card=down: the moment the player goes down (the seed and how to replay it).
	if config.get("show_card", "") == "down":
		_hud.toast(tr("UI_DOWN"), true)
		_hud.down_seed(sim.rng.code)
	if config.has("show_intro"):
		_hud.waiting = true
		_hud.touch_on = config["show_intro"] == "touch"
		_hud.scheme = "touch" if _hud.touch_on else scheme
		_touch.set_active(_hud.touch_on)
		_hud.queue_redraw()
		_hitbox.visible = false
	await RenderingServer.frame_post_draw
	# (in style A the picture after the palette pass, which the window's own is not)
	var img := PalettePass.shot(self)
	# (4x the game's 480x270, 3x style A's 640x360: both 1920x1080; phase 3: the zoomed world's
	# picture is 1920 x 1080 already)
	var up := maxi(1, roundi(1920.0 / img.get_width()))
	img.resize(img.get_width() * up, img.get_height() * up, Image.INTERPOLATE_NEAREST)
	img.save_png(path)
	if config.get("look_report", false):
		var miss := pack.style_missing.keys()
		miss.sort()
		print("look report: %d converted, %d not: %s" % [pack.style_found.size(), miss.size(), " ".join(miss)])
	print("screenshot saved: %s (tick %d, %d projectiles, %d enemies, modules: %s, player at %s)" % [
		path, sim.tick, sim.proj.count, sim.enemies.alive_count(), ", ".join(sim.build.module_ids()), GameView.to_screen(sim.player_pos)])
	get_tree().quit()


## v0.17 the Web address's query string ("?floor=16&seed=ABCD2345"; "" off the Web). A test or a
## desktop trial passes one as config "address" (--address=?floor=16).
func _web_query() -> String:
	if config.has("address"):
		return str(config["address"])
	if not OS.has_feature("web"):
		return ""
	return str(JavaScriptBridge.eval("window.location.search || ''", true))


## One value from the Web address (?name=value), "" when it is not there (StartParams.query_param).
func _web_param(name_: String) -> String:
	return StartParams.query_param(_web_query(), name_)


## Anim pass round 2: a trial switch from the Web address (?name=1); false off the Web.
static func _web_flag(name: String) -> bool:
	if not OS.has_feature("web"):
		return false
	var v: Variant = JavaScriptBridge.eval("new URLSearchParams(window.location.search).get('%s') || ''" % name, true)
	return str(v) == "1"


static func _parse_args(args: PackedStringArray) -> Dictionary:
	var c := {}
	for a in args:
		if a == "--bot":
			c["bot"] = true
		elif a == "--light-fx":
			c["light_fx"] = true
		elif a == "--audio":
			c["audio"] = true
		elif a == "--barks-often":
			c["barks_often"] = true
		elif a == "--god":
			c["god_mode"] = true
		elif a.begins_with("--style="):
			c["style"] = a.substr(8).to_lower()
		elif a.begins_with("--look="):
			c["look"] = a.substr(7).to_lower()
		elif a == "--look-report":
			c["look_report"] = true
		elif a == "--no-pass":
			c["no_pass"] = true
		elif a == "--no-zoom":
			c["no_zoom"] = true
		elif a.begins_with("--reel-of="):
			c["reel_of"] = a.substr(10)
		elif a.begins_with("--record="):
			# (a style slice only: every third frame as a PNG in this folder, until --frames)
			c["record"] = a.substr(9)
		elif a == "--fps":
			c["fps"] = true
		elif a == "--no-light":
			c["no_light"] = true
		elif a.begins_with("--seed="):
			c["seed"] = RngStreams.normalize(a.substr(7))
		elif a.begins_with("--address="):
			c["address"] = a.substr(10)
		elif a.begins_with("--items="):
			c["items"] = a.substr(8).split(",", false)
		elif a.begins_with("--locale="):
			c["locale"] = a.substr(9)
		elif a.begins_with("--character="):
			c["character"] = int(a.substr(12))
		elif a == "--stand":
			c["stand"] = true
		elif a == "--show-options":
			c["show_options"] = true
		elif a == "--show-intro" or a.begins_with("--show-intro="):
			c["show_intro"] = a.substr(13) if a.length() > 13 else "keys"
		elif a.begins_with("--controls="):
			c["controls"] = a.substr(11)
		elif a.begins_with("--waves="):
			c["waves"] = Array(a.substr(8).split(",", false)).map(func(x): return int(x))
		elif a.begins_with("--show-menu="):
			c["show_menu"] = int(a.substr(12))
		elif a == "--show-pause" or a.begins_with("--show-pause="):
			c["show_pause"] = a.substr(13) if a.length() > 13 else "list"
		elif a in ["--show-title", "--show-slots", "--show-confirm", "--show-menu", "--show-chars", "--show-challenges", "--show-seed", "--show-credits", "--show-licences"]:
			c["show_front"] = a.substr(7)
		elif a == "--no-title":
			c["no_title"] = true
		elif a == "--endless":
			c["endless"] = true
		elif a == "--boom":
			c["boom"] = true
		elif a == "--hints":
			c["hints"] = true
		elif a == "--hold-fire":
			c["hold_fire"] = true
		elif a.begins_with("--show-card="):
			c["show_card"] = a.substr(12)
		elif a.begins_with("--floor="):
			c["floor"] = int(a.substr(8))
		elif a.begins_with("--room="):
			c["room"] = a.substr(7)
		elif a.begins_with("--boss-hp="):
			c["boss_hp"] = float(a.substr(10))
		elif a.begins_with("--boss-free="):
			c["boss_free"] = int(a.substr(12))
		elif a.begins_with("--status="):
			c["status"] = Array(a.substr(9).split(",", false))
		elif a.begins_with("--types="):
			c["types"] = Array(a.substr(8).split(",", false))
		elif a.begins_with("--senior="):
			c["senior"] = int(a.substr(9))
		elif a == "--transform":
			c["transform"] = true
		elif a.begins_with("--frames="):
			c["frames"] = int(a.substr(9))
		elif a.begins_with("--stress="):
			c["stress"] = int(a.substr(9))
		elif a.begins_with("--screenshot="):
			c["screenshot"] = a.substr(13)
			c["bot"] = true
	return c


## The theme's enemy shot pictures (theme.json enemyShots) and, in a look, what the look adds (phase 3:
## stylea/shots.json "enemy_shots", a picture only the look has, so the game's own look is unchanged).
func _enemy_shot_specs() -> Dictionary:
	var shots: Dictionary = pack.meta.get("enemyShots", {})
	var more: Dictionary = pack.style_json("shots.json").get("enemy_shots", {})
	if more.is_empty():
		return shots
	var out := shots.duplicate()
	for k in more:
		if not out.has(k):
			out[k] = more[k]
	return out


## Who throws what (theme.json enemyShotLooks) and, in a look, its own additions (stylea/shots.json "looks",
## per enemy id and shape: the Plumber's fitting is style A's alone).
func _enemy_shot_looks() -> Dictionary:
	var looks: Dictionary = pack.meta.get("enemyShotLooks", {})
	var more: Dictionary = pack.style_json("shots.json").get("looks", {})
	if more.is_empty():
		return looks
	var out := looks.duplicate(true)
	for id in more:
		var row: Dictionary = (out.get(id, {}) as Dictionary).duplicate()
		row.merge(more[id], true)
		out[id] = row
	return out


## Twin-stick bindings, made in code so they are readable here. move_*: WASD and the left stick;
## arrow_*: the arrow keys (they move or shoot by preset, read_controls); shoot_*: the right stick.
static func _setup_input() -> void:
	var binds := {
		"move_left": [KEY_A, JOY_AXIS_LEFT_X, -1.0], "move_right": [KEY_D, JOY_AXIS_LEFT_X, 1.0],
		"move_up": [KEY_W, JOY_AXIS_LEFT_Y, -1.0], "move_down": [KEY_S, JOY_AXIS_LEFT_Y, 1.0],
		"arrow_left": [KEY_LEFT, -1, 0.0], "arrow_right": [KEY_RIGHT, -1, 0.0],
		"arrow_up": [KEY_UP, -1, 0.0], "arrow_down": [KEY_DOWN, -1, 0.0],
		"shoot_left": [KEY_NONE, JOY_AXIS_RIGHT_X, -1.0], "shoot_right": [KEY_NONE, JOY_AXIS_RIGHT_X, 1.0],
		"shoot_up": [KEY_NONE, JOY_AXIS_RIGHT_Y, -1.0], "shoot_down": [KEY_NONE, JOY_AXIS_RIGHT_Y, 1.0],
	}
	# v0.3 start: the card button (the active item): Q, the right mouse button or the pad's X.
	if not InputMap.has_action("card"):
		InputMap.add_action("card")
		var q := InputEventKey.new()
		q.physical_keycode = KEY_Q
		InputMap.action_add_event("card", q)
		var x := InputEventJoypadButton.new()
		x.device = -1
		x.button_index = JOY_BUTTON_X
		InputMap.action_add_event("card", x)
	# v0.14 the power button (the Super Senior): F, the middle mouse button or the pad's right
	# bumper.
	if not InputMap.has_action("power"):
		InputMap.add_action("power")
		var f := InputEventKey.new()
		f.physical_keycode = KEY_F
		InputMap.action_add_event("power", f)
		var rb := InputEventJoypadButton.new()
		rb.device = -1
		rb.button_index = JOY_BUTTON_RIGHT_SHOULDER
		InputMap.action_add_event("power", rb)
		var mm := InputEventMouseButton.new()
		mm.button_index = MOUSE_BUTTON_MIDDLE
		InputMap.action_add_event("power", mm)
	# v0.2: the action button (read a terminal, open a chest): E, Space or the pad's A.
	if not InputMap.has_action("use"):
		InputMap.add_action("use")
		for k in [KEY_E, KEY_SPACE]:
			var key := InputEventKey.new()
			key.physical_keycode = k
			InputMap.action_add_event("use", key)
		var btn := InputEventJoypadButton.new()
		btn.device = -1
		btn.button_index = JOY_BUTTON_A
		InputMap.action_add_event("use", btn)
	for action in binds:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action, 0.25)
		if binds[action][0] != KEY_NONE:
			var key := InputEventKey.new()
			key.physical_keycode = binds[action][0]
			InputMap.action_add_event(action, key)
		if binds[action][1] >= 0:
			var joy := InputEventJoypadMotion.new()
			joy.device = -1
			joy.axis = binds[action][1]
			joy.axis_value = binds[action][2]
			InputMap.action_add_event(action, joy)


## Lore phase 2: the string key of the canteen host's line `k`: the band's own host
## (floors.json `host`, keys NPC_<HOST>_...) when its name is in the table, else the canteen's.
func _hk(k: String) -> String:
	if sim != null and sim.floor_mode and sim.band.has("host"):
		var pre := "NPC_%s_" % str(sim.band["host"]).to_upper()
		if pack.string_keys.has(pre + "NAME"):
			return pre + k
	return "NPC_KANTINE_" + k



## Lore phase 4 (docs/plans/lore-q3.md §5, §6.3): the Hold Queue's number and its music, the
## pipers' stems in Azathoth's hall, and the finale's power-off: black and silent for 3 s, then
## "On?" (after 10 s the intercom asks the game's title); the use button turns it on again and the
## quarter's ending rolls with the credits.
var _power_state := 0
var _power_t := 0.0
var _touch_hold_t := 0.0
var _q3_ending := false
var _queue_room := -2


func _phase4_frame(dt: float) -> void:
	if sim == null or _hud == null:
		return
	var n := -1
	if sim.floor_mode and sim.floor != null and sim.band.get("queue_sign", false):
		n = sim.floor.rooms_to_boss(sim.room_id)
		if n == 0:
			n = -1      # (the hall itself has no sign: the boss bar is there)
	_hud.queue_n = n
	if _hud.queue_sign_tex == null and pack.meta.get("props", {}).has("queue_sign"):
		_hud.queue_sign_tex = pack.texture(str(pack.meta["props"]["queue_sign"]))
	if _hud.now_serving_tex == null and pack.meta.get("props", {}).has("now_serving") \
			and ResourceLoader.exists(pack.dir + str(pack.meta["props"]["now_serving"])):
		_hud.now_serving_tex = pack.texture(str(pack.meta["props"]["now_serving"]))
	if _music != null:
		# Louder as the number goes down: -12 dB far away, full at "you are next" and in the hall.
		var gain := 0.0
		if n >= 0 and sim.band.get("queue_music", false):
			gain = -12.0 * clampf((n - 1) / 6.0, 0.0, 1.0)
		_music.set_extra(gain)
		# The hall: a stem per piper still playing (lead, counter, bass go as they fall silent; the
		# drone stays); stems_off when the boss is freed or elsewhere.
		var pipers := -1
		var boss_up := false
		if sim.floor_mode and sim.floor != null and sim.floor.room(sim.room_id).kind == "boss" and sim.band.get("queue_music", false):
			pipers = 0
			for e in sim.enemies.count:
				if sim.enemies.alive[e] == 0:
					continue
				if sim.enemies.rank[e] == 2:
					boss_up = true
				elif float(pack.enemy_defs()[sim.enemies.type[e]].get("pool", 0.0)) > 0.0:
					pipers += 1
		if boss_up and _music.live and _power_state == 0:
			# 4 pipers: all four stems; 3: without the counter-melody; 2: lead and drone; 1 or 0:
			# the drone alone (awake, the loop thins to the drone).
			var mask: int = [8, 8, 9, 13, 15][clampi(pipers, 0, 4)]
			_music.stems_on(mask, dt)
		else:
			_music.stems_off()
	if _power_state > 0:
		_power_t += dt
		if _music != null:
			_music.set_silent(true)
		AudioServer.set_bus_mute(0, true)
		if _power_state == 1:
			_touch.take_action()       # (a tap in the dark does not skip "On?")
			# Azathoth round 3: first the god drains back into his vessel (DRAIN_TIME), then black.
			_objects.drain_t = _power_t if _power_t < ObjectLayer.DRAIN_TIME else -1.0
			if _power_t >= ObjectLayer.DRAIN_TIME + 3.0:
				_power_state = 2
				_power_t = 0.0
		elif _power_state == 2 and (Input.is_action_just_pressed("use") or Input.is_action_just_pressed("ui_accept") or _touch.take_action() \
				or (config.get("bot", false) and _power_t >= 11.5)):
			_power_state = 0
			AudioServer.set_bus_mute(0, false)
			if _music != null:
				_music.set_silent(false)
			_hud.ending(_q3_ending_lines(), tr("UI_FINAL_BILL") % _hud.money(sim.invoice))
			_q3_ending = true
	# (the drain shows before the dark: the overlay waits for it)
	_hud.power_state = 0 if _power_state == 1 and _power_t < ObjectLayer.DRAIN_TIME else _power_state
	_hud.power_t = _power_t


## Lore phase 4: the quarter 3 ending: its lines (END_Q3_0..), the credits (UI_CREDITS_ROLE_n and
## UI_CREDITS_TEXT_n, as on the title screen) and the line after them (END_Q3_AFTER).
func _q3_ending_lines() -> Array:
	var end_key := str(sim.band.get("ending", "END_Q3_"))
	var out := []
	var k := 0
	while pack.string_keys.has(end_key + str(k)):
		out.append(tr(end_key + str(k)))
		k += 1
	k = 0
	# (the credits live in the game's own UI table, game/i18n/ui.csv)
	while tr("UI_CREDITS_ROLE_%d" % k) != "UI_CREDITS_ROLE_%d" % k:
		out.append(tr("UI_CREDITS_ROLE_%d" % k) + ": " + tr("UI_CREDITS_TEXT_%d" % k))
		k += 1
	if pack.string_keys.has(end_key + "AFTER"):
		out.append(tr(end_key + "AFTER"))
	return out


# ---------------------------------------------------------------------------- style A
## Style A (docs/reference/style-a.md; `--look=a`): the look's figure sheets, which enemy type
## and which character has one, and the last pass that keeps the screen on the palette.
var _afig: StyleFigures = null
var _afig_ids: Array[String] = []
var _a_attacks: Array = []
var _ashots: StyleShots = null
## Per enemy id: the row it shows, how far through its walk it is, whether it is mirrored.
var _a_state := {}
var _a_prow := "d"
var _a_pleft := false
var _a_pwalk := 0.0
var _a_swing := 0
var _a_recover := 0
## The hero's facing (StyleFigures.face), and the ticks left of a throw made while walking.
var _a_pface: Array = StyleFigures.facing()
var _a_throw := 0
var _a_pgo := Vector2.ZERO
var _a_lit: ShaderMaterial = null
## [sprite, seconds left, seconds in all, figure id, row] of the colleagues just freed.
var _a_pclip := "idle"
var _a_pfk := 0
var _awear: StyleWear = null
var _a_white: ShaderMaterial = null
const A_WHITE := "shader_type canvas_item;
void fragment() {
	// (phase 3: COLOR is the texture times the modulate: a figure flickering in stays unseen)
	COLOR = vec4(1.0, 1.0, 1.0, COLOR.a);
}"
## Phase 3: a big figure's hit (a boss, a group, StyleFigures.big): only its outline turns white
## (every drawn pixel with an empty pixel beside it), the drawing stays as it is: a whole white boss
## or a white banner of three people strobed as a block (f4 gate 3, "the whole picket group strobes
## white"). The outline alone reads as a hit on a figure that size.
var _a_rim: ShaderMaterial = null
const A_RIM := "shader_type canvas_item;
void fragment() {
	vec4 c = COLOR;
	vec2 px = 1.0 / vec2(textureSize(TEXTURE, 0));
	float open = min(min(texture(TEXTURE, UV + vec2(px.x, 0.0)).a, texture(TEXTURE, UV - vec2(px.x, 0.0)).a),
		min(texture(TEXTURE, UV + vec2(0.0, px.y)).a, texture(TEXTURE, UV - vec2(0.0, px.y)).a));
	if (texture(TEXTURE, UV).a > 0.5 && open < 0.5) {
		c.rgb = vec3(1.0);
	}
	COLOR = c;
}"
var _a_freed: Array = []
var _a_freed_room: Object = null
const A_SWING_TICKS := 14
## Phase 3: a wall of enemy shots (side by side, one flight) starts drawn within this share of its
## thrower's hurtbox radius each side of it and spreads to its true places in A_WALL_GROW seconds
## (_a_release, _a_wall_pull: by pool index, layout units).
const A_WALL_FROM := 1.2
const A_WALL_GROW := 0.15
## World units a wall's shot is drawn at most across from its true place while it spreads.
const A_WALL_PULL_MAX := 40.0
## World units from its thrower within which a wall's outer shot is still known as its own.
const A_WALL_REACH := 420.0
var _a_wall_pull := {}
## Phase 3: the wall shots (by pool index) still drawn inside their thrower's drawing: under the figures.
var _a_wall_under := {}
## Phase 3 (code review 4, L1): the wall shots born near the hero, over the figures from the start.
var _a_shot_over := {}
## Floor 5's gate round 2: enemy shots drawn behind a boss's or a big figure's body, inside its drawing.
var _a_behind := {}
## Phase 3: per young shot's key (_a_release) the id of the colleague that threw it.
var _a_rel_who := {}
## Floor 6's gate round 2: the keys of the young shots of a small ring (A_RING_MIN to seven shots
## round the body, a slam's ring of six), dealt out to the edge of their thrower's drawing.
var _a_rel_ring := {}
## The fewest shots, spread over 250 degrees and more, that leave the body as a ring (not a fan).
const A_RING_MIN := 5
## Buffer pixels a small ring's shot is dealt out at most, to the edge of its thrower's drawing.
const A_RING_LEAD_MAX := 24.0
## Buffer pixels across from a ring shot's line within which the hero is in its way (his half width
## and the shot's, with air): only such a shot's lead is fitted short of him.
const A_RING_HERO_SIDE := 22.0
## Floor 7's gate round 2: buffer pixels a fitted fan shot is spread across at most (_a_release).
const A_FAN_SPREAD_MAX := 16.0
## Buffer pixels two dealt pictures of a fitted fan keep apart across their flight, or along it (a
## coin shot is about 20 long and 7 wide).
const A_FAN_LAT := 11.0
const A_FAN_LONG := 22.0
## Floor 7's gate round 2: buffer pixels a tall figure's drawing is lowered at most to keep its top
## under the top bar at the back wall (_a_enemy; ObjectLayer.A_TOP).
const A_FIG_TOP_PUSH := 10.0
## Per enemy slot, layout units from its middle up to the top of its drawing as drawn this frame.
var _a_head_up := {}


## Phase 3: whether world point `p` lies inside the drawing of enemy slot `k` (figure `fid`): its
## cell's width round its feet and its height above them, world units.
func _a_inside(k: int, p: Vector2, fid: String) -> bool:
	var m: Dictionary = _afig.meta(fid)
	var half := float((m.get("cell", [48, 56]) as Array)[0]) * 0.5 * 1.5
	var tall := float(m.get("height", 50)) * 1.5 + float(m.get("above", 0)) * 1.5
	# (the drawing's feet: the sprite stands FEET layout units under the Core's position, code review 2 L1)
	var feet: Vector2 = sim.enemies.pos[k] + Vector2(0, FEET / GameView.SCALE)
	return absf(p.x - feet.x) <= half and p.y <= feet.y + 6.0 and p.y >= feet.y - tall


## Floor 6's gate round 2: buffer pixels from world point `at` along `dir` to the edge of the drawing
## of enemy slot `k` (figure `fid`; its body, the cell's middle three fifths across, its height
## above the feet), A_RING_LEAD_MAX at most; 0 when `at` is outside it.
func _a_ring_lead(k: int, fid: String, at: Vector2, dir: Vector2) -> float:
	var m: Dictionary = _afig.meta(fid)
	var half := float((m.get("cell", [48, 56]) as Array)[0]) * 0.5 * 1.5 * 0.6
	var tall := float(m.get("height", 50)) * 1.5
	var feet: Vector2 = sim.enemies.pos[k] + Vector2(0, FEET / GameView.SCALE)
	var x0 := feet.x - half
	var x1 := feet.x + half
	var y0 := feet.y - tall
	var y1 := feet.y + 6.0
	if at.x < x0 or at.x > x1 or at.y < y0 or at.y > y1:
		return 0.0
	var t := INF
	if absf(dir.x) > 0.001:
		t = minf(t, ((x1 - at.x) if dir.x > 0.0 else (at.x - x0)) / absf(dir.x))
	if absf(dir.y) > 0.001:
		t = minf(t, ((y1 - at.y) if dir.y > 0.0 else (at.y - y0)) / absf(dir.y))
	if t == INF:
		return 0.0
	return minf(t * GameView.SCALE * GameView.A_K + 2.0, A_RING_LEAD_MAX)


## Ticks a boss's extra move shows its `recover` drawing after the blow.
const A_MOVE_BACK := 6
## World units a tick from which a blow carries its figure (a pounce, a dash): it faces that way.
const A_FLY_STEP := 1.0
## World units round the hero inside which a just-fired enemy shot is never drawn under the figures.
const A_SHOT_NEAR := 60.0
## Ticks of a throw made while walking (`clips.throw`): the arm back, out, and its return.
const A_THROW_TICKS := 9
## Phase 1d: per enemy shot (its fire point and tick) the hand offset and the lead decided when it
## was fired (_a_release), and the shifts of the last frame (the HUD keeps clear of the drawn shot).
var _a_rel_cache := {}
## Floor 7's gate round 2: a dealt fan's shot's spread across its flight (key as _a_rel_cache, layout units).
var _a_rel_side := {}
## Code review f5-2 M2: a dealt fan's shot's place in its volley (key as _a_rel_cache), stable for its life.
var _a_rel_slot := {}
var _a_rel_last := {}
var _a_rel_tick := 0
## Ticks between two turns of a hero that looks where it walks (where it aims, it turns at once).
const A_WALK_TURN := 6


func _a_setup() -> void:
	_afig = StyleFigures.open(pack)
	# What the hero wears, on the figure's anchors (stylea/wear.json).
	_awear = StyleWear.open(pack)
	# The hitbox's mark: under the HUD, only while an enemy shot is a threat (hitbox_view.gd ARing).
	_hitbox.a_under(_hud, _awear)
	_hud.shot_shift = func() -> Dictionary: return _a_rel_last
	_hud.ring_rects = func() -> Array[Rect2]: return _fx.a_ring_rects() if _fx != null else ([] as Array[Rect2])
	# (fan levels of every attack this theme has, worked out now and not in the frame of a throw)
	StyleShots.warm(pack)
	# (phase 1d: the down card keeps clear of the colleagues just freed too: their feet, screen)
	_hud.freed_feet = func() -> Array:
		var out := []
		for f in _a_freed:
			if is_instance_valid(f[0]) and (f[0] as Sprite2D).visible:
				out.append((f[0] as Sprite2D).position)
		return out
	_a_white = ShaderMaterial.new()
	_a_white.shader = Shader.new()
	_a_white.shader.code = A_WHITE
	_a_rim = ShaderMaterial.new()
	_a_rim.shader = Shader.new()
	_a_rim.shader.code = A_RIM
	_a_lit = ShaderMaterial.new()
	_a_lit.shader = Shader.new()
	_a_lit.shader.code = StyleFigures.LIT
	_afig_ids.clear()
	if _afig != null:
		for def in pack.enemy_defs():
			var fid := StyleFigures.id_of(str(def.get("id", "")))
			_afig_ids.append(fid if _afig.has(fid) else "")
	# The attack ids per enemy type, in the order the Core numbers them (enemies.json names them).
	_a_attacks.clear()
	var raw = JSON.parse_string(FileAccess.get_file_as_string(pack.dir + str(pack.meta.get("enemies", "enemies.json"))))
	var by_id := {}
	if raw is Dictionary:
		for e in raw.get("enemies", []):
			by_id[str(e.get("id", ""))] = e.get("attacks", [])
	for def in pack.enemy_defs():
		_a_attacks.append(by_id.get(str(def.get("id", "")), []))
	# The room's light in style A: what glows gives light (over the room, under the figures).
	# (the room's base, then the light, then what stands in the room: the doors, the inner walls
	# and the wall furniture on a layer of their own, game/stylea/room_over.gd)
	var glow := StyleGlow.make(pack, self)
	if glow != null:
		add_child(glow)
		move_child(glow, _room_view.get_index() + 1)
		var over := StyleRoomOver.new()
		over.name = "StyleRoomOver"
		over.view = _room_view
		_room_view.over = over
		add_child(over)
		move_child(over, glow.get_index() + 1)
	# The shots' own directions and their trails: the player's where the game's are (under the
	# figures), the enemy's over the game's enemy shots.
	_ashots = StyleShots.open(pack)
	if _ashots != null:
		add_child(_ashots.player_root)
		move_child(_ashots.player_root, _shots.get_index() + 1)
		add_child(_ashots.enemy_root)
		if not _eshot_layers.is_empty():
			move_child(_ashots.enemy_root, _eshot_layers[-1].get_index() + 1)
		var rels := []
		# (code review f5, L3: read once, not per layer)
		var specs := _enemy_shot_specs()
		for layer in _eshot_layers:
			var rel := ""
			for spec in specs.values():
				var key := "%s|%s|%d|%s" % [spec["sprite"], str(spec.get("orient", "fixed")) != "fixed", 0, Color.WHITE.to_html()]
				if _atlas_cache.get(key) == layer.atlas:
					rel = spec["sprite"]
					break
			rels.append(rel)
		_ashots.set_enemy_looks(rels)
		# Phase 1d (the gate: "the hitbox mark is drawn under enemy shots"): the mark is over every
		# enemy shot, the game's layers and style A's own, whatever was added after it.
		var ring := get_node_or_null("HitboxRing")
		if ring != null:
			var top := _ashots.enemy_root.get_index()
			for layer in _eshot_layers:
				top = maxi(top, layer.get_index())
			if ring.get_index() < top:
				move_child(ring, top)
	StyleFx.open(pack)
	# What lies on the floor (rings, a burst's light): over the room, under shots and figures.
	var fl := StyleFx.FloorLayer.new()
	fl.name = "StyleFloorFx"
	fl.view = _fx
	fl.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	StyleFx.floor = fl
	add_child(fl)
	move_child(fl, _shots.get_index())
	# (`--no-pass`, or `?pass=0` in a preview build: without the palette pass, to measure its cost;
	# `?pass=copy` without its look-up, `?pass=screen` the way it was before phase 1c)
	var pp := PalettePass.make(pack, _web_param("pass")) if not config.get("no_pass", false) and _web_param("pass") != "0" else null
	if pp != null:
		add_child(pp)
	# Phase 3 (Mark, 30 Dec 2026: "de room 15% kleiner"): the world shown GameView.A_ZOOM times as
	# large as the HUD, on its own buffer, laid under the HUD by the palette pass (world_zoom.gd).
	# Only with the pass on a screen; `--no-zoom` / `?zoom=0` to compare.
	if pp != null and pp.on_target() and GameView.A_ZOOM > 1.0 and not config.get("no_zoom", false) and _web_param("zoom") != "0":
		_zoom = StyleZoom.new()
		_zoom.name = "StyleZoom"
		_zoom.host = self
		_zoom.is_hud_root = _zoom_hud_root
		add_child(_zoom)
		# (a screenshot is 1920 x 1080 and a recording 1280 x 720 whatever the window: the world's
		# pixels as a screen of that size shows them; a figure's reel is cut from the world's own
		# buffer, _record)
		pp.comp_scale = 3 if config.has("screenshot") else (2 if config.has("record") else 0)
		pp.set_world(_zoom.texture())


## Phase 3: style A's world zoom (world_zoom.gd), null when the world is not zoomed.
var _zoom: StyleZoom = null


## Phase 3: whether a child of this node draws on the HUD's side of the zoomed screen (the HUD, the
## touch controls, the menus, a panel of its own layer); the rest is the world.
func _zoom_hud_root(n: Node) -> bool:
	return n != null and (n == _hud or n == _touch or n == _pause or n == _front or n == _dev or n is CanvasLayer or n is Control)


## The figure id of the character played, "" when the look has no sheet for it (or none at all,
## or the character is transformed: the Senior forms keep the game's own strips for now).
func _a_hero_id() -> String:
	if _afig == null or sim == null or sim.senior_tier > 0:
		return ""
	var fid := StyleFigures.id_of(str(current_character().get("id", "")))
	return fid if _afig.has(fid) else ""


## Phase 3 (f4 gate: the Notification stood behind the mood board, all 25 pixels of it hidden; an
## enemy the player cannot see is a readability bug, rule 8): a colleague that stands behind a solid
## piece of furniture with at least A_GHOST_HIDDEN of its body behind it shows its outline over the
## piece: a pixel of the enemy pink on its edge and a pixel of ink outside it, only where the
## piece's own pixels are (the rest of the figure is seen anyway). One sprite per enemy slot, on
## the furniture layer's node (over the y-sorted figures), the figure's own frame.
const A_GHOST_HIDDEN := 0.5
const A_GHOST_RIM := Color("#C22670")
const A_GHOST := "shader_type canvas_item;
uniform sampler2D piece : filter_nearest;
uniform vec2 piece_at;
uniform vec2 piece_size;
uniform vec4 rim : source_color;
uniform vec4 ink : source_color;
uniform vec2 hero_at;
uniform vec2 hero_size;
varying vec2 world;
void vertex() {
	// (the sprite's own space: the piece and the hero are given in it, so the camera and the shake,
	// which move the whole layer, change nothing)
	world = VERTEX;
}
void fragment() {
	vec2 q = (world - piece_at) / piece_size;
	if (q.x < 0.0 || q.y < 0.0 || q.x >= 1.0 || q.y >= 1.0 || texture(piece, q).a < 0.5) {
		discard;
	}
	// (never over the hero's drawing, rule 8)
	vec2 h = world - hero_at;
	if (h.x >= 0.0 && h.y >= 0.0 && h.x < hero_size.x && h.y < hero_size.y) {
		discard;
	}
	vec2 px = 1.0 / vec2(textureSize(TEXTURE, 0));
	float a = texture(TEXTURE, UV).a;
	float l = texture(TEXTURE, UV - vec2(px.x, 0.0)).a;
	float r = texture(TEXTURE, UV + vec2(px.x, 0.0)).a;
	float u = texture(TEXTURE, UV - vec2(0.0, px.y)).a;
	float d = texture(TEXTURE, UV + vec2(0.0, px.y)).a;
	if (a > 0.5 && min(min(l, r), min(u, d)) < 0.5) {
		COLOR = rim;
	} else if (a < 0.5 && max(max(l, r), max(u, d)) > 0.5) {
		COLOR = ink;
	} else {
		discard;
	}
}"
var _a_ghosts: Array[Sprite2D] = []
var _a_solid_now: Array = []
var _a_ghost_shader: Shader = null


## Phase 3: the outline of enemy slot `k` (its sprite `s`, figure `fid`) over the furniture that
## hides it, or none.
func _a_ghost(k: int, s: Sprite2D, fid: String) -> void:
	if _props == null or not s.visible or s.modulate.a < 0.5 or not s.region_enabled:
		return
	var h := _afig.height(fid)
	var w := h * 0.6
	var body := Rect2(s.position.x - w / 2.0, s.position.y - h, w, h)
	var piece: Sprite2D = _props.a_cover(body, s.position.y, A_GHOST_HIDDEN, _a_solid_now)
	if piece == null:
		return
	while _a_ghosts.size() <= k:
		_a_ghosts.append(null)
	var g := _a_ghosts[k]
	if g == null:
		if _a_ghost_shader == null:
			_a_ghost_shader = Shader.new()
			_a_ghost_shader.code = A_GHOST
		g = Sprite2D.new()
		g.centered = false
		g.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		var m := ShaderMaterial.new()
		m.shader = _a_ghost_shader
		m.set_shader_parameter("rim", A_GHOST_RIM)
		m.set_shader_parameter("ink", Color("#14121C"))
		g.material = m
		_props.add_child(g)
		_a_ghosts[k] = g
	g.texture = s.texture
	g.region_enabled = true
	g.region_rect = s.region_rect
	g.offset = s.offset
	g.flip_h = s.flip_h
	g.position = s.position
	var gm := g.material as ShaderMaterial
	gm.set_shader_parameter("piece", piece.texture)
	# (in the ghost's own space: the piece, the hero and the ghost share one parent space, main's)
	gm.set_shader_parameter("piece_at", piece.position + piece.offset - g.position)
	gm.set_shader_parameter("piece_size", piece.texture.get_size())
	var hr := Rect2()
	if _player != null and _player.visible and _player.texture != null:
		var hs := _player.region_rect.size if _player.region_enabled else Vector2(_player.texture.get_width() / float(_player.hframes), _player.texture.get_height() / float(_player.vframes))
		hr = Rect2(_player.position + _player.offset - g.position, hs)
	gm.set_shader_parameter("hero_at", hr.position)
	gm.set_shader_parameter("hero_size", hr.size)
	g.visible = true


## Phase 3: a summoned colleague `age` ticks into its arrival rises out of the floor: the drawing of
## sprite `s` (already shown) is cut at the foot line and moved down by what is still under the
## floor, in whole buffer pixels (code review 2, H1: the crop was in layout units, the shift in
## pixels, so the cut lay above the floor and a small figure was gone for six ticks). True while
## nothing of it shows yet (the caller hides it and its glow).
func _a_rise(s: Sprite2D, fid: String, age: int) -> bool:
	var rise_px := float(_afig.meta(fid).get("height", 50)) + 4.0
	var down_px := int(ceil(rise_px * (1.0 - float(age + 1) / float(A_ARRIVE))))
	if down_px <= 0:
		return false
	var down_l := float(down_px) / GameView.A_K
	# (offset.y is minus the foot's height in the cell, layout units, for a move's cell too)
	var keep_l := -s.offset.y - down_l
	if keep_l >= 1.0 / GameView.A_K - 0.001:
		s.region_rect = Rect2(s.region_rect.position, Vector2(s.region_rect.size.x, keep_l))
		s.offset.y += down_l
		return false
	s.modulate.a = 0.0
	return true


## Phase 2: ticks a summoned colleague takes to arrive (phase 3: to rise out of the floor).
const A_ARRIVE := 24
## Phase 2: the least ticks between two white hit frames of one figure.
const A_FLASH_GAP := 15
## Phase 3: a bounce's hop (move kind "bounce"): buffer pixels at the top of a leg (figures.json
## moves.<attack>.`lift` may say otherwise), ticks a leg lasts when the move has no strike_cycle
## (with one, a leg is one round of its strike drawings), and the shadow's width at the top.
const A_BOUNCE_LIFT := 6
const A_BOUNCE_LEG := 24
const A_BOUNCE_SHRINK := 0.85
func _a_bounce_height(fid: String, mv: String) -> int:
	return int(_afig.move_meta(fid, mv).get("lift", A_BOUNCE_LIFT)) if not mv.is_empty() else A_BOUNCE_LIFT


func _a_bounce_leg(fid: String, mv: String) -> int:
	if mv.is_empty():
		return A_BOUNCE_LEG
	var cyc := StyleFigures.cycle_ticks(_afig.move_meta(fid, mv).get("strike_cycle", 0))
	return cyc * _afig.move_count(fid, mv, "strike") if cyc > 0 else A_BOUNCE_LEG


## Phase 3: the windup hop's lift per quarter step (buffer pixels).
const A_HOP: Array[int] = [0, 1, 2, 1]
## Phase 3: per figure id the tick its windup really began (a chained one skips its way in).
var _a_wind_t0 := {}
## Phase 3: ticks after its last blow in which a big figure does not turn (between two blows).
const A_BIG_FACE_HOLD := 8
## Phase 3: ticks after its last blow in which a big figure shows no hit recoil (its outline flashes).
const A_BIG_CALM := 24
## Phase 3: ticks a big figure holds a move's last drawing through a gap in the move.
const A_GAP_HOLD := 4
var _a_gap := {}
## Phase 3: the same for a big figure (a boss, a group): its outline flash, at most twice a second.
const A_FLASH_GAP_BIG := 30
## Phase 2: the least ticks between two hit recoils of one figure (the white frame comes with every hit).
const A_RECOIL_GAP := 30
## Phase 2: world units a frame a figure's smoothed way must cover for it to walk (not run on the spot).
const A_WALK_MIN := 0.3


## One possessed colleague from its figure sheet: it looks where it walks, or at the player when
## it stands, winds up or strikes; the clip follows the Core's phase (EnemyPhase).
func _a_enemy(k: int, _t: int, fid: String, stepped := true) -> void:
	var en := sim.enemies
	var s := _enemy_sprites[k]
	var id: int = en.id[k]
	if _a_state.size() > 512:
		_a_state.clear()
		_a_wind_t0.clear()
	if not _a_state.has(id):
		_a_state[id] = ["d", 0.0, false, "idle", 0, -1, -1, -1000, -1, StyleFigures.facing(), false, "", Vector2.ZERO, false, -1, "", -1000, -1, true, Vector2.ZERO, -1000, -1, true]
	var st: Array = _a_state[id]
	# (phase 3: what it showed in the last frame, for a gap in a move, _a_gap)
	var prev_clip := str(st[3])
	var prev_fk := int(st[4])
	var prev_mv := str(st[11])
	# The world holds (a hit-stop, a pause): the figure holds its frame, it does not fall to idle.
	# (phase 2: the floor's corruption stage and a boss's late phase may give it another skin)
	var skin := _afig.skin_for(fid, maxi(_stage, 0), en.hp[k] / maxf(en.max_hp[k], 0.001))
	# (a hold keeps the skin it showed: a hit that starts a hit-stop may take a boss under its
	# phase's share, and the hold must not redraw it; st[15], the last skin shown)
	if not stepped and s.region_enabled and s.texture == _afig.texture(fid, str(st[15])):
		skin = str(st[15])
		# (a pounce's push-off or stretch holds as it was drawn, st[14])
		if int(st[14]) >= 0:
			_afig.show(s, fid, st[0], "launch", int(st[14]), st[2], skin)
		else:
			_afig.show(s, fid, st[0], st[3], st[4], st[2], skin)
		# (phase 3, code review 2 M1: a colleague still rising stays cut at the floor through a
		# hit-stop or a pause, and its glow with it)
		var age_h: int = sim.tick - en.born_tick[k]
		if en.summoned[k] != 0 and age_h >= 0 and age_h < A_ARRIVE:
			s.modulate = Color.WHITE
			var gone := _a_rise(s, fid, age_h)
			var gh := _glow_sprites[k]
			if gh.visible or gone:
				gh.visible = gh.visible and not gone
				gh.region_rect = s.region_rect
				gh.offset = s.offset
		return
	var step: Vector2 = en.pos[k] - _enemy_last[k]
	# (phase 2, the gate: a colleague pinned against a cart or a wall jitters a pixel to and fro and
	# ran its walk on the spot; it walks only while its way over the last frames, st[19], goes
	# somewhere)
	var sane := step.length_squared() < 10000.0
	st[19] = (st[19] as Vector2).lerp(step if sane else Vector2.ZERO, 0.25)
	var moved := step.length_squared() > 0.04 and sane and (st[19] as Vector2).length_squared() > A_WALK_MIN * A_WALK_MIN
	_enemy_last[k] = en.pos[k]
	_enemy_last_anim[k] = Vector2.ZERO
	# (the way to the hero in buffer pixels: the dead zone of a turn is in those)
	var look_dir: Vector2 = (GameView.to_screen(sim.player_pos) - GameView.to_screen(en.pos[k])) * GameView.A_K
	var look_dead := StyleFigures.TURN_DEAD
	var clip := "idle"
	# (the idle plays every drawing its clip has over 1.2 s: two for a colleague's breath, more for a
	# thing that pulses, the Fungus; it showed only the first two, so the Fungus stood still, f4 gate 3)
	var n_idle: int = maxi(_afig.frames(fid, st[0], "idle").size(), 1)
	var fk := ((sim.tick + id * 7) / maxi(72 / n_idle, 6)) % n_idle
	var launch_k := -1
	# The plant before a dart is a tell too (EnemyAnim.pick): the windup, facing where it will go.
	var plants: bool = en.mp_s[k] == 2 and en.move_pat[k] == EnemyPool.MP_DART
	var ph: int = EnemyPhase.WINDUP if plants else EnemyPhase.of(sim, k, moved)
	match ph:
		EnemyPhase.WINDUP, EnemyPhase.ROAR:
			clip = "wind"
			fk = 0
		EnemyPhase.STRIKE:
			clip = "strike"
			fk = -1
		EnemyPhase.RECOVER:
			clip = "strike"
			fk = -2
		_:
			if moved:
				clip = "walk"
				# (the way it has been going for a few ticks: a shuffle on the spot turns nobody)
				st[12] = (st[12] as Vector2).lerp(step, 0.3)
				look_dir = st[12] if (st[12] as Vector2).length_squared() > step.length_squared() * 0.25 else Vector2.ZERO
				look_dead = 0.0
				st[1] += step.length() * GameView.SCALE / _afig.stride(fid)
				fk = int(st[1])
	# (a figure that stops forgets the way it walked: setting off at a right angle it does not
	# turn the old way first)
	if clip != "walk":
		st[12] = Vector2.ZERO
	# A strike may be two to four drawings (figures.json `strike`): the contact, a second contact
	# that alternates with it while the blow lasts, the way out of it, the recovery. After the
	# recovery a `recover` drawing, when the sheet has one, shows for three ticks before the idle.
	# (phase 3: kept for a move's own strike cycle below)
	var since_strike := 0
	var strike_back := false
	if clip == "strike":
		if st[3] != "strike" or int(st[6]) < 0:
			st[6] = sim.tick
		var sn: int = _afig.frames(fid, st[0], "strike").size()
		var recovering := fk == -2
		if recovering and int(st[8]) < 0:
			st[8] = sim.tick
		elif not recovering:
			st[8] = -1
		var fmeta := _afig.meta(fid)
		var since_s: int = sim.tick - int(st[8] if recovering else st[6])
		fk = StyleFigures.strike_frame(sn, recovering, since_s, bool(fmeta.get("strike_loop", true)))
		since_strike = since_s
		strike_back = recovering
		# (phase 3: figures.json `strike_cycle`, ticks a drawing: every strike drawing in turn while
		# the blow lasts, a walk of a kind, the Picket Line's march; the last one in the recovery)
		var cyc := StyleFigures.cycle_ticks(fmeta.get("strike_cycle", 0))
		if cyc > 0:
			fk = sn - 1 if recovering else (since_s / cyc) % maxi(sn, 1)
		st[7] = sim.tick
		# (a long leap, figures.json `launch`: push-off, stretch, then the two reach drawings, four
		# ticks each, over and over while the leap lasts: a pounce that carries the figure across
		# the room for seconds is a run of leaps, not one held pose; shown in place of the strike,
		# the facing logic still sees "strike")
		if not recovering and (fmeta["clips"] as Dictionary).has("launch"):
			var leap := (since_s / 4) % 4
			if leap < 2:
				launch_k = leap
			else:
				fk = leap - 2
	else:
		st[6] = -1
		st[8] = -1
		# (after a boss's extra move its own `recover` drawing, twice as long: the way back)
		var mrec: bool = not str(st[11]).is_empty() and _afig.move_has(fid, str(st[11]), "recover")
		if (clip == "idle" or clip == "walk") and sim.tick - int(st[7]) < (A_MOVE_BACK if mrec else 3) and (mrec or _afig.meta(fid)["clips"].has("recover")):
			clip = "recover"
			fk = 0
		elif clip != "wind":
			st[11] = ""
	# A windup may be more than one drawing (figures.json `wind`): the first is the way into the
	# pose (three ticks), the others alternate while it is held, so a held windup still lives.
	if clip == "wind":
		if st[3] != "wind" or int(st[5]) < 0:
			st[5] = sim.tick
			# (phase 3, f4 gate 3: "a hit during the move shows his standing drawing for a frame": it
			# was not the hit but the second dash's windup, chained straight from the first dash's blow,
			# starting again on the way into the pose, which is drawn from the standing one. A windup
			# that follows a blow at once holds the pose: it skips the way in)
			_a_wind_t0[id] = sim.tick
			# (code review 4 L2: only where the windup has a way in, three drawings and more)
			if st[3] == "strike" and _afig.frames(fid, st[0], "wind").size() >= 3:
				st[5] = sim.tick - 3
		fk = StyleFigures.wind_frame(_afig.frames(fid, st[0], "wind").size(), sim.tick - int(st[5]))
	else:
		st[5] = -1
	# A hit shows longer on a boss (its recoil was over in two frames), and its second drawing,
	# when the sheet has one, is the way back up.
	var hit_ticks := StyleFigures.HIT_TICKS + (6 if en.rank[k] >= 1 else 0)
	var since: int = sim.tick - en.hurt_tick[k]
	var hurt: bool = en.hurt_tick[k] >= 0 and since >= 0 and since < hit_ticks
	# (a hit in a summoned colleague's arrival gives no recoil, now or later: it came in on its
	# recoil drawing, f3 gate 3; the white frame and the step back stay)
	var arrive_age: int = sim.tick - en.born_tick[k]
	var in_arrival: bool = en.summoned[k] != 0 and arrive_age >= 0 and arrive_age < A_ARRIVE
	if hurt and in_arrival and int(st[21]) != int(en.hurt_tick[k]):
		st[21] = int(en.hurt_tick[k])
		st[22] = false
	# (phase 2, the gate: under steady fire every hit swapped in the recoil and a figure twitched at
	# 4 Hz and never finished a step; the recoil plays for a hit at least A_RECOIL_GAP ticks after the
	# last recoil began (st[20]), decided once per hit (st[21], st[22]); the white frame stays)
	if hurt and int(st[21]) != int(en.hurt_tick[k]):
		st[21] = int(en.hurt_tick[k])
		st[22] = int(en.hurt_tick[k]) - int(st[20]) >= A_RECOIL_GAP
		if st[22]:
			st[20] = int(en.hurt_tick[k])
	# (phase 3, f4 gate 1: "hit mid-move, the boss snaps to his standing drawing for a frame": a big
	# figure, whose hit is its white outline, keeps the move's drawing; no recoil in a move, while
	# dazed after one, or within A_BIG_CALM ticks of its last blow)
	var big := en.rank[k] >= 2 or _afig.big(fid)
	var mid_move := big and (en.stun[k] > 0.0 or sim.tick - int(st[7]) < A_BIG_CALM or prev_clip in ["wind", "strike", "recover"])
	if hurt and bool(st[22]) and (clip == "idle" or clip == "walk") and not mid_move:
		clip = "hit"
		fk = StyleFigures.hit_frame(_afig.frames(fid, st[0], "hit").size(), since, hit_ticks)
	if plants and en.mp_v[k].length_squared() > 0.01:
		look_dir = en.mp_v[k]
		look_dead = 0.0
	# Where it faces (StyleFigures.face). Until round 2 of phase 1c the row and the mirror were
	# taken anew every tick from the way to the hero, with a hysteresis in the angle only: a hero
	# standing on a boss (a fraction of a pixel to either side, from tick to tick) turned it
	# between its front and its back and mirrored it on every frame, in the middle of a windup.
	# Now: from a windup's first tick until the blow's recovery is over the facing is locked;
	# outside it a figure turns only for a hero clearly on the other side (TURN_DEAD), and at
	# most once in TURN_TICKS.
	# (each blow locks anew: a boss that chains its blows faces the hero at each windup's start.
	# A blow that carries the figure across the room, a pounce or a dash, turns it once more, the
	# way it flies, on the first tick it is under way.)
	var facing: Array = st[9]
	if clip == "wind" or clip == "strike" or clip == "recover":
		var begins: bool = not st[10] or (clip == "wind" and st[3] != "wind") or (clip == "strike" and st[3] != "strike" and st[3] != "wind")
		# (phase 3, f4 gate 1: only a blow that carries the figure, a dash or a bounce, turns it the
		# way it flies: Purpose drifting back while he threw his fan down showed his back)
		var flies: bool = clip == "strike" and not st[13] and moved and step.length_squared() >= A_FLY_STEP * A_FLY_STEP and EnemyPhase.move_kind(sim, k) in ["dash", "bounce"]
		if begins:
			st[13] = false
		# (a dart's plant learns where it will go a tick or two into the plant: the first ticks
		# of a windup may still set the facing right, one frame at twenty a second)
		# (code review 4 L2: from the windup's real first tick, not the skipped way in)
		var early: bool = clip == "wind" and int(st[5]) >= 0 and sim.tick - int(_a_wind_t0.get(id, st[5])) < 3
		if begins or flies or early:
			StyleFigures.settle(facing)
			# (a flight on a diagonal shows its side: the pounce and the dash read best there)
			if flies and StyleFigures.view(step, "s") == "s":
				facing[0] = "s"
			StyleFigures.face(facing, step if flies else look_dir, sim.tick, 0.0 if flies else look_dead, 0)
			StyleFigures.settle(facing)
			st[10] = true
			if flies:
				st[13] = true
	else:
		st[10] = false
		# (phase 3, f4 gate 2: "between two blows Purpose walks sideways for a tick or three, then the
		# next windup turns him back: a one-frame pivot": a big figure keeps the last blow's facing
		# for A_BIG_FACE_HOLD ticks after it; a windup that starts in that time faces anew)
		if not (big and sim.tick - int(st[7]) < A_BIG_FACE_HOLD):
			StyleFigures.face(facing, look_dir, sim.tick, look_dead, StyleFigures.TURN_TICKS)
	st[0] = facing[0]
	# (phase 2: a figure that carries something in one hand is not mirrored seen from the front or
	# from behind, figures.json `mirror_du` false: a mirrored front drawing put the prop in the
	# other hand whenever the hero crossed its middle; from the side it still faces its way)
	st[2] = facing[1] if facing[0] == "s" or _afig.mirrors_du(fid) else false
	st[3] = clip
	st[4] = fk
	# A boss's extra move has its own windup and blow (figures.json `moves`, by the attack's id).
	var mv := ""
	# (not in a phase roar or a dart's plant: the Core's last attack says nothing about those)
	if ph != EnemyPhase.ROAR and not plants and (clip == "wind" or clip == "strike") and _t < _a_attacks.size() and int(en.mv_attack[k]) < (_a_attacks[_t] as Array).size():
		mv = str(_a_attacks[_t][int(en.mv_attack[k])])
		if not _afig.has_move(fid, mv):
			mv = ""
		st[11] = mv
	elif clip == "recover":
		mv = str(st[11])
	# (phase 3: a move's own `strike_cycle`, figures.json moves.<attack>: all of its strike drawings
	# in turn while the blow lasts, not the main sheet's two-drawing alternation)
	if not mv.is_empty() and clip == "strike":
		var mcyc := StyleFigures.cycle_ticks(_afig.move_meta(fid, mv).get("strike_cycle", 0))
		if mcyc > 0:
			var mn := _afig.move_count(fid, mv, "strike")
			fk = mn - 1 if strike_back else (since_strike / mcyc) % maxi(mn, 1)
			st[4] = fk
	# (phase 3, f4 gate 1: a big figure that drops out of a move for a tick or two, between two dashes
	# or a windup and its blow, holds the move's last drawing, A_GAP_HOLD ticks at most, rather than
	# showing its standing drawing for one frame)
	# (code review 2 L3: after a blow; a windup cut off by a stun or a phase change ends there, except
	# when a hit cut it: f4 gate 2, "the hit cue showed his standing drawing for a frame in the middle
	# of a held move": the cue keeps the drawing shown)
	# (code review 3 L1: and not a windup the Core broke off with a stun)
	var held_on := (prev_clip == "strike" or prev_clip == "wind" and hurt) and en.stun[k] <= 0.0
	# (a windup of the main sheet's own, a move without a sheet, holds too: prev_mv "")
	if big and (clip == "idle" or clip == "walk") and held_on and (prev_mv.is_empty() and prev_clip == "wind" or _afig.has_move(fid, prev_mv)) \
			and int(_a_gap.get(id, 0)) < A_GAP_HOLD:
		_a_gap[id] = int(_a_gap.get(id, 0)) + 1
		clip = prev_clip
		fk = prev_fk
		mv = prev_mv
		st[3] = clip
		st[4] = fk
		st[11] = mv
	else:
		_a_gap.erase(id)
	if _a_gap.size() > 256:
		_a_gap.clear()
	st[14] = launch_k if mv.is_empty() else -1
	st[15] = skin
	if mv.is_empty() and launch_k >= 0:
		_afig.show(s, fid, st[0], "launch", launch_k, st[2], skin)
	elif mv.is_empty():
		_afig.show(s, fid, st[0], clip, fk, st[2], skin)
	else:
		_afig.show_move(s, fid, mv, st[0], clip, fk, st[2], skin)
	# A hit is one white frame (the figure's shape in white), not a tint.
	# (phase 2, the gate: under sustained fire the white frame strobed 3-4 times a second over a
	# boss; a new white frame waits A_FLASH_GAP ticks after the last one began, st[16]; the
	# step back of a hit stays)
	# (phase 3, f4 gate 2: "the Fungus shows no outline flash on direct hits": an outline flash, a
	# big or a small figure's, shows three ticks, one more than the white figure: it is gentler, and
	# two ticks fell between the frames of a 20-a-second look)
	var rimmed := big or _afig.small(fid)
	var flash: bool = hurt and since < StyleFigures.FLASH_TICKS + (1 if rimmed else 0)
	# (decided once per hit, st[17] the hit's tick it was decided for, st[18] the answer)
	# (phase 3, f4 gate 3: a boss or a group flashes its outline only, and at most twice a second:
	# a whole white boss, or a banner of three people, strobed as a block under steady fire)
	if flash and int(st[17]) != int(en.hurt_tick[k]):
		st[17] = int(en.hurt_tick[k])
		st[18] = int(en.hurt_tick[k]) - int(st[16]) >= (A_FLASH_GAP_BIG if big else A_FLASH_GAP)
		if st[18]:
			st[16] = int(en.hurt_tick[k])
	# (phase 3, f4 gate 2: a small thing keeps its drawing too, its outline flashes)
	s.material = (_a_rim if rimmed else _a_white) if flash and bool(st[18]) else null
	s.z_index = 0
	s.position = GameView.to_screen(en.pos[k]) + Vector2(0, FEET)
	# A hit: a white frame, and a step back from the player in whole pixels (less for a boss).
	if hurt and since < 4 and en.rank[k] < 1:
		s.position.x += signf(en.pos[k].x - sim.player_pos.x) * (2.0 if since < 2 else 1.0) / GameView.A_K
	s.modulate = Color.WHITE
	# (phase 2, the gate: a summoned colleague popped in whole; it arrived by flicker, as a freed one
	# leaves.)
	# (phase 3, f4 gate 1: the flicker still read as popping in whole at play speed; a summoned
	# colleague now rises out of the floor: its drawing comes up from the foot line in whole pixels
	# over A_ARRIVE ticks, what is still below the floor not drawn, its shadow there from the start)
	var arriving := false
	if in_arrival:
		arriving = _a_rise(s, fid, arrive_age)
	var sh := _shadow_child(s)
	sh.position = Vector2(0, -1)
	sh.rotation = 0.0
	# (phase 3, f4 gate 2: "the Ring Light slides for 18 frames on one drawing": a colleague that
	# moves while it holds a windup, a ranged one weaving, hops on its way: the drawing a pixel or two
	# up on each step, by the ground covered, its shadow staying on the floor; the windup's drawing,
	# the tell, stays)
	# (code review 3 L7: not while it rises out of the floor, its cut stays on the floor)
	if clip == "wind" and moved and not big and not in_arrival:
		st[1] += step.length() * GameView.SCALE / _afig.stride(fid)
		var hop: int = A_HOP[int(st[1]) % 4]
		s.position.y -= float(hop) / GameView.A_K
		sh.position.y += float(hop) / GameView.A_K
	# (phase 2: a group, figures.json `shadow`, stands on one shadow as wide as its file)
	sh.scale = Vector2(float(_afig.meta(fid).get("shadow", 1.0)), 1.0)
	# (phase 3, floor 5: a bounce, the Printer rattling across the room, Purpose going viral, hops:
	# each leg a parabola of whole pixels, StyleFigures.bounce_lift; the shadow stays on the floor and
	# is a pixel narrower each side at the top)
	var hop_lift := 0.0
	var deck := 0.0
	if en.mv_state[k] == EnemyPool.MV_BOUNCE and clip == "strike":
		# (code review f5-2 L4: the height looked up once)
		var top_px := _a_bounce_height(fid, mv)
		var lift_px := StyleFigures.bounce_lift(sim.tick - int(st[6]), _a_bounce_leg(fid, mv), top_px)
		# (a move drawn in a taller cell than the figure's own stands that much higher in it: the
		# CTO on his drone's deck)
		if not mv.is_empty():
			var mc: Array = _afig.move_meta(fid, mv).get("cell", [])
			var bc: Array = _afig.meta(fid).get("cell", [])
			if mc.size() == 2 and bc.size() == 2:
				deck = maxf(float(mc[1]) - float(bc[1]), 0.0) / GameView.A_K
		if lift_px > 0:
			s.position.y -= float(lift_px) / GameView.A_K
			sh.position.y += float(lift_px) / GameView.A_K
			hop_lift = float(lift_px) / GameView.A_K
			if lift_px * 3 >= top_px * 2:
				sh.scale.x *= A_BOUNCE_SHRINK
	# (floor 7's gate round 2: "the CTO's head clips into the top HUD box when he hovers at the back
	# wall"): a tall figure near the back wall has its top under the top bar, as what stands against
	# the wall (object_layer.gd A_TOP): its hop comes down first, its shadow staying on the floor, then
	# the whole drawing with its shadow is lowered, A_FIG_TOP_PUSH at most; where it sorts, where it
	# is hit and the Core do not change
	if big:
		var fig_top := s.position.y - _afig.height(fid) - deck
		if fig_top < ObjectLayer.A_TOP:
			var back := minf(ObjectLayer.A_TOP - fig_top, hop_lift)
			s.position.y += back
			sh.position.y -= back
			fig_top += back
			if fig_top < ObjectLayer.A_TOP:
				s.position.y += minf(ceilf((ObjectLayer.A_TOP - fig_top) * GameView.A_K), A_FIG_TOP_PUSH) / GameView.A_K
	# (where the top of the drawing is, for a status icon over it: fx_view a_head)
	_a_head_up[k] = GameView.to_screen(en.pos[k]).y - (s.position.y - _afig.height(fid) - deck)
	var g := _glow_sprites[k]
	var gt := _afig.glow(fid, skin) if mv.is_empty() else _afig.move_glow(fid, mv, skin)
	g.visible = gt != null and clip != "freed" and not arriving
	if gt != null:
		g.texture = gt
		g.hframes = 1
		g.vframes = 1
		g.region_enabled = true
		g.region_rect = s.region_rect
		g.offset = s.offset
		g.flip_h = s.flip_h
		g.self_modulate.a = 0.75 + 0.25 * sin(sim.tick * 0.08 + id)


## Phase 1d: where each young enemy shot is drawn while it leaves the hand (StyleShots.release_shift),
## by its index in the pool: the colleague that threw it is the nearest of its type to where it was
## fired, its hand is that of the drawing it shows (its row, its mirror, the boss's move), the
## volley is moved from the body's middle to that hand (a ring and a wall keep the old rule), and the
## shots fired with it in the same tick are its fan, dealt by StyleShots.fan_levels. A shot that no
## colleague threw (a slam's ring, the audience) or that flies at the hero from close by is drawn
## where it is (Vector2.ZERO); a figure without a sheet keeps the old rule (no entry). Recomputed
## from the pools every frame (the pool is compacted), view only.
## Code review f5-2 M2: 0 or 1 for enemy shot `i`, the same for the shot's whole life (the pool index
## shifts as shots before it die): its place in its fan or wall, else a hash of its birth.
func _a_parity(i: int) -> int:
	var es := sim.eshots
	var at: Vector2 = es.pos[i] - es.vel[i] * es.age[i]
	var born := sim.tick - roundi(es.age[i] * CoreSim.TICKS_PER_SECOND)
	if not _a_rel_slot.is_empty():
		var key := "%d|%d|%d" % [roundi(at.x), roundi(at.y), born]
		if _a_rel_slot.has(key):
			return int(_a_rel_slot[key]) & 1
	return (roundi(at.x) + roundi(at.y) + born + roundi(rad_to_deg((es.vel[i] as Vector2).angle()) / 7.0)) & 1


## Floor 7's gate round 2: whether two dealt pictures `d` apart (buffer pixels), the shot flying
## along `dir`, lie clear of each other: A_FAN_LAT across its flight or A_FAN_LONG along it.
static func _a_fan_clear(d: Vector2, dir: Vector2) -> bool:
	return absf(d.dot(Vector2(-dir.y, dir.x))) >= A_FAN_LAT or absf(d.dot(dir)) >= A_FAN_LONG


func _a_release() -> Dictionary:
	var out := {}
	# (a clock that went back is a new run: what was decided for the last one goes)
	if sim.tick < _a_rel_tick:
		_a_rel_cache.clear()
		_a_rel_who.clear()
		_a_rel_ring.clear()
		_a_rel_slot.clear()
		_a_rel_side.clear()
	_a_rel_tick = sim.tick
	var es := sim.eshots
	var en := sim.enemies
	var groups := {}
	var keys := {}
	for i in es.count:
		if es.age[i] >= StyleShots.YOUNG or es.dead[i] != 0:
			continue
		var at: Vector2 = es.pos[i] - es.vel[i] * es.age[i]
		var key := "%d|%d|%d" % [roundi(at.x), roundi(at.y), sim.tick - roundi(es.age[i] * CoreSim.TICKS_PER_SECOND)]
		keys[i] = key
		if _a_rel_cache.has(key):
			continue
		# (first seen: who threw it, decided once; a shot that no colleague threw, or a figure
		# without a sheet, is drawn where it is)
		var src: int = es.src[i]
		var k := -1
		var best := INF
		for e in en.count:
			if src < 0 or en.alive[e] == 0 or en.type[e] != src:
				continue
			var d: float = at.distance_to(en.pos[e])
			# (phase 3: a wall's shots start side by side across their flight, one body radius out in
			# front of the thrower, CoreSim form "wall": the outer ones are far from its middle)
			var walled := d <= A_WALL_REACH and absf((at - en.pos[e]).dot((es.vel[i] as Vector2).normalized()) - en.radius[e]) <= 2.0
			if d < best and (d <= en.radius[e] + 40.0 or walled):
				best = d
				k = e
		var t: int = en.type[k] if k >= 0 else -1
		var fid: String = _afig_ids[t] if t >= 0 and t < _afig_ids.size() else ""
		if k < 0 or fid.is_empty() or not _a_state.has(en.id[k]):
			_a_rel_cache[key] = [Vector2.ZERO, 0.0]
			continue
		var gk := k * 100000 + roundi(es.age[i] * CoreSim.TICKS_PER_SECOND)
		if not groups.has(gk):
			groups[gk] = []
		(groups[gk] as Array).append(i)
	for gk in groups:
		var k: int = int(gk) / 100000
		var list: Array = groups[gk]
		var st: Array = _a_state[en.id[k]]
		var fid: String = _afig_ids[en.type[k]]
		# (the whole volley moves from the body's middle, where the Core fires it, to the hand of
		# the drawing that throws it: a fan keeps the few pixels it starts out from the middle, a
		# ring its circle; decided when it is fired, so the thrower walking on moves nothing)
		var hand: Vector2 = _afig.hand(fid, str(st[11]), str(st[0]), bool(st[2])) / GameView.A_K + Vector2(0, FEET)
		# The fan across its own middle line, in order.
		var mean := Vector2.ZERO
		for i in list:
			mean += (es.vel[i] as Vector2).normalized()
		var order := list.duplicate()
		var ang := {}
		for i in list:
			ang[i] = mean.angle_to(es.vel[i]) if mean.length_squared() > 0.0001 else (es.vel[i] as Vector2).angle()
		order.sort_custom(func(a, b): return ang[a] < ang[b])
		var gap := 360.0
		for j in range(1, order.size()):
			gap = minf(gap, rad_to_deg(absf(float(ang[order[j]]) - float(ang[order[j - 1]]))))
		# (a ring, eight shots and more round the body, and shots side by side, a wall, keep the
		# rule they had: they leave the body, under the figures for their first moments, so a ring
		# round a boss does not lie over her)
		# (phase 3, f4 gate 3: "the Picket's rows appear at full width in one frame, nothing leaves a
		# hand or the banner": a wall's shots start drawn across the thrower's own width, A_WALL_FROM
		# of its hurtbox each side, and spread out to their true places within A_WALL_GROW. Across
		# their flight only, never back along it: no shot is shown later than it is)
		if gap < 1.0 and order.size() >= 2:
			var d0 := mean.normalized() if mean.length_squared() > 0.0001 else Vector2.DOWN
			var across := Vector2(-d0.y, d0.x)
			var at0 := {}
			var widest := 0.0
			for i in order:
				var lat: float = ((es.pos[i] - es.vel[i] * es.age[i]) - en.pos[k]).dot(across)
				at0[i] = lat
				widest = maxf(widest, absf(lat))
			var s0 := clampf(en.hurt_r[k] * A_WALL_FROM / maxf(widest, 0.001), 0.0, 1.0)
			# (code review f5-2 M2: each shot's place across the wall, for the crowded trails' every-other)
			var across_order := order.duplicate()
			across_order.sort_custom(func(a, b): return float(at0[a]) < float(at0[b]))
			for r in across_order.size():
				_a_rel_slot[keys[across_order[r]]] = r
			for i in order:
				# (rule 8: a shot is never drawn more than A_WALL_PULL_MAX across from where it is, and
				# not at all pulled when it is born near the hero: a hero at the wall's outer end saw
				# the shot that hit him drawn near its middle, code review M3)
				var lat := absf(float(at0[i]))
				var si := maxf(s0, 1.0 - A_WALL_PULL_MAX / maxf(lat, 0.001))
				if (es.pos[i] as Vector2).distance_to(sim.player_pos) < A_SHOT_NEAR * 2.0:
					si = 1.0
				# (code review 4, H1/M3: a wall's shot is drawn where it is, no lead along its flight; one
				# born near the hero is over the figures from the start, L1, decided at the throw)
				var near := (es.pos[i] as Vector2).distance_to(sim.player_pos) < A_SHOT_NEAR * 2.0
				_a_rel_cache[keys[i]] = [across * float(at0[i]), si, true, en.id[k], near]
			continue
		# (floor 5 gate 1: "the budget cut, a fan of nine, reads as one pink skirt at her feet": a fan of
		# eight and more is dealt as a fan; only a ring round the body, 250 degrees and more, keeps the
		# older rule, and stays under its thrower while inside its drawing, the Printer's paper storm)
		var ringed := order.size() >= 8 and gap * (order.size() - 1) >= 250.0
		# (floor 6's gate round 2: "bursts spawn as a clump over the thrower's body; for 3-4 frames a
		# colleague disappears behind his own shots": a slam's ring of six, 60 degrees apart, was
		# dealt as a fan from the hand, all six in a knot on the chest. A ring of A_RING_MIN to seven
		# round the body leaves it as a ring: each shot dealt out along its own flight to the edge
		# of its thrower's drawing (A_RING_LEAD_MAX at most), held and let go as a fan's lead is, so it
		# is never shown later than it is; a shot flying at the hero fitted short of him (ahead_fit),
		# and under the figures while it is still drawn inside the drawing, never near the hero, rule 8)
		if not ringed and order.size() >= A_RING_MIN and gap >= 1.0 and gap * (order.size() - 1) >= 250.0:
			for j in order.size():
				var i: int = order[j]
				var dir_r := (es.vel[i] as Vector2).normalized()
				var at_r: Vector2 = es.pos[i] - es.vel[i] * es.age[i]
				var lead_r := _a_ring_lead(k, fid, at_r, dir_r)
				# (a shot of the ring whose line passes the hero keeps only as much of its lead as lets its
				# picture land on the true shot short of him, ahead_fit; one flying away or past him keeps
				# it all: a ring round a colleague next to the hero still leaves his body)
				var to_hero: Vector2 = sim.player_pos - at_r
				var along_h := to_hero.dot(dir_r)
				var side_h := (to_hero - dir_r * along_h).length() * GameView.SCALE * GameView.A_K
				if along_h > 0.0 and side_h < A_RING_HERO_SIDE:
					lead_r *= StyleShots.ahead_fit(along_h * GameView.SCALE, es.vel[i].length() * GameView.SCALE, lead_r / GameView.A_K)
				_a_rel_cache[keys[i]] = [Vector2.ZERO, lead_r]
				_a_rel_slot[keys[i]] = j
				_a_rel_who[keys[i]] = en.id[k]
				_a_rel_ring[keys[i]] = true
			continue
		if ringed or gap < 1.0:
			for j in order.size():
				_a_rel_cache[keys[order[j]]] = []
				if ringed:
					_a_rel_who[keys[order[j]]] = en.id[k]
			continue
		var levels := StyleShots.fan_levels(order.size(), gap)
		# (floor 7's gate round 2: "the budget-cut fan leaves as one overlapping pink pile at her feet
		# for 4-8 frames": code review f5-2 M1's one fit for the whole volley cut every lead by what
		# the furthest shot needed, so with the hero close the near row's lead was 0 and both rows lay
		# on the hand. Only a shot whose line passes the hero, A_RING_HERO_SIDE across as a small
		# ring's, can reach him ahead of itself: only those are fitted (ahead_fit), one cut for all of
		# them, so their rows stay FAN_STEP apart while room allows; every other shot keeps its lead.
		# Where a cut picture comes close to a neighbour, the shots are spread across instead, outwards
		# from the fitted shot whose line passes closest to the hero and never towards him, until two
		# neighbours lie clear of each other (_a_fan_clear), A_FAN_SPREAD_MAX at most; held and let go with
		# the lead (release_shift `side`), across the flight only, so it never moves a picture along its line and no shot is shown later than it is,
		# decided now, nothing jumps later)
		var lead_full := []
		var along_full := []
		var in_way := []
		var cut := 0.0
		for j in order.size():
			var i: int = order[j]
			var dj := (es.vel[i] as Vector2).normalized()
			var lj := StyleShots.fan_lead(order.size(), gap, levels[j])
			var aj := maxf(hand.dot(dj), 0.0)
			lead_full.append(lj)
			along_full.append(aj)
			var at_f: Vector2 = es.pos[i] - es.vel[i] * es.age[i]
			var to_h: Vector2 = sim.player_pos - at_f
			var al_h := to_h.dot(dj)
			var side_f := (to_h - dj * al_h).length() * GameView.SCALE * GameView.A_K
			var way := al_h > 0.0 and side_f < A_RING_HERO_SIDE
			in_way.append(way)
			if way:
				var ahead := lj / GameView.A_K + aj
				var keep := ahead * StyleShots.ahead_fit(al_h * GameView.SCALE, es.vel[i].length() * GameView.SCALE, ahead)
				cut = maxf(cut, (ahead - keep) * GameView.A_K)
		var lead_of := []
		for j in order.size():
			lead_of.append(maxf(float(lead_full[j]) - cut, 0.0) if in_way[j] else float(lead_full[j]))
		# (the fitted shot whose line passes closest to the hero stays on its line; the others of the
		# fitted few are spread away from it, so away from the hero too)
		var anchor := -1
		var anchor_side := INF
		for j in order.size():
			if in_way[j]:
				var i2: int = order[j]
				var d2 := (es.vel[i2] as Vector2).normalized()
				var th: Vector2 = sim.player_pos - (es.pos[i2] - es.vel[i2] * es.age[i2])
				var sd := absf(th.dot(Vector2(-d2.y, d2.x)))
				if sd < anchor_side:
					anchor_side = sd
					anchor = j
		# (where each picture is dealt to, buffer pixels from the hand, and how far it is spread across:
		# from the anchor outwards each shot is moved away from it, a pixel at a time, until it is
		# clear of the one or two before it (_a_fan_clear), A_FAN_SPREAD_MAX at most; never towards the hero)
		var side_px := []
		side_px.resize(order.size())
		side_px.fill(0.0)
		if anchor >= 0 and cut > 0.0:
			var da := (es.vel[order[anchor]] as Vector2).normalized()
			var pic := []
			pic.resize(order.size())
			for j in order.size():
				var dj := (es.vel[order[j]] as Vector2).normalized()
				pic[j] = dj * (StyleShots.FIRE_R * GameView.A_K + float(lead_of[j]))
			for pass_s in [1, -1]:
				var j: int = anchor + pass_s
				while j >= 0 and j < order.size():
					var i: int = order[j]
					var dir := (es.vel[i] as Vector2).normalized()
					var sgn := signf(da.cross(dir))
					var perp := Vector2(-dir.y, dir.x) * sgn
					var to_hh: Vector2 = sim.player_pos - (es.pos[i] - es.vel[i] * es.age[i])
					if sgn != 0.0 and perp.dot(to_hh) <= 0.0:
						var p0: Vector2 = pic[j]
						var sp := 0.0
						while sp < A_FAN_SPREAD_MAX:
							var q := p0 + perp * sp
							var clear := _a_fan_clear(q - (pic[j - pass_s] as Vector2), dir)
							var j2: int = j - 2 * pass_s
							if clear and j2 >= 0 and j2 < order.size():
								clear = _a_fan_clear(q - (pic[j2] as Vector2), dir)
							if clear:
								break
							sp += 1.0
						side_px[j] = sp
						pic[j] = p0 + perp * sp
					j += pass_s
		for j in order.size():
			var i: int = order[j]
			var dir := (es.vel[i] as Vector2).normalized()
			var lead: float = lead_of[j]
			var along: float = along_full[j]
			var side := Vector2.ZERO
			if in_way[j] and cut > 0.0:
				# (what the cut takes beyond the lead comes off the hand's part along the flight)
				along = maxf(along - maxf(cut - float(lead_full[j]), 0.0) / GameView.A_K, 0.0)
			if float(side_px[j]) > 0.0:
				var da2 := (es.vel[order[anchor]] as Vector2).normalized()
				side = Vector2(-dir.y, dir.x) * signf(da2.cross(dir)) * float(side_px[j]) / GameView.A_K
			_a_rel_cache[keys[i]] = [hand - dir * (maxf(hand.dot(dir), 0.0) - along), lead]
			if not side.is_zero_approx():
				_a_rel_side[keys[i]] = side
			_a_rel_slot[keys[i]] = j
			_a_rel_who[keys[i]] = en.id[k]
	_a_wall_pull.clear()
	_a_wall_under.clear()
	_a_shot_over.clear()
	for i in keys:
		var c: Array = _a_rel_cache.get(keys[i], [Vector2.ZERO, 0.0])
		if c.is_empty():
			# (a ring: under its thrower's figures while inside its drawing, E_UNDER_MAX at most)
			var rw := int(_a_rel_who.get(keys[i], -1))
			var rk := en.slot_of(rw) if rw >= 0 else -1
			if rk >= 0 and en.type[rk] < _afig_ids.size() and _afig_ids[en.type[rk]] != "" and _a_inside(rk, es.pos[i], _afig_ids[en.type[rk]]):
				_a_wall_under[i] = true
			continue
		if c.size() >= 3:
			# (a wall: drawn pulled in across its flight, less and less, _a_wall_pull)
			var grow := float(c[1]) + (1.0 - float(c[1])) * clampf(es.age[i] / A_WALL_GROW, 0.0, 1.0)
			var pull := Vector2.ZERO
			if grow < 1.0 and (es.pos[i] as Vector2).distance_to(sim.player_pos) >= A_SHOT_NEAR * 2.0:
				pull = -(c[0] as Vector2) * (1.0 - grow)
				_a_wall_pull[i] = pull * GameView.SCALE
			# (phase 3, f4 gate 1: "the banner walls draw over the boss": a wall's shot stays under the
			# figures while it is drawn inside its thrower's drawing, not only for its first moments)
			if c.size() > 4 and bool(c[4]):
				_a_shot_over[i] = true
			elif c.size() > 3:
				var tk := en.slot_of(int(c[3]))
				if tk >= 0 and en.type[tk] < _afig_ids.size() and _afig_ids[en.type[tk]] != "" and _a_inside(tk, es.pos[i] + pull, _afig_ids[en.type[tk]]):
					_a_wall_under[i] = true
			continue
		out[i] = StyleShots.release_shift(c[0], (es.vel[i] as Vector2).normalized(), c[1], es.age[i], es.vel[i].length() * GameView.SCALE, _a_rel_side.get(keys[i], Vector2.ZERO))
		# (phase 3, f4 gate 2: "the megaphone's slogans appear over the group's legs and bellies": a
		# boss's or a group's shot drawn inside its thrower's drawing and flying away from the viewer,
		# up the screen, is under the figures, as a wall's is, E_UNDER_MAX at most. Code review 3 M1:
		# one thrown down the screen, at a hero in front, leaves the hand in front of the body and is
		# over the figures from its first frame, as phase 1d decided)
		var who := int(_a_rel_who.get(keys[i], -1))
		# (a small ring's shot: under the figures while it is drawn inside its thrower's drawing, as a
		# ring's is, whoever threw it; enemy() keeps it over near the hero)
		if _a_rel_ring.has(keys[i]):
			var rk2 := en.slot_of(who) if who >= 0 else -1
			if rk2 >= 0 and en.type[rk2] < _afig_ids.size() and _afig_ids[en.type[rk2]] != "" \
					and _a_inside(rk2, es.pos[i] + (out[i] as Vector2) / GameView.SCALE, _afig_ids[en.type[rk2]]):
				_a_wall_under[i] = true
			continue
		# (f4 gate 3: a group's shots, the Picket's slogans through the file, any way they fly: the
		# speaker stands among the others, his megaphone in front of no one in particular)
		var tk_who := en.slot_of(who) if who >= 0 else -1
		var group_who := tk_who >= 0 and en.type[tk_who] < _afig_ids.size() and _afig_ids[en.type[tk_who]] != "" and _afig.meta(_afig_ids[en.type[tk_who]]).has("group")
		# (code review 4 M1: a group's only for a shot flying mostly sideways, through the file; one
		# thrown down at a hero in front is over from its first frame, as every boss's)
		var vv: Vector2 = es.vel[i]
		if who >= 0 and (vv.y < 0.0 or group_who and absf(vv.x) > absf(vv.y)):
			var tk := tk_who
			if tk >= 0 and en.type[tk] < _afig_ids.size() and _afig_ids[en.type[tk]] != "" and (en.rank[tk] >= 2 or _afig.big(_afig_ids[en.type[tk]])) \
					and _a_inside(tk, es.pos[i] + (out[i] as Vector2) / GameView.SCALE, _afig_ids[en.type[tk]]):
				_a_wall_under[i] = true
	# (floor 5's gate round 2: "toner droplets spawn on top of the Printer's face": the little printers'
	# toner rings beside the Great Printer, and its own paper storm going up, lay over its face. A shot
	# drawn inside the drawing of a boss or a big figure and behind its body (further up the floor than
	# its middle) is behind it: under the figures while it is inside, whoever threw it and however old
	# it is, never near the hero. One in front of it stays over, as danger must)
	_a_behind.clear()
	var bigs: Array[int] = []
	for b in en.count:
		if en.alive[b] != 0 and en.type[b] < _afig_ids.size() and _afig_ids[en.type[b]] != "" and (en.rank[b] >= 2 or _afig.big(_afig_ids[en.type[b]])):
			bigs.append(b)
	if not bigs.is_empty():
		for i in es.count:
			if es.dead[i] != 0 or _a_shot_over.has(i):
				continue
			if (es.pos[i] as Vector2).distance_to(sim.player_pos) < A_SHOT_NEAR:
				continue
			var drawn: Vector2 = es.pos[i] + ((out[i] as Vector2) / GameView.SCALE if out.has(i) else Vector2.ZERO)
			for b in bigs:
				if drawn.y < en.pos[b].y and _a_inside(b, drawn, _afig_ids[en.type[b]]):
					_a_behind[i] = true
					break
	# (what was fired more than YOUNG ago is forgotten)
	# (and a tick ahead of the clock is a run before this one)
	if _a_rel_cache.size() > 128:
		var old := sim.tick - int(StyleShots.YOUNG * CoreSim.TICKS_PER_SECOND) - 2
		for key in _a_rel_cache.keys():
			var at := int(str(key).get_slice("|", 2))
			if at < old or at > sim.tick:
				_a_rel_cache.erase(key)
				_a_rel_who.erase(key)
				_a_rel_ring.erase(key)
				_a_rel_side.erase(key)
	if _a_rel_slot.size() > 512:
		var gone := sim.tick - 10 * CoreSim.TICKS_PER_SECOND
		for key in _a_rel_slot.keys():
			var at := int(str(key).get_slice("|", 2))
			if at < gone or at > sim.tick:
				_a_rel_slot.erase(key)
	_a_rel_last = out.duplicate()
	# (the HUD keeps clear of a wall's shots where they are drawn too: the lead and the pull together)
	for i in _a_wall_pull:
		_a_rel_last[i] = (_a_rel_last.get(i, Vector2.ZERO) as Vector2) + (_a_wall_pull[i] as Vector2)
	return out


## The played character from its figure sheet. It looks where it strikes, else where it walks.
## The game's own wear sprites stay hidden and untouched here (the old strips have one facing);
## what is worn is drawn by StyleWear on sprites of its own, which hide themselves when the hero
## falls back to the game's strips (a Senior form), so nothing has to be put back.
func _a_player(fid: String, moved: Vector2, stepped: bool) -> void:
	for w in _wear_sprites:
		w.visible = false
	if _tentacle != null:
		_tentacle.visible = false
	var walking := moved.length_squared() > 0.01
	var dir := Vector2.ZERO
	if sim.aim >= 0:
		dir = CoreSim.DIRS8[sim.aim]
	elif walking:
		dir = moved
	# Where it faces: where it aims at once, where it walks at most once in A_WALK_TURN ticks;
	# between two rows the angle keeps its row, and from its back to its front it shows its side
	# for TURN_VIA ticks (it snapped round in one frame).
	# (a walk that changes its mind every tick, a hero pushed about on the spot, turns nobody:
	# the way it walks is the way it has been going for a few ticks)
	if stepped:
		_a_pgo = _a_pgo.lerp(moved, 0.3)
		if sim.aim >= 0:
			StyleFigures.face(_a_pface, dir, sim.tick)
		elif walking and _a_pgo.length_squared() > moved.length_squared() * 0.25:
			StyleFigures.face(_a_pface, _a_pgo, sim.tick, 0.0, A_WALK_TURN)
		else:
			StyleFigures.face(_a_pface, Vector2.ZERO, sim.tick)
	_a_prow = _a_pface[0]
	_a_pleft = _a_pface[1]
	# A throw while walking: the legs must not stop, so the standing blow (a lunge) is not shown.
	# When the sheet has a `throw` clip it plays instead: three drawings (the arm back, out, its
	# return) per set, and 1, 2, 4 or 8 sets in a row, each with the legs of that part of the
	# walk's eight frames (set k of n: walk frames 8k/n and on), so the steps go on under the arm.
	var throws: bool = _afig.meta(fid)["clips"].has("throw")
	if stepped:
		if sim.ev_fired > 0 and walking and throws and _a_swing == 0:
			_a_throw = A_THROW_TICKS
		elif _a_throw > 0:
			_a_throw = _a_throw - 1 if walking else 0
		if not sim.ev_swings.is_empty() or (sim.ev_fired > 0 and not walking):
			_a_swing = A_SWING_TICKS
			_a_throw = 0
		else:
			if _a_swing == 1:
				_a_recover = 4
			_a_swing = maxi(_a_swing - 1, 0)
			_a_recover = maxi(_a_recover - 1, 0)
		_a_pwalk = _a_pwalk + moved.length() * GameView.SCALE / _afig.stride(fid) if walking else 0.0
	var clip := "idle"
	var fk := (sim.tick / 36) % 2
	if sim.player_dead:
		clip = "down"
		fk = _afig.frame_at(fid, _a_prow, clip, _dead_time)
	elif _player_hurt > HIT_TICKS - 6:
		clip = "hit"
		fk = StyleFigures.hit_frame(_afig.frames(fid, _a_prow, "hit").size(), HIT_TICKS - _player_hurt, 6)
	elif _a_swing > 0:
		# The blow has its windup too: three ticks of it, then the strike and the follow-through.
		if _a_swing > A_SWING_TICKS - 3 and _afig.meta(fid)["clips"].has("wind"):
			clip = "wind"
			# (two drawings: the way in for a tick, then the pull-back)
			fk = mini(A_SWING_TICKS - _a_swing, _afig.frames(fid, _a_prow, "wind").size() - 1)
		else:
			clip = "strike"
			fk = StyleFigures.swing_frame(_afig.frames(fid, _a_prow, "strike").size(), A_SWING_TICKS - 3 - _a_swing, A_SWING_TICKS - 3)
	elif _a_recover > 0 and _afig.meta(fid)["clips"].has("recover"):
		clip = "recover"
		fk = 0
	elif walking:
		clip = "walk"
		# (walking away from where it shoots: the steps run backwards)
		fk = int(_a_pwalk) if sim.aim < 0 or moved.dot(CoreSim.DIRS8[sim.aim]) >= -0.05 else 8000 - int(_a_pwalk)
		if _a_throw > 0 and throws:
			var sets := maxi(_afig.frames(fid, _a_prow, "throw").size() / 3, 1)
			var t := A_THROW_TICKS - _a_throw
			clip = "throw"
			fk = (posmod(fk, 8) * sets / 8) * 3 + (0 if t < 2 else (1 if t < 6 else 2))
	if stepped:
		_a_pclip = clip
		_a_pfk = fk
	# (the world holds: the figure holds its frame)
	_afig.show(_player, fid, _a_prow, _a_pclip, _a_pfk, _a_pleft)
	# What it wears: one picture per piece and facing, on the frame's anchors (StyleWear).
	if _awear != null:
		var fr := _afig.frames(fid, _a_prow, _a_pclip)
		var col := int(fr[posmod(_a_pfk, fr.size())])
		_awear.show(_player, _awear.pieces(_afig.meta(fid), fid, _a_prow, col, _a_pleft, _worn_now(), pack.meta.get("wear_lift", {})))
	# A hit: one white frame, the flinch, then while nothing can hit it the hero blinks between
	# its drawing and the same drawing a step lighter, three ticks each. Never see-through: over
	# another figure a half-transparent hero was a double exposure and got lost.
	var flash := _player_hurt > HIT_TICKS - StyleFigures.FLASH_TICKS
	var blink: bool = not sim.player_dead and sim.player_iframes > 0.0 and _player_hurt <= HIT_TICKS - 6 and (sim.tick / 3) % 2 == 0
	_player.material = _a_white if flash else (_a_lit if blink else null)
	_player.self_modulate = Color.WHITE
	# (code review L4: the mood's whole-pixel drop and jitter always, its outline not over the white
	# frame or the blink)
	_a_mood(not flash and not blink)
	_fx.tentacle_worn = false
	_player_idle = not walking
	var sh := _shadow_child(_player)
	sh.position = Vector2(0, -1)


## v0.16 mood looks in style A (mechanics audit, 30 Dec 2026: the figure sheets had dropped them,
## `_update_mood_look` draws only the game's strips). Whole pixels and palette colours only, never a
## tint (the palette pass dithers a tinted figure): Monday a pixel lower and its outline a cool grey,
## Weekend its outline warm amber, a step brighter by turns, Deadline Panic the game's one-pixel
## jitter. A hit's white frame and the blink go first (the caller).
const A_MOOD := "shader_type canvas_item;
uniform vec3 edge = vec3(0.6, 0.686, 0.729);
void fragment() {
	float lum = dot(COLOR.rgb, vec3(0.3, 0.59, 0.11));
	vec2 px = 1.0 / vec2(textureSize(TEXTURE, 0));
	float open = min(min(texture(TEXTURE, UV + vec2(px.x, 0.0)).a, texture(TEXTURE, UV - vec2(px.x, 0.0)).a),
		min(texture(TEXTURE, UV + vec2(0.0, px.y)).a, texture(TEXTURE, UV - vec2(0.0, px.y)).a));
	if (lum < 0.16 && open < 0.5) {
		COLOR.rgb = edge;
	}
}"
## The outline per mood (palette colours): Monday's cool grey, Weekend's amber and its brighter step.
const A_MOOD_EDGE := {"monday": Color("#99AFBA"), "weekend": Color("#D9A51E"), "weekend_hi": Color("#FFD84A")}
var _a_mood_mat: ShaderMaterial = null


func _a_mood(edge_on: bool = true) -> void:
	var mk := sim.statuses.index_of("monday")
	var wk := sim.statuses.index_of("weekend")
	var dk := sim.statuses.index_of("deadline")
	var edge := ""
	if mk >= 0 and sim.p_status[mk] > 0.0:
		edge = "monday"
		_player.position.y += 1.0 / GameView.A_K
	if wk >= 0 and sim.p_status[wk] > 0.0:
		edge = "weekend_hi" if (sim.tick / 20) % 2 == 0 else "weekend"
	if dk >= 0 and sim.p_status[dk] > 0.0 and sim.tick % 8 < 2:
		_player.position.x += (1.0 if sim.tick % 16 < 8 else -1.0) / GameView.A_K
	if edge.is_empty() or not edge_on:
		return
	if _a_mood_mat == null:
		_a_mood_mat = ShaderMaterial.new()
		_a_mood_mat.shader = Shader.new()
		_a_mood_mat.shader.code = A_MOOD
	var c: Color = A_MOOD_EDGE[edge]
	_a_mood_mat.set_shader_parameter("edge", Vector3(c.r, c.g, c.b))
	_player.material = _a_mood_mat


## A colleague is freed: it stands dazed with nothing holding it, then relieved, on its shadow,
## and leaves through an ordered dither in its own pixels (StyleFigures.DISSOLVE): it does not
## flicker, it does not come back.
func _a_free(at: Vector2, fid: String, rank: int) -> void:
	var fs: Sprite2D = null
	for c in _freed_sprites:
		if not c.visible:
			fs = c
			break
	if fs == null:
		return
	if not fs.has_meta("a_dissolve"):
		var dm := ShaderMaterial.new()
		dm.shader = _a_dissolve_shader()
		fs.set_meta("a_dissolve", dm)
	if not fs.has_meta("rim"):
		fs.set_meta("rim", fs.material)
	var mat: ShaderMaterial = fs.get_meta("a_dissolve")
	mat.set_shader_parameter("level", 0)
	fs.material = mat
	var row := StyleFigures.view(sim.player_pos - at, "d")
	_afig.show(fs, fid, row, "freed", 0, sim.player_pos.x < at.x and (row == "s" or _afig.mirrors_du(fid)))
	fs.position = GameView.to_screen(at) + Vector2(0, FEET)
	fs.modulate = Color.WHITE
	fs.self_modulate.a = 1.0
	fs.z_index = 0
	fs.visible = true
	# (its shadow stays under it, as when it was possessed, and leaves with it; a group's as wide)
	var sh := _shadow_child(fs)
	sh.position = Vector2(0, -1)
	sh.rotation = 0.0
	sh.scale = Vector2(float(_afig.meta(fid).get("shadow", 1.0)), 1.0)
	sh.material = mat
	var span := float(StyleFigures.LEN["freed"]) * (1.6 if rank >= 2 else 1.0)
	_a_freed.append([fs, 0.0, span, fid, row])
	_a_freed_room = sim.room


var _a_dissolve: Shader = null
func _a_dissolve_shader() -> Shader:
	if _a_dissolve == null:
		_a_dissolve = Shader.new()
		_a_dissolve.code = StyleFigures.DISSOLVE
	return _a_dissolve


## A freed figure's sprite goes back to the pool as the game's own strips expect it.
func _a_freed_release(fs: Sprite2D) -> void:
	fs.visible = false
	fs.self_modulate.a = 1.0
	StyleFigures.release(fs)
	var sh: Sprite2D = fs.get_node_or_null("shadow")
	if sh != null:
		sh.material = null
		sh.visible = false
	if fs.has_meta("rim"):
		fs.material = fs.get_meta("rim")
		fs.remove_meta("rim")


## Every freed figure goes at once (a new run, the power cut).
func _a_clear_freed() -> void:
	for f in _a_freed:
		_a_freed_release(f[0])
	_a_freed.clear()


func _a_freed_step(dt: float) -> void:
	var gone: bool = sim.room != _a_freed_room
	for i in range(_a_freed.size() - 1, -1, -1):
		var f: Array = _a_freed[i]
		var fs: Sprite2D = f[0]
		f[1] = float(f[1]) + dt
		var span := float(f[2])
		var out := (float(f[1]) - span) / StyleFigures.DISSOLVE_SECS
		if gone or out >= 1.0:
			_a_freed_release(fs)
			_a_freed.remove_at(i)
			continue
		_afig.show(fs, str(f[3]), str(f[4]), "freed", 0 if float(f[1]) < span * 0.45 else 1, fs.flip_h)
		# (phase 2, both gate reviewers: the ordered dither read as a dot-mesh ghost; it leaves by
		# flicker now, style-a.md §1: the whole drawing on or off, more often off as it goes,
		# never a pattern in its pixels)
		var k := int(float(f[1]) * 20.0)
		fs.visible = out < 0.0 or (k % 3 != 0 if out < 0.5 else k % 3 == 0)
		(fs.material as ShaderMaterial).set_shader_parameter("level", 0)
