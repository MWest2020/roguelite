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
# From the side, on the back (phase 1c, both reviewers: "a plain plank in profile"): the board
# is seen three-quarters from behind: its top face with the caps in rows (pale caps, the gaps
# between them), the case's edge beside it, and at the top the corner of the end face.
def side_board(rows: int, cap, rim: str, edge: str, corner: str) -> "object":
    """A board carried upright, seen from the side: `cap(i)` the three letters of cap row i,
    `rim` the lit rim letter, `edge` three letters (gap, case, shade), `corner` the top's."""
    lines = [f".{corner[0]}{corner[0]}{corner[1]}...", f"{rim}{cap(0)}{corner[1]}{edge[1]}."]
    for i in range(rows):
        lines.append(f"{rim}{cap(i)}{edge[1]}{edge[1]}{edge[2]}" + ("<" if i == rows // 3 else ""))
        lines.append(f"{rim}{cap(i)}{edge[1]}{edge[1]}{edge[2]}")
        lines.append(f"{rim}{edge[0] * 3}{edge[1]}{edge[1]}{edge[2]}")
    lines[-1] = f".{edge[2] * 5}."
    return G("\n".join(lines) + "\n    ^")


EDGE = side_board(7, lambda i: "PeP" if i % 2 == 0 else "PPe", "B", "ebE", "PB")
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
    # (the cap across zones: on the back it is the second in line, after the back zone's own
    # piece; in the hands the back is free, and what a hand held is put away: `hands`)
    "slot": "back", "rank": 2,
    "at": {
        **{c: {"row": 1, "anchor": ["left_hand", "right_hand"], "behind": [], "slot": "", "hands": True} for c in (16, 10, 17, 23, 24)},
        **{c: {"row": 2, "anchor": ["left_hand", "right_hand"], "behind": ["u"], "slot": "", "hands": True} for c in (11, 19, 20, 12)},
    },
    "also": [{"row": 3, "anchor": "torso", "behind": [], "slot": "chest", "rank": 3}],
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
# A coil at the hip while she walks; her sheet's own strike frames draw the cable thrown, so
# the coil is not shown there.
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
# (her sheet draws the cable itself wherever she takes it in hand: the windup, the blow, the way
# back; twenty-five columns since phase 1b)
CABLE_DRAWN = (10, 11, 12, 16, 17, 19, 20, 21, 23, 24)
PATCHCABLE = {
    "key": "patchcable", "behind": ["u"], "rows": [{"s": moved(COIL, 0, 3), "d": moved(COIL, 0, 3), "u": moved(COIL, 0, 3)}],
    "at": {c: {"hide": ["s", "d", "u"]} for c in CABLE_DRAWN},
}

PIECES = [KEYBOARD, HEADSET, STRESSBALL, PATCHCABLE]
