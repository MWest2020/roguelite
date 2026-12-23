"""The v0.16 item icon maps: the 40 new weapons and passives of docs/plans/v0.16.md section 3.

Same language as art/items-v15n/icons.py (style: docs/reference/item-icons.md): flat colour, at most
14x14 inside the outline the build adds; lowercase = a ramp's base colour (the build adds the light
top edge and the dark bottom/right edges), uppercase = the ramp's dark tone, k = ink, w = the one
white glint, . = empty. Ramps: d charcoal, g metal, p paper, e office beige, b wood/cardboard,
f coffee; accents r melee, o ranged and thrown, n passives. Our own drawings of office objects;
no other game's icons, no text, no digits.

The order is the plan's (and the sheet's numbering).
"""

ICONS = {
    # ---- melee (accent r) ---------------------------------------------------------------------
    "nietmachine": """
..rrrrrrrr
.rrwrrrrrrrr
rrrrrrrrrrrrr
rrrrrrrrrrrrrr
dd.ggggggggggg
dd
dddddddddddddd
DDDDDDDDDDDDDD""",
    "perforator": """
rrrrrrrrrrr
rwrrrrrrrrrrr
RRRRRRRRRRrrrr
..gg....gg.rrr
..gg....gg
dddddddddddddd
dddkkddddkkddd
dddddddddddddd
DDDDDDDDDDDDDD""",
    "stalen_liniaal": """
rrr
rrrr
rrkrr
.rrrrg
..rrggg
...ggGgg
....ggggg
.....ggGgg
......ggggg
.......ggGgg
........ggggg
.........ggGg
..........ggg
...........gg""",
    "monitorarm": """
.....ddd
....rdddr
...rrrdrrr
..rrrr.rrrrddd
..rrr...rrrddd
..gg.....rrddd
..gg.......ddd
..gg.......ddd
..gg.......ddd
..gg
dddddd
dd..dd
dddddd""",
    "gesplitst_toetsenbord": """
eeeeeeee
eddeddde
eeeeeeee
edddedde
rrrrrrrr
RRRRRRRR.eeeee
......eddeddde
......eeeeeeee
......edddedde
......rrrrrrrr
......RRRRRRRR""",
    "numpad": """
......d
.....d
rrrrrrrrrr
rpprpprppr
rpprpprppr
rrrrrrrrrr
rpprpprppr
rpprpprppr
rrrrrrrrrr
rpprpppppr
rpprpppppr
rrrrrrrrrr
RRRRRRRRRR""",
    "golfparaplu": """
............gg
...........gg
.........rrr
.......rrrpp
......rrrppr
.....rrpprrr
....rrpprrr
...rrpprrr
...rrrrrr
..drrrr
.ddrr
ddd
dd""",
    "kantinedienblad": """
..rrrrrrrrrr
.rrRRRRRRRRrr
.rkRRRRRRRRkr
rrkRRwRRRRRkrr
rrRRRRRRRRRRrr
rrrrrrrrrrrrrr
RRRRRRRRRRRRRR""",
    "hoorn_krulsnoer": """
.rrrrrrrrrrrr
rrwrrrrrrrrrrr
rrrrrrrrrrrrrr
rrrr......rrrr
rrrr......rrrr
RRRR......RRRR
.dd
..dd
.dd
..dd..d...d
.dd..d.d.d.d
..ddd...d""",
    "badgejojo": """
....rrrr
...rrrrrr
...rrggrr
...rrggrr
...rrrrrr
....rrrr
.....dd
......dd
....pppppp
....pggpGp
....pggppp
....pppppp
....pGGGGp
....PPPPPP""",
    "laptoplader": """
....rrrrrr
...rr....rr
..rr......rr
..r........r
dddddddd...r
dwdddddd...r
dddddddd..ggg
dddddddd..ggg
DDDDDDDD..g.g""",
    "thermosbeker": """
..dddddddd
.dddddddddd
..gggggggg
..rrrrrrrrrrr
..rwrrrrrr..r
..rrrrrrrr..r
..rrrrrrrr..r
..ggggggggrrr
..rrrrrrrr
..rrrrrrrr
...rrrrrr
...RRRRRR""",
    "kantoorplant": """
......ee
..ee..ee..ee
.eee..bb.eee
.ee.b.bb.b.ee
.e...bbbb...e
......bb
..rrrrrrrrrr
..rrrrrrrrrr
...rrrrrrrr
...rwrrrrrr
...rrrrrrrr
....RRRRRR""",
    "ordner": """
rrrrrrRRRRR
rrrrrrRRRRR
rpppprRRRRR
rpppprRRRRR
rpppprRRRRR
rpppprRRRRR
rrrrrrRRRRR
rrrrrrRRRRR
rrggrrRRRRR
rrgkrrRRRRR
rrrrrrRRRRR
rrrrrrRRRRR""",
    "klembord": """
....gggg
...gggggg
rrrggggggrrr
rrpppppppprr
rrpGGGGGGprr
rrpppppppprr
rrpGGGGppprr
rrpppppppprr
rrpGGGGGGprr
rrpppppppprr
rrpppppppprr
rrrrrrrrrrrr
RRRRRRRRRRRR""",
    "plakbandhouder": """
.....eeee
....eeeeee
rr..eeddee
rrr.eeddee...g
rrrreeeeeer.gg
rrrrreeeerrrrr
rrrrrrrrrrrrrr
rrwrrrrrrrrrrr
RRRRRRRRRRRRRR""",
    "draaistoel": """
...rrrrrrr
...rwrrrrr
...rrrrrrr
...rrrrrrr
...RRRRRRR
.....ddd
.d.rrrrrrr.d
.ddrrrrrrrdd
...RRRRRRR
.....ggg
.....ggg
..ddddddddd
.dd..ddd..dd
.dd..ddd..dd""",
    "flipover": """
.rrrrrrrrrrr
.rrrrrrrrrrr
.ppppppppppp
.pppppppprpp
.ppppprpprpp
.pprpprpprpp
.pprpprpprpp
.ppppppppppp
.PPPPPPPPPPP
..g...g...g
..g...g...g
.gg...g...gg
.g....g....g""",

    # ---- ranged (accent o) --------------------------------------------------------------------
    "papieren_vliegtuig": """
............pp
.........ppppp
......pppppppp
...ppppppppOo
pppppppppOOoo
..ppppOOOooo
....pOOooooo
.....Oooooo
.....Ooooo
......ooo
......oo""",
    "labelprinter": """
.......pppppp
.......pGGGGp
.......pppp
.ooooooooo
.oddddddooo
.oddddddooo
.oooooooooo
.oppoppoppo
.oooooooooo
.oppoppoppo
.oooooooooo
.OOOOOOOOOO""",
    "roddelcircuit": """
.....pp.pp
....pp...pp
.....pp.pp
oooooo.oooooo
offffo.offffo
oooooo.oooooo
.oooo...oooo
.oooo...oooo
.oooo...oooo
.OOOO...OOOO""",
    "maandagmail": """
ooooooooooooo
owooooooggggo
ooooooooDggDo
oooooooogDDgo
ooooooooggggo
opppppppooooo
opGGGGGpooooo
opppppppooooo
OOOOOOOOOOOOO""",
    "kalenderuitnodiging": """
..g....g
oogoooogoo
oooooooooo
OOOOOOOOOO
pppppppppp
pggpggpoop
pggpggpoop
pppppppppp
pggpggpggp
pggpggpggp
pppppppppp
PPPPPPPPPP""",
    "printerwachtrij": """
...pppppppp
..pppppppp
...pppppppp
.dddddddddddd
dddddddddddddd
dooooooooooodd
doooooooooowdd
dddddddddddddd
.pppppppppppp
.pGGGGGGGGppp
.PPPPPPPPPPPP""",
    "webcamlampje": """
...dddddddd
..dddddddood
.dddooooddood
.ddoooooodddd
.ddookkoodddd
.ddookwoodddd
.ddoooooodddd
.dddooooddddd
..dddddddddd
...DDDDDDDD
.....dddd
...dddddddd
...DDDDDDDD""",
    "bonnetjesrol": """
..ppppppppppp
.pppppppppppp
ppPPPpp.pooooo
ppPoPpp.pppppp
ppPPPpp.poooop
.ppppp..pppppp
..ppp...pooooo
........pppppp
........poooop
........pppppp
........p.pp.p""",

    # ---- thrown (accent o) --------------------------------------------------------------------
    "stressbal": """
...oooooooo
..oowooooooo
.oooooooooooo
ooookooookoooo
ooookooookoooo
oooooooooooooo
ooooOOOOOOoooo
.oooooooooooo
..oooooooooo
...OOOOOOOO""",
    "koffiecups": """
ggggggg
GGGGGGG
ooooooo.gggggg
owooooo.GGGGGG
.ooooo..oooooo
.ooooo..owoooo
.OOOOO...oooo
.........OOOO""",
    "plakbriefjes": """
ooooooooooo
owoooooooooo
oooooooooooo
oooooooooooo
oooooooooooo
oooooooooooo
oooooooooooo
ooooooooOOOO
oooooooOpppp
oooooooOppp
oooooooOpp
.OOOOOOO""",
    "lunchbakje": """
.........gggg
.....ggggggggg
.ggggggggggGG
gggggggGGGG
GGGGGGG
oooooooooooooo
owoooooooooooo
oooooooooooooo
oooooooooooooo
.OOOOOOOOOOOO""",
    "verjaardagstaart": """
......o
.....ooo
......o
......p
......p
..oooooooooo
.oooooooooooo
.ooopooopoooo
.pooppoppopop
.pppppppppppp
.eeeeeeeeeeee
.pppppppppppp
.PPPPPPPPPPPP""",
    "plakbandrol": """
...oooooo
..oooooooo
.oooeeeeooo
.ooee..eeoo
.ooe....eoo
.ooe....eoo
.ooee..eeoo
.oooeeeeooooo
..ooooooooooo
...oooooo.OOO""",

    # ---- passives (accent n) ------------------------------------------------------------------
    "hawaihemd": """
...nnn..nnn
.nnnnnppnnnnn
nnnnNnnnnnnnnn
nnnNNNnnnpNnnn
.nnnNnnnnNNNn
...nnnnNnnNn
...nnpNNNnnn
...nnnnNnnnn
...nNnnnnpnn
...NNNnnnnnn
...nNnnnnNnn
...nnnnnnnnn""",
    "pyjamashirt": """
...nnn..nnn
.nnnnnnnnnnnn
pppppppppppppp
nnnnnnnnnnnnnn
ppp.pppppp.ppp
nnn.nnnnnn.nnn
ppp.pppppp.ppp
nnn.nnnnnn.nnn
ppp.pppppp.ppp
....nnnnnn
....pppppp
....nnnnnn""",
    "stofmasker": """
d............d
.d..pppppp..d
..dppppppppd
.nnnppppppnnn
nnnnnppppnnnnn
nnNNnppppnNNnn
nnNNnppppnNNnn
nnnnnppppnnnnn
.nnnppppppnnn
...pppppppp
....PPPPPP""",
    "deadline_hoofdband": """
..........bb
.........bb
..nnnnnnbb
nnnnnnnbbnn
nnn....b.nnn
nn......gnnnn
nnn.....nnn.nn
nnnnnnnnnn..nn
..nnnnnn....n""",
    "pantoffels": """
..pp.pp
.ppppppp
pppppppppnnn
pppppppnnnnnn
.ppppnnnnnwnnn
.nnnnnnnnnnnnn
.nnnnnnnnnnnnn
.eeeeeeeeeeeee
..EEEEEEEEEEE""",
    "papieren_kroon": """
n.....n.....n
nn...nnn...nn
nnn.nnnnn.nnn
nnnnnnnnnnnnn
nnnnnnnnnnnnn
nnnnnnnnnnnnn
ppppppppppppp
PPPPPPPPPPPPP""",
    "lanyard_vol_pasjes": """
nn..........nn
.nn........nn
..nn......nn
...nn....nn
....nnnnnn
nnnn..nn..nnnn
pppp.nnnn.pppp
pggp.pppp.pggp
pggp.pggp.pggp
pppp.pggp.pppp
PPPP.pppp.PPPP
.....PPPP""",
    "vierdaagse_werkweek": """
..g...g...g
nnnnnnnnnnnnn
NNNNNNNNNNNNN
ppppppppppppp
pnnnpnnnpnnnp
pnnnpnnnpnnnp
pnnnpnnnpnnnp
ppppppppppppp
pnnnpkpkppppp
pnnnppkpppppp
pnnnpkpkppppp
ppppppppppppp
PPPPPPPPPPPPP""",
}
