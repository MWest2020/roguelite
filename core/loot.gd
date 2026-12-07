class_name LootTable
extends RefCounted
## Draws items from a pool with the loot stream (spec §6.2): higher quality is rarer, an item the
## player already holds does not come again in the same run.

## The default weights; the run reads Tuning.quality_weight (the balance file can change them).
const QUALITY_WEIGHT := [10.0, 8.0, 5.0, 3.0, 1.5]


## The next item from `pool_name` (empty: any pool), or null when nothing is left.
static func draw(rng: RandomNumberGenerator, items: Array[ItemDef], pool_name: String, held: Array) -> ItemDef:
	var candidates: Array[ItemDef] = []
	var total := 0.0
	for item in items:
		# A quality the balance file weighs 0 is never drawn.
		if (pool_name.is_empty() or pool_name in item.pools) and item.id not in held \
				and Tuning.quality_weight[clampi(item.quality, 0, 4)] > 0.0:
			candidates.append(item)
			total += Tuning.quality_weight[clampi(item.quality, 0, 4)]
	if candidates.is_empty():
		return null
	var roll := rng.randf() * total
	for item in candidates:
		roll -= Tuning.quality_weight[clampi(item.quality, 0, 4)]
		if roll <= 0.0:
			return item
	return candidates[candidates.size() - 1]
