"""What is held: one picture per piece, its grip on the hand's anchor (the hand's middle). From
behind a held thing is drawn behind the figure. From the side both hands' pieces are in front:
facing right the left arm is the far one and often behind the body, and a piece drawn behind
there would not show at all while the hero stands ("a wearable should show")."""
from lib import G, moved

LEFT = ["u"]
RIGHT = ["u"]


def held(key, cell, behind, dx=0, dy=0, **more):
    c = moved(cell, dx, dy) if dx or dy else cell
    return {"key": key, "behind": behind, "rows": [{"s": c, "d": c, "u": c}], **more}


# ------------------------------------------------------------------ right hand
STAPLER = G("""
.ddddddd.
dDrrrrrqd
.qrrrrqq.<
.SSSSSSt.
.dddddd..
   ^
""")
RULER = G("""
..S
.Ss
.sT
.Ss
.sT
.Ss
.sT
.Ss
.sT
.Ss
.sT<
.Ss
.tT
 ^
""")
POINTER = G("""
.r.
rRr
.S.
.S.
.S.
.s.
.s.
.s.
.s.
.t.
.t.
.d.<
.d.
.d.
 ^
""")
BINDER = G("""
uaaaaaau
uaPPPaaU
uaaaaaaU
uaaaaaaU<
uaaaaaaU
uSaaaaaU
uaaaaaaU
uUUUUUUU
   ^
""")
CUTTER = G("""
........S
.......Ss
......Ss.
.....Ss..
....Ss...
...Ss....
.6Ss.....
666t.....<
E6E......
.E.......
 ^
""")
HANDSET = G("""
.RRRr....
Rrrrrq...
Rrqq.....
.rq......<
.rq......
Rrqq.....
Rrrrrq.d.
.qqqq.d.d
.......d.
  ^
""")
LASSO = G("""
..aaaaa..
.a.....a.
a.......a
a.......a
.a.....a.
..aaaaa..
....u....
....u....<
....u....
    ^
""")
BADGEREEL = G("""
.ddd.
d5S5d<
.ddd.
..t..
..t..
.PPP.
.PaP.
.PPP.
  ^
""")
UMBRELLA = G("""
.d.
.d.
dDd
dDd
dDd
dDd
dDd
dDd
dDd
.d.
.6.<
.6.
.66
 ^
""")
GOLFBROLLY = G("""
.d.
.d.
rPr
rPr
rPr
rPr
rPr
rPr
rPr
rPr
.d.
.6.<
.6.
.66
 ^
""")
SWIVEL = G("""
.tttttt.
tSssssTt
tssssstT
tsssssTT
.TTTTTT.
...55...<
.tttttT.
...55...
.5.55.5.
d..dd..d
   ^
""")
CHARGER = G("""
.SSS.
SPPPs<
SPPws
.sss.
..5..
..5.5
...5.
  ^
""")
TRAVELMUG = G("""
.ddd.
dtttd
SsstT<
SsstT
SsstT
.sst.
  ^
""")
PLANT = G("""
.m.l.m.
mlmmlmm
.mmMmm.
..nnn..<
..nNN..
..NNN..
   ^
""")
CLIPBOARD = G("""
..ttt..
6PPPPP6
6PdddP6
6PPPPP6<
6PddPP6
6PPPPP6
6666666
   ^
""")
TAPEDISP = G("""
.ttt....
tYYYtt..
tYgYttT.<
tttttTTS
.TTTTTT.
   ^
""")
HOLEPUNCH = G("""
.....tt.
..tttSSt
ttSSSSt.<
dSsssssT
.TTTTTT.
   ^
""")
NUMPAD = G("""
dddddd
dPdPdP
dddddd<
dPdPdP
dddddd
dPdPPP
dddddd
  ^
""")
SPLITKEYS = G("""
ddddd.ddddd
dPdPd.dPdPd
ddddd.ddddd<
dPdPd.dPdPd
ddddd.ddddd
     ^
""")
TRAY = G("""
.SSSSSSSSSS.
StttttttttsT<
.TTTTTTTTTT.
     ^
""")
MONITORARM = G("""
ttttttt
tDaDADt
tDaaDDt
tTTTTTT
...S...
...Ss..<
....s..
...sT..
   ^
""")
FLIPCHART = G("""
ttttttt
tPPPPPt
tPrrPPt
tPPPPPt
tPaaaPt
tPPPPPt<
ttttttt
..t.t..
.t...t.
   ^
""")
LAPTOP = G("""
dddddddddd
d5aaAaaa5d
d5aaaAaa5d
d5aaaaaa5d<
dddddddddd
SsssssssstT
.TTTTTTTTT.
    ^
""")

# ------------------------------------------------------------------ left hand
TEACUP = G("""
.PPPPP..
PP666PPP
.PPPPP.P<
.PwwwPP.
..www...
   ^
""")
MUG = G("""
aaaaa..
a666aaa
aaaau.a<
aaaauu.
uuuuu..
  ^
""")
PAPERPLANE = G("""
......PP
....PPPw
..PPPPw.
PPPPPw..<
..wwPw..
....ww..
   ^
""")
DUCK = G("""
..yyy..
.yy#yoo
.yyyy..
yYyyyy.<
yyyygy.
.gggg..
   ^
""")
RUBBERBANDS = G("""
.rr.aa.
r..ra.a
r.yyy.a<
.ry.ya.
..yyy..
   ^
""")
TAPEROLL = G("""
.YYYY.
Yyyyyg
Yy..yg<
Yy..yg
YyyyyG
.gggG.
  ^
""")
STAPLEGUN = G("""
ooooooon
onnnnnnN
.Sdd....<
.dd.....
.dd.....
 ^
""")
CAKEPLATE = G("""
....y....
....r....
.IIIIIII.
.iPiPiPh.
.6666667.<
PPPPPPPPP
.wwwwwww.
    ^
""")
CALENDAR = G("""
rrrrrrr
PPPPPPP
PdPdPdP
PPPPPPP<
PdPrPdP
wwwwwww
   ^
""")
LUNCHBOX = G("""
..ttt...
aaaaaaaa
aAAAAAAu
aaaaaaau<
auuuuuuu
uuuuuuuU
   ^
""")
FOAMFINGER = G("""
..rr..
..rR..
..rr..
..rr..
rrrrr.
rRrrrq
rrrrrq<
rrrrqq
.qqqq.
  ^
""")
LABELPRINTER = G("""
.PPP...
.PdP...
tttttt.
tSPSSTT<
tSSSSTT
tTTTTT.
  ^
""")

PIECES = [
    held("stapler", STAPLER, RIGHT, 2, 0), held("ruler", RULER, RIGHT), held("pointer", POINTER, RIGHT),
    held("binder", BINDER, RIGHT, 0, 2), held("cutter", CUTTER, RIGHT), held("handset", HANDSET, RIGHT),
    held("lasso", LASSO, RIGHT), held("badgereel", BADGEREEL, RIGHT, 0, 2), held("umbrella", UMBRELLA, RIGHT),
    held("golfbrolly", GOLFBROLLY, RIGHT), held("swivelchair", SWIVEL, RIGHT), held("charger", CHARGER, RIGHT, 0, 1),
    held("travelmug", TRAVELMUG, RIGHT), held("plant", PLANT, RIGHT), held("clipboard", CLIPBOARD, RIGHT, 0, 1),
    held("tapedispenser", TAPEDISP, RIGHT), held("holepunch", HOLEPUNCH, RIGHT), held("numpad", NUMPAD, RIGHT, 0, 1),
    held("splitkeys", SPLITKEYS, RIGHT), held("tray", TRAY, RIGHT), held("monitorarm", MONITORARM, RIGHT),
    held("flipchart", FLIPCHART, RIGHT), held("laptop", LAPTOP, RIGHT),
    held("teacup", TEACUP, LEFT), held("mug", MUG, LEFT), held("paperplane", PAPERPLANE, LEFT), held("duck", DUCK, LEFT),
    held("rubberbands", RUBBERBANDS, LEFT), held("taperoll", TAPEROLL, LEFT), held("staplegun", STAPLEGUN, LEFT, 2, 0),
    held("cakeplate", CAKEPLATE, LEFT), held("calendar", CALENDAR, LEFT), held("lunchbox", LUNCHBOX, LEFT, 0, 2),
    held("foamfinger", FOAMFINGER, LEFT), held("labelprinter", LABELPRINTER, LEFT),
]
