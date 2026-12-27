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
		return wash.lerp(Color(str(tints[str(def.get("id", ""))])), PARTY_WEIGHT)
	return wash
