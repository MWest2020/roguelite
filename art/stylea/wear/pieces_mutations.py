"""The mutations (the m_* keys: no zone, so every one a hero has shows). They grow behind the
body (theme.json `wear_behind`; Mark, 18 Dec 2026: "everything cramped together is not an
option"): only what reaches out past the figure shows; from behind they are in front."""
import numpy as np

from lib import Cell, G, moved

BEHIND = ["s", "d"]


def pair(c: Cell, gap: int) -> Cell:
    """A drawing and its mirror image, `gap` pixels apart, the anchor in the middle."""
    h, w = c.a.shape[:2]
    a = np.zeros((h, 2 * w + gap, 4), np.uint8)
    a[:, :w] = c.a[:, ::-1]
    a[:, w + gap:] = c.a
    return Cell(a, (w + gap // 2, c.anchor[1]), None, c.outline)


# Membrane wings (phase 1c, both reviewers: "a detached mauve box in profile"): a third larger,
# in a clear violet (a pale rim on the lit edge, darker finger bones, a deep shade below), the
# root at the shoulder blade and two to three pixels under the body. From the side ONE wing,
# folded: the arm bone up and back from the shoulder blade to the wrist, the fingers folded down
# along the back to the hip. From the front and from behind a spread pair.
WING = G("""
..........VVVV....
.......VVVvvvxV...
....VVVvvvvxvvxV..
.VVVvvvvvxvvvxvvV.<
Vvvvvvvvxvvvvxvvvx
.XvvvvvxvvvvxvvvvX
..XvvvxvvXvvxvvvX.
...XvxvX.XvxvvXX..
....XxX...XxvX....
.....X.....XX.....
^
""")
WING_S = G("""
...VV.........
..VvvV........
..VvxvV.......
.VvxxvvVV.....
.VvxvxvvvVV...
.VvxvxxvvvvV..
.VvxvvxxvvvvV.<
.VvxvvxvxxvvX.
.VvxvvxvvxxX..
.VvxvvxvvxX...
..VxvvxvvxX...
..VxvvxvxX....
..VxvvxvxX....
...VxvxvX.....
...VxvxvX.....
....VxvX......
....VxX.......
.....VX.......
            ^
""")
# (the cap across zones, wear.gd: of what is on the back, one shows. Rank: the back zone's own
# piece 1, a carried keyboard 2, the wings 3, the tentacle 4, the crystals 5.)
WINGS = {"key": "m_wings", "slot": "back", "rank": 3, "nudge": {"sysadmin": {"s": [-2, 0]}}, "anchor": "back", "behind": BEHIND, "rows": [{
    "s": moved(WING_S, -1, -2), "d": moved(pair(WING, 6), 0, -5), "u": moved(pair(WING, 2), 0, -2)}]}

# The void's halo over the head (it rises over the third eye: theme.json wear_lift).
HALO = G("""
..VVVVVVVVVV..
Vv..........vx
.xvvvvvvvvvvx.
.............
.............
.............
.............<
       ^
""")
HALO_P = {"key": "m_halo", "anchor": "head_top", "rows": [{"s": HALO, "d": HALO, "u": HALO}]}

# The third eye, afloat over the head.
EYE3 = G("""
.$$$$$.
$PPdPP$
.$$$$$.
.......
.......<
   ^
""")
EYE3_P = {"key": "m_eye3", "anchor": "head_top", "rows": [{"s": EYE3, "d": EYE3, "u": G("""
.$$$$$.
$$$$$$$
.$$$$$.
.......
.......<
   ^
""")}]}

# Gills: pink frills at the jaw, behind the cheek on both sides. From the front and from behind
# they stand out from under the head (their roots two pixels under it); from the side one frill
# lies on the neck behind the jaw, in front.
FRILL = G("""
..i..I
.ih.Ii
iiIii.
.ihh..<
iiIii.
.ih.Ii
..i..i
^
""")
FRILL_S = G("""
I..i..
iI.hi.
.iiIii
..hhiI<
.iiIii
iI.hi.
i..i..
     ^
""")
GILLS = {"key": "m_gills", "nudge": {"sysadmin": {"s": [0, -5], "d": [0, 1]}}, "anchor": "mouth", "behind": ["d", "u"], "rows": [{
    "s": moved(FRILL_S, -12, 1), "d": moved(pair(FRILL, 14), 0, -1), "u": moved(pair(FRILL, 14), 0, 0)}]}

# Crystal skin: crystals that grow out of the shoulders. From the side a cluster stands out
# behind the shoulder blade, its foot two pixels under the body; from the front a shard over each
# shoulder; from behind the cluster lies on the back.
CRYSTAL = G("""
...V....
..VvV.A.
.VvvxAaA
.VvxxAau<
VvvxxAau
.xxXXuu.
    ^
""")
CRYSTAL_S = G("""
..V.......
.VvV..A...
.VvxV.Aa..
..VvxVAau.
...VvxxAau<
....XxxXuu
.....XXXU.
         ^
""")
SHARD = G("""
..V..
.VvA.
.Vxa.
VvxaU<
VvxXU
  ^
""")
# (from the front they are ON the shoulders, in front: a second row of cells on the collar's anchor)
CRYSTALS = {"key": "m_crystals", "slot": "back", "rank": 5, "nudge": {"sysadmin": {"s": [-2, 0]}}, "anchor": "back", "behind": BEHIND,
            "hide": ["d"], "also": [{"row": 1, "anchor": "neck", "behind": [], "hide": ["s", "u"], "slot": "back", "rank": 5}],
            "rows": [{"s": moved(CRYSTAL_S, 0, -2), "d": None, "u": moved(CRYSTAL, 0, 5)},
                     {"s": None, "d": moved(pair(SHARD, 8), 0, 2), "u": None}]}

# Little eyes everywhere: two eyes on stalks that grow out of a shoulder and look round, their
# foot under the body.
STALKS = G("""
.PPP...PPP.
PPdP$.PPdP$
.PP$...PP$.
..$....$...
..$...$$...
..$$.$$....
...$$$.....<
...$$......
^
""")
EYES = {"key": "m_eyes", "anchor": "neck", "nudge": {"sysadmin": {"s": [-2, 2], "d": [4, 0], "u": [-4, 0]}}, "behind": ["s", "d", "u"], "rows": [{
    "s": moved(STALKS.mirrored(), -7, -1), "d": moved(STALKS, 7, -1), "u": moved(STALKS.mirrored(), -7, -1)}]}

# The tentacle arm: it rises from the back and curls; a pale violet rim on its lit side, pink
# suckers on the other.
TENT = G("""
....VVV..
...V$$$V.
...V$.i$%
...V$..%.
...V$$...
....V$i..
.....V$%.
.....V$i%
....V$$%.
...V$$i..
..V$$%...
..V$i%...
..V$$%...
...V$i%..
....V$$%.<
     ^
""")
TENTACLE = {"key": "m_tentacle", "slot": "back", "rank": 4, "nudge": {"sysadmin": {"s": [-3, 0]}, "eerstelijns": {"s": [-1, 0]}}, "anchor": "back", "behind": BEHIND, "rows": [{
    "s": moved(TENT.mirrored(), -4, -2), "d": moved(TENT, 7, -8), "u": moved(TENT.mirrored(), -9, 2)}]}

# The second shadow: a dark shape on the floor beside the hero's own, a violet rim round it and
# two pale eyes in it (it lies on the floor: no ink outline).
# (phase 1d, the gate: "the familiar is almost invisible, the value of the drop shadow": its rim
# is the bright violet, lit along the top, so it reads on the dark floor)
SHADOW = G("""
....VVVVVVVVVVVVVVV.....
..VVzzzzzzzzzzzzzzzvvv..
.vzzzPPzPPzzzzzzzzzzzzv.<
vzzzzPdzPdzzzzzzzzzzzzzv
.vzzzzzzzzzzzzzzzzzzzzv.
..vvvzzzzzzzzzzzzzzvvv..
.....vvvvvvvvvvvvvv.....
           ^
""", outline=False)
SHADOW_P = {"key": "m_shadow", "anchor": "foot", "behind": ["s", "d", "u"], "rows": [{
    "s": moved(SHADOW, -15, 1), "d": moved(SHADOW, -15, 1), "u": moved(SHADOW, -15, 1)}]}

# Onboarding completed (the mutations together): motes of the void round the body.
MOTES = G("""
....V.................C.
........................
.C......................
......................V.
........................
........................
V.......................
.......................C
........................
........................
..x.....................<
......................V.
........................
.C......................
........................
.....................x..
..V.....................
........................
....................C...
           ^
""", outline=False)
FULL = {"key": "m_full", "anchor": "torso", "rows": [{"s": MOTES, "d": MOTES, "u": MOTES}]}

PIECES = [FULL, SHADOW_P, TENTACLE, WINGS, CRYSTALS, GILLS, EYES, EYE3_P, HALO_P]
