"""v0.15q chibi figures: the four playable characters redrawn at game size (Mark, 21 Dec 2026:
"Characters... not so much. Ik denk hoofden vooral iets groter. Lichaam mag kleiner. Dezelfde
duidelijkheid/simpliciteit zoeken we.").

Flat colour maps in the item icons' notation (docs/reference/item-icons.md): a lowercase letter is a
ramp's base colour, an uppercase letter its shadow tone, `k` ink, `w` white, `.` empty. The build
(build.py) adds the form light from the top left, the ink outline per part and the floor shadow.

A figure is three parts drawn back to front, each with its own outline so the big head reads as one
shape over the small body:
  * LEGS: per walk frame (shared shape, the character's trouser and shoe letters);
  * BODY: the torso with the arms (per character), bobbing with the step;
  * HEAD: 26 px wide, about 60 % of the figure (per character; an eyes-shut version for the blink).

Concepts only (AGENTS.md rule 2): the proportion (a big round head on a small body), a thick ink
outline, flat areas, big simple eyes. No shape, character or colour scheme taken from anywhere.
"""

# Ramps: dark, base, light.
RAMPS = {
    "s": ((196, 124, 92), (245, 184, 138), (255, 214, 178)),     # skin
    "m": ((128, 52, 58), (176, 82, 82), (210, 120, 110)),        # mouth
    # Mike: orange hair (warmer and redder than the player's lanyard orange), slate headset, teal polo
    "h": ((184, 78, 22), (236, 122, 34), (255, 176, 92)),
    "g": ((38, 42, 56), (66, 72, 92), (118, 126, 150)),
    "t": ((20, 92, 112), (36, 140, 162), (96, 198, 210)),
    # trousers (dark slate), shoes
    "d": ((28, 32, 46), (48, 54, 76), (80, 88, 114)),
    "x": ((26, 22, 28), (54, 46, 54), (92, 82, 88)),
    # lanyard (the player's orange, the one gameplay signal on the figure) and the badge (paper)
    "o": ((214, 120, 16), (255, 159, 28), (255, 200, 110)),
    "p": ((178, 170, 142), (230, 223, 203), (255, 251, 239)),
    # Jonathan: near-black hair, charcoal headphones, light grey shirt, brown shoes, white cup
    "j": ((34, 28, 40), (56, 46, 62), (90, 76, 96)),
    "c": ((54, 60, 78), (98, 106, 128), (156, 164, 186)),
    "l": ((142, 148, 164), (196, 202, 216), (236, 240, 248)),
    "n": ((86, 46, 28), (136, 80, 50), (188, 122, 80)),
    "u": ((190, 190, 196), (240, 240, 244), (255, 255, 255)),
    # Hank: brown hair and beard, green hoodie, khakis, olive boots, glasses' lenses
    "b": ((66, 40, 26), (104, 68, 42), (146, 102, 66)),
    "1": ((66, 40, 26), (104, 68, 42), (146, 102, 66)),            # Hank's beard (its own letter: greys as a Senior)
    "f": ((30, 80, 50), (52, 122, 74), (96, 170, 114)),
    "q": ((146, 124, 88), (194, 170, 122), (226, 206, 160)),
    "v": ((50, 54, 40), (80, 86, 62), (120, 128, 96)),
    "i": ((150, 186, 204), (196, 226, 240), (236, 248, 255)),
    # Vera: plum hair, mustard cardigan, white top, jeans, maroon boots, safety glasses (grey frame)
    "r": ((78, 30, 56), (112, 48, 80), (152, 74, 110)),
    "y": ((164, 112, 36), (214, 160, 52), (240, 198, 88)),
    "z": ((40, 52, 82), (62, 78, 116), (96, 114, 154)),
    "a": ((62, 36, 36), (96, 58, 54), (136, 90, 82)),
    "e": ((96, 100, 112), (150, 156, 168), (204, 208, 218)),
    "t2": None,
}
INK = (20, 18, 28)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- heads (26 wide, 24 rows)
# The eye area is plain skin in the maps: the build stamps the eyes (EYE, 3 x 4 with a white
# catch-light in the top left, looking a little to the right; the sprite flips for left) and, for
# the blink, EYE_SHUT. Brows are the hair's dark tone (uppercase) in the map.

EYE = ["kkk", "wkk", "kkk", "kkk"]
EYE_SHUT = ["...", "...", "kkk", "..."]
EYE_ROW = 13
EYE_COLS = (8, 16)
BROW_ROW = 11
# The brow colour per head: the hair's dark tone.
BROWS = {"eerstelijns": "H", "hotdesker": "J", "sysadmin": "B", "vera": "R"}

MIKE = """
.........h....h...h.......
........hh...hh..hhh......
......ghhhhhhhhhhhhhhh....
....gghhhhhhhhhhhhhhhhhh..
...ghhhhhhhhhhhhhhhhhhhhh.
..ghhhhhhhhhhhhhhhhhhhhhhh
..ghhhhhhhhhhhhhhhhhhhhhhh
.ghhhhhhhhhhhhhhhhhhhhhhhh
.ghhhhhhhhhhhhhhhhhhhhhhhh
.ghhhhhhhhhhhhhhhhhhhhhhhh
ggghhhshhhhhhhshhhhhhhshhh
ggggsssssssssssssssssssss.
gwGGssssssssssssssssssssss
gwGGssssssssssssssssssssss
gwGGssssssssssssssssssssss
ggGGssssssssssssssssssssss
.ggGssssssssssssssssssssss
..gsssssssssssssssssssssss
..gssssssssssssssssssssss.
...gssssssssssssssssssss..
....gsssssssmmmmssssssss..
......gggggssssssssssss...
......ssssssssssssssss....
........ssssssssssss......
"""

JONATHAN = """
.......ccccccccccc.jj.....
.....ccjjjjjjjjjjjccjj....
....cccjjjjjjjjjjjjjcccj..
..ccjjjjjjjjjjjjjjjjjjjjjj
.cjjjjjjjjjjjjjjjjjjjjjjj.
.cjjjjjjjjjjjjjjjjjjjjjjc.
ccjjjjjjjjjjjjjjjjjjjjjjcc
ccjjjjjjjjjjjjjjjjjjjjjjcc
ccjjjjjjjjjjjjjjjjjjjjjjcc
ccjjjjjjjjjjjjjjjjsjjjjjcc
cccjjsjjjjjjjjssssssjjjccc
cccccsssjjjssssssssssjjccc
ccccsssssssssssssssssscccc
ccccsssssssssssssssssscccc
CCCCssssssssssssssssssCCCC
CCCCssssssssssssssssssCCCC
.CCsssssssssssssssssssCCC.
..ssssssssssssssssssssss..
..ssssssssssssssssssssss..
...sssssssssssssssssssss..
....sssssssssssmmmsssss...
.....ssssssssssssssssss...
......ssssssssssssssss....
........ssssssssssss......
"""

HANK = """
..........................
......bbbbbbbbbbbbbb......
....bbbbbbbbbbbbbbbbbb....
...bbbbbbbbbbbbbbbbbbbb...
..bbbbbbbbbbbbbbbbbbbbbb..
.bbbbbbbbbbbbbbbbbbbbbbbb.
.bbbbbbbbbbbbbbbbbbbbbbbb.
.bbbbsssssssssssssssbbbbb.
bbbsssssssssssssssssssbbbb
bbssssssssssssssssssssssbb
bssssssssssssssssssssssssb
ssssssssssssssssssssssssss
ssssssssssssssssssssssssss
ssssssssssssssssssssssssss
ssssssssssssssssssssssssss
ssssssssssssssssssssssssss
ssssssssssssssssssssssssss
.s1sssssssssssssssssss1ss.
.s111sssssssssssssss1111s.
.s111111111mmm11111111111.
..1111111111111111111111..
...11111111111111111111...
....111111111111111111....
......11111111111111......
"""

VERA = """
..........................
......rrrrrrrrrrrrrr......
....rrrrrrrrrrrrrrrrrr....
...rreeeeeeerreeeeeeerr...
..rreiiiiiieeiiiiiiiierr..
.rrreiiiiiierreiiiiiierrr.
.rrrreeeeeerrrreeeeeerrrr.
.rrrrrrrrrrrrrrrrrrrrrrrrr
rrrrrrrrrrrrrrrrrrrrrrrrrr
rrrrrrrrrrrrrrrrrrrrrrrrrr
rrrrRssssRrrrrrrrrrrrrrrrr
rrrrssssssssrRsssssssRrrrr
rrrsssssssssssssssssssssrr
rrrsssssssssssssssssssssrr
rrrsssssssssssssssssssssrr
rrrsssssssssssssssssssssrr
rrrsssssssssssssssssssssrr
rrrsssssssssssssssssssssrr
rrrsssssssssssssssssssssrr
rrrssssssssssmmsssssssssrr
rrrrsssssssssssssssssssrrr
.rrr.ssssssssssssssss.rrrr
.rr....ssssssssssss...rrrr
......................rrr.
"""

# Hank's glasses (stamped round his eyes): a 1 px ink frame, light lenses, the bridge.
GLASSES = True

# ---------------------------------------------------------------- torsos (16 wide) and arms
# The torso with the belt; `o` the lanyard, `p` the badge. Arms are parts of their own (own outline,
# drawn over the torso), a sleeve and a hand.

MIKE_BODY = """
..tttttttttttt..
.ttttttttttttttt
tttttottttottttt
ttttttottotttttt
tttttttopppttttt
tttttttopppttttt
tttttttttttttttt
tttttttttttttttt
TTTTTTTTTTTTTTTT
dddddddddddddddd
"""
MIKE_ARM = "ttt ttt sss sss sss"

JONATHAN_BODY = """
..llllllllllll..
.lllllllllllllll
llllloolllolllll
llllllolllolllll
lllllllopppllll.
lllllllopppllll.
lllllllllllllll.
llllllllllllllll
LLLLLLLLLLLLLLLL
dddddddddddddddd
"""
JONATHAN_ARM = "lll lll sss sss sss"
# Jonathan's coffee: a white cup with a brown sleeve in his right hand (the viewer's right).
CUP = """
wwwww
uuuuu
.nnn.
.nnn.
.uuu.
"""

HANK_BODY = """
.FFFFFFFFFFFFFF.
FFFfffffffffFFFF
fffpffffffffpfff
fffpffffffffpfff
ffffffffpppfffff
ffffffffpppfffff
fffffffffffffffF
fffFFFFFFFFFFfff
qqqqqqqqqqqqqqqq
qqqqqqqqqqqqqqqq
"""
HANK_ARM = "fff fff fff FFF sss"

VERA_BODY = """
..yyyyuuuuyyyy..
.yyyyYuouuYyyyyy
yyyyyYuuouYyyyyy
yyyyyYuopppyyyyy
yyyyyYuopppyyyyy
yyyyyYuuuuYyyyyy
yyyyyYuuuuYyyyyy
yyyyyYuuuuYyyyyy
aaaaaaaaaaaaaaaa
zzzzzzzzzzzzzzzz
"""
VERA_ARM = "yyy yyy yyy YYY sss"

# ---------------------------------------------------------------- legs (16 wide)
# `T` trousers, `X` shoes (the character's letters). Front view: a step lifts one foot a row.
_PLANT = ["TTTTTT..TTTTTT", "TTTTTT..TTTTTT", ".TTTT....TTTT.", ".TTTT....TTTT.", "XXXXX....XXXXX", "XXXXX....XXXXX"]


def _lift(rows: list[str], side: int) -> list[str]:
    """The leg on `side` (0 left, 1 right) a row shorter: its foot a row higher."""
    out = [list(r) for r in rows]
    lo, hi = (0, 7) if side == 0 else (7, 14)
    col = [[out[y][x] for y in range(len(out))] for x in range(lo, hi)]
    for i, x in enumerate(range(lo, hi)):
        c = col[i]
        # shift up by one: drop the top trouser row's duplicate, empty the last row
        shifted = c[1:] + ["."]
        for y in range(len(out)):
            out[y][x] = shifted[y]
    return ["".join(r) for r in out]


LEGS = [_lift(_PLANT, 0), _PLANT, _lift(_PLANT, 1), _PLANT]
STAND = _PLANT

CHARACTERS = {
    # id: (strip name, head, body, arm, trousers, shoes, glasses)
    "eerstelijns": ("speler", MIKE, MIKE_BODY, MIKE_ARM, "d", "x", False),
    "hotdesker": ("speler-snel", JONATHAN, JONATHAN_BODY, JONATHAN_ARM, "d", "n", False),
    "sysadmin": ("speler-zwaar", HANK, HANK_BODY, HANK_ARM, "q", "v", True),
    "vera": ("speler-vera", VERA, VERA_BODY, VERA_ARM, "z", "a", False),
}
