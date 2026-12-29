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


# Membrane wings: mauve skin with a pale violet rim along the top edge and pink finger bones,
# so they show on a dark room.
WING = G("""
.........VVV..
......VVV$$iV.<
...VVV$$$i$$iV
.VV$$$$i$$$i$$
V$$$$$i$$$$i$%
.%.$$i.%$$i.%.
....%...%%....
^
""")
WINGS = {"key": "m_wings", "nudge": {"sysadmin": {"s": [-3, 0]}, "eerstelijns": {"s": [-1, 0]}}, "anchor": "back", "behind": BEHIND, "rows": [{
    "s": moved(G("""
VVV...........
V$$VVV........
Vi$$$$VVV.....<
V$i$$i$$$$VV..
V$i$$$i$$$$$V.
.%.i$$i.%$$.%.
....%%...%....
             ^
"""), -1, -2), "d": moved(pair(WING, 8), 0, -4), "u": moved(pair(WING, 2), 0, -1)}]}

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

# Gills: pink frills on both sides of the head.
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
GILLS = {"key": "m_gills", "nudge": {"sysadmin": {"s": [-3, 0]}, "eerstelijns": {"s": [-1, 0]}}, "anchor": "eyes", "behind": ["s", "d", "u"], "rows": [{
    "s": moved(FRILL.mirrored(), -11, 1), "d": moved(pair(FRILL, 14), 0, 1), "u": moved(pair(FRILL, 14), 0, 1)}]}

# Crystal skin: a cluster of crystals low on the back.
CRYSTAL = G("""
...V....
..VvV.A.
.VvvxAaA
.VvxxAau<
VvvxxAau
.xxXXuu.
    ^
""")
CRYSTALS = {"key": "m_crystals", "nudge": {"sysadmin": {"s": [-3, 0]}, "eerstelijns": {"s": [-1, 0]}}, "anchor": "back", "behind": BEHIND, "rows": [{
    "s": moved(CRYSTAL, -5, 5), "d": moved(pair(CRYSTAL, 8), 0, 6), "u": moved(CRYSTAL, 0, 5)}]}

# Little eyes everywhere: three eyes on stalks at the hip.
STALKS = G("""
.PP...PP.
PdP$.PdP$
.$$..$$..
..$.$....
..$$..PP.<
...$$PdP$
....$$$$.
^
""")
EYES = {"key": "m_eyes", "anchor": "torso", "behind": ["s", "d", "u"], "rows": [{
    "s": moved(STALKS, 1, 5), "d": moved(STALKS, 5, 5), "u": moved(STALKS.mirrored(), -5, 5)}]}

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
TENTACLE = {"key": "m_tentacle", "nudge": {"sysadmin": {"s": [-3, 0]}, "eerstelijns": {"s": [-1, 0]}}, "anchor": "back", "behind": BEHIND, "rows": [{
    "s": moved(TENT.mirrored(), -4, -2), "d": moved(TENT, 7, -8), "u": moved(TENT.mirrored(), -9, 2)}]}

# The second shadow: a dark shape on the floor beside the hero's own, a violet rim round it and
# two pale eyes in it (it lies on the floor: no ink outline).
SHADOW = G("""
....XXXXXXXXXXXXXXX.....
..XXzzzzzzzzzzzzzzzXXX..
.XzzzPPzPPzzzzzzzzzzzzX.<
XzzzzPdzPdzzzzzzzzzzzzzX
.XzzzzzzzzzzzzzzzzzzzzX.
..XXXzzzzzzzzzzzzzzXXX..
.....XXXXXXXXXXXXXX.....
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
