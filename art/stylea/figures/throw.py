#!/usr/bin/env python3
"""The heroes' throw while walking (phase 1c, round 2; the gate: "no throwing arm, three shots
leave with both arms hanging"). Writes into fixes/<hero>.json: 24 columns appended after the
build's own (fixes "more"), eight sets of three, one set per walk frame: the walk frame's legs
under the upper body of the pull-back (10), the contact (11) and the way out of it (20), joined
seven rows under the chest (op "graft", tag "throw"; from the front and behind the whole action
drawing, hands and all, with only the walk's legs under the join: "band"); clips "throw" names them. The game plays
set k while the legs are at walk frame k (game/main.gd `_a_player`), so the steps go on under
the arm. The numbers come from the anchors in figures.json (the chest of each column), so run
this after a build that changed columns 0-24 and build again.

    python3 art/stylea/figures/throw.py [hero ...]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIG = HERE.parents[2] / "themes/b_helpdesk/stylea/figures.json"
HEROES = ["eerstelijns", "hotdesker", "sysadmin", "vera"]
UPPER = [10, 11, 20]      # arm back, arm through, follow-through
BELOW_CHEST = 7           # the join, rows under the chest anchor
NC = 25                   # the build's own columns


def main(ids):
    figs = json.loads(FIG.read_text())["figures"]
    for fid in ids or HEROES:
        m = figs[fid]
        torso = m["anchors"]["torso"]
        path = HERE / "fixes" / f"{fid}.json"
        fx = json.loads(path.read_text())
        hips = int(m["foot"][1]) - int(fx.get("rig", {}).get("hip", 15))
        ops = [o for o in fx.get("ops", []) if o.get("tag") != "throw"]
        more, cols = [], []
        for w in range(8):
            for j, u in enumerate(UPPER):
                col = NC + len(more)
                more.append(w)
                cols.append(col)
                for r, row in enumerate(m["facings"]):
                    tw, tu = torso[row][w], torso[row][u]
                    ops.append({"op": "graft", "to": [r, col], "legs": [r, w], "upper": [r, u],
                                "cut": [int(tw[1]) + BELOW_CHEST, int(tu[1]) + BELOW_CHEST],
                                "dx": int(tw[0]) - int(tu[0]), "band": row != "s", "hips": hips, "tag": "throw"})
        fx["ops"] = ops
        fx["more"] = more
        fx.setdefault("clips", {})["throw"] = cols
        path.write_text(json.dumps(fx, indent=1) + "\n")
        print(fid, len(more), "columns")


if __name__ == "__main__":
    main(sys.argv[1:])
