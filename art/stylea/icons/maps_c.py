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
    # Heavy Hole Punch (melee): a wide red lever on two steel posts over a steel base; beside it the punched sheet, two holes down its edge, and confetti.
    "perforator": """
..rrrrrrrrrrrrrr
.rrrrrrrrrrrrrrrr
.rrwrrrrrrrrrrrrr
.rrrrrrrrrrrrrrrr
.RRRRRRRRRRRRRRRR
....ggg....ggg
....GGG....GGG
gggggggggggggggggg
gggggggggggggggggg
GGGGGGGGGGGGGGGGGG
GGGGGGGGGGGGGGGGGG
........pppppppppppppp
........pppppppppppppp
........pDDppppppppppp
........pDDppppppppppp
........pppppppppppppp
........pppppppppppppp
........pppppppppppppp
........pDDppppppppppp
........pDDppppppppppp
........pppppppppppppp
........PPPPPPPPPPPPPP""",
    # Tape Dispenser (melee): side on: a heavy charcoal C-shaped body, a big red roll in its notch, the strip running to the steel teeth.
    "plakbandhouder": """
......rrrrrr..........
....rrrrrrrrrr........
...rrrrrrrrrrrr.......
..rrrrreeeerrrrr......
..rrrreeeeeerrrrpp....
ddrrrreeDDeerrrr.ppp..
ddrrrreeDDeerrrrd..ppg
ddrrrreeeeeerrrrdd..gg
dddrrrreeeerrrrdddddgg
ddddrrrrrrrrrrdddddddd
ddddddrrrrrrdddddddddd
dddddddddddddddddddddd
dddddddddddddddddddddd
dddddddddddddddddddddd
DDDDDDDDDDDDDDDDDDDDDD
gggggggggggggggggggggg""",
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
    # Sticky Note Pad (shot): a fan of three square notes, the front one's corner curling up.
    "plakbriefjes": """
oooooooooooo
oooooooooooo
oooooooooooo
oooooooooooo
ooooOOOOOOOOOOOO
ooooOOOOOOOOOOOO
ooooOOOOOOOOOOOO
ooooOOOOOOOOOOOO
ooooOOOOoooooooooooo
ooooOOOOoooooooooooo
ooooOOOOoooooooooooo
ooooOOOOoooooooooooo
....OOOOoooooooooooo
....OOOOoooooooooooo
....OOOOoooooooooooo
....OOOOoooooooooooo
........oooooooooooo
........oooooooooppp
........ooooooooopp
........OOOOOOOOOp""",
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
    # Promotion Letter (passive): a scroll on two green-knobbed rollers, a big green arrow up on it and a line to sign.
    "promotiebrief": """
nnppppppppppppppppnn
nnppppppppppppppppnn
NNPPPPPPPPPPPPPPPPNN
...pppppppppppppp
...ppppppnnpppppp
...pppppnnnnppppp
...ppppnnnnnnpppp
...pppnnnnnnnnppp
...ppnnnnnnnnnnpp
...pppppnnnnppppp
...pppppnnnnppppp
...pppppnnnnppppp
...pppppnnnnppppp
...pppppppppppppp
...ppEEEEEEEEEEpp
...pppppppppppppp
nnppppppppppppppppnn
nnppppppppppppppppnn
NNPPPPPPPPPPPPPPPPNN""",
    # Pyjama Top (passive): a striped top with a collar and a row of buttons.
    "pyjamashirt": """
.....ppppp..ppppp
...nnnnpppppppnnnn
..nnnnnnnppppnnnnnnn
.nnnnnnnnnppnnnnnnnnn
pppppppppppDpppppppppp
pppppppppppppppppppppp
nnnnnnnnnnnnnnnnnnnnnn
nnnnnnnnnnnDnnnnnnnnnn
.ppp.pppppppppppp.ppp
.....pppppppppppp
.....nnnnnnnnnnnn
.....nnnnnnDnnnnn
.....pppppppppppp
.....pppppppppppp
.....nnnnnnnnnnnn
.....nnnnnnDnnnnn
.....pppppppppppp
.....pppppppppppp
.....nnnnnnnnnnnn
.....NNNNNNNNNNNN""",
    # Recursive Ticket (shot): a paper ticket with side notches; on it a smaller orange ticket, tilted; on that a smaller paper one still.
    "recursief-ticket": """
pppppppppppppppppppppp
pppppppppppppppppppppp
pppppppppppooooooopppp
ppppoooooooooooooopppp
ppppoooooooooooooopppp
ppppoooooooooooooopppp
..ppooooooppppppoopp..
..pppoooooppppppoopp..
..pppooooooppppppopp..
..pppooooooppppppoop..
pppppooooooooooooooppp
pppppooooooooooooooppp
pppppooooooopppppppppp
pppppppppppppppppppppp
pppppppppppppppppppppp
PPPPPPPPPPPPPPPPPPPPPP""",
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
    # Reply-All Ray (shot): a steel ray gun whose muzzle is the orange double reply arrow, a short beam leaving it.
    "reply-all-ray": """
..............gggggg
.......o...o.gggggggg
......oo..oo.ggwggggg
.....ooo.ooogggggggggg
ooo.oooo.ooogggggggggg
ppp.ooooooooGGGGGGGggg
ooo.oooo.ooogggggggggg
.....ooo.ooogggggggggg
......oo..oo.GGGGGGGGG
.......o...o..gg.ddddd
..............g..ddddd
..............gggddddd
................dddddd
................dddddd
................ddddd
................DDDDD""",
    # Gossip Mill (shot): two speech bubbles, one talking over the other.
    "roddelcircuit": """
..oooooooooooooo
.oooooooooooooooo
oooooooooooooooooo
oooooooooooooooooo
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
    # Spool of Network Cable (passive): a wooden cable drum on its rims, three-quarter: two round flanges, green cable wound between, the plug trailing.
    "rol-netwerkkabel": """
..bb............bbb..
.bbb...........bbbbb.
.bbb..........bbbbbbb
bbbbnnnnnnnnnnbbbbbbb
bbbbnnNnnNnnNnbbbbbbb
bbbbnnNnnNnnNnbbbbbbb
bbbbnnNnnNnnNnbbbbbbb
bbbbnnNnnNnnNnbbbBBbb
bbbbnnNnnNnnNnbbbBBbb
bbbbnnNnnNnnNnbbbBBbb
bbbbnnNnnNnnNnbbbbbbb
bbbbnnNnnNnnNnbbbbbbb
bbbbnnNnnNnnNnbbbbbbb
bbbbnnNnnNnnNnbbbbbbb
bbbbNNNNNNNNNNbbbbbbb
.bbb....nn....bbbbbbb
.bbb....nn.....bbbbb.
..bb....nnn.....bbb..
.........nnnnnnnggg..
..........nnnnnnggg..""",
    # Rollerblades (passive): a green boot with a pale liner and steel buckles on a steel frame and three big wheels.
    "rollerblades": """
.....ppppppp
.....nnnnnnn
.....nnnnnnn
.....ggggggg
.....nnnnnnn
.....nnnnnnnn
.....nnnnnnnnn
....ggnnnnnnnnnn
....nnggnnnnnnnnnn
....nnnnggnnnnnnnnn
....nnnnnnnnnnnnnnnn
....nnnnnnnnnnnnnnnn
....NNNNNNNNNNNNNNNN
...ggggggggggggggggg
...GGGGGGGGGGGGGGGGG
.ddd.....ddd.....ddd
ddgdd...ddgdd...ddgdd
ddddd...ddddd...ddddd
.DDD.....DDD.....DDD""",
    # Second Shadow (mutation): a person's long shadow lying slanted on the floor, violet, lit like the rest. It has eyes.
    "schaduw": """
.............vvvvv..
............vvvvvvv.
...........vvvvvvvvv
...........vvppvvppv
...........vvpkvvpkv
...........vvvvvvvvv
............vvvvVVV.
...........vvvVVV...
........vvvvvvvvVVV.
.......vvvvvvvvvVVVV
......vvvvvvvvVVV.VV
....vvvvvvvvvVVV..VV
...vvv.vvvvvVVV...VV
..vvv..vvvvVVV......
..vv..vvvvvVVV......
.....vvvvVVVV.......
....vvvv.VVVV.......
...vvvv.VVVV........
..vvvv..VVVV........
.vvvv..VVVV.........
vvvv..VVVV..........
vvv...VVV...........""",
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
    # SNORT (familiar): a grumpy flat yellow router: two jointed steel aerials, a scowl, one block of lights.
    "snort": """
gg..................gg
gg..................gg
.gg................gg.
.gg................gg.
..gg..............gg..
..gg..............gg..
.gggg............gggg.
.GGGG............GGGG.
.yyyyyyyyyyyyyyyyyyyy.
yyyyyyyyyyyyyyyyyyyyyy
YYYYYYYYYYYYYYYYYYYYYY
yyykkkyyyyyyyyyykkkyyy
yyyyykkkyyyyyykkkyyyyy
yyyyypkkyyyyyykkpyyyyy
yyyyyyyyyyyyyyyyyyyyyy
yyyyyyykkkkkkkkyyyyyyy
yyyyyykkyyyyyykkyyyyyy
yyyyyyyyyyyyyyytttttyy
YYYYYYYYYYYYYYYYYYYYYY
.gg................gg.""",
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
    # Strike Notice (active): a blue picket board on a wooden stick, a raised fist on it.
    "staking": """
aaaaaaaaaaaaaaaaaa
aaaaahhahhahhaaaaa
aaaahhhhhhhhhhhaaa
aaaahhHhhHhhHhhaaa
aaaahhHhhHhhHhhaaa
aaaahhHhhHhhHhhaaa
aaaahhhhhhhhhhhaaa
aaaaHHHHHHHHhhhaaa
aaaahhhhhhhhHhhaaa
aaaahhhhhhhhHhhaaa
aaaaahhhhhhhhhaaaa
aaaaaahhhhhhhaaaaa
aaaaaahhhhhhhaaaaa
aaaaaahhhhhhhaaaaa
AAAAAAAAAAAAAAAAAA
.......bbbb
.......bbbb
.......bbbb
.......bbbb
.......BBBB""",
    # Steel Ruler (melee): one straight thick steel bar, marks of two lengths along its top edge, a hang hole, a red grip at its end.
    "stalen-liniaal": """
................gggggg
...............DDDggg
..............gggggg
.............DDgggg
............gggggg
...........DDDggg
..........gggggg
.........DDgggg
........gggggg
.......DDDggg
......gggggg
.....rrrrrr
....rrrrrr
...rrrrrr
..gggggg
.DDDggg
gggggg""",
    # Dust Mask (passive): a white pleated mask from the front: steel nose wire on top, a square green valve, a thin green ear loop each side.
    "stofmasker": """
......gggggggggg......
....pppppppppppppp....
.nnnppppppppppppppnnn.
n...PPPPPPPPPPPPPP...n
n...pppppppppppppp...n
n...ppppppppnnnnpp...n
n...PPPPPPPPnNNnPP...n
n...ppppppppnNNnpp...n
n...ppppppppnnnnpp...n
n...PPPPPPPPPPPPPP...n
.nnnppppppppppppppnnn.
....pppppppppppppp....
.....PPPPPPPPPPPP.....""",
    # Stress Ball (shot): an orange foam ball with a patient smile.
    "stressbal": """
......oooooo
....oooooooooo
...oooooooooooo
..oooooooooooooo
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
.....ooooooooo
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
    # Tentacle Mouse (shot): a beige office mouse from above, two buttons and a wheel; its cord has grown into a thick orange tentacle with suckers, curling.
    "tentakel-muis": """
......oooooooooo
.....oooooooooooo
....oooooooooooooo
....ooooppoppoppoooo
....oooo........oooo
....oooo...ooo..poooo
....oooo..oooo...oooo
....oooo..ooooooooooo
....oooo...ooooooooo
..eeOOOOee..oooooo
.eeeeEEeeee
eeeeeggeeeee
eeeeeggeeeee
eeeeeGGeeeee
eeeeeEEeeeee
EEEEEEEEEEEE
eeeeeeeeeeee
eeeeeeeeeeee
eeeeeeeeeeee
eeeeeeeeeeee
.eeeeeeeeee
..EEEEEEEE""",
    # Callback Request (shot): a beige handset, and under it a fat orange U-turn arrow coming back.
    "terugbelverzoek": """
....eeeeeeeeeeee
..eeeeeeeeeeeeeeee
.eeeeeeeeeeeeeeeeee
eeeeeee......eeeeeee
eeeeee........eeeeee
.EEEE..........EEEE
.
........oooooooo
........ooooooooo
........oooooooooo
..............oooo
.....o........oooo
....oo........oooo
...ooo........oooo
..oooooooooooooooo
.oooooooooooooooo
..oooooooooooooo
...ooo
....oo
.....o""",
    # Travel Mug (melee): a steel tumbler with a handle, a red sip lid and a red grip sleeve.
    "thermosbeker": """
..rrrrrrrrrrrr
.rrrrrrrrrrrrrr
.rrrrrrrrrDDDrr
.RRRRRRRRRRRRRR
..gggggggggggg
.gggggggggggggg
.ggwggggggggggggggg
.ggwgggggggggggggggg
.rrrrrrrrrrrrrr...gg
.rrrrrrrrrrrrrr...gg
.rrrrrrrrrrrrrr...gg
.rrrrrrrrrrrrrr...gg
.rrrrrrrrrrrrrr...gg
.RRRRRRRRRRRRRRggggg
..ggggggggggggggggg
..gggggggggggg
..gggggggggggg
...gggggggggg
...gggggggggg
...GGGGGGGGGG""",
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
    # Fresh Headset Cushions (passive): two thick round green ear cushions facing you, a stitched rim round each small dark centre, a thin steel band over them.
    "verse-oorkussens": """
......gggggggggg......
....gggggggggggggg....
...ggg..........ggg...
...gg............gg...
...gg............gg...
..nnnnn........nnnnn..
.nnnnnnn......nnnnnnn.
nnnnnnnnn....nnnnnnnnn
nnnNNNnnn....nnnNNNnnn
nnNdddNnn....nnNdddNnn
nnNdddNnn....nnNdddNnn
nnNdddNnn....nnNdddNnn
nnnNNNnnn....nnnNNNnnn
nnnnnnnnn....nnnnnnnnn
.nnnnnnn......nnnnnnn.
..NNNNN........NNNNN..""",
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
    # Four-Day Week (passive): a wall calendar with four green days; where the fifth day was, the page is torn away.
    "vierdaagse-werkweek": """
..gg.............gg
..gg.............gg
nnnnnnnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnnnnnnn
NNNNNNNNNNNNNNNNNNNNN
ppppppppppppppppppp
pnnnpnnnpnnnpnnnpp
pnnnpnnnpnnnpnnnp
pnnnpnnnpnnnpnnnpp
pnnnpnnnpnnnpnnnppp
pnnnpnnnpnnnpnnnpp
pnnnpnnnpnnnpnnnp
pnnnpnnnpnnnpnnnpp
pnnnpnnnpnnnpnnnppp
pppppppppppppppppp
ppppppppppppppppp
PPPPPPPPPPPPPPPPPP""",
    # Filthy Board Eraser (shot): a wooden grip on an orange back, thick dark felt under it, and one puffy chalk cloud under the felt.
    "vieze-bordenwisser": """
..pp..................
.pppp...oooooooooooooo
..pp...ooooooooooooooo
......pooOOOOOOOOOOOoo
.pp....ooooooooooooooo
pppp...OOOOOOOOOOOOOOO
.pp....ddddddddddddddd
....pp.ddkddddkkdddddd
...pppppdddkkdddddkddd
....pp.DDDDDDDDDDDDDDD""",
    # Five-Kilo Keyboard (melee): a thick slab of steel from 1987: big keys on top, the lower rows red, a heavy front face.
    "vijfkilotoetsenbord": """
......dddddddddd......
.....ddd......ddd.....
.....dd........dd.....
.....dd........dd.....
gggggggggggggggggggggg
grrgrrgrrgrrgrrgrrgrrg
grrgrrgrrgrrgrrgrrgrrg
gggggggggggggggggggggg
grrgrrgrrrrrrrrgrrgrrg
grrgrrgrrrrrrrrgrrgrrg
gggggggggggggggggggggg
GGGGGGGGGGGGGGGGGGGGGG
GGGGGGGGGGGGGGGGGGGGGG
GGGGGGGGGGGGGGGGGGGGGG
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
    # Membrane Wings (mutation): two bat wings from one small joint: a claw on each wrist, three finger bones bright through the dark skin, a scalloped lower edge.
    "vleugels": _pair("""
...v......
...vv.....
..vvVvv...
..vvvVVvv.
..vvvVVVVv
.vVvVvVVVV
.vVvVvVVVV
.vVvVVvVVV
.vVVvVvV..
.vVVvVVv..
vV..v..v..
v...v.....
v...v.....""", 2, range(4, 7)),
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
    # Webcam Light (shot): a webcam clipped on a monitor's top edge: a small lens and one big lit orange lamp.
    "webcamlampje": """
...........oooo
..........oooooo
...ddddddoooooooodd
..dddddddooppoooodd
..ddDDDddooppoooodd
..dDDDDDdoooooooodd
..dDtwDDddoooooodd
..dDttDDdddooooddd
..ddDDDdddddddddddd
..ddddddddddddddddd
...DDDDDDDDDDDDDDD
.......gggggg
.......GGGGGG
.eeeeeeeeeeeeeeeeeee
.eeeeeeeeeeeeeeeeeee
.eettttttttttttttttee""",
    # Telescopic Pointer (melee): a thick red grip, three steel sections each thinner than the last, a red ball at the tip.
    "wijzer": _diag(18, lambda i: "rrrrrrr" if i < 5 else (".GGGGGG" if i == 5 else (".gggggg" if i < 9 else ("..GGGG" if i == 9 else ("..gggg" if i < 12 else ("...GG" if i == 12 else ("...gg" if i < 15 else ("..rrrr" if i < 17 else "..rrr")))))))),
    # Exhibit A: Shopping Cart (active): a blue wire basket on a steel frame and two wheels.
    "winkelwagen": """
ggg
gggg
..ggaaaaaaaaaaaaaaaaaa
..ggaaaaaaaaaaaaaaaaaa
...gaaAaaAaaAaaAaaAaa
...gaaAaaAaaAaaAaaAaa
...gaaAaaAaaAaaAaaAaa
...ggaAaaAaaAaaAaaAa
....gaAaaAaaAaaAaaAa
....gaAaaAaaAaaAaaAa
....ggAaaAaaAaaAaaA
.....gAaaAaaAaaAaaA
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
        "blink": ICONS["schaduw"].replace("vvppvvppv\n...........vvpkvvpkv", "vvvvvvvvv\n...........vvkkvvkkv"),
        "wide": ICONS["schaduw"].replace("vvvvvvvvv\n...........vvppvvppv\n...........vvpkvvpkv",
                                         "vpppvpppv\n...........vpkpvpkpv\n...........vpppvpppv"),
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
