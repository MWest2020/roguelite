class_name CoreSim
extends RefCounted
## The fixed-tick simulation of one room (spec §3, §5, §11). No nodes, no rendering, no theme:
## the game scene feeds it input and draws its arrays; the fuzzer and the tests run it headless.
##
## One call to step() is one tick of DT seconds. Order inside a tick (fixed, so replays match):
##   1. player moves (walls, obstacles, open doors)      5. kill queue: onKill modules
##   2. player fires: onFire modules build a volley  6. enemy shots move and hit the player
##   3. enemies: statuses, behaviour, shots          7. dead projectiles/enemies/shots compacted
##   4. projectiles: onFlight, shape motion, move,   8. room state: next wave, doors unlock
##      walls (onHit/onExpire), enemies (onHit), range end (shape, onExpire)
## Every random draw comes from `rng` (combat stream here; layout for rooms).

const DT := 1.0 / 60.0
const TICKS_PER_SECOND := 60
## Shots per volley before the extra ones merge into the first shots' damage.
const VOLLEY_CAP := 64
## Damage, kill and reaction events per tick before the tick stops early (infinite-loop guard;
## the fuzzer fails a run that reaches it).
const EVENT_BUDGET := 50000
## v0.3 stability cap (spec §5.4, like the 600-projectile merge): past EXPLODE_CAP explosions in
## one tick, further explosions merge per EXPLODE_CELL-unit cell (damage summed, the largest
## radius) and go off once at the end of the projectile pass. A deep-floor storm made 1900
## explosions in one tick (47 ms of a 33 ms budget on CI).
const EXPLODE_CAP := 128
const EXPLODE_CELL := 32.0
## v0.3 stability cap: past HIT_MODULE_CAP enemy hits in one tick, further hits still deal their
## damage (and pierce), but skip their onHit modules. Only a storm at the 600-projectile cap gets
## there (the deep-floor fuzz's worst tick had 1174 hits, each running chain, status, explode and
## bounce).
## v0.5: 100 (400 before), and wall hits and expiries count against it too: a deep-floor fuzz case
## with 34 items (chains, statuses, splits, explosions on hit, kill and expiry) spent 45-58 ms of
## a 33 ms CI tick in its storms. (The chain module's storm cache and the spread's per-enemy
## cooldown took the rest; docs/reference/modules.md.)
const HIT_MODULE_CAP := 100
## The player's hitbox for enemy shots (a 4x4 game-pixel core, style guide §3 rule 1; 2 before
## v0.2), the body that walks the room, and the reach of enemy contact (v0.2: an enemy that
## touches the player's sprite hurts; before, only one that reached the hitbox core).
const PLAYER_RADIUS := 4.0
const PLAYER_BODY := 6.0
const PLAYER_CONTACT := 10.0
## v0.17 round 8: after a contact hit the colleague is shoved this far off you and pauses (s).
const CONTACT_SHOVE := 16.0
## v0.17 round 9: a walking colleague comes no closer to you than its radius plus this (under
## PLAYER_CONTACT, so a touch still hurts).
const KEEP_OUT := 9.0
const CONTACT_BACKOFF := 0.18
const IFRAMES := 1.0
## Seconds between the last enemy of a wave and the next wave (0.75 before the tempo pass).
const NEXT_WAVE_DELAY := 0.35
const DIRS8: Array[Vector2] = [
	Vector2(1, 0), Vector2(0.70710678, 0.70710678), Vector2(0, 1), Vector2(-0.70710678, 0.70710678),
	Vector2(-1, 0), Vector2(-0.70710678, -0.70710678), Vector2(0, -1), Vector2(0.70710678, -0.70710678),
]


class Shot:
	var dir: Vector2
	var dmg: float

	func _init(d: Vector2, m: float) -> void:
		dir = d
		dmg = m


class HitCtx:
	const ENEMY := 0
	const WALL := 1
	var kind := ENEMY
	var enemy := -1
	var enemy_id := -1
	var normal := Vector2.ZERO
	var keep := false
	var killed := false

	func reset(k: int, e: int, eid: int, n: Vector2) -> void:
		kind = k
		enemy = e
		enemy_id = eid
		normal = n
		keep = false
		killed = false


## Something on the floor of a room (v0.2): heal (uptime), shield (firewall), chest (a parcel or
## a lunchbox, opened with the action button), pedestal (a weapon on offer: walking onto one
## takes it and the rest of its group vanishes) and exit (the way up, after the boss).
class Pickup:
	var kind := ""
	var pos := Vector2.ZERO
	var item: ItemDef = null
	var group := -1
	var variant := 0
	var opened := false
	## v0.3 notes: the text index, and the obstacle the note sits on (-1: none; a suspicious
	## screen's note goes when the screen bursts).
	var text := -1
	var obstacle := -1
	var note := ""


class KillCtx:
	var pos := Vector2.ZERO
	var enemy_id := -1
	var type := 0
	var depth := 0
	var rank := 0
	var summoned := false
	## v0.16 the statuses it carried when freed (indices) and whether a swing freed it (the
	## achievements' freed_<status> and freed_melee).
	var statuses: Array = []
	var melee := false


var rng: RngStreams
var statuses: StatusTable
var build: Build
var stats: StatBlock
var proj := ProjectileManager.new()
var enemies: EnemyPool
var eshots := EnemyShotPool.new()
var room: RoomLayout
var enemy_defs: Array = []
var wave_sizes: Array = [4, 5]
## The theme's room templates (data; see RoomLayout). Empty: desks along the walls only.
var room_templates: Array = []
## Lore phase 4, round 4: the band-only room templates (ThemePack.band_templates).
var band_templates: Array = []
var god_mode := false

var tick := 0
var player_pos := Vector2(RoomLayout.PLAYER_START)
var player_hp := 6.0
var player_iframes := 0.0
var player_dead := false
var aim := -1
var fire_cd := 0.0
var room_index := 0
var wave := 0
var wave_timer := 0.0
var doors_open := false
var exit_door := -1
var room_cleared_tick := -1

## v0.2 floors (config "floor": true; FloorMap). Without it the sim runs the M1 endless rooms
## (next_room() makes a fresh room), which the fuzzer and the older tests use.
var floor_mode := false
var floor: FloorMap
var floor_index := 0
var room_id := 0
## What a floor is made from: enemy_types (ordinary types, first in enemy_defs), boss_types,
## lore_count, rooms; and the item pool (the unlocked items) for offers and chests.
var floor_cfg := {}
var item_pool: Array[ItemDef] = []
## v0.5 economy (Mark: "we moeten dus iets van geld hebben. maar maak het schaars"; and "Ik weet
## nog steeds niet wat monthly usage is"): the budget is the money of the run, in whole euros. A
## room pays a bonus when it is cleared, but the AI's usage (Token Spend, the bill of the possessed
## colleagues) eats it while they stay possessed: room_usage is this room's share of the bill.
## Champions and bosses pay on top. It is spent at the canteen, vending machines and the holdout.
## floor_cfg "economy" holds the amounts (floors.json).
var budget := 0
var room_usage := 0.0
## The most tokens the room's colleagues billed per second (its full wave): the bonus is gone when
## the room has billed what that wave bills in economy.burn_seconds (so a big deep-floor wave does
## not eat it faster than a small first-floor one).
var room_tokens := 0.0
## Money in and out this tick ([amount, position, reason]); shop, vending, envelope and NPC events
## for the game ([what, ...]).
var ev_money: Array = []
var ev_shop: Array = []
var ev_vending: Array = []
var ev_review: Array = []
var ev_npc: Array = []
## The concierge's quest on this floor: -1 not asked, else colleagues still to free; done once
## rewarded.
var quest_left := -1
var quest_rewarded := false
## v0.5: the bosses met so far this run; a floor draws one it has not met when its pool allows.
var bosses_seen: Array[int] = []
## The carried items in pickup order (the sim owns them in floor mode; set_items() still works).
var held: Array[ItemDef] = []
## Pickups and interactables in the current room (Pickup), kept per room when the player leaves.
var pickups: Array = []
## v0.17 Noodstroom / Backup Power (docs/plans/v0.17.md §5.2, Mark 23 Dec 2026: "Firewall left
## out, but ... do something with temporary hearts"): backup hearts in half-hearts after the red
## ones. They take damage first (a hit, Toxic's half-heart), are never healed back and stay from
## floor to floor. A pickup, the shop and the items' `shield` stat give whole ones (2 halves).
var player_backup := 0.0
const MAX_BACKUP := 6.0
## Half-hearts of backup per pickup, shop buy or point of the items' `shield` stat.
const BACKUP_PER := 2.0
## The items' `shield` stat already turned into backup hearts (only a rise gives more).
var _shield_granted := 0.0
## v0.10 (Mark, 14 Dec 2026: "Hitboxes of pick up items need to be larger"): 28 (16 before), plus
## the player's body; still under half the 96 units between two pedestals of one offer.
const PICKUP_REACH := 28.0
## Pickups that act on the action button, not on walking over them (v0.5: the economy's too).
const USE_KINDS: Array[String] = ["chest", "note", "shop", "vending", "envelope", "npc"]
const USE_REACH := 44.0
## v0.3 (Mark: "I am still lacking on explosive computers"): computers break sooner (24 before),
## burst wider and harder (64 units, 3x damage before), throw the enemies around them back, and
## set off every other computer within CHAIN_REACH after CHAIN_TICKS: a chain reaction.
const SCREEN_HP := 14.0
const SCREEN_BLAST := 92.0
const SCREEN_DAMAGE := 4.0
const SCREEN_KNOCKBACK := 40.0
const CHAIN_REACH := 170.0
const CHAIN_TICKS := 9
## Weapons and the way up that appear when the boss falls wait this long, so a player standing on
## the spot does not take one unseen (or leave the floor) on the kill tick.
const PICKUP_GRACE := 0.6
var _use_prev := false
## The active item (the card button): the last carried item with an `active` effect, its charges
## (one back per cleared room, up to its maximum), and the press edge.
var active_item: ItemDef = null
var active_charges := 0
var _card_prev := false
## Enemy ids frozen by the active item, and until which tick (the game shows a status bubble).
var carded: Dictionary = {}
var ev_card := false
## v0.5 active items: rooms or kills counted towards the next charge, the effect used this tick
## (the game's toast), a shockwave this tick ([centre, radius]) and the shield's last tick.
var active_progress := 0
var ev_active := ""
var ev_shockwave: Array = []
var shield_until := -1
## Familiars (v0.3 start): one per carried familiar item, at most MAX_FAMILIARS (spec §5.4: 12
## visible). Each is [item, position, cooldown]. ev_zaps: [from, to] lines a guard drew this tick;
## ev_blocked: enemy shots a guard stopped.
const MAX_FAMILIARS := 12
var familiars: Array = []
var ev_zaps: Array = []
## v0.3: aura familiars that went off this tick: [centre, radius].
var ev_auras: Array = []
var ev_blocked := 0
var ev_card_boss := false
var _floor_queued := false
## v0.9 (#40): on this floor (an index; -1: never) the lift out waits for the game: walking onto it
## sets ev_exit_held instead of starting the next floor (the end of the run, then Overwerk by choice).
var exit_hold := -1
var ev_exit_held := false

## v0.3 floor bands (floor_cfg "floors", a cycle; Mark's playtest: "broken after 5 floors"): the
## band of the current floor and the difficulty scaling of floor_cfg "scale" for it. After the last
## band the cycle starts again, harder (floor_index keeps counting).
var band := {}
var hp_mult := 1.0
## v0.5 (Mark's playtest of v0.4: "een room met enemies in 5 seconden klaar ... een champion (zoals
## de duo's) in een max 20 seconden en een baas max 30 ... vanaf floor 10 ... de duo en bosses
## veel te HP-rich"): every enemy's hit points times hp_base (floors.json scale.hp_base), and
## bosses and boss-type champions (the managers' meeting, the duos of Greats, summoned bosses) grow
## with hp_mult to the power big_hp instead of hp_mult itself, so the deep floors' bosses and duos
## stop being sponges.
var hp_base := 1.0
var big_hp := 1.0
## The balance file's hit-point factor for this floor (Tuning.floor_hp), on bosses too.
var floor_hp_scale := 1.0
var speed_mult := 1.0
## v0.7 movement items (ItemSchema.MOVEMENT_KEYS; Mark's playtest of v0.6: "rollerblades,
## skateboards, items om sneller te worden, maar chaos, mayhem"). `move_cfg` holds the carried
## items' movement, the largest value per key; empty means the player moves exactly as before.
## A ram needs more speed than plain walking (the balance file's base speed, not the items'), so
## walking into a colleague still hurts; ramming one keeps its contact off you for RAM_SAFE (a
## boss or champion never: it does not budge, and the player bounces off).
const RAM_MIN_SPEED := 1.15
const RAM_COOLDOWN := 0.4
const RAM_SAFE := 0.4
const RAM_CHAIN_SHARE := 0.5
const RAM_CHAIN_DEPTH := 3
const ALARM_SECONDS := 6.0
const ALARM_SLIDE := 0.93
const ALARM_PANIC := 1.25
const MAX_VELOCITY := 3.0
var move_cfg := {}
var player_vel := Vector2.ZERO
var daze := 0.0
var alarm_meter := 0.0
var alarm_left := 0.0
var rush_left := 0.0
var crash_left := 0.0
var charge_left := 0.0
var _rush := {}
var _charge := {}
var _charge_dir := Vector2.RIGHT
var _last_dir := Vector2.RIGHT
var _rammed := {}
## Per tick for the game: where something was rammed, the fire alarm went off, a crash ("wall": the
## player hit a wall at speed; "rush": the deploy juice wore off).
var ev_rams: Array = []
## v0.7 room events (floors.json band "events": {"chance", "list": [{"id", "speed", "wave",
## "alarm", "budget"}]}): a normal room may hold one on its first visit, drawn from its own seeded
## generator (RngStreams.stream_seed of the code, floor and room), so no other stream moves. speed:
## the room's colleagues walk faster; wave: more of them (the extra ones from the mirrored spots);
## alarm: the sprinklers go off as you come in; budget: the room pays that much more.
var room_event := {}
var ev_event := ""
var ev_alarm := false
var ev_crash := ""
## v0.8 rule tags (an item's tags "rule:<word>", data only): borrow_once (the Borrow Checker: one
## item per room; a second pedestal or chest in the same room stays shut), hosts (the hosts file:
## once per floor a hit that would put the player down sends the player back to the last room
## visited instead, with half a heart). `ev_borrow`: a pickup the rule refused this tick;
## `ev_hosts`: the hosts file just fired.
var rules := {}
var _borrowed_room := -1
var _prev_room := -1
var _hosts_floor := -1
var _hosts_to := -1
var ev_borrow := false
var ev_hosts := false
## v0.8 turrets (the active effect "turret", tray 2's paper jam): [position, seconds left,
## cooldown, the active item's numbers]. They stay where they were put and go with the room.
var turrets: Array = []
## v0.8 bookkeeping for the game's achievements, never read by the simulation: the reactions
## that went off this tick ("<a>_<b>", the reaction table's statuses).
var ev_reactions: Array = []
## v0.7: the balance file's enemy shot speed and fire rate on this floor (Tuning).
var shot_speed_mult := 1.0
var fire_rate_mult := 1.0
## v0.4 (Mark's playtest of 5 Dec 2026: "the game is broken (overpowered after floor 5) ... during
## the 2nd run you one-shot every room"): the quarter of the current floor (0: the first, the
## office; 1: the climb towards space; 2 and up: overtime) and the enemies' damage factor (an
## integer: hits stay whole half-hearts), both from floor_cfg "scale" (docs/reference/tuning.md).
var quarter := 0
var damage_mult := 1
## v0.3 Token Spend (spec §9): every possessed enemy alive in the room bills tokens per second
## (enemy type `tokens`, default 1) at floor_cfg "token_rate" euro per token; the final band's
## boss grows with the bill (floor_cfg "invoice_hp" per euro, at most "invoice_cap").
var invoice := 0.0
var token_rate := 0.0
## v0.3 levels (config "levels"; Mark: "start slow and underpowered, by floor 3 you got a build"):
## freed colleagues give xp (enemy type `xp`, default 1); each level draws a perk (a stat change)
## from the levels stream. `start` (stats) weakens the starting character. Empty: no levels.
var level_cfg := {}
var level := 1
var xp := 0
var xp_next := 0
var perks: Array[ItemDef] = []
var _start_item: ItemDef = null
## v0.9 playable characters (config "character_stats"): the character's stats as a hidden item.
var _char_item: ItemDef = null
## Perk ids gained this tick (the game announces them), the note read this tick ([kind, text] or
## empty) and the final band's boss freed this tick.
var ev_level_up: Array = []
var ev_note: Array = []
var ev_final := false
## Lore phase 4 (docs/plans/lore-q3.md §6.3): the last place a blind boss (`blind`, Azathoth)
## heard the player: every shot or swing outside a piper's pool (`pool`), a chime (`chime`), or
## after STILL_THERE s of quiet the player's own spot ("Are you still there?"). ev_heard: [spot,
## why] this tick ("shot", "chime", "still").
var heard_pos := Vector2(480, 380)
var heard_tick := -1
var ev_heard: Array = []
const STILL_THERE := 6.0
## Lore phase 4: the dashboard tiles orbiting a boss with an arena `tiles` (their angle; they stop
## shots both ways) and the finale (a boss with `finale`: freed, it leaves the power switch:
## finale_left s of holding `use` in reach, then ev_power_off and the ending).
var tile_angle := 0.0
var finale_on := false
var finale_pos := Vector2.ZERO
var finale_left := 0.0
var hold_use := false
var ev_power_off := false
## Computers set off by a burst: [tick, obstacle index], in the order they were set off.
var _chain: Array = []
## Lore phase 2 (docs/plans/lore-q3.md §4; data-driven, the Core names no theme): the floor's
## computer kinds as the Core reads them ([weight, note, count, chance, pulse?]; a kind with a
## `pulse` {every, charge, count, speed, shape} charges for `charge` s and lets off a ring of
## shots every `every` s while it stands), the band's floor vents {every, rattle, gust, push,
## reach, width}, and the tick the room was entered (the pulses and vents keep time from it).
var lab_kinds: Array = []
var vents_cfg: Dictionary = {}
var _room_tick0 := 0
## Per breakable obstacle index whose pulse is charging this tick (the game shows the bright
## coil); the ring is let off when the charge ends.
var pulse_charging: Dictionary = {}
## Lore phase 2 tethers (an enemy type's `tether` {snap, damage, width}): pairs of enemy ids
## tied together, the ids whose tie tore for good, and this tick's pairs as pool indices [a, b]
## for the game to draw (enemy ids: resolve with enemies.slot_of, the pool compacts after kills).
var _tether_of: Dictionary = {}
var _tether_torn: Dictionary = {}
## The tick each tie formed (a tie hurts only a second after it formed).
var _tether_since: Dictionary = {}
var tether_pairs: Array = []

## v0.4 infighting (Mark's playtest of 5 Dec 2026: "role types die elkaar niet mogen"): two
## enemies whose types are rivals shove each other when they bump into each other: pushed apart
## INFIGHT_PUSH units each, stunned INFIGHT_STUN s, and each loses INFIGHT_SHARE of its maximum hit
## points (never the last one: infighting frees nobody, the player does). Then INFIGHT_COOLDOWN s
## before that enemy shoves again. ev_infights: [midpoint, type a, type b, id a, id b] (the game
## shows a bubble and a spark).
const INFIGHT_PUSH := 14.0
const INFIGHT_STUN := 0.3
const INFIGHT_SHARE := 0.06
const INFIGHT_COOLDOWN := 2.5
var _rivals := {}
## v0.4 diminishing returns on items (Mark: "overpowered after floor 5"): see set_items. Children
## of a hit (split, chain, bursts) also carry CHILD_DAMP of their parent's damage per generation
## on top of what their module gives them: the recursive cascades were most of the damage from
## floor 5 on (docs/reference/tuning.md).
## The most enemies a wave may hold, whatever the quarter (EnemyPool holds 64; spec §11 counts
## on 40 on screen).
const WAVE_MAX := 40
## v0.15p: the most colleagues an ordinary room starts with (floors.json scale `room_max`).
var room_max := WAVE_MAX
const SPREAD_REACH := 140.0
const SPREAD_COOLDOWN := 0.5
var _spread_tick := {}
var _spread_from_tick := {}
## The defaults of Tuning.stack_free and Tuning.stack_damp (the balance file may change them).
const STACK_FREE := 3
const STACK_DAMP := 0.92
const CHILD_DAMP := 0.8
var stack_factor := 1.0
var _infight_tick := {}
var ev_infights: Array = []
var infights_total := 0

## Per-tick events for the renderer, cleared at the start of each tick.
var ev_defeated: Array = []
var ev_explosions: Array = []
var ev_fired := 0
## v0.2 events for the game (cleared every tick): pickups taken ([kind, ItemDef or null, pos]),
## the lore index read at a terminal (-1: none), chests opened ([variant, ItemDef or null, pos]),
## screens broken (centres), a room entered, a new floor, enemies summoned.
var ev_pickups: Array = []
var ev_read := -1
var ev_opened: Array = []
var ev_broken: Array = []
var ev_room := false
var ev_floor := false
## v0.4: a congregation lore room was entered for the first time this tick.
var ev_lore_room := false
var ev_summoned := 0
## v0.10 boss moves this tick: [kind, position, radius] with kind "slam" (the blast of a slam, its
## radius), "wall" (a dash that ran into a wall) or "start" (a dash or bounce leaving its windup).
var ev_moves: Array = []
## v0.11 tactical enemies (Mark, 15 Dec 2026: "we missen het tactisch element"): this tick's tells
## ([type, position, kind]: an enemy started a windup, the game plays its type's tell sound), the
## player's shots a raised shield stopped ([position]) and the enemies a player shot hit
## ([type, position], at most HIT_EVENTS a tick: the game plays the type's hit sound).
## v0.14: [type, position, tell kind, enemy id, attack index (-1 for a phase change)], so the
## game can put a line in the attacker's mouth (BARK_<ID>_ATTACK_n, BARK_<ID>_<ATTACK>_n).
var ev_tells: Array = []
## v0.17 round 6: [type, position, tell kind] of every windup that released this tick.
var ev_strikes: Array = []
## v0.12 the tentacle arm's lash this tick: [from, to, what ("enemy", "pickup", "miss"), enemy id].
var ev_lash: Array = []
## v0.14 smarter colleagues (CoreSim AI section below): [pos, sidestep dir] per dodge this tick.
var ev_dodges: Array = []
## v0.12 the tentacle arm (an item's `lash`, ItemSchema): reach in units, cooldown in seconds, how
## long a lashed colleague is held, the share of the way it is pulled in, the damage as a share of
## a shot. Empty: no lash. The use button lashes when nothing else is in reach to use.
var lash_cfg := {}
var lash_cd := 0.0
## v0.13 the melee swing, the charged beam and the hunt of the carried items (ItemSchema
## SWING_KEYS, BEAM_KEYS, HUNT_KEYS; empty: none), and their state.
var swing_cfg := {}
## v0.16 melee: the carried swings' statuses, the second half of a twin swing (tick, direction,
## half-arc), the parry window (s left, direction, reach, half-arc), the charge of a held swing
## and the spin's slow walk (s left).
var swing_statuses: Array = []
## Twin swings' second halves still to come: [tick, direction, half-arc, swing number] (a queue:
## a fast swing never cancels the half of the one before; agy's review).
var _twin_queue: Array = []
var _parry_left := 0.0
var _parry_dir := Vector2.RIGHT
var _parry_reach := 0.0
var _parry_half := 0.0
var _hold_t := 0.0
var _spin_left := 0.0
var ev_parries: Array = []
var beam_cfg := {}
var hunt_cfg := {}
## The beam: s of firing banked towards the next beam, s left of the live one, its direction.
var beam_charge := 0.0
var beam_left := 0.0
var beam_dir := Vector2.RIGHT
## The hunt: colleagues freed in the streak, and the tick of the last one.
var hunt_stacks := 0
var hunt_last := -100000
## The release (active effect): s left, its numbers, and the blade waves in flight
## ([pos, dir, s left, {enemy id: true}]).
var release_left := 0.0
var release_cfg := {}
var blades: Array = []
var _blade_cd := 0.0
const BLADE_GAP := 0.3
const BLADE_LIFE := 1.1
const BLADE_SPEED := 300.0
## v0.14 a swing's crescent: its radius and speed (its damage comes with it).
const WAVE_RADIUS := 34.0
const WAVE_SPEED := 340.0
## This tick's swings: [from, angle (radians), reach, arc (radians)].
var ev_swings: Array = []
## v0.15 the starting kits' moves this tick (game/fx_view.gd draws them): ["dash", from, to],
## ["shock", centre, radius], ["whip", from, to], ["chain", from, to].
var ev_kit: Array = []
## v0.15 the Desk Hop: s untouchable after a hop (at most half its cooldown), and how close a colleague's body must come to
## the hopping body to be hit.
const DASH_IFRAMES := 0.15
const DASH_PAD := 6.0
## v0.15 how far a shockwave knocks a colleague out.
const SHOCK_KNOCK := 30.0
## v0.14 the Super Senior (Mark, 17 Dec 2026: "WHERE ARE MY MELEE and ANIME attacks? We need a
## [release]-style power-up and a super senior (and super senior 2, 3, super senior god, super
## senior god super)"): freed colleagues fill a meter (a colleague 1, a boss `boss_points`, up to
## `need`); the power button with the meter full transforms the player for the tier's `time` s.
## Each transformation of a run reaches the next tier. Numbers in the levels config's `senior`
## (themes: levels.json), the Core never reads a name. See _transform and _update_senior.
var senior_cfg := {}
var senior_meter := 0.0
## The active tier (1-based), 0 when not transformed.
var senior_tier := 0
var senior_left := 0.0
## The whole time of the running transformation (the HUD's countdown).
var senior_time := 0.0
## Transformations so far this run.
var senior_count := 0
## The tier transformed into this tick (0: none).
var ev_senior := 0
## v0.15b legendary items (ItemDef.legendary, ItemSchema.LEGENDARY_KEYS): drawn once at the start
## of a run from the "legendary" stream: floor index -> [[ItemDef, "treasure" or "boss"], ...].
var legendary_plan := {}
## Pickup.group of a legendary pedestal: this plus the room id (never a room's own offer group).
const LEGENDARY_GROUP := 100000
var _senior_item := {}
var _power_prev := false
## v0.14 swings so far (every `wave`-th sends a crescent).
var _swing_count := 0
## v0.14 the Local Model (item block `bill`): the share of the token rate and of the bill's boss
## boost that stays (1: as before).
var bill_cfg := {}
## v0.14 the tentacle's own strikes (lash `strike`).
var lash_strike_cd := 0.0
## The tick a beam started (the game's flash and sound), else false.
var ev_beam := false
var ev_shield_blocks: Array = []
var ev_hits: Array = []
const HIT_EVENTS := 8
var _shields: Array[int] = []
var _shield_normal := Vector2.ZERO
## v0.10 the rubber duck (rule "duck"): the hit it just listened away.
var ev_duck := false
var _duck_floor := -1
## v0.10 the transformations the carried items completed (see _update_transforms).
var transforms: Array[ItemDef] = []
## Bumped whenever pickups or the room's furniture change (the game redraws its objects).
var objects_version := 0
## Counters for tests, the fuzzer and the HUD.
var defeated_total := 0
var hits_taken := 0
## The enemy type (index into enemy_defs) behind the last hit that landed, -1 before any: who
## got the player (bookkeeping for the game's achievements; never read by the simulation).
var last_hit_by := -1
var events_this_tick := 0
## True for the rest of a tick that hit EVENT_BUDGET (reset every tick); budget_ticks counts them.
var budget_exceeded := false
var budget_ticks := 0
## Damage values that were NaN or infinite (a bug in a module or item; check_invariants reports it).
var nonfinite_damage := 0
## Set when a module moved enemies during the projectile pass (knockback): the grid is rebuilt
## before the next collision query.
var grid_dirty := false
var last_damage_tick := 0
var max_live_projectiles := 0

## Stats used per spawn, cached by set_items().
var _damage := 0.0
var _range_px := 0.0
var _child_range_px := 0.0
var _shot_speed_px := 0.0
var _hit := HitCtx.new()
var _query := PackedInt32Array()
var _kills: Array[KillCtx] = []
var _explosions_this_tick := 0
var _hit_modules_this_tick := 0
## Hits whose onHit modules were skipped past the cap (tests and reports).
var capped_hits := 0
## Merged explosions past the cap: cell -> [centre, radius, damage, depth].
var _pending_blasts := {}
## Explosions merged past the cap (tests and the fuzzer's report).
var merged_explosions := 0

## v0.16 statuses 2.0 (docs/plans/v0.16.md §5, Mark 21 Dec 2026: "Monday morning (demotivation is
## slow), Weekend (hyped) etc. Toxic environment (poison effects)"). The player's own statuses:
## seconds left and stacks per status index (StatusTable), kept apart from the enemy pool; their
## factors this tick (p_move, p_fire, p_swing, p_taken, p_spread) come last, after the soft knees.
var p_status := PackedFloat32Array()
var p_stacks := PackedByteArray()
var p_move := 1.0
var p_fire := 1.0
var p_swing := 1.0
var p_taken := 1.0
var p_spread := 0.0
var _p_heart := 0.0
## The carried items' status rules (ItemDef.status_mods merged): immune (status index -> true),
## enemy_time / self_time (index -> duration factor), zone_fire (index -> fire-rate factor while
## the player stands in a zone of that status).
var status_mods := {}
## The carried items' triggers (ItemDef.triggers), each a Dictionary with `on` and its numbers.
var triggers: Array = []
var _streak: Array[int] = []
var _streak_window := 0
var _streak_fired := {}
var _below_cd := 0.0
## v0.16 zones: a patch on the floor that puts its status on whoever stands in it every `every` s
## (docs/plans/v0.16.md §2.3): [pos, radius, seconds left, every, s to the next, status index,
## stacks, lure (1: colleagues with the lure status walk to it), side (0: the player's, it touches
## colleagues; 1: an enemy's, it touches the player), depth]. At most MAX_ZONES; above that a new
## zone merges into the nearest one of its status (like the 600-projectile rule).
const MAX_ZONES := 16
var zones: Array = []
var merged_zones := 0
var _dot := false
var _melee := false
var _jumping := false
## Statuses whose enemy leaves a zone when freed (StatusTable.on_freed not empty).
var _freed_ks := PackedInt32Array()
## v0.16 events for the game: statuses that landed on the player this tick, attacks that jammed
## (positions), zones made this tick.
var ev_p_status: Array = []
var ev_jams: Array = []
var ev_zones: Array = []


## config: seed (String), items (Array[ItemDef]), enemy_defs (Array of Dictionary),
## wave_sizes (Array of int), god_mode (bool), statuses (StatusTable, default core table),
## room_templates (Array of Dictionary, see RoomLayout).
func _init(config: Dictionary) -> void:
	rng = RngStreams.new(config.get("seed", "AAAAAAAA"))
	statuses = config.get("statuses", null)
	if statuses == null:
		statuses = StatusTable.load_default()
	enemies = EnemyPool.new(statuses.count())
	p_status.resize(statuses.count())
	p_stacks.resize(statuses.count())
	for k in statuses.count():
		if not statuses.on_freed[k].is_empty():
			_freed_ks.append(k)
	enemy_defs = config.get("enemy_defs", [])
	# v0.4 rivals: enemy type `rivalTypes` (type indices; the theme turns its ids into them).
	for t in enemy_defs.size():
		for r in enemy_defs[t].get("rivalTypes", []):
			_rivals[t * 1024 + int(r)] = true
			_rivals[int(r) * 1024 + t] = true
	wave_sizes = config.get("wave_sizes", wave_sizes)
	room_templates = config.get("room_templates", [])
	band_templates = config.get("band_templates", [])
	god_mode = config.get("god_mode", false)
	var items: Array[ItemDef] = []
	items.assign(config.get("items", []))
	held = items.duplicate()
	level_cfg = config.get("levels", {})
	senior_cfg = level_cfg.get("senior", {})
	if not level_cfg.is_empty():
		_start_item = ItemDef.from_dict({"id": "level_start", "stats": level_cfg.get("start", {})})
		xp_next = _xp_for(1)
	var char_stats: Dictionary = config.get("character_stats", {})
	if not char_stats.is_empty():
		_char_item = ItemDef.from_dict({"id": "character", "stats": char_stats})
	# v0.10: the pool before the first build, so a start build can complete a transformation (and
	# endless mode has one too; only floor mode draws offers from it).
	item_pool.assign(config.get("item_pool", []))
	set_items(_with_perks(held))
	for it in items:
		if not it.active.is_empty():
			active_item = it
			active_charges = int(it.active.get("charges", 1))
	# v0.5 (Mark: "Rechtermuisknop is nu altijd het onboarding item? die moet breder"): a run may
	# start with one active item drawn from `start_actives` (the loot stream), so the card button
	# differs from run to run from the first room.
	var starts: Array = config.get("start_actives", [])
	if active_item == null and not starts.is_empty():
		give_item(starts[rng.loot.randi_range(0, starts.size() - 1)])
	player_hp = stats.get_stat("health")
	player_backup = 0.0
	_shield_granted = 0.0
	_grant_shield_stat()
	floor_mode = config.get("floor", false)
	if floor_mode:
		floor_cfg = config.get("floor_cfg", {})
		token_rate = float(floor_cfg.get("token_rate", 0.0))
		_plan_legendaries()
		start_floor(0)
	else:
		start_room(0)


## Rebuilds stats and modules from the carried items (pickup order). Projectiles already in
## flight keep their counters; new ones get the new modules.
func set_items(items: Array[ItemDef]) -> void:
	var old_max := stats.get_stat("health") if stats != null else -1.0
	items = _rotated(items)
	build = Build.new(items)
	stats = build.stats
	# v0.4 diminishing returns on stacking weapon items: past the first STACK_FREE items with
	# modules, every further one keeps its module but takes STACK_DAMP off the damage of every
	# player hit (shots, children, familiars), so fifteen weapons stop multiplying forever.
	var weapons := 0
	for it in items:
		if not it.modules.is_empty():
			weapons += 1
	stack_factor = pow(Tuning.stack_damp, maxi(weapons - Tuning.stack_free, 0))
	_damage = stats.get_stat("damage") * stack_factor
	# v0.5: a band quirk may lengthen the range (thin air above the clouds).
	_range_px = stats.get_stat("range") * (quirk("range") if floor_mode else 1.0)
	_child_range_px = _range_px * ProjectileManager.CHILD_RANGE
	_shot_speed_px = stats.get_stat("shotSpeed") * Tuning.shot_speed_px
	_sync_familiars(items)
	rules = {}
	for it in items:
		for tag in it.tags:
			if tag.begins_with("rule:"):
				rules[tag.substr(5)] = true
	move_cfg = {}
	for it in items:
		for k in it.movement:
			move_cfg[k] = maxf(float(move_cfg.get(k, 0.0)), float(it.movement[k]))
	# v0.12 the lash: the best of each number over the carried items; a second copy reaches
	# LASH_STACK further.
	lash_cfg = {}
	var lashes := 0
	for it in items:
		if it.lash.is_empty():
			continue
		lashes += 1
		for k in it.lash:
			var v := float(it.lash[k])
			lash_cfg[k] = minf(float(lash_cfg.get(k, v)), v) if k == "cooldown" or k == "auto" or k == "strike" else maxf(float(lash_cfg.get(k, 0.0)), v)
	if lashes > 1:
		lash_cfg["reach"] = float(lash_cfg.get("reach", LASH_REACH)) + LASH_STACK * (lashes - 1)
	# v0.13: the best of each number (the shortest swing time and beam charge).
	swing_cfg = _best_of(items, "swing", ["rate"])
	var _no_hold := false
	# v0.14 `wave` is "every n-th swing": the most often wins (the smallest above 0).
	for it in items:
		var w := float(it.swing.get("wave", 0.0))
		if w > 0.0:
			swing_cfg["wave"] = minf(float(swing_cfg.get("wave", w)), w) if float(swing_cfg.get("wave", 0.0)) > 0.0 else w
		# v0.15 `shock` is "every n-th swing" too; `targets` narrows only while every carried
		# swing narrows (a whip plus a wide chop hits all in the chop's arc).
		var sh := float(it.swing.get("shock", 0.0))
		if sh > 0.0:
			swing_cfg["shock"] = minf(float(swing_cfg.get("shock", sh)), sh) if float(swing_cfg.get("shock", 0.0)) > 0.0 else sh
		if not it.swing.is_empty() and float(it.swing.get("targets", 0.0)) <= 0.0:
			swing_cfg.erase("targets")
		# The same for the Desk Hop: carried with an ordinary weapon, the weapon swings.
		if not it.swing.is_empty() and float(it.swing.get("dash", 0.0)) <= 0.0:
			swing_cfg.erase("dash")
		# v0.16 the melee families (docs/plans/v0.16.md §2.2): `combo` and `status_every` are
		# "every n-th swing" (the most often wins); `hold` (charge before the swing) only while
		# every carried swing holds, so a flip chart never slows your stapler down.
		for key in ["combo", "status_every", "twin", "hold"]:
			var n := float(it.swing.get(key, 0.0))
			if n > 0.0:
				swing_cfg[key] = minf(float(swing_cfg.get(key, n)), n)
		if not it.swing.is_empty() and float(it.swing.get("hold", 0.0)) <= 0.0:
			_no_hold = true
		# A thrust's pierce narrows (to the pierce + 1 nearest), so like `targets` only while every
		# carried swing pierces.
		if not it.swing.is_empty() and float(it.swing.get("pierce", 0.0)) <= 0.0:
			swing_cfg.erase("pierce")
	if _no_hold:
		swing_cfg.erase("hold")
	# v0.16 each carried swing's own status: [status index, chance, seconds, every n-th swing].
	swing_statuses = []
	for it in items:
		if it.swing.has("status"):
			var sk := statuses.index_of(str(it.swing["status"]))
			if sk >= 0:
				swing_statuses.append([sk, float(it.swing.get("status_chance", 1.0)), float(it.swing.get("status_time", 0.0)),
					int(it.swing.get("status_every", 0.0))])
	# v0.16 triggers and status rules (docs/plans/v0.16.md §2.3, §5).
	triggers = []
	status_mods = {"immune": {}, "enemy_time": {}, "self_time": {}, "zone_fire": {}}
	_streak_window = 0
	for it in items:
		for t in it.triggers:
			triggers.append(t)
			if str(t.get("on", "")) == "streak":
				_streak_window = maxi(_streak_window, int(float(t.get("window", 3.0)) * TICKS_PER_SECOND))
		for sid in it.status_mods.get("immune", []):
			status_mods["immune"][statuses.index_of(str(sid))] = true
		for key in ["enemy_time", "self_time", "zone_fire"]:
			var src: Dictionary = it.status_mods.get({"enemy_time": "enemyTime", "self_time": "selfTime", "zone_fire": "zoneFire"}[key], {})
			for sid in src:
				var k := statuses.index_of(str(sid))
				if k >= 0:
					status_mods[key][k] = float(status_mods[key].get(k, 1.0)) * float(src[sid])
	beam_cfg = _best_of(items, "beam", ["charge"])
	hunt_cfg = _best_of(items, "hunt", [])
	bill_cfg = _best_of(items, "bill", ["rate", "boss"])
	_senior_item = _best_of(items, "senior", [])
	if hunt_cfg.is_empty():
		hunt_stacks = 0
	var new_max := stats.get_stat("health")
	if old_max > 0.0 and new_max > old_max:
		player_hp += new_max - old_max
	player_hp = minf(player_hp, new_max)
	_grant_shield_stat()


## v0.17 the items' `shield` stat (the umbrella): each point that comes in is a backup heart.
func _grant_shield_stat() -> void:
	var have := floorf(stats.get_stat("shield"))
	if have > _shield_granted:
		add_backup((have - _shield_granted) * BACKUP_PER)
		_shield_granted = have


## v0.17 backup hearts in, up to MAX_BACKUP half-hearts. False when there was no room.
func add_backup(halves: float) -> bool:
	if player_backup >= MAX_BACKUP:
		return false
	player_backup = minf(player_backup + halves, MAX_BACKUP)
	return true


## v0.17 Overwerkt / Overworked (docs/plans/v0.17.md §5.3; Mark's defaults VAST and ALLE-SLECHTE):
## every bad status on the player (statuses.json `player.locksHeart`) holds the rightmost red heart
## container that is not held yet, for as long as it lasts: no heal reaches it, and it keeps the
## fill it had (a lock never costs health by itself). The number of held containers.
func locked_hearts() -> int:
	var n := 0
	for k in p_status.size():
		if p_status[k] > 0.0 and statuses.player_value(k, "locksHeart", 0.0) > 0.0:
			n += 1
	return mini(n, int(ceilf(stats.get_stat("health") / 2.0)))


## v0.17 the highest a heal may bring the red hearts to: the free containers (never below what
## the player has: a held heart keeps its fill).
func heal_cap() -> float:
	var top := stats.get_stat("health") - 2.0 * locked_hearts()
	return maxf(top, minf(player_hp, stats.get_stat("health")))


## v0.17 every heal of the player goes through here: coffee (`clears`) first clears Monday, so the
## heart that status held is free and heals too; then up to heal_cap(). The half-hearts gained.
## v0.17 true when a heal would do something: a free heart to fill, or Monday to clear (that frees
## a held heart that has room).
func can_heal() -> bool:
	if player_hp >= stats.get_stat("health"):
		return false
	var mk := statuses.index_of("monday")
	return player_hp < heal_cap() or (mk >= 0 and p_status[mk] > 0.0)


func heal_player(amount: float, clears := true) -> float:
	if clears:
		_coffee()
	var before := player_hp
	player_hp = maxf(player_hp, minf(player_hp + amount, heal_cap()))
	return player_hp - before


## v0.13 one block (swing, beam, hunt) over the carried items: per number the largest, or the
## smallest for the keys in `lowest`.
func _best_of(items: Array[ItemDef], block: String, lowest: Array) -> Dictionary:
	var out := {}
	for it in items:
		var b: Dictionary = it.get(block)
		for k in b:
			# v0.16 a swing's `status` is a status id, not a number (CoreSim.swing_statuses).
			if b[k] is String:
				continue
			var v := float(b[k])
			out[k] = (minf(float(out.get(k, v)), v) if k in lowest else maxf(float(out.get(k, v)), v))
	return out


## v0.7: a new room starts still: no slide through the door, no charge, the alarm stays behind.
func _reset_motion() -> void:
	zones.clear()
	_twin_queue.clear()
	_parry_left = 0.0
	_spin_left = 0.0
	_hold_t = 0.0
	player_vel = Vector2.ZERO
	charge_left = 0.0
	alarm_left = 0.0
	alarm_meter = 0.0
	daze = 0.0
	_rammed.clear()


func start_room(index: int, entry_door: int = -1) -> void:
	room_index = index
	turrets.clear()
	_reset_motion()
	room = RoomLayout.generate(rng.layout, index, ordinary_types(), wave_sizes, _plain_templates())
	proj.clear()
	eshots.clear()
	_volleys.clear()
	blades.clear()
	beam_left = 0.0
	enemies.clear()
	_kills.clear()
	_infight_tick.clear()
	_spread_tick.clear()
	_spread_from_tick.clear()
	_ai_reset()
	player_pos = Vector2(room.player_start)
	if entry_door >= 0:
		var d := Vector2(room.doors[(entry_door + 2) % 4].get_center())
		player_pos = d + (Vector2(room.player_start) - d).normalized() * 42.0
		# Lore round 3: in a hall larger than the screen a door may open behind the boss's bulk;
		# then the player comes in at the hall's own start spot.
		if room.screen.size != RoomLayout.SCREEN.size and not room.is_open(player_pos):
			player_pos = Vector2(room.player_start)
	wave = 0
	wave_timer = 0.0
	doors_open = false
	exit_door = -1
	room_cleared_tick = -1
	last_damage_tick = tick
	_reset_followers()
	if not enemy_defs.is_empty():
		_spawn_wave(0)


## Ordinary enemy types lead enemy_defs; bosses (`boss: true`) come after them and never join a
## wave (v0.2).
func ordinary_types() -> int:
	var n := 0
	while n < enemy_defs.size() and not enemy_defs[n].get("boss", false):
		n += 1
	return n


func next_room() -> void:
	if floor_mode:
		var n := floor.neighbour(room_id, exit_door)
		if n >= 0:
			enter_room(n, exit_door)
		else:
			exit_door = -1
		return
	start_room(room_index + 1, exit_door)


## A new floor (v0.2): its rooms, offers and rewards drawn now (FloorMap), the player in its start
## room. The weapons and passive items on offer leave out what the player already carries.
func start_floor(index: int) -> void:
	floor_index = index
	_prev_room = -1
	var pools := floor_pools()
	var weapons: Array[ItemDef] = pools[0]
	var passives: Array[ItemDef] = pools[1]
	var cfg := floor_cfg.duplicate()
	cfg["wave_sizes"] = wave_sizes
	cfg["room_templates"] = _plain_templates()
	cfg["weapons"] = weapons
	cfg["passives"] = passives
	_apply_band(index, cfg)
	if not cfg.has("enemy_types"):
		cfg["enemy_types"] = ordinary_types()
	if not cfg.has("boss_types"):
		var bosses := []
		for k in enemy_defs.size():
			if enemy_defs[k].get("boss", false):
				bosses.append(k)
		cfg["boss_types"] = bosses
	set_items(_with_perks(held))
	cfg["avoid_bosses"] = bosses_seen.duplicate()
	lab_kinds = cfg.get("computers", [])
	vents_cfg = cfg.get("vents", {})
	floor = FloorMap.generate(rng, index, cfg)
	_apply_arena()
	_place_legendaries(index)
	bosses_seen.append_array(floor.bosses)
	quest_left = -1
	quest_rewarded = false
	if active_item != null and active_item.active.get("per_floor", false):
		active_charges = int(active_item.active.get("charges", 1))
	ev_floor = true
	enter_room(floor.start_id(), -1)
	# (After entering: the previous floor's last room is not a room of this floor.)
	_prev_room = -1


## v0.15b (design v0.15 topic 1, option A: a legendary item gives the Super Senior bar): every
## legendary item of the pool, in id order, draws chance, floor and room from the
## run's "legendary" stream, always all three numbers, so one item's result never moves another's.
func _plan_legendaries() -> void:
	legendary_plan.clear()
	var list: Array[ItemDef] = []
	for it in item_pool:
		if not it.legendary.is_empty():
			list.append(it)
	list.sort_custom(func(a, b): return a.id < b.id)
	for it in list:
		var lg := it.legendary
		var roll := rng.legendary.randf()
		var lo := maxi(int(lg.get("from_floor", 1.0)) - 1, 0)
		var hi := maxi(int(lg.get("to_floor", float(lo + 1))) - 1, lo)
		var at := rng.legendary.randi_range(lo, hi)
		var boss := rng.legendary.randf() < float(lg.get("boss", 0.0))
		if roll < float(lg.get("chance", 0.0)):
			if not legendary_plan.has(at):
				legendary_plan[at] = []
			legendary_plan[at].append([it, "boss" if boss else "treasure"])


## Puts the legendary item planned for floor `index` in its room (the treasure room or the boss
## room, as planned; the other one when that is missing or taken). Not when the player has it.
func _place_legendaries(index: int) -> void:
	for entry in legendary_plan.get(index, []):
		var it: ItemDef = entry[0]
		if holds(it.id):
			continue
		var target: FloorMap.Room = null
		for kind in [entry[1], "boss" if entry[1] == "treasure" else "treasure"]:
			for r in floor.rooms:
				if r.kind == kind and r.legendary == null:
					target = r
					break
			if target != null:
				break
		if target != null:
			target.legendary = it


## True when the player carries an item with this id.
func holds(id: String) -> bool:
	for h in held:
		if h.id == id:
			return true
	return false


## The weapons and chest items a new floor may offer: [weapons, passives]. Items the player holds
## are left out, except familiars (v0.3), which may come again until MAX_FAMILIARS are out.
func floor_pools() -> Array:
	var held_ids := {}
	for it in held:
		held_ids[it.id] = true
	var weapons: Array[ItemDef] = []
	var passives: Array[ItemDef] = []
	for it in item_pool:
		# v0.3 (Mark: "Can I have more than 1 familiar? (we should)"): a familiar you have can
		# come again, up to MAX_FAMILIARS; other items only once.
		if (held_ids.has(it.id) and it.familiar.is_empty()) or (not it.familiar.is_empty() and familiars.size() >= MAX_FAMILIARS):
			continue
		if "treasure" in it.pools:
			weapons.append(it)
		elif "chest" in it.pools:
			passives.append(it)
	return [weapons, passives]


## v0.3: the band of floor `index` (floor_cfg "floors") and its scaling (floor_cfg "scale"). The
## band gives the floor its enemy types, bosses, elite rooms, screens and notes (FloorMap).
## v0.4: a band may name its `quarter` (1, 2, ...); after the last band the run goes on in
## overtime: the bands from floor_cfg "loop_from" to the end again, one quarter harder per round
## (v0.3 data without quarters: the whole list repeats, a quarter per round, as before).
## Scaling per floor i and quarter q: hit points (1 + hp i) x (1 + hp_growth)^(i - growth_from, at
## least 0) x cycle_hp^q,
## speed 1 + speed i (at most speed_cap) x cycle_speed^q (at most speed_cap x cycle_speed),
## damage 1 + cycle_damage q, wave size + wave i (at most wave_cap) + cycle_wave q, elite chance
## + cycle_elite q (at most 0.6).
func _apply_band(index: int, cfg: Dictionary) -> void:
	var bands: Array = floor_cfg.get("floors", [])
	band = {}
	quarter = 0
	if not bands.is_empty():
		var n := bands.size()
		var last_q := int(bands[n - 1].get("quarter", 1)) - 1 if bands[n - 1].has("quarter") else 0
		if index < n:
			band = bands[index]
			quarter = int(band.get("quarter", 1)) - 1 if band.has("quarter") else 0
		else:
			var loop_from := clampi(int(floor_cfg.get("loop_from", 0)), 0, n - 1)
			var span := n - loop_from
			band = bands[loop_from + (index - n) % span]
			quarter = last_q + 1 + (index - n) / span
	var sc: Dictionary = floor_cfg.get("scale", {})
	hp_base = float(sc.get("hp_base", 1.0))
	big_hp = float(sc.get("big_hp", 1.0))
	floor_hp_scale = Tuning.per_floor(Tuning.floor_hp, index)
	var grown_floors := maxi(index - int(sc.get("growth_from", 0)), 0)
	hp_mult = (1.0 + float(sc.get("hp", 0.0)) * index) * pow(1.0 + float(sc.get("hp_growth", 0.0)), grown_floors) \
		* pow(float(sc.get("cycle_hp", 1.0)), quarter)
	var cap := float(sc.get("speed_cap", 1.0e9))
	var q_speed := pow(float(sc.get("cycle_speed", 1.0)), quarter)
	speed_mult = minf(minf(1.0 + float(sc.get("speed", 0.0)) * index, cap) * q_speed, cap * float(sc.get("cycle_speed", 1.0)))
	damage_mult = 1 + int(sc.get("cycle_damage", 0)) * quarter
	if sc.has("wave") and not wave_sizes.is_empty():
		var grown: Array = []
		for size in wave_sizes:
			# v0.5: wave_base shifts the start (smaller first rooms: "een room met enemies in 5
			# seconden klaar"), the growth per floor brings the waves back up.
			grown.append(maxi(mini(mini(int(size) + int(sc.get("wave_base", 0)) + int(float(sc["wave"]) * index), int(sc.get("wave_cap", 40))) + int(sc.get("cycle_wave", 0)) * quarter, WAVE_MAX), 1))
		cfg["wave_sizes"] = grown
	# Lore phase 2: a band may bring its own computer kinds and floor vents.
	for key in ["types", "boss_types", "boss_count", "screens", "notes", "quirk", "spawners", "squads", "computers", "vents", "desks"]:
		if band.has(key):
			cfg[key] = band[key]
	# Lore phase 4, round 4: a band's own room templates (`room_templates`: ids of rooms.json
	# templates marked with that `band`): the Hold Queue's lanes and waiting rows. Every other band
	# draws from the templates without a `band`, as before (the same list in the same order).
	if band.get("room_templates", null) is Array:
		var ids: Array = band["room_templates"]
		cfg["room_templates"] = band_templates.filter(func(t): return ids.has(str(t.get("id", ""))))
	# v0.5 band quirks (floors.json `quirk`): the enemies' speed, more or fewer computers.
	var q: Dictionary = band.get("quirk", {})
	speed_mult *= float(q.get("speed", 1.0))
	# v0.7: the balance file's tempo per floor (1.0 by default).
	speed_mult *= Tuning.per_floor(Tuning.floor_speed, index)
	shot_speed_mult = Tuning.per_floor(Tuning.floor_shot_speed, index)
	fire_rate_mult = maxf(Tuning.per_floor(Tuning.floor_fire_rate, index), 0.01)
	var wf := Tuning.per_floor(Tuning.floor_wave, index)
	if wf != 1.0 and cfg.has("wave_sizes"):
		cfg["wave_sizes"] = (cfg["wave_sizes"] as Array).map(func(n): return clampi(roundi(int(n) * wf), 1, WAVE_MAX))
	# v0.15p (Mark, 21 Dec 2026: "3 de norm, 8 max"): no ordinary room above `room_max`, whatever
	# the factors before it; a room event's extra wave and the spawners keep under it too.
	room_max = clampi(int(sc.get("room_max", WAVE_MAX)), 1, WAVE_MAX)
	if cfg.has("wave_sizes"):
		cfg["wave_sizes"] = (cfg["wave_sizes"] as Array).map(func(n): return mini(int(n), room_max))
	cfg["room_max"] = room_max
	if q.has("screens") and cfg.has("screens"):
		var sc0: Array = cfg["screens"]
		cfg["screens"] = [maxi(int(sc0[0]) + int(q["screens"]), 0), maxi(int(sc0[1]) + int(q["screens"]), 0)]
	if band.has("elite"):
		var e: Dictionary = band["elite"].duplicate()
		e["chance"] = minf((float(e.get("chance", 0.0)) + float(sc.get("cycle_elite", 0.0)) * quarter) * float(q.get("elite", 1.0)), 0.6)
		cfg["elite"] = e


## Enters room `id` of the floor through the door opposite `entry_door` (-1: the room's centre).
func enter_room(id: int, entry_door: int) -> void:
	var r := floor.room(id)
	if room_id != id:
		_prev_room = room_id
	room_id = id
	turrets.clear()
	room_index = floor_index * 64 + id
	room = r.layout
	proj.clear()
	eshots.clear()
	_volleys.clear()
	heard_pos = Vector2(room.screen.size.x / 2.0, 380)
	heard_tick = tick
	tile_angle = 0.0
	finale_on = false
	_anchors.clear()
	blades.clear()
	beam_left = 0.0
	enemies.clear()
	_kills.clear()
	_infight_tick.clear()
	_spread_tick.clear()
	_spread_from_tick.clear()
	_ai_reset()
	player_pos = Vector2(room.player_start)
	if entry_door >= 0:
		var d := Vector2(room.doors[(entry_door + 2) % 4].get_center())
		player_pos = d + (Vector2(room.player_start) - d).normalized() * 42.0
		# Lore round 3: in a hall larger than the screen a door may open behind the boss's bulk;
		# then the player comes in at the hall's own start spot.
		if room.screen.size != RoomLayout.SCREEN.size and not room.is_open(player_pos):
			player_pos = Vector2(room.player_start)
	wave = 0
	wave_timer = 0.0
	exit_door = -1
	room_cleared_tick = -1
	last_damage_tick = tick
	_reset_followers()
	_reset_motion()
	room_event = {}
	ev_room = true
	_chain.clear()
	_room_tick0 = tick
	pulse_charging.clear()
	_tether_of.clear()
	_tether_torn.clear()
	_tether_since.clear()
	tether_pairs.clear()
	room_usage = 0.0
	room_tokens = 0.0
	pickups = r.pickups
	if not r.visited:
		r.visited = true
		# v0.3: the room's notes become readable objects on the first visit.
		for n in r.notes:
			var np := Pickup.new()
			np.kind = "note"
			np.note = n[0]
			np.pos = n[1]
			np.text = n[2]
			np.obstacle = n[3]
			pickups.append(np)
		match r.kind:
			"start":
				r.cleared = true
			"treasure":
				r.cleared = true
				_put_offer(r)
			"canteen":
				r.cleared = true
				_put_shop(r)
			"review":
				r.cleared = true
				var ep := Pickup.new()
				ep.kind = "envelope"
				ep.pos = Vector2(480, 290)
				pickups.append(ep)
			"normal":
				# v0.4: a congregation lore room is calm: cleared on the first visit, its chest
				# at once (the game shows the Greats around the note).
				if r.congregation:
					r.cleared = true
					ev_lore_room = true
					_reward()
			"boss":
				pass
		# v0.5: a vending machine against the back wall, an NPC on open floor.
		if r.vending_at != Vector2.INF:
			var vp := Pickup.new()
			vp.kind = "vending"
			# The machine stands with its foot 80 units out from the back wall: in reach from the
			# floor in front of it (agy's review).
			vp.pos = r.vending_at + Vector2(0, 80)
			vp.text = r.vending.size()
			pickups.append(vp)
		if not r.npc.is_empty():
			var np := Pickup.new()
			np.kind = "npc"
			np.note = r.npc
			np.pos = r.npc_at
			pickups.append(np)
	doors_open = r.cleared
	if not r.cleared and r.kind == "normal" and r.elite < 0 and not r.congregation:
		room_event = _draw_event(id)
	if not r.cleared:
		if r.kind == "boss" and floor.boss_type >= 0:
			var nb := floor.bosses.size()
			for k in nb:
				var b: int = floor.bosses[k]
				# Lore phase 4: a boss's own `spawn` [x, y] (Rack 0 stands in the middle of its hall).
				var sp: Vector2 = Vector2(enemy_defs[b]["spawn"][0], enemy_defs[b]["spawn"][1]) if enemy_defs[b].get("spawn", null) is Array \
					else Vector2(480 + (k - (nb - 1) / 2.0) * 180.0, 200)
				var e := _add_enemy(b, sp, _final_boss_hp() if band.get("final", false) else 1.0, true)
				if e >= 0:
					enemies.rank[e] = 2
					_anchor(e)
					_spawn_guards(b)
		elif not enemy_defs.is_empty():
			_spawn_wave(0)
		if room_event.get("alarm", false):
			_fire_alarm()
	objects_version += 1


## Lore phase 4: a boss's arena `guards` {type, spots}: they stand at their spots from the start
## (Azathoth's four pipers in the corners); summoned, so they go when the boss is freed.
func _spawn_guards(b: int) -> void:
	var ar = enemy_defs[b].get("arena", null)
	if not ar is Dictionary or not ar.get("guards", null) is Dictionary:
		return
	var g: Dictionary = ar["guards"]
	var t := -1
	for k in enemy_defs.size():
		if str(enemy_defs[k].get("id", "")) == str(g.get("type", "")):
			t = k
	if t < 0:
		return
	for sp in g.get("spots", []):
		var o := _add_enemy(t, Vector2(float(sp[0]), float(sp[1])), 1.0, false)
		if o >= 0:
			enemies.summoned[o] = 1
			_anchor(o)


## Lore phase 4: an `anchored` type (Rack 0, the pipers) stays where it stood: no knock, ram,
## shove or blast moves it (its spot is put back every tick), by enemy id.
var _anchors := {}
func _anchor(e: int) -> void:
	if enemy_defs[enemies.type[e]].get("anchored", false):
		_anchors[enemies.id[e]] = enemies.pos[e]


## Lore phase 4: anchored types back on their spots, at the end of the tick (after every push).
func _phase4_anchor() -> void:
	if _anchors.is_empty():
		return
	for e in enemies.count:
		if enemies.alive[e] != 0 and _anchors.has(enemies.id[e]):
			enemies.pos[e] = _anchors[enemies.id[e]]


## Lore phase 4: the player made a sound (a shot or a swing): a blind boss hears it unless the
## player stands in a piper's pool (an enemy type with `pool`: the hold music drowns it).
func _noise() -> void:
	# (only a blind boss's floor listens: no cost on any other floor)
	if not _blind_on():
		return
	for o in enemies.count:
		if enemies.alive[o] == 0:
			continue
		var pr := float(enemy_defs[enemies.type[o]].get("pool", 0.0))
		if pr > 0.0 and enemies.pos[o].distance_to(player_pos) <= pr:
			return
	heard_pos = player_pos
	heard_tick = tick
	ev_heard.append([player_pos, "shot"])


## Lore phase 4: where enemy `e` aims: the player, or for a blind one the last spot it heard.
func _target_of(e: int) -> Vector2:
	return heard_pos if _is_blind(enemies.type[e]) else player_pos


## Lore phase 4: per enemy type, `blind` (built once; the hot loops ask per shot and per tick).
var _blind_types := PackedByteArray()
var _any_blind := false
func _is_blind(t: int) -> bool:
	if _blind_types.size() != enemy_defs.size():
		_blind_types.resize(enemy_defs.size())
		_any_blind = false
		for k in enemy_defs.size():
			_blind_types[k] = 1 if enemy_defs[k].get("blind", false) else 0
			_any_blind = _any_blind or _blind_types[k] != 0
	return t >= 0 and t < _blind_types.size() and _blind_types[t] != 0


## Lore phase 4: this floor's boss is blind (so the quiet clock runs at all).
func _blind_on() -> bool:
	return floor_mode and floor != null and floor.boss_type >= 0 and _is_blind(floor.boss_type)


## Lore phase 4: the boss's dashboard tiles this tick (arena `tiles` {count, radius, speed, w, h}
## round the boss), [] when the room has none. Deterministic: tile_angle only.
func tile_rects() -> Array[Rect2]:
	var out: Array[Rect2] = []
	if not floor_mode or floor == null or floor.room(room_id).kind != "boss" or floor.boss_type < 0:
		return out
	var ar = enemy_defs[floor.boss_type].get("arena", null)
	if not ar is Dictionary or not ar.get("tiles", null) is Dictionary:
		return out
	var c := Vector2(480, 200)
	var any := false
	for e in enemies.count:
		if enemies.alive[e] != 0 and enemies.rank[e] == 2:
			c = enemies.pos[e]
			any = true
			break
	if not any:
		return out
	var tc: Dictionary = ar["tiles"]
	var n := int(tc.get("count", 5))
	var rr := float(tc.get("radius", 130.0))
	var sz := Vector2(float(tc.get("w", 24.0)), float(tc.get("h", 18.0))) * 2.0
	var squash := float(tc.get("squash", 0.62))
	# Azathoth round 3: once the rack has burst they are his dancers, with their own size (lore
	# round 3: and their own ring round his body, `dancer_radius`, `dancer_squash`).
	if tc.has("dancer_w"):
		for e in enemies.count:
			if enemies.alive[e] != 0 and enemies.rank[e] == 2 and enemies.pat_phase[e] >= 1:
				sz = Vector2(float(tc["dancer_w"]), float(tc.get("dancer_h", tc["dancer_w"]))) * 2.0
				rr = float(tc.get("dancer_radius", rr))
				squash = float(tc.get("dancer_squash", squash))
				c.y += float(tc.get("dancer_dy", 0.0))
				break
	for k in n:
		var a := tile_angle + TAU * k / float(n)
		var at := c + Vector2(cos(a), sin(a) * squash) * rr
		out.append(Rect2(at - sz / 2.0, sz))
	return out


func _tile_speed() -> float:
	if floor == null or floor.boss_type < 0:
		return 0.0
	var ar = enemy_defs[floor.boss_type].get("arena", null)
	if not ar is Dictionary or not ar.get("tiles", null) is Dictionary:
		return 0.0
	var mult := 1.0
	for e in enemies.count:
		if enemies.alive[e] != 0 and enemies.rank[e] == 2:
			var pat = enemy_defs[enemies.type[e]].get("pattern", null)
			if pat is Dictionary:
				var phases: Array = pat.get("phases", [])
				if not phases.is_empty():
					mult = float(phases[clampi(enemies.pat_phase[e], 0, phases.size() - 1)].get("tiles_speed", 1.0))
			break
	return float(ar["tiles"].get("speed", 0.35)) * mult


func _in_tile(p: Vector2, tiles: Array[Rect2]) -> bool:
	for r in tiles:
		if r.has_point(p):
			return true
	return false


## Lore phase 4: the blind boss's quiet clock, the tiles' turn and the finale's hold, once a tick.
func _phase4_tick() -> void:
	var spd := _tile_speed()
	if spd != 0.0:
		tile_angle = fposmod(tile_angle + spd * DT, TAU)
		# A tile is not a shelter: it shoves the player out of it (it stops shots both ways).
		for r in tile_rects():
			var g := r.grow(PLAYER_BODY)
			if g.has_point(player_pos):
				var dl := player_pos.x - g.position.x
				var dr := g.end.x - player_pos.x
				var du := player_pos.y - g.position.y
				var dd := g.end.y - player_pos.y
				var mn := minf(minf(dl, dr), minf(du, dd))
				var to := player_pos + (Vector2(-dl, 0) if mn == dl else (Vector2(dr, 0) if mn == dr else (Vector2(0, -du) if mn == du else Vector2(0, dd))))
				player_pos = room.resolve_circle(to, PLAYER_BODY, false)
	for e in enemies.count if _blind_on() else 0:
		if enemies.alive[e] != 0 and _is_blind(enemies.type[e]):
			if tick - heard_tick > int(STILL_THERE * TICKS_PER_SECOND):
				heard_pos = player_pos
				heard_tick = tick
				ev_heard.append([player_pos, "still"])
			break
	if finale_on:
		var fin: Dictionary = enemy_defs[floor.boss_type].get("finale", {}) if floor != null and floor.boss_type >= 0 else {}
		if hold_use and not player_dead and player_pos.distance_to(finale_pos) <= float(fin.get("reach", 48.0)):
			finale_left -= DT
		if finale_left <= 0.0:
			finale_on = false
			ev_power_off = true
			ev_final = true
			for o in enemies.count:
				if enemies.alive[o] != 0:
					enemies.hp[o] = 0.0
					flat_damage(o, 0.001)


## v0.4 rivals, and (lore phase 4) the band's own cross-party `rivals` [[id, id], ...] (the Hold
## Queue's three parties), which add to the types' own only on that band.
var _band_rivals := {}
var _band_rivals_of := ""
func _is_rival(ta: int, tb: int) -> bool:
	if _rivals.has(ta * 1024 + tb):
		return true
	if not band.has("rivals"):
		return false
	if _band_rivals_of != str(band.get("id", "")):
		_band_rivals_of = str(band.get("id", ""))
		_band_rivals.clear()
		var idx := {}
		for k in enemy_defs.size():
			idx[str(enemy_defs[k].get("id", ""))] = k
		for pr in band["rivals"]:
			if pr is Array and pr.size() == 2 and idx.has(str(pr[0])) and idx.has(str(pr[1])):
				_band_rivals[int(idx[str(pr[0])]) * 1024 + int(idx[str(pr[1])])] = true
				_band_rivals[int(idx[str(pr[1])]) * 1024 + int(idx[str(pr[0])])] = true
	return _band_rivals.has(ta * 1024 + tb)


## The room templates without a `band` (lore phase 4: the band-only ones are left out, so every
## older floor draws from exactly the list it always had).
func _plain_templates() -> Array:
	return room_templates.filter(func(t): return not (t as Dictionary).has("band"))


func _store_pickups() -> void:
	if floor_mode and floor != null:
		floor.room(room_id).pickups = pickups


## The room's weapons on pedestals in a row across the middle (one group: take one, the rest go).
func _put_offer(r: FloorMap.Room) -> void:
	var n := r.offer.size()
	for k in n:
		var p := Pickup.new()
		p.kind = "pedestal"
		p.item = r.offer[k]
		p.group = r.id
		p.pos = Vector2(480 + (k - (n - 1) / 2.0) * 96.0, 196) + _drop_shift()
		pickups.append(p)
	# Lore phase 3: the floor boss's own drop (enemies.json `drop`: Nyarlathotep leaves The
	# Thousandth Mask): its own pedestal under the row, its own group (take it and a weapon).
	if r.kind == "boss" and floor != null and floor.boss_type >= 0 and floor.boss_type < enemy_defs.size():
		var drop := str(enemy_defs[floor.boss_type].get("drop", ""))
		if not drop.is_empty() and not holds(drop):
			for it in item_pool:
				if it.id == drop:
					var dp := Pickup.new()
					dp.kind = "pedestal"
					dp.item = it
					dp.group = LEGENDARY_GROUP + 512 + r.id
					dp.pos = Vector2(400 if r.legendary != null else 480, 290) + _drop_shift()
					pickups.append(dp)
					break
	# v0.15b a legendary item: its own pedestal below the row (its own group: take both).
	if r.legendary != null and not holds(r.legendary.id):
		var lp := Pickup.new()
		lp.kind = "pedestal"
		lp.item = r.legendary
		lp.group = LEGENDARY_GROUP + r.id
		lp.pos = Vector2(560 if floor != null and floor.boss_type >= 0 and floor.boss_type < enemy_defs.size() and r.kind == "boss" and not str(enemy_defs[floor.boss_type].get("drop", "")).is_empty() else 480, 290) + _drop_shift()
		pickups.append(lp)


## Lore round 3: in a hall larger than the screen the boss's pedestals and the way out keep their
## places round the room's middle line, moved down by the arena's `drops_dy` (below the god's
## bulk); (0, 0) in an ordinary room.
func _drop_shift() -> Vector2:
	if room == null or room.screen.size == RoomLayout.SCREEN.size:
		return Vector2.ZERO
	var dy := 0.0
	if floor != null and floor.boss_type >= 0 and floor.boss_type < enemy_defs.size():
		var ar = enemy_defs[floor.boss_type].get("arena", null)
		if ar is Dictionary:
			dy = float(ar.get("drops_dy", 0.0))
	return Vector2(room.screen.size.x / 2.0 - 480.0, dy)


## v0.5 the canteen: the host behind the counter (an NPC), the stock in a row in front of it.
func _put_shop(r: FloorMap.Room) -> void:
	var host := Pickup.new()
	host.kind = "npc"
	host.note = "host"
	host.pos = Vector2(480, 150)
	pickups.append(host)
	var n := r.shop.size()
	for k in n:
		var p := Pickup.new()
		p.kind = "shop"
		p.note = r.shop[k][0]
		p.item = r.shop[k][1]
		p.text = int(r.shop[k][2])
		p.pos = Vector2(480 + (k - (n - 1) / 2.0) * 96.0, 250)
		pickups.append(p)


func economy() -> Dictionary:
	return floor_cfg.get("economy", {})


## A band's quirk factor (floors.json `quirk`), 1 when the band has none.
func quirk(key: String) -> float:
	return float(band.get("quirk", {}).get(key, 1.0))


## Money in (or out, negative): the budget never goes below zero.
func earn(amount: int, at: Vector2, reason: String) -> void:
	if amount == 0:
		return
	var before := budget
	budget = maxi(budget + amount, 0)
	ev_money.append([budget - before, at, reason])


## What clearing this room pays now: the room bonus less the AI's usage in it (whole euros): all
## of it while nobody has billed yet, nothing once the room billed burn_seconds of its full wave.
func room_bonus() -> int:
	var eco := economy()
	if eco.is_empty() or not floor_mode:
		return 0
	var full := float(eco.get("room", 0)) * quirk("budget")
	var budget_tokens := room_tokens * token_rate * float(eco.get("burn_seconds", 10.0))
	if budget_tokens <= 0.0:
		return ceili(full)
	return maxi(ceili(full * (1.0 - room_usage / budget_tokens)), 0)


func _add_pickup(kind: String, at: Vector2, variant := 0) -> Pickup:
	var p := Pickup.new()
	p.kind = kind
	p.pos = room.resolve_circle(at, 10.0, false)
	p.variant = variant
	pickups.append(p)
	objects_version += 1
	return p


## A cleared room's reward (v0.2): what FloorMap drew for it, at the room's centre; the boss
## room gives its weapons and the way up.
func _reward() -> void:
	var r := floor.room(room_id)
	match r.kind:
		"normal":
			if not r.reward.is_empty():
				_add_pickup(r.reward, Vector2(480, 300), r.id % 2)
		"boss":
			_put_offer(r)
			var ex := Vector2(480, 400) + _drop_shift()
			# (in a big hall moved down past the front wall: then in its front right corner)
			if ex.y > room.inner.end.y - 40:
				ex = Vector2(room.inner.end.x - 120, room.inner.end.y - 60)
			_add_pickup("exit", ex)
	_store_pickups()


## Gives an item (a weapon from a pedestal, a passive item from a chest).
func give_item(it: ItemDef) -> void:
	held.append(it)
	set_items(_with_perks(held))
	if not it.active.is_empty():
		active_item = it
		active_charges = int(it.active.get("charges", 1))
		active_progress = 0


## The carried items plus the level start item and the perks (v0.3), for the build; since v0.10
## also the transformations they complete.
func _with_perks(items: Array[ItemDef]) -> Array[ItemDef]:
	_update_transforms(items)
	if _start_item == null and _char_item == null and transforms.is_empty():
		return items
	var out: Array[ItemDef] = []
	if _start_item != null:
		out.append(_start_item)
	# v0.9: the character's own stats, right after the level start (a character is not an item
	# the player carries: it never shows, never counts as a weapon).
	if _char_item != null:
		out.append(_char_item)
	out.append_array(items)
	out.append_array(perks)
	out.append_array(transforms)
	return out


## v0.10 transformations (Mark, 14 Dec 2026: "Some pickup need to (drastically) alter the
## character. mutations, eldtrich characteristics. A player should never be bored, but fascinated
## what is happening"): an item of the pool tagged `transform:<set>` (and `needs:<n>`, default 3)
## joins the build for good once the player carries n different items tagged `set:<set>`. It is never offered in a room
## (its pool is "start") and never counts as carried (`held`); the game shows it as a title card.
func _update_transforms(items: Array[ItemDef]) -> void:
	for t in item_pool:
		if transforms.has(t):
			continue
		var set_tag := ""
		var needs := 3
		for tag in t.tags:
			if tag.begins_with("transform:"):
				set_tag = "set:" + tag.substr(10)
			elif tag.begins_with("needs:"):
				needs = maxi(int(tag.substr(6)), 1)
		if set_tag.is_empty():
			continue
		var ids := {}
		for it in items:
			if set_tag in it.tags:
				ids[it.id] = true
		if ids.size() >= needs:
			transforms.append(t)


## XP from level `l` to the next: xp_base + xp_step × (l - 1).
func _xp_for(l: int) -> int:
	return maxi(1, int(level_cfg.get("xp_base", 6)) + int(level_cfg.get("xp_step", 4)) * (l - 1))


## Levels gained from the xp so far: each draws a perk (weighted, levels stream), heals and is
## announced (ev_level_up). One rebuild of the build at the end.
func _check_level() -> void:
	if level_cfg.is_empty() or xp < xp_next or player_dead:
		return
	var table: Array = level_cfg.get("perks", [])
	var gained := 0
	while xp >= xp_next:
		gained += 1
		xp -= xp_next
		level += 1
		xp_next = _xp_for(level)
		if table.is_empty():
			continue
		var total := 0.0
		for pk in table:
			total += float(pk.get("weight", 1.0))
		var roll := rng.levels.randf() * total
		var pick: Dictionary = table[table.size() - 1]
		for pk in table:
			roll -= float(pk.get("weight", 1.0))
			if roll < 0.0:
				pick = pk
				break
		perks.append(ItemDef.from_dict({"id": "perk_" + str(pick.get("id", "")), "stats": pick.get("stats", {})}))
		ev_level_up.append(str(pick.get("id", "")))
	set_items(_with_perks(held))
	heal_player(float(level_cfg.get("heal", 2.0)) * gained, false)


## Adds an enemy of type `t` scaled to the floor (hp_mult, speed_mult) and `extra` hit points.
## v0.5: `big` (a boss or a champion) grows with hp_mult^big_hp; every enemy takes hp_base.
func _add_enemy(t: int, at: Vector2, extra := 1.0, big := false) -> int:
	var e := enemies.add(enemy_defs[t], t, at, rng.combat.randf())
	if e >= 0:
		enemies.hp[e] *= hp_base * (pow(hp_mult, big_hp) if big else hp_mult) * extra * floor_hp_scale
		enemies.max_hp[e] = enemies.hp[e]
		enemies.speed[e] *= speed_mult
		var to := player_pos - at
		enemies.face[e] = to.normalized() if to.length_squared() > 0.01 else Vector2.DOWN
	return e


## True while one of the floor's own bosses (rank 2) is still alive.
func _boss_left() -> bool:
	for e in enemies.count:
		if enemies.alive[e] != 0 and enemies.rank[e] == 2:
			return true
	return false


## The final band's boss grows with the bill (spec §9: "wie traag is, voedt het monster").
func _final_boss_hp() -> float:
	# v0.14 the Local Model keeps only `boss` of the boost.
	return 1.0 + minf(invoice * float(floor_cfg.get("invoice_hp", 0.0)), float(floor_cfg.get("invoice_cap", 1.0))) * float(bill_cfg.get("boss", 1.0))


## A new room: familiars start at the player, no enemy is frozen any more.
func _reset_followers() -> void:
	for f in familiars:
		f[1] = player_pos
	carded.clear()


## One familiar per carried familiar item (pickup order), keeping the ones already out.
func _sync_familiars(items: Array[ItemDef]) -> void:
	var out: Array = []
	for it in items:
		if it.familiar.is_empty() or out.size() >= MAX_FAMILIARS:
			continue
		var kept = null
		for f in familiars:
			if f[0] == it and not out.has(f):
				kept = f
				break
		out.append(kept if kept != null else [it, player_pos, float(it.familiar.get("interval", 1.0))])
	familiars = out


## guard: circles the player, stops enemy shots it touches and zaps the nearest enemy in reach.
## shooter: trails the player and throws a player shot at the nearest enemy, with every module of
## the build (synergies). Positions stay inside the room.
func _update_familiars() -> void:
	if player_dead:
		return
	var n := familiars.size()
	# v0.4 (Mark: "overpowered after floor 5"): the familiars that deal damage share it, so twelve
	# of them hit about 3.5 times as hard as one (1/sqrt(n) each), not twelve times.
	var dealers := 0
	for f in familiars:
		if (f[0] as ItemDef).familiar.get("kind", "") != "aura":
			dealers += 1
	var share := 1.0 / sqrt(maxf(dealers, 1))
	for k in n:
		var f: Array = familiars[k]
		var it: ItemDef = f[0]
		var kind: String = it.familiar.get("kind", "")
		var mult := float(it.familiar.get("damageMult", 1.0)) * share
		if kind == "guard":
			var a := tick * 0.045 + k * TAU / maxf(n, 1)
			f[1] = player_pos + Vector2(cos(a), sin(a) * 0.8) * 34.0
		elif kind == "orbit":
			# v0.3: close and fast around the player, the other way round from the guards.
			var a := -tick * 0.09 + k * TAU / maxf(n, 1)
			f[1] = player_pos + Vector2(cos(a), sin(a) * 0.8) * float(it.familiar.get("radius", 48.0))
		elif kind == "aura":
			# Hangs over the player's shoulder.
			f[1] = f[1] + (player_pos + Vector2(-18.0 + 9.0 * (k % 4), -22.0) - f[1]) * 0.1
		else:
			# Shooters line up behind the player in a small arc.
			var b := PI * 0.5 + (k - (n - 1) * 0.5) * 0.5
			f[1] = f[1] + (player_pos + Vector2(cos(b), sin(b) * 0.6) * 30.0 - f[1]) * 0.08
		f[1] = (f[1] as Vector2).clamp(Vector2(room.inner.position) + Vector2(4, 4), Vector2(room.inner.end) - Vector2(4, 4))
		var p: Vector2 = f[1]
		if kind == "guard":
			for i in eshots.count:
				if eshots.dead[i] == 0 and eshots.pos[i].distance_squared_to(p) < 14.0 * 14.0:
					eshots.dead[i] = 1
					ev_blocked += 1
		f[2] -= DT
		if f[2] > 0.0:
			continue
		if kind == "orbit":
			# Bumps every enemy it touches: damage and a shove away from the player. The cooldown
			# runs only after a bump, so it never sweeps through an enemy between two checks.
			var bumped := false
			for e in enemies.count:
				if enemies.alive[e] != 0 and (enemies.pos[e] as Vector2).distance_to(p) < enemies.radius[e] + 10.0:
					var push: Vector2 = (enemies.pos[e] - player_pos).normalized() * 14.0
					enemies.pos[e] = room.resolve_circle(enemies.pos[e] + push, enemies.radius[e], false)
					grid_dirty = true
					damage_enemy(e, _damage * mult, ProjectileManager.MAX_DEPTH)
					bumped = true
			f[2] = float(it.familiar.get("interval", 0.25)) if bumped else 0.0
			continue
		if kind == "aura":
			f[2] = float(it.familiar.get("interval", 6.0))
			var si := statuses.index_of(str(it.familiar.get("status", "")))
			if si < 0:
				continue
			var reach := float(it.familiar.get("radius", 90.0))
			var hit_any := false
			for e in enemies.count:
				if enemies.alive[e] != 0 and (enemies.pos[e] as Vector2).distance_to(p) <= reach:
					apply_status(e, si, float(it.familiar.get("seconds", 2.0)), ProjectileManager.MAX_DEPTH)
					hit_any = true
			if hit_any:
				ev_auras.append([p, reach])
			else:
				f[2] = 0.0
			continue
		var t := enemies.nearest(p, 110.0 if kind == "guard" else 240.0)
		if t < 0:
			f[2] = 0.0
			continue
		f[2] += float(it.familiar.get("interval", 1.0))
		if kind == "guard":
			ev_zaps.append([p, enemies.pos[t]])
			damage_enemy(t, _damage * mult, ProjectileManager.MAX_DEPTH)
		else:
			# A shooter throws `burst` of the player's shots in a fan of `spread` degrees.
			var to: Vector2 = enemies.pos[t] - p
			var dir := to.normalized() if to.length_squared() > 0.0001 else Vector2.RIGHT
			var nb := clampi(int(it.familiar.get("burst", 1)), 1, 5)
			var spread := deg_to_rad(float(it.familiar.get("spread", 0.0)))
			for b in nb:
				var a := 0.0 if nb == 1 else (b / float(nb - 1) - 0.5) * spread
				spawn_projectile(p, dir.rotated(a), _damage * mult, 0, -1)


## v0.8 turrets: each throws one of the player's shots (every module of the build) at the
## nearest enemy within 260 units every `interval` s, at `damage` x the player's damage, until its
## time is up.
func _update_turrets() -> void:
	if player_dead:
		return
	var k := 0
	while k < turrets.size():
		var t: Array = turrets[k]
		t[1] -= DT
		if t[1] <= 0.0:
			turrets.remove_at(k)
			continue
		k += 1
		t[2] -= DT
		if t[2] > 0.0:
			continue
		var p: Vector2 = t[0]
		var e := enemies.nearest(p, 260.0)
		if e < 0:
			t[2] = 0.0
			continue
		var cfg: Dictionary = t[3]
		t[2] += float(cfg.get("interval", 0.6))
		var to: Vector2 = enemies.pos[e] - p
		spawn_projectile(p, to.normalized() if to.length_squared() > 0.0001 else Vector2.RIGHT, _damage * float(cfg.get("damage", 0.6)), 0, -1)


## The card button, on the press: the active item's effect (v0.5: a pool of effects, see
## ItemSchema.ACTIVE_EFFECTS). freeze_enemies: every enemy in the room (bosses too) stands still for
## `seconds`; shockwave: `damage` x the player's damage to every enemy within `radius`, pushed
## away and stunned a moment; nuke: `share` of every enemy's maximum hit points (bosses and
## champions `boss_share`); heal: `heal` half-hearts; charm: every ordinary enemy turns on the
## others for `seconds`; shield: nothing hurts the player for `seconds`.
func _use_card(card: bool) -> void:
	var pressed := card and not _card_prev
	_card_prev = card
	if not pressed or active_item == null or active_charges <= 0 or player_dead:
		return
	var a := active_item.active
	var effect := str(a.get("effect", "freeze_enemies"))
	# A heal at full health keeps its charge.
	if effect == "heal" and not can_heal():
		return
	active_charges -= 1
	ev_card = true
	ev_active = effect
	_fire_triggers("active")
	var secs := float(a.get("seconds", 3.0))
	match effect:
		"shockwave":
			var reach := maxf(float(a.get("radius", 220.0)), 1.0)
			ev_shockwave = [player_pos, reach]
			for e in enemies.count:
				if enemies.alive[e] == 0:
					continue
				var away: Vector2 = enemies.pos[e] - player_pos
				var d := away.length()
				if d > reach + enemies.radius[e]:
					continue
				var dir := away / d if d > 0.001 else Vector2.RIGHT
				enemies.pos[e] = room.resolve_circle(enemies.pos[e] + dir * 70.0 * maxf(1.0 - d / (reach * 1.4), 0.0), enemies.radius[e], false)
				enemies.stun[e] = maxf(enemies.stun[e], 0.5)
				damage_enemy(e, _damage * float(a.get("damage", 6.0)), ProjectileManager.MAX_DEPTH)
			grid_dirty = true
			eshots.clear()
		"nuke":
			for e in enemies.count:
				if enemies.alive[e] == 0:
					continue
				var big: bool = enemies.rank[e] > 0 or enemy_defs[enemies.type[e]].get("boss", false)
				if big:
					ev_card_boss = true
				flat_damage(e, enemies.max_hp[e] * float(a.get("boss_share" if big else "share", 0.25 if big else 1.0)))
			eshots.clear()
		"heal":
			heal_player(float(a.get("heal", 2.0)))
		"charm":
			if statuses.charm_index >= 0:
				for e in enemies.count:
					if enemies.alive[e] != 0 and enemies.rank[e] == 0 and not enemy_defs[enemies.type[e]].get("boss", false):
						apply_status(e, statuses.charm_index, secs, ProjectileManager.MAX_DEPTH, false)
		"shield":
			player_iframes = maxf(player_iframes, secs)
			shield_until = tick + int(secs * TICKS_PER_SECOND)
		"rush":
			# v0.7 the deploy juice: fast and trigger-happy, then the crash (_move_special).
			_rush = a
			rush_left = secs
			crash_left = 0.0
		"release":
			# v0.13 the release: `seconds` of blade waves with every shot.
			release_cfg = a
			release_left = secs
			_blade_cd = 0.0
		"turret":
			# v0.8 tray 2: a paper-jam turret where the player stands.
			turrets.append([player_pos, secs, 0.0, a])
		"charge":
			# v0.7 the shopping cart: straight ahead where the player last went, ramming.
			_charge = a
			_charge_dir = _last_dir
			charge_left = secs
			daze = 0.0
		_:
			carded.clear()
			for e in enemies.count:
				if enemies.alive[e] == 0:
					continue
				enemies.stun[e] = maxf(enemies.stun[e], secs)
				carded[enemies.id[e]] = tick + int(secs * TICKS_PER_SECOND)
				if enemy_defs[enemies.type[e]].get("boss", false):
					ev_card_boss = true


## v0.5: a charge of the active item comes back by its rule: one per `rooms` cleared rooms
## (default 1), one per `kills` freed colleagues, or (per_floor) all of them on a new floor.
func _charge_active(rooms_cleared: int, kills: int) -> void:
	if active_item == null:
		return
	var a := active_item.active
	var most := int(a.get("charges", 1))
	if active_charges >= most or a.get("per_floor", false):
		active_progress = 0
		return
	var need := int(a.get("kills", 0)) if a.has("kills") else int(a.get("rooms", 1))
	active_progress += kills if a.has("kills") else rooms_cleared
	while active_progress >= need and active_charges < most:
		active_progress -= need
		active_charges += 1
	if active_charges >= most:
		active_progress = 0


## The share of the way to the active item's next charge (0-1; the HUD draws it). 1 when full.
func active_fill() -> float:
	if active_item == null:
		return 0.0
	var a := active_item.active
	if active_charges >= int(a.get("charges", 1)):
		return 1.0
	if a.get("per_floor", false):
		return 0.0
	var need := int(a.get("kills", 0)) if a.has("kills") else int(a.get("rooms", 1))
	return clampf(float(active_progress) / maxf(need, 1), 0.0, 1.0)


## Walking onto pickups, and the action button (rising edge) on a chest or the terminal.
func _update_pickups(use: bool) -> void:
	var pressed := use and not _use_prev
	_use_prev = use
	if player_dead:
		return
	var max_hp := stats.get_stat("health")
	for p in pickups.duplicate():
		if p.kind in USE_KINDS or p.pos.distance_to(player_pos) > PICKUP_REACH + PLAYER_BODY or not pickups.has(p):
			continue
		if (p.kind == "pedestal" or p.kind == "exit") and room_cleared_tick >= 0 and tick - room_cleared_tick < int(PICKUP_GRACE * TICKS_PER_SECOND):
			continue
		match p.kind:
			"heal":
				if not can_heal():
					continue
				heal_player(2.0)
			"shield":
				if not add_backup(BACKUP_PER):
					continue
			"pedestal":
				# v0.15b a legendary pedestal is outside the one-item-per-room rule: it neither
				# counts as the room's item nor is shut by it (agy's review of #89).
				var legend: bool = p.group >= LEGENDARY_GROUP
				if not legend and rules.has("borrow_once") and _borrowed_room == room_index:
					ev_borrow = true
					continue
				give_item(p.item)
				if not legend:
					_borrowed_room = room_index
				var g: int = p.group
				pickups = pickups.filter(func(o): return o.kind != "pedestal" or o.group != g)
			"exit":
				if floor_index == exit_hold:
					ev_exit_held = true
					continue
				_floor_queued = true
			"coin":
				earn(int(economy().get("coin", 2)), p.pos, "coin")
		ev_pickups.append([p.kind, p.item, p.pos])
		pickups.erase(p)
		objects_version += 1
	_store_pickups()
	if not pressed:
		return
	for p in pickups:
		if p.kind == "chest" and not p.opened and p.pos.distance_to(player_pos) <= USE_REACH:
			if rules.has("borrow_once") and _borrowed_room == room_index:
				ev_borrow = true
				return
			_open_chest(p)
			if rules.has("borrow_once"):
				_borrowed_room = room_index
			return
	# v0.5: the canteen, vending machines, the envelope and the NPCs (the nearest in reach).
	var near := interactable_near()
	if near != null:
		_interact(near)
		return
	var best: Pickup = null
	for p in pickups:
		if p.kind == "note" and p.pos.distance_to(player_pos) <= USE_REACH and (best == null or p.pos.distance_to(player_pos) < best.pos.distance_to(player_pos)):
			best = p
	if best != null:
		ev_note = [best.note, best.text]
		return
	if room.terminal >= 0:
		var t := Rect2(room.obstacles[room.terminal])
		var q := Vector2(clampf(player_pos.x, t.position.x, t.end.x), clampf(player_pos.y, t.position.y, t.end.y))
		if q.distance_to(player_pos) <= USE_REACH:
			ev_read = floor.room(room_id).lore
			return
	# v0.12: nothing to use in reach: the tentacle arm lashes (when the player has one).
	_lash()


## v0.13 (Mark, 16 Dec 2026: "a tentacle pickup should message 'It lashes out' — and it
## should"): an arm with `auto` (seconds) also lashes by itself: every `auto` s at the nearest
## colleague in reach that is winding up a move or running one (else the nearest within half the
## reach), whichever way the player aims. The use button still lashes on its own cooldown.
var lash_auto_cd := 0.0
func _auto_lash() -> void:
	if lash_cfg.is_empty() or player_dead:
		return
	lash_auto_cd = maxf(lash_auto_cd - DT, 0.0)
	lash_strike_cd = maxf(lash_strike_cd - DT, 0.0)
	if not lash_cfg.has("auto") or lash_auto_cd > 0.0 or lash_cd > 0.0:
		_strike()
		return
	var reach := float(lash_cfg.get("reach", LASH_REACH))
	var best := -1
	var best_score := INF
	for e in enemies.count:
		if enemies.alive[e] == 0 or enemies.held[e] > 0.0:
			continue
		var l: float = enemies.pos[e].distance_to(player_pos)
		if l > reach + enemies.radius[e]:
			continue
		var acting: bool = enemies.mv_state[e] in [EnemyPool.MV_WINDUP, EnemyPool.MV_DASH, EnemyPool.MV_BOUNCE]
		if not acting and l > reach * 0.5:
			continue
		var score := l - (1000.0 if acting else 0.0)
		if score < best_score:
			best_score = score
			best = e
	if best < 0:
		_strike()
		return
	_lash(enemies.pos[best] - player_pos)
	lash_auto_cd = float(lash_cfg["auto"])


## v0.14 (Mark, 17 Dec 2026: "Tentacle: nice, but it doesn't lash out/strike at enemies"): with
## a `strike`, between its lashes the arm strikes the nearest colleague in reach every `strike` s,
## whatever it is doing: `strike_damage` x a shot's damage and a shove of LASH_SHOVE units (a boss
## does not move). No hold, no pull: the game draws the strike (ev_lash, what "strike").
const LASH_SHOVE := 14.0
func _strike() -> void:
	if not lash_cfg.has("strike") or lash_strike_cd > 0.0:
		return
	var reach := float(lash_cfg.get("reach", LASH_REACH))
	var best := -1
	var best_d := INF
	for e in enemies.count:
		if enemies.alive[e] == 0:
			continue
		var l: float = enemies.pos[e].distance_to(player_pos) - enemies.radius[e]
		if l <= reach and l < best_d:
			best_d = l
			best = e
	if best < 0:
		return
	lash_strike_cd = float(lash_cfg["strike"])
	var at: Vector2 = enemies.pos[best]
	if not enemy_defs[enemies.type[best]].get("boss", false):
		var away := (at - player_pos).normalized() if at.distance_squared_to(player_pos) > 0.01 else _last_dir
		enemies.pos[best] = room.resolve_circle(at + away * LASH_SHOVE, enemies.radius[best], false)
		grid_dirty = true
	ev_lash.append([player_pos, at, "strike", enemies.id[best]])
	damage_enemy(best, hit_damage() * float(lash_cfg.get("strike_damage", 1.0)), 0)


## v0.12 the tentacle arm (Mark, 15 Dec 2026: "I love the tentacle arm, but it doesn't do
## anything?"): the use button lashes the arm out along the aim (else the way the player walks).
## It grabs the nearest colleague in a LASH_CONE in reach: interrupts whatever it winds up or
## runs (not a boss's phase change), holds it `hold` s (no feet, no attacks, a shield is down),
## pulls an ordinary colleague `pull` of the way in (a boss is too heavy) and deals `damage` times
## a shot's damage. With no colleague in reach it pulls the nearest heart, firewall or coin in.
## Enemy shots along the arm are swatted away on the way. Then `cooldown` s before the next lash.
const LASH_REACH := 170.0
const LASH_STACK := 50.0
const LASH_CONE := 0.6
const LASH_SWAT := 12.0
func _lash(toward := Vector2.ZERO) -> void:
	if lash_cfg.is_empty() or lash_cd > 0.0 or player_dead:
		return
	lash_cd = float(lash_cfg.get("cooldown", 1.4))
	var reach := float(lash_cfg.get("reach", LASH_REACH))
	var dir: Vector2 = DIRS8[aim] if aim >= 0 and aim < DIRS8.size() else _last_dir
	if toward != Vector2.ZERO:
		dir = toward.normalized()
	var best := -1
	var best_d := INF
	for e in enemies.count:
		if enemies.alive[e] == 0:
			continue
		var d: Vector2 = _body_point(e, player_pos) - player_pos
		var l := d.length()
		if l > reach + _body_reach(e) or (l > 1.0 and d.dot(dir) / l < LASH_CONE):
			continue
		if l < best_d:
			best_d = l
			best = e
	var end := player_pos + dir * reach
	if best >= 0:
		var e := best
		var at: Vector2 = enemies.pos[e]
		end = at
		var big: bool = enemy_defs[enemies.type[e]].get("boss", false)
		var hold := float(lash_cfg.get("hold", 0.9)) * (0.45 if big else 1.0)
		# A boss's phase change cannot be broken off or held (arena pass 2: nor its set opening, the
		# mask swap's crawl).
		if enemies.mv_state[e] != EnemyPool.MV_PHASE and not _is_phase_first(e, enemy_defs[enemies.type[e]]):
			enemies.mv_state[e] = EnemyPool.MV_NONE
			enemies.mv_feint[e] = 0
			enemies.combo[e] = 0
			enemies.stun[e] = maxf(enemies.stun[e], hold)
			enemies.held[e] = maxf(enemies.held[e], hold)
		if not big:
			var to := player_pos + (at - player_pos).normalized() * (PLAYER_BODY + enemies.radius[e] + 14.0)
			enemies.pos[e] = room.resolve_circle(at.lerp(to, clampf(float(lash_cfg.get("pull", 0.7)), 0.0, 1.0)), enemies.radius[e], false)
		ev_lash.append([player_pos, at, "enemy", enemies.id[e]])
		damage_enemy(e, hit_damage() * float(lash_cfg.get("damage", 1.5)), 0)
	else:
		var grab: Pickup = null
		for p in pickups:
			if not p.kind in ["heal", "shield", "coin"]:
				continue
			var d: Vector2 = p.pos - player_pos
			var l: float = d.length()
			if l <= reach * 1.3 and (l < 1.0 or d.dot(dir) / l >= LASH_CONE) and (grab == null or l < grab.pos.distance_to(player_pos)):
				grab = p
		if grab != null:
			end = grab.pos
			grab.pos = player_pos
			objects_version += 1
			ev_lash.append([player_pos, end, "pickup", -1])
		else:
			ev_lash.append([player_pos, end, "miss", -1])
	# Swat the enemy shots along the arm.
	var seg := end - player_pos
	var seg_sq := maxf(seg.length_squared(), 0.001)
	for i in eshots.count:
		if eshots.dead[i] != 0:
			continue
		var t := clampf((eshots.pos[i] - player_pos).dot(seg) / seg_sq, 0.0, 1.0)
		if eshots.pos[i].distance_squared_to(player_pos + seg * t) <= LASH_SWAT * LASH_SWAT:
			eshots.dead[i] = 1


## v0.7: the colleagues the floor still holds that count for the concierge's quest: the
## ordinary enemies waiting in rooms not cleared yet, the bosses of an unfought boss room, and the
## live and still-to-come ones of the room the player is in (summoned ones never count).
func floor_colleagues_left() -> int:
	if not floor_mode or floor == null:
		return 0
	var n := 0
	for r in floor.rooms:
		if r.id == room_id or r.cleared:
			continue
		if r.kind == "boss":
			n += floor.bosses.size()
		elif r.kind == "normal" and not r.congregation:
			for w in r.layout.waves:
				n += w.size()
	if not doors_open:
		for e in enemies.count:
			if enemies.alive[e] != 0 and enemies.summoned[e] == 0:
				n += 1
		for w in range(wave + 1, room.waves.size()):
			n += room.waves[w].size()
	return n


## v0.7: the quest can never outlast the floor: when what is left drops below what he still
## asks for (an ambush room cleared, a spawn that did not fit), he settles for what is left, and on
## a floor with nobody left the quest is done.
func _settle_quest() -> void:
	if quest_left <= 0:
		return
	var left := floor_colleagues_left()
	if left < quest_left:
		quest_left = left
		if quest_left == 0:
			ev_npc.append(["concierge", "ready", 0])


## v0.5: the nearest shop item, vending machine, envelope or NPC within reach, or null.
func interactable_near() -> Pickup:
	var best: Pickup = null
	for p in pickups:
		# A vending machine is a big cabinet: its reach is a little longer.
		if p.kind in ["shop", "vending", "envelope", "npc"] and p.pos.distance_to(player_pos) <= USE_REACH + (16.0 if p.kind == "vending" else 0.0) \
				and (best == null or p.pos.distance_to(player_pos) < best.pos.distance_to(player_pos)):
			best = p
	return best


func _interact(p: Pickup) -> void:
	var eco := economy()
	var r := floor.room(room_id)
	match p.kind:
		"shop":
			if (p.note == "heal" and not can_heal()) or (p.note == "shield" and player_backup >= MAX_BACKUP):
				ev_shop.append(["full", p.item, p.text, p.note])
				return
			if budget < p.text:
				ev_shop.append(["broke", p.item, p.text, p.note])
				return
			if p.item != null and p.note not in ["heal", "shield"] and rules.has("borrow_once") and _borrowed_room == room_index:
				ev_borrow = true
				return
			earn(-p.text, p.pos, "shop")
			match p.note:
				"heal":
					heal_player(2.0)
				"shield":
					add_backup(BACKUP_PER)
				_:
					if p.item != null:
						give_item(p.item)
						_borrowed_room = room_index
			ev_shop.append(["bought", p.item, p.text, p.note])
			# The stock lives in the room's pickups from the first visit on (the floor's draw stays
			# as it was made: FloorMap.digest_text never changes with play).
			pickups.erase(p)
		"vending":
			var price := int(eco.get("vending_price", 2))
			if p.text <= 0:
				ev_vending.append(["empty", p.pos])
				return
			if budget < price:
				ev_vending.append(["broke", p.pos])
				return
			earn(-price, p.pos, "vending")
			var out: String = r.vending[r.vending.size() - p.text]
			p.text -= 1
			match out:
				"heal", "shield":
					_add_pickup(out, p.pos + Vector2(0, 46))
				"coins":
					earn(int(eco.get("jackpot", 4)), p.pos, "jackpot")
			ev_vending.append([out, p.pos])
		"envelope":
			if p.opened:
				return
			p.opened = true
			if r.review_good:
				if r.review_item != null:
					give_item(r.review_item)
				earn(int(eco.get("review_money", 6)), p.pos, "review")
				ev_review.append([true, "promotion", r.review_item])
			else:
				match r.review_bad:
					"ambush":
						_ambush()
					"paycut":
						earn(-budget / 2, p.pos, "paycut")
					_:
						if not god_mode:
							player_hp = maxf(player_hp - 2.0 * damage_mult, 1.0)
						hits_taken += 1
				ev_review.append([false, r.review_bad, null])
		"npc":
			match p.note:
				"concierge":
					if quest_left < 0 and not quest_rewarded:
						# v0.7 (Mark's playtest of v0.6: "soms vraagt hij om x aantal enemies, terwijl
						# de floor leeg is"): the size drawn with the floor assumed every other room
						# was still full, but he is often met late. He asks at most for what the floor
						# still holds; on a floor with nobody left he hands the reward over at once.
						var left := floor_colleagues_left()
						if left <= 0:
							quest_left = 0
							quest_rewarded = true
							if r.npc_item != null:
								give_item(r.npc_item)
							earn(int(eco.get("quest_money", 3)), p.pos, "quest")
							ev_npc.append(["concierge", "already", r.npc_item])
						else:
							quest_left = mini(r.npc_value, left)
							ev_npc.append(["concierge", "quest", quest_left])
					elif quest_left > 0:
						ev_npc.append(["concierge", "wait", quest_left])
					elif not quest_rewarded:
						quest_rewarded = true
						if r.npc_item != null:
							give_item(r.npc_item)
						earn(int(eco.get("quest_money", 3)), p.pos, "quest")
						ev_npc.append(["concierge", "done", r.npc_item])
					else:
						ev_npc.append(["concierge", "talk", 0])
				"holdout":
					# First press: the offer; second: the trade (one heart for money), once.
					if p.variant == 2 or player_dead:
						ev_npc.append(["holdout", "talk", 0])
					elif player_hp <= 2.0:
						ev_npc.append(["holdout", "notrade", 0])
					elif p.variant == 0:
						p.variant = 1
						ev_npc.append(["holdout", "offer", r.npc_value])
					else:
						p.variant = 2
						player_hp -= 2.0
						earn(r.npc_value, p.pos, "trade")
						ev_npc.append(["holdout", "traded", r.npc_value])
				_:
					ev_npc.append([p.note, "talk", 0])
	objects_version += 1
	_store_pickups()


## The envelope's ambush (v0.5): one of the band's champion groups (not a calm congregation)
## appears around the room's middle and the doors shut until it is freed.
## v0.7: the event of room `id` on this floor, or {} (see room_event).
func _draw_event(id: int) -> Dictionary:
	var ev: Dictionary = band.get("events", {})
	var list: Array = ev.get("list", [])
	if list.is_empty() or float(ev.get("chance", 0.0)) <= 0.0:
		return {}
	var g := RandomNumberGenerator.new()
	g.seed = RngStreams.stream_seed(rng.code, "event:%d:%d" % [floor_index, id])
	if g.randf() >= float(ev.get("chance", 0.0)):
		return {}
	var pick: Dictionary = list[g.randi_range(0, list.size() - 1)]
	ev_event = str(pick.get("id", ""))
	return pick


func _ambush() -> void:
	var groups: Array = band.get("elite", {}).get("groups", []).filter(func(g): return not g.has("lore"))
	if groups.is_empty() or enemy_defs.is_empty():
		return
	var g: Dictionary = groups[(floor.index + room_id) % groups.size()]
	var types: Array = g.get("types", [])
	for k in types.size():
		var t: int = types[k]
		var a := TAU * k / maxf(types.size(), 1)
		var at := room.resolve_circle(Vector2(480, 300) + Vector2(cos(a), sin(a) * 0.6) * 200.0, float(enemy_defs[t].get("radius", 12.0)), false)
		var e := _add_enemy(t, at, float(g.get("hp", 1.0)), enemy_defs[t].get("boss", false))
		if e >= 0 and enemy_defs[t].get("boss", false):
			enemies.rank[e] = 1
	floor.room(room_id).cleared = false
	doors_open = false
	room_usage = 0.0
	room_tokens = 0.0
	ev_review.append([false, "ambush_start", null])


func _open_chest(p: Pickup) -> void:
	p.opened = true
	var r := floor.room(room_id)
	ev_opened.append([p.variant, r.chest_item, p.pos])
	if r.chest_item != null:
		give_item(r.chest_item)
	else:
		for k in r.chest_pickups.size():
			_add_pickup(r.chest_pickups[k], p.pos + Vector2(-26 + 52 * k, 30))
	objects_version += 1
	_store_pickups()


## A player projectile hit obstacle k: a screen loses hit points and bursts at zero, hurting the
## enemies around it (v0.2: "schermen ontploffen bij teveel bullets").
func _hit_obstacle(k: int, dmg: float) -> void:
	if k < 0 or k >= room.breakable.size() or room.breakable[k] == 0:
		return
	# v0.5 quirk: computers burst sooner where it is cold (screen_hp).
	var full := SCREEN_HP * (quirk("screen_hp") if floor_mode else 1.0)
	var hp: float = room.screen_hp.get(k, full)
	hp -= minf(dmg, SCREEN_HP)
	room.screen_hp[k] = hp
	if hp > 0.0:
		return
	var c := Vector2(room.obstacles[k].get_center())
	room.breakable[k] = 0
	room.remove_obstacle(k)
	pickups = pickups.filter(func(o): return o.kind != "note" or o.obstacle != k)
	_store_pickups()
	room.broken.append(c)
	room.broken_kinds.append(int(room.screen_kind.get(k, 0)))
	ev_broken.append(c)
	objects_version += 1
	explode(c, SCREEN_BLAST, stats.get_stat("damage") * SCREEN_DAMAGE, ProjectileManager.MAX_DEPTH)
	for e in enemies.count:
		if enemies.alive[e] == 0:
			continue
		var away: Vector2 = enemies.pos[e] - c
		var d := away.length()
		if d < SCREEN_BLAST + enemies.radius[e] and d > 0.001:
			enemies.pos[e] = room.resolve_circle(enemies.pos[e] + away / d * SCREEN_KNOCKBACK * maxf(0.0, 1.0 - d / (SCREEN_BLAST * 1.5)), enemies.radius[e], false)
			enemies.stun[e] = maxf(enemies.stun[e], 0.35)
	grid_dirty = true
	# The chain: every other computer within reach goes off a moment later.
	for j in room.breakable.size():
		if room.breakable[j] != 0 and j != k and Vector2(room.obstacles[j].get_center()).distance_to(c) <= CHAIN_REACH:
			var queued := false
			for q in _chain:
				if q[1] == j:
					queued = true
			if not queued:
				_chain.append([tick + CHAIN_TICKS, j])


## Sets off the computers whose chain moment has come (v0.3).
func _update_chain() -> void:
	if _chain.is_empty():
		return
	var due: Array = _chain.filter(func(q): return q[0] <= tick)
	_chain = _chain.filter(func(q): return q[0] > tick)
	for q in due:
		if q[1] < room.breakable.size() and room.breakable[q[1]] != 0:
			_hit_obstacle(q[1], SCREEN_HP)


## v0.17 debug: type indices every wave is made of instead (main.gd --types=); empty: the floor's.
var force_types: Array[int] = []


func _spawn_wave(w: int) -> void:
	if w >= room.waves.size():
		return
	var centre := Vector2(room.screen.size) / 2.0 + Vector2(0, RoomLayout.HUD_BAND / 2.0)
	var elite := floor.room(room_id).elite_hp if floor_mode and floor != null else 1.0
	var k_forced := 0
	for entry in room.waves[w]:
		var t: int = entry[0]
		# v0.17 debug (clips, screenshots: --types=): the waves are drawn from these types only.
		if not force_types.is_empty():
			t = force_types[k_forced % force_types.size()]
			k_forced += 1
		var at := Vector2(entry[1])
		# Never on top of a player who came in through a door: such a spawn moves to the
		# mirrored spot across the room.
		if at.distance_to(player_pos) < 120.0:
			at = room.resolve_circle(centre * 2.0 - at, float(enemy_defs[t].get("radius", 12.0)), false)
		# Only boss types grow as bosses (the managers' meeting, the duos of Greats); an elite swarm
		# of ordinary colleagues keeps the ordinary curve times its group factor.
		var e := _add_enemy(t, at, elite, enemy_defs[t].get("boss", false))
		if e >= 0 and enemy_defs[t].get("boss", false):
			enemies.rank[e] = 1
	# v0.7 room event "wave": more of the same, from the mirrored spots.
	var extra := int(round(room.waves[w].size() * (float(room_event.get("wave", 1.0)) - 1.0)))
	# v0.15p: an ordinary room stays at room_max with the extra wave (champions, bosses excepted).
	if not floor_mode or floor == null or floor.room(room_id).elite < 0:
		extra = mini(extra, room_max - room.waves[w].size())
	for k in clampi(extra, 0, room.waves[w].size()):
		var entry: Array = room.waves[w][k]
		var t: int = entry[0]
		var at := room.resolve_circle(centre * 2.0 - Vector2(entry[1]), float(enemy_defs[t].get("radius", 12.0)), false)
		if at.distance_to(player_pos) >= 120.0:
			_add_enemy(t, at, elite, enemy_defs[t].get("boss", false))


## One fixed tick. `move`: stick or WASD vector (length <= 1). `aim_dir`: 0-7 (right, then
## clockwise in 45-degree steps) or -1 for not shooting. `use`: the action button is held (v0.2:
## read a terminal, open a chest; it acts on the press).
func step(move: Vector2, aim_dir: int, use: bool = false, card: bool = false, power: bool = false) -> void:
	hold_use = use
	tick += 1
	enemies.now_tick = tick
	ev_senior = 0
	ev_exit_held = false
	ev_defeated.clear()
	ev_explosions.clear()
	ev_pickups.clear()
	ev_opened.clear()
	ev_broken.clear()
	ev_read = -1
	ev_room = false
	ev_floor = false
	ev_lore_room = false
	ev_infights.clear()
	ev_summoned = 0
	ev_moves.clear()
	ev_tells.clear()
	ev_lash.clear()
	ev_dodges.clear()
	ev_swings.clear()
	ev_kit.clear()
	ev_beam = false
	ev_shield_blocks.clear()
	ev_hits.clear()
	ev_strikes.clear()
	ev_duck = false
	ev_money.clear()
	ev_shop.clear()
	ev_vending.clear()
	ev_review.clear()
	ev_npc.clear()
	ev_card = false
	ev_active = ""
	ev_rams.clear()
	ev_event = ""
	ev_alarm = false
	ev_crash = ""
	ev_borrow = false
	ev_hosts = false
	ev_reactions.clear()
	ev_shockwave = []
	ev_card_boss = false
	ev_zaps.clear()
	ev_auras.clear()
	ev_blocked = 0
	ev_fired = 0
	ev_p_status.clear()
	ev_jams.clear()
	ev_parries.clear()
	ev_zones.clear()
	ev_level_up.clear()
	ev_note = []
	ev_final = false
	ev_heard.clear()
	ev_power_off = false
	events_this_tick = 0
	_explosions_this_tick = 0
	_hit_modules_this_tick = 0
	budget_exceeded = false
	aim = aim_dir
	lash_cd = maxf(lash_cd - DT, 0.0)
	_update_player_status()
	_move_player(move)
	if floor_mode:
		_update_pickups(use)
	else:
		# v0.12 the lash also works in the endless rooms (no pickups to use there).
		if use and not _use_prev:
			_lash()
		_use_prev = use
	_use_card(card)
	_update_senior(power)
	_auto_lash()
	_fire()
	_phase4_tick()
	_update_beam()
	_update_blades()
	_update_chain()
	_update_pulses()
	_update_vents()
	_update_familiars()
	_update_turrets()
	_update_enemies()
	_update_tethers()
	_update_zones()
	_update_triggers()
	enemies.build_grid()
	grid_dirty = false
	_update_projectiles()
	_flush_blasts()
	_process_kills()
	_flush_blasts()
	_update_volleys()
	_update_enemy_shots()
	max_live_projectiles = maxi(max_live_projectiles, proj.live)
	proj.compact()
	enemies.compact()
	eshots.compact()
	_check_level()
	_bill()
	_update_room()
	_phase4_anchor()
	if _hosts_to >= 0 and room_cleared_tick == tick:
		# The room was cleared on the same tick: the player stays (with the half heart).
		_hosts_to = -1
	if _hosts_to >= 0:
		# The hosts file: resolved to the last room visited, not this one.
		var to := _hosts_to
		_hosts_to = -1
		enter_room(to, -1)
		player_iframes = maxf(player_iframes, 1.5)
	if _floor_queued:
		_floor_queued = false
		start_floor(floor_index + 1)


## Token Spend (spec §9): the possessed enemies in the room bill tokens every tick.
func _bill() -> void:
	if token_rate <= 0.0 or player_dead or doors_open:
		return
	var tokens := 0.0
	for e in enemies.count:
		if enemies.alive[e] != 0:
			tokens += float(enemy_defs[enemies.type[e]].get("tokens", 1.0))
	var rate := token_rate * float(bill_cfg.get("rate", 1.0))
	invoice += tokens * rate * DT
	room_usage += tokens * rate * DT
	room_tokens = maxf(room_tokens, tokens)


func _move_player(move: Vector2) -> void:
	player_iframes = maxf(player_iframes - DT, 0.0)
	if player_dead:
		return
	if move.length_squared() > 1.0:
		move = move.normalized()
	var speed := stats.get_stat("moveSpeed") * Tuning.move_speed_px * senior_mult("speed") * p_move
	if _spin_left > 0.0:
		_spin_left -= DT
		speed *= float(cur_swing().get("spin_move", 1.0))
	if move.length_squared() > 0.01:
		_last_dir = move.normalized()
	if move_cfg.is_empty() and rush_left <= 0.0 and crash_left <= 0.0 and charge_left <= 0.0 and alarm_left <= 0.0 and daze <= 0.0:
		# Without movement items: exactly the v0.6 movement (the seed goldens pin it).
		player_vel = move * speed
		player_pos = room.resolve_circle(player_pos + move * speed * DT, PLAYER_BODY, doors_open)
	else:
		_move_special(move, speed)
	if doors_open:
		exit_door = room.exited_door(player_pos)


## v0.7 movement items: slide (inertia), bounce off walls, ram and knock enemies, break computers,
## the fire alarm, the deploy juice's rush and crash, and the shopping-cart charge.
func _move_special(move: Vector2, walk: float) -> void:
	daze = maxf(daze - DT, 0.0)
	alarm_left = maxf(alarm_left - DT, 0.0)
	if rush_left > 0.0:
		rush_left -= DT
		if rush_left <= 0.0:
			rush_left = 0.0
			crash_left = 0.0 if float(move_cfg.get("immune", 0.0)) >= 1.0 else float(_rush.get("crash", 0.0))
			if crash_left > 0.0:
				ev_crash = "rush"
	elif crash_left > 0.0:
		crash_left = maxf(crash_left - DT, 0.0)
	var charging := charge_left > 0.0
	var inertia := float(move_cfg.get("inertia", 0.0))
	if alarm_left > 0.0:
		inertia = maxf(inertia, ALARM_SLIDE)
	var want := move * walk * tempo()
	if charging:
		charge_left -= DT
		want = _charge_dir * walk * float(_charge.get("speed", 2.4))
		inertia = 0.0
	elif daze > 0.0:
		want = Vector2.ZERO
	player_vel = player_vel * inertia + want * (1.0 - inertia) if inertia > 0.0 else want
	player_vel = player_vel.limit_length(walk * MAX_VELOCITY)
	var fast := charging or player_vel.length() >= Tuning.move_speed_px * RAM_MIN_SPEED
	var ram := float(move_cfg.get("ram", 0.0))
	var knock := float(move_cfg.get("knockback", 0.0))
	if charging:
		ram = maxf(ram, float(_charge.get("damage", 0.0)))
		knock = maxf(knock, float(_charge.get("knockback", 0.0)))
	var target := player_pos + player_vel * DT
	# Things breaking: a computer in the way of a ram bursts (and sets off its neighbours).
	if fast and (ram > 0.0 or knock > 0.0):
		for k in room.breakable.size():
			if room.breakable[k] != 0 and Rect2(room.obstacles[k]).grow(PLAYER_BODY + 2.0).has_point(target):
				_hit_obstacle(k, SCREEN_HP)
	var res := room.resolve_circle(target, PLAYER_BODY, doors_open)
	var push := res - target
	if push.length_squared() > 0.01:
		var n := push.normalized()
		var into := -player_vel.dot(n)
		if into > 0.0:
			var bounce := float(move_cfg.get("bounce", 0.0))
			player_vel += n * into * (1.0 + bounce)
			var immune := float(move_cfg.get("immune", 0.0)) >= 1.0
			if charging:
				charge_left = 0.0
				if not immune:
					daze = maxf(daze, float(_charge.get("crash", 0.5)))
					ev_crash = "wall"
			elif not immune and into >= walk * 0.9 and float(move_cfg.get("wall_stun", 0.0)) > 0.0 and daze <= 0.0:
				daze = float(move_cfg["wall_stun"])
				ev_crash = "wall"
	player_pos = res
	if fast and (ram > 0.0 or knock > 0.0):
		_ram(ram, knock, charging)
	# The hoverboard: moving fast in a fight long enough sets off the fire alarm.
	var alarm_after := float(move_cfg.get("alarm", 0.0))
	if alarm_after > 0.0 and not doors_open and alarm_left <= 0.0 and player_vel.length() >= walk * 0.8:
		alarm_meter += DT
		if alarm_meter >= alarm_after:
			alarm_meter = 0.0
			_fire_alarm()


## The player's speed factor from the deploy juice: up during the rush, down in the crash.
func tempo() -> float:
	if rush_left > 0.0:
		return float(_rush.get("speed", 1.0))
	if crash_left > 0.0:
		return float(_rush.get("crash_mult", 1.0))
	return 1.0


## The fire-rate factor of the same.
func _fire_tempo() -> float:
	return _base_tempo() * p_fire


## v0.16 the swing's tempo: the same, with the player statuses' swing factor.
func _swing_tempo() -> float:
	return _base_tempo() * p_swing


func _base_tempo() -> float:
	if rush_left > 0.0:
		return float(_rush.get("fire", 1.0)) * senior_mult("fire")
	if crash_left > 0.0:
		return float(_rush.get("crash_mult", 1.0)) * senior_mult("fire")
	return senior_mult("fire")


## Runs into every enemy within reach: `ram` x the player's damage and a push of `knock` units
## along the player's way. An enemy knocked into others takes them along (RAM_CHAIN_DEPTH, the
## spec's recursion cap). Bosses and champions barely move, and the player bounces off them.
func _ram(ram: float, knock: float, charging: bool) -> void:
	var dir := player_vel.normalized() if player_vel.length_squared() > 0.01 else _last_dir
	for e in enemies.count:
		if enemies.alive[e] == 0:
			continue
		var reach := enemies.radius[e] + PLAYER_BODY + 6.0
		if enemies.pos[e].distance_squared_to(player_pos) > reach * reach:
			continue
		var id: int = enemies.id[e]
		if tick - int(_rammed.get(id, -100000)) < int(RAM_COOLDOWN * TICKS_PER_SECOND):
			continue
		_rammed[id] = tick
		ev_rams.append(enemies.pos[e])
		var big: bool = enemies.rank[e] > 0 or enemy_defs[enemies.type[e]].get("boss", false)
		if ram > 0.0:
			damage_enemy(e, _damage * ram, 0)
		if enemies.alive[e] != 0 and knock > 0.0 and (charging or not big):
			_knock(e, dir, knock, 0)
		if big and not charging:
			# A boss does not budge: the player bounces off, and still gets hurt by it
			# (_just_rammed never shields from a boss or champion outside a charge).
			player_vel = -player_vel * 0.6
	grid_dirty = true


func _knock(e: int, dir: Vector2, dist: float, depth: int) -> void:
	var big: bool = enemies.rank[e] > 0 or enemy_defs[enemies.type[e]].get("boss", false)
	var d := dist * (0.2 if big else 1.0)
	var from: Vector2 = enemies.pos[e]
	enemies.pos[e] = room.resolve_circle(from + dir * d, enemies.radius[e], false)
	enemies.stun[e] = maxf(enemies.stun[e], 0.3)
	if depth >= RAM_CHAIN_DEPTH or d < 16.0:
		return
	var to: Vector2 = enemies.pos[e]
	for o in enemies.count:
		if o == e or enemies.alive[o] == 0:
			continue
		var p: Vector2 = enemies.pos[o]
		if Geometry2D.get_closest_point_to_segment(p, from, to).distance_to(p) > enemies.radius[o] + enemies.radius[e]:
			continue
		var id: int = enemies.id[o]
		if int(_rammed.get(id, -100000)) == tick:
			continue
		_rammed[id] = tick
		ev_rams.append(p)
		damage_enemy(o, _damage * RAM_CHAIN_SHARE, 0)
		if enemies.alive[o] != 0:
			var away := (p - from).normalized() if p.distance_squared_to(from) > 0.01 else dir
			_knock(o, (away + dir).normalized(), d * 0.6, depth + 1)


## v0.17 a shot that lands pushes the colleague a little along its flight (Tuning.shot_knock units
## for a shot of the player's own damage, scaled 0.6-1.8 by the shot's damage; a champion a third,
## a boss and a colleague in its dash not at all, so a charge stays a charge). No stun. The grid is
## not rebuilt for it (a few units, far under a cell; a rebuild per landed shot cost the fuzzer's
## frame time): the next tick builds it anew.
func _shot_knock(e: int, vel: Vector2, dmg: float) -> void:
	if Tuning.shot_knock <= 0.0 or vel.length_squared() < 0.0001 or enemies.alive[e] == 0:
		return
	if enemy_defs[enemies.type[e]].get("boss", false) or enemies.mv_state[e] == EnemyPool.MV_DASH:
		return
	var f := clampf(dmg / maxf(_damage, 0.01), 0.6, 1.8)
	var d := Tuning.shot_knock * f * (0.34 if enemies.rank[e] > 0 else 1.0)
	enemies.pos[e] = room.resolve_circle(enemies.pos[e] + vel.normalized() * d, enemies.radius[e], false)


## The fire alarm: the sprinklers wet every enemy in the room (wet + shock, anyone?), they panic
## (faster, ALARM_PANIC) and the floor turns slippery (ALARM_SLIDE) for ALARM_SECONDS.
func _fire_alarm() -> void:
	alarm_left = ALARM_SECONDS
	ev_alarm = true
	var wet := statuses.index_of("wet")
	if wet < 0:
		return
	for e in enemies.count:
		if enemies.alive[e] != 0:
			apply_status(e, wet, ALARM_SECONDS, ProjectileManager.MAX_DEPTH, false)


## Whether enemy slot `e` was rammed a moment ago (its contact does not hurt then: you ran it over).
func _just_rammed(e: int) -> bool:
	if _rammed.is_empty() or enemies.rank[e] > 0 or enemy_defs[enemies.type[e]].get("boss", false):
		return false
	return tick - int(_rammed.get(enemies.id[e], -100000)) < int(RAM_SAFE * TICKS_PER_SECOND)


func _fire() -> void:
	fire_cd -= DT
	_blade_cd = maxf(_blade_cd - DT, 0.0)
	# v0.16 the second half of a twin swing (on its own clock, whatever the fire button does).
	while not _twin_queue.is_empty() and int(_twin_queue[0][0]) <= tick:
		var q: Array = _twin_queue.pop_front()
		var tw := cur_swing()
		if not tw.is_empty() and not player_dead:
			_melee = true
			_swing_at(tw, q[1], float(q[2]), int(q[3]))
			_melee = false
	if aim < 0 or player_dead:
		fire_cd = maxf(fire_cd, 0.0)
		_hold_t = 0.0
		return
	# v0.13 the beam fills while the player fires, and fires itself when full.
	if not beam_cfg.is_empty() and beam_left <= 0.0:
		beam_charge += DT
		if beam_charge >= float(beam_cfg.get("charge", 3.0)):
			beam_charge = 0.0
			beam_left = float(beam_cfg.get("time", 0.6))
			beam_dir = DIRS8[aim]
			ev_beam = true
	if fire_cd > 0.0:
		return
	if release_left > 0.0 and _blade_cd <= 0.0:
		_blade_cd = BLADE_GAP
		blades.append([player_pos + DIRS8[aim] * 10.0, DIRS8[aim], BLADE_LIFE, {}])
	var sw := cur_swing()
	var in_reach := not sw.is_empty() and _swing_in_reach()
	# v0.16 a held swing (the flip chart): fire held that long with a colleague in reach, then it swings.
	var hold := float(sw.get("hold", 0.0))
	if hold > 0.0:
		_hold_t = _hold_t + DT if in_reach else 0.0
		if in_reach and _hold_t < hold:
			fire_cd = maxf(fire_cd, 0.0)
			return
	if in_reach:
		_hold_t = 0.0
		_melee = true
		_swing()
		_melee = false
		fire_cd = maxf(fire_cd + float(sw.get("rate", 1.0)) / (stats.get_stat("fireRate") * _swing_tempo()), -DT)
		_noise()
		return
	var volley: Array = [Shot.new(DIRS8[aim], 1.0)]
	for m in build.fire:
		m.on_fire(self, volley)
		# Capped after every module, so stacked multishots never build a huge list first.
		if volley.size() > VOLLEY_CAP:
			for k in range(VOLLEY_CAP, volley.size()):
				volley[k % VOLLEY_CAP].dmg = minf(volley[k % VOLLEY_CAP].dmg + volley[k].dmg, ProjectileManager.MAX_DAMAGE)
			volley.resize(VOLLEY_CAP)
	var dmg := hit_damage()
	# v0.16 Deadline Panic on the player: a wilder aim (combat stream, only while it is on).
	if p_spread > 0.0:
		for s in volley:
			s.dir = s.dir.rotated(deg_to_rad(rng.combat.randf_range(-p_spread, p_spread)))
	for s in volley:
		spawn_projectile(player_pos + s.dir * 6.0, s.dir, dmg * s.dmg, 0, -1)
	ev_fired = volley.size()
	# At most one volley per tick: a fire rate above 60/s must not bank an ever-growing debt.
	fire_cd = maxf(fire_cd + 1.0 / (stats.get_stat("fireRate") * _fire_tempo()), -DT)
	_noise()


## A new projectile at `dep`; runs the spawn modules (shape and counters). -1 when it merged
## (or, with nothing live to merge into, landed as flat damage on the nearest enemy).
func spawn_projectile(p: Vector2, dir: Vector2, dmg: float, dep: int, skip_id: int) -> int:
	var i := proj.add(p, dir, _shot_speed_px, dmg, _range_px if dep == 0 else _child_range_px, dep)
	if i == -2:
		var near := enemies.nearest(p, 64.0)
		if near >= 0:
			flat_damage(near, dmg)
	if i < 0:
		return -1
	if skip_id >= 0:
		proj.add_hit(i, skip_id)
	for m in build.spawn_mods:
		m.on_spawn(self, i)
	return i


## Modules spawn through here (split, chain, kill_burst). Spec §5.4: past depth MAX_DEPTH the
## spawn becomes flat damage on `flat_target` (an enemy slot; when it is -1 or already defeated,
## the nearest other enemy within 48 px). Every spawn counts toward the event budget.
func spawn_child(parent_depth: int, p: Vector2, dir: Vector2, dmg: float, skip_id: int, flat_target: int) -> int:
	_count_event()
	if parent_depth + 1 > ProjectileManager.MAX_DEPTH:
		proj.flat_conversions += 1
		if flat_target < 0 or enemies.alive[flat_target] == 0:
			flat_target = enemies.nearest(p, 48.0, skip_id)
		if flat_target >= 0:
			flat_damage(flat_target, dmg * CHILD_DAMP)
		return -1
	return spawn_projectile(p, dir, dmg * CHILD_DAMP, parent_depth + 1, skip_id)


## For modules that spawn many children at once (split, kill_burst): true when the 600 cap is
## reached, so the caller can merge all of them with merge_children() in one step instead of
## spawning each one only to merge it (a split storm at the cap made 7000 spawns in one tick).
func projectiles_full() -> bool:
	return proj.live >= ProjectileManager.MAX_ACTIVE


## Merges `n` would-be children of total damage `dmg` into one live projectile (or flat damage
## near `p` when none can take it). Counts as n spawns and n merges, and as one event.
## Only valid at the cap (projectiles_full()). The merge is O(1), so it is one event, not n.
func merge_children(n: int, dmg: float, p: Vector2) -> void:
	assert(projectiles_full())
	_count_event()
	dmg *= CHILD_DAMP
	proj.spawned_total += n
	if not proj.merge(dmg):
		var near := enemies.nearest(p, 64.0)
		if near >= 0:
			flat_damage(near, dmg)
	proj.merges += n - 1


## The damage of one player hit: the damage stat with the v0.4 item-stacking factor. Modules
## use this, not the raw stat, so every player hit shares the diminishing returns.
func hit_damage() -> float:
	return _damage * hunt_mult() * senior_mult("damage")


## v0.13 the hunt: 1 + per_kill per colleague in the streak, at most 1 + max.
func hunt_mult() -> float:
	if hunt_cfg.is_empty() or hunt_stacks <= 0:
		return 1.0
	# The streak lasts while the hunt goes on: past the window without a catch, it is over.
	if tick - hunt_last > int(float(hunt_cfg.get("window", 3.0)) * TICKS_PER_SECOND):
		return 1.0
	return 1.0 + minf(hunt_stacks * float(hunt_cfg.get("per_kill", 0.1)), float(hunt_cfg.get("max", 0.5)))


## v0.13 melee: true when a colleague (its body) or an enemy shot is within the swing's reach in
## its arc round the aim.
func _swing_in_reach() -> bool:
	var sw := cur_swing()
	var dir: Vector2 = DIRS8[aim]
	var reach := float(sw.get("reach", 60.0))
	var half := deg_to_rad(float(sw.get("arc", 120.0))) * 0.5
	for e in enemies.count:
		if enemies.alive[e] != 0 and _in_arc(_body_point(e, player_pos), reach + _body_reach(e), dir, half):
			return true
	if float(sw.get("deflect", 1.0)) > 0.0:
		for i in eshots.count:
			if eshots.dead[i] == 0 and _in_arc(eshots.pos[i], reach, dir, half):
				return true
	return false


## v0.14 the swing in force: the carried items' swing, and while transformed the tier's swing over
## it (per number the largest; the swing time the shortest).
func cur_swing() -> Dictionary:
	if senior_tier <= 0:
		return swing_cfg
	var ts: Dictionary = _senior_tier_cfg().get("swing", {})
	if ts.is_empty():
		return swing_cfg
	var out := swing_cfg.duplicate()
	for k in ts:
		var v := float(ts[k])
		if (k == "wave" or k == "shock") and float(out.get(k, 0.0)) > 0.0 and v > 0.0:
			out[k] = minf(float(out[k]), v)
		else:
			out[k] = (minf(float(out.get(k, v)), v) if k == "rate" else maxf(float(out.get(k, v)), v))
	# A transformed swing knocks back: a carried lasso's pull does not turn it into a vacuum.
	if not ts.has("pull"):
		out["pull"] = 0.0
	# v0.15 and it hits everyone in its arc (a whip's single target widens), as a swing, not a hop.
	if not ts.has("targets"):
		out.erase("targets")
	if not ts.has("dash"):
		out.erase("dash")
	return out


func _in_arc(p: Vector2, reach: float, dir: Vector2, half: float) -> bool:
	var d := p - player_pos
	var l := d.length()
	if l > reach:
		return false
	# v0.15 a full circle (Hank's slam) also reaches straight behind (angle_to gives PI there).
	return l < 6.0 or half >= PI - 0.001 or absf(dir.angle_to(d)) <= half


## v0.13 a swing: every colleague in the arc is hit and knocked back, every enemy shot in it swatted.
## v0.16 (docs/plans/v0.16.md §2.2): a spin goes all the way round (and slows your feet for the
## swing), a twin swing hits the left half now and the right half `twin` s later.
func _swing() -> void:
	var sw := cur_swing()
	var dir: Vector2 = DIRS8[aim]
	var half := deg_to_rad(float(sw.get("arc", 120.0))) * 0.5
	if float(sw.get("spin", 0.0)) > 0.0:
		half = PI
		_spin_left = maxf(float(sw.get("rate", 1.0)) / maxf(stats.get_stat("fireRate") * _swing_tempo(), 0.001), 0.2)
	# v0.15 the Desk Hop: the swing is a hop through the colleagues in its way.
	if float(sw.get("dash", 0.0)) > 0.0:
		_desk_hop(sw, dir, hit_damage() * float(sw.get("damage", 2.0)))
		_swing_count += 1
		_swing_extras(sw, dir)
		return
	var twin := float(sw.get("twin", 0.0))
	if twin > 0.0 and half < PI:
		var th := half * 0.5
		_swing_at(sw, dir.rotated(-th), th, _swing_count + 1)
		if _twin_queue.size() < 8:
			_twin_queue.append([tick + maxi(int(twin * TICKS_PER_SECOND), 1), dir.rotated(th), th, _swing_count + 1])
	else:
		_swing_at(sw, dir, half, _swing_count + 1)
	_swing_count += 1
	_swing_extras(sw, dir)


## `num`: the swing's number (1-based; both halves of a twin share it) for every n-th effects.
func _swing_at(sw: Dictionary, dir: Vector2, half: float, num: int) -> void:
	var reach := float(sw.get("reach", 60.0))
	var dmg := hit_damage() * float(sw.get("damage", 2.0))
	var knock := float(sw.get("knockback", 30.0))
	var pull := float(sw.get("pull", 0.0))
	# v0.16 every `combo`-th swing hits harder and stuns (the binder's snap).
	var combo := int(sw.get("combo", 0.0))
	var is_combo := combo > 0 and num % combo == 0
	if is_combo:
		dmg *= float(sw.get("combo_damage", 1.0))
	# v0.15 targets: only the n nearest colleagues in the arc (a whip strikes one).
	var struck: Array[int] = []
	for e in enemies.count:
		if enemies.alive[e] != 0 and _in_arc(_body_point(e, player_pos), reach + _body_reach(e), dir, half):
			struck.append(e)
	var targets := int(sw.get("targets", 0.0))
	# v0.16 a thrust pierces: the `pierce` + 1 nearest along it (a cap, not a whip).
	var cap := targets
	if cap <= 0 and float(sw.get("pierce", 0.0)) > 0.0:
		cap = int(sw.get("pierce", 0.0)) + 1
	if (cap > 0 and struck.size() > cap) or (float(sw.get("chain", 0.0)) > 0.0 and struck.size() > 1):
		var at := player_pos
		struck.sort_custom(func(a: int, b: int) -> bool: return enemies.pos[a].distance_squared_to(at) < enemies.pos[b].distance_squared_to(at))
		if cap > 0 and struck.size() > cap:
			struck.resize(cap)
	# Where the nearest was struck, before a pull moves it (the cable's end, the chain's start).
	var hit_pos: Vector2 = enemies.pos[struck[0]] if not struck.is_empty() else player_pos + dir * reach
	for e in struck:
		var away: Vector2 = enemies.pos[e] - player_pos
		var big: bool = enemy_defs[enemies.type[e]].get("boss", false)
		if pull > 0.0 and not big:
			# v0.14 a lasso: pulled in towards just in front of the player, in steps of at most 8
			# units (never through a desk); one already that close stays.
			var near := PLAYER_BODY + enemies.radius[e] + 10.0
			var unit := away.normalized() if away.length_squared() > 0.01 else dir
			var way := (away.length() - near) * clampf(pull, 0.0, 1.0)
			if way > 0.0:
				var steps := maxi(int(ceil(way / 8.0)), 1)
				for st in steps:
					enemies.pos[e] = room.resolve_circle(enemies.pos[e] - unit * (way / steps), enemies.radius[e], false)
				grid_dirty = true
		elif knock > 0.0 and not big:
			# In steps of at most 8 units, so a knock never pops a colleague through a desk.
			var unit := away.normalized() if away.length_squared() > 0.01 else dir
			var steps := maxi(int(ceil(knock / 8.0)), 1)
			for st in steps:
				enemies.pos[e] = room.resolve_circle(enemies.pos[e] + unit * (knock / steps), enemies.radius[e], false)
			grid_dirty = true
		damage_enemy(e, dmg, 0)
		if enemies.alive[e] != 0:
			if is_combo and float(sw.get("combo_stun", 0.0)) > 0.0:
				enemies.stun[e] = maxf(enemies.stun[e], float(sw.get("combo_stun", 0.0)))
			_swing_status(e, num)
	var parry := float(sw.get("parry", 0.0))
	if float(sw.get("deflect", 1.0)) > 0.0:
		for i in eshots.count:
			if eshots.dead[i] == 0 and _in_arc(eshots.pos[i], reach, dir, half):
				if parry > 0.0 or float(sw.get("parry_damage", 0.0)) > 0.0:
					_reflect(i, float(sw.get("parry_damage", 1.0)), dir)
				else:
					eshots.dead[i] = 1
	# v0.16 a parry: for `parry` s shots that come into the arc are batted back at the shooter.
	if parry > 0.0:
		_parry_left = parry
		_parry_dir = dir
		_parry_reach = reach
		_parry_half = half
	ev_fired = 1
	if targets > 0:
		# v0.15 a whip: a cable out to the one it struck (or to its full reach on a swatted shot).
		ev_kit.append(["whip", player_pos, hit_pos])
	else:
		ev_swings.append([player_pos, dir.angle(), reach, half * 2.0])
	_whip_chain(sw, struck, dmg, hit_pos)
	# v0.14 a lunge: after the blow lands, the player steps into it (in steps, never through a desk).
	var lunge := float(sw.get("lunge", 0.0))
	if lunge > 0.0:
		var lsteps := maxi(int(ceil(lunge / 8.0)), 1)
		for st in lsteps:
			player_pos = room.resolve_circle(player_pos + dir * (lunge / lsteps), PLAYER_BODY, doors_open)


## v0.16 a swing's statuses on a struck colleague: each carried swing's own, with its chance (the
## combat stream, drawn only below 1) and on every `every`-th swing only when it has one.
func _swing_status(e: int, num: int) -> void:
	for st in swing_statuses:
		var every := int(st[3])
		if every > 0 and num % every != 0:
			continue
		if float(st[1]) < 1.0 and rng.combat.randf() >= float(st[1]):
			continue
		apply_status(e, int(st[0]), float(st[2]), 0)


## v0.16 an enemy shot batted back: it becomes one of the player's shots, flying back the way it
## came, for `mult` x a shot's damage.
func _reflect(i: int, mult: float, dir: Vector2) -> void:
	eshots.dead[i] = 1
	var v: Vector2 = eshots.vel[i]
	var back := -v.normalized() if v.length_squared() > 0.01 else dir
	var at: Vector2 = eshots.pos[i] + back * 4.0
	if not room.is_open(at):
		return
	spawn_projectile(at, back, hit_damage() * maxf(mult, 0.1), 0, -1)
	if ev_parries.size() < 16:
		ev_parries.append(eshots.pos[i])


## v0.14 every `wave`-th swing also sends a crescent flying along the aim; v0.15 every
## `shock`-th one a shockwave round the player.
func _swing_extras(sw: Dictionary, dir: Vector2) -> void:
	var wave := int(sw.get("wave", 0.0))
	if wave > 0 and _swing_count % wave == 0:
		blades.append([player_pos + dir * 10.0, dir, BLADE_LIFE, {}, hit_damage() * float(sw.get("wave_damage", 2.0)), WAVE_RADIUS, WAVE_SPEED])
	var shock := int(sw.get("shock", 0.0))
	if shock > 0 and _swing_count % shock == 0:
		_shockwave(float(sw.get("shock_radius", 90.0)), hit_damage() * float(sw.get("shock_damage", 1.5)))


## v0.15 a shockwave round the player (Hank's slam): every colleague whose body it reaches is hit
## and knocked out (bosses stand), every enemy shot in it swatted.
func _shockwave(radius: float, dmg: float) -> void:
	for e in enemies.count:
		if enemies.alive[e] == 0:
			continue
		var away: Vector2 = enemies.pos[e] - player_pos
		if away.length() > radius + enemies.radius[e]:
			continue
		if not enemy_defs[enemies.type[e]].get("boss", false):
			var unit := away.normalized() if away.length_squared() > 0.01 else Vector2.RIGHT
			var steps := maxi(int(ceil(SHOCK_KNOCK / 8.0)), 1)
			for st in steps:
				enemies.pos[e] = room.resolve_circle(enemies.pos[e] + unit * (SHOCK_KNOCK / steps), enemies.radius[e], false)
			grid_dirty = true
		damage_enemy(e, dmg, 0)
	for i in eshots.count:
		if eshots.dead[i] == 0 and eshots.pos[i].distance_to(player_pos) <= radius:
			eshots.dead[i] = 1
	ev_kit.append(["shock", player_pos, radius])


## v0.15 the Desk Hop (Jonathan): the player hops `dash` units along the aim in small steps (a desk
## or a wall ends the hop), untouchable meanwhile; every colleague whose body the hop passes is
## hit once and shoved aside. Shots in the swing's arc are swatted first, as by any swing.
func _desk_hop(sw: Dictionary, dir: Vector2, dmg: float) -> void:
	var reach := float(sw.get("reach", 60.0))
	var half := deg_to_rad(float(sw.get("arc", 120.0))) * 0.5
	if float(sw.get("deflect", 1.0)) > 0.0:
		for i in eshots.count:
			if eshots.dead[i] == 0 and _in_arc(eshots.pos[i], reach, dir, half):
				eshots.dead[i] = 1
	var from := player_pos
	var dash := float(sw.get("dash", 0.0))
	var steps := maxi(int(ceil(dash / 4.0)), 1)
	var passed: Array[int] = []
	# Those already touching the body are passed too (a hop into a desk still lands its blow).
	for e in enemies.count:
		if enemies.alive[e] != 0 and enemies.pos[e].distance_to(player_pos) <= PLAYER_BODY + enemies.radius[e] + DASH_PAD:
			passed.append(e)
	for st in steps:
		var nxt := room.resolve_circle(player_pos + dir * (dash / steps), PLAYER_BODY, doors_open)
		if nxt.distance_squared_to(player_pos) < 0.25:
			break
		player_pos = nxt
		for e in enemies.count:
			if enemies.alive[e] != 0 and not passed.has(e) and enemies.pos[e].distance_to(player_pos) <= PLAYER_BODY + enemies.radius[e] + DASH_PAD:
				passed.append(e)
	# Untouchable only for a hop that went somewhere (a hop held into a wall is no shield).
	# At most half the hop's own cooldown, so no fire rate turns the hops into a lasting shield.
	if player_pos.distance_to(from) > 4.0:
		var cd := float(sw.get("rate", 1.0)) / maxf(stats.get_stat("fireRate") * _fire_tempo(), 0.001)
		player_iframes = maxf(player_iframes, minf(DASH_IFRAMES, cd * 0.5))
	var knock := float(sw.get("knockback", 0.0))
	var side := Vector2(-dir.y, dir.x)
	for e in passed:
		if knock > 0.0 and not enemy_defs[enemies.type[e]].get("boss", false):
			# Shoved to the side the colleague already stood on, in steps (never through a desk).
			var unit := side if side.dot(enemies.pos[e] - player_pos) >= 0.0 else -side
			var ksteps := maxi(int(ceil(knock / 8.0)), 1)
			for st in ksteps:
				enemies.pos[e] = room.resolve_circle(enemies.pos[e] + unit * (knock / ksteps), enemies.radius[e], false)
			grid_dirty = true
		damage_enemy(e, dmg, 0)
	ev_fired = 1
	ev_kit.append(["dash", from, player_pos])
	# v0.16 each dash takes a second off Monday on you (docs/plans/v0.16.md §5.2).
	if statuses.index_of("monday") >= 0 and player_pos.distance_to(from) > 4.0:
		var mk := statuses.index_of("monday")
		p_status[mk] = maxf(p_status[mk] - 1.0, 0.0)


## v0.15 the whip's chain (Vera): from the struck colleague the hit jumps to the nearest other
## within `chain_range`, `chain` times (at most the recursion depth), each for `chain_damage` x
## the swing's damage.
func _whip_chain(sw: Dictionary, struck: Array[int], dmg: float, from: Vector2) -> void:
	var jumps := mini(int(sw.get("chain", 0.0)), ProjectileManager.MAX_DEPTH)
	if jumps <= 0 or struck.is_empty():
		return
	var span := float(sw.get("chain_range", 80.0))
	var cd := dmg * float(sw.get("chain_damage", 0.7))
	var done: Array[int] = []
	done.assign(struck)
	# The first jump starts where the struck one stood when the cable hit (before its pull).
	var at := from
	for j in jumps:
		var best := -1
		var best_d := INF
		for e in enemies.count:
			if enemies.alive[e] == 0 or done.has(e):
				continue
			var d: float = enemies.pos[e].distance_to(at)
			if d <= span + enemies.radius[e] and d < best_d:
				best = e
				best_d = d
		if best < 0:
			return
		ev_kit.append(["chain", at, enemies.pos[best]])
		damage_enemy(best, cd, 0)
		done.append(best)
		at = enemies.pos[best]


## v0.14 the Super Senior: the meter's goal.
## v0.15b (design v0.15 topic 1, option A): with `needs_item` in the levels config the run has the
## meter only while it carries an item whose `senior` block has `bar` (a theme's legendary item).
func senior_enabled() -> bool:
	if senior_cfg.is_empty():
		return false
	return not senior_cfg.get("needs_item", false) or float(_senior_item.get("bar", 0.0)) > 0.0


func senior_need() -> float:
	return maxf(float(senior_cfg.get("need", 20.0)), 1.0)


## True when the power button would transform the player now.
func senior_ready() -> bool:
	return senior_enabled() and senior_tier == 0 and not player_dead and senior_meter >= senior_need()


## The meter's fill, 0..1.
func senior_fill() -> float:
	return clampf(senior_meter / senior_need(), 0.0, 1.0)


func _senior_tier_cfg() -> Dictionary:
	var tiers: Array = senior_cfg.get("tiers", [])
	return tiers[senior_tier - 1] if senior_tier > 0 and senior_tier <= tiers.size() else {}


## A factor of the active tier (damage, fire, speed); 1 when not transformed.
func senior_mult(key: String) -> float:
	if senior_tier <= 0:
		return 1.0
	return float(_senior_tier_cfg().get(key, 1.0))


## The tier the next transformation reaches (1-based).
func senior_next() -> int:
	var n: int = (senior_cfg.get("tiers", []) as Array).size()
	return clampi(senior_count + 1 + int(_senior_item.get("tier", 0.0)), 1, maxi(n, 1))


func _update_senior(power: bool) -> void:
	if senior_cfg.is_empty():
		return
	if power and not _power_prev and senior_ready() and not (senior_cfg.get("tiers", []) as Array).is_empty():
		_transform()
	_power_prev = power
	if senior_tier <= 0:
		return
	senior_left -= DT
	if senior_left <= 0.0 or player_dead:
		senior_tier = 0
		senior_left = 0.0
		return
	# The aura (tiers 4 and 5): damage per second to every colleague close by.
	var aura := float(_senior_tier_cfg().get("aura", 0.0))
	if aura > 0.0:
		var reach := float(_senior_tier_cfg().get("aura_reach", 90.0))
		var dmg := hit_damage() * aura * DT
		for e in enemies.count:
			if enemies.alive[e] != 0 and enemies.pos[e].distance_to(player_pos) <= reach + enemies.radius[e]:
				damage_enemy(e, dmg, 0)


## The transformation: the next tier, its time, the meter empty, and the shockwave.
func _transform() -> void:
	senior_tier = senior_next()
	senior_count += 1
	senior_left = float(_senior_tier_cfg().get("time", 6.0)) + float(_senior_item.get("time", 0.0))
	senior_time = senior_left
	senior_meter = 0.0
	ev_senior = senior_tier
	player_iframes = maxf(player_iframes, float(senior_cfg.get("iframes", 0.6)))
	var radius := float(senior_cfg.get("shock", 150.0))
	var knock := float(senior_cfg.get("knock", 60.0))
	var dmg := hit_damage() * float(senior_cfg.get("shock_damage", 3.0))
	for i in eshots.count:
		if eshots.dead[i] == 0 and eshots.pos[i].distance_to(player_pos) <= radius:
			eshots.dead[i] = 1
	for e in enemies.count:
		if enemies.alive[e] == 0 or enemies.pos[e].distance_to(player_pos) > radius + enemies.radius[e]:
			continue
		if knock > 0.0 and not enemy_defs[enemies.type[e]].get("boss", false):
			var away: Vector2 = enemies.pos[e] - player_pos
			var unit := away.normalized() if away.length_squared() > 0.01 else _last_dir
			var steps := maxi(int(ceil(knock / 8.0)), 1)
			for st in steps:
				enemies.pos[e] = room.resolve_circle(enemies.pos[e] + unit * (knock / steps), enemies.radius[e], false)
			grid_dirty = true
		damage_enemy(e, dmg, 0)


## v0.13 the live beam: it follows the aim, burns every colleague within half its width of the
## line (walls stop it, furniture does not), and clears the enemy shots on it.
func _update_beam() -> void:
	if beam_left <= 0.0:
		return
	beam_left -= DT
	if player_dead:
		beam_left = 0.0
		return
	if aim >= 0:
		beam_dir = DIRS8[aim]
	var a := player_pos
	var b := beam_end()
	# Lore phase 4 improvement round: a beam is loud too (a blind boss hears it, every 0.25 s).
	if tick % 15 == 0:
		_noise()
	var half := float(beam_cfg.get("width", 24.0)) * 0.5
	var dmg := hit_damage() * float(beam_cfg.get("damage", 8.0)) * DT
	for e in enemies.count:
		if enemies.alive[e] == 0:
			continue
		if enemies.hurt_w[e] > 0.0:
			if _touches(e, a, b, half):
				damage_enemy(e, dmg, 0)
			continue
		var q: Vector2 = Geometry2D.get_closest_point_to_segment(enemies.pos[e], a, b)
		if q.distance_to(enemies.pos[e]) <= half + enemies.radius[e]:
			damage_enemy(e, dmg, 0)
	for i in eshots.count:
		if eshots.dead[i] == 0 and Geometry2D.get_closest_point_to_segment(eshots.pos[i], a, b).distance_to(eshots.pos[i]) <= half:
			eshots.dead[i] = 1


## Where the beam ends: `length` along its direction, or the room's wall.
func beam_end() -> Vector2:
	var length := float(beam_cfg.get("length", 520.0))
	var inner := Rect2(room.inner)
	var t := length
	if beam_dir.x > 0.001:
		t = minf(t, (inner.end.x - player_pos.x) / beam_dir.x)
	elif beam_dir.x < -0.001:
		t = minf(t, (inner.position.x - player_pos.x) / beam_dir.x)
	if beam_dir.y > 0.001:
		t = minf(t, (inner.end.y - player_pos.y) / beam_dir.y)
	elif beam_dir.y < -0.001:
		t = minf(t, (inner.position.y - player_pos.y) / beam_dir.y)
	# The inner walls of a closet or hallway stop it too (slab test per wall block).
	for b in room.wall_blocks:
		var hit := _ray_box(player_pos, beam_dir, Rect2(b))
		if hit >= 0.0:
			t = minf(t, hit)
	return player_pos + beam_dir * maxf(t, 0.0)


## The distance along `dir` (a unit vector) from `p` to box `b`, or -1 when the ray misses it.
static func _ray_box(p: Vector2, dir: Vector2, b: Rect2) -> float:
	var t0 := -INF
	var t1 := INF
	for ax in 2:
		var o: float = p[ax]
		var dv: float = dir[ax]
		var lo: float = b.position[ax]
		var hi: float = b.end[ax]
		if absf(dv) < 0.000001:
			if o < lo or o > hi:
				return -1.0
			continue
		var a := (lo - o) / dv
		var c := (hi - o) / dv
		t0 = maxf(t0, minf(a, c))
		t1 = minf(t1, maxf(a, c))
	if t1 < maxf(t0, 0.0):
		return -1.0
	return maxf(t0, 0.0)


## v0.13 the blade waves of a release: they fly on, hit each colleague once and cut enemy shots.
func _update_blades() -> void:
	release_left = maxf(release_left - DT, 0.0)
	if blades.is_empty():
		return
	var speed0 := float(release_cfg.get("speed", 1.0)) * BLADE_SPEED
	var radius0 := float(release_cfg.get("radius", 30.0))
	var dmg0 := hit_damage() * float(release_cfg.get("damage", 3.0))
	var k := 0
	while k < blades.size():
		var bl: Array = blades[k]
		# v0.14 a swing's crescent carries its own damage, radius and speed.
		var dmg: float = bl[4] if bl.size() > 6 else dmg0
		var radius: float = bl[5] if bl.size() > 6 else radius0
		var speed: float = bl[6] if bl.size() > 6 else speed0
		bl[0] = bl[0] + bl[1] * speed * DT
		bl[2] = float(bl[2]) - DT
		if float(bl[2]) <= 0.0 or not Rect2(room.inner).has_point(bl[0]) or room.in_wall_block(bl[0]):
			blades.remove_at(k)
			continue
		var hit: Dictionary = bl[3]
		for e in enemies.count:
			if enemies.alive[e] == 0 or hit.has(enemies.id[e]):
				continue
			if _body_point(e, bl[0]).distance_to(bl[0]) <= radius + _body_reach(e):
				hit[enemies.id[e]] = true
				damage_enemy(e, dmg, 0)
		for i in eshots.count:
			if eshots.dead[i] == 0 and eshots.pos[i].distance_to(bl[0]) <= radius:
				eshots.dead[i] = 1
		k += 1


func flat_damage(e: int, dmg: float) -> void:
	damage_enemy(e, minf(dmg, ProjectileManager.MAX_DAMAGE), ProjectileManager.MAX_DEPTH)


## Damage from the player's side. Returns true when this defeated the enemy.
func damage_enemy(e: int, dmg: float, dep: int) -> bool:
	if e < 0 or enemies.alive[e] == 0:
		return false
	# Lore phase 3: under the carpet nothing reaches it.
	if enemies.mv_state[e] == EnemyPool.MV_BURROW:
		return false
	_count_event()
	if not is_finite(dmg):
		nonfinite_damage += 1
	enemies.hp[e] -= dmg * enemies.taken_mult[e] * Tuning.player_damage_mult
	# Debug (balance file): every enemy falls to its first hit.
	if Tuning.one_hit_kills and dmg > 0.0:
		enemies.hp[e] = 0.0
	enemies.hurt_tick[e] = tick
	last_damage_tick = tick
	if not _dot and dmg > 0.0:
		_on_hit_status(e, dmg, dep)
		# A reaction its status set off may have freed it already (agy's review of #110).
		if enemies.alive[e] == 0:
			return true
	if enemies.hp[e] > 0.0:
		return false
	enemies.alive[e] = 0
	# v0.16 a colleague freed with a status that leaves something (Toxic: a cloud) leaves it.
	for k in _freed_ks:
		if enemies.has_status(e, k) and dep + 1 <= ProjectileManager.MAX_DEPTH:
			var fr: Dictionary = statuses.on_freed[k]
			add_zone(enemies.pos[e], float(fr.get("radius", 50.0)), float(fr.get("seconds", 2.5)), float(fr.get("every", 1.0)),
				statuses.index_of(str(fr.get("status", statuses.ids[k]))), 1, false, 0, dep + 1)
	var kill := KillCtx.new()
	kill.pos = enemies.pos[e]
	kill.enemy_id = enemies.id[e]
	kill.type = enemies.type[e]
	kill.depth = dep
	kill.rank = enemies.rank[e]
	kill.summoned = enemies.summoned[e] != 0
	kill.melee = _melee
	for k in statuses.count():
		if enemies.status[k * EnemyPool.MAX + e] > 0.0:
			kill.statuses.append(k)
	_kills.append(kill)
	return true


func explode(center: Vector2, radius: float, dmg: float, dep: int, skip_id: int = -1) -> void:
	if _explosions_this_tick >= EXPLODE_CAP:
		var cell := Vector2i(floori(center.x / EXPLODE_CELL), floori(center.y / EXPLODE_CELL))
		var b = _pending_blasts.get(cell, null)
		if b == null:
			_pending_blasts[cell] = [center, radius, dmg, dep]
		else:
			b[1] = maxf(b[1], radius)
			b[2] = minf(b[2] + dmg, ProjectileManager.MAX_DAMAGE)
			b[3] = mini(b[3], dep)
		merged_explosions += 1
		return
	_explosions_this_tick += 1
	_count_event()
	if ev_explosions.size() < 64:
		ev_explosions.append([center, radius])
	for e in enemies.count:
		if enemies.alive[e] == 0 or enemies.id[e] == skip_id:
			continue
		# Against the hurtbox (v0.2): the nearest point of the capsule's spine to the centre.
		var c: Vector2 = enemies.pos[e]
		var q := Vector2(clampf(center.x, c.x - enemies.hurt_w[e], c.x + enemies.hurt_w[e]), clampf(center.y, c.y - enemies.hurt_up[e], c.y + enemies.hurt_down[e]))
		var r := radius + enemies.hurt_r[e]
		if q.distance_squared_to(center) <= r * r:
			damage_enemy(e, dmg, dep)


## Applies status k to enemy slot e; runs reactions with statuses it already has (data table,
## spec §5.2). A reaction never triggers another reaction.
func apply_status(e: int, k: int, duration: float, dep: int, react: bool = true, from_player := true) -> void:
	if e < 0 or enemies.alive[e] == 0 or k < 0 or statuses.on_enemy[k] == 0:
		return
	_count_event()
	# v0.16: no chain-locking (immuneAfter), bosses take it shorter or not at all.
	if enemies.immune[k * EnemyPool.MAX + e] > 0.0:
		return
	if duration <= 0.0:
		duration = statuses.duration[k]
	if from_player:
		duration *= float(status_mods.get("enemy_time", {}).get(k, 1.0))
	if enemy_defs[enemies.type[e]].get("boss", false):
		if statuses.boss_mult[k] <= 0.0:
			return
		duration *= statuses.boss_mult[k]
	if react:
		# Only the statuses that react with k (StatusTable.partners, same order as checking all).
		for other in statuses.partners.get(k, PackedInt32Array()):
			if not enemies.has_status(e, other):
				continue
			var r = statuses.reaction(other, k)
			if r == null:
				continue
			_react(e, r, dep)
			ev_reactions.append(str(r.get("key", "")))
			var consumed: PackedInt32Array = r["consume"]
			for c in consumed:
				enemies.status[c * EnemyPool.MAX + e] = 0.0
			_refresh_taken_mult(e)
			if k in consumed:
				return
	# Without reactions (a rally's ally status) the statuses it cancels still go, both of them.
	if not react:
		for c in statuses.cancels[k]:
			if enemies.status[c * EnemyPool.MAX + e] > 0.0:
				enemies.status[c * EnemyPool.MAX + e] = 0.0
				enemies.stacks[c * EnemyPool.MAX + e] = 0
				_refresh_taken_mult(e)
				return
	var slot := k * EnemyPool.MAX + e
	var was_on: bool = enemies.status[slot] > 0.0
	enemies.smask[e] |= 1 << k
	match statuses.stack_mode[k]:
		StatusTable.STACK_EXTEND:
			var cur: float = enemies.status[slot]
			enemies.status[slot] = maxf(cur, minf(cur + statuses.stack_add[k], maxf(statuses.stack_max[k], duration))) if was_on else duration
		StatusTable.STACK_INTENSITY:
			enemies.stacks[slot] = mini(enemies.stacks[slot] + 1, int(statuses.stack_max[k])) if was_on else 1
			enemies.status[slot] = maxf(enemies.status[slot], duration)
		_:
			enemies.status[slot] = maxf(enemies.status[slot], duration)
	if not was_on:
		if k == statuses.wander_index:
			enemies.st_tick[e] = tick
		if k == statuses.lure_index:
			enemies.lure_hits[e] = 0
	enemies.stun[e] = maxf(enemies.stun[e], statuses.stun[k])
	# The damage-taken multiplier only changes when a status comes on (v0.3: a refresh per hit
	# was a measurable share of a deep-floor storm tick).
	if not was_on:
		_refresh_taken_mult(e)


## Damage-taken multiplier of enemy e from its active statuses (cached for damage_enemy).
func _refresh_taken_mult(e: int) -> void:
	var m := 1.0
	for k in statuses.count():
		if enemies.status[k * EnemyPool.MAX + e] > 0.0:
			m *= statuses.damage_taken[k]
	var def: Dictionary = enemy_defs[enemies.type[e]]
	if def.get("pattern", null) is Dictionary and def["pattern"].has("guarded"):
		var phases: Array = def["pattern"].get("phases", [])
		var ph: Dictionary = phases[clampi(enemies.pat_phase[e], 0, phases.size() - 1)] if not phases.is_empty() else {}
		if ph.has("guard"):
			# Lore phase 4: `guard_by` (an enemy id): only those guard (Azathoth's pipers), not
			# everyone it summoned.
			var by := str(def["pattern"].get("guard_by", ""))
			# `guard_each`: every guard standing takes that share off, down to `guard` (Azathoth's
			# four pipers: an eighth each); without it one guard is enough for the whole `guard`.
			var each := float(ph.get("guard_each", 0.0))
			var n := 0
			for o in enemies.count:
				if o != e and enemies.alive[o] != 0 and enemies.summoned[o] != 0 \
						and (by.is_empty() or str(enemy_defs[enemies.type[o]].get("id", "")) == by):
					n += 1
					if each <= 0.0:
						break
			if n > 0:
				m *= float(ph["guard"]) if each <= 0.0 else maxf(1.0 - each * n, float(ph["guard"]))
	enemies.taken_mult[e] = m


func _react(e: int, r: Dictionary, dep: int) -> void:
	var p: Dictionary = r["params"]
	var dmg := _damage * float(p.get("damageMult", 1.0))
	match r["effect"]:
		"area_damage":
			explode(enemies.pos[e], float(p.get("radius", 32.0)), dmg, dep)
		"spread_status":
			# v0.4: within `radius` of the enemy it started on (SPREAD_REACH by default), and an
			# enemy takes a spread's damage at most once per SPREAD_COOLDOWN s. Before, every
			# shocked hit on a wet enemy hit every wet enemy in the room: with a wet and a shock
			# item that was 84 % of all damage from floor 9 and cleared a room in under 2 s
			# (docs/reference/tuning.md, v0.4).
			# v0.5: an enemy starts a spread at most once per SPREAD_COOLDOWN too (a storm of
			# status hits ran the room-wide loop hundreds of times per tick: CI's deep fuzz).
			var origin: int = enemies.id[e]
			if tick < int(_spread_from_tick.get(origin, -1)):
				return
			_spread_from_tick[origin] = tick + int(SPREAD_COOLDOWN * TICKS_PER_SECOND)
			var to: int = p.get("to_index", -1)
			var add: int = p.get("apply_index", -1)
			var reach := float(p.get("radius", SPREAD_REACH))
			var from: Vector2 = enemies.pos[e]
			for o in enemies.count:
				if o != e and enemies.alive[o] != 0 and to >= 0 and enemies.has_status(o, to) and (enemies.pos[o] as Vector2).distance_to(from) <= reach:
					for st in int(p.get("stacks_n", 1)):
						apply_status(o, add, 0.0, dep, false)
					var key: int = enemies.id[o]
					if dmg > 0.0 and tick >= int(_spread_tick.get(key, -1)):
						_spread_tick[key] = tick + int(SPREAD_COOLDOWN * TICKS_PER_SECOND)
						damage_enemy(o, dmg, dep)
		"bonus_damage":
			damage_enemy(e, dmg, dep)
		"cancel":
			# v0.16 (Monday and Weekend): the consume takes both away; nothing else happens.
			pass


## v0.16 what a player hit does besides damage (not damage over time): it ends Out of Office
## after its grace, counts towards the end of a lure, jumps once to the nearest other marked
## colleague (CC'd), and the first hit on a colleague runs the `first_hit` triggers.
func _on_hit_status(e: int, dmg: float, dep: int) -> void:
	if statuses.wander_index >= 0 and enemies.has_status(e, statuses.wander_index):
		var grace := float(statuses.defs[statuses.wander_index].get("endAfter", 0.3))
		if tick - enemies.st_tick[e] > int(grace * TICKS_PER_SECOND):
			enemies.status[statuses.wander_index * EnemyPool.MAX + e] = 0.0
	if statuses.lure_index >= 0 and enemies.has_status(e, statuses.lure_index):
		enemies.lure_hits[e] += 1
		if enemies.lure_hits[e] >= int(statuses.defs[statuses.lure_index].get("endHits", 3)):
			enemies.status[statuses.lure_index * EnemyPool.MAX + e] = 0.0
	if enemies.marked[e] == 0:
		enemies.marked[e] = 1
		for t in triggers:
			if str(t.get("on", "")) == "first_hit":
				apply_status(e, statuses.index_of(str(t.get("status", ""))), float(t.get("seconds", 0.0)), dep)
	if statuses.mark_index >= 0 and not _jumping and enemies.has_status(e, statuses.mark_index):
		var jump: Dictionary = statuses.defs[statuses.mark_index].get("jump", {})
		var reach := float(jump.get("range", 160.0))
		var best := -1
		var best_d := reach * reach
		for o in enemies.count:
			if o == e or enemies.alive[o] == 0 or not enemies.has_status(o, statuses.mark_index):
				continue
			var d: float = enemies.pos[o].distance_squared_to(enemies.pos[e])
			if d <= best_d:
				best_d = d
				best = o
		if best >= 0:
			_jumping = true
			ev_kit.append(["cc", enemies.pos[e], enemies.pos[best]])
			damage_enemy(best, dmg * float(jump.get("share", 0.3)), dep)
			_jumping = false


## v0.16 a status on the player (docs/plans/v0.16.md §5): its own timers and stacks, the items'
## immunity and duration factors, and `cancels` (Monday and Weekend take each other away).
func apply_player_status(k: int, duration := 0.0) -> void:
	if k < 0 or k >= p_status.size() or statuses.on_player[k] == 0 or player_dead:
		return
	if status_mods.get("immune", {}).has(k):
		return
	for c in statuses.cancels[k]:
		if p_status[c] > 0.0:
			p_status[c] = 0.0
			p_stacks[c] = 0
			ev_p_status.append(-1 - c)
			return
	if duration <= 0.0:
		duration = statuses.player_value(k, "duration", statuses.duration[k])
	duration *= float(status_mods.get("self_time", {}).get(k, 1.0))
	var was_on := p_status[k] > 0.0
	# A status that costs half-hearts over time (Toxic) only refreshes on the player: its clock is
	# the half-hearts, not stacks (agy's review of #110).
	var mode := statuses.stack_mode[k]
	if statuses.player_value(k, "heartEvery", 0.0) > 0.0:
		mode = StatusTable.STACK_REFRESH
	match mode:
		StatusTable.STACK_EXTEND:
			p_status[k] = maxf(p_status[k], minf(p_status[k] + statuses.stack_add[k], maxf(statuses.stack_max[k], duration))) if was_on else duration
		StatusTable.STACK_INTENSITY:
			p_stacks[k] = mini(p_stacks[k] + 1, int(statuses.stack_max[k])) if was_on else 1
			p_status[k] = maxf(p_status[k], duration)
		_:
			p_status[k] = maxf(p_status[k], duration)
	if not was_on:
		ev_p_status.append(k)


## Seconds left of status `id` on the player (0 when off), for the game and the tests.
func player_status_left(id: String) -> float:
	var k := statuses.index_of(id)
	return p_status[k] if k >= 0 and k < p_status.size() else 0.0


## v0.16 the player's statuses tick down and give this tick's factors (one pass over few statuses).
func _update_player_status() -> void:
	p_move = 1.0
	p_fire = 1.0
	p_swing = 1.0
	p_taken = 1.0
	p_spread = 0.0
	var any := false
	for k in p_status.size():
		var t := p_status[k]
		if t <= 0.0:
			continue
		var n := maxi(p_stacks[k], 1)
		var pl: Dictionary = statuses.player[k]
		p_move *= 1.0 + (float(pl.get("moveMult", 1.0)) - 1.0) * n
		p_fire *= 1.0 + (float(pl.get("fireRateMult", 1.0)) - 1.0) * n
		p_swing *= 1.0 + (float(pl.get("swingMult", 1.0)) - 1.0) * n
		# Damage taken once, not per stack (agy's review of the plan).
		p_taken *= float(pl.get("damageTakenMult", 1.0))
		p_spread += float(pl.get("aimSpread", 0.0))
		var every := float(pl.get("heartEvery", 0.0))
		if every > 0.0:
			any = true
			_p_heart += DT
			if _p_heart >= every:
				_p_heart = 0.0
				_status_hurt()
		t -= DT
		if t <= 0.0:
			if n > 1:
				p_stacks[k] = n - 1
				t = statuses.player_value(k, "duration", statuses.duration[k]) * float(status_mods.get("self_time", {}).get(k, 1.0))
			else:
				p_stacks[k] = 0
				t = 0.0
		p_status[k] = t
	if not any:
		_p_heart = 0.0
	# v0.16 the Dust Mask: in a zone of a listed status the fire rate rises.
	var zf: Dictionary = status_mods.get("zone_fire", {})
	if not zf.is_empty():
		for z in zones:
			if zf.has(int(z[5])) and player_pos.distance_to(z[0]) <= float(z[1]):
				p_fire *= float(zf[int(z[5])])
				break


## Half a heart from a status (Toxic), backup hearts first; no invulnerability frames.
func _status_hurt() -> void:
	if god_mode or player_dead:
		return
	player_hp -= _absorb(1.0)
	_lethal()


## v0.17 the backup hearts take what they can of a hit (half-hearts); what is left for the red ones.
func _absorb(amount: float) -> float:
	var take := minf(player_backup, amount)
	player_backup -= take
	return amount - take


## v0.16 coffee (a heal, the Coffee Pot) clears Monday on the player.
func _coffee() -> void:
	var mk := statuses.index_of("monday")
	if mk >= 0 and p_status[mk] > 0.0:
		p_status[mk] = 0.0
		ev_p_status.append(-1 - mk)


## v0.16 Paper Jam: true when enemy e's attack fails now (the combat stream; only while jammed).
func _jammed(e: int) -> bool:
	if statuses.jam_index < 0 or not enemies.has_status(e, statuses.jam_index):
		return false
	if rng.combat.randf() >= float(statuses.defs[statuses.jam_index].get("jamChance", 0.6)):
		return false
	ev_jams.append(enemies.pos[e])
	return true


## v0.16 an enemy attack's `allyStatus` ({status, radius, seconds}): every other colleague within
## the radius gets it (Weekend from a rally, Deadline Panic from the Great Deadline).
func _ally_status(e: int, cfg) -> void:
	if not cfg is Dictionary:
		return
	var k := statuses.index_of(str(cfg.get("status", "")))
	if k < 0:
		return
	var r := float(cfg.get("radius", 180.0))
	var p: Vector2 = enemies.pos[e]
	for o in enemies.count:
		if o != e and enemies.alive[o] != 0 and enemies.pos[o].distance_squared_to(p) <= r * r:
			apply_status(o, k, float(cfg.get("seconds", 0.0)), ProjectileManager.MAX_DEPTH, false, false)


## v0.16 a zone (see `zones`). Returns its index, or -1 when it merged or could not be made.
func add_zone(at: Vector2, radius: float, seconds: float, every: float, k: int, n_stacks := 1, lure := false,
		side := 0, dep := 0) -> int:
	if k < 0 or seconds <= 0.0:
		return -1
	_count_event()
	if zones.size() >= MAX_ZONES:
		var best := -1
		var best_d := INF
		for i in zones.size():
			if int(zones[i][5]) == k and int(zones[i][8]) == side:
				var d: float = (zones[i][0] as Vector2).distance_squared_to(at)
				if d < best_d:
					best_d = d
					best = i
		merged_zones += 1
		if best < 0:
			return -1
		var z: Array = zones[best]
		z[1] = maxf(float(z[1]), radius)
		z[2] = maxf(float(z[2]), seconds)
		return -1
	ev_zones.append([at, radius, k, side])
	zones.append([at, radius, seconds, maxf(every, 0.1), 0.0, k, n_stacks, 1 if lure else 0, side, dep])
	return zones.size() - 1


func _update_zones() -> void:
	var i := 0
	while i < zones.size():
		var z: Array = zones[i]
		z[2] = float(z[2]) - DT
		if float(z[2]) <= 0.0:
			zones.remove_at(i)
			continue
		z[4] = float(z[4]) - DT
		if float(z[4]) <= 0.0:
			z[4] = float(z[3])
			var at: Vector2 = z[0]
			var r := float(z[1])
			var k := int(z[5])
			if int(z[8]) == 0:
				for e in enemies.count:
					if enemies.alive[e] != 0 and enemies.pos[e].distance_squared_to(at) <= (r + enemies.radius[e]) * (r + enemies.radius[e]):
						for st in int(z[6]):
							apply_status(e, k, 0.0, int(z[9]))
			elif player_pos.distance_to(at) <= r + PLAYER_BODY:
				apply_player_status(k, 0.0)
		i += 1


## v0.16 a lured colleague (Cake in the Canteen) walks to the nearest lure zone and stands there.
func _lure_dir(e: int, p: Vector2) -> Vector2:
	var best := -1
	var best_d := INF
	for i in zones.size():
		if int(zones[i][7]) == 0:
			continue
		var d: float = (zones[i][0] as Vector2).distance_squared_to(p)
		if d < best_d:
			best_d = d
			best = i
	if best < 0:
		return Vector2.ZERO
	var to: Vector2 = zones[best][0]
	if p.distance_to(to) < 14.0 + enemies.radius[e]:
		return Vector2.ZERO
	return room.steer(p, to, enemies.radius[e])


## v0.16 item triggers (ItemDef.triggers; docs/reference/item-schema.md): `room_clear`, `active`
## and `streak` fire from where they happen (_fire_triggers); `below_health` and `proximity` are
## checked here every tick.
func _update_triggers() -> void:
	if triggers.is_empty() or player_dead:
		return
	_below_cd = maxf(_below_cd - DT, 0.0)
	while not _streak.is_empty() and tick - _streak[0] > _streak_window:
		_streak.remove_at(0)
	for ti in triggers.size():
		var t: Dictionary = triggers[ti]
		match str(t.get("on", "")):
			"below_health":
				if _below_cd <= 0.0 and player_hp <= float(t.get("hearts", 2.0)) * 2.0:
					apply_player_status(statuses.index_of(str(t.get("status", ""))), float(t.get("seconds", 0.0)))
			"proximity":
				var r := float(t.get("radius", 26.0))
				var k := statuses.index_of(str(t.get("status", "")))
				var bit := 1 << mini(ti, 7)
				for e in enemies.count:
					if enemies.alive[e] != 0 and enemies.near_done[e] & bit == 0 \
							and enemies.pos[e].distance_to(player_pos) <= r + enemies.radius[e] + PLAYER_BODY:
						enemies.near_done[e] |= bit
						apply_status(e, k, float(t.get("seconds", 0.0)), 0)
			"streak":
				var window := int(float(t.get("window", 3.0)) * TICKS_PER_SECOND)
				var n := 0
				var since := int(_streak_fired.get(ti, -1))
				for at_tick in _streak:
					if tick - at_tick <= window and at_tick > since:
						n += 1
				if n >= int(t.get("count", 6)):
					_streak_fired[ti] = tick
					apply_player_status(statuses.index_of(str(t.get("status", ""))), float(t.get("seconds", 0.0)))
	if _below_cd <= 0.0:
		_below_cd = 0.5


func _fire_triggers(on: String) -> void:
	for t in triggers:
		if str(t.get("on", "")) != on:
			continue
		var zc = t.get("zone", null)
		if zc is Dictionary:
			var dir: Vector2 = DIRS8[aim] if aim >= 0 else _last_dir
			var at := room.resolve_circle(player_pos + dir * float(zc.get("ahead", 90.0)), 6.0, false)
			add_zone(at, float(zc.get("radius", 120.0)), float(zc.get("seconds", 3.0)), float(zc.get("every", 0.5)),
				statuses.index_of(str(t.get("status", ""))), 1, bool(zc.get("lure", false)), 0, 0)
		else:
			apply_player_status(statuses.index_of(str(t.get("status", ""))), float(t.get("seconds", 0.0)))


func _count_event() -> void:
	events_this_tick += 1
	if events_this_tick > EVENT_BUDGET and not budget_exceeded:
		budget_exceeded = true
		budget_ticks += 1


func _hurt_player(amount: float, source := -1) -> bool:
	if player_iframes > 0.0 or player_dead:
		return false
	player_iframes = IFRAMES
	hits_taken += 1
	hunt_stacks = 0
	last_hit_by = source
	if god_mode:
		return true
	# The balance file's enemy damage, overall and on this floor (1.0 by default: hits stay whole
	# half-hearts; 0.5 makes two hits per half-heart). A hit the file turned into nothing does not
	# cost the firewall either.
	var scaled := amount * Tuning.enemy_damage_mult * Tuning.per_floor(Tuning.floor_damage, floor_index) * p_taken
	if scaled <= 0.0 and amount > 0.0:
		return false
	# v0.10 the rubber duck (rule "duck", Mark: "Rubber duck: he always listens"): the first hit
	# on each floor is talked through with him instead of taken.
	if rules.has("duck") and _duck_floor != floor_index:
		_duck_floor = floor_index
		ev_duck = true
		return false
	player_hp -= _absorb(scaled)
	_lethal()
	return true


## At or below zero uptime: the hosts file sends you back once per floor, else you are down.
func _lethal() -> void:
	if player_hp <= 0.0 and rules.has("hosts") and _hosts_floor != floor_index and floor_mode and _prev_room >= 0 \
			and _prev_room != room_id and floor.room(_prev_room).cleared:
		player_hp = 1.0
		_hosts_floor = floor_index
		_hosts_to = _prev_room
		ev_hosts = true
		return
	if player_hp <= 0.0:
		player_dead = true


func _update_enemies() -> void:
	var n_status := statuses.count()
	# v0.4: damage over time and charm hits follow the player's hit damage (with the item
	# stacking factor), like every other player hit.
	var dmg_stat := _damage
	_ai_tick()
	for e in enemies.count:
		if enemies.alive[e] == 0:
			continue
		var speed_mult := 1.0
		var taken := 1.0
		# v0.16 the acting statuses' factors on its tell, attack rate and aim, and whether it may attack.
		var tell := 1.0
		var rate := 1.0
		var aim_add := 0.0
		var no_lead := 0
		var quiet := 0
		# Only the statuses that may be on or still immune (the masks; agy's review of #110).
		var mask: int = enemies.smask[e] | enemies.imask[e]
		var k := 0
		while mask != 0 and k < n_status:
			var bit := 1 << k
			if mask & bit == 0:
				k += 1
				continue
			var slot := k * EnemyPool.MAX + e
			var t: float = enemies.status[slot]
			if t <= 0.0:
				enemies.smask[e] &= ~bit
				if enemies.immune[slot] > 0.0:
					enemies.immune[slot] -= DT
				else:
					enemies.imask[e] &= ~bit
				k += 1
				continue
			enemies.status[slot] = t - DT
			# v0.16 an intensity status counts its stacks (each wears off on its own).
			var n_st: int = maxi(enemies.stacks[slot], 1)
			if t - DT <= 0.0:
				if n_st > 1:
					enemies.stacks[slot] = n_st - 1
					var boss_k: float = statuses.boss_mult[k] if enemy_defs[enemies.type[e]].get("boss", false) else 1.0
					enemies.status[slot] = statuses.duration[k] * boss_k
				else:
					enemies.stacks[slot] = 0
					if statuses.immune_after[k] > 0.0:
						enemies.immune[slot] = statuses.immune_after[k]
						enemies.imask[e] |= bit
			var sm: float = statuses.speed_mult[k]
			speed_mult *= sm if n_st == 1 else maxf(1.0 + (sm - 1.0) * n_st, 0.0)
			if enemies.status[slot] > 0.0:
				taken *= statuses.damage_taken[k]
				tell *= statuses.windup_mult[k]
				rate *= 1.0 + (statuses.attack_rate[k] - 1.0) * n_st
				aim_add += statuses.aim_spread[k]
				no_lead |= statuses.no_lead[k]
				quiet |= statuses.no_attack[k]
			if statuses.dps[k] > 0.0:
				_dot = true
				damage_enemy(e, statuses.dps[k] * n_st * dmg_stat * DT, 0)
				_dot = false
			k += 1
		enemies.taken_mult[e] = taken
		if enemies.alive[e] == 0:
			continue
		enemies.tell_mult[e] = tell
		enemies.rate_mult[e] = rate
		enemies.aim_add[e] = aim_add
		enemies.no_lead[e] = no_lead
		enemies.quiet[e] = quiet
		var wander := statuses.wander_index >= 0 and enemies.has_status(e, statuses.wander_index)
		var lured := statuses.lure_index >= 0 and enemies.has_status(e, statuses.lure_index)
		var charmed := statuses.charm_index >= 0 and enemies.has_status(e, statuses.charm_index)
		var afraid := statuses.flee_index >= 0 and enemies.has_status(e, statuses.flee_index)
		var def: Dictionary = enemy_defs[enemies.type[e]]
		var p: Vector2 = enemies.pos[e]
		var to_player := player_pos - p
		var dist := to_player.length()
		# Round 9: a move, a stun or a knock-out ends the walk: it starts again from standing.
		if (enemies.mv_state[e] != EnemyPool.MV_NONE or enemies.stun[e] > 0.0) and e < _hd_id.size():
			_hd_id[e] = -1
		if enemies.held[e] > 0.0:
			enemies.held[e] -= DT
		# v0.12 a boss with a pattern changes phase under its phases' `below` (a shake and its sound
		# first; it cannot be broken off).
		if _pattern_on(e, def):
			_pattern_phase(e, def)
		# Lore phase 3: guarded phases (a phase's `guard`: Nyarlathotep's Self-Managing Teams takes
		# that share of the damage while anyone it summoned stands).
		if _pattern_on(e, def) and def["pattern"].has("guarded"):
			_refresh_taken_mult(e)
		if (charmed or afraid or quiet != 0 or enemies.stun[e] > 0.0) and enemies.mv_state[e] != EnemyPool.MV_NONE \
				and enemies.mv_state[e] != EnemyPool.MV_PHASE and enemies.mv_state[e] != EnemyPool.MV_BURROW \
				and not _is_phase_first(e, def):
			# A status or a shove breaks a move off (its pose goes with it), and any combo it opened.
			enemies.mv_state[e] = EnemyPool.MV_NONE
			enemies.mv_feint[e] = 0
			enemies.combo[e] = 0
			enemies.pat_cd[e] = maxf(enemies.pat_cd[e], 0.3)
		# v0.11 a rally's haste: faster feet and faster attacks while it lasts.
		var hasted: bool = enemies.haste[e] > 0.0
		if hasted:
			enemies.haste[e] -= DT
			speed_mult *= HASTE_SPEED
		# v0.11 a shield bearer turns towards the player at its own rate, so a player who circles
		# faster than it turns gets round its shield.
		if dist > 0.01 and shield_up(e):
			_turn_face(e, to_player / dist)
		var ai: Dictionary = def.get("ai", {})
		# v0.14 a stun, a move, a charm or fear ends a sidestep (agy's review: the hop resumed later).
		if (enemies.stun[e] > 0.0 or enemies.mv_state[e] != EnemyPool.MV_NONE or charmed or afraid or quiet != 0) \
				and _ai_dodge.has(enemies.id[e]):
			_ai_dodge.erase(enemies.id[e])
		if enemies.stun[e] > 0.0:
			enemies.stun[e] -= DT
		elif enemies.mv_state[e] != EnemyPool.MV_NONE:
			_update_move(e, def, to_player, dist, speed_mult)
		elif not charmed and not afraid and quiet == 0 and _ai_dodging(e, speed_mult):
			# v0.14 a sidestep in progress (its hop is the view's; the attacks still count down).
			pass
		else:
			var dir := Vector2.ZERO
			var own_gait := false
			if not charmed and not afraid and quiet == 0 and speed_mult >= DODGE_MIN_SPEED and enemies.speed[e] > 0.0 and _ai_try_dodge(e, ai):
				pass
			elif lured:
				dir = _lure_dir(e, p)
			elif wander:
				# v0.16 Out of Office: it drifts off on its own (a slow turn from its id and the clock).
				var wa := float(enemies.id[e]) * 2.399 + float(tick - enemies.st_tick[e]) * 0.02
				dir = room.steer(p, p + Vector2(cos(wa), sin(wa)) * 60.0, enemies.radius[e])
			elif quiet != 0:
				pass
			elif charmed:
				var o := enemies.nearest(p, 400.0, enemies.id[e])
				if o >= 0:
					dir = (enemies.pos[o] - p).normalized()
					if p.distance_to(enemies.pos[o]) < enemies.radius[e] + enemies.radius[o] + 2.0:
						damage_enemy(o, dmg_stat * DT, 0)
			elif afraid:
				dir = -to_player / maxf(dist, 0.001)
			elif _falls_back(e, def, ai, dist):
				dir = _fall_back_dir(e, p, to_player, dist)
			elif enemies.move_pat[e] != EnemyPool.MP_NONE and Tuning.move_patterns:
				# v0.17 the type's own way of moving (enemies.json `move`).
				dir = _pattern_move(e, def, p, to_player, dist)
				own_gait = enemies.move_pat[e] in [EnemyPool.MP_DART, EnemyPool.MP_ANCHOR, EnemyPool.MP_PATROL, EnemyPool.MP_KEEP, EnemyPool.MP_STALK]
			elif enemies.behaviour[e] == EnemyPool.B_FLANK:
				dir = _flank_dir(e, p, to_player, dist)
			elif enemies.behaviour[e] == EnemyPool.B_RANGED and _ai_covers(e, ai):
				dir = _cover_dir(e, def, p, dist)
			elif enemies.behaviour[e] == EnemyPool.B_RANGED:
				var keep := float(def.get("keepDistance", 120.0))
				if dist < keep * 0.8:
					dir = -to_player / maxf(dist, 0.001)
				elif dist > keep * 1.2:
					dir = room.steer(p, player_pos, enemies.radius[e])
				elif Tuning.ai_weave and ai.get("weave", false):
					dir = _weave_dir(e, p)
				else:
					var side := 1.0 if enemies.id[e] % 2 == 0 else -1.0
					dir = (to_player / maxf(dist, 0.001)).orthogonal() * side
			elif _ai_slot.has(enemies.id[e]):
				dir = _slot_dir(e, p, dist)
			else:
				# Towards the player around the furniture (straight when the way is clear).
				dir = room.steer(p, player_pos, enemies.radius[e])
			if dir != Vector2.ZERO and not own_gait and not charmed and not afraid and quiet == 0 and enemies.behaviour[e] != EnemyPool.B_RANGED and Tuning.ai_weave and ai.get("weave", false):
				dir = _approach_weave(e, p, dir, dist)
			# v0.17 round 8 (Mark: "het bewegen ... slaat nergens op"): a colleague with its own way
			# of moving turns and starts with some weight: its heading eases toward the wanted one
			# (TURN_RATE per second; a stop or a reversal takes a beat), no snapping, no sliding.
			# Round 9 (agy): the direction turns at TURN_RATE rad/s, the speed ramps up at ACCEL and
			# brakes at BRAKE, separately: a plant or a landing stops crisply, a burst launches fast,
			# a turn takes a beat.
			if enemies.move_pat[e] != EnemyPool.MP_NONE and Tuning.move_patterns:
				var eid: int = enemies.id[e]
				var want_spd := dir.length()
				# Round 10: by slot in packed arrays (a dictionary of arrays per tick cost the deep
				# fuzzer its frame time); a slot taken by another colleague starts from standing.
				if _hd_id.size() <= e:
					_hd_id.resize(e + 1); _hd_unit.resize(e + 1); _hd_spd.resize(e + 1)
					_hd_id[e] = -1
				if _hd_id[e] != eid:
					_hd_id[e] = eid
					_hd_unit[e] = dir / want_spd if want_spd > 0.001 else Vector2.ZERO
					_hd_spd[e] = 0.0
				var unit: Vector2 = _hd_unit[e]
				var spd: float = _hd_spd[e]
				if want_spd < 0.001:
					spd = move_toward(spd, 0.0, BRAKE * DT)
				else:
					var want_dir := dir / want_spd
					if unit == Vector2.ZERO:
						unit = want_dir
					else:
						var ang := unit.angle_to(want_dir)
						unit = unit.rotated(clampf(ang, -TURN_RATE * DT, TURN_RATE * DT))
					spd = move_toward(spd, want_spd, (ACCEL if want_spd > spd else BRAKE) * DT)
				_hd_unit[e] = unit
				_hd_spd[e] = spd
				dir = unit * spd
			var v := dir * enemies.speed[e] * speed_mult * (ALARM_PANIC if alarm_left > 0.0 else 1.0) * float(room_event.get("speed", 1.0)) * DT
			enemies.pos[e] = room.resolve_circle(p + v, enemies.radius[e], false)
			# v0.17 round 9 (both reviewers: colleagues stood inside you): a walking colleague stops
			# at arm's length (KEEP_OUT, inside the contact reach, so it still hurts); a dash runs on.
			# (Round 10: a walking boss keeps arm's length too; measured, without it floor 8 lost 8 points.)
			if Tuning.move_patterns and enemies.speed[e] > 0.0:
				var off_p: Vector2 = enemies.pos[e] - player_pos
				var keep_d: float = enemies.radius[e] + KEEP_OUT
				if off_p.length_squared() < keep_d * keep_d and off_p.length_squared() > 0.0001:
					enemies.pos[e] = room.resolve_circle(player_pos + off_p.normalized() * keep_d, enemies.radius[e], false)
			# v0.17 a pattern that runs into a wall or a desk walks straight at the player for a
			# moment (docs/plans/v0.17.md §3), and a burst or a charge ends there.
			if own_gait and v.length_squared() > 0.0001 and enemies.pos[e].distance_to(p) < v.length() * MOVE_BLOCKED:
				_mp_blocked[enemies.id[e]] = tick + MP_FALLBACK_TICKS
				if enemies.move_pat[e] in [EnemyPool.MP_DART, EnemyPool.MP_PATROL, EnemyPool.MP_ANCHOR]:
					enemies.mp_s[e] = 0
					enemies.mp_v[e] = enemies.pos[e]
				elif enemies.move_pat[e] in [EnemyPool.MP_KEEP, EnemyPool.MP_STALK]:
					enemies.mp_s[e] ^= 1
		if charmed or afraid or quiet != 0:
			continue
		var attacks = def.get("attacks", [])
		# v0.10: no shots and no new move while a boss move runs (one thing at a time, readable).
		if attacks is Array and enemies.stun[e] <= 0.0 and enemies.mv_state[e] == EnemyPool.MV_NONE \
				and _pattern_on(e, def):
			_pattern_tick(e, def, attacks, to_player, dist, hasted)
		elif attacks is Array and enemies.stun[e] <= 0.0 and enemies.mv_state[e] == EnemyPool.MV_NONE:
			for a in mini(attacks.size(), EnemyPool.ATTACKS):
				var shot: Dictionary = attacks[a]
				# v0.3 boss phases: an attack with `below` (`above`) runs only while the enemy's
				# hit points are at most (more than) that share of its maximum.
				var frac: float = enemies.hp[e] / maxf(enemies.max_hp[e], 0.001)
				if frac > float(shot.get("below", 1.0)) or frac <= float(shot.get("above", 0.0)):
					continue
				var kind: String = shot.get("kind", "shot")
				var is_move: bool = is_move_attack(shot)
				if is_move and not _moves_on(e, def, shot):
					continue
				var slot := a * EnemyPool.MAX + e
				enemies.shot_cd[slot] -= DT * (HASTE_FIRE if hasted else 1.0) * enemies.rate_mult[e]
				if enemies.shot_cd[slot] <= 0.0:
					# v0.10 a melee move (`reach`) waits, ready, until the player is that close.
					# v0.10: and a gap closer (`min_reach`) waits until the player is that far away.
					# v0.11: a summon at its `max` waits too (no tell for nothing; agy's review).
					if is_move and (dist > float(shot.get("reach", 1.0e9)) or dist < float(shot.get("min_reach", 0.0)) \
							or (kind == "summon" and _summon_full(shot))):
						enemies.shot_cd[slot] = 0.0
						continue
					# v0.14 a colleague behind cover holds its shot until it has stepped out.
					if kind == "shot" and _ai_covers(e, ai) and not _fire_line(p):
						enemies.shot_cd[slot] = 0.0
						continue
					# v0.17 no pile-up of tells: a colleague's tell that would be the third within
					# TELL_WINDOW waits (at most TELL_WINDOW), so a room never acts out six at once.
					if is_move and _tell_held(e, def):
						enemies.shot_cd[slot] = 0.0
						continue
					enemies.shot_cd[slot] += float(shot.get("interval", 2.0)) / fire_rate_mult
					if is_move:
						_start_move(e, a, shot, _lead_aim(e, ai, shot, float(shot.get("windup", 0.7))))
						_squad_call(e, def, shot)
						break
					elif kind == "summon":
						_summon(e, shot)
					else:
						_enemy_fire(e, _bracket(e, ai, shot), _lead_aim(e, ai, shot, 0.0))
		if dist < enemies.radius[e] + PLAYER_CONTACT and charge_left <= 0.0 and not _just_rammed(e) and enemies.mv_state[e] != EnemyPool.MV_BURROW:
			# v0.12: a running dash or bounce hits with its own `damage` (a move you should have read).
			var touch := float(def.get("contactDamage", 1.0))
			if enemies.mv_state[e] == EnemyPool.MV_DASH or enemies.mv_state[e] == EnemyPool.MV_BOUNCE:
				var mv_at: Array = def.get("attacks", [])
				if int(enemies.mv_attack[e]) < mv_at.size():
					touch = float(mv_at[enemies.mv_attack[e]].get("damage", touch))
			var before := hits_taken
			_hurt_player(touch * damage_mult, enemies.type[e])
			# v0.17 round 8: a colleague that bumped into you for a hit steps back off you (no
			# standing inside you): a short shove and a beat before it comes again (not a boss,
			# not a dash, which runs on).
			if hits_taken > before and touch > 0.0 and not def.get("boss", false) and enemies.rank[e] < 2 and enemies.mv_state[e] == EnemyPool.MV_NONE:
				var away := (p - player_pos).normalized() if p.distance_squared_to(player_pos) > 0.01 else Vector2.RIGHT
				enemies.pos[e] = room.resolve_circle(enemies.pos[e] + away * CONTACT_SHOVE, enemies.radius[e], false)
				enemies.stun[e] = maxf(enemies.stun[e], CONTACT_BACKOFF)
	_separate_enemies()
	_process_kills()


## v0.10 boss moves (Mark, 14 Dec 2026: "bosse more difficult please, mele attack paterns,
## bouncing, dashes.... visueal ques to avoid"). Attack kinds the Core knows besides shot and
## summon, run only by the floor's own boss (rank 2) and only from floor `from_floor` on (1-based;
## floor 1 stays as it was). Every move starts with a windup of `windup` seconds in which the boss
## stands still and the game draws the telegraph (EnemyPool.mv_*):
##   dash: rushes at `speed` units/s for `time` s along the line it showed; the first 40 % of the
##     windup it still turns to follow the player, then the line is fixed. `count` dashes in a row
##     (each later windup 60 % as long). A wall ends a dash and dazes it `dazed` s; after the last
##     dash it stands `recover` s (the moment to hit back). With `min_reach` it only dashes at a
##     player at least that far away: a gap closer, it keeps walking at you up close.
##   slam: a melee blast of `radius` units around it at the end of the windup (`damage` half-hearts,
##     default 1) and, with `shots`, a ring of that many shots; it waits (ready) until the player is
##     within `reach`. Then `recover` s still.
##   bounce: ricochets off walls and furniture at `speed` for `time` s, starting diagonally towards
##     the player.
##
## v0.11 (Mark, 15 Dec 2026: "we missen het tactisch element ... Wij hebben brainless shooting"):
## the ordinary colleagues get moves too, each with a tell, so a room can be read in a second:
##   rally: a windup, then every other enemy within `radius` (default 180) gets `time` s (default 3)
##     of haste (HASTE_SPEED on its feet, HASTE_FIRE on its attacks): the priority target.
##   shot or summon with a `windup`: it stands still and shows what comes (the aim lines of the
##     shot, the summon circle) and fires or calls at the end; an aimed shot follows the player
##     for the first 40 % of the windup, then its line is fixed (step aside).
## An ordinary type (no `boss`) runs its moves at any rank (summoned too) from `from_floor`; a
## boss type only as the floor's own boss (rank 2), as in v0.10.
const MOVE_KINDS: Array[String] = ["dash", "slam", "bounce", "rally", "burrow"]
## Kinds that become a move when they carry a `windup` (v0.11).
const WINDUP_KINDS: Array[String] = ["shot", "summon"]
## A dash or bounce moving less than this share of its step ran into something.
const MOVE_BLOCKED := 0.4
## v0.11 a rally's haste: speed and attack-rate factors while it lasts.
const HASTE_SPEED := 1.35
const HASTE_FIRE := 1.5
## v0.11 flankers: they head for a spot FLANK_DIST units beside the player (on the side away from
## where the player faces) and close in once they are beside or behind, or nearer than FLANK_CLOSE.
const FLANK_DIST := 130.0
const FLANK_CLOSE := 90.0
const FLANK_SIDE := 0.3
## v0.11 shields: how far beyond the hurtbox the shield stands.
const SHIELD_PAD := 10.0
## v0.12 the share of a windup in which an aimed move still follows the player (attack `track`).
const TRACK := 0.55


## True when attack `at` runs as a move (a windup the game telegraphs, then the action).
static func is_move_attack(at: Dictionary) -> bool:
	var kind: String = at.get("kind", "shot")
	return kind in MOVE_KINDS or (kind in WINDUP_KINDS and float(at.get("windup", 0.0)) > 0.0)


func _moves_on(e: int, def: Dictionary, at: Dictionary) -> bool:
	# v0.12: a boss type that is not the floor's boss (a champion, a summoned one) still plays its
	# told shots and summons, never its dashes, slams and bounces.
	if def.get("boss", false) and enemies.rank[e] != 2 and not def.get("midboss", false) and not str(at.get("kind", "shot")) in WINDUP_KINDS:
		return false
	return floor_index + 1 >= int(at.get("from_floor", 1))


## v0.12 what kind of tell an attack gives (the sound the game plays, and the pose unless the
## attack names its own `pose`): its kind, and "ring" for a shot all round (a spread of 300
## degrees or more).
static func tell_kind(at: Dictionary) -> String:
	var kind: String = at.get("kind", "shot")
	if kind == "shot" and float(at.get("spread", 0.0)) >= 300.0:
		return "ring"
	return kind


## v0.12 boss patterns (Mark, 15 Dec 2026: "No problem if a boss is hard or erratic the first
## (couple of) times, better you have to learn something than mindless avoiding same crappy
## projectiles"). An enemy type's `pattern` replaces the per-attack cooldowns with one move at a
## time, each with a windup the boss acts out (its pose and sound; no drawn telegraph):
##   phases: [{moves: [attack indices], gap: [min, max] s between moves, below: share of hit points
##     under which the phase starts (the first has none), roar: s the boss shakes when the phase
##     starts, burst: shots in a ring when the roar ends, combo: {attack index: attack index} a
##     move that is always followed at once by another (`combo_chance`, default 1), feint: the
##     chance a windup turns into another move of the phase half way (the pose changes: the tell
##     of the feint)}]. The game resolves the ids of the file to indices (ThemePack).
##   delay: s before the first move. Moves are drawn from the combat stream, never the same twice
##     in a row when the phase has another that fits (reach, min_reach, a full summon).
## Every move of a pattern has a windup (a shot or summon without one gets `windup`, default 0.6).
## Runs for the floor's own boss (rank 2) and for an ordinary type at any rank.
func _pattern_on(e: int, def: Dictionary) -> bool:
	if not def.get("pattern", null) is Dictionary:
		return false
	# Lore phase 2: a `midboss` (B.U.D.D.Y. 2.0 in the test lab) plays its pattern as a champion.
	return not def.get("boss", false) or enemies.rank[e] == 2 or def.get("midboss", false)


func _pattern_phase(e: int, def: Dictionary) -> void:
	var phases: Array = def["pattern"].get("phases", [])
	var frac: float = enemies.hp[e] / maxf(enemies.max_hp[e], 0.001)
	var want := int(enemies.pat_phase[e])
	for k in range(want + 1, phases.size()):
		if frac <= float(phases[k].get("below", 0.0)):
			want = k
	if want == enemies.pat_phase[e]:
		return
	enemies.pat_phase[e] = want
	var ph: Dictionary = phases[want]
	# Lore round 3: a phase may change what can be hit (Azathoth: the rack, then his whole body).
	if ph.get("hurtbox", null) is Dictionary:
		enemies.set_hurtbox(e, ph["hurtbox"])
	enemies.combo[e] = 0
	enemies.mv_feint[e] = 0
	enemies.held[e] = 0.0
	var roar := float(ph.get("roar", 0.0))
	if roar <= 0.0:
		_phase_start(e, ph, player_pos - enemies.pos[e])
		return
	enemies.mv_state[e] = EnemyPool.MV_PHASE
	enemies.mv_t[e] = roar
	enemies.mv_len[e] = roar
	enemies.stun[e] = 0.0
	ev_tells.append([enemies.type[e], enemies.pos[e], "phase", enemies.id[e], -1])
	ev_moves.append(["phase", enemies.pos[e], 0.0])


## A phase begins (after its roar, or at once without one): its `burst` ring of shots, and
## `haste`: it stays hurried that long (999: for good).
func _phase_start(e: int, ph: Dictionary, to_player: Vector2) -> void:
	var n := int(ph.get("burst", 0))
	if n > 0:
		_enemy_fire(e, {"count": n, "spread": 360.0 - 360.0 / n, "speed": ph.get("burst_speed", 90.0),
			"shape": ph.get("burst_shape", "circle")}, to_player)
	enemies.haste[e] = maxf(enemies.haste[e], float(ph.get("haste", 0.0)))
	enemies.pat_cd[e] = 0.3
	# Lore phase 3: a guarded pattern's phase without a guard sends the volunteers home (they are
	# freed): the guard never carries into the next mask.
	var def: Dictionary = enemy_defs[enemies.type[e]]
	if def.get("pattern", null) is Dictionary and def["pattern"].has("guarded") and not ph.has("guard"):
		for o in enemies.count:
			if o != e and enemies.alive[o] != 0 and enemies.summoned[o] != 0:
				enemies.hp[o] = 0.0
				damage_enemy(o, 0.001, 0)
		_refresh_taken_mult(e)
	# Lore phase 3: a phase may open with a set move (`first`), then its combo follow-up.
	if ph.has("first"):
		enemies.combo[e] = int(ph["first"]) + 1
		enemies.pat_cd[e] = 0.0


## Arena pass 2: where an `audience` shot form's `n` questions come from (enemy type `t`): evenly
## along the stage lip of its arena (the seats behind it), no random draw.
const AUDIENCE_CLEAR := 48.0
func audience_spots(t: int, n: int) -> Array[Vector2]:
	var lip := 44
	var ar = enemy_defs[t].get("arena", null) if t >= 0 and t < enemy_defs.size() else null
	if ar is Dictionary:
		lip = int(ar.get("lip", lip))
	var y := float(room.inner.end.y) - lip * 0.5
	var w := float(room.inner.size.x - 80)
	var out: Array[Vector2] = []
	for k in n:
		out.append(Vector2(room.inner.position.x + 40.0 + w * (k + 0.5) / float(maxi(n, 1)), y))
	return out


## Arena pass 2: the move under way is its phase's set opening (`first`: the mask swap's crawl),
## which a stun or a status does not break off.
func _is_phase_first(e: int, def: Dictionary) -> bool:
	if not def.get("pattern", null) is Dictionary:
		return false
	var phases: Array = def["pattern"].get("phases", [])
	if phases.is_empty():
		return false
	var ph: Dictionary = phases[clampi(enemies.pat_phase[e], 0, phases.size() - 1)]
	return ph.has("first") and int(ph["first"]) == int(enemies.mv_attack[e])


func _pattern_fits(e: int, def: Dictionary, at: Dictionary, dist: float) -> bool:
	if not _moves_on(e, def, at):
		return false
	if dist > float(at.get("reach", 1.0e9)) or dist < float(at.get("min_reach", 0.0)):
		return false
	# Arena pass 2: `needs` "allies" (someone it summoned stands: a rally) or "alone" (nobody does:
	# Nyarlathotep's Q&A once his volunteers are down).
	var needs := str(at.get("needs", ""))
	if needs == "allies" or needs == "alone":
		var any := false
		for o in enemies.count:
			if o != e and enemies.alive[o] != 0 and enemies.summoned[o] != 0:
				any = true
				break
		if any != (needs == "allies"):
			return false
	return not (at.get("kind", "shot") == "summon" and _summon_full(at))


func _pattern_tick(e: int, def: Dictionary, attacks: Array, to_player: Vector2, dist: float, hasted: bool) -> void:
	var pat: Dictionary = def["pattern"]
	var phases: Array = pat.get("phases", [])
	if phases.is_empty():
		return
	var ph: Dictionary = phases[clampi(enemies.pat_phase[e], 0, phases.size() - 1)]
	enemies.pat_cd[e] -= DT * (HASTE_FIRE if hasted else 1.0)
	if enemies.pat_cd[e] > 0.0:
		return
	var a := -1
	var from_combo := false
	if enemies.combo[e] > 0:
		a = enemies.combo[e] - 1
		enemies.combo[e] = 0
		from_combo = true
		if a >= attacks.size() or ((not ph.has("first") or int(ph["first"]) != a) and not _pattern_fits(e, def, attacks[a], dist)):
			a = -1
			from_combo = false
		# Lore phase 3: in a phase with a `first`, the first move's own follow-up chains on
		# (crawl, then the new mask's opening move). Phases without `first` are as before.
		elif ph.has("first") and int(ph["first"]) == a:
			var chain: Dictionary = ph.get("combo", {})
			if chain.has(a):
				enemies.combo[e] = int(chain[a]) + 1
	if a < 0:
		var fits: Array[int] = []
		for m in ph.get("moves", []):
			var k := int(m)
			if k >= 0 and k < attacks.size() and _pattern_fits(e, def, attacks[k], dist):
				fits.append(k)
		if fits.size() > 1 and fits.has(enemies.last_move[e] - 1):
			fits.erase(enemies.last_move[e] - 1)
		if fits.is_empty():
			enemies.pat_cd[e] = 0.15
			return
		a = fits[rng.combat.randi_range(0, fits.size() - 1)]
		var combos: Dictionary = ph.get("combo", {})
		if combos.has(a) and rng.combat.randf() < float(ph.get("combo_chance", 1.0)):
			enemies.combo[e] = int(combos[a]) + 1
	var gap: Array = ph.get("gap", pat.get("gap", [0.8, 1.6]))
	# A combo's follow-up comes at once, after the first move's recovery.
	enemies.pat_cd[e] = 0.0 if enemies.combo[e] > 0 else rng.combat.randf_range(float(gap[0]), float(gap[-1])) / fire_rate_mult
	# v0.13 a move of several volleys keeps the next one back until its last volley is out.
	if enemies.combo[e] == 0:
		enemies.pat_cd[e] += maxf(float(attacks[a].get("volleys", 1)) - 1.0, 0.0) * float(attacks[a].get("volley_gap", 0.3))
	enemies.last_move[e] = a + 1
	if float(ph.get("feint", 0.0)) > 0.0 and enemies.combo[e] == 0 and not from_combo and rng.combat.randf() < float(ph["feint"]):
		var others: Array[int] = []
		for m in ph.get("moves", []):
			var k := int(m)
			if k != a and k >= 0 and k < attacks.size() and _pattern_fits(e, def, attacks[k], dist):
				others.append(k)
		if not others.is_empty():
			enemies.mv_feint[e] = others[rng.combat.randi_range(0, others.size() - 1)] + 1
	_start_move(e, a, attacks[a], _lead_aim(e, def.get("ai", {}), attacks[a], float(attacks[a].get("windup", pat.get("windup", 0.6)))), float(pat.get("windup", 0.6)))


## v0.17 (docs/plans/v0.17.md §4.2) the readable minimum windup per tell kind, seconds.
const MIN_WINDUP := {"shot": 0.45, "dash": 0.5, "slam": 0.6, "ring": 0.7, "summon": 0.7, "rally": 0.35, "bounce": 0.5}
## The next dash of a chain comes quicker (it is already told), but not quicker than this.
const MIN_CHAIN_WINDUP := 0.3


static func min_windup(at: Dictionary) -> float:
	return float(MIN_WINDUP.get(tell_kind(at), 0.35))


## v0.17 (docs/plans/v0.17.md §4.3): the ticks at which tells started (a boss's count too, so
## the colleagues wait for it; a boss itself never waits),
## and per colleague id the tick its held tell began waiting.
const TELL_WINDOW := 0.3
var _tell_starts: Array[int] = []
var _tell_wait := {}


func _tell_held(e: int, def: Dictionary) -> bool:
	if Tuning.tell_cap <= 0 or def.get("boss", false):
		return false
	var window := int(TELL_WINDOW * TICKS_PER_SECOND)
	while not _tell_starts.is_empty() and tick - _tell_starts[0] >= window:
		_tell_starts.pop_front()
	var id: int = enemies.id[e]
	if _tell_starts.size() < Tuning.tell_cap:
		_tell_wait.erase(id)
		return false
	var since: int = _tell_wait.get(id, tick)
	_tell_wait[id] = since
	if tick - since >= window:
		_tell_wait.erase(id)
		return false
	return true


func _start_move(e: int, a: int, at: Dictionary, to_player: Vector2, default_windup := 0.7) -> void:
	_tell_starts.append(tick)
	var dir := to_player.normalized() if to_player.length_squared() > 0.01 else Vector2.RIGHT
	var kind: String = at.get("kind", "shot")
	if kind == "bounce":
		# Diagonal, towards the player's side: a clean ricochet path to read.
		dir = Vector2(1.0 if dir.x >= 0.0 else -1.0, 1.0 if dir.y >= 0.0 else -1.0).normalized()
	var w := maxf(float(at.get("windup", default_windup)), 0.1) * enemies.tell_mult[e]
	enemies.mv_state[e] = EnemyPool.MV_WINDUP
	enemies.mv_t[e] = w
	enemies.mv_len[e] = w
	enemies.mv_dir[e] = dir
	enemies.mv_attack[e] = a
	# A shot's `count` is its number of bullets, not a chain.
	enemies.mv_left[e] = 0 if kind in WINDUP_KINDS else clampi(int(at.get("count", 1)) - 1, 0, 8)
	ev_tells.append([enemies.type[e], enemies.pos[e], tell_kind(at), enemies.id[e], a])


func _update_move(e: int, def: Dictionary, to_player: Vector2, dist: float, speed_mult: float) -> void:
	var attacks: Array = def.get("attacks", [])
	var p: Vector2 = enemies.pos[e]
	if enemies.mv_state[e] == EnemyPool.MV_PHASE:
		enemies.mv_t[e] -= DT
		if enemies.mv_t[e] <= 0.0:
			enemies.mv_state[e] = EnemyPool.MV_NONE
			var phases: Array = def.get("pattern", {}).get("phases", [])
			var ph: Dictionary = phases[clampi(enemies.pat_phase[e], 0, phases.size() - 1)] if not phases.is_empty() else {}
			_phase_start(e, ph, to_player)
			ev_moves.append(["roar", p, 0.0])
		return
	var a := int(enemies.mv_attack[e])
	if a >= attacks.size():
		enemies.mv_state[e] = EnemyPool.MV_NONE
		return
	# v0.12 a feint: half way through the windup the boss turns it into another move (its pose and
	# sound change: that is the tell), with a shorter windup of its own.
	if enemies.mv_state[e] == EnemyPool.MV_WINDUP and enemies.mv_feint[e] > 0 and enemies.mv_t[e] <= enemies.mv_len[e] * 0.5:
		var b := int(enemies.mv_feint[e]) - 1
		enemies.mv_feint[e] = 0
		if b < attacks.size():
			a = b
			enemies.mv_attack[e] = b
			enemies.last_move[e] = b + 1
			var d := to_player / dist if dist > 0.01 else Vector2.RIGHT
			if attacks[b].get("kind", "shot") == "bounce":
				d = Vector2(1.0 if d.x >= 0.0 else -1.0, 1.0 if d.y >= 0.0 else -1.0).normalized()
			enemies.mv_dir[e] = d
			# v0.17 a feint's new tell keeps the readable minimum of its kind (docs/plans/v0.17.md §4.2).
			var w := maxf(float(attacks[b].get("windup", 0.6)) * 0.6, min_windup(attacks[b]))
			enemies.mv_t[e] = w
			enemies.mv_len[e] = w
			enemies.mv_left[e] = 0 if attacks[b].get("kind", "shot") in WINDUP_KINDS else clampi(int(attacks[b].get("count", 1)) - 1, 0, 8)
			ev_tells.append([enemies.type[e], p, tell_kind(attacks[b]), enemies.id[e], b])
			ev_moves.append(["feint", p, 0.0])
	var at: Dictionary = attacks[a]
	var kind: String = at.get("kind", "dash")
	enemies.mv_t[e] -= DT
	match enemies.mv_state[e]:
		EnemyPool.MV_WINDUP:
			# v0.12: how long it follows the player before the line is fixed is the attack's `track`
			# (share of the windup; 0.4 before v0.12).
			if (kind == "dash" or kind == "shot") and enemies.mv_t[e] > enemies.mv_len[e] * (1.0 - float(at.get("track", TRACK))) and dist > 0.01:
				# v0.14 a colleague with `ai.lead` aims where the player will be when the shot (or the
				# dash) gets there, counting the rest of the windup too.
				var led := _lead_aim(e, def.get("ai", {}), at, enemies.mv_t[e])
				enemies.mv_dir[e] = led.normalized() if led.length_squared() > 0.01 else to_player / dist
			if enemies.mv_t[e] > 0.0:
				return
			# v0.17 the strike: the view's strike frame starts here (EnemyPhase).
			enemies.strike_tick[e] = tick
			# Round 6: the release is heard (game/sfx.gd: a sound by threat class).
			ev_strikes.append([enemies.type[e], p, kind])
			match kind:
				"shot":
					_enemy_fire(e, _bracket(e, def.get("ai", {}), at), enemies.mv_dir[e])
					ev_moves.append(["shot", p, 0.0])
					_end_move(e, at)
				"summon":
					_summon(e, at)
					ev_moves.append(["summon", p, 0.0])
					_end_move(e, at)
				"rally":
					_rally(e, at)
					_end_move(e, at)
				"slam":
					var radius := float(at.get("radius", 80.0))
					if _jammed(e):
						_end_move(e, at)
						return
					if dist <= radius + PLAYER_CONTACT * 0.5 and charge_left <= 0.0:
						if _hurt_player(float(at.get("damage", 1.0)) * damage_mult, enemies.type[e]) and at.has("status"):
							apply_player_status(statuses.index_of(str(at["status"])), float(at.get("status_time", 0.0)))
					# v0.16 a slam may leave a zone that touches the player (HR's culture).
					var zc = at.get("zone", null)
					if zc is Dictionary:
						add_zone(p, float(zc.get("radius", radius)), float(zc.get("seconds", 3.0)), float(zc.get("every", 1.0)),
							statuses.index_of(str(zc.get("status", ""))), 1, false, 1, 0)
					var n := int(at.get("shots", 0))
					if n > 0:
						_enemy_fire(e, {"count": n, "spread": 360.0 - 360.0 / n, "speed": at.get("shot_speed", 90.0), "shape": at.get("shape", "circle"),
							"damage": float(at.get("damage", 1.0))}, to_player, 0, false)
					ev_moves.append(["slam", p, radius])
					_end_move(e, at)
				"bounce":
					enemies.mv_state[e] = EnemyPool.MV_BOUNCE
					enemies.mv_t[e] = float(at.get("time", 2.5))
					ev_moves.append(["start", p, 0.0])
				"burrow":
					enemies.mv_state[e] = EnemyPool.MV_BURROW
					enemies.mv_t[e] = float(at.get("time", 2.0))
					enemies.mv_len[e] = enemies.mv_t[e]
					enemies.mv_dir[e] = _burrow_target(e, at)
					ev_moves.append(["burrow", p, 0.0])
				_:
					enemies.mv_state[e] = EnemyPool.MV_DASH
					enemies.mv_t[e] = float(at.get("time", 0.4))
					ev_moves.append(["start", p, 0.0])
		EnemyPool.MV_DASH:
			var stride := enemies.mv_dir[e] * float(at.get("speed", 450.0)) * speed_mult * DT
			var q := room.resolve_circle(p + stride, enemies.radius[e], false)
			enemies.pos[e] = q
			if q.distance_to(p) < stride.length() * MOVE_BLOCKED:
				ev_moves.append(["wall", q, 0.0])
				enemies.daze_tick[e] = tick
				enemies.mv_state[e] = EnemyPool.MV_NONE
				enemies.stun[e] = float(at.get("dazed", 0.6))
				return
			if enemies.mv_t[e] <= 0.0:
				if enemies.mv_left[e] > 0:
					enemies.mv_left[e] -= 1
					enemies.mv_state[e] = EnemyPool.MV_WINDUP
					var w := maxf(float(at.get("windup", 0.7)) * 0.6, MIN_CHAIN_WINDUP)
					enemies.mv_t[e] = w
					enemies.mv_len[e] = w
				else:
					_end_move(e, at)
		EnemyPool.MV_BURROW:
			# Under the carpet: to its target (mv_dir holds the spot); `to: player` follows the player
			# until the `swell` (the bulge stops and swells: the tell), then rises there.
			var swell := float(at.get("swell", 0.0))
			if str(at.get("to", "away")) == "player" and enemies.mv_t[e] > swell:
				enemies.mv_dir[e] = _burrow_target(e, at)
			var target: Vector2 = enemies.mv_dir[e]
			if enemies.mv_t[e] > swell:
				var step := float(at.get("speed", 240.0)) * speed_mult * DT
				var to := target - p
				enemies.pos[e] = p + (to if to.length() <= step else to.normalized() * step)
			if enemies.mv_t[e] <= 0.0:
				enemies.pos[e] = room.resolve_circle(enemies.pos[e], enemies.radius[e], false)
				var radius := float(at.get("radius", 0.0))
				if radius > 0.0:
					var d := player_pos.distance_to(enemies.pos[e])
					if d <= radius + PLAYER_CONTACT * 0.5 and charge_left <= 0.0:
						_hurt_player(float(at.get("damage", 1.0)) * damage_mult, enemies.type[e])
					var n := int(at.get("shots", 0))
					if n > 0:
						_enemy_fire(e, {"count": n, "spread": 360.0 - 360.0 / n, "speed": at.get("shot_speed", 90.0), "shape": at.get("shape", "circle"),
							"damage": float(at.get("damage", 1.0))}, player_pos - enemies.pos[e], 0, false)
				ev_moves.append(["erupt" if radius > 0.0 else "rise", enemies.pos[e], radius])
				# Only an eruption is a strike for the view (a plain rise must not replay the sink).
				if radius > 0.0:
					enemies.strike_tick[e] = tick
				_end_move(e, at)
		EnemyPool.MV_BOUNCE:
			var v := enemies.mv_dir[e] * float(at.get("speed", 280.0)) * speed_mult * DT
			var qx := room.resolve_circle(p + Vector2(v.x, 0.0), enemies.radius[e], false)
			if absf(qx.x - p.x) < absf(v.x) * MOVE_BLOCKED:
				enemies.mv_dir[e].x = -enemies.mv_dir[e].x
			var qy := room.resolve_circle(qx + Vector2(0.0, v.y), enemies.radius[e], false)
			if absf(qy.y - qx.y) < absf(v.y) * MOVE_BLOCKED:
				enemies.mv_dir[e].y = -enemies.mv_dir[e].y
			enemies.pos[e] = qy
			if enemies.mv_t[e] <= 0.0:
				_end_move(e, at)


func _end_move(e: int, at: Dictionary) -> void:
	enemies.mv_state[e] = EnemyPool.MV_NONE
	enemies.recover_tick[e] = tick
	enemies.stun[e] = maxf(enemies.stun[e], float(at.get("recover", 0.35)))


## v0.11 rally: every other live enemy within `radius` of e gets `time` s of haste.
func _rally(e: int, at: Dictionary) -> void:
	var r := float(at.get("radius", 180.0))
	var t := float(at.get("time", 3.0))
	var p: Vector2 = enemies.pos[e]
	for o in enemies.count:
		if o != e and enemies.alive[o] != 0 and enemies.pos[o].distance_squared_to(p) <= r * r:
			enemies.haste[o] = maxf(enemies.haste[o], t)
	if at.has("allyStatus"):
		_ally_status(e, at["allyStatus"])
	if at.get("chime", false):
		heard_pos = player_pos
		heard_tick = tick
		ev_heard.append([player_pos, "chime"])
	ev_moves.append(["rally", p, r])


## v0.11 the shield bearer's facing, turned towards `want` (a unit vector) by at most its turn
## rate this tick.
func _turn_face(e: int, want: Vector2) -> void:
	var f: Vector2 = enemies.face[e]
	var ang := f.angle_to(want)
	var step := enemies.shield_turn[e] * DT
	enemies.face[e] = f.rotated(clampf(ang, -step, step)).normalized()


## v0.11 true while enemy e holds its shield up: it has one and is not winding up, moving, dazed,
## recovering, charmed or afraid. Its own attacks are the opening.
func shield_up(e: int) -> bool:
	if not enemies.has_shield(e) or enemies.mv_state[e] != EnemyPool.MV_NONE or enemies.stun[e] > 0.0:
		return false
	if statuses.charm_index >= 0 and enemies.has_status(e, statuses.charm_index):
		return false
	return not (statuses.flee_index >= 0 and enemies.has_status(e, statuses.flee_index))


## v0.11 a flanker's way: to a spot beside the player, on the side away from where the player
## faces (the aim, else the last walk direction); straight in once it is beside or behind the
## player or close. Around the furniture by the player's flow field when the spot is not in sight.
func _flank_dir(e: int, p: Vector2, to_player: Vector2, dist: float) -> Vector2:
	var r: float = enemies.radius[e]
	if dist < FLANK_CLOSE or dist < 0.001:
		return room.steer(p, player_pos, r)
	var front: Vector2 = DIRS8[aim] if aim >= 0 and aim < DIRS8.size() else _last_dir
	var rel := -to_player / dist
	if rel.dot(front) < FLANK_SIDE:
		return room.steer(p, player_pos, r)
	var side := rel - front * rel.dot(front)
	# v0.14 with a surround slot (more than one colleague closing in) the flanker takes its slot's
	# side, so two flankers come round both sides instead of the same one.
	var slot: Vector2 = _ai_slot.get(enemies.id[e], Vector2.ZERO)
	if slot != Vector2.ZERO:
		var want := slot - front * slot.dot(front)
		if want.length_squared() > 0.0004:
			side = want
	if side.length_squared() < 0.0004:
		side = front.orthogonal() * (1.0 if enemies.id[e] % 2 == 0 else -1.0)
	var target := player_pos + side.normalized() * FLANK_DIST
	var inner := Rect2(room.inner).grow(-r - 8.0)
	target = target.clamp(inner.position, inner.end)
	# A spot pushed onto a wall where the flanker already stands: straight in (agy's review).
	if target.distance_squared_to(p) < 144.0:
		return room.steer(p, player_pos, r)
	if room.line_clear(p, target, r):
		return (target - p).normalized()
	return room.steer(p, player_pos, r)


## v0.14 smarter colleagues (Mark, 17 Dec 2026: "Game is still too easy ... Don't solve it with
## more enemies - make enemies smarter (flanking, leading shots, dodging, cover use, coordinated
## attacks)"). Per enemy type an `ai` block (enemies.json) turns each on; Tuning has a factor or a
## switch for each (balance.cfg [ai]). Every draw is from the combat stream; the v0.12 tells still
## come before every attack.
##   lead (0..1): an aimed shot (a fan or a single; not a ring, a wall or a closing ring) aims that
##     share of the way to where the player will be when it arrives, from the player's walking
##     velocity (the actual movement, smoothed); a told shot or dash counts the rest of its windup
##     too. A dash leads DASH_LEAD as much. At most LEAD_MAX_T s ahead.
##   dodge (chance): a player shot about to hit (within DODGE_HORIZON s) makes it hop aside
##     (DODGE_SPEED for DODGE_TIME s, once per DODGE_CD s; a failed roll waits DODGE_MISS_CD s).
##   cover (bool, ranged types): it waits behind shot-blocking furniture on the far side from the
##     player, steps out when its next shot is due (COVER_PEEK s before) and holds its shot until it
##     has a line of fire; after COVER_STALE s without a shot it stays out until it has fired.
##   surround (bool, chasers): the colleagues closing in share the circle round the player, each
##     walking round the player (closing in to about SURROUND_R) to its own side before it goes
##     straight in: a pincer, never a queue.
##   weave (bool): the player shoots in eight directions only; a ranged colleague at its distance
##     steps off the nearest firing line and stands between them, one walking in veers off the line
##     the player shoots along.
##   bracket (bool): see _bracket.
##   (every colleague with an `ai` block) falls back while the player is transformed: _falls_back.
##   squad (bool): when it starts a told shot or dash, two colleagues of the squad
##     on another side of the player with a shot or dash nearly ready starts its own SQUAD_STAGGER
##     s later: crossfire. A caller waits SQUAD_CD s before it calls again.
## AI_RAMP scales lead and dodge on the first floors (index 0, 1, 2), so the start stays learnable;
## squads start on floor 2.
const AI_RAMP: Array[float] = [0.5, 0.8, 1.0]
const LEAD_MAX_T := 1.1
## The share of its `lead` a dash uses (a dash is fast; a full lead overshoots a player who stops).
const DASH_LEAD := 0.8
const DODGE_HORIZON := 0.35
const DODGE_PAD := 6.0
const DODGE_SPEED := 300.0
const DODGE_TIME := 0.16
const DODGE_CD := 1.0
const DODGE_MISS_CD := 0.5
const DODGE_EVERY := 4
const DODGE_SCAN := 120
const DODGE_CHAOS := 300
## A colleague slowed below this speed factor (frozen, say) does not sidestep.
const DODGE_MIN_SPEED := 0.3
## How far ahead a weave or a walk round the player looks for room (units).
const STEP_PROBE := 20.0
## Units an ordinary colleague keeps from a transformed player.
const FALL_BACK := 190.0
const FALL_BACK_HOLD := 25.0
## A colleague falling back takes no direction that leads towards the player by more than this (dot).
const FALL_BACK_TURN := -0.2
const COVER_EVERY := 30
const COVER_PAD := 12.0
const COVER_PEEK := 1.5
const COVER_STALE := 2.5
## Flow fields of the room's cache (RoomLayout.NAV_CACHE) kept free for other targets.
const COVER_FIELDS := 6
const SURROUND_R := 80.0
const SURROUND_EVERY := 10
## A chaser more than this many radians off its side walks round the player first.
const SURROUND_ARC := 1.0
## A weaving colleague leaves a firing line it stands within this many radians of (about 13 degrees).
const WEAVE_BAND := 0.23
const WEAVE_CLOSE := 90.0
## Half the gap of a bracketed shot pair at the player (units).
const BRACKET := 24.0
const SQUAD_PULL := 2.5
const SQUAD_STAGGER := 0.18
const SQUAD_COS := 0.77
const SQUAD_RANGE := 420.0
const SQUAD_CD := 1.0
var _ai_pvel := Vector2.ZERO
var _ai_prev := Vector2.ZERO
## id -> [s left, velocity] of a running sidestep; id -> tick from which it may dodge again.
var _ai_dodge := {}
var _ai_dodge_ready := {}
## id -> its cover spot (Vector2.INF: none) and the tick it chooses again; id -> tick of its last shot.
var _ai_cover := {}
var _ai_cover_tick := {}
var _ai_fired := {}
## id -> the unit vector of its side of the player (surround).
var _ai_slot := {}
var _ai_squad_ready := {}


## v0.17 movement patterns (docs/plans/v0.17.md §3; enemies.json `move` {pattern, numbers}).
## The pattern decides where a colleague wants to be; the v0.14 `ai` block bends it (a dodge hop
## and the fall-back of a cornered ranged one come first; `cover` is the anchor's hop target).
## No RNG: what varies between colleagues comes from their id and the tick, so the combat stream
## is not touched.
##   chase          straight at you, getting impatient: up to `surge` x its speed after `ramp` s of
##                  walking, back to 1 after each of its moves (De Klant)
##   dart           bursts of `burst` s at `burst_mult` x its speed towards you (`spread` degrees
##                  off the line), then stands `pause` [min, max] s (De Stagiair)
##   keep_distance  holds `min`..`max` units away and strafes round you, turning the other way
##                  every `flip` s or at a wall (De Projectmanager, HR)
##   patrol_charge  walks a square of `side` units round a point that drifts after you; when you
##                  are in line (within `line` units on x or y) and within `sight`, it charges at
##                  `charge_mult` x its speed for `charge` s (De Scrum Master)
##   anchor         stays put; every `every` s a hop of `hop` s at `hop_mult` x its speed, to cover
##                  (ai.cover) or to `keep` units away (De Printer)
##   flank          the v0.11 flank: wide round to your back half (De Recruiter)
##   stalk          walks at you until `near` units, then paces side to side in front of you at
##                  `pace` x its speed, turning every `flip` s (the Manager)
## A pattern blocked by a wall walks straight at you for MP_FALLBACK_TICKS.
const MP_FALLBACK_TICKS := 30
## v0.17 the beat before a dart's burst and a patrol's charge (their tell), seconds.
## Round 6: a real tell now (its sound, the body cue, the dash's contour), so as long as a dash's
## readable minimum about.
const READY_S := 0.45
const ALERT_S := 0.45
var _mp_blocked := {}
## v0.17 round 8: each pattern mover's eased heading (by id), and how fast it turns (units of the
## direction vector per second: about 0.15 s from standing to a full step, 0.3 s to reverse).
var _heading := {}
var _hd_id := PackedInt32Array()
var _hd_unit := PackedVector2Array()
var _hd_spd := PackedFloat32Array()
## Round 9: each pacing colleague's current leg end and leg count (by id).
var _patrol_goal := {}
var _patrol_leg := {}
const TURN_RATE := 9.0       # rad/s: a reversal in about a third of a second
const ACCEL := 14.0          # direction-lengths per second: a walk in 0.07 s, a 2x burst in 0.15 s
const BRAKE := 30.0          # a stop in a few ticks (a plant, a landing, a pause)


## A deterministic 0..1 from an enemy's id and a counter (no RNG stream).
static func _mp_noise(id: int, n: int) -> float:
	var x := sin(float(id) * 12.9898 + float(n) * 78.233) * 43758.5453
	return x - floorf(x)


func _pattern_move(e: int, def: Dictionary, p: Vector2, to_player: Vector2, dist: float) -> Vector2:
	var mv: Dictionary = def.get("move", {})
	var id: int = enemies.id[e]
	var r: float = enemies.radius[e]
	var toward := to_player / maxf(dist, 0.001)
	if int(_mp_blocked.get(id, -1)) > tick:
		return room.steer(p, player_pos, r)
	var since_move := tick - enemies.strike_tick[e]
	match int(enemies.move_pat[e]):
		EnemyPool.MP_CHASE:
			if since_move < TICKS_PER_SECOND:
				enemies.mp_t[e] = 0.0
			enemies.mp_t[e] += DT
			var surge := float(mv.get("surge", 1.0))
			var ramp := maxf(float(mv.get("ramp", 2.0)), 0.1)
			return room.steer(p, player_pos, r) * (1.0 + (surge - 1.0) * minf(enemies.mp_t[e] / ramp, 1.0))
		EnemyPool.MP_DART:
			enemies.mp_t[e] -= DT
			# v0.17 (round-1 review): it plants its feet READY_S before a burst (mp_s 2, its tell).
			if enemies.mp_t[e] <= 0.0 and enemies.mp_s[e] == 0:
				# Round 8: the plant is a tell like any other: it waits while two tells just started
				# (the 0.3 s cap), and it picks its line now, so the body shows where it will go.
				if _tell_held(e, def):
					return Vector2.ZERO
				_tell_starts.append(tick)
				enemies.mp_s[e] = 2
				enemies.mp_t[e] = float(mv.get("ready", READY_S))
				var spread := deg_to_rad(float(mv.get("spread", 35.0)))
				var ang := (_mp_noise(id, tick) * 2.0 - 1.0) * spread
				var aim := room.steer(p, player_pos, r)
				enemies.mp_v[e] = (aim if aim != Vector2.ZERO else toward).rotated(ang) * 1000.0
				# Round 6: the burst hurts on contact, so its plant is a told dash (attack index -2:
				# no bark, the type's dash voice and the body cue).
				ev_tells.append([enemies.type[e], p, "dash", id, -2])
				return Vector2.ZERO
			if enemies.mp_t[e] <= 0.0:
				if enemies.mp_s[e] == 2:
					ev_strikes.append([enemies.type[e], p, "dash"])      # round 8: the burst is heard
				enemies.mp_s[e] = 1 if enemies.mp_s[e] == 2 else 0
				var n := int(enemies.mp_v[e].x) & 0xffff
				if enemies.mp_s[e] == 1:
					enemies.mp_t[e] = float(mv.get("burst", 0.35))
				else:
					var pause: Array = mv.get("pause", [0.3, 0.55])
					enemies.mp_t[e] = lerpf(float(pause[0]), float(pause[-1]), _mp_noise(id, tick + n))
			if enemies.mp_s[e] == 1:
				return enemies.mp_v[e].normalized() * float(mv.get("burst_mult", 2.0))
			return Vector2.ZERO
		EnemyPool.MP_KEEP:
			enemies.mp_t[e] -= DT
			if enemies.mp_t[e] <= 0.0:
				enemies.mp_t[e] = float(mv.get("flip", 2.2)) * (0.8 + 0.4 * _mp_noise(id, tick))
				enemies.mp_s[e] ^= 1
			var lo := float(mv.get("min", 150.0))
			var hi := float(mv.get("max", 210.0))
			if dist > hi:
				return room.steer(p, player_pos, r)
			var side := 1.0 if enemies.mp_s[e] == 0 else -1.0
			var radial := 0.0
			if dist < lo:
				radial = -1.0
			var d := toward.orthogonal() * side * 0.8 + toward * radial
			return d.normalized() if d.length_squared() > 0.0001 else Vector2.ZERO
		EnemyPool.MP_PATROL:
			if enemies.mp_s[e] == 1:
				enemies.mp_t[e] -= DT
				if enemies.mp_t[e] <= 0.0 or dist < r + PLAYER_CONTACT:
					enemies.mp_s[e] = 0
					enemies.mp_t[e] = 0.0
					enemies.mp_v[e] = p
				return room.steer(p, player_pos, r) * float(mv.get("charge_mult", 1.8))
			if enemies.mp_s[e] == 2:
				# v0.17 it spotted you in line: a beat of surprise (its tell), then the charge.
				enemies.mp_t[e] -= DT
				if enemies.mp_t[e] <= 0.0:
					enemies.mp_s[e] = 1
					enemies.mp_t[e] = float(mv.get("charge", 1.1))
					ev_strikes.append([enemies.type[e], p, "dash"])      # round 8: the charge is heard
				return Vector2.ZERO
			var line := float(mv.get("line", 26.0))
			if since_move > TICKS_PER_SECOND and dist < float(mv.get("sight", 260.0)) and (absf(to_player.x) < line or absf(to_player.y) < line):
				if _tell_held(e, def):
					return Vector2.ZERO
				_tell_starts.append(tick)
				enemies.mp_s[e] = 2
				enemies.mp_t[e] = float(mv.get("alert", ALERT_S))
				ev_tells.append([enemies.type[e], p, "dash", id, -2])
				return Vector2.ZERO
			enemies.mp_t[e] += DT
			# The square's centre drifts after the player, slowly.
			enemies.mp_v[e] = enemies.mp_v[e].move_toward(player_pos, float(mv.get("drift", 22.0)) * DT)
			# Round 8-9: it paces a line across your way (a guard on its beat): each leg's end is
			# fixed when the leg starts, and it turns there (or after a leg and a half of time).
			var side := float(mv.get("side", 48.0))
			var leg := side / maxf(enemies.speed[e], 1.0)
			var goal: Vector2 = _patrol_goal.get(id, Vector2.INF)
			if goal == Vector2.INF or p.distance_to(goal) < 12.0 or enemies.mp_t[e] > leg * 1.5:
				var turn_side := 1.0 if int(_patrol_leg.get(id, 0)) % 2 == 0 else -1.0
				_patrol_leg[id] = int(_patrol_leg.get(id, 0)) + 1
				goal = room.resolve_circle(enemies.mp_v[e] + toward.orthogonal() * side * 0.5 * turn_side, r, false)
				_patrol_goal[id] = goal
				enemies.mp_t[e] = 0.0
			var to := goal - p
			return to.normalized() if to.length() > 2.0 else Vector2.ZERO
		EnemyPool.MP_ANCHOR:
			enemies.mp_t[e] -= DT
			if enemies.mp_t[e] <= 0.0:
				enemies.mp_s[e] = 1 - enemies.mp_s[e]
				enemies.mp_t[e] = float(mv.get("hop", 0.35)) if enemies.mp_s[e] == 1 else float(mv.get("every", 2.6)) * (0.8 + 0.4 * _mp_noise(id, tick))
			if enemies.mp_s[e] == 0:
				return Vector2.ZERO
			var hop := float(mv.get("hop_mult", 1.6))
			var ai: Dictionary = def.get("ai", {})
			if _ai_covers(e, ai):
				return _cover_dir(e, def, p, dist) * hop
			var keep := float(mv.get("keep", def.get("keepDistance", 130.0)))
			if dist < keep * 0.8:
				return -toward * hop
			if dist > keep * 1.25:
				return room.steer(p, player_pos, r) * hop
			return toward.orthogonal() * (1.0 if id % 2 == 0 else -1.0) * hop
		EnemyPool.MP_FLANK:
			return _flank_dir(e, p, to_player, dist)
		EnemyPool.MP_STALK:
			var near := float(mv.get("near", 110.0))
			if dist > near * 1.3:
				enemies.mp_t[e] = 0.0
				return room.steer(p, player_pos, r)
			enemies.mp_t[e] -= DT
			if enemies.mp_t[e] <= 0.0:
				enemies.mp_t[e] = float(mv.get("flip", 1.6))
				enemies.mp_s[e] ^= 1
			var side := 1.0 if enemies.mp_s[e] == 0 else -1.0
			var d := toward.orthogonal() * side + (toward * 0.4 if dist > near else -toward * 0.3)
			return d.normalized() * float(mv.get("pace", 0.7))
	return room.steer(p, player_pos, r)


func _ai_reset() -> void:
	_mp_blocked.clear()
	_heading.clear()
	_hd_id.fill(-1)
	_patrol_goal.clear()
	_patrol_leg.clear()
	_tell_starts.clear()
	_tell_wait.clear()
	_ai_pvel = Vector2.ZERO
	_ai_prev = Vector2.INF
	_ai_dodge.clear()
	_ai_dodge_ready.clear()
	_ai_cover.clear()
	_ai_cover_tick.clear()
	_ai_fired.clear()
	_ai_slot.clear()
	_ai_squad_ready.clear()


## The factor on lead and dodge on this floor (AI_RAMP; 1.0 from floor 4, and outside a floor run
## the first floor's).
func ai_ramp() -> float:
	return AI_RAMP[floor_index] if floor_index < AI_RAMP.size() else 1.0


## Once per tick: the player's smoothed walking velocity (a jump, a new room, is not walking) and
## the surround slots.
func _ai_tick() -> void:
	if _ai_prev != Vector2.INF:
		var v := (player_pos - _ai_prev) / DT
		if v.length() > 600.0:
			v = Vector2.ZERO
		_ai_pvel = _ai_pvel.lerp(v, 0.25)
	_ai_prev = player_pos
	if (tick % SURROUND_EVERY) == 0:
		_assign_slots()


## The velocity the colleagues read off the player (units/s).
func player_drift() -> Vector2:
	return _ai_pvel


## Where enemy e aims attack `at`: the direction to the player, led by its `ai.lead` for an aimed
## shot or a dash; `extra` s of windup still to come before it goes.
func _lead_aim(e: int, ai: Dictionary, at: Dictionary, extra: float) -> Vector2:
	var p: Vector2 = enemies.pos[e]
	# Lore phase 4: a blind boss aims at the last spot it heard, never leads.
	if _is_blind(enemies.type[e]):
		return heard_pos - p
	var to := player_pos - p
	var kind: String = at.get("kind", "shot")
	var lead := float(ai.get("lead", 0.0)) * Tuning.ai_lead * ai_ramp()
	if lead <= 0.0 or player_dead or not (kind == "shot" or kind == "dash") or enemies.no_lead[e] != 0:
		return to
	if kind == "shot" and (str(at.get("form", "fan")) != "fan" or float(at.get("spread", 0.0)) >= 300.0):
		return to
	# As the move flies: a shot at its speed x shot_speed_mult (_enemy_fire), a dash at its own
	# speed (MV_DASH; 450 by default).
	var speed := float(at.get("speed", 90.0)) * shot_speed_mult if kind == "shot" else float(at.get("speed", 450.0))
	if kind == "dash":
		lead *= DASH_LEAD
	return lead_point(p, speed, lead, extra) - p


## The point `lead` (0..1) of the way from the player to where it will be when something leaving
## `from` at `speed` units/s after `extra` s reaches it (the player keeps its velocity), inside the room.
func lead_point(from: Vector2, speed: float, lead: float, extra := 0.0) -> Vector2:
	var to := player_pos - from
	var v := _ai_pvel
	if speed <= 1.0 or v.length_squared() < 1.0:
		return player_pos
	# |to + v (extra + t)| = speed t: the flight time t of the intercept.
	var start := to + v * extra
	var a := v.dot(v) - speed * speed
	var b := 2.0 * start.dot(v)
	var c := start.dot(start)
	var t := start.length() / speed
	if absf(a) <= 0.001:
		# As fast as the shot: b t + c = 0 (agy's review).
		if b < 0.0:
			t = -c / b
	else:
		var disc := b * b - 4.0 * a * c
		if disc >= 0.0:
			var sq := sqrt(disc)
			var best := INF
			for x in [(-b - sq) / (2.0 * a), (-b + sq) / (2.0 * a)]:
				if x > 0.0 and x < best:
					best = x
			if best < INF:
				t = best
	t = minf(t + extra, LEAD_MAX_T)
	var inner := Rect2(room.inner).grow(-PLAYER_BODY)
	return (player_pos + v * t * lead).clamp(inner.position, inner.end)


## True (and moves it) while enemy e is in a sidestep.
func _ai_dodging(e: int, speed_mult := 1.0) -> bool:
	var id: int = enemies.id[e]
	if not _ai_dodge.has(id):
		return false
	var d: Array = _ai_dodge[id]
	# A slowed colleague hops slower (a status's speed factor; agy's review).
	enemies.pos[e] = room.resolve_circle(enemies.pos[e] + d[1] * speed_mult * DT, enemies.radius[e], false)
	d[0] = float(d[0]) - DT
	if float(d[0]) <= 0.0:
		_ai_dodge.erase(id)
	return true


## The share (0..1) of enemy slot e's sidestep done, or -1 when it is not dodging (for the view).
func dodge_fill(e: int) -> float:
	var d = _ai_dodge.get(enemies.id[e], null)
	if d == null:
		return -1.0
	return clampf(1.0 - float(d[0]) / DODGE_TIME, 0.0, 1.0)


## Looks (every DODGE_EVERY ticks, staggered) for a player shot about to hit enemy e and, on a
## roll of its `ai.dodge`, starts a sidestep away from the shot's line. True when it started one.
func _ai_try_dodge(e: int, ai: Dictionary) -> bool:
	var chance := float(ai.get("dodge", 0.0)) * Tuning.ai_dodge * ai_ramp()
	# In a storm of the player's shots (DODGE_CHAOS live) nobody can read one shot: no sidesteps,
	# and no scan cost on the busiest ticks.
	if chance <= 0.0 or proj.count == 0 or proj.live > DODGE_CHAOS:
		return false
	var id: int = enemies.id[e]
	if (tick + id) % DODGE_EVERY != 0 or tick < int(_ai_dodge_ready.get(id, 0)):
		return false
	if enemies.held[e] > 0.0 or shield_up(e):
		return false
	var p: Vector2 = enemies.pos[e]
	# The hurtbox capsule's middle and a radius that covers most of it.
	var c := p + Vector2(0.0, (enemies.hurt_down[e] - enemies.hurt_up[e]) * 0.5)
	var reach: float = enemies.hurt_r[e] + enemies.hurt_w[e] + (enemies.hurt_up[e] + enemies.hurt_down[e]) * 0.25 + DODGE_PAD
	var stride := maxi(1, ceili(proj.count / float(DODGE_SCAN)))
	var i := (tick / DODGE_EVERY) % stride
	while i < proj.count:
		if proj.dead[i] == 0:
			var w: Vector2 = proj.vel[i]
			var ww := w.length_squared()
			if ww > 1.0:
				var rel: Vector2 = c - proj.pos[i]
				var t := rel.dot(w) / ww
				if t > 0.0 and t < DODGE_HORIZON:
					var miss := rel - w * t
					if miss.length() <= reach:
						return _start_dodge(e, w, miss, chance)
		i += stride
	return false


func _start_dodge(e: int, w: Vector2, miss: Vector2, chance: float) -> bool:
	var id: int = enemies.id[e]
	if rng.combat.randf() >= chance:
		_ai_dodge_ready[id] = tick + int(DODGE_MISS_CD * TICKS_PER_SECOND)
		return false
	var side := w.orthogonal().normalized()
	if miss.length_squared() > 0.01:
		if side.dot(miss) < 0.0:
			side = -side
	elif id % 2 == 1:
		side = -side
	var p: Vector2 = enemies.pos[e]
	var hop := DODGE_SPEED * DODGE_TIME
	if not _can_step(e, p, side, hop):
		side = -side
		if not _can_step(e, p, side, hop):
			_ai_dodge_ready[id] = tick + int(DODGE_MISS_CD * TICKS_PER_SECOND)
			return false
	_ai_dodge[id] = [DODGE_TIME, side * DODGE_SPEED]
	_ai_dodge_ready[id] = tick + int(DODGE_CD * TICKS_PER_SECOND)
	ev_dodges.append([p, side])
	return true


## v0.14 `ai.weave` (a ranged colleague at its distance): the player shoots in eight directions
## only, so it steps off the player's firing lines - round the player, away from the nearest of
## the eight lines, while it stands within WEAVE_BAND radians of one - and stands its ground
## between them.
func _weave_dir(e: int, p: Vector2) -> Vector2:
	var rel := p - player_pos
	var d := rel.length()
	if d < 1.0:
		return Vector2.ZERO
	var a := rel.angle()
	var off := a - roundf(a / (PI / 4.0)) * (PI / 4.0)
	if absf(off) >= WEAVE_BAND:
		return Vector2.ZERO
	# Godot's orthogonal() turns towards smaller angles.
	var dir := (rel / d).orthogonal() * (-1.0 if off >= 0.0 else 1.0)
	if _can_step(e, p, dir, STEP_PROBE):
		return dir
	return -dir if _can_step(e, p, -dir, STEP_PROBE) else Vector2.ZERO


## v0.14 `ai.weave` on a colleague walking in: while it is farther than WEAVE_CLOSE and stands on
## the line the player is shooting along (within WEAVE_BAND), it veers off it as it comes, so a
## stream of shots does not hit it all the way in.
func _approach_weave(e: int, p: Vector2, dir: Vector2, dist: float) -> Vector2:
	if aim < 0 or aim >= DIRS8.size() or dist < WEAVE_CLOSE:
		return dir
	var rel := (p - player_pos) / maxf(dist, 0.001)
	var off := DIRS8[aim].angle_to(rel)
	if absf(off) >= WEAVE_BAND:
		return dir
	var side := rel.orthogonal() * (-1.0 if off >= 0.0 else 1.0)
	var out := (dir + side * 0.9).normalized()
	return out if _can_step(e, p, out, STEP_PROBE) else dir


## v0.14 `ai.bracket` (from floor 2): a single aimed shot goes as two, either side of the aim,
## BRACKET units out at the player's distance: a step aside walks into one, standing still lets
## both pass. It reads the dodge rather than adding fire (one attack, the same interval).
func _bracket(e: int, ai: Dictionary, at: Dictionary) -> Dictionary:
	if not ai.get("bracket", false) or floor_index < 1 or int(at.get("count", 1)) != 1 \
			or str(at.get("form", "fan")) != "fan" or int(at.get("volleys", 1)) > 1:
		return at
	var dist := maxf(enemies.pos[e].distance_to(player_pos), 40.0)
	var out := at.duplicate()
	out["count"] = 2
	out["spread"] = rad_to_deg(2.0 * atan(BRACKET / dist))
	out["jitter"] = 0.2
	return out


## v0.14 falling back (Mark's Super Senior is in the content PR): while the player is transformed
## (CoreSim.senior_tier > 0) an ordinary colleague with an `ai` block keeps FALL_BACK units away,
## backing off round the furniture; a ranged one still shoots from there. Bosses stand their ground.
func _falls_back(e: int, def: Dictionary, ai: Dictionary, dist: float) -> bool:
	return Tuning.ai_fall_back and senior_tier > 0 and not ai.is_empty() and not def.get("boss", false) \
			and enemies.rank[e] != 2 and dist < FALL_BACK


func _fall_back_dir(e: int, p: Vector2, to_player: Vector2, dist: float) -> Vector2:
	# Far enough (a band of FALL_BACK_HOLD units): it holds there, no stepping in and out.
	if dist > FALL_BACK - FALL_BACK_HOLD:
		return Vector2.ZERO
	var away := -to_player / maxf(dist, 0.001)
	if _can_step(e, p, away, STEP_PROBE):
		return away
	# Against a wall or furniture: the open one of the eight directions that leads most away
	# (along a wall; out of a corner), never back at the player.
	var best := Vector2.ZERO
	var best_dot := FALL_BACK_TURN
	for d in DIRS8:
		var dot := d.dot(away)
		if dot > best_dot and _can_step(e, p, d, STEP_PROBE):
			best = d
			best_dot = dot
	return best


## True when enemy e's body can move `dist` units along `dir` from `p` without touching furniture
## or a wall (agy's review: a point test let a body push into an inside corner every tick).
func _can_step(e: int, p: Vector2, dir: Vector2, dist: float) -> bool:
	# The body fits at the half-way point and at the end (resolve_circle leaves a fitting spot where
	# it is; agy's second review: a segment test from a body touching furniture or the right or
	# bottom wall failed in every direction).
	var r: float = enemies.radius[e]
	for f in [0.5, 1.0]:
		var q: Vector2 = p + dir * dist * f
		if room.resolve_circle(q, r, false).distance_squared_to(q) > 1.0:
			return false
	return true


## True when enemy e uses cover (a ranged type with `ai.cover`, the switch on).
func _ai_covers(e: int, ai: Dictionary) -> bool:
	return Tuning.ai_cover and ai.get("cover", false) and enemies.behaviour[e] == EnemyPool.B_RANGED


## True when a shot from `from` reaches the player (no shot-blocking furniture in between).
func _fire_line(from: Vector2) -> bool:
	for k in room.obstacles.size():
		if room.blocks_shots[k] != 0 and RoomLayout._segment_hits_rect(from, player_pos, Rect2(room.obstacles[k])):
			return false
	return true


## Seconds until enemy e's next shot (told or not) is due; INF without one.
func _next_shot_in(e: int, def: Dictionary) -> float:
	var attacks: Array = def.get("attacks", [])
	var best := INF
	var dist: float = enemies.pos[e].distance_to(player_pos)
	var frac: float = enemies.hp[e] / maxf(enemies.max_hp[e], 0.001)
	for a in mini(attacks.size(), EnemyPool.ATTACKS):
		var at: Dictionary = attacks[a]
		if str(at.get("kind", "shot")) != "shot":
			continue
		# Only a shot it could fire from where the player is (agy's review: a shot waiting for
		# `reach`, a floor or a share of hit points kept it out of cover, or in it for good).
		if dist > float(at.get("reach", 1.0e9)) or dist < float(at.get("min_reach", 0.0)):
			continue
		if frac > float(at.get("below", 1.0)) or frac <= float(at.get("above", 0.0)):
			continue
		if is_move_attack(at) and not _moves_on(e, def, at):
			continue
		best = minf(best, enemies.shot_cd[a * EnemyPool.MAX + e])
	return best


## A cover spot for enemy e: just behind a shot-blocking obstacle on the far side from the player,
## at a fair distance from the player (`keepDistance` x 0.7 to x 2.2), open floor, not taken by
## another colleague; the nearest such spot to e. Vector2.INF when there is none.
func cover_spot(e: int, keep: float) -> Vector2:
	var p: Vector2 = enemies.pos[e]
	var r: float = enemies.radius[e]
	var inner := Rect2(room.inner).grow(-r - 4.0)
	var best := Vector2.INF
	var best_score := INF
	for k in room.obstacles.size():
		if room.blocks_shots[k] == 0:
			continue
		var box := Rect2(room.obstacles[k])
		if box.size.x < 12.0 or box.size.y < 12.0 or not inner.intersects(box):
			continue
		var centre := box.get_center()
		var away := centre - player_pos
		if away.length_squared() < 1.0:
			continue
		away = away.normalized()
		var half := box.size * 0.5
		var to_edge := minf(half.x / maxf(absf(away.x), 0.001), half.y / maxf(absf(away.y), 0.001))
		var spot := centre + away * (to_edge + r + COVER_PAD)
		if not inner.has_point(spot) or not room.is_open(spot) or room._nav_blocked(room._nav_cell(spot)):
			continue
		var pd := spot.distance_to(player_pos)
		if pd < keep * 0.7 or pd > keep * 2.2:
			continue
		if not RoomLayout._segment_hits_rect(player_pos, spot, box):
			continue
		var score := p.distance_to(spot)
		for o in enemies.count:
			if o != e and enemies.alive[o] != 0 and _ai_cover.get(enemies.id[o], Vector2.INF).distance_squared_to(spot) < 900.0:
				score += 200.0
		if score < best_score:
			best_score = score
			best = spot
	return best


## A covering colleague's way: to its cover spot while its next shot is not due, else out into the
## open as a ranged colleague (towards the player until it has a line of fire).
func _cover_dir(e: int, def: Dictionary, p: Vector2, dist: float) -> Vector2:
	var id: int = enemies.id[e]
	var keep := float(def.get("keepDistance", 120.0))
	var r: float = enemies.radius[e]
	# The first choice staggered over COVER_EVERY ticks (agy's review: a whole wave chose at once).
	if not _ai_cover_tick.has(id):
		_ai_cover_tick[id] = tick + id % COVER_EVERY
		_ai_fired[id] = tick
	if tick >= int(_ai_cover_tick[id]):
		_ai_cover_tick[id] = tick + COVER_EVERY + id % 7
		_ai_cover[id] = cover_spot(e, keep)
	var spot: Vector2 = _ai_cover.get(id, Vector2.INF)
	# Hidden COVER_STALE s without a shot (since it took cover or last fired): out until it fires.
	var stale := tick - int(_ai_fired.get(id, tick)) > int(COVER_STALE * TICKS_PER_SECOND)
	if spot != Vector2.INF and dist > keep * 0.6 and _next_shot_in(e, def) > COVER_PEEK and not stale:
		if p.distance_squared_to(spot) < 16.0:
			return Vector2.ZERO
		# Straight when the way is clear; around the furniture only when the spot's flow field is
		# already known or few are asked for (agy's review: many spots thrashed the room's cache).
		if room.line_clear(p, spot, r):
			return (spot - p).normalized()
		if room._flow_cache.has(room._nav_cell(spot)) or room._flow_cache.size() < RoomLayout.NAV_CACHE - COVER_FIELDS:
			return room.steer(p, spot, r)
		# The room's flow-field cache is nearly full: out in the open this time (towards the player).
		return room.steer(p, player_pos, r)
	# Out of cover: as an ordinary ranged colleague, but towards the player while the line is blocked.
	if not _fire_line(p):
		return room.steer(p, player_pos, r)
	var to := player_pos - p
	if dist < keep * 0.8:
		return -to / maxf(dist, 0.001)
	if dist > keep * 1.2:
		return room.steer(p, player_pos, r)
	if Tuning.ai_weave and def.get("ai", {}).get("weave", false):
		return _weave_dir(e, p)
	return (to / maxf(dist, 0.001)).orthogonal() * (1.0 if id % 2 == 0 else -1.0)


## The surround slots: the chasers (an ordinary colleague walking at the player, `ai.surround`)
## share the circle round the player, in the order they stand round it, evenly spaced and turned
## as little as possible from where they are. The slots are dealt again only when the chasers
## change (one freed, one more in), so nobody swaps sides on the way. One chaser alone has none.
func _assign_slots() -> void:
	if not Tuning.ai_surround or player_dead:
		_ai_slot.clear()
		return
	var who: Array = []
	for e in enemies.count:
		if enemies.alive[e] == 0 or enemies.rank[e] == 2:
			continue
		var b: int = enemies.behaviour[e]
		if b == EnemyPool.B_RANGED or enemies.speed[e] <= 0.0:
			continue
		var t: int = enemies.type[e]
		if t >= enemy_defs.size() or not enemy_defs[t].get("ai", {}).get("surround", false):
			continue
		var d: Vector2 = enemies.pos[e] - player_pos
		who.append([d.angle(), enemies.id[e]])
	var n := who.size()
	if n < 2:
		_ai_slot.clear()
		return
	var same := n == _ai_slot.size()
	if same:
		for w in who:
			if not _ai_slot.has(int(w[1])):
				same = false
				break
	if same:
		return
	_ai_slot.clear()
	who.sort_custom(func(x, y): return x[0] < y[0] or (x[0] == y[0] and x[1] < y[1]))
	var step := TAU / n
	# The circular mean of (angle - k step): the turn that moves them least.
	var sx := 0.0
	var sy := 0.0
	for k in n:
		var a: float = who[k][0] - k * step
		sx += cos(a)
		sy += sin(a)
	var base := atan2(sy, sx)
	for k in n:
		_ai_slot[int(who[k][1])] = Vector2.RIGHT.rotated(base + k * step)


## A chaser with a slot: straight at the player (around the furniture) once it stands within
## SURROUND_ARC of its side; else round the player towards its side, closing in to SURROUND_R
## plus its reach on the way (out of the player's reach, never through the player).
func _slot_dir(e: int, p: Vector2, dist: float) -> Vector2:
	var r: float = enemies.radius[e]
	var slot: Vector2 = _ai_slot[enemies.id[e]]
	if dist < 1.0:
		return Vector2.ZERO
	var rel := (p - player_pos) / dist
	var off := rel.angle_to(slot)
	if absf(off) < SURROUND_ARC:
		return room.steer(p, player_pos, r)
	var ring := SURROUND_R + r + PLAYER_CONTACT
	# Godot's orthogonal() turns towards smaller angles: the way round is its opposite for off > 0.
	var round_dir := (rel.orthogonal() * (-1.0 if off > 0.0 else 1.0) + rel * clampf((ring - dist) / ring, -1.5, 1.0)).normalized()
	if _can_step(e, p, round_dir, STEP_PROBE):
		return round_dir
	return room.steer(p, player_pos, r)


## Enemy e just started told attack `at`: one squad mate (two from floor 6) on another side of the
## player, with a told shot or dash that fits and is due within SQUAD_PULL s, starts its own
## SQUAD_STAGGER s later (the next one twice that).
func _squad_call(e: int, def: Dictionary, at: Dictionary) -> void:
	if not Tuning.ai_squad or floor_index < 1 or def.get("boss", false) or not def.get("ai", {}).get("squad", false):
		return
	var kind: String = at.get("kind", "shot")
	if kind != "shot" and kind != "dash":
		return
	var id: int = enemies.id[e]
	if tick < int(_ai_squad_ready.get(id, 0)):
		return
	var mine := (enemies.pos[e] - player_pos).normalized()
	var want := 2
	var picks: Array = []
	for o in enemies.count:
		if o == e or enemies.alive[o] == 0 or enemies.mv_state[o] != EnemyPool.MV_NONE or enemies.stun[o] > 0.0:
			continue
		var od: Dictionary = enemy_defs[enemies.type[o]]
		if od.get("boss", false) or not od.get("ai", {}).get("squad", false) or _pattern_on(o, od):
			continue
		if tick < int(_ai_squad_ready.get(enemies.id[o], 0)):
			continue
		var to: Vector2 = enemies.pos[o] - player_pos
		var d := to.length()
		if d > SQUAD_RANGE or d < 1.0 or (to / d).dot(mine) > SQUAD_COS:
			continue
		if (statuses.charm_index >= 0 and enemies.has_status(o, statuses.charm_index)) \
				or (statuses.flee_index >= 0 and enemies.has_status(o, statuses.flee_index)):
			continue
		var attacks: Array = od.get("attacks", [])
		for b in mini(attacks.size(), EnemyPool.ATTACKS):
			var ob: Dictionary = attacks[b]
			var ok: String = ob.get("kind", "shot")
			if not (ok == "shot" or ok == "dash") or not is_move_attack(ob) or not _moves_on(o, od, ob):
				continue
			var frac: float = enemies.hp[o] / maxf(enemies.max_hp[o], 0.001)
			if frac > float(ob.get("below", 1.0)) or frac <= float(ob.get("above", 0.0)):
				continue
			# A mate behind cover would only hold its shot (agy's review).
			if ok == "shot" and _ai_covers(o, od.get("ai", {})) and not _fire_line(enemies.pos[o]):
				continue
			if d > float(ob.get("reach", 1.0e9)) or d < float(ob.get("min_reach", 0.0)):
				continue
			var slot := b * EnemyPool.MAX + o
			if enemies.shot_cd[slot] > SQUAD_PULL:
				continue
			picks.append([(to / d).dot(mine), o, slot])
			break
	if picks.is_empty():
		return
	picks.sort_custom(func(x, y): return x[0] < y[0] or (x[0] == y[0] and x[1] < y[1]))
	_ai_squad_ready[id] = tick + int(SQUAD_CD * TICKS_PER_SECOND)
	for k in mini(want, picks.size()):
		enemies.shot_cd[int(picks[k][2])] = SQUAD_STAGGER * (k + 1)
		_ai_squad_ready[enemies.id[int(picks[k][1])]] = tick + int(SQUAD_CD * TICKS_PER_SECOND)


## Pushes overlapping enemies apart (half each), in slot order, so a horde spreads out instead
## of stacking on one spot. At most 64 enemies: about 2000 pair checks per tick.
## v0.17 personal space between colleagues: within SPACE x their two bodies they drift apart by
## SPACE_PUSH of the overlap per tick.
const SPACE := 2.4
## Round 9: a firmer personal space (colleagues stood in each other).
const SPACE_PUSH := 0.2


func _separate_enemies() -> void:
	var space_mult := float(band.get("space", 1.0))
	# Lore phase 4, round 5: a band's `wall_space` keeps walking colleagues that far off the walls
	# (the Hold Queue's crowd no longer piles up against the side where the player came in).
	var ws := float(band.get("wall_space", 0.0))
	# (only in a plain room, and only for a colleague inside it: a closet's or hall's corridors lie
	# outside open_rect, where the push would grow without end)
	if ws > 0.0 and Tuning.move_patterns and room.shape.is_empty():
		var inner := Rect2(room.open_rect)
		for e in enemies.count:
			if enemies.alive[e] == 0 or not _gives_way(e):
				continue
			var p: Vector2 = enemies.pos[e]
			if not inner.has_point(p):
				continue
			var push := Vector2.ZERO
			push.x += maxf(ws - (p.x - inner.position.x), 0.0) - maxf(ws - (inner.end.x - p.x), 0.0)
			push.y += maxf(ws - (p.y - inner.position.y), 0.0) - maxf(ws - (inner.end.y - p.y), 0.0)
			if push != Vector2.ZERO:
				enemies.pos[e] = room.resolve_circle(p + push * SPACE_PUSH * 0.5, enemies.radius[e], false)
	# Round 10: who gives way, once per colleague (not per pair: the fuzzer's frame time).
	_give.resize(enemies.count)
	for e in enemies.count:
		_give[e] = 1 if enemies.alive[e] != 0 and _gives_way(e) else 0
	for a in enemies.count:
		if enemies.alive[a] == 0:
			continue
		for b in range(a + 1, enemies.count):
			if enemies.alive[b] == 0:
				continue
			var d: Vector2 = enemies.pos[b] - enemies.pos[a]
			var min_d: float = enemies.radius[a] + enemies.radius[b]
			var dist_sq := d.length_squared()
			if dist_sq >= min_d * min_d:
				# v0.17 personal space: the drawn colleagues are wider than their bodies, so two
				# within SPACE x their bodies drift apart gently (a crowd stays readable, no blob).
				# (lore phase 4, round 4: a band's `space` widens it: the Hold Queue's crowd keeps apart)
				var room_d := min_d * SPACE * space_mult
				# Round 4: also while one of them winds up (its held pose needs the room most); never
				# during a dash.
				# Round 9 (agy): only a walking colleague gives way; one that is planted, pausing,
				# anchored or winding up stands (no puck-like drift), the walker takes the whole push.
				var ma := _give[a] != 0
				var mb := _give[b] != 0
				if Tuning.move_patterns and dist_sq < room_d * room_d and (ma or mb):
					var dd := sqrt(dist_sq)
					var nn := d / dd
					var soft := nn * (room_d - dd) * SPACE_PUSH * (1.0 if ma and mb else 2.0)
					if ma:
						enemies.pos[a] = room.resolve_circle(enemies.pos[a] - soft, enemies.radius[a], false)
					if mb:
						enemies.pos[b] = room.resolve_circle(enemies.pos[b] + soft, enemies.radius[b], false)
				continue
			var dist := sqrt(dist_sq)
			var n := d / dist if dist > 0.001 else Vector2.RIGHT.rotated(float(a + b))
			var push := n * (min_d - dist) * 0.5
			if _is_rival(enemies.type[a], enemies.type[b]) and _may_infight(a) and _may_infight(b):
				push += n * INFIGHT_PUSH
				_infight(a, b)
			# v0.9: a body that never walks (a spawner, speed 0) stays put; the other takes the push.
			var still_a: bool = enemies.speed[a] <= 0.0
			var still_b: bool = enemies.speed[b] <= 0.0
			if not still_a:
				enemies.pos[a] = room.resolve_circle(enemies.pos[a] - push * (2.0 if still_b else 1.0), enemies.radius[a], false)
			if not still_b:
				enemies.pos[b] = room.resolve_circle(enemies.pos[b] + push * (2.0 if still_a else 1.0), enemies.radius[b], false)


var _give := PackedByteArray()


## v0.17 round 9: a colleague that is walking (no move running, not planted, not anchored still).
func _gives_way(e: int) -> bool:
	if enemies.speed[e] <= 0.0 or enemies.mv_state[e] != EnemyPool.MV_NONE or enemies.stun[e] > 0.0:
		return false
	var pat: int = enemies.move_pat[e]
	if enemies.mp_s[e] == 2 and (pat == EnemyPool.MP_DART or pat == EnemyPool.MP_PATROL):
		return false
	if pat == EnemyPool.MP_ANCHOR and enemies.mp_s[e] == 0:
		return false
	return true


func _may_infight(e: int) -> bool:
	return tick >= int(_infight_tick.get(enemies.id[e], -1)) and enemies.stun[e] <= 0.0


func _infight(a: int, b: int) -> void:
	for e in [a, b]:
		enemies.hp[e] = maxf(enemies.hp[e] - enemies.max_hp[e] * INFIGHT_SHARE, minf(enemies.hp[e], 1.0))
		enemies.stun[e] = maxf(enemies.stun[e], INFIGHT_STUN)
		_infight_tick[enemies.id[e]] = tick + int(INFIGHT_COOLDOWN * TICKS_PER_SECOND)
	infights_total += 1
	ev_infights.append([(enemies.pos[a] + enemies.pos[b]) * 0.5, enemies.type[a], enemies.type[b], enemies.id[a], enemies.id[b]])


## A summon attack: `count` enemies of type `type` appear around enemy e (never more than `max`
## alive of that type). Positions come from the combat stream.
## v0.11 true when summon `at` already has its `max` alive (every type it can call).
func _summon_full(at: Dictionary) -> bool:
	var t := int(at.get("type", -1))
	var types: Array = at.get("types", [])
	if at.get("band", false) and types.is_empty():
		types = band.get("types", [])
	if types.is_empty() and t < 0:
		return true
	var alive_of := 0
	for o in enemies.count:
		if enemies.alive[o] != 0 and (enemies.type[o] == t if types.is_empty() else types.has(enemies.type[o])):
			alive_of += 1
	return alive_of >= int(at.get("max", 6))


func _summon(e: int, at: Dictionary) -> void:
	if _jammed(e):
		return
	var t := int(at.get("type", -1))
	# v0.3: `types` (a list of type indices) summons one of them per call (combat stream).
	var types: Array = at.get("types", [])
	# v0.9 spawners: `band: true` calls the ordinary colleagues of the floor (the band's types).
	if at.get("band", false) and types.is_empty():
		types = band.get("types", [])
	if not types.is_empty():
		t = int(types[rng.combat.randi_range(0, types.size() - 1)])
	if t < 0 or t >= enemy_defs.size():
		return
	# `max` counts every type the attack can summon (agy's review: per type, C.T.H.U.L.H.U. could
	# keep four times its cap).
	var alive_of := 0
	for o in enemies.count:
		if enemies.alive[o] != 0 and (enemies.type[o] == t if types.is_empty() else types.has(enemies.type[o])):
			alive_of += 1
	for k in int(at.get("count", 1)):
		if alive_of >= int(at.get("max", 6)):
			return
		var a := rng.combat.randf() * TAU
		var p := room.resolve_circle(enemies.pos[e] + Vector2(cos(a), sin(a)) * 40.0, float(enemy_defs[t].get("radius", 12.0)), false)
		var s := _add_enemy(t, p, float(at.get("hp", 1.0)), enemy_defs[t].get("boss", false))
		if s >= 0:
			enemies.summoned[s] = 1
			if enemy_defs[t].get("boss", false):
				enemies.rank[s] = 1
			alive_of += 1
			ev_summoned += 1


## `to_player`: the direction to fire in (any length; v0.11 aimed shots pass their fixed line).
## v0.13 shot forms (Mark, 16 Dec 2026: "The C.T.H.U.L.H.U. boss has no interesting attack
## patterns"; data in an attack, enemies.json):
##   form "fan" (default): `count` shots spread over `spread` degrees around the aim.
##   form "wall": `count` shots side by side across the aim, `spacing` units apart, all flying
##     the same way; `gap` neighbours left out at a random place (the way through).
##   form "close": `count` shots on a circle of `ring` units round the PLAYER, flying inwards;
##     `gap` neighbours left out (the way out). Spots inside a wall or furniture are skipped.
##   form "audience" (arena pass 2): `count` shots from the seats along the bottom wall (above
##     the thrower's arena `lip`), spread over the room's width, each aimed at the player.
##   `reverse`: a spiral turns back half way; `origin` [x, y]: where a fan leaves the body.
##   An attack's `needs` "allies" / "alone": only while someone it summoned stands / nobody does.
##   volleys: the form fires that many times, `volley_gap` s apart, each turned `turn` degrees
##     further (a spiral); a wall or a closing ring is aimed anew each volley. A volley stops when
##     its thrower is freed, held by the tentacle or the room ends.
## Every random draw (the jitter, where the gap falls) is from the combat stream.
const VOLLEY_MAX := 12
var _volleys: Array = []


## Round 4: units a boss's ring of shots starts beyond his body.
const RING_CLEAR := 12.0


func _enemy_fire(e: int, shot: Dictionary, to_player: Vector2, volley := 0, may_jam := true) -> void:
	# v0.16 Paper Jam: the attack may fail (the tell played; a paper puff instead of the shot).
	if volley == 0 and may_jam and _jammed(e):
		return
	_ai_fired[enemies.id[e]] = tick
	if volley == 0 and shot.has("allyStatus"):
		_ally_status(e, shot["allyStatus"])
	# Lore phase 4: a `chime` tells a blind boss where the player really is (B.U.D.D.Y.'s
	# auto-piper); a shot's `zone` {radius, seconds, every, status} is left where it was aimed.
	if volley == 0 and shot.get("chime", false):
		heard_pos = player_pos
		heard_tick = tick
		ev_heard.append([player_pos, "chime"])
	if volley == 0 and shot.get("zone", null) is Dictionary:
		var zc: Dictionary = shot["zone"]
		add_zone(_target_of(e) if _is_blind(enemies.type[e]) else enemies.pos[e] + to_player, float(zc.get("radius", 40.0)), float(zc.get("seconds", 3.0)), float(zc.get("every", 1.0)),
			statuses.index_of(str(zc.get("status", ""))), 1, false, 1, 0)
	var n := int(shot.get("count", 1))
	var spread := deg_to_rad(float(shot.get("spread", 0.0)))
	# v0.14 `jitter` scales the aim's wobble (a bracketed pair keeps its straddle); the draw is the same.
	var jitter := deg_to_rad(rng.combat.randf_range(-4.0, 4.0)) * float(shot.get("jitter", 1.0))
	# v0.16 Deadline Panic on a colleague: a wilder aim (combat stream, only while it is on).
	if enemies.aim_add[e] > 0.0:
		jitter += deg_to_rad(rng.combat.randf_range(-enemies.aim_add[e], enemies.aim_add[e]))
	var st_i := statuses.index_of(str(shot["status"])) if shot.has("status") else -1
	var st_t := float(shot.get("status_time", 0.0))
	# Lore phase 3: `reverse` turns a spiral back half way (volley past half: the turn runs the
	# other way from where it got to).
	var turned := float(volley)
	if shot.get("reverse", false):
		var vmax := clampi(int(shot.get("volleys", 1)), 1, VOLLEY_MAX)
		var half := vmax / 2
		turned = float(volley) if volley <= half else float(2 * half - volley)
	var base := to_player.angle() + jitter + deg_to_rad(float(shot.get("turn", 0.0))) * turned
	var speed := float(shot.get("speed", 90.0)) * shot_speed_mult
	var shape := EnemyShotPool.shape_index(shot.get("shape", "circle"))
	var dmg := float(shot.get("damage", 1.0))
	var form := str(shot.get("form", "fan"))
	if form == "audience":
		# Arena pass 2: the audience asks (Nyarlathotep's Q&A): the shots leave from the seats along
		# the bottom wall, spread over the hall, each aimed at the player; he only points.
		var lip := 44
		var ar = enemy_defs[enemies.type[e]].get("arena", null)
		if ar is Dictionary:
			lip = int(ar.get("lip", lip))
		# The seats are fixed (audience_spots: the game marks them during the windup); a seat right
		# by the player keeps quiet (no shot born inside the player).
		for at in audience_spots(enemies.type[e], n):
			# (the seats are behind the stage lip, which stops feet but not shots)
			if room.obstacle_at(at) >= 0 or at.distance_to(player_pos) < AUDIENCE_CLEAR:
				continue
			var d := (player_pos - at).rotated(jitter * 2.0).normalized()
			eshots.add(at, d * speed, shape, dmg, enemies.type[e], st_i, st_t)
		return
	if form == "wall" or form == "close":
		var gap := clampi(int(shot.get("gap", 2)), 0, maxi(n - 1, 0))
		var spots: Array[Vector2] = []
		var dirs: Array[Vector2] = []
		var open := PackedByteArray()
		for k in n:
			var at: Vector2
			var d: Vector2
			if form == "wall":
				d = Vector2.RIGHT.rotated(base)
				var side := d.orthogonal() * (k - (n - 1) * 0.5) * float(shot.get("spacing", 28.0))
				at = enemies.pos[e] + d * enemies.radius[e] + side
			else:
				var a := base + PI + TAU * k / float(n)
				# Lore phase 4: a blind boss closes its ring round the spot it heard.
				var ctr := _target_of(e)
				at = ctr + Vector2.RIGHT.rotated(a) * float(shot.get("ring", 190.0))
				d = (ctr - at).normalized()
			spots.append(at)
			dirs.append(d)
			open.append(1 if room.is_open(at) else 0)
		# The gap falls where every one of its places is open floor (agy's review of v0.13: a gap
		# on places a wall already took left no way through); a ring's gap may wrap round.
		# Where no gap fits wholly on open floor, the places that cover the most of it win (agy's
		# second review: the old fallback could land the gap on wall and leave none).
		var skip := -1
		if gap > 0:
			var starts: Array[int] = []
			var best := 0
			var last := n - 1 if form == "close" else n - gap
			for st in last + 1:
				var c := 0
				for j in gap:
					c += open[(st + j) % n]
				if c > best:
					best = c
					starts.clear()
				if c == best:
					starts.append(st)
			skip = starts[rng.combat.randi_range(0, starts.size() - 1)]
		for k in n:
			if skip >= 0 and posmod(k - skip, n) < gap:
				continue
			if open[k] == 0:
				continue
			eshots.add(spots[k], dirs[k] * speed, shape, dmg, enemies.type[e], st_i, st_t)
	else:
		# Round 4: a boss's ring starts clear of his body (it was a wreath across the belly).
		var r0: float = enemies.radius[e] + (RING_CLEAR if spread >= deg_to_rad(300.0) and enemy_defs[enemies.type[e]].get("boss", false) else 0.0)
		for k in n:
			var a := base if n == 1 else base + (k / float(n - 1) - 0.5) * spread
			var d := Vector2.RIGHT.rotated(a)
			# Lore phase 3: `origin` [x, y] moves where the shots leave the body (B.U.D.D.Y.'s paper
			# slot, low on the kiosk, not over its screen).
			var o := Vector2(shot["origin"][0], shot["origin"][1]) if shot.get("origin", null) is Array else Vector2.ZERO
			eshots.add(enemies.pos[e] + o + d * r0, d * speed, shape, dmg, enemies.type[e], st_i, st_t)
	var more := clampi(int(shot.get("volleys", 1)), 1, VOLLEY_MAX)
	if volley == 0 and more > 1:
		_volleys.append([enemies.id[e], shot, float(shot.get("volley_gap", 0.3)), 1, more, to_player])


## v0.13 the volleys still to come: [enemy id, attack, s to the next, volley number, of, the first
## volley's aim]. A fan keeps that aim (a spiral turns steadily, a school of fish flies where the
## windup locked it); a wall or a closing ring is aimed anew. Volleys stop while the thrower is
## frozen, charmed or held, and when the player is down.
func _update_volleys() -> void:
	var k := 0
	while k < _volleys.size():
		var v: Array = _volleys[k]
		v[2] = float(v[2]) - DT
		if float(v[2]) > 0.0:
			k += 1
			continue
		var e := -1
		for i in enemies.count:
			if enemies.id[i] == int(v[0]) and enemies.alive[i] != 0:
				e = i
				break
		if e < 0 or enemies.held[e] > 0.0 or player_dead or carded.has(enemies.id[e]) \
				or (statuses.charm_index >= 0 and enemies.has_status(e, statuses.charm_index)):
			_volleys.remove_at(k)
			continue
		var form := str(v[1].get("form", "fan"))
		_enemy_fire(e, v[1], _target_of(e) - enemies.pos[e] if form == "wall" or form == "close" else v[5], int(v[3]))
		v[3] = int(v[3]) + 1
		v[2] = float(v[1].get("volley_gap", 0.3))
		if int(v[3]) >= int(v[4]):
			_volleys.remove_at(k)
		else:
			k += 1


## Lore phase 4: the tiles of this tick (tile_rects), shared by both shot updates.
var p4_tiles: Array[Rect2] = []
func _update_projectiles() -> void:
	p4_tiles = tile_rects()
	var n := proj.count
	var max_sq := ProjectileManager.MAX_SPEED_PX * ProjectileManager.MAX_SPEED_PX
	# v0.11 the shields held up this tick (few: only shield bearers).
	_shields.clear()
	for e in enemies.count:
		if enemies.alive[e] != 0 and shield_up(e):
			_shields.append(e)
	for i in n:
		if proj.dead[i] != 0:
			continue
		var p0: Vector2 = proj.pos[i]
		proj.age[i] += DT
		for m in build.flight:
			m.on_flight(self, i, DT)
		var v: Vector2 = proj.vel[i]
		if v.length_squared() > max_sq:
			v = v.normalized() * ProjectileManager.MAX_SPEED_PX
			proj.vel[i] = v
		var stepv: Vector2 = v * DT
		proj.pos[i] += stepv
		for m in build.motion_mods:
			m.on_motion(self, i, DT)
		proj.travel[i] -= stepv.length()
		# Lore phase 4: a dashboard tile stops the shot.
		if not p4_tiles.is_empty() and _in_tile(proj.pos[i], p4_tiles):
			proj.dead[i] = 1
			continue
		# Walls and obstacles: the first blocked point along the move (sampled when the step is
		# long). Most shots move a few pixels through cells with no wall near: no test needed.
		var normal := Vector2.ZERO
		var pp: Vector2 = proj.pos[i]
		if (pp - p0).length_squared() > 64.0 or room.near_solid(pp):
			normal = _wall_sweep(i, p0)
		# v0.16 a lobbed shot in the air passes over colleagues, desks and shields; an outer wall
		# lands it (sampled every 8 units along the step, desks ignored), and so does its range or
		# its age. It lands out of any desk; only the lob's own landing runs (a boomerang never
		# brings a lob back), then it ends and its onExpire modules (a zone) run where it landed.
		if proj.flags[i] & ProjectileManager.F_AIRBORNE:
			# The sweep above may have stopped it at a desk: in the air it goes on.
			proj.pos[i] = pp
			var span: Vector2 = pp - p0
			var samples := maxi(1, ceili(span.length() / 8.0))
			for sk in range(1, samples + 1):
				var q := p0 + span * (float(sk) / samples)
				if room.near_solid(q) and room.wall_normal(q) != Vector2.ZERO and room.obstacle_at(q) < 0:
					proj.pos[i] = room.push_point_out(q)
					proj.travel[i] = 0.0
					break
			if proj.travel[i] <= 0.0 or proj.age[i] > ProjectileManager.MAX_AGE:
				if room.obstacle_at(proj.pos[i]) >= 0 or not room.is_open(proj.pos[i]):
					proj.pos[i] = room.push_point_out(proj.pos[i])
				for m in build.range_end_mods:
					if m.id == "lob":
						m.on_range_end(self, i)
						break
				proj.flags[i] &= ~ProjectileManager.F_AIRBORNE
				_expire(i)
			if budget_exceeded:
				return
			continue
		# v0.11 a raised shield stops the shot like a wall (bouncing shots bounce off it); it guards
		# whoever stands behind it too. Beams (lasers) and explosions go through.
		# (agy's review of #78: the shield is swept like a wall, the shot stops at the shield's face,
		# outside the bearer's hurtbox, and whoever stands in front of the shield is still hit.)
		if not _shields.is_empty() and proj.length[i] <= 0.0:
			var guard := _shield_block(i, p0)
			if guard >= 0:
				_collide(i, p0)
				if proj.dead[i] != 0:
					continue
				if ev_shield_blocks.size() < HIT_EVENTS:
					ev_shield_blocks.append([proj.pos[i], enemies.type[guard]])
				_hit.reset(HitCtx.WALL, -1, -1, _shield_normal)
				if _hit_modules_this_tick < HIT_MODULE_CAP:
					_hit_modules_this_tick += 1
					for m in build.hit:
						m.on_hit(self, i, _hit)
				else:
					capped_hits += 1
				if not _hit.keep:
					_expire(i)
				continue
		# Enemies along the move, up to the wall if there is one (a swept capsule).
		_collide(i, p0)
		if proj.dead[i] != 0:
			continue
		if normal != Vector2.ZERO:
			if floor_mode:
				_hit_obstacle(room.obstacle_at(proj.pos[i]), proj.damage[i])
			_hit.reset(HitCtx.WALL, -1, -1, normal)
			# v0.5: wall hits count against the same per-tick module budget as enemy hits.
			if _hit_modules_this_tick < HIT_MODULE_CAP:
				_hit_modules_this_tick += 1
				for m in build.hit:
					m.on_hit(self, i, _hit)
			else:
				capped_hits += 1
			if not _hit.keep:
				_expire(i)
				continue
			proj.pos[i] = room.push_point_out(proj.pos[i])
		if proj.travel[i] <= 0.0:
			var kept := false
			for m in build.range_end_mods:
				if m.on_range_end(self, i):
					kept = true
					break
			if not kept:
				_expire(i)
				continue
		if proj.age[i] > ProjectileManager.MAX_AGE:
			_expire(i)
		if budget_exceeded:
			return


## v0.11 the slot of a raised shield that stops projectile i on its way from p0 to its position,
## or -1. The way is sampled every 8 units (like _wall_sweep; SHIELD_PAD is wider, so no shot
## skips the shield); at the first blocked sample the projectile is put there and _shield_normal
## points away from the bearer. A shield is the bearer's hurtbox capsule grown by SHIELD_PAD, on
## the side it faces (the front arc of shield_cos, seen from the capsule's axis or its middle),
## and only stops shots coming at its front.
func _shield_block(i: int, p0: Vector2) -> int:
	var v: Vector2 = proj.vel[i]
	var head: Vector2 = proj.pos[i]
	var r: float = proj.radius[i]
	var d := head - p0
	var samples := maxi(1, ceili(d.length() / 8.0))
	# From p0 itself (agy's second pass: a shot already in the pad stops there, not 8 units in).
	for k in range(samples + 1):
		var q := p0 + d * (float(k) / samples)
		for e in _shields:
			if enemies.alive[e] == 0 or not shield_up(e):
				continue
			var f: Vector2 = enemies.face[e]
			if v.dot(f) >= 0.0:
				continue
			var pe: Vector2 = enemies.pos[e]
			var axis := Vector2(pe.x, clampf(q.y, pe.y - enemies.hurt_up[e], pe.y + enemies.hurt_down[e]))
			var out := q - axis
			var dl := out.length()
			if dl > enemies.hurt_r[e] + SHIELD_PAD + r:
				continue
			# Already moving away from the shield (it just bounced off): let it go.
			if dl > 0.001 and v.dot(out) >= 0.0:
				continue
			var mid := q - (pe + Vector2(0.0, (enemies.hurt_down[e] - enemies.hurt_up[e]) * 0.5))
			var front := (dl > 0.001 and out.dot(f) / dl >= enemies.shield_cos[e]) \
				or (mid.length() > 0.001 and mid.normalized().dot(f) >= enemies.shield_cos[e])
			if not front:
				continue
			proj.pos[i] = q
			_shield_normal = out / dl if dl > 0.001 else f
			return e
	return -1


## The wall normal at the first blocked point between p0 and projectile i's position, moving the
## projectile to that point; Vector2.ZERO when the way is clear. Steps longer than 8 px are
## sampled every 8 px, so a fast shot cannot skip an obstacle.
func _wall_sweep(i: int, p0: Vector2) -> Vector2:
	var p1: Vector2 = proj.pos[i]
	var d := p1 - p0
	var samples := maxi(1, ceili(d.length() / 8.0))
	for k in range(1, samples + 1):
		var q := p0 + d * (float(k) / samples)
		if not room.near_solid(q):
			continue
		var normal := room.wall_normal(q)
		if normal != Vector2.ZERO:
			proj.pos[i] = q
			return normal
	return Vector2.ZERO


func _expire(i: int) -> void:
	proj.kill(i)
	# v0.5: expiry modules (bursts, splits at range end) share the per-tick module budget too: a
	# storm at the projectile cap expired hundreds of shots in one tick, each bursting again.
	if _hit_modules_this_tick >= HIT_MODULE_CAP:
		capped_hits += 1
		return
	_hit_modules_this_tick += 1
	for m in build.expire:
		m.on_expire(self, i)


## Enemies touched by projectile i on its way from p0 to its position: a capsule from p0 (minus
## the beam length behind it, for lasers) to the head. Each enemy is hit once per projectile
## (HIT_MEMORY), not once per tick.
func _collide(i: int, p0: Vector2) -> void:
	if grid_dirty:
		enemies.build_grid()
		grid_dirty = false
	var p: Vector2 = proj.pos[i]
	var r: float = proj.radius[i]
	var tail := p0
	var seg_len: float = proj.length[i]
	if seg_len > 0.0:
		var v: Vector2 = proj.vel[i]
		if v.length_squared() > 0.0001:
			tail = p0 - v.normalized() * seg_len
	var lo := Vector2(minf(p.x, tail.x) - r, minf(p.y, tail.y) - r)
	var hi := Vector2(maxf(p.x, tail.x) + r, maxf(p.y, tail.y) + r)
	enemies.query_box(lo, hi, _query)
	for e in _query:
		if enemies.alive[e] == 0:
			continue
		var eid: int = enemies.id[e]
		if proj.has_hit(i, eid):
			continue
		if not _touches(e, tail, p, r):
			continue
		proj.add_hit(i, eid)
		_hit.reset(HitCtx.ENEMY, e, eid, Vector2.ZERO)
		if ev_hits.size() < HIT_EVENTS:
			# v0.17 [type, position, the shot's direction] (the hit sprite faces back along it).
			var hv: Vector2 = proj.vel[i]
			ev_hits.append([enemies.type[e], enemies.pos[e], hv.normalized() if hv.length_squared() > 0.0001 else proj.dir0[i], eid])
		_hit.killed = damage_enemy(e, proj.damage[i], proj.depth[i])
		if not _hit.killed:
			_shot_knock(e, proj.vel[i], proj.damage[i])
		proj.merge_exclude = i
		if _hit_modules_this_tick < HIT_MODULE_CAP:
			_hit_modules_this_tick += 1
			for m in build.hit:
				m.on_hit(self, i, _hit)
		else:
			capped_hits += 1
		proj.merge_exclude = -1
		if not _hit.keep and proj.pierce[i] > 0:
			proj.pierce[i] -= 1
			_hit.keep = true
		if not _hit.keep:
			proj.kill(i)
			return


static func _seg_near(a: Vector2, b: Vector2, c: Vector2, d: Vector2, r: float) -> bool:
	var hp := Geometry2D.get_closest_points_between_segments(a, b, c, d)
	return hp[0].distance_squared_to(hp[1]) <= r * r


## Lore round 3: for a wide hurtbox (a body far larger than its feet), the point of it nearest to
## p (its rounded box's core) and the reach that core adds; other enemies: their position and
## body radius, as every hit test used before (so nothing changes for them).
func _body_point(e: int, p: Vector2) -> Vector2:
	if enemies.hurt_w[e] <= 0.0:
		return enemies.pos[e]
	var c: Vector2 = enemies.pos[e]
	return Vector2(clampf(p.x, c.x - enemies.hurt_w[e], c.x + enemies.hurt_w[e]), clampf(p.y, c.y - enemies.hurt_up[e], c.y))


func _body_reach(e: int) -> float:
	return enemies.hurt_r[e] if enemies.hurt_w[e] > 0.0 else enemies.radius[e]


## True when the segment a-b grown by r touches enemy e's hurtbox (a vertical capsule, or the
## body circle when the type has no hurtbox).
func _touches(e: int, a: Vector2, b: Vector2, r: float) -> bool:
	if enemies.mv_state[e] == EnemyPool.MV_BURROW:
		return false
	var c: Vector2 = enemies.pos[e]
	var rr: float = r + enemies.hurt_r[e]
	var up: float = enemies.hurt_up[e]
	var down: float = enemies.hurt_down[e]
	# Lore round 3: a wide hurtbox, the box (c.x +- wd, c.y - up .. c.y) grown by its radius.
	var wd: float = enemies.hurt_w[e]
	if wd > 0.0:
		if maxf(a.x, b.x) < c.x - wd - rr or minf(a.x, b.x) > c.x + wd + rr or maxf(a.y, b.y) < c.y - up - rr or minf(a.y, b.y) > c.y + rr:
			return false
		var box := Rect2(c.x - wd, c.y - up, wd * 2.0, up)
		if box.has_point(a) or box.has_point(b):
			return true
		var tl := box.position
		var br := box.end
		var tr := Vector2(br.x, tl.y)
		var bl := Vector2(tl.x, br.y)
		return _seg_near(a, b, tl, tr, rr) or _seg_near(a, b, bl, br, rr) or _seg_near(a, b, tl, bl, rr) or _seg_near(a, b, tr, br, rr)
	# Cheap box reject before the segment test.
	if maxf(a.x, b.x) < c.x - rr or minf(a.x, b.x) > c.x + rr or maxf(a.y, b.y) < c.y - up - rr or minf(a.y, b.y) > c.y + down + rr:
		return false
	if up == 0.0 and down == 0.0:
		return Geometry2D.get_closest_point_to_segment(c, a, b).distance_squared_to(c) <= rr * rr
	var pts := Geometry2D.get_closest_points_between_segments(a, b, c + Vector2(0, -up), c + Vector2(0, down))
	return pts[0].distance_squared_to(pts[1]) <= rr * rr


## The explosions merged past the cap go off now, once per cell (v0.3).
func _flush_blasts() -> void:
	while not _pending_blasts.is_empty():
		var blasts: Array = _pending_blasts.values()
		_pending_blasts.clear()
		for b in blasts:
			_count_event()
			if ev_explosions.size() < 64:
				ev_explosions.append([b[0], b[1]])
			var center: Vector2 = b[0]
			for e in enemies.count:
				if enemies.alive[e] == 0:
					continue
				var c: Vector2 = enemies.pos[e]
				var q := Vector2(clampf(center.x, c.x - enemies.hurt_w[e], c.x + enemies.hurt_w[e]), clampf(center.y, c.y - enemies.hurt_up[e], c.y + enemies.hurt_down[e]))
				var r: float = b[1] + enemies.hurt_r[e]
				if q.distance_squared_to(center) <= r * r:
					damage_enemy(e, b[2], b[3])


func _process_kills() -> void:
	var k := 0
	while k < _kills.size():
		var kill := _kills[k]
		k += 1
		defeated_total += 1
		ev_defeated.append([kill.pos, kill.type, kill.rank, kill.statuses, kill.melee])
		# v0.13 the hunt: a colleague freed within the window of the last one adds to the streak.
		if not hunt_cfg.is_empty() and not kill.summoned:
			hunt_stacks = hunt_stacks + 1 if tick - hunt_last <= int(float(hunt_cfg.get("window", 3.0)) * TICKS_PER_SECOND) else 1
			hunt_last = tick
		if not level_cfg.is_empty() and not kill.summoned:
			xp += int(enemy_defs[kill.type].get("xp", 1))
		if _streak_window > 0:
			_streak.append(tick)
		# v0.14 the Super Senior meter fills with every colleague freed (not while transformed).
		if senior_enabled() and not kill.summoned and senior_tier == 0:
			var pts := float(senior_cfg.get("boss_points", 5.0)) if kill.rank == 2 else 1.0
			senior_meter = minf(senior_meter + pts * float(_senior_item.get("fill", 1.0)), senior_need())
		if not kill.summoned and active_item != null and active_item.active.has("kills"):
			_charge_active(0, 1)
		if quest_left > 0 and not kill.summoned:
			quest_left -= 1
		# v0.5 quirk: on some floors a freed colleague may leave an uptime behind.
		if floor_mode and not kill.summoned and quirk("heal_drop") < 1.0 and rng.combat.randf() < quirk("heal_drop"):
			_add_pickup("heal", kill.pos)
		if kill.rank == 2 and band.get("final", false) and not _boss_left():
			# Lore phase 4: the boss's arena guards go with it (the pipers fall silent), and a boss
			# with `finale` leaves its power switch; the ending waits for it.
			var kar = enemy_defs[kill.type].get("arena", null)
			# Lore round 3: freed, his bulk no longer stands in the way (the pedestals, the switch)
			for bk in room.body_obstacles:
				if bk < room.obstacles.size() and room.obstacles[bk] != RoomLayout.GONE:
					room.remove_obstacle(bk)
			room.body_obstacles.clear()
			room._flow_cache.clear()
			if kar is Dictionary and kar.get("guards", null) is Dictionary:
				for o in enemies.count:
					if enemies.alive[o] != 0 and enemies.summoned[o] != 0:
						enemies.hp[o] = 0.0
						flat_damage(o, 0.001)
			var fin = enemy_defs[kill.type].get("finale", null)
			# (in overtime the hall comes back, its finale and ending do not)
			if fin is Dictionary and floor_index < (floor_cfg.get("floors", []) as Array).size():
				finale_on = true
				finale_pos = room.resolve_circle(kill.pos + Vector2(0, 70), PLAYER_BODY, false)
				finale_left = float(fin.get("hold", 3.0))
				var pushers = fin.get("pushers", null)
				if pushers is Dictionary:
					var pt := -1
					for t2 in enemy_defs.size():
						if str(enemy_defs[t2].get("id", "")) == str(pushers.get("type", "")):
							pt = t2
					for j in int(pushers.get("count", 0)) if pt >= 0 else 0:
						var o := _add_enemy(pt, finale_pos + Vector2(-60 + 120 * j, -40), 1.0, false)
						if o >= 0:
							enemies.summoned[o] = 1
			else:
				ev_final = true
		for m in build.kill:
			m.on_kill(self, kill)
		if budget_exceeded:
			break
	_kills.clear()


func _update_enemy_shots() -> void:
	var parrying := _parry_left > 0.0 and not player_dead
	if _parry_left > 0.0:
		_parry_left -= DT
	var pdmg := float(cur_swing().get("parry_damage", 1.0)) if parrying else 1.0
	for i in eshots.count:
		if eshots.dead[i] != 0:
			continue
		eshots.age[i] += DT
		var p: Vector2 = eshots.pos[i] + eshots.vel[i] * DT
		eshots.pos[i] = p
		if eshots.age[i] > EnemyShotPool.MAX_AGE or room.wall_normal(p) != Vector2.ZERO:
			eshots.dead[i] = 1
			continue
		# Lore phase 4: a dashboard tile stops its shots too; a blind boss's shot hits what it
		# meets of its own court (`hit_by_boss`: the pipers), so it can be baited into silencing them.
		if not p4_tiles.is_empty() and _in_tile(p, p4_tiles):
			eshots.dead[i] = 1
			continue
		if eshots.src[i] >= 0 and _is_blind(eshots.src[i]):
			var hit := false
			for o in enemies.count:
				var hb := float(enemy_defs[enemies.type[o]].get("hit_by_boss", 0.0)) if enemies.alive[o] != 0 else 0.0
				if hb > 0.0 and p.distance_to(enemies.pos[o]) <= enemies.radius[o] + EnemyShotPool.RADIUS[eshots.shape[i]]:
					flat_damage(o, eshots.dmg[i] * hb)
					hit = true
					break
			if hit:
				eshots.dead[i] = 1
				continue
		if parrying and _in_arc(p, _parry_reach, _parry_dir, _parry_half):
			_reflect(i, pdmg, _parry_dir)
			continue
		var rr: float = EnemyShotPool.RADIUS[eshots.shape[i]] + PLAYER_RADIUS
		if p.distance_squared_to(player_pos) <= rr * rr:
			eshots.dead[i] = 1
			if _hurt_player(eshots.dmg[i] * damage_mult, eshots.src[i]) and eshots.status[i] >= 0:
				apply_player_status(eshots.status[i], eshots.status_time[i])


func _update_room() -> void:
	if doors_open or enemies.alive_count() > 0:
		return
	# Lore phase 4: the hall stays shut until Rack 0 is switched off.
	if finale_on:
		return
	if wave < room.waves.size() - 1:
		wave_timer += DT
		if wave_timer >= NEXT_WAVE_DELAY:
			wave += 1
			wave_timer = 0.0
			_spawn_wave(wave)
		return
	doors_open = true
	room_cleared_tick = tick
	eshots.clear()
	_volleys.clear()
	_fire_triggers("room_clear")
	if floor_mode:
		var r := floor.room(room_id)
		if not r.cleared and not economy().is_empty():
			var eco := economy()
			var pay := room_bonus()
			if r.kind == "boss":
				pay += int(eco.get("boss", 0) * quirk("budget"))
			elif r.elite >= 0:
				pay += int(eco.get("champion", 0) * quirk("budget"))
			earn(int(pay * float(room_event.get("budget", 1.0))), player_pos, "room")
		r.cleared = true
		_reward()
		_settle_quest()
	_charge_active(1, 0)


func room_clear() -> bool:
	return doors_open


## Empty string when the state is sane, else what is wrong (the fuzzer's NaN/escape checks).
func check_invariants() -> String:
	if not stats.all_finite():
		return "a stat is NaN or infinite: %s" % str(stats.values)
	if nonfinite_damage > 0:
		return "%d damage values were NaN or infinite" % nonfinite_damage
	if not (is_finite(player_pos.x) and is_finite(player_pos.y)):
		return "player position is not finite"
	if not (is_finite(player_vel.x) and is_finite(player_vel.y)):
		return "player velocity is not finite"
	if proj.count > ProjectileManager.MAX_ACTIVE:
		return "%d projectiles, above the cap" % proj.count
	var bounds := Rect2(room.screen).grow(64.0)
	for i in proj.count:
		var p: Vector2 = proj.pos[i]
		if not (is_finite(p.x) and is_finite(p.y)):
			return "projectile %d position is not finite" % i
		if not bounds.has_point(p):
			return "projectile %d escaped the room at %s" % [i, p]
		if not is_finite(proj.damage[i]) or proj.damage[i] < 0.0:
			return "projectile %d damage is %f" % [i, proj.damage[i]]
		if not (is_finite(proj.vel[i].x) and is_finite(proj.vel[i].y)):
			return "projectile %d velocity is not finite" % i
	for e in enemies.count:
		if is_nan(enemies.hp[e]):
			return "enemy %d hp is NaN" % e
		if not (is_finite(enemies.pos[e].x) and is_finite(enemies.pos[e].y)):
			return "enemy %d position is not finite" % e
		# An enemy inside a wall or a desk cannot be reached by any projectile: a softlock in the
		# making (the 10k fuzz of 4 Dec 2026 found enemies pinned in the wall behind a desk).
		if enemies.alive[e] != 0 and not room.is_open(enemies.pos[e]):
			return "enemy %d is inside a wall or an obstacle at %s" % [e, enemies.pos[e]]
	return ""


## SHA-256 over the whole simulation state, for the seed-regression and determinism tests.
func digest() -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	room.digest(ctx)
	proj.digest(ctx)
	enemies.digest(ctx)
	var buf := StreamPeerBuffer.new()
	buf.put_32(tick)
	buf.put_float(player_pos.x)
	buf.put_float(player_pos.y)
	buf.put_float(player_hp)
	buf.put_32(defeated_total)
	buf.put_32(eshots.count)
	ctx.update(buf.data_array)
	return ctx.finish().hex_encode()


## Lore phase 2: the computers with a `pulse` (the R&D floor's test rigs). Each keeps its own
## beat from the moment the room was entered (offset by its index, so two rigs never fire
## together); it charges for `charge` s (pulse_charging: the game shows it), then lets off a ring
## of `count` shots. Only while the room still has colleagues to fight; no RNG.
func _update_pulses() -> void:
	pulse_charging.clear()
	if lab_kinds.is_empty() or room.screen_kind.is_empty() or doors_open:
		return
	for k in room.breakable.size():
		if room.breakable[k] == 0:
			continue
		var kind := int(room.screen_kind.get(k, -1))
		if kind < 0 or kind >= lab_kinds.size() or (lab_kinds[kind] as Array).size() < 5 or not lab_kinds[kind][4] is Dictionary:
			continue
		var pulse: Dictionary = lab_kinds[kind][4]
		var period := maxi(int(round(float(pulse.get("every", 4.0)) / DT)), 30)
		var charge := mini(int(round(float(pulse.get("charge", 1.0)) / DT)), period - 1)
		var elapsed := tick - _room_tick0
		var t := (elapsed + k * 37) % period
		# A grace after entering, and never a ring whose charge (the tell) began inside it.
		var grace := period / 2
		if t >= period - charge:
			if elapsed - (t - (period - charge)) >= grace:
				pulse_charging[k] = true
		elif t == 0 and elapsed - charge >= grace:
			var box := Rect2(room.obstacles[k])
			var c := box.get_center()
			var n := maxi(int(pulse.get("count", 10)), 1)
			var speed := float(pulse.get("speed", 85.0)) * shot_speed_mult
			var shape := maxi(EnemyShotPool.SHAPES.find(str(pulse.get("shape", "circle"))), 0)
			var half := box.size / 2.0
			for i in n:
				var d := Vector2.RIGHT.rotated(TAU * i / n + float(k) * 0.3)
				# From the box's edge along d (inside the rig a shot would die on its own obstacle).
				var reach := minf(half.x / maxf(absf(d.x), 0.001), half.y / maxf(absf(d.y), 0.001))
				eshots.add(c + d * (reach + EnemyShotPool.RADIUS[shape] + 2.0), d * speed, shape, 1.0, -1)


## Lore phase 2: a floor vent's state now: 0 quiet, 1 rattling (the tell), 2 gusting.
func vent_state(v: Array) -> int:
	var every := maxf(float(vents_cfg.get("every", 5.0)), 1.0)
	var gust := float(vents_cfg.get("gust", 2.0))
	var rattle := float(vents_cfg.get("rattle", 0.8))
	var t := fmod(float(tick - _room_tick0) * DT + float(v[2]) * every, every)
	if t >= every - gust:
		return 2
	if t >= every - gust - rattle:
		return 1
	return 0


## The strip a vent blows along: from the vent `reach` units in its direction, `width` wide.
func vent_zone(v: Array) -> Rect2:
	var reach := float(vents_cfg.get("reach", 200.0))
	var width := float(vents_cfg.get("width", 56.0))
	var at: Vector2 = v[0]
	match int(v[1]):
		0:
			return Rect2(at.x - width / 2.0, at.y - reach, width, reach)
		1:
			return Rect2(at.x, at.y - width / 2.0, reach, width)
		2:
			return Rect2(at.x - width / 2.0, at.y, width, reach)
	return Rect2(at.x - reach, at.y - width / 2.0, reach, width)


const VENT_DIRS: Array[Vector2] = [Vector2.UP, Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT]


## Lore phase 2: the gust pushes the player and the colleagues in its strip along it (walls and
## furniture stop them), and slows nothing else.
func _update_vents() -> void:
	# Not once the room is clear: a gust must never carry the player out through an open door.
	if room.vents.is_empty() or vents_cfg.is_empty() or doors_open:
		return
	var push := float(vents_cfg.get("push", 150.0)) * DT
	for v in room.vents:
		if vent_state(v) != 2:
			continue
		var z := vent_zone(v)
		var d: Vector2 = VENT_DIRS[int(v[1]) % 4]
		if z.has_point(player_pos):
			player_pos = room.resolve_circle(player_pos + d * push, PLAYER_BODY, doors_open)
		for e in enemies.count:
			if enemies.alive[e] != 0 and z.has_point(enemies.pos[e]):
				enemies.pos[e] = room.resolve_circle(enemies.pos[e] + d * push, enemies.radius[e], false)


## Lore phase 2: tethered colleagues (a type's `tether`). Each untied one ties to the nearest
## untied one of its own type within `snap`; a tie that is stretched past `snap` tears for good;
## the line between two tied ones hurts the player who crosses it (as contact, with the usual
## invulnerability after a hit). No RNG: pairs form in pool order.
func _update_tethers() -> void:
	tether_pairs.clear()
	var by_id := {}
	for e in enemies.count:
		if enemies.alive[e] != 0 and enemy_defs[enemies.type[e]].has("tether"):
			by_id[enemies.id[e]] = e
	if by_id.is_empty():
		return
	for id in _tether_of.keys():
		if not _tether_of.has(id):
			continue
		if not by_id.has(id) or not by_id.has(_tether_of[id]):
			var other = _tether_of[id]
			_tether_of.erase(id)
			if _tether_of.get(other, -1) == id:
				_tether_of.erase(other)
	for id in by_id:
		if _tether_of.has(id) or _tether_torn.has(id):
			continue
		var e: int = by_id[id]
		var tc: Dictionary = enemy_defs[enemies.type[e]]["tether"]
		var best := -1
		var best_d := float(tc.get("snap", 300.0))
		for id2 in by_id:
			var e2: int = by_id[id2]
			if id2 == id or _tether_of.has(id2) or _tether_torn.has(id2) or enemies.type[e2] != enemies.type[e]:
				continue
			var d: float = enemies.pos[e].distance_to(enemies.pos[e2])
			if d < best_d:
				best_d = d
				best = id2
		if best >= 0:
			_tether_of[id] = best
			_tether_of[best] = id
			_tether_since[id] = tick
			_tether_since[best] = tick
	var done := {}
	for id in _tether_of.keys():
		if not _tether_of.has(id):
			continue
		var id2 = _tether_of[id]
		if done.has(id) or done.has(id2):
			continue
		done[id] = true
		done[id2] = true
		var a: int = by_id[id]
		var b: int = by_id[id2]
		var tc: Dictionary = enemy_defs[enemies.type[a]]["tether"]
		var pa: Vector2 = enemies.pos[a]
		var pb: Vector2 = enemies.pos[b]
		if pa.distance_to(pb) > float(tc.get("snap", 300.0)):
			_tether_of.erase(id)
			_tether_of.erase(id2)
			_tether_torn[id] = true
			_tether_torn[id2] = true
			continue
		tether_pairs.append([id, id2])
		# A second's grace after the tie formed (also for a later wave): it shows before it hurts.
		if tick - int(_tether_since.get(id, tick)) < 60:
			continue
		var near := Geometry2D.get_closest_point_to_segment(player_pos, pa, pb)
		var w := float(tc.get("width", 7.0)) / 2.0 + PLAYER_RADIUS
		if near.distance_to(player_pos) <= w and near.distance_to(pa) > enemies.radius[a] and near.distance_to(pb) > enemies.radius[b]:
			_hurt_player(float(tc.get("damage", 1.0)) * damage_mult, enemies.type[a])


## Lore phase 3: where a crawl (`burrow`) goes. `to: player`: under the player. Otherwise one of
## three spots across the top third (the stage of the boss room), the farthest from where it sank
## (then from the player); no RNG.
func _burrow_target(e: int, at: Dictionary) -> Vector2:
	var inner := Rect2(room.inner).grow(-enemies.radius[e] - 24.0)
	if str(at.get("to", "away")) == "player":
		return player_pos.clamp(inner.position, inner.end)
	# Three spots across the stage; the one farthest from where it sank (then from the player).
	var y := inner.position.y + inner.size.y * 0.28
	var best := Vector2(inner.get_center().x, y)
	var best_score := -1.0
	for f in [0.18, 0.5, 0.82]:
		var q := Vector2(inner.position.x + inner.size.x * f, y)
		var score := q.distance_to(enemies.pos[e]) * 2.0 + q.distance_to(player_pos)
		if score > best_score:
			best_score = score
			best = q
	return best


## Lore phase 3: the items with `rotate` (The Thousandth Mask) count with this floor's stat block:
## one of them, picked from the run's seed and the floor index (a hash: no RNG stream is drawn,
## so nothing else in the run moves).
func rotate_pick(it: ItemDef) -> int:
	if it.rotate.is_empty():
		return -1
	return absi(RngStreams.stream_seed(rng.code, "rotate:%s:%d" % [it.id, floor_index]) % it.rotate.size())


func _rotated(items: Array[ItemDef]) -> Array[ItemDef]:
	var out: Array[ItemDef] = []
	for it in items:
		if it.rotate.is_empty():
			out.append(it)
			continue
		var c: ItemDef = it.duplicate()
		c.stats = it.rotate[rotate_pick(it)]
		out.append(c)
	return out


## Lore phase 3: the floor boss's own hall (an enemy's `arena` {clear, pillars: [[x, y, w, h]],
## lip}): the boss room's furniture taken out (`clear`; the lore terminal stays), solid pillars that
## block shots (cover), and a stage lip along the bottom wall that blocks walking, not shots (the
## audience sits behind it), with a gap at a bottom door. Data only, no RNG.
func _apply_arena() -> void:
	if floor == null or floor.boss_type < 0 or floor.boss_type >= enemy_defs.size():
		return
	var arena = enemy_defs[floor.boss_type].get("arena", null)
	if not arena is Dictionary:
		return
	for r in floor.rooms:
		if r.kind != "boss" or r.layout == null:
			continue
		var l: RoomLayout = r.layout
		# Lore round 3 (Mark: "Misschien de kamer groter"): a hall larger than the screen; the game's
		# camera follows the player through it.
		var asz = arena.get("size", null)
		if asz is Array and asz.size() == 2:
			l.resize(Vector2i(int(asz[0]), int(asz[1])))
		if arena.get("clear", false):
			for k in l.obstacles.size():
				if k != l.terminal and l.obstacles[k] != RoomLayout.GONE and not l._is_wall(k):
					l.remove_obstacle(k)
		for pr in arena.get("pillars", []):
			l.add_fixture(Rect2i(int(pr[0]), int(pr[1]), int(pr[2]), int(pr[3])), true)
		# Lore round 3: `body`, the boss's own bulk: blocks walking, never shots (they hit it); gone
		# once the boss is freed (_free_body). `start`: the hall's start spot, clear of it.
		for pr in arena.get("body", []):
			l.body_obstacles.append(l.obstacles.size())
			l.add_fixture(Rect2i(int(pr[0]), int(pr[1]), int(pr[2]), int(pr[3])), false)
		var st = arena.get("start", null)
		if st is Array and st.size() == 2:
			l.player_start = Vector2i(int(st[0]), int(st[1]))
		var lip := int(arena.get("lip", 0))
		if lip > 0:
			var inner := l.inner
			var y := inner.end.y - lip
			if l.door_mask & 4:
				var gap := RoomLayout.DOOR_WIDTH / 2 + 40
				var cx := l.screen.size.x / 2
				l.add_fixture(Rect2i(inner.position.x, y, cx - gap - inner.position.x, lip), false)
				l.add_fixture(Rect2i(cx + gap, y, inner.end.x - cx - gap, lip), false)
			else:
				l.add_fixture(Rect2i(inner.position.x, y, inner.size.x, lip), false)
