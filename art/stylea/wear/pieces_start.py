"""What the four characters start a run with (theme.json `characters` `start`), and so what a
floor-1 run shows most: Hank's Five-Kilo Keyboard, the headset, the stress ball, Vera's patch
cable. (Jonathan's sneakers recolour his shoes: pieces_sheet.py.)"""
from lib import G, lean, moved, quarter, regrip, stroke

# ---------------------------------------------------------------- the Five-Kilo Keyboard
# An old beige board, three clear rows of pale caps, flat ends. Carried upright on the back over
# one shoulder (the same shoulder in every frame: wear.gd does not mirror a piece in the front
# and back rows), a strap across the chest; in the blow's columns it is in the hands: over the
# head in the windup (column 10), swung down in front after it (11, 12).
KEYS = G("""
PBBBBBBBBBBBBBBBBBBBBBBBBBBBBb
BPPePPePPePPePPePPePPePPePPePe
Beeeeeeeeeeeeeeeeeeeeeeeeeeeee
BPePPePPePPePPePPePPePPePPePPe<
Beeeeeeeeeeeeeeeeeeeeeeeeeeeee
BPPePPePPPPPPPPPPPePPePPePPePe
bEEEEEEEEEEEEEEEEEEEEEEEEEEEEE
              ^
""")
UPRIGHT = quarter(KEYS, 1)
# Seen on its edge (from the side, on the back): the case, the caps standing out behind.
EDGE = G("""
PBbe
PBbe
eBbe
PBbe
PBbe
eBbe
PBbe
PBbe
eBbe<
PBbe
PBbe
eBbe
PBbe
PBbe
eBbe
PBbe
PBbe
eBbe
PBbe
PBbe
eBbe
PBbe
PBbe
ebbE
  ^
""")
# The strap, seen on the chest: from the shoulder the board hangs on to the other hip.
STRAP_D = stroke(16, 16, [(14, 0), (1, 13)], "67", (8, 7))
STRAP_S = stroke(10, 14, [(1, 0), (8, 11)], "67", (3, 6))
KEYBOARD = {
    "key": "keyboard", "anchor": "back", "behind": ["s", "d"],
    "nudge": {"sysadmin": {"s": [-3, 0]}, "eerstelijns": {"s": [-1, 0]}},
    "rows": [
        # carried: upright on the back, leaning out over the shoulder
        {"s": moved(lean(EDGE, 8, -1), -4, -3), "d": moved(lean(UPRIGHT, 3, 1), 9, -9), "u": moved(lean(UPRIGHT, 3, -1), -7, -5)},
        # in both hands, level (the windup over the head; from the front and from behind the blow too)
        {"s": KEYS, "d": KEYS, "u": KEYS},
        # the blow seen from the side: held at its end, reaching forward
        {"s": moved(KEYS, 10, 0), "d": moved(KEYS, 0, 2), "u": moved(KEYS, 0, 2)},
        # the strap over the chest
        {"s": STRAP_S, "d": STRAP_D, "u": None},
    ],
    "at": {
        10: {"row": 1, "anchor": ["left_hand", "right_hand"], "behind": []},
        11: {"row": 2, "anchor": ["left_hand", "right_hand"], "behind": ["u"]},
        12: {"row": 2, "anchor": ["left_hand", "right_hand"], "behind": ["u"]},
    },
    "also": [{"row": 3, "anchor": "torso", "behind": []}],
}

# ---------------------------------------------------------------- the headset
# A slate band over the head (a lighter rim on its top-left edge, so it shows on a dark room),
# a cup on each ear with an amber ring, a boom to the mouth with a cyan tip. It sits on the
# eyes' anchor (the ears are level with the eyes); Mike's own sheet has his headset drawn in.
HEADSET = {
    "key": "headset", "anchor": "eyes", "baked": ["eerstelijns"],
    "rows": [{
        "s": G("""
        ....sstT...
        ...sT..TT..
        ...T....T..
        ..sT.......
        ..tT.......
        ..tT.......
        ..tT.......
        ..tT.......
        .sttT......
        sTooT......
        sTodT......<
        sTooT......
        tT55T......
        .TTT5......
        ..T5.5.....
        .....5.....
        ......55tc.
        ........cC.
                 ^
        """),
        "d": G("""
        ........sssstTTTT........
        ......sstttttTTTT5T......
        ....sstT.........TT5.....
        ...stT.............T5....
        ..sT................T5...
        ..sT................T5...
        ..tT................T5...
        ..tT................T5...
        .stT................TT5..
        sToT................To5T.
        sToT................ToT5.<
        sToT................ToT5.
        tT5T................T5T5.
        .TTT................5TT..
        ..5......................
        ..5......................
        ..T5.....................
        ...555tc.................
        ......cC.................
                    ^
        """),
        "u": G("""
        ........sssstTTTT........
        ......sstttttTTTT5T......
        ....sstTTTTTTTTTTTT5.....
        ...stTTTT.......TTTT5....
        ..sTT...............T5...
        ..sT................T5...
        ..tT................T5...
        ..tT................T5...
        .stT................TT5..
        sToT................To5T.
        sToT................ToT5.<
        sToT................ToT5.
        tT5T................T5T5.
        .TTT................5TT..
                    ^
        """),
    }],
}

# ---------------------------------------------------------------- the stress ball
BALL = G("""
..LLL..
.LlllM.
Lllllmm
33llmmM<
34lmmmM
.mmmMM.
..MMM..
^
""")
# (from the front and from behind it lies in the fist: the fingers over its middle)
BALL_F = regrip(BALL, "Lllm", 2, 3)
STRESSBALL = {"key": "stressball", "behind": ["u"], "rows": [{"s": BALL, "d": BALL_F, "u": BALL_F.mirrored()}]}

# ---------------------------------------------------------------- Vera's patch cable
# A coil at the hip while she walks; her sheet's own strike frames draw the cable thrown
# (columns 10-12), so the coil is not shown there.
COIL = G("""
..ttttt..
.tT...tT.
tT.....tT
t.......T<
tT.....tT
.tT...TT.
..tTTTa..
.....aAa.
......a..
    ^
""")
PATCHCABLE = {
    "key": "patchcable", "behind": ["u"], "rows": [{"s": moved(COIL, 0, 3), "d": moved(COIL, 0, 3), "u": moved(COIL, 0, 3)}],
    "at": {10: {"hide": ["s", "d", "u"]}, 11: {"hide": ["s", "d", "u"]}, 12: {"hide": ["s", "d", "u"]}},
}

PIECES = [KEYBOARD, HEADSET, STRESSBALL, PATCHCABLE]
