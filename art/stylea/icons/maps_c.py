"""Style A item icon maps, part c (art/stylea/icons/build.py says how a map is read)."""


def _pair(wing: str, gap: int, joined: range) -> str:
    """Two wings from one: the left wing's rows, mirrored for the right, `gap` columns apart;
    in the rows of `joined` the gap is skin too."""
    rows = wing.strip("\n").split("\n")
    w = max(len(r) for r in rows)
    out = []
    for y, r in enumerate(rows):
        r = r.ljust(w, ".")
        out.append(r + (r[-1] if y in joined else ".") * gap + r[::-1])
    return "\n".join(out)


def _diag(n: int, prof) -> str:
    """A bar from the bottom left to the top right: step i (0 at the bottom left) puts the
    letters prof(i) in row n-1-i from column i on. The long thin things (a ruler, a pointer)."""
    rows = []
    for i in range(n):
        rows.append("." * i + prof(i))
    return "\n".join(reversed(rows))


ICONS = {
    # Heavy Hole Punch (melee): a red lever over a red body on a dark base plate, the steel punch in front.
    "perforator": """
rrrrr
rrrrrrrr
rrrrrrrrrrrr
..rrrrrrrrrrrrrr
.....rrrrrrrrrrrrrr
.gg.....rrrrrrrrrrrr
.gg........RRRRRRRRR
.gg..rrrrrrrrrrrrrrr
.gg.rrrrrrrrrrrrrrrr
.gg.rrwrrrrrrrrrrrrr
.GG.rrrrrrrrrrrrrrrr
....rrrrrrrrrrrrrrrr
....RRRRRRRRRRRRRRRR
dddddddddddddddddddd
dddddddddddddddddddd
dddddddddddddddddddd
DDDDDDDDDDDDDDDDDDDD""",
    # Tape Dispenser (melee): a heavy red shoe with the roll in its back and the steel teeth in front.
    "plakbandhouder": """
.....eeeeee
...eeeeeeeeee
..eeeeeeeeeeee
..eeeeddddeeee
.reeeeddddeeeepp
.rreeeddddeeeerpp
rrrreeeeeeeeerrrpp
rrrrreeeeeeerrrrrpp
rrrrrrrrrrrrrrrrrrpgg
rrrrrrrrrrrrrrrrrrrgg
rrwrrrrrrrrrrrrrrrrgg
rrrrrrrrrrrrrrrrrrrrr
rrrrrrrrrrrrrrrrrrrrr
rrrrrrrrrrrrrrrrrrrrr
RRRRRRRRRRRRRRRRRRRRR
ddddddddddddddddddddd
DDDDDDDDDDDDDDDDDDDDD""",
    # Tape Roll (shot): an orange roll on its cardboard core, the loose end trailing.
    "plakbandrol": """
......oooooo
....oooooooooo
...oooooooooooo
..oooowooooooooo
.oooooeeeeeeooooo
.ooooee....eeoooo
ooooee......eeoooo
ooooe........eoooo
ooooe........eoooo
ooooe........eoooo
ooooe........eoooo
ooooee......eeoooo
.ooooee....eeoooo
.oooooeeeeeeooooo
..oooooooooooooo
...oooooooooooooooooo
....ooooooooooooooooo
......ooooooOOOOOOOOO""",
    # Sticky Note Pad (shot): a thick square pad, its top sheet curling up at the corner.
    "plakbriefjes": """
oooooooooooooooooo
oooooooooooooooooo
oowooooooooooooooo
oooooooooooooooooo
oooOOOOOOOOOOOOooo
oooooooooooooooooo
oooooooooooooooooo
oooOOOOOOOOOOOOooo
oooooooooooooooooo
oooooooooooooooooo
oooOOOOOOOOooooooo
oooooooooooooooooo
oooooooooooooooooo
oooooooooooooppppp
oooooooooooooppppO
oooooooooooooppOOO
oooooooooooooppOOO
OOOOOOOOOOOOOOOOO
.OOOOOOOOOOOOOOO""",
    # The Power Button (active): a round blue button on a steel plate, the power mark on it.
    "power-button": """
..gggggggggggggggg
.gggggggggggggggggg
ggggggaaaaaaaagggggg
ggggaaaaaaaaaaaagggg
gggaaaaaappaaaaaaggg
gggaaaaaappaaaaaaggg
ggaaaappappappaaaagg
ggaaappaappaappaaagg
ggaaappaappaappaaagg
ggaaappaappaappaaagg
ggaaappaaaaaappaaagg
ggaaappaaaaaappaaagg
ggaaaappaaaappaaaagg
gggaaaappppppaaaaggg
gggaaaaaaaaaaaaaaggg
ggggaaaaaaaaaaaagggg
ggggggaaaaaaaagggggg
.gggggggggggggggggg
..GGGGGGGGGGGGGGGG""",
    # Print Queue (shot): a printer, blank paper going in at the back, a pile of orange pages coming out.
    "printerwachtrij": """
....pppppppppppp
....pppppppppppp
....pppppppppppp
....pppppppppppp
.eeeeeeeeeeeeeeeeee
eeeeeeeeeeeeeeeeeeee
eeeeeeeeeeeeeeeettee
eeeeeeeeeeeeeeeeeeee
eeddddddddddddddddee
eeddddddddddddddddee
eeeooooooooooooooeee
EEEooooooooooooooEEE
..oooooooooooooooo
.oooooooooooooooooo
.OOOOOOOOOOOOOOOOOO
.oooooooooooooooooo
oooooooooooooooooooo
OOOOOOOOOOOOOOOOOOOO""",
    # Promotion Letter (passive): a letter with a green header and a green rosette seal with two tails.
    "promotiebrief": """
pppppppppppppppp
pppppppppppppppp
ppnnnnnnnnnnnnpp
ppnnnnnnnnnnnnpp
pppppppppppppppp
ppEEEEEEEEEEEEpp
pppppppppppppppp
ppEEEEEEEEEEEEpp
pppppppppppppppp
ppEEEEEEEppppppp
ppppppppppppnnnn
ppEEEEEEpppnnnnnn
ppppppppppnnnnnnnn
ppppppppppnnnNNnnn
ppppppppppnnnNNnnn
ppppppppppnnnnnnnn
PPPPPPPPPPPnnnnnn
..........nnnnnnnn
..........nnn..nnn
..........nn....nn""",
    # Pyjama Top (passive): a striped top with a collar and a row of buttons.
    "pyjamashirt": """
.....ppppp..ppppp
...nnnnpppppppnnnn
..nnnnnnnppppnnnnnnn
.nnnnnnnnnppnnnnnnnnn
pppppppppppkpppppppppp
pppppppppppppppppppppp
nnnnnnnnnnnnnnnnnnnnnn
nnnnnnnnnnnknnnnnnnnnn
.ppp.pppppppppppp.ppp
.....pppppppppppp
.....nnnnnnnnnnnn
.....nnnnnnknnnnn
.....pppppppppppp
.....pppppppppppp
.....nnnnnnnnnnnn
.....nnnnnnknnnnn
.....pppppppppppp
.....pppppppppppp
.....nnnnnnnnnnnn
.....NNNNNNNNNNNN""",
    # Recursive Ticket (shot): a ticket that holds a ticket that holds a ticket.
    "recursief-ticket": """
oooooooooooooooooooooo
oooooooooooooooooooooo
oowooooooooooooooooooo
ooopppppppppppppppoooo
.oopppppppppppppppoo
.oopppoooooooooppppoo
ooopppoooooooooppppooo
ooopp.ooopppooo.pppooo
ooopppoooppoooopppoooo
ooopppoooooooooppppooo
.oopppoooooooooppppoo
.oopppppppppppppppoo
ooopppppppppppppppoooo
oooooooooooooooooooooo
oooooooooooooooooooooo
OOOOOOOOOOOOOOOOOOOOOO""",
    # Reply All (shot): the double arrow that answers everyone.
    "reply-all": """
......oo......oo
.....ooo.....ooo
....oooo....oooo
...ooooo...ooooo
..oooooo..oooooooooo
.ooooooo.oooooooooooo
oooooooooooooooooooooo
oooooooooooooooooooooo
.ooooooo.ooooooooooooo
..oooooo..oooooooooooo
...ooooo...ooooo.ooooo
....oooo....oooo.ooooo
.....ooo.....ooo.ooooo
......oo......oo.ooooo
.................OOOOO""",
    # Reply-All Ray (shot): a ray gun, its orange barrel ringed, a bright bead at the muzzle.
    "reply-all-ray": """
...............oo
..dd..........oooo.pp
.ooooooooooo..oooopppp
oooooooooooooooooopppp
oowooooooooooooooopppp
oooooooooooooooooo.pp
ooooooooooooooooooo
.oooooooooooo.oooo
..ddddddOOOO..oooo
..dddddd..g....oo
..dddddd.gg
..ddddddgg
..dddddd
.ddddddd
.dddddd
.dddddd
.DDDDDD""",
    # Gossip Mill (shot): two speech bubbles, one talking over the other.
    "roddelcircuit": """
..oooooooooooooo
.oooooooooooooooo
oooooooooooooooooo
oowooooooooooooooo
oooOOoooOOoooOOooo
oooOOoooOOoooOOooo
oooooooooooooooooo
oooooooooooooooooo
.oooooooooooooooo
..ooooooopppppppppppp
..oooo..ppppppppppppp
..ooo..pppppppppppppp
..oo...ppEEpppEEpppEE
.......ppEEpppEEpppEE
.......pppppppppppppp
........ppppppppppppp
.........pppppppppppp
................ppppp
.................pppp
..................ppp""",
    # Spool of Network Cable (passive): green cable wound between two wooden flanges, the plug trailing.
    "rol-netwerkkabel": """
bbbb............bbbb
bbbb............bbbb
bbbbnnnnnnnnnnnnbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbNNNNNNNNNNNNbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbNNNNNNNNNNNNbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbNNNNNNNNNNNNbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbNNNNNNNNNNNNbbbb
bbbbnnnnnnnnnnnnbbbb
bbbbnnnnnnnnnnnnbbbb
bbbb......nn....bbbb
BBBB......nn....BBBB
..........nnnnnggggg
...........nnnnggggg
...............ggggg""",
    # Rollerblades (passive): a green boot with a buckled cuff on a steel frame and four wheels.
    "rollerblades": """
......nnnnnnn
......nnnnnnn
......nnnnnnn
......ggggggg
......nnnnnnn
......nnnnnnnn
......nnnnnnnnn
.....ppnnnnnnnnnn
.....nnppnnnnnnnnnn
.....nnnnppnnnnnnnnn
.....nnnnnnnnnnnnnnnn
.....nnnnnnnnnnnnnnnn
.....NNNNNNNNNNNNNNNN
....ggggggggggggggggg
....GGGGGGGGGGGGGGGGG
....dd...dd...dd...dd
...dddd.dddd.dddd.dddd
...dddd.dddd.dddd.dddd
....DD...DD...DD...DD""",
    # Second Shadow (mutation): a violet shadow with a ragged hem. It has eyes.
    "schaduw": """
......vvvvvvvv
....vvvvvvvvvvvv
...vvvvvvvvvvvvvv
..vvvvvvvvvvvvvvvv
..vvvvvvvvvvvvvvvv
.vvvvvvvvvvvvvvvvvv
.vvvvpppvvvvpppvvvv
.vvvppppvvvppppvvvv
.vvvppkkvvvppkkvvvv
.vvvppkkvvvppkkvvvv
.vvvvpppvvvvpppvvvv
vvvvvvvvvvvvvvvvvvvv
vvvvvvvvvvvvvvvvvvvv
vvvvvvvvvvvvvvvvvvvv
vvvvvvvvvvvvvvvvvvvv
vvvvvvvvvvvvvvvvvvvv
vvvvvvvvvvvvvvvvvvvv
vvvvvvvvvvvvvvvvvvvv
vvvv.vvvvv..vvvvv.vvv
.vv...vvv....vvv...vv""",
    # MeinKraft (familiar): a nineties beige tower with a magnificent yellow moustache, wider than its case.
    "snorkast": """
....eeeeeeeeeeeeee
....eeeeeeeeeeeeee
....eeddddddddddee
....eeddddddddddee
....eeeeeeeeeeeeee
....eeeeeeeeeettee
....eeekkeeeekkeee
....eeekkeeeekkeee
yy..eeeeeeeeeeeeee..yy
yy..eeeyyyyyyyyeee..yy
yyy.eyyyyyyyyyyyye.yyy
.yyyyyyyyyyyyyyyyyyyy
..yyyyyyyyeeyyyyyyyy
...yyyyyyeeeeyyyyyy
....eYYYeeeeeeYYYe
....eeeeeeeeeeeeee
....eeEEEEEEEEEEee
....eeeeeeeeeeeeee
....eeEEEEEEEEEEee
....eeeeeeeeeeeeee
....EEEEEEEEEEEEEE""",
    # SNORT (familiar): a grumpy little yellow router with two aerials and a row of lights.
    "snort": """
.dd..............dd
.dd..............dd
.dd..............dd
.dd..............dd
.dd..............dd
.dd..............dd
.dd..............dd
yyyyyyyyyyyyyyyyyyyy
yyyyyyyyyyyyyyyyyyyy
yykkkyyyyyyyyyykkkyy
yyykkkkyyyyyykkkkyyy
yyyypkkyyyyyykkpyyyy
yyyyyyyyyyyyyyyyyyyy
yyyyyykkkkkkkkyyyyyy
yyyyykkyyyyyykkyyyyy
yyyyyyyyyyyyyyyyyyyy
yyttyyttyyttyyyyyyyy
yyyyyyyyyyyyyyyyyyyy
YYYYYYYYYYYYYYYYYYYY
.dd..............dd""",
    # Spaghetti Code (shot): a bowl heaped with a tangle of orange spaghetti, a fork stuck in it.
    "spaghetticode": """
..............g.g.g
..............g.g.g
..............ggggg
.....oooooo....ggg
...ooooooooooo..g
..ooOOOOoooooOooggo
.oooooooOoooOooogooo
.oOOOOoooOoOoooOgooo
oooooooOoooOooOooooo
ooOOOooooOOOoooOOooo
ooooooOOooooooOooooo
pppppppppppppppppppppp
pppppppppppppppppppppp
.pppppppppppppppppppp
.pppppppppppppppppppp
..pppppppppppppppppp
...pppppppppppppppp
....PPPPPPPPPPPPPP
......pppppppppp
......PPPPPPPPPP""",
    # Strike Notice (active): a blue picket sign on a wooden stick.
    "staking": """
aaaaaaaaaaaaaaaaaaaa
aaaaaaaaaaaaaaaaaaaa
aawaaaaaaaaaaaaaaaaa
aaaappppppppppppaaaa
aaaappppppppppppaaaa
aaaaaaaaaaaaaaaaaaaa
aaaappppppppppppaaaa
aaaappppppppppppaaaa
aaaaaaaaaaaaaaaaaaaa
aaaappppppppaaaaaaaa
aaaappppppppaaaaaaaa
aaaaaaaaaaaaaaaaaaaa
AAAAAAAAAAAAAAAAAAAA
........bbbb
........bbbb
........bbbb
........bbbb
........bbbb
........bbbb
........bbbb
........BBBB""",
    # Steel Ruler (melee): a long steel ruler, a red grip at its end and its marks in red along one edge.
    "stalen-liniaal": _diag(14, lambda i: "rrrrrrrr" if i < 2 else ("rrgggggg" if i % 3 == 0 else "gggggggg")),
    # Dust Mask (passive): a pleated white mask with a steel nose strip, a round green valve and green straps.
    "stofmasker": """
nn..................nn
nnn....gggggggg....nnn
..nnnppppppppppppnnn
....pppppppppppppp
...pppppppppppppppp
...PPPPPPPPPPPPPPPP
...pppppppppppppppp
...pppppppppnnnnnpp
...PPPPPPPPnnnnnnnp
...ppppppppnnnNNnnp
...ppppppppnnnNNnnp
...PPPPPPPPnnnnnnnp
....ppppppppnnnnnp
..nnnppppppppppppnnn
nnn...pppppppppp...nnn
nn......PPPPPP......nn""",
    # Stress Ball (shot): an orange foam ball with a patient smile.
    "stressbal": """
......oooooo
....oooooooooo
...oooooooooooo
..oooowooooooooo
.oooooooooooooooo
.oooooooooooooooo
oooookkooooookkooo
oooookkooooookkooo
oooookkooooookkooo
oooooooooooooooooo
oooooooooooooooooo
ooookooooooookoooo
.ooookkkkkkkkoooo
.oooooooooooooooo
..oooooooooooooo
...oooooooooooo
....oooooooooo
......OOOOOO""",
    # Power Surge (shot): a fat orange lightning bolt.
    "stroompiek": """
.........ooooooooo
........ooooooooo
.......ooooooooo
......ooooooooo
.....ooowooooo
....ooooooooo
...ooooooooo
..oooooooooooooooo
.oooooooooooooooo
ooooooooooooooooo
.......oooooooo
......oooooooo
.....oooooooo
....ooooooo
...oooooo
..ooooo
.oooo
ooo
oo""",
    # Team Outing Voucher (active): mandatory bowling: a blue ball and a pin with a blue band.
    "teamuitje": """
..............ppp
.............ppppp
.............ppppp
.............ppppp
..............ppp
..............aaa
.....aaaaaa...ppp
...aaaaaaaaaapppp
..aaaaaaaaaaaapppp
.aaaawaaaaaaaaapppp
.aaaaaaaAAaaaaapppp
aaaaaaaaAAaaAAaapppp
aaaaaaaaaaaaAAaapppp
aaaaaaaaaAAaaaaapppp
aaaaaaaaaAAaaaaapppp
aaaaaaaaaaaaaaaapppp
.aaaaaaaaaaaaaapppp
.aaaaaaaaaaaaaapppp
..aaaaaaaaaaaapppp
...aaaaaaaaaa.PPPP
.....AAAAAA""",
    # Tentacle Arm (mutation): a violet arm that curls to grab, pale suckers under it, an eye at its root.
    "tentakel": """
.........vvvvvv
.......vvvvvvvvvv
......vvvvvppvvvvv
.....vvvvvp..vvvvvv
.....vvvvp....pvvvv
.....vvvv......vvvv
.....vvvvv.....vvvv
......vvvv....pvvvv
..............vvvvv
.............pvvvv
...........pvvvvvv
..pppp....vvvvvvv
.ppkkpp..pvvvvvv
.ppkkpp.vvvvvvv
.vppppvvvvvvvp
vvvvvvvvvvvvv
vvvvvvvvvvvp
vvvvvvvvvv
.vvvvvvv
..VVVVV""",
    # Tentacle Mouse (shot): an office mouse whose cord has grown into a waving orange tentacle.
    "tentakel-muis": """
.........oooo
........oooooo
.......ooo..ooo.....oo
......ooo....ooo...ooo
.....ooo......ooo.ooo
....ooo........ooooo
....ooo.........ooo
....ooo
..ggOOOgg
.gggoooggg
ggggooogggg
ggggggggggg
GGGGGGGGGGG
ggggggggggg
ggwgggggggg
ggggggggggg
ggggggggggg
.ggggggggg
..GGGGGGG""",
    # Callback Request (shot): an orange handset over the note that says to call back.
    "terugbelverzoek": """
....oooooooooooo
..oooooooooooooooo
.oooowoooooooooooooo
oooooooooooooooooooo
ooooooo......ooooooo
oooooo........oooooo
oooooo........oooooo
.OOOO..........OOOO
....pppppppppppp
....pppOOppppppp
....ppOOOppppppp
....pOOOOOOOOOpp
....ppOOOOOOOOOp
....pppOOpppOOOp
....ppppppppOOOp
....ppppppOOOOOp
....ppppppOOOOpp
....pppppppppppp
....PPPPPPPPPPPP""",
    # Travel Mug (melee): a tall red tumbler with a dark sip lid and a steel band.
    "thermosbeker": """
....dddddddddddd
...dddddddddddddd
...ddddddddkkkddd
...dddddddddddddd
....rrrrrrrrrrrr
...rrrrrrrrrrrrrr
...rrwrrrrrrrrrrr
...rrwrrrrrrrrrrr
...rrrrrrrrrrrrrr
...gggggggggggggg
...gggggggggggggg
...gggggggggggggg
...rrrrrrrrrrrrrr
....rrrrrrrrrrrr
....rrrrrrrrrrrr
....rrrrrrrrrrrr
....rrrrrrrrrrrr
.....rrrrrrrrrr
.....rrrrrrrrrr
.....RRRRRRRRRR""",
    # Birthday Cake (shot): two layers under orange icing that drips, one candle burning.
    "verjaardagstaart": """
.........oo
........oooo
........oowo
.........oo
.........pp
.........pp
...oooooooooooooo
..oooooooooooooooo
.oooooooooooooooooo
.oooooooooooooooooo
.ooeoooeeooooeoooeo
.oeeeooeeeooeeeoeeo
.eeeeeeeeeeeeeeeeee
.eeeeeeeeeeeeeeeeee
.ffffffffffffffffff
.eeeeeeeeeeeeeeeeee
.eeeeeeeeeeeeeeeeee
.EEEEEEEEEEEEEEEEEE
pppppppppppppppppppp
.PPPPPPPPPPPPPPPPPP""",
    # Fresh Headset Cushions (passive): a headset with two thick green ear cushions.
    "verse-oorkussens": """
......dddddddd
....dddddddddddd
...ddddddddddddddd
..dddd........dddd
.dddd..........dddd
.ddd............ddd
.ddd............ddd
.ddd............ddd
nnnnn..........nnnnn
nnnnnn........nnnnnn
nnwnnn........nnnnnn
nnnnnn........nnnnnn
nnnnnn........nnnnnn
nnnnnn........nnnnnn
nnnnnn........nnnnnn
nnnnnn........nnnnnn
nnnnnn........nnnnnn
nnnnn..........nnnnn
.NNN............NNN""",
    # Shredder Blunderbuss (shot): an orange shredder head, a sheet going in, the shreds hanging out.
    "versnipperaar": """
.....pppppppppp
.....pppppppppp
.....ppEEEEEEpp
.....pppppppppp
.....ppEEEEEEpp
oooooppppppppppooooo
oooooooooooooooooooo
oowooooooooooooooooo
oooookkkkkkkkkkooooo
oooooooooooooooooooo
oooooooooooooooooooo
OOOOOOOOOOOOOOOOOOOO
dddddddddddddddddddd
ddpp.pp.pp.pp.pp.pdd
.dpp.pp.pp.pp.pp.pd
..pp.pp.pp.pp.pp.p
..pp.pp.pp.pp.pp.p
..pp.pp....pp.pp.p
..pp.......pp.pp
...........pp""",
    # Four-Day Week (passive): a week on the calendar, four days green, the fifth struck off.
    "vierdaagse-werkweek": """
...dd..........dd
...dd..........dd
nnnnnnnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnnnnnnn
NNNNNNNNNNNNNNNNNNNNN
ppppppppppppppppppppp
pnnnpnnnpnnnpnnnpEEEp
pnnnpnnnpnnnpnnnpEEEp
pnnnpnnnpnnnpnnnpEEEp
pnnnpnnnpnnnpnnnpEEEp
ppppppppppppppppppppp
pEEEpEEEpEEEpEEEpEEEp
pEEEpEEEpEEEpEEEpEEEp
pEEEpEEEpEEEpEEEpEEEp
ppppppppppppppppppppp
ppppppppppppppppppppp
PPPPPPPPPPPPPPPPPPPPP""",
    # Filthy Board Eraser (shot): an orange-backed eraser, its dark felt throwing a cloud of chalk.
    "vieze-bordenwisser": """
.....ee......eeee
...eeeeee...eeeeee
..eeeeeeee..eeeeeee
..eeeeeeee...eeeee
...eeeeee.....eee
.....ee
.
.
.oooooooooooooooooo
oooooooooooooooooooo
oowooooooooooooooooo
oooooooooooooooooooo
oooooooooooooooooooo
OOOOOOOOOOOOOOOOOOOO
dddddddddddddddddddd
dddddddddddddddddddd
dddddddddddddddddddd
DDDDDDDDDDDDDDDDDDDD""",
    # Five-Kilo Keyboard (melee): a slab of steel from 1987 with red keys.
    "vijfkilotoetsenbord": """
gggggggggggggggggggggg
gggggggggggggggggggggg
ggddgddgddgddgddgrrrgg
ggddgddgddgddgddgrrrgg
gggggggggggggggggggggg
ggrrgddgddgddgddgrrrgg
ggrrgddgddgddgddgrrrgg
gggggggggggggggggggggg
ggrrgrrgddgddgddgrrrgg
ggrrgddgddgddgddgrrrgg
gggggggggggggggggggggg
ggrrrgrrrrrrrrrrgrrrgg
ggrrrgrrrrrrrrrrgrrrgg
gggggggggggggggggggggg
GGGGGGGGGGGGGGGGGGGGGG
gggggggggggggggggggggg
gggggggggggggggggggggg
GGGGGGGGGGGGGGGGGGGGGG""",
    # Finger Pointer (passive): a green foam hand, its finger pointing at someone else.
    "vingerwijzer": """
.......nnnn
......nnnnnn
......nnnnnn
......nnnnnnnnnnnnnnnn
ppp...nnnnnnnnnnnnnnnn
pppnnnnnnnnnnnnnnnnnnn
pppnnnnnnnnnnnnnnnnnnn
pppnnnnnnnNNNNNNNNNNN
pppnnnnnnnnnnnn
pppnnnnnnnnnnnnn
pppnnnnnnnNNNNNN
pppnnnnnnnnnnnn
pppnnnnnnnnnnnnn
pppnnnnnnnNNNNNN
pppnnnnnnnnnnnn
pppnnnnnnnnnnnn
PPP.NNNNNNNNNN""",
    # Membrane Wings (mutation): a pair of small violet wings, the fingers showing through the skin.
    "vleugels": _pair("""
vv........
vvv.......
vvvv......
vvvvvv....
vvvvvvvv..
vvVvvvvvvv
vvvVVvvvvv
vvvVvVVvvv
vvvVvvvVVv
vvvVvvVvvv
vvvVvvVvv.
vv.vVvVvv.
vv.vvvVv..
v...vv.v..
v...v.....""", 2, range(5, 9)),
    # Hold Music (shot): two beamed notes. Please hold.
    "wachtmuziek": """
......oooooooooooooo
......oooooooooooooo
......oooooooooooooo
......oooooooooooooo
......ooo........ooo
......ooo........ooo
......ooo........ooo
......ooo........ooo
......ooo........ooo
......ooo........ooo
......ooo........ooo
......ooo........ooo
..ooooooo....ooooooo
.oooooooo...oooooooo
ooowooooo..ooooooooo
ooooooooo..ooooooooo
ooooooooo..ooooooooo
.ooooooo....ooooooo
..OOOOO......OOOOO""",
    # Webcam Light (shot): a webcam on its clip, an orange ring lit round the lens.
    "webcamlampje": """
.....dddddddddd
...dddddddddddddd
..ddddoooooooodddd
.ddddooooooooooddd
.dddooodddddooodddd
dddoooddddddddoooddd
dddooddddttddddooddd
dddoodddtwttdddooddd
dddoodddttttdddooddd
dddooddddttddddooddd
dddoooddddddddoooddd
.dddooodddddooodddd
.ddddooooooooooddd
..ddddoooooooodddd
...dddddddddddddd
.....DDDDDDDDDD
........dddd
......dddddddd
.....dddddddddd
.....DDDDDDDDDD""",
    # Telescopic Pointer (melee): a red grip, steel sections getting thinner, a red ball at the tip.
    "wijzer": _diag(19, lambda i: "rrrrr" if i < 6 else (".gggg" if i < 10 else (".ggg" if i < 14 else (".gg" if i < 16 else ("rrrr" if i < 18 else ".rr"))))),
    # Exhibit A: Shopping Cart (active): a blue wire basket on a steel frame and two wheels.
    "winkelwagen": """
ggg
gggg
..ggaaaaaaaaaaaaaaaaaa
..ggaaaaaaaaaaaaaaaaaa
...gaaAaaAaaAaaAaaAaa
...gaaAaaAaaAaaAaaAaa
...gaaaaaaaaaaaaaaaaa
...ggaaAaaAaaAaaAaaa
....gaaAaaAaaAaaAaaa
....gaaaaaaaaaaaaaaa
....ggaaAaaAaaAaaAa
.....gaaaaaaaaaaaaa
.....gAAAAAAAAAAAAA
.....gg
......gggggggggggggg
......gg..........gg
.....dddd........dddd
.....dddd........dddd
.....DDDD........DDDD""",
}

# Other looks of an icon with eyes (theme.json `blink`): written as icon-<name>-<look>.png.
LOOKS = {
    "schaduw": {
        "blink": ICONS["schaduw"].replace(
            ".vvvvpppvvvvpppvvvv\n.vvvppppvvvppppvvvv\n.vvvppkkvvvppkkvvvv\n.vvvppkkvvvppkkvvvv\n.vvvvpppvvvvpppvvvv",
            ".vvvvvvvvvvvvvvvvvv\n.vvvvvvvvvvvvvvvvvv\n.vvvkkkkvvvkkkkvvvv\n.vvvvvvvvvvvvvvvvvv\n.vvvvvvvvvvvvvvvvvv"),
        "wide": ICONS["schaduw"].replace(
            ".vvvvvvvvvvvvvvvvvv\n.vvvvpppvvvvpppvvvv\n.vvvppppvvvppppvvvv\n.vvvppkkvvvppkkvvvv\n.vvvppkkvvvppkkvvvv\n.vvvvpppvvvvpppvvvv\nvvvvvvvvvvvvvvvvvvvv",
            ".vvvpppppvvpppppvvv\n.vvpppppppppppppvvv\n.vvpppppppppppppvvv\n.vvppkkpppppkkppvvv\n.vvppkkpppppkkppvvv\n.vvpppppppppppppvvv\nvvvvpppppvvpppppvvvv"),
    },
    "tentakel": {
        "blink": ICONS["tentakel"].replace("..pppp....vvvvvvv\n.ppkkpp..pvvvvvv\n.ppkkpp.vvvvvvv\n.vppppvvvvvvvp",
                                           "..vvvv....vvvvvvv\n.vvvvvv..pvvvvvv\n.vkkkkv.vvvvvvv\n.vvvvvvvvvvvvp"),
        "wide": ICONS["tentakel"].replace("...........pvvvvvv\n..pppp....vvvvvvv\n.ppkkpp..pvvvvvv\n.ppkkpp.vvvvvvv\n.vppppvvvvvvvp",
                                          "..pppp.....pvvvvvv\n.pppppp...vvvvvvv\npppkkppp.pvvvvvv\npppkkpppvvvvvvv\n.ppppppvvvvvvp"),
    },
}
for _n, _l in LOOKS.items():
    for _k, _v in _l.items():
        assert _v != ICONS[_n], f"{_n} {_k}: the look's rows were not found in the base map"
