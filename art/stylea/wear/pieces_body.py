"""What hangs round the neck, lies on the chest, rides on the back or under the feet.
The neck's anchor is the collar's middle; from the side the chest's front lies 4 to 8 pixels
before it, by hero (NECK_S nudges the side view to each chest)."""
from lib import G, moved, turned

# (the side view is drawn for a chest 7 pixels before the collar's middle: Mike's)
NECK_S = {"sysadmin": {"s": [1, 0]}, "hotdesker": {"s": [-3, 0]}, "vera": {"s": [-2, 0]}}


def neck(key, s, d, u=None, **more):
    return {"key": key, "nudge": NECK_S, "rows": [{"s": s, "d": d, "u": u}], **more}


# The tie: red, the knot on the collar.
TIE = neck("tie", G("""
_.....rq<
......rr
......Rr
......rq
......rq
......rq
......q.
^
"""), G("""
_qrq_<
..r..
.rRr.
.rrq.
.rrq.
.rrq.
.rrq.
..q..
  ^
"""))

# The network cable: a blue loop round the neck, both plugs hanging.
CABLE = neck("cable", G("""
_..aaaa<
.....au
.....au
.....au
.....SS
^
"""), G("""
a_____a<
ua...au
.ua.au.
.ua.au.
.ua.au.
.SS.SS.
   ^
"""), G("""
_uaaaaau_<
    ^
"""))

# The pass on its lanyard.
BADGE = neck("badge", G("""
_....aa<
......a
......a
.....PP
.....Pa
.....PP
^
"""), G("""
a_____a<
.a...a.
..a.a..
...a...
.PPPPP.
.PaaPP.
.PaaPP.
.PPPPP.
   ^
"""), G("""
_aaaaaaa_<
    ^
"""))

# A lanyard full of passes: three cards fanned out.
BADGES = neck("badges", G("""
_....rr<
......r
......r
.....PP
.....Py
.....aP
.....PP
^
"""), G("""
r_______r<
.r.....r.
..r...r..
...r.r...
.PPPyyPPP
.PaPyyPrP
.PPPyyPPP
..PP..PP.
    ^
"""), G("""
_rrrrrrr_<
    ^
"""))

# The medal (the gel wrist rest's prize): a blue ribbon, a gold disc.
MEDAL = neck("medal", G("""
_....aa<
......u
......a
.....Yy
.....yg
^
"""), G("""
a_____a<
ua...au
.ua.au.
..uau..
..YyY..
..yyg..
..ygg..
   ^
"""), G("""
_uaaaaau_<
    ^
"""))

# The receipt roll: a paper strip round the neck, one end hanging long.
RECEIPT = neck("receipt", G("""
_...PPP<
.....Pw
.....Pt
.....Pw
.....Pt
.....Pw
.....Pw
^
"""), G("""
PP____PP<
.PPPPPP.
.Ptt.wP.
.PP.....
.Pt.....
.PP.....
.Pt.....
.Pw.....
   ^
"""), G("""
_PPPPPPP_<
    ^
"""))

# The padlock (the borrow checker) on a chain.
PADLOCK = neck("padlock", G("""
_....tt<
......t
.....tS
.....yy
.....yg
.....gg
^
"""), G("""
t_____t<
.t...t.
..t.t..
..StS..
.yyyyg.
.yy#yg.
.ygggG.
   ^
"""), G("""
_ttttttt_<
    ^
"""))

# Spaghetti code: a tangle of coloured wires over the shoulders.
SPAGHETTI = neck("spaghetti", G("""
_.ryr.a<
..a.yra
....ary
.....ya
.....r.
^
"""), G("""
ry_____ar<
.ary.yra.
.r.yay.y.
.a.r.a.r.
...a...y.
    ^
"""), G("""
_ryarayr_<
.a..y..a.
    ^
"""))

# Hold music: headphones round the neck.
NECKPHONES = neck("neckphones", G("""
_..5555<
.d5t5d.
.d555d.
..ddd..
^
"""), G("""
.55_____55.<
5t55...55t5
5555555555d
.ddd...ddd.
     ^
"""), G("""
_55555555_<
.d5555dd.
    ^
"""))

# The coffee stain on the shirt (no outline: it is in the cloth).
STAIN = {"key": "stain", "nudge": NECK_S, "rows": [{
    "s": moved(G("67\n66\n.6", outline=False), 4, 0),
    "d": moved(G(".66.\n6667\n.676\n..6.", outline=False), 3, 1),
    "u": None,
}]}

# ------------------------------------------------------------------ on the back
# Seen from the side a pack is behind the figure and shows past the back; from the front it is
# hidden but for what stands out over the shoulders; from behind it is in front.
BACK = ["s", "d"]

# The mechanical keyboard: dark, its caps lit in colours.
MECH = G("""
5555555555555555555555
5rdodydldcdadxdpdrdod5
5dddddddddddddddddddd5<
5dydldcdadxdpdrdodydD5
5DDDDDDDDDDDDDDDDDDDDD
          ^
""")
MECH_EDGE = G("""
r5d
o5d
y5d
l5d
c5d<
a5d
x5d
p5d
r5d
o5d
y5d
l5d
c5D
 ^
""")
MECHKEYS = {"key": "mechkeys", "anchor": "back", "behind": BACK, "rows": [{
    "s": moved(MECH_EDGE, -7, -2), "d": moved(turned(MECH, 55), -8, -12), "u": moved(turned(MECH, -55), 2, 0)}]}

# The clicky keyboard: small, beige, worn level across the back.
BEIGE = G("""
BBBBBBBBBBBBBBBBBBBb
BPePPePPePPePPePPePe
Bbbbbbbbbbbbbbbbbbbe<
BPPePPPPPPPPePPePPee
beeeeeeeeeeeeeeeeeeE
         ^
""")
BEIGE_EDGE = G("""
PBe
eBe
PBe<
PBe
eBe
PBe
PBe
ebe
 ^
""")
BEIGEKEYS = {"key": "beigekeys", "anchor": "back", "behind": BACK, "rows": [{
    "s": moved(BEIGE_EDGE, -7, 4), "d": None, "u": moved(BEIGE, 0, 6)}]}

# The shredder as a blunderbuss: a wooden stock, a steel barrel that flares.
BLUNDER = G("""
.....................SS
66f..............sssSSs
6ffffssssssssssssttttSt<
.66ffttttttttttttTTTTtT
..66.................TT
          ^
""")
BLUNDERBUSS = {"key": "blunderbuss", "anchor": "back", "behind": BACK, "rows": [{
    "s": moved(turned(BLUNDER, -75), -6, -2), "d": moved(turned(BLUNDER, -55), 8, -12), "u": moved(turned(BLUNDER, -125), -2, 0)}]}

# The cape: red, from the shoulders to the knees.
CAPE_U = G("""
...qrrrrrrrq...<
..qrrRrrrrrrq..
..rrRrrrrrrrq..
.qrrRrrrrrrrrq.
.qrrrrrrrrrrrq.
.rrRrrrrrrrrrq.
.rrRrrrrrrrrqq.
.rrrrrrrrrrrqq.
qrrRrrrrrrrrqqq
qrrrrrrrrrrrqqq
qrrrrrrrrrrqqqQ
qrrrrrrrrrqqqqQ
qrrrrrrrrrqqqqQ
qrrRrrrrrrqqqqQ
qrrRrrrrrrqqqqQ
qrrrrrrrrrqqqqQ
qrrrrrrrrrqqqqQ
qrrrrrrrrqqqqqQ
qrrrrrrrrqqqqQQ
qrrrrqrrrqqqqQQ
.qrrq.qrrqqqQQ.
..qq...qq.QQQ..
       ^
""")
CAPE_S = G("""
..qr<
.qrr
.rRr
.rRr
qrRr
qrrr
rrrr
rRrr
rRrq
rrrq
rrqq
rrqq
rqqQ
rrqQ
rrqQ
rrqQ
rqqQ
rqqQ
rqqQ
qqQ.
.Q..
   ^
""")
CAPE = {"key": "cape", "anchor": "neck", "behind": BACK, "rows": [{
    "s": moved(CAPE_S, -6, 1), "d": moved(CAPE_U, 0, 1), "u": moved(CAPE_U, 0, 1)}]}

# The towel (the four-day week): over one shoulder.
TOWEL_U = G("""
AAAAAA<
APAPAa
AAAAAa
PPPPPw
AAAAAa
AAAAaa
aaaaau
  ^
""")
TOWEL = {"key": "towel", "anchor": "neck", "rows": [{
    "s": moved(G("AA\nAa\nPw\nAa\nAa\nau"), -1, 2), "d": moved(TOWEL_U, 7, 1), "u": moved(TOWEL_U, -7, 1)}]}

# The printer queue: a small printer on the back, a sheet coming out.
PRINTER_U = G("""
...PPPPPP...
...PddddP...
.SSSSSSSSSS.
SsssssssssTT<
SsstttttsstT
SsssssslssTT
.TTTTTTTTTT.
     ^
""")
PRINTER_S = G("""
.PP.
.Pd.
SSSS
SssT<
SstT
SssT
.TT.
  ^
""")
PRINTERPACK = {"key": "printerpack", "anchor": "back", "behind": BACK, "rows": [{
    "s": moved(PRINTER_S, -7, 1), "d": moved(PRINTER_U, 0, -14), "u": moved(PRINTER_U, 0, 2)}]}

# The container: a blue shipping box strapped to the back.
BOX_U = G("""
aaaaaaaaaaaa
aAuAuAuAuAuu
aAuAuAuAuAuu<
aAuAuAuAuAuu
aAuAuAuAuAuu
aAuAuAuAuAuU
uuuuuuuuuuUU
     ^
""")
BOX_S = G("""
aaaa
aAuu
aAuu<
aAuu
aAuu
aAuU
uuUU
  ^
""")
CONTAINERPACK = {"key": "containerpack", "anchor": "back", "behind": BACK, "rows": [{
    "s": moved(BOX_S, -7, 1), "d": moved(BOX_U, 0, -13), "u": moved(BOX_U, 0, 2)}]}

# Coffee pods on a bandolier: a strap from shoulder to hip, a pod every few pixels.
STRAP_D = G("""
6.............
.6o...........
..66..........
...6y6........
....666.......
......6r6.....<
.......666....
.........6o6..
..........66..
............6.
      ^
""")
PODBANDOLIER = {"key": "podbandolier", "anchor": "torso", "rows": [{
    "s": moved(G("6o\n66\n.6\n.y\n.6\n.6r\n..6"), 2, 0), "d": STRAP_D, "u": "~d"}]}

# ------------------------------------------------------------------ under the feet
# The hoverboard: a board that floats under the soles, a cyan glow below it. It lies on the
# figure's foot point, not on the walking feet.
BOARD = G("""
.ddddddddddddddddddddddd.
d5tttttttttttttttttttt55d<
.dddddddddddddddddddddd..
..cCc..............cCc...
            ^
""")
BOARD_D = G("""
.ddddddddddddddddd.
d5ttttttttttttttt5d<
.ddddddddddddddddd.
..cCc.......cCc...
         ^
""")
HOVERBOARD = {"key": "board", "anchor": "foot", "behind": ["s", "d", "u"], "rows": [{"s": BOARD, "d": BOARD_D, "u": BOARD_D}]}

PIECES = [TIE, CABLE, BADGE, BADGES, MEDAL, RECEIPT, PADLOCK, SPAGHETTI, NECKPHONES, STAIN,
          MECHKEYS, BEIGEKEYS, BLUNDERBUSS, CAPE, TOWEL, PRINTERPACK, CONTAINERPACK, PODBANDOLIER, HOVERBOARD]
