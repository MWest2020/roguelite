"""How far a planted foot travels per frame, measured in the drawn sheets (v0.17 round 10).

For each of the eight types it reads `themes/b_helpdesk/anim/<base>.png` and finds the feet by the
sole colour of the type's shoes (a caster's tyre for the printer):
  walk (row 1, 6 frames): the standing foot is the lowest flat sole (the foremost of two); its
    heel (the sole's left end) must be the same whole number of pixels further back in every next
    frame, also from the passing frame to the next contact, where it has become the back foot on
    its toe. That number is the walk's stride per frame.
  run (row 12, 4 frames): the foot that lands in a contact frame (0, 2) is, one frame later, the
    hindmost sole of the flight frame; the distance between the two is the run's stride per frame.
The printer has no feet that travel: its casters roll under a box that stays where it is, a
quarter turn a walk frame and half a turn a run frame, so its numbers are the rolled distance of a
5 px caster (circumference about 12 px): 3 and 6.

Writes `anim.stride` = [walk_px_per_frame, run_px_per_frame] into `themes/b_helpdesk/enemies.json`
(the game turns sheet pixels into its own units) and merges `art/v017/anchors.json` into
`anim.aim`. It refuses to write when a walk's foot travel is not the same between all frames.
  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/stride.py [--check]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
THEME = REPO / "themes" / "b_helpdesk"
# sheet base, enemies.json id, cell, the shoes' sole colour
TYPES = [("de-klant", "de_klant", (44, 64), (70, 40, 30)), ("de-stagiair", "de_stagiair", (44, 64), (120, 130, 156)),
         ("de-projectmanager", "de_projectmanager", (44, 64), (96, 26, 48)),
         ("de-scrum-master", "de_scrum_master", (44, 64), (70, 40, 30)), ("de-printer", "de_printer", (44, 64), None),
         ("de-recruiter", "de_recruiter", (44, 64), (120, 130, 156)), ("boss-manager", "boss_manager", (56, 80), (40, 30, 38)),
         ("boss-hr", "boss_hr", (56, 80), (40, 28, 48))]
WALK, RUN = 1, 12
PRINTER = [3, 6]


def runs(mask_row):
    """The runs of True in one row: (left, right)."""
    out, x0 = [], None
    for x, v in enumerate(list(mask_row) + [False]):
        if v and x0 is None:
            x0 = x
        elif not v and x0 is not None:
            out.append((x0, x - 1)); x0 = None
    return out


def measure(base, cell, sole):
    im = np.asarray(Image.open(THEME / "anim" / f"{base}.png").convert("RGBA"))
    CW, CH = cell
    G = CH - 2                                           # the floor row of a cell
    fr = lambda r, c: im[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]
    is_sole = lambda f: (f[..., 3] > 0) & (f[..., :3] == np.array(sole)).all(-1)
    L = max(x1 - x0 + 1 for c in range(6) for y in range(CH) for x0, x1 in runs(is_sole(fr(WALK, c))[y]))      # a whole sole

    def feet(f, toe_up=False):
        """(heel of the standing foot, the hindmost sole pixel on its row). The standing foot is
        the lowest flat sole (a run of 3 px or more; a foot on its toe shows one sole pixel); of
        two on one row the foremost. In a hop (the Stagiair) no sole is on the floor row. The heel
        is counted back from the toe end of the sole (the other leg may stand in front of the
        heel), except in a contact frame, where the toe is turned up and the heel is in the clear."""
        m = is_sole(f)
        flat = [(y, x0, x1) for y in range(CH) for x0, x1 in runs(m[y]) if x1 - x0 >= 2]
        y = max(q[0] for q in flat)
        _, x0, x1 = max((q for q in flat if q[0] == y), key=lambda q: q[1])
        return (x0 if toe_up else x1 - L + 1), int(np.nonzero(m[y])[0].min())
    stand, back = zip(*[feet(fr(WALK, c), c % 3 == 0) for c in range(6)])
    steps = []
    for c in range(6):
        n = (c + 1) % 6
        if c % 3 == 2:                                   # passing -> the next contact: this foot is now the back one
            steps.append(stand[c] - back[n])
        else:
            steps.append(stand[c] - stand[n])
    run = []
    for c in (0, 2):
        land = feet(fr(RUN, c))[0]
        ys, xs = np.nonzero(is_sole(fr(RUN, c + 1)))
        run.append(int(land - xs.min()))
    return steps, run


def main():
    check = "--check" in sys.argv
    path = THEME / "enemies.json"
    lines = path.read_text().split("\n")
    anchors = json.loads((HERE / "anchors.json").read_text())
    bad = False
    for base, eid, cell, sole in TYPES:
        if sole is None:
            steps, run, stride = [], [], PRINTER
        else:
            steps, run = measure(base, cell, sole)
            ok = len(set(steps)) == 1 and len(set(run)) == 1
            bad |= not ok
            stride = [steps[0], run[0]]
            print(f"{base:20s} walk px/frame {steps}  run px/frame {run}  {'ok' if ok else 'NOT CONSISTENT'}")
        print(f"{'':20s} anim.stride = {stride}")
        # the type's `anim` block is one line of the file: only that line is rewritten, the rest stays byte for byte
        key = f'"anim": {{"sheet": "anim/{base}.png"'
        (i,) = [k for k, ln in enumerate(lines) if key in ln]
        head, body = lines[i].split('"anim": ', 1)
        tail = "," if body.rstrip().endswith(",") else ""
        anim = json.loads(body.rstrip().rstrip(","))
        anim["stride"] = stride
        if base in anchors:
            anim["aim"] = anchors[base]
        lines[i] = f'{head}"anim": {json.dumps(anim, sort_keys=False)}{tail}'
    if bad:
        sys.exit("a foot does not travel the same distance in every frame: not written")
    if not check:
        path.write_text("\n".join(lines))
        json.loads(path.read_text())
        print("written", path.relative_to(REPO))


if __name__ == "__main__":
    main()
