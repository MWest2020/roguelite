"""v0.17 round 5: the colleagues' heads as colour maps (data for build.py's Head).

Until round 4 every head was cut from the old strips: seven faces on one template. Here each
type has a skull and a face of its own, drawn in a 3/4 view facing right, lit from the top left:
the Klant a pear of jowls under a bald crown, the Stagiair a round face with big eyes under his
cap, the Projectmanager long and narrow with a bun, the Scrum Master a square bearded jaw with a
headset, the Recruiter cheekbones, a quiff and a grin, the Manager jowls and a heavy lid under
slicked hair, HR glasses in lobes of red curls. Round 5's third pass redrew them smaller
(a colleague about 2.5 heads tall, a boss nearer 3) with more values in the skin.

A map is rows of letters, one letter a colour, `.` empty. Shared letters: S skin, s its shade,
T its light, c a blush (S, s, T and c follow the corruption stage's skin), E the possessed glow
(the eye boxes and the earpiece: build.py draws the eye of the pose into the boxes), D the brow,
m the mouth, k dark, w white, F a glasses frame, n the deep skin shade (under the jaw, in the ear). The rest is per head (`pal`).
Spec per head: `neck` (the point that sits on the collar), `near` and `far` eye boxes
(x0, y0, x1, y1), `mouth` (left end of the mouth), `ear_x` (the face lies right of it), `eye`
(the possessed eye's style), `lens` (eyes behind glasses).

Our own art: concepts only; no shape, character or colour scheme taken from anywhere.
"""

KLANT = """
......TTTSSSSSS.......
....TTTTTSSSSSSSS.....
..GGTTTSSSSSSSSSSs....
.GLgSSSSSSSaSSSSSSs...
GLggSSSSSSSSSSSSaSs...
GgGgSSSDDDDDDSSDDDDD..
GgggSSFFFFFFFFFFFFFFF.
GgEEnSFEEEEEFSSFEEEEF.
.gEEnSFEEEEEFSTFEEEEFS
.ggnsSFFFFFFFSTTFFFFFs
..ssSSccSSSSSSsSSSSSs.
.sSSSSSSSSSmmmmmmmSs..
.sSSSSSSSSmSSSSSSSmSs.
.sSSsSSSSSSSSSSSSSSss.
.ssSSssSSSSSSSSSSSss..
..ssSSSssssSSSSsssn...
...nssSSSSSsssssnn....
.....nnssSSssnn.......
"""

STAGIAIR = """
......HHHHHHHHH.....
...HHHLLHHHHHHHHH...
..HHLLHHHHHHHHHHHH..
.HHLHHHHHHHHHHHHHHh.
.HHHHHhHHhHHShHHhHh.
hHHHhSSSHSSTTSSSHSh.
hHHSSSSSDDDDSSSDDS..
hHnSSSSSEEEESSSEES..
hEEnSSSSEEEESSSEEST.
.EEnSSSSEEEESSSEESs.
.hssSSccSSSSSSSSSS..
..sSSScSSSSSmmmSSs..
..ssSSSSSSSSSSSSs...
...nssSSSSSSSSss....
.....nnsssssnn......
"""

# the Intern's cap: a crown over the hair and a peak to the right (its own layer: it lifts and flies)
CAP = """
........CCCCCCCC..........
.....CCCIIICCCCCCC........
...CCCIICCCCCCCCCCC.......
..CCCCCCCCCCCCCCCCCC......
.cCCCCCCCCCCCCCCCCCCc.....
.cccccccccccccccccCCCCCCC.
...................cccccc.
"""
CAP_AT = (-2, -3)             # where the cap's map sits on the Stagiair's map
CAP_PAL = dict(C=(52, 196, 104), c=(30, 136, 84), I=(150, 240, 170))

PM = """
..bbb...............
.bBLBb..HHHHHH......
bBLBBBbHHLLLHHHH....
bBBBBBHHLLHHHHHHH...
.bBBbHHLHHHHHHHHHH..
..bbHHHHHHHHHHHHHHh.
...hHHHHHHHHHhhSSSh.
...hHHHHHHhhSSTTSS..
...hHHHHhsSDDDSSDDD.
...hHHHhSSSEEESSEEE.
...hHHnSSSSEEESSEEE.
...hhEEnSSSSSSSSTSSs
....hEEnSccSSSSSSSs.
....hhnsSSSSSSSSSs..
.....hssSSSSSmmmSs..
......ssSSSSSSSSs...
.......nsSSSSSSs....
........nssSSss.....
..........nss.......
"""

SCRUM = """
.....HHHHHHHHHH......
...HHLLLHHHHHHHHH....
..HLLHHHHHHHHHHHHH...
.gHLHHHHHHHHHHHHHHh..
.gHHHHHHhhhhhhhhhhh..
.gHHHhsSSSSTTSSSSSh..
.gHHhSSSSDDDDDSSDDD..
.gggSSSSSEEEEESSEES..
.gEEgSSSSEEEEESSEEST.
.gEEgsSScSSSSSSSTSSs.
.gggBsSSSSSSSSSSSsB..
..gBBBeSSSBBBBBBBBB..
..bgBBBBBBBmmmmBBBb..
..bBgBBeBBBBBBBBeBb..
..bBBggBBBBeBBBBBBb..
..bbBBBgggJBBBBBBbb..
...bbBeBBBBBBBBBbb...
....bbbBBBBBBBbbb....
......bbbbbbbbb......
"""

RECRUITER = """
............HHHH.....
.........HHHLLLHH....
......HHHLLLHHHHHH...
....HHHLLHHHHHHHHHH..
...HHLLHHHHHHHHHHHHH.
..HHLHHHHHHHHHHhhhhh.
..hHHHHHHHhhhsSSTSS..
.hhHHHHhhsSSSTTSSSS..
.hhHHhSSSDDDDSSSDDD..
.hhhnSSSSEEEESSSEEE..
.hEEnSSSSEEEESSSEEET.
.hEEnSSSSSSSSSSSSTSs.
..hssSccSSSSSSSSSSk..
...sSSSSSkwwwwwwwkS..
...ssSSSSSkkkkkkkSs..
....nsSSSSSSSSSSSs...
.....nssSSSSSSsss....
.......nnsssss.......
"""

MANAGER = """
........HHHHHHHHHHH.......
.....HHHLLLLLHHHHHHHH.....
....HHLLLLHHHHLLLHHHHH....
...HHLLHHHHHHHHHHLLHHHH...
..HHHHHHHHHHHHHHHHHHHHHh..
..HHHHHHHHhhhhhhhhhhhhhh..
.hHHHHHhhsSSSSTTTTSSSSsh..
.hHHHHhsSSSSTTTTTSSSSSSs..
.hHHHhDDDDDDDDSSSSSDDDDD..
.hHHhSSDDDDDDDDSSSSDDDDD..
.hhsSSSSSEEEEESSSSSSEEEE..
.hSSnSSSSEEEEESSSSSTEEEES.
.hSEEnSSSEEEEESSSSSTEEEESS
..SEEnSSsssssSSSSSTTSsssSS
..sSSnSSSSSSSSSSSSsSSSSSSs
..hssSSSccSSSSSSSSSsssSSs.
...ssSSSccSSSSSsSSSSSSSSs.
...sSSSSSSSSSsmmmmmmmmSs..
...sSSsSSSSSsSSSSSSSSSmS..
...sSSSsSSSSSSSSsssSSSSs..
...ssSSSssSSSSSSSSSSSSss..
....nsSSSSsssssssSSSSsn...
.....nssSSSSSSSSSSSssn....
.......nnssssssssnn.......
"""

HR = """
.......RRRR....RRRRR..........
.....RRLLLRR.RRLLLLRRR........
...RRRLRRRRRRRLRRRRRRRRRR.....
..RRLLRRRRRRRRRRRRRRRLLLRR....
.RRLRRRRRRrrRRRRRRrRLRRRRRR...
.RLRRRRRRrRRLLLRRrRRRRRRRRRr..
RRRRRRRRrRRLRRRRRRrRRRRRRRRr..
RRRRRRRrrRRRRRRRRRRrrRRRRRrr..
RRLLRRRrRRRRRrsSSSRRsSSRRRr...
RLRRRRRRrRRrsSSSSSSSSSSSRRr...
RRRRRRRRRrrSSSSSTTSSSSSSSRr...
rRRRRRRrrrSSSFFFFFFSSSFFFFr...
.rRRRrrRRRSSFEEEEEEFFFEEEEF...
.RRLLRRRRnSSFEEEEEEFSFEEEEFT..
RRLRRRRRRnEEFEEEEEEFSFEEEEFS..
RRRRRRRRrnEESFFFFFFSSSFFFFSs..
rRRRRRRrrnsSSccSSSSSSTSSSSs...
.rRRRRrrRRnsSSSSSSSSSSSSSs....
.rrRLLRRRRrnsSSSSSSmmmSSs.....
..rRLRRRRRr.nsSSSSSSSSSs......
..rrRRRRRrr..nssSSSSSss.......
...rrrRRrr.....nsssss.........
"""

GREY = dict(G=(176, 172, 160), g=(122, 120, 122), L=(214, 212, 204), a=(226, 150, 108))
HEADS = dict(
    klant=dict(map=KLANT, neck=(8, 17), near=(7, 7, 11, 8), far=(16, 7, 19, 8), mouth=(12, 11), ear_x=4,
               eye="squint", lens=True,
               pal=dict(D=(150, 146, 140), F=(92, 96, 120), m=(120, 52, 52), **GREY)),
    stagiair=dict(map=STAGIAIR, neck=(8, 14), near=(8, 7, 11, 9), far=(15, 7, 16, 9), mouth=(12, 11), ear_x=3,
                  eye="wide", pal=dict(H=(124, 76, 44), h=(84, 50, 34), L=(170, 112, 62), D=(84, 50, 34), m=(160, 70, 70))),
    pm=dict(map=PM, neck=(11, 18), near=(11, 9, 13, 10), far=(16, 9, 18, 10), mouth=(13, 14), ear_x=7,
            eye="narrow", pal=dict(H=(112, 60, 44), h=(72, 40, 40), L=(168, 100, 64), B=(104, 56, 44), b=(64, 36, 40),
                                   D=(72, 40, 40), m=(206, 64, 84))),
    scrum=dict(map=SCRUM, neck=(10, 16), near=(9, 7, 13, 8), far=(16, 7, 17, 8), mouth=(11, 12), ear_x=4,
               eye="round", pal=dict(H=(130, 78, 44), h=(88, 52, 34), L=(176, 116, 64), D=(88, 52, 34),
                                     B=(130, 78, 44), b=(88, 52, 34), e=(170, 112, 62), m=(120, 48, 48),
                                     g=(52, 56, 76), J=(206, 214, 232))),
    recruiter=dict(map=RECRUITER, neck=(10, 17), near=(9, 9, 12, 10), far=(16, 9, 18, 10), mouth=(11, 13), ear_x=4,
                   eye="sly", pal=dict(H=(92, 70, 86), h=(60, 46, 62), L=(150, 122, 134), D=(60, 46, 62), m=(120, 48, 48))),
    manager=dict(map=MANAGER, neck=(13, 23), near=(9, 10, 13, 12), far=(20, 10, 23, 12), mouth=(15, 17), ear_x=5,
                 eye="stern", big=True,
                 pal=dict(H=(58, 58, 78), h=(36, 36, 52), L=(128, 132, 160), D=(36, 36, 52), m=(112, 44, 48))),
    hr=dict(map=HR, neck=(17, 21), near=(13, 12, 18, 14), far=(22, 12, 25, 14), mouth=(19, 18), ear_x=11,
            eye="specs", lens=True, big=True,
            pal=dict(R=(206, 78, 40), r=(148, 50, 34), L=(246, 138, 66), F=(70, 52, 78), m=(196, 60, 80))),
)


def rows_of(text):
    return text.strip("\n").split("\n")


def grown(sp, cols, rows):
    """A head a size up: the map with the columns `cols` and the rows `rows` doubled (flat places:
    hair, cheek, brow gap), and the spec's points moved along."""
    lines = rows_of(sp["map"])
    wd = max(len(r) for r in lines)
    lines = [r.ljust(wd, ".") for r in lines]
    out = []
    for y, r in enumerate(lines):
        r2 = "".join(ch * (2 if x in cols else 1) for x, ch in enumerate(r))
        out += [r2] * (2 if y in rows else 1)
    fx = lambda x: x + sum(1 for c in cols if c < x)
    fy = lambda y: y + sum(1 for c in rows if c < y)
    box = lambda b: (fx(b[0]), fy(b[1]), fx(b[2]), fy(b[3]))
    return dict(sp, map="\n".join(out), neck=(fx(sp["neck"][0]), fy(sp["neck"][1])), near=box(sp["near"]), far=box(sp["far"]),
                mouth=(fx(sp["mouth"][0]), fy(sp["mouth"][1])), ear_x=fx(sp["ear_x"]))


PAD = (10, 10, 10, 20)        # left, top, right, bottom round a map: room for the cap, the tentacles
