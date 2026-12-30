"""What is held: 9 to 12 pixels large, its grip on the hand's point (wear.json `hands`: the
hand's middle, frame by frame), two pixels of fingers drawn over it there (`3`, `4`: the skin
steps all four heroes share), so it reads as held and not as floating by the hip.

From the side the drawing reaches forward from the grip. From the front and from behind the
fist is seen from before and the thing lies ON the fist, its middle on the hand's point, the
fingers over its middle (`front`: phase 1c, both reviewers: "mug, cup and cake hang beside the
fist"; on Hank's wide body the old drawing hung past the silhouette). Flat things (a binder, a
clipboard, a laptop) have their own cell seen from the side. From behind a held thing is drawn
behind the figure. From the side both hands' pieces are in front: facing right the left arm is
the far one and often behind the body, and a piece drawn behind there would not show at all
while the hero stands."""
from lib import G, moved, regrip

BEHIND = ["u"]


def held(key, cell, side=None, hand="right", front=None, **more):
    """A piece's three cells. `cell` has the grip at its left and reaches right: forward from
    the side. `front` (fill, x, y): where the fingers lie on it seen from the front and from
    behind (lib.regrip); the right hand is on the left of the screen from the front, so the
    drawing is mirrored there (and for the left hand from behind)."""
    s = cell if side is None else side
    f = cell if front is None else regrip(cell, *front)
    out = f.mirrored()
    d, u = (out, f) if hand == "right" else (f, out)
    return {"key": key, "behind": BEHIND, "rows": [{"s": s, "d": d, "u": u}], **more}


# ------------------------------------------------------------------ right hand
STAPLER = G("""
.ddddddddd.
dRRRRRRRRqd
drrrr33rrqd<
.qqqq34qqq.
.SSSSSSSSt.
.TTTTTTTT..
     ^
""")
RULER = G("""
.SS.
SsdT
SssT
SsdT
SssT
SsdT
SssT
SsdT
SssT
SsdT
SssT
33sT<
34dT
.sT.
 ^
""")
POINTER = G("""
.r.
rRr
.r.
.S.
.S.
.S.
.S.
.s.
.s.
.s.
.s.
.t.
33.<
34.
.d.
 ^
""")
BINDER = G("""
uaaaaaaaaU
uaPPPPaaaU
uaPddPaaaU
uaPPPPaaaU
uaaaaaaaaU
33aaaaaaaU<
34aaaaaaaU
uAaaaaaaaU
uaaaaaaaaU
uUUUUUUUUU
^
""")
BINDER_S = G("""
uaaU
uPaU
uPaU
uaaU
33aU<
34aU
uAaU
uaaU
uUUU
 ^
""")
CUTTER = G("""
.........SS
........SsT
.......SsT.
......SsT..
.....SsT...
....SsT....
...SsT.....
.33sT......<
.34T.......
666........
E6.........
  ^
""")
HANDSET = G("""
.RRRr.
RrrrrQ
RrrqQ.
.rq...
.33...<
.34...
.rq...
RrrqQ.
RrrrrQ
.qqqqd
....d.d
.....d.
  ^
""")
LASSO = G("""
...aaaaa...
..aA...aa..
.aA.....au.
.a.......u.
.a.......u.
.aa.....au.
..aa...uu..
...aauuu...
.....a.....
.....33....<
.....34....
      ^
""")
BADGEREEL = G("""
..ttt..
.tSSsT.
.tSdsT.
..33T..<
..34...
...t...
...t...
.PPPPP.
.PaaPP.
.PaaPP.
.PddPP.
.PPPPw.
   ^
""")
UMBRELLA = G("""
..S..
..S..
.LmM.
.LmM.
LmmMj
LmmMj
LmmMj
LmmMj
LmmMj
.LmM.
.LmM.
..d..
.33..<
.34..
..6..
..66.
  ^
""")
GOLFBROLLY = G("""
..S..
..S..
.RPq.
.RPq.
RrPrq
RrPrq
RrPrq
RrPrq
RrPrq
RrPrq
.RPq.
.RPq.
..d..
.33..<
.34..
..6..
..66.
  ^
""")
SWIVEL = G("""
.tttttttt.
tSssssssTt
tSssssssTT
33ssssssTT<
34ssssssTT
.TTTTTTTT.
....55....
.tttttttT.
....55....
.5..55..5.
d5..dd..5d
^
""")
CHARGER = G("""
.SSSSS..
SPPPPws.
SPPlPws.
33PPPws.<
34wwwws.
.sssss..
...5....
...5.55.
....5..5
^
""")
TRAVELMUG = G("""
.dddd.
dTTTTd
SSsstT
SSsstT
33sstT<
34sstT
SSsstT
SnnnnT
.sstt.
^
""")
PLANT = G("""
..m.L.m..
.mlmlmlm.
mlLmlmLlm
.mmlMlmm.
..mMmMm..
..nnnnn..
.33nnnN..<
.34nNNN..
..nNNN...
  ^
""")
CLIPBOARD = G("""
...ttt...
.6tSStT6.
6PPPPPPP7
6PdddddP7
6PPPPPPP7
33ddddPP7<
34PPPPPP7
6PdddPPP7
6PPPPPPP7
.6777777.
^
""")
CLIPBOARD_S = G("""
.t.
6P7
6P7
6P7
33.<
34.
6P7
6P7
.7.
^
""")
TAPEDISP = G("""
..YYYY....
.YyggyY...
tYg..gytT.
33ygggtTTS<
34tttttTTT
.TTTTTTTT.
^
""")
HOLEPUNCH = G("""
......ttt.
...tttSSSt
.ttSSSSst.
33ssssssTT<
34SSSSSSsT
.TTTTTTTT.
^
""")
NUMPAD = G("""
dddddddd
dPPdPPdP
dPPdPPdP
dddddddd
33PdPPdP<
34PdPPdP
dddddddd
dPPdPPPP
dPPdPPPP
dDDDDDDD
^
""")
NUMPAD_S = G("""
5P
5P
5d
33<
34
5d
5P
5P
5D
^
""")
SPLITKEYS = G("""
ddddd...ddddd
dPdPd...dPdPd
dPdPd555dPdPd
ddd33...ddddd<
dPd34...dPdPd
dDDDd...dDDDD
   ^
""")
TRAY = G("""
.SSSSSSSSSSSS.
33sssssssssstT<
34TTTTTTTTTTT.
^
""")
MONITORARM = G("""
tttttttttt
tDaaAaaaDT
tDaAaaaaDT
tDaaaaaaDT
tDDDDDDDDT
.TTTTTTTT.
....Ss....
....sS....
...33.....<
...34.....
....Ss....
   ^
""")
FLIPCHART = G("""
ttttttttt
tPPPPPPPT
tPrrrPPPT
tPPPPPPPT
tPaaaaPPT
tPPPPPPPT
tPyyPPPPT
tTTTTTTTT
...t.t...
..33..t..<
..34..t..
..t....t.
.t.....t.
  ^
""")
LAPTOP = G("""
dddddddddddd
dDaaaAaaaaDd
dDaaAaaaaaDd
dDaaaaaaaaDd
dDaaaaaaaaDd
dddddddddddd
33ssssssssstT<
34TTTTTTTTTT.
^
""")
LAPTOP_S = G("""
......t
.....tA
....ta.
...ta..
..ta...
33sssT.<
34TTT..
^
""")

# ------------------------------------------------------------------ left hand
TEACUP = G("""
.PPPPPP..
P666666PP
PP6666P.P
.33PPPPP.<
.34wwww..
PPPPPPPPw
.wwwwwww.
 ^
""")
MUG = G("""
.aaaaaa..
aA6666aaa
aAaaaau.a
33aaaau.a<
34aaaauu.
aAaaaau..
.uuuuu...
^
""")
PAPERPLANE = G("""
........PPP
.....PPPPPw
..PPPPPPPw.
PPPPPP33w..<
..wwPP34...
....wPw....
.....ww....
      ^
""")
DUCK = G("""
...yyyy..
..yYyy#oo
..yyyyoo.
.yyyyy...
yYyyyyyy.
yy33yyygy<
yy34yygg.
.yggggg..
  ^
""")
RUBBERBANDS = G("""
..rray..
.rayrayy
ryarryay
ay33ayra<
ra34yary
yaryarya
.yraray.
  ^
""")
TAPEROLL = G("""
..YYYYY..
.YyyyyyG.
YyyggyygG
Yyg..gygG
33g..gygG<
34yggyygG
.YyyyygG.
..gGGGG..
^
""")
STAPLEGUN = G("""
oooooooooon
oOOOOOOOOnN
onnnnnnnnnN
.SS.dd33...<
....dd34...
....ddn....
....NNN....
      ^
""")
CAKEPLATE = G("""
.....y.....
.....r.....
..IIIIIII..
.IiPiPiPih.
.I6666666h.
.i7777777h.<
PP33PPPPPPP
.w34wwwwww.
   ^
""")
CALENDAR = G("""
t.t.t.t.t
rrrrrrrrr
RrrrrrrrQ
PPPPPPPPP
PdPdPdPdP
33PPPPPPP<
34PdPrPdP
PPPPPPPPP
wwwwwwwww
^
""")
CALENDAR_S = G("""
.t.
rrQ
rrQ
PPw
PPw
33w<
34w
PPw
www
^
""")
LUNCHBOX = G("""
...tttt....
..t....t...
aaaaaaaaaaa
aAAAAAAAAAu
33aaaSaaaau<
34uuuuuuuuu
auuuuuuuuuU
.UUUUUUUUU.
^
""")
FOAMFINGER = G("""
..RR...
..Rr...
..Rr...
..Rr...
..Rr...
.RRrrr.
RRrrrrq
RrPPrrq
Rrrrrrq
Rrrrrqq
.33rqq.<
.34qq..
 ^
""")
LABELPRINTER = G("""
..PPPP...
..PddP...
.tttttt..
tSSPPSTT.
33SSSSTTT<
34SlSSTTT
tSSSSSTT.
.TTTTTT..
^
""")

PIECES = [
    held("stapler", STAPLER), held("ruler", RULER), held("pointer", POINTER),
    held("binder", BINDER, BINDER_S, front=("a", 4, 5)), held("cutter", CUTTER), held("handset", HANDSET),
    held("lasso", LASSO), held("badgereel", BADGEREEL), held("umbrella", UMBRELLA),
    held("golfbrolly", GOLFBROLLY), held("swivelchair", SWIVEL, front=("SsSs", 4, 3)), held("charger", CHARGER, front=("SPSw", 3, 3)),
    held("travelmug", TRAVELMUG, front=("S", 2, 4)), held("plant", PLANT, front=("n", 3, 6)), held("clipboard", CLIPBOARD, CLIPBOARD_S, front=("6P6P", 4, 5)),
    held("tapedispenser", TAPEDISP, front=("tY.t", 4, 3)), held("holepunch", HOLEPUNCH, front=("tstS", 4, 3)), held("numpad", NUMPAD, NUMPAD_S, front=("dPdP", 3, 4)),
    held("splitkeys", SPLITKEYS), held("tray", TRAY, front=("Ss.T", 6, 1)), held("monitorarm", MONITORARM),
    held("flipchart", FLIPCHART), held("laptop", LAPTOP, LAPTOP_S, front=("Ss.T", 5, 6)),
    held("teacup", TEACUP, hand="left", front=("PPww", 3, 3)), held("mug", MUG, hand="left", front=("aAaA", 2, 3)), held("paperplane", PAPERPLANE, hand="left"),
    held("duck", DUCK, hand="left", front=("y", 3, 5)),
    held("rubberbands", RUBBERBANDS, hand="left"), held("taperoll", TAPEROLL, hand="left", front=("YyYy", 3, 4)), held("staplegun", STAPLEGUN, hand="left"),
    held("cakeplate", CAKEPLATE, hand="left", front=("PPww", 4, 6)), held("calendar", CALENDAR, CALENDAR_S, hand="left", front=("P", 3, 5)),
    held("lunchbox", LUNCHBOX, hand="left", front=("aaau", 4, 4)),
    held("foamfinger", FOAMFINGER, hand="left", front=("rrrq", 2, 10)), held("labelprinter", LABELPRINTER, hand="left", front=("tStS", 3, 4)),
]
