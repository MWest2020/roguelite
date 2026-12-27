extends TestCase
## Quarter 3, floor 15: R&D (docs/plans/lore-q3.md §3-4; Mark, 26 Dec 2026: "Een office wordt
## overgenomen omdat de R&D department een portal heeft opengezet. Die floor ook nog nodig."). The
## first test is the promise that came with it: floors 1-14 and their seeds stay exactly as they
## were. tests/golden/floors_q12.json was written from v017 before floor 15 existed (37664e0):
## for six seeds, every floor of the climb made in order, with its rooms, offers, notes, layouts
## and waves. `-- --update-golden --only=test_rnd_floor` rewrites it, which this change must never need.

const GOLDEN := "res://tests/golden/floors_q12.json"
const SEEDS := 6
const Util := preload("res://tests/lib/floor_test_util.gd")
const FLOORS := 14


## One floor as text: the floor digest plus every room's layout (template, obstacles, screens and
## their kinds) and its waves.
static func floor_text(s: CoreSim) -> String:
	var t := s.floor.digest_text()
	for r in s.floor.rooms:
		var l: RoomLayout = r.layout
		t += " |%d t%d%s o%d b%s k%s w%s" % [r.id, l.template, "m" if l.mirrored else "", l.obstacles.size(),
			str(Array(l.breakable)), str(l.screen_kind), str(l.waves)]
	return t


static func climb(code: String, floors: int) -> Array:
	var s := Util.sim(code)
	var out := [floor_text(s)]
	for i in range(1, floors):
		s.start_floor(i)
		out.append(floor_text(s))
	return out


func test_floors_1_to_14_unchanged() -> void:
	var got := {}
	for k in SEEDS:
		var code := RngStreams.code_from_entropy(20261227 + k)
		got[code] = climb(code, FLOORS)
	if has_flag("update-golden"):
		var f := FileAccess.open(GOLDEN, FileAccess.WRITE)
		f.store_string(JSON.stringify(got, "  ", true) + "\n")
		f.close()
		print("     wrote %s" % GOLDEN)
		return
	var want = JSON.parse_string(FileAccess.get_file_as_string(GOLDEN))
	if not check(want is Dictionary, "%s is missing" % GOLDEN):
		return
	for code in got:
		for i in FLOORS:
			eq(got[code][i], want[code][i], "seed %s floor %d is the same floor as before quarter 3" % [code, i + 1])
