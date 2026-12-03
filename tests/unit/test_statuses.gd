extends TestCase
## Status effects and reactions are data (spec §5.2, AGENTS.md rule 4).


func test_tables_valid() -> void:
	var s = JSON.parse_string(FileAccess.get_file_as_string(StatusTable.STATUS_PATH))
	var r = JSON.parse_string(FileAccess.get_file_as_string(StatusTable.REACTION_PATH))
	check(s is Dictionary and r is Dictionary, "both files parse")
	var errors := StatusTable.validate_rows(s["statuses"], r["reactions"])
	for e in errors:
		fail(e)


func test_core_ids_present() -> void:
	var t := StatusTable.load_default()
	for id in StatusTable.CORE_IDS:
		check(t.index_of(id) >= 0, "core status %s" % id)
	check(t.charm_index >= 0 and t.flee_index >= 0, "charm and fear behaviours mapped")


func test_reaction_lookup_both_orders() -> void:
	var t := StatusTable.load_default()
	var wet := t.index_of("wet")
	var shock := t.index_of("shock")
	check(t.reaction(wet, shock) != null, "wet then shock")
	check(t.reaction(shock, wet) != null, "shock then wet")
	check(t.reaction(t.index_of("slow"), t.index_of("fear")) == null, "no reaction for slow + fear")


func test_validator_catches_bad_rows() -> void:
	var errors := StatusTable.validate_rows([{"id": "slow"}], [{"a": "slow", "b": "nope", "effect": "boom"}])
	check(errors.size() >= 3, "missing core ids, unknown status, unknown effect: %s" % [errors])
