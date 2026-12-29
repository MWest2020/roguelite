"""Where the hands are, per hero, row and column of the sheet (wear.json `hands`; wear.gd lays
what is held on these points).

The figures' own hand anchors (figures.json, art/stylea/figures/anchors.py: the far ends of the
skin-coloured arms) are right in most frames and wrong in some: a hand that holds something is
read off the thing, a hand hidden behind the body or the head is read off the nearest skin.
Phase 1b smoothed the side walk's hands to their mean swing, which froze a held piece while the
arm swung. Here the frames were looked at one by one (5 px grid, tools in the phase's scratch
folder) and the wrong points are given by hand: FIX[hero][hand][row][column] = [x, y] in cell
coordinates, the hand's middle. Everything else is the figure's own anchor, frame by frame, so
a held piece moves with the arm.

LOOK AT THESE AGAIN WHEN A HERO'S SHEET CHANGES: `build.py --check <folder> --hands` draws every
frame with its two points.
"""

L, R = "left_hand", "right_hand"

FIX = {
    # Hank. The windup from the side: both fists over and behind the head (the left one was
    # read off his glasses); the stagger's fists before the chest (22). The blow from the front (11, 19, 20): both fists together before the belly. From
    # behind the windup's hands are over the head, hidden by it (10, 16, 17, 23, 24), and the
    # blow (1c round 2: a two-handed slam) has both fists before him, hidden by his back: the
    # figure's own anchors (11, 19).
    "sysadmin": {
        L: {"s": {10: [21, 6], 17: [21, 7], 23: [21, 6], 24: [21, 7], 22: [47, 28]},
            "d": {11: [38, 44], 19: [38, 44], 20: [38, 42]},
            "u": {10: [31, 7], 16: [31, 8], 17: [31, 7], 23: [31, 7], 24: [31, 7]}},
        R: {"s": {22: [42, 30]},
            "d": {11: [34, 44], 19: [34, 44], 20: [34, 42]},
            "u": {10: [41, 7], 16: [41, 8], 17: [41, 7], 23: [41, 7], 24: [41, 7]}},
    },
    # Jonathan. His left hand holds a paper cup in the side and front rows and the anchor was
    # read off his shirt or the cup. Side row: the point is the fist right behind the cup (the
    # cup's own left edge; without.py clears what stands before it).
    "hotdesker": {
        L: {"s": {0: [38, 32], 1: [38, 33], 2: [37, 31], 3: [37, 31], 4: [37, 32], 5: [37, 33], 6: [37, 32], 7: [37, 31],
                  8: [42, 33], 9: [42, 34], 10: [39, 32], 11: [42, 34], 12: [43, 35], 13: [40, 24], 14: [44, 29],
                  16: [39, 32], 17: [39, 32], 18: [42, 35], 19: [43, 34], 20: [35, 36], 21: [40, 33], 22: [40, 33],
                  23: [39, 32], 24: [39, 32]},
            # (from the front the point is the cup's middle: a piece held there lies where it was)
            "d": {0: [36, 31], 1: [36, 32], 2: [36, 31], 3: [36, 31], 4: [36, 31], 5: [36, 32], 6: [36, 31], 7: [36, 31],
                  8: [37, 36], 9: [37, 36], 18: [37, 38], 21: [37, 35], 22: [37, 30], 11: [41, 38], 19: [41, 38],
                  20: [41, 38], 12: [39, 40]}},
        R: {"s": {2: [25, 38]}},
    },
    # Vera. Arms at her sides in the side walk's passing frames (the point lay on her collar),
    # and two front frames where the point lay on a foot.
    "vera": {
        L: {"s": {2: [57, 38], 7: [57, 38], 13: [62, 24]}, "d": {3: [64, 33]}},
        R: {"d": {7: [47, 34]}},
    },
    "eerstelijns": {},
}


def table(figs: dict) -> dict:
    """wear.json `hands`: hero -> hand -> row -> a point per column."""
    out = {}
    for hero, fix in FIX.items():
        fig = figs[hero]
        out[hero] = {}
        for hand in (L, R):
            out[hero][hand] = {}
            for row in fig["facings"]:
                pts = [list(p) for p in fig["anchors"][hand][row]]
                own = fix.get(hand, {}).get(row, {})
                for c, p in own.items():
                    pts[c] = list(p)
                # (1c round 2: a throw column is grafted from a walk frame's legs and an action
                # drawing's upper body, art/stylea/figures/throw.py; a hand put right in that
                # drawing is put right there too, moved as the head moved)
                head = fig["anchors"]["head_top"][row]
                for g in _grafts(hero):
                    r, col = g["to"]
                    if fig["facings"][r] != row or col >= len(pts):
                        continue
                    u = g["upper"][1]
                    if u in own:
                        pts[col] = [own[u][0] + head[col][0] - head[u][0], own[u][1] + head[col][1] - head[u][1]]
                out[hero][hand][row] = pts
    return out


def _grafts(hero: str) -> list:
    """The graft ops of a hero's sheet (art/stylea/figures/fixes/<hero>.json)."""
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "figures" / "fixes" / f"{hero}.json"
    if not path.exists():
        return []
    return [o for o in json.loads(path.read_text()).get("ops", []) if o.get("op") == "graft"]
