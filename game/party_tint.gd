class_name PartyTint
extends RefCounted
## Lore phase 4 (docs/plans/lore-q3.md §18-19): an enemy type's colour on a band. An `untinted`
## type keeps its own colours (Rack 0's beige); a band's `type_tints` {id: colour} colour its
## parties (the Hold Queue's three), the band's own wash drained a little towards it so the room
## stays one place; any other type takes the band's wash. View only.

## Round 5: the full party colour (0.85 let the band's lavender wash mute the amber).
const PARTY_WEIGHT := 1.0


static func of(def: Dictionary, band: Dictionary, wash: Color) -> Color:
	if def.get("untinted", false):
		return Color.WHITE
	var tints = band.get("type_tints", null)
	if tints is Dictionary and tints.has(str(def.get("id", ""))):
		var c := wash.lerp(Color(str(tints[str(def.get("id", ""))])), PARTY_WEIGHT)
		# Art pass (lore-q3 section 25): a band's `type_gain` {id: factor} lifts a party's tint above
		# 1 (a tint only darkens: the amber party's dark sprites came out olive brown, not amber).
		var gains = band.get("type_gain", null)
		if gains is Dictionary and gains.has(str(def.get("id", ""))):
			var g := float(gains[str(def.get("id", ""))])
			c = Color(c.r * g, c.g * g, c.b * g, c.a)
		return c
	return wash
