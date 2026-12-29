"""What hangs round the neck, lies on the chest, rides on the back or under the feet.
The neck's anchor is the collar's middle; from the side the chest's front lies 4 to 8 pixels
before it, by hero (NECK_S nudges the side view to each chest)."""
from lib import G, lean, moved, quarter, stroke, turned
from pieces_start import side_board

# (the side view is drawn for a chest 7 pixels before the collar's middle: Mike's)
NECK_S = {"sysadmin": {"s": [1, 0]}, "hotdesker": {"s": [-3, 0]}, "vera": {"s": [-2, 0]}}


# The cap across zones (wear.gd `slot`, `rank`; phase 1c, both reviewers: "strap, badge, held
# item and back item merge into small patches"): on the chest one of these shows, in this order:
# what hangs from the neck (1), the pod bandolier (2), the strap or collar of what is carried on
# the back (3), the coffee stain (4). On the back one: the back zone's own piece (1), the
# carried Five-Kilo Keyboard (2), then a mutation's wings (3), tentacle (4), crystals (5).
def neck(key, s, d, u=None, **more):
    return {"key": key, "slot": "chest", "rank": 1, "nudge": NECK_S, "rows": [{"s": s, "d": d, "u": u}], **more}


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

# The coffee stain on the shirt: a dark blot with a drip (no outline: it is in the cloth).
STAIN = {"key": "stain", "slot": "chest", "rank": 4, "nudge": NECK_S, "rows": [{
    "s": moved(G("""
    677
    787
    678
    .7.
    .7.
    """, outline=False), 5, 3),
    "d": moved(G("""
    .6776.
    678876
    787787
    .7876.
    ..7.7.
    ..7...
    """, outline=False), 3, 3),
    "u": None,
}]}

# ------------------------------------------------------------------ on the back
# Seen from the side a pack is behind the figure and shows past the back; from the front it is
# hidden but for what stands out over the shoulders; from behind it is in front.
BACK = ["s", "d"]
# From the side what is on the back reaches in under the torso (it is drawn behind it), so no
# floor shows between the two; Hank's and Mike's backs lie further out from the anchor.
BACK_S = {"sysadmin": {"s": [-3, 0]}, "eerstelijns": {"s": [-1, 0]}}

# Two shoulder straps on the chest (a pack on the back seen from the front and the side), and
# one strap across it (what is slung over one shoulder). Letters: the strap's light and shade.
def straps(light: str, shade: str) -> dict:
    return {"s": G(f"""
    .{light}{shade}
    .{light}{shade}
    .{light}{shade}
    .{light}{shade}<
    .{light}{shade}
    .{light}{shade}
    {light}{shade}.
     ^
    """), "d": G(f"""
    {light}{shade}......{light}{shade}
    {light}{shade}......{light}{shade}
    {light}{shade}......{light}{shade}
    {light}{shade}......{light}{shade}<
    {light}{shade}......{light}{shade}
    {light}{shade}......{light}{shade}
    .{shade}......{shade}.
         ^
    """), "u": None}


def sling(letters: str) -> dict:
    return {"s": stroke(10, 14, [(1, 0), (8, 11)], letters, (3, 6)), "d": stroke(16, 16, [(14, 0), (1, 13)], letters, (8, 7)), "u": None}


STRAP = [{"row": 1, "anchor": "torso", "behind": [], "slot": "chest", "rank": 3}]

# The mechanical keyboard: dark, its caps lit in colours, a pale rim on its top-left edge.
# Upright on the back over one shoulder (as the Five-Kilo Keyboard, the other way round), slung
# on a strap.
MECH = G("""
ttttttttttttttttttttttT
t5r5o5y5l5c5a5x5p5r5o5d
t555555555555555555555d<
t5y5l5c5a5x5p5r5o5y5l5d
t555555555555555555555d
t5c5a5x5ppppp5r5o5y5l5d
TddddddddddddddddddddDD
          ^
""")
MECH_UP = quarter(MECH, 1)
# (from the side: the dark top face, its caps slate with one lit cap per row in turn, not a
# rainbow strip; the case's edge and the top's corner as the Five-Kilo Keyboard's)
MECH_LIT = "cpyalx"
MECH_EDGE = side_board(5, lambda i: ("T" + MECH_LIT[i % 6] + "T") if i % 2 == 0 else (MECH_LIT[i % 6] + "TT"), "t", "5dD", "t5")
MECHKEYS = {"key": "mechkeys", "slot": "back", "rank": 1, "nudge": BACK_S, "anchor": "back", "behind": BACK, "also": STRAP, "rows": [{
    "s": moved(lean(MECH_EDGE, 8, -1), -3, -1), "d": moved(lean(MECH_UP, 3, -1), -9, -8), "u": moved(lean(MECH_UP, 3, 1), 7, -4)},
    {k: (None if c is None else c.mirrored()) for k, c in sling("5d").items()}]}

# The clicky keyboard: small, beige, worn level across the back; its ends show past the body
# from the front, its straps over both shoulders.
BEIGE = G("""
PBBBBBBBBBBBBBBBBBBBBBBBBb
BPPePPePPePPePPePPePPePPee
Beeeeeeeeeeeeeeeeeeeeeeeee<
BPePPePPPPPPPPPPPePPePPePe
bEEEEEEEEEEEEEEEEEEEEEEEEE
            ^
""")
# (from the side: level across the back, its top face with two rows of caps, the case's front
# edge under it)
BEIGE_EDGE = G("""
.PPePPe.
PBePPePb
PPePPeBb<
BBBBBBBe
bbbbbbbE
.eeeeeE.
   ^
""")
BEIGEKEYS = {"key": "beigekeys", "slot": "back", "rank": 1, "nudge": BACK_S, "anchor": "back", "behind": BACK, "also": STRAP, "rows": [{
    "s": moved(BEIGE_EDGE, -6, 4), "d": moved(BEIGE, 0, 5), "u": moved(BEIGE, 0, 6)}, straps("b", "e")]}

# The shredder as a blunderbuss: a wooden stock, a steel barrel that flares, slung on a strap.
BLUNDER = G("""
.....................SS
66f..............sssSSs
6ffffssssssssssssttttSt<
.66ffttttttttttttTTTTtT
..66.................TT
          ^
""")
BLUNDERBUSS = {"key": "blunderbuss", "slot": "back", "rank": 1, "nudge": BACK_S, "anchor": "back", "behind": BACK, "also": STRAP, "rows": [{
    "s": moved(turned(BLUNDER, -75), -2, -2), "d": moved(turned(BLUNDER, -55), 8, -12), "u": moved(turned(BLUNDER, -125), -2, 0)},
    sling("67")]}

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
# From the front and the side the cape hangs behind: its collar lies over the shoulders, a gold
# clasp at the throat, and it is wide enough at the hem to show on both sides of the legs.
CAPE_D = G("""
....qrrrrrrrrrq....<
...qrrRrrrrrrrrq...
...rrRrrrrrrrrrq...
..qrrRrrrrrrrrrrq..
..qrrrrrrrrrrrrrq..
..rrRrrrrrrrrrrrq..
.qrrRrrrrrrrrrrqqq.
.qrrrrrrrrrrrrrqqq.
.qrrRrrrrrrrrrrqqq.
.rrrRrrrrrrrrrqqqq.
qrrrrrrrrrrrrrqqqqQ
qrrRrrrrrrrrrrqqqqQ
qrrRrrrrrrrrrqqqqqQ
qrrrrrrrrrrrrqqqqqQ
qrrrrrrrrrrrrqqqqqQ
qrrRrrrrrrrrqqqqqQQ
qrrRrrrrrrrrqqqqqQQ
qrrrrrrrrrrqqqqqqQQ
qrrrrrrrrrrqqqqqqQQ
qrrrrrrrrrqqqqqqQQQ
qrrrrqrrrrqqqqqQQQQ
.qrrq.qrrq.qqqQQQQ.
         ^
""")
COLLAR = {"s": G("""
qrr_
.rRy<
..rq
  ^
"""), "d": G("""
qrrr_____rrrq<
.qrRr_y_rRrq.
...qrygrq....
      ^
"""), "u": None}
CAPE = {"key": "cape", "slot": "back", "rank": 1, "anchor": "neck", "behind": BACK, "also": [{"row": 1, "anchor": "neck", "behind": [], "slot": "chest", "rank": 3}], "rows": [{
    "s": moved(CAPE_S, -4, 1), "d": moved(CAPE_D, 0, 1), "u": moved(CAPE_U, 0, 1)}, COLLAR]}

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
TOWEL = {"key": "towel", "slot": "back", "rank": 1, "anchor": "neck", "rows": [{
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
.PP...
.Pd...
SSSSSS
SssssT<
SsttsT
SssssT
.TTTT.
  ^
""")
# (from the front the pack is wider than the body: its sides show past the arms, the sheet over
# the shoulder, the straps on the chest)
PRINTER_D = G("""
..........PPPPPP........
..........PddddP........
.SSSSSSSSSSSSSSSSSSSSSS.
SsssssssssssssssssssssTT<
SsstttttttttttttttttsstT
SsssssssssssssssssslssTT
SsssssssssssssssssssssTT
.TTTTTTTTTTTTTTTTTTTTTT.
           ^
""")
PRINTERPACK = {"key": "printerpack", "slot": "back", "rank": 1, "nudge": BACK_S, "anchor": "back", "behind": BACK, "also": STRAP, "rows": [{
    "s": moved(PRINTER_S, -3, 1), "d": moved(PRINTER_D, 0, 0), "u": moved(PRINTER_U, 0, 2)}, straps("s", "T")]}

# The container: an orange shipping box strapped to the back.
BOX_U = G("""
oooooooooooo
oOnOnOnOnOnn
oOnOnOnOnOnn<
oOnOnOnOnOnn
oOnOnOnOnOnn
oOnOnOnOnOnN
nnnnnnnnnnNN
     ^
""")
# (from the side a pack reaches in under the figure, so no gap shows behind a slim back)
BOX_S = G("""
oooooo
oOnOnn
oOnOnn<
oOnOnn
oOnOnn
oOnOnN
nnnnNN
  ^
""")
BOX_D = G("""
oooooooooooooooooooooooo
oOnOnOnOnOnOnOnOnOnOnOnn
oOnOnOnOnOnOnOnOnOnOnOnn<
oOnOnOnOnOnOnOnOnOnOnOnn
oOnOnOnOnOnOnOnOnOnOnOnn
oOnOnOnOnOnOnOnOnOnOnOnN
oOnOnOnOnOnOnOnOnOnOnOnN
nnnnnnnnnnnnnnnnnnnnnnNN
           ^
""")
CONTAINERPACK = {"key": "containerpack", "slot": "back", "rank": 1, "nudge": BACK_S, "anchor": "back", "behind": BACK, "also": STRAP, "rows": [{
    "s": moved(BOX_S, -3, 1), "d": moved(BOX_D, 0, 0), "u": moved(BOX_U, 0, 2)}, straps("o", "n")]}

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
PODBANDOLIER = {"key": "podbandolier", "slot": "chest", "rank": 2, "anchor": "torso", "rows": [{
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
