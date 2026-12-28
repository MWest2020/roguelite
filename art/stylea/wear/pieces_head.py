"""What sits on the head and the face: hats (the head's top), glasses and tired eyes (the eyes),
the dust mask (the mouth). A head is about 20 pixels wide; its top anchor is the middle of the
hair's top row, the eyes' anchor lies between the eyes (from the side: 5 pixels behind the
face's front edge)."""
from lib import G, moved

# The Headhunter's Hat: a brown felt hat with a red band (Mark, 17 Dec 2026: "no hat appears on
# the character - missed chance").
HAT_D = G("""
.......FFFFFF........
.....FFffffff66......
....Ffffffffff66.....<
....Fffffffff666.....
....rrrrrrrrrrqqq....
.FFffffffffffffff666.
...777777777777777...
          ^
""")
HAT_S = G("""
.......FFFFFF.........
.....FFffffff66.......
....Ffffffffff66......<
....Fffffffff666......
....rrrrrrrrrrqqq.....
..FFffffffffffffff6666
....777777777777777777
          ^
""")
HAT = {"key": "hat", "rows": [{"s": HAT_S, "d": HAT_D, "u": HAT_D}]}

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
PARTYHAT = {"key": "partyhat", "rows": [{"s": CONE, "d": CONE, "u": "~d"}]}

# The paper crown: gold card with three points.
CROWN = G("""
.Y....Y....Y.
.yy..YyY..yg.
.yyyyyyyyyyg.
.yrygyaygyrg.<
.ggggggggggG.
      ^
""")
CROWN_P = {"key": "crown", "rows": [{"s": CROWN, "d": CROWN, "u": CROWN}]}

# The recursive ticket: a pink ticket stuck in the hair.
TICKET = G("""
.IIIIIIII.
IiippppiiH
.ipIIIIph.
IiippppiiH<
.hhhhhhhH.
    ^
""")
TICKET_P = {"key": "ticket", "rows": [{"s": moved(TICKET, 0, -1), "d": moved(TICKET, 0, -1), "u": moved(TICKET, 0, -1)}]}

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
.ddddd.
d5tSt5d
d5tlt5d
.ddddd.<
..d5d..
   ^
""")
WEBCAM_P = {"key": "webcam", "rows": [{"s": WEBCAM, "d": WEBCAM, "u": G("""
.ddddd.
d55555d
d5ddd5d
.ddddd.<
..d5d..
   ^
""")}]}

# Sticky notes on the forehead and hair.
NOTE = G("""
YYYY...
Yyyg...
yyyg.YY<
.gg.Yyg
....ygg
  ^
""")
STICKY = {"key": "stickynote", "rows": [{"s": moved(NOTE, 2, 4), "d": moved(NOTE, -3, 5), "u": moved(NOTE, 2, 6)}]}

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

# Dark glasses (the laser pointer, the back door). Drawn in ink and night: no second outline.
SHADES = {"key": "shades", "rows": [{
    "s": G("""
    ##########
    .....#sDD#<
    ......#D#.
          ^
    """, outline=False),
    "d": G("""
    #############
    #sDDD###sDDD#<
    .#DD#...#DD#.
          ^
    """, outline=False),
    "u": None,
}]}

# Tired eyes (the Monday mail): bags under the eyes.
TIRED = {"key": "tiredeyes", "rows": [{
    "s": moved(G("~~~\n.~.", outline=False, legend={"~": "#75617F"}), 3, 3),
    "d": moved(G("~~~...~~~\n.~.....~.", outline=False, legend={"~": "#75617F"}), 0, 3),
    "u": None,
}]}

# The dust mask: a white cup over nose and mouth, a strap to the ear.
DUSTMASK = {"key": "dustmask", "rows": [{
    "s": G("""
    tt.WP.
    ..WPPP<
    ..PPwP
    ...Pww
    ....w.
         ^
    """),
    "d": G("""
    t.........t
    .t.WPPPP.t.
    ..WPPPPPw..<
    ..PPwPwPw..
    ...PPwww...
    ....www....
         ^
    """),
    "u": None,
}]}

PIECES = [HAT, PARTYHAT, CROWN_P, TICKET_P, STATIC, WEBCAM_P, STICKY, HEADBAND, SHADES, TIRED, DUSTMASK]
