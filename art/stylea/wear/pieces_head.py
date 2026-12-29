"""What sits on the head and the face: hats (the head's top), glasses and tired eyes (the eyes),
the dust mask (the mouth). A head is about 20 pixels wide; its top anchor is the middle of the
hair's top row, the eyes' anchor lies between the eyes (from the side: 5 pixels behind the
face's front edge)."""
from lib import G, moved

# The Headhunter's Hat: a brown felt hat with a red band (Mark, 17 Dec 2026: "no hat appears on
# the character - missed chance"). It sits IN the hair: the brim five rows under the hair's top,
# a dark row of shadow under the brim.
HAT_D = G("""
.......FFFFFF........
.....FFffffff66......<
....Ffffffffff66.....
....Fffffffff666.....
....Fffffffff666.....
....rrrrrrrrrrqqq....
.FFffffffffffffff666.
...777777777777777...
....DDDDDDDDDDDDD....
          ^
""")
HAT_S = G("""
.......FFFFFF.........
.....FFffffff66.......<
....Ffffffffff66......
....Fffffffff666......
....Fffffffff666......
....rrrrrrrrrrqqq.....
..FFffffffffffffff6666
....777777777777777777
....DDDDDDDDDDDDDDD...
          ^
""")
HAT_U = G("""
.......FFFFFF........
.....FFffffff66......<
....Ffffffffff66.....
....Fffffffff666.....
....Fffffffff666.....
....rrrrrrrrrrqqq....
.FFffffffffffffff666.
...777777777777777...
          ^
""")
HAT = {"key": "hat", "rows": [{"s": HAT_S, "d": HAT_D, "u": HAT_U}]}

# The party hat (Reply All): a striped paper cone with a pompom, a little askew.
CONE = G("""
.....WW...
.....Ww...
.....pp...
....pih...
....yyg...
...piphh..
...yyygg..
..piipphh.
..yyyyggg.<
.piiippphh
    ^
""")
PARTYHAT = {"key": "partyhat", "rows": [{"s": moved(CONE, 0, 3), "d": moved(CONE, 0, 3), "u": moved(CONE.mirrored(), 0, 3)}]}

# The paper crown: gold card with three points.
CROWN = G("""
..Y.....Y.....Y..
..yy...YyY...yg..
..yyy.yyyyy.yyg..
.yyyyyyyyyyyyyyg.
.yryygyyayygyyrg.<
.ggggggggggggggG.
..DDDDDDDDDDDDD..
        ^
""")
CROWN_P = {"key": "crown", "rows": [{"s": moved(CROWN, 0, 3), "d": moved(CROWN, 0, 3), "u": moved(CROWN, 0, 3)}]}

# The recursive ticket: a pink ticket stuck in the hair.
TICKET = G("""
.IIIIIIII.
IiippppiiH
.ipIIIIph.
IiippppiiH<
.hhhhhhhH.
    ^
""")
TICKET_P = {"key": "ticket", "rows": [{"s": moved(TICKET, 1, 2), "d": moved(TICKET, 2, 2), "u": moved(TICKET, -2, 2)}]}

# The power surge: hair-raising sparks over the head (an effect: its own dark rim, no ink).
SPARKS = G("""
..y.......C...
.KyK..C..KCK..
.KyyKKCK..KCK.
..KyKKCCK.KCCK
.KyK..KCK.KCK.
.KyK.KCK...K..
..K..KCK......
......K.......
.............<
      ^
""", outline=False)
STATIC = {"key": "static", "rows": [{"s": SPARKS, "d": SPARKS, "u": "~d"}]}

# The webcam light: a small camera clipped on top, its green light on.
WEBCAM = G("""
.ttttttt.
tSsssssTt
tsdaAdsTt
tsdaadsTt
tsslssTTt<
.tTTTTTt.
...tTt...
..ttTTt..
    ^
""")
WEBCAM_P = {"key": "webcam", "rows": [{"s": moved(WEBCAM, 0, 1), "d": moved(WEBCAM, 0, 1), "u": moved(G("""
.ttttttt.
tSsssssTt
tsssssTTt
tssTTTTTt
tsTTTTTTt<
.tTTTTTt.
...tTt...
..ttTTt..
    ^
"""), 0, 1)}]}

# Sticky notes on the forehead and hair.
NOTE = G("""
YYYY...
Yyyg...
yyyg.YY<
.gg.Yyg
....ygg
  ^
""")
STICKY = {"key": "stickynote", "rows": [{"s": moved(NOTE, 2, 5), "d": moved(NOTE, -3, 6), "u": moved(NOTE, 2, 7)}]}

# The deadline headband: a red band round the head, the knot's ends behind.
BAND_D = G("""
_qrrrrrrrrrrrrrrrrq_<
_QqrrRRrrrrrrrrrrqQ_
          ^
""")
BAND_S = G("""
r....................
qr.qrrrrrrrrrrrrrrrq_<
.qrQqrrRRrrrrrrrrrqQ_
q....................
            ^
""")
BAND_U = G("""
_qrrrrrrrrrrrrrrrrq_<
_QqrrrrrrqQrrrrrrqQ_
.........rq.........
........rq.q........
........q..q........
          ^
""")
HEADBAND = {"key": "headband", "rows": [{"s": moved(BAND_S, 0, 5), "d": moved(BAND_D, 0, 5), "u": moved(BAND_U, 0, 5)}]}

# Dark glasses (the laser pointer, the back door): ink frames, night lenses with a blue glint.
# No second outline.
# From the side (phase 1c, both reviewers: "they stick out like a beak, and on Hank sit below
# his own glasses"): one lens ON the eye line, its front frame on the eyes' anchor, which lies
# behind the nose, the arm back to the ear. Mike's side face is turned to the viewer and shows
# both eyes, two rows under his anchor: he has two lenses of his own. Hank wears glasses: he
# gets no second pair, his own lenses go dark (`sheet_of`: his sheet recoloured, so they sit
# where his glasses are in every frame).
SHADES_S = G("""
.....#####
#####ADD##<
.....#DDD#
......###.
         ^
""", outline=False)
SHADES_MIKE = moved(G("""
#########<
#ADD#ADD#
#DDD#DDD#
.###.###.
       ^
""", outline=False), 0, 1)
SHADES_D = G("""
#######t#####
#AaDDD###AaDDD#<
.#DDD#...#DDD#.
       ^
""", outline=False)


def _dark_lenses(hero: str, fig: dict, src):
    """The hero's own glasses with dark lenses: the pale lens pixels near the eyes in every
    frame take the night colour, the first of each lens row a glint."""
    import numpy as np
    from lib import RGB
    cw, ch = fig["cell"]
    out = np.zeros_like(src)
    lens = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in ("#F4F1E8", "#6C5949", "#C8B48E", "#DCE6EC")]
    for r, row in enumerate(fig["facings"]):
        if row == "u":
            continue
        for c in range(fig["cols"]):
            cell = src[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            o = out[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            ex, ey = fig["anchors"]["eyes"][row][c]
            # (his side row's eye anchor lies four rows under his glasses)
            y0, y1 = (ey - 8, ey) if row == "s" else (ey - 3, ey + 3)
            first = True
            for y in range(max(y0, 0), min(y1 + 1, ch)):
                run = False
                for x in range(max(ex - 11, 0), min(ex + 12, cw)):
                    hit = cell[y, x, 3] > 0 and tuple(int(v) for v in cell[y, x, :3]) in lens[:2 if row == "d" else 1]
                    # (a lens pixel has the frame's dark above or beside it within two pixels)
                    if hit:
                        o[y, x] = (*RGB["A" if first and not run else "D"], 255)
                        run = True
                    else:
                        if run:
                            first = False
                        run = False
                if o[y].any():
                    first = False
    return out


SHADES = {"key": "shades", "sheet_of": {"sysadmin": _dark_lenses},
          "rows_for": {"eerstelijns": [{"s": SHADES_MIKE, "d": SHADES_D, "u": None}]},
          "rows": [{"s": SHADES_S, "d": SHADES_D, "u": None}]}

# Tired eyes (the Monday mail): heavy lids and dark bags under both eyes.
BAGS = {"~": "#75617F", "%": "#483B58"}
TIRED = {"key": "tiredeyes", "nudge": {"sysadmin": {"s": [-1, -4]}, "eerstelijns": {"s": [0, 2]}}, "rows": [{
    "s": moved(G("%%%%%\n~~~~~\n%~~~%\n.%%%.", outline=False, legend=BAGS), 3, 2),
    "d": moved(G("%%%%%..%%%%%\n~~~~~..~~~~~\n%~~~%..%~~~%\n.%%%....%%%.", outline=False, legend=BAGS), 0, 2),
    "u": None,
}]}

# The dust mask: a white cup over nose and mouth, a strap to the ear.
# Hank (phase 1c, both reviewers: "it covers the glasses and reads as ski goggles"): his mouth
# anchor lies right under his glasses from the front and in his beard from the side, so his
# mask sits three rows lower from the front (nose, mouth and the beard's top, the glasses clear
# above it) and five rows higher from the side.
DUSTMASK = {"key": "dustmask", "nudge": {"sysadmin": {"s": [1, -5], "d": [0, 3]}}, "rows": [{
    # from the side: a flat pale-blue cup over nose and mouth, one pixel out before the face,
    # one strap back to the ear
    "s": G("""
    SS.........
    ..SSS......
    .....SWPPP.
    ....WPPPPPP
    ....WPAPAPP<
    .....PPwwP.
            ^
    """),
    "d": G("""
    S...........S
    .S.WPPPPPPw.S.
    ..SPPPPPPPwS..
    ...PAPAPAPw...<
    ....PPwwww....
          ^
    """),
    "u": None,
}]}

PIECES = [HAT, PARTYHAT, CROWN_P, TICKET_P, STATIC, WEBCAM_P, STICKY, HEADBAND, SHADES, TIRED, DUSTMASK]
