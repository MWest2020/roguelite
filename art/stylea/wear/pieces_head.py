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

# Dark glasses (the laser pointer, the back door): ink frames, night lenses with a blue glint
# and a pale rim on top, so they show on dark hair and a dark room. No second outline.
SHADES = {"key": "shades", "rows": [{
    "s": G("""
    tttttttttt
    #####sADD#<
    ......#DD#
           ^
    """, outline=False),
    "d": G("""
    .ttttt.ttttt.
    #######t#####
    #AaDDD###AaDDD#<
    .#DDD#...#DDD#.
           ^
    """, outline=False),
    "u": None,
}]}

# Tired eyes (the Monday mail): heavy lids and dark bags under both eyes.
BAGS = {"~": "#75617F", "%": "#483B58"}
TIRED = {"key": "tiredeyes", "rows": [{
    "s": moved(G("%%%%%\n~~~~~\n%~~~%\n.%%%.", outline=False, legend=BAGS), 3, 2),
    "d": moved(G("%%%%%..%%%%%\n~~~~~..~~~~~\n%~~~%..%~~~%\n.%%%....%%%.", outline=False, legend=BAGS), 0, 2),
    "u": None,
}]}

# The dust mask: a white cup over nose and mouth, a strap to the ear.
DUSTMASK = {"key": "dustmask", "nudge": {"sysadmin": {"s": [0, -2], "d": [0, -2]}}, "rows": [{
    # from the side: a flat pale-blue cup over nose and mouth, one pixel out before the face,
    # one strap back to the ear (Hank's mouth anchor lies in his beard: his sits two rows higher)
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
