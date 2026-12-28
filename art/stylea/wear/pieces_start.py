"""What the four characters start a run with (theme.json `characters` `start`), and so what a
floor-1 run shows most: Hank's Five-Kilo Keyboard, the headset, the stress ball, Vera's patch
cable. (Jonathan's sneakers recolour his shoes: pieces_sheet.py.)"""
from lib import G, moved, turned

# ---------------------------------------------------------------- the Five-Kilo Keyboard
# An old beige board with pale caps. Carried on the back; in the strike's columns it is in the
# hands: over the head in the windup (column 10), swung down in front after it (11, 12).
KEYS = G("""
PBBBBBBBBBBBBBBBBBBBBBBBBBBBBb
BPPePPePPePPePPePPePPePPePPePe
Bbbbbbbbbbbbbbbbbbbbbbbbbbbbbe
BPePPePPePPePPePPePPePPePPePPe<
Bbbbbbbbbbbbbbbbbbbbbbbbbbbbbe
BPPePPePPPPPPPPPPPePPePPePPePe
beeeeeeeeeeeeeeeeeeeeeeeeeeeeE
              ^
""")
# Seen on its edge (from the side, on the back): the case and the row of caps standing out.
EDGE = G("""
PBbe
PBbe
eBbe
PBbe
PBbe
eBbe
.PBbe
.PBbe
.eBbe<
.PBbe
.PBbe
.eBbe
..PBbe
..PBbe
..eBbe
..PBbe
..PBbe
..eBbe
...PBbe
...PBbe
...eBbe
...PBbe
...PBbe
...eBbe
  ^
""")
KEYBOARD = {
    "key": "keyboard", "anchor": "back", "behind": ["s", "d"],
    "rows": [
        # carried: on the back, the top end over the shoulder
        {"s": moved(EDGE, -7, -4), "d": moved(turned(KEYS, -58), 7, -12), "u": moved(turned(KEYS, 58), -3, 0)},
        # in both hands, level (the windup over the head; from the front and from behind the blow too)
        {"s": KEYS, "d": KEYS, "u": KEYS},
        # the blow seen from the side: held at its end, reaching forward
        {"s": moved(KEYS, 10, 0), "d": moved(KEYS, 0, 2), "u": moved(KEYS, 0, 2)},
    ],
    "at": {
        10: {"row": 1, "anchor": ["left_hand", "right_hand"], "behind": []},
        11: {"row": 2, "anchor": ["left_hand", "right_hand"], "behind": ["u"]},
        12: {"row": 2, "anchor": ["left_hand", "right_hand"], "behind": ["u"]},
    },
}

# ---------------------------------------------------------------- the headset
# A dark band over the head, a cup on each ear, a boom to the mouth. It sits on the eyes' anchor
# (the ears are level with the eyes); Mike's own sheet has his headset drawn in.
HEADSET = {
    "key": "headset", "anchor": "eyes", "baked": ["eerstelijns"],
    "rows": [{
        "s": G("""
        ....tt55...
        ...t5..55..
        ...5....5..
        ..t5.......
        ..55.......
        ..55.......
        ..55.......
        ..55.......
        .t555......
        t5d55......
        t5dd5......<
        t5dd5......
        55dd5......
        .555d......
        ..5d.d.....
        .....d.....
        ......dd5t.
        ........tt.
                 ^
        """),
        "d": G("""
        ........tt5555555........
        ......tt555555555d5......
        ....tt55.........55d.....
        ...t55.............5d....
        ..t5................5d...
        ..t5................5d...
        ..55................5d...
        ..55................5d...
        .t55................55d..
        t5d5................5d5d.
        t5d5................5dd5.<
        t5d5................5dd5.
        55d5................5dd5.
        .555................d55..
        ..d......................
        ..d......................
        ..5d.....................
        ...ddd5t.................
        ......tt.................
                    ^
        """),
        "u": G("""
        ........tt5555555........
        ......tt555555555d5......
        ....tt5555555555555d.....
        ...t55555.......5555d....
        ..t55...............5d...
        ..t5................5d...
        ..55................5d...
        ..55................5d...
        .t55................55d..
        t5d5................5d5d.
        t5d5................5dd5.<
        t5d5................5dd5.
        55d5................5dd5.
        .555................d55..
                    ^
        """),
    }],
}

# ---------------------------------------------------------------- the stress ball
BALL = G("""
.LlL.
LlllM
lllmM<
lmmMM
.MMM.
  ^
""")
STRESSBALL = {"key": "stressball", "behind": ["s", "u"], "rows": [{"s": BALL, "d": BALL, "u": BALL}]}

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
