class_name PlaytestKit
extends RefCounted
## The preview playtest kit (Mark, 28 Dec 2026, on preview-lore4: "Idd floor 16, maar we zijn zo
## zwak dat we geen enkele enemy aankunnen. Kun je floor 16 seeden met overpowered stats en
## items?"). A preview that starts on a later floor (StartParams, ?floor=N or preview.cfg) skips
## the floors where a run collects its items and levels, so the player arrives with the start
## kit of floor 1. With the kit `op` the hero arrives as a strong late run, plus a margin.
##
## PREVIEW ONLY. It is chosen by a line `kit=op` in the preview branch's res://preview.cfg or by
## `?kit=op` on the address, and both count only in a build that carries preview.cfg
## (StartParams.kit): the release branches have no such file (tests/unit/test_seeds.gd fails the
## build when one is committed outside preview/<topic>, the export refuses it on a tag or main,
## deploy-web.sh refuses a preview build for the main site), so a release never opens the kit.
## A kit run writes no progress either (StartParams.keeps_progress).
##
## The numbers come from tools/kit_probe.gd (docs/how-to/polish-previews.md, "Playtest kit").

const OP := "op"
const KITS := [OP]

## Per kit, the items the hero carries: good items of floors 1-15, weapons and passives
## that the bot most often carried into floor 16 in a full run (kit_probe --measure).
const ITEMS := {
	OP: [
		# The weapon: more shots, shots that home in and pass through, a blast where they land.
		"b_cc_iedereen", "b_tentakel_muis", "b_vijfkilotoetsenbord", "b_escalatie",
		# Stats a long run collects: damage, fire rate, shot speed, uptime, a backup, speed, range.
		"b_borrow_checker", "b_gel_polssteun", "b_opgevoerde_nietmachine", "b_verse_oorkussens",
		"b_paraplu", "b_rollerblades", "b_jagershoed",
		# Two helpers that shoot along.
		"b_snort", "b_debug_eend",
		# Three mutations: together the Onboarding transformation (damage and uptime on top).
		"b_kieuwen", "b_vliesvleugels", "b_derde_oog",
	],
}

## Per kit, the stats on top: what floors 1-15 add (levels and perks the kit does not replay) plus
## a margin, as one hidden item. Same shape as an item's `stats`.
const BOOST := {
	OP: {
		"health": {"flat": 18.0},
		"damage": {"mult": 1.9},
		"fireRate": {"mult": 1.4},
		"range": {"flat": 120.0},
	},
}


## The kit's items (no boost). Unknown ids are skipped (the theme may rename an item), so the kit
## never breaks a run.
static func items(pack: ThemePack, kit: String) -> Array[ItemDef]:
	var out: Array[ItemDef] = []
	if not kit in KITS:
		return out
	for id in ITEMS[kit]:
		var it := pack.item(str(id))
		if it != null:
			out.append(it)
	return out


## The kit's stat boost, as a perk (what the levels of floors 1-15 would have given): never shown
## as an item, never offered, never counted as a weapon.
static func boost(kit: String) -> ItemDef:
	return ItemDef.from_dict({"id": "perk_playtest_kit_" + kit, "stats": BOOST.get(kit, {})})


## After the jump to the start floor: the hero picks up the kit's items (as if found on the way,
## so weapons, familiars and transformations work as in a run), takes the boost as a perk and
## starts with a full uptime bar (the boost raised the maximum).
static func apply(sim: CoreSim, pack: ThemePack, kit: String) -> void:
	if not kit in KITS or sim == null:
		return
	for it in items(pack, kit):
		sim.give_item(it)
	sim.perks.append(boost(kit))
	sim.set_items(sim._with_perks(sim.held))
	sim.player_hp = sim.stats.get_stat("health")
