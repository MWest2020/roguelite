"""The v0.15n item icon maps (art/items-v15n/build.py; style: docs/reference/item-icons.md).

Flat colour, at most 14x14 inside the outline the build adds: lowercase = a ramp's base colour (the
build adds the light top edge and the dark bottom/right edges), uppercase = the ramp's dark tone,
k = ink, w = the one white glint, . = empty. Ramps: d charcoal, g metal, p paper, e office beige,
b wood/cardboard, f coffee, h skin; accents o shots, r melee, a actives, v mutations, y familiars,
n passives. Our own drawings of office objects; no other game's icons.
"""

ICONS = {
    # ---- shots (accent o) --------------------------------------------------------------------
    "achterdeur": """
dddddddddddd
dooooooobbbd
doooooooobbd
dooowoooobbd
doooooooobbd
doooooooobbd
doooooooobbd
doooooooobbd
dooooooogbbd
doooooooobbd
doooooooobbd
dooooooobbbd
dddddddddddd""",
    "automatisch_antwoord": """
ooooooooooooo
owoooooooooOo
ooOoooooooOoo
oooOoooooOooo
ooooOpppOoooo
oooopppppoooo
ooooooooooooo
ooooooooooooo
OOOOOOOOOOOOO""",
    "beamer": """
...........ooo
.........ooooo
.dddddddoooooo
.dwddddgoooooo
.ddddddgoooooo
.ddddddgoooooo
.dddddddoooooo
.DDDDDDD.ooooo
..dd..dd...ooo""",
    "bedrijfstelefoon": """
.ooooooooooo
ooowoooooooooo
ooooooooooooo
oooo.....oooo
.OO.eeeee.OO
..eeeeeeeeee
.eeeeeeeeeeee
.eedeedeedeee
.eeeeeeeeeeee
.eedeedeedeee
.EEEEEEEEEEEE""",
    "boemerangmok": """
..oooooooo
..owoooooo
..oooooooooo
..pppppppp.o
..pppppppp..o
..oooooooo..o
..oooooooo.o
..oooooooooo
..oooooooo
...OOOOOO""",
    "cc_iedereen": """
..........oo
........oooo
.....ooooooo
ddoooooooooo
ddowoooooooo
ddoooooooooo
ddoooooooooo
dd.OOOOOOOOO
.....ooo.ooo
.....ooo...oo
.....ooo""",
    "elastiekjes": """
....oooooo
..ooOOooooOo
.oooOooooOooo
.ooOoooooOooo
ooOoowooooOooo
ooOooooooOoooo
oooOOOOOOooooo
ooooooooOooooo
.oooooooOoooo
.oooooooOoooo
..ooooooOooo
....oooooo""",
    "escalatie": """
.....oooo
....oooooo
...owooooooo
...oooooooo
..oooooooooo
..oooooooooo
..oooooooooo
.dddddddddddd
.dddddddddddd
.DDDDDDDDDDDD""",
    "gemorste_koffie": """
....oooo
...owooooooo
..ooooooooooo
..o..oooooooo
..o..oooooooo
...ooooooooooo
.....ooooooooo
.............ff
..fffffffffffff
.ffffffffffffff
..FFFFFFFFFFFF""",
    "glasvezel": """
..o...o...o
...o..o..o
.o..o.o.o..o
..o.ooooo.o
....ooooo
.....ooo
......o
.....ddd
....ddddd
...ddddddd
..ddddddddd
..DDDDDDDDD""",
    "laserpointer": """
.........ooooo
.......oooooo
.....ooooooo
.....oooooo
......ooo
gggggggg
gwgggggggd
ggggggggdd
GGGGGGGGd""",
    "mechanisch_toetsenbord": """
...oooooooo
..owooooooooe
..ooooooooooe
..ooooooooooe
..ooooooooooe
..OOOOOOOOOOe
.eeeeeeeeeeeee
.eeeeeeeeeeeee
.EEEEEEEEEEEEE
..dddddddddd""",
    "mulder": """
............pp
...........ppp
..........oook
.........oooo
........oooo
.......oooo
......oooo
.....oooo
....gggg
...gggg
..eeee
..eek
..kk""",
    "nietpistool": """
..gggggggggg
.gwgggggggggg
.gggggggggggg
.GGGGGGGGGGGd
.......oooo
......oooo
.....oooo
....oooo
....OOO""",
    "recursief_ticket": """
pppppppppppppp
pwppppppppppPp
ppoooooooooopp
ppoppppppppopp
ppopppPPPpPopp
ppoppppppppopp
ppoooooooooopp
pppppppppppppp
PPPPPPPPPPPPPP""",
    "reply_all": """
....o...o
...oo..oo
..ooooooooooo
.oooooooooooooo
..ooooooooooooo
...oo..oo....oo
....o...o.....o
..............o
.............oo
............oo""",
    "reply_all_ray": """
.........g
........gog
.oooooooogog
owoooooooogog
oooooooooogog
ooooooooooggg
.OOOOOOOOOg
..dd..ddd
..dd.ddd
..ddddd""",
    "spaghetticode": """
.........g
...eeeee.g
..eoooooeg
.eoooooooeg
.eeoooooeeg
pppppppppppppp
pwppppppppppPp
.pppppppppppp
...PPPPPPPP""",
    "stroompiek": """
.......ooo
......ooo
.....ooo
....ooo
...oooooooo
...ooooooo
.......ooo
......ooo
.....ooo
....oo
...o""",
    "tentakel_muis": """
...gggggggg
..gwggdggggg
..ggggdggggg
..ggggogggggg
..gggggggggg
..gggggggggg
...GGGGGGGG
.......oo
.....ooo
....oo
....ooo..oo
.....ooooo""",
    "terugbelverzoek": """
..oooooooooo
.oooooooooooo
owoooooooooooo
oooooo..oooooo
ooooo....ooooo
OOOOO....OOOOO
......d.d
.....d.d.d
......d.d.d""",
    "versnipperaar": """
oooooooooooooo
owoooooooooooo
oooooooooooooo
ookkkkkkkkkkoo
OOOOOOOOOOOOOO
..pp.pp.pp.pp
..pp.pp.pp.pp
.dddddddddddd
.dgdddgdddgdd
.dddddddddddd
.DDDDDDDDDDDD""",
    "vieze_bordenwisser": """
...ooooooooo
..owooooooooo
..ooooooooooo
..OOOOOOOOOOO
.dddddddddddd
.dddddddddddd
pDDDDDDDDDDDD
ppp
pppp
.pp""",
    "wachtmuziek": """
.....oooooooo
.....oooooooo
.....o......o
.....o......o
.....o......o
.....o......o
.....o......o
..ooo....oooo
.ooooo..ooooo
.ooooo..ooooo
..ooo....ooo""",
    "stroompiek_unused": None,

    "badeend": """
.....yyyy
....wyyyyy
....yyykyy
....yyyyyyoo
....yyyyyyOO
.....yyyy
.yy..yyyyy
.yyy.yyyyyyy
yyyyyyyyyyyyy
yyyyYYYYyyyyy
yyyyyyyyyyyy
.yyyyyyyyyy
..YYY..YYY""",

    # ---- melee (accent r) --------------------------------------------------------------------
    "bedrade_headset": """
...gggggggg
..gg......gg
.gg........gg
.g..........g
rrr........rrr
rwrr......rrrr
rrrr......rrrr
rrrr......rrrr
.rr........rr
..........rr
.........rr
..........rr
...........r""",
    "bureauhop": """
.....rrrr
.....rwrr
.....rrrr
.....rprp
.....rrrrr
....rrprprr
...rrrrrrrrrr
..rrrrrrrrrrrr
..pppppppppppp
..PPPPPPPPPPPP""",
    "lanyard_lasso": """
....rrrrrr
..rr......rr
.r..........r
.r..........r
..r........r
...rr....rr
.....r..r
......rr
......gg
.....gggg
....pppppp
....pwpppp
....pppppp
....PPPPPP""",
    "laptopklap": """
...dddddddddd
...dwrrrrrrrd
...drrrrrrrrd
...drrrrrrrrd
...drrrrrrrrd
...drrrrrrrrd
...dddddddddd
..gggggggggg
.ggGGgGGgGGgg
gggggggggggggg
GGGGGGGGGGGGGG""",
    "papiersnijder": """
..........rrrr
..........rrrr
.........rrr
........gg
.......gg
......gg
.....gg
....gg
ppppgpppppppp
pwppppppppppp
ppppppppppppp
PPPPPPPPPPPPP""",
    "paraplu": """
.....rrrr
...rrrrrrrr
..rrwrrrrrrrr
.rrrrrrrrrrrrr
.rrrrrrrrrrrrr
.RRkRRRkRRRkRR
......dd
......dd
......dd
......dd
...d..dd
...dd.dd
....dddd""",
    "patchkabel": """
....ggggggg
....gwggggg
....ggggggg
....gpgpgpg
....GGGGGGG
.....rrrrr
.....rrrrr
......rrr
......rr
.....rr
....rr
...rrrrrr
..rr....rr
...rrrrrr""",
    "telescoopwijzer": """
.....rrr
.....rrr
.....rrr
......g
......g
......g
.....ggg
.....ggg
.....ggg
....ddddd
....ddddd
....ddddd
....DDDDD""",
    "vijfkilotoetsenbord": """
gggggggggggggg
gwgggggggggggg
gGGgGGgGGgGGgg
gggggggggggggg
gGGgGGgGGgGGgg
gggggggggggggg
grrrrrrrrrrrgg
gRRRRRRRRRRRgg
gggggggggggggg
GGGGGGGGGGGGGG""",

    # ---- actives (accent a) -------------------------------------------------------------------
    "afwezigheidsmelding": """
....aaaa
...aa..aa
...a....a
...aa..aa
..aaaaaaaa
.aawaaaaaaa
.aaaaaaaaaa
.aappppppaa
.aaaaaaaaaa
.aappppaaaa
.aaaaaaaaaa
.aaaaaaaaaa
.AAAAAAAAAA""",
    "agendablokker": """
..d...d...d
.ddd.ddd.ddd
aaaaaaaaaaaaa
awaaaaaaaaaaa
aaaaaaaaaaaaa
ppppppppppppp
ppppppppppppp
pdddddddddddp
pdddddddddddp
ppppppppppppp
ppppppppppppp
PPPPPPPPPPPPP""",
    "brandalarm": """
rrrrrrrrrrrr
rwrrrrrrrrrr
rrrrrrrrrrrr
rrpppppppprr
rrpppppppprr
rrppppkpp.rr
rrppppkpp.rr
rrpppppppprr
rrrrrrrrrrrr
rrrrrrrrrrrr
RRRRRRRRRRRR""",
    "briefopener": """
............gg
...........ggg
..........ggg
.........ggg
........ggg
.......ggg
......ggG
....aaaa
...aaaa
..aaaa
.aaaa
.aaa
.AA""",
    "deploysap": """
...gggggg
..gwggggg
..aaaaaaaa
..aaaaaaaa
..aaapaaaa
..aappaaaa
..appppaaa
..aaappaaa
..aaapaaaa
..aaaaaaaa
..aaaaaaaa
..gggggggg
..GGGGGGGG""",
    "inwerkkaart": """
....gggg
...gg..gg
..aaaaaaaaaa
..awaaaaaaaa
..aaaaaaaaaa
..appppaaaaa
..appppaPPaa
..appppaaaaa
..appppaPPaa
..aaaaaaaaaa
..AAAAAAAAAA""",
    "koffiepot": """
....aaaaaa
...aaaaaaaa
....gggggg
...gwgggggg
..gggggggggaa
.fffffffffff.a
.fffffffffff.a
.fffffffffff.a
.fffffffffff.a
..fffffffff.aa
...fffffff
....FFFFF""",
    "lade_twee": """
....ppppppp
....pwppppp
..eeeeeeeeeee
.eeeeeeeeeeeee
.eeeaaaaeeeeee
.eeeeeeeeeeeee
.ddddddddddddd
.aaaaaaaaaaaaa
.aaapppppppaaa
.aaaaaaaaaaaaa
.AAAAAAAAAAAAA""",
    "noodstop": """
....rrrrrr
..rrwrrrrrrr
.rrrrrrrrrrrr
.rrrrrrrrrrrr
..RRRRRRRRRR
....dddddd
.gggggggggggg
.gggggggggggg
.gggggggggggg
.GGGGGGGGGGGG""",
    "staking": """
aaaaaaaaaaaaa
awaaaaaaaaaaa
aaaaaaaaaaaaa
aapppppppppaa
aaaaaaaaaaaaa
aapppppppaaaa
AAAAAAAAAAAAA
......bb
......bb
......bb
......bb
......bb
......BB""",
    "teamuitje": """
...aa...aa
..a..a.a..a
...aa.a.aa
.bbbbbabbbbbb
.bwbbbabbbbbb
.aaaaaaaaaaaa
.bbbbbabbbbbb
.bbbbbabbbbbb
.bbbbbabbbbbb
.bbbbbabbbbbb
.BBBBBaBBBBBB""",
    "winkelwagen": """
aaa
.aaa
..gggggggggggg
..gwgggggggggg
..gkkkkkkkkkgg
...gggggggggg
...gkkkkkkkgg
....ggggggggg
....g......g
...aaaaaaaaaa
....dd....dd""",

    # ---- mutations and transformations (accent v) ---------------------------------------------
    "de_headhunter": """
.....vvvv
....vvvvvv
...vwvvvvvv
...vvvvvvvv
...dddddddd
vvvvvvvvvvvvvv
VVVVVVVVVVVVVV
...dddddddd
...dppddppd
...dddddddd
....dddddd
.....dddd""",
    "derde_oog": """
.....vvvvv
...vvvvvvvvv
.vvvpppppppvvv
vvppppvvvpppvv
vpppvvkkkvvppv
vvppvvkkkvvpvv
.vvppvvvvvppv
..vvvpppppvv
....vvvvvvv""",
    "kieuwen": """
.....vvvvvvv
...vvvvvvvvvv
..vvvvvvvvvvvv
.vvpkvvVvVvVvv
vvvkkvvVvVvVvv
vvvvvvvVvVvVvv
.vvvvvvVvVvVvv
..vvvvvvvvvvvv
...vvvvvvvvvv
.....VVVVVVV""",
    "kristalhuid": """
......v
.....vvv
.....vwv...v
..v..vvv..vvv
.vvv.vvv..vvv
.vvv.vvv..vvv
.vvv.vvv.vvv
.vvvvvvvvvvv
gggggggggggggg
gggggggggggggg
GGGGGGGGGGGGGG""",
    "leegte_halo": """
....vvvvvv
..vvvvvvvvvv
.vvvddddddvvv
vvdd......ddvv
vvdd......ddvv
.vvvddddddvvv
..vvvvvvvvvv
....VVVVVV""",
    "onboarding_voltooid": """
......vv
....vvvvvv
..vvvvvvvvvv
vvvvwvvvvvvvvv
..vvvvvvvvvvvv
....vvvvvvvv.v
....dddddddd.v
....dddddddd.v
....dddddddvvv
............vv""",
    "oogjes_overal": """
....vvvvvv
..vvvvvvvvvv
.vvpppvvvvvvv
.vppkppvpppvv
vvpppppppkppv
vvvpppvvpppvvv
vvvvvvvvvvvvvv
vvvvvpppvvvvvv
.vvvppkppvvvv
.vvvvpppvvvvv
..vvvvvvvvvv
....VVVVVV""",
    "tentakelarm": """
..........vvv
.........vv.vv
.........v...v
..........vvvv
...........vv
...pppp....vv
..ppkkpp...vv
..ppkkpp..vvv
..vpppp.vvvvv
..vvvvvvvvvv
..vvvv
...vvvvv
....vvvvvv
.....VVVVVV""",
    "tweede_schaduw": """
....vvvvvv
...vvvvvvvv
..vvvvvvvvvv
..vvvppvvppv
..vvvpkvvpkv
..vvvvvvvvvv
..vvvvvvvvvv
.vvvvvvvvvvvv
vvvvvvvvvvvvvv
vvvvvvvvvvvvvv
vv.vv.vv.vv.vv""",
    "vliesvleugels": """
v............v
vv..........vv
vvv........vvv
vVvv......vvVv
vVvvv.vv.vvvVv
vVvvvvvvvvvvVv
vvVvvvvvvvvVvv
.vvVv.vv.vVvv
..vvv....vvv
...v......v""",

    # ---- familiars (accent y) -----------------------------------------------------------------
    "bureauventilator": """
....gggggg
...g..yy..g
..g...yy...g
..gyy.yy.yyg
..gyyywyyyyg
..g...yy...g
..g..yyyy..g
...g.yyyy.g
....gggggg
......dd
....dddddd
...DDDDDDD""",
    "debug_eend": """
....yyyyyy
...yyyyyyyy
...ykkkykkky
...ykpkykpky
...ykkkkkkky
...yyyoooyyy
....yyOOOyy
.....yyyyy
...yyyyyyyyy
..yyyyyyyyyyy
..yyyyyyyyyyy
...yyyyyyyyy
....YYYYYYY""",
    "snorkast": """
.eeeeeeeeee
.eweeeeeeee
.eyyyyyyyye
.eyyyyyyyye
.eeeeeeeeee
.eyyyyyyyye
.ekkkkkkkke
.ekkkeekkke
.eeeeeeeeee
.eeeeeeeeee
.eeeeeyyyee
.eeeeeyyyee
.EEEEEEEEEE""",
    "snort": """
..g........g
..g........g
..g........g
.yyyyyyyyyyyy
ywyyyyyyyyyyyy
yyykkyyyykkyyy
yyyykkyykkyyyy
yyyyyyyyyyyyyy
yydydydydyyyyy
YYYYYYYYYYYYYY""",

    # ---- passives (accent n) ------------------------------------------------------------------
    "beleidsmap": """
..nnnnnnnnnn
..nwnnnnnnnnp
..nnnnnnnnnnp
..nnnppppnnnp
..nnnppppnnnp
..nnnnnnnnnnp
..nnnnnnnnnnp
..nnnnnnnnnnp
..nnnnnnnnnnp
..nnnnnnnnnnp
..nnnnnnnnnnp
..NNNNNNNNNNk""",
    "borrow_checker": """
....gggggg
...gg....gg
...g......g
...g......g
..nnnnnnnnnn
..nwnnnnnnnn
..nnnnkknnnn
..nnnnkknnnn
..nnnnnknnnn
..nnnnnknnnn
..nnnnnnnnnn
..NNNNNNNNNN""",
    "bureaustoel": """
nnnnnnnnnnnnnn
nwnnnnnnnnnnnn
nnnnnnnnnnnnnn
NNNNNNNNNNNNNN
.bb........bb
.bb..bbbb..bb
.bb..bbbb..bb
.bb..BBBB..bb
.bb........bb
.bb........bb
dd..........dd
dd..........dd""",
    "container": """
nnnnnnnnnnnnnn
nwnnnnnnnnnnnn
nNnNnNnNnNnNnn
nNnNnNnNnNnNnn
nNnNnNnNnNnNnn
nNnNnNnNnNnNnn
nNnNnNnNnNnNnn
nnnnnnnnnnnnnn
NNNNNNNNNNNNNN""",
    "dienstjarenspeld": """
....yyyyyy
...yyyyyyyy
..yywyyyyyyy
..yyyyyyyyyy
..yyyyYYyyyy
..yyyyYYyyyy
..yyyyyyyyyy
...yyyyyyyy
....yyyyyy
....YY..YY
...YYY..YYY
...YY....YY""",
    "gel_polssteun": """
..nnnnnnnnnn
.nwnnnnnnnnnn
nnnnnnnnnnnnnn
nnnnnnnnnnnnnn
dnnnnnnnnnnnnd
ddddddddddddd
.DDDDDDDDDDD""",
    "hosts_bestand": """
nnnnnnnnnnnn
nngggggggnnn
nnggkgggnnnn
nngggggggnnn
nnnnnnnnnnnnn
nnnnnnnnnnnnn
nnppppppppnnn
nnpPPPPPPpnnn
nnppppppppnnn
nnpPPPPPPpnnn
nnppppppppnnn
NNNNNNNNNNNNN""",
    "hoverboard": """
nnnnnnnnnnnnnn
nwnnnnnnnnnnnn
NNNNNNNNNNNNNN
.dddd....dddd
dddddd..dddddd
ddggdd..ddggdd
dddddd..dddddd
.DDDD....DDDD""",
    "jachtakte": """
...gggggg
..nngkkgnnn
.nnnnnnnnnnn
.nppppppppnn
.nppPPPPPpnn
.nppppppppnn
.nppppkpppnn
.npppkkkppnn
.nppkkpkkpnn
.npppkkkppnn
.nppppkpppnn
.nppppppppnn
.NNNNNNNNNNN""",
    "jagershoed": """
.....bbbb
....bbbbbb
...bwbbbbbb
...bbbbbbbb
...nnnnnnnn
...nnnnnnnn
.bbbbbbbbbbbb
bbbbbbbbbbbbbb
.BBBBBBBBBBBB""",
    "kliktoetsenbord": """
.....nnnn
.....nnnn
..eeennnneee
.eweeeeeeeeeee
.eeeeeeeeeeeee
.eEEeEEeEEeEEe
.eeeeeeeeeeeee
.eEEeEEeEEnnne
.eeeeeeeeennne
.EEEEEEEEEEEEE""",
    "lam_wieltje": """
.......nnnnn
......nwnnnn
......nnnnnn
......nnnnn
......nnnnn
...nnnnnnnnn
...NNNNNNNNN
.......dd
.......dd
..dddddddddd
.dd...dd...dd
dd....dd....d
dd..........""",
    "lauwe_filterkoffie": """
...nnnnnnnn
..nnnnnnnnnn
..pffffffffp
..pwfffffffp
..pppppppppp
...nnnnnnnn
...nnnnnnnn
...nnnnnnnn
...pppppppp
....pppppp
....pppppp
....PPPPPP""",
    "lokaal_model": """
.eeeeeeeeeeee
.ewddddddddde
.ednnnnnnnnde
.ednnnnnnnnde
.ednnnnnnnnde
.ednnnnnnnnde
.eddddddddde
.eeeeeeeeeeee
.EEEEEEEEEEEE
....eeeee
..eeeeeeeee
..EEEEEEEEE""",
    "opgevoerde_nietmachine": """
.nnnnnnnn
nwnnnnnnnnnnn
nnnnnnnnnnnnnn
.NNNNNNNNNNNNN
..........k.k
...........k
..g.........g
.ggggggggggggg
.GGGGGGGGGGGGG""",
    "promotiebrief": """
...........pp
..........ppp
.........ppp
........pppP
.......pppP
......nnnP
.....nnnn
....pnnnn
...pppnn
..pppP.nn
.pppP...n
pppP
PPP""",
    "rol_netwerkkabel": """
..bbbbbbbbbb
.bbwbbbbbbbbb
.bbbbbbbbbbbb
..nnnnnnnnnn
..NNNNNNNNNN
..nnnnnnnnnn
..NNNNNNNNNN
..nnnnnnnnnn
..NNNNNNNNNN.n
.bbbbbbbbbbbb.n
.bbbbbbbbbbbbnn
..BBBBBBBBBB""",
    "rollerblades": """
...nnnn
...nwnn
...nnnn
...nnnnn
...nnnnnnn
...nnnnnnnnn
...nnnnnnnnnn
..pppppppppppp
..PPPPPPPPPPPP
..dd.dd.dd.dd
..dd.dd.dd.dd""",
    "verse_oorkussens": """
...gggggggg
..gg......gg
.gg........gg
.g..........g
ppp........ppp
pwpp......pppp
pnnp......pnnp
pnnp......pnnp
pnnp......pnnp
pppp......pppp
.pp........pp""",
    "vingerwijzer": """
.......nnn
pp.nnnnnnnnnnn
ppnnnnnnnnnnnn
ppnnnnnnNNNNNN
ppnnnnnnn
ppnnnnnnn
ppnnnnnnn
pp.nnnnn""",
}
ICONS.pop("stroompiek_unused")

# Other looks of an icon (theme.json `blink`): written next to it as icon-<name>-<look>.png.
LOOKS = {
    "tentakelarm": {
        "blink": ICONS["tentakelarm"].replace("..ppkkpp...vv\n..ppkkpp..vvv", "..pppppp...vv\n..kkkkkk..vvv"),
        "wide": ICONS["tentakelarm"].replace("...pppp....vv\n..ppkkpp...vv\n..ppkkpp..vvv\n..vpppp.vvvvv",
                                             "..pppppp...vv\n.ppppkpp...vv\n.pppkkkp..vvv\n..ppppp.vvvvv"),
    },
    "tweede_schaduw": {
        "blink": ICONS["tweede_schaduw"].replace("..vvvppvvppv\n..vvvpkvvpkv", "..vvvvvvvvvv\n..vvvkkvvkkv"),
        "wide": ICONS["tweede_schaduw"].replace("..vvvvvvvvvv\n..vvvppvvppv\n..vvvpkvvpkv\n..vvvvvvvvvv",
                                                "..vvppvvpppv\n..vpkppvpkpv\n..vppppvpppv\n..vvvvvvvvvv"),
    },
}
