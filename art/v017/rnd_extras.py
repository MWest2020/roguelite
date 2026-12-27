"""The R&D floor's extras from the new sheets (run after build.py has drawn them).

1. The old-style 4-frame walk strips `themes/b_helpdesk/characters/<base>.png` and `<base>-c3.png`
   (a fallback only: enemies.json `sprite` must load, tests/test_theme_items): frames 0, 2, 3 and 5
   of the sheet's walk row (contact, passing, contact, passing), cells as in the sheet.
2. The NPC strip `characters/npc-hoofd-rnd.png`: the Head of R&D, four idle frames of 43 x 61
   (the size of npc-kantine.png), drawn by the same part rig (build.render) and never possessed.
3. The strides [walk, run] of the three human types, measured by art/v017/stride.py's `measure`
   (the machines roll: a 4 px caster, a quarter turn a walk frame and a half turn a run frame: 3, 6).
4. With a path argument: a JSON summary of every new sheet for enemies.json (sheet, variants, cell,
   moves, aim_sheet, aim anchors, stride).

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/rnd_extras.py [summary.json]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402  (imports rnd.py, which adds the five types)
import rnd  # noqa: E402
import stride as SD  # noqa: E402

THEME = B.THEME
WALK_FRAMES = (0, 2, 3, 5)
SOLES = {"de-onderzoeker": rnd.R_SHOE["sole"], "de-synergie": (40, 30, 38), "de-ethicus": (34, 26, 30)}
ROLL = [3, 6]
# the row set of each move (enemies.json `anim.moves`): by attack id where a type has two moves of one kind
# (the attack ids of themes/b_helpdesk/enemies.json), else by tell kind. B.U.D.D.Y. (art fix round 2) has a set per
# move: the spinner plays D (rows 13-14), the citations E (rows 15-16).
MOVES = {
    "de-onderzoeker": {"rnd_flask": "", "rnd_results": "_b"},
    "de-synergie": {"syn_memo": "", "syn_aimed": "_b"},
    "de-ethicus": {"rally": "", "shot": "_b"},
    "de-prototype": {"dash": "", "slam": "_b"},
    "boss-buddy": {"buddy_prompts": "", "buddy_print": "_b", "buddy_rush": "_c", "buddy_spinner": "_d", "buddy_citations": "_e"},
}
IDS = {"de-onderzoeker": "de_onderzoeker", "de-synergie": "de_synergie", "de-ethicus": "de_ethicus",
       "de-prototype": "de_prototype", "boss-buddy": "boss_buddy"}


def walk_strip(sheet, cell, name=""):
    CW, CH = cell
    out = np.zeros((CH, CW * len(WALK_FRAMES), 4), np.uint8)
    for i, c in enumerate(WALK_FRAMES):
        out[:, i * CW:(i + 1) * CW] = sheet[CH:2 * CH, c * CW:(c + 1) * CW]
    edges_clear(out, len(WALK_FRAMES), name)
    return out


def edges_clear(strip, n, name):
    """tests/unit/test_v14_art.gd: no frame of a characters/ strip may touch its left or right edge (the rim
    shader would leak into the next frame). Refuse to write one that does."""
    fw = strip.shape[1] // n
    for k in range(n):
        assert not strip[:, k * fw, 3].any() and not strip[:, k * fw + fw - 1, 3].any(), f"{name} frame {k} touches its side"



def npc_strip():
    B.set_cell(43, 61)
    frames = [B.render(rnd.HOOFD, 0, _tag=f"npc{i}", **f) for i, f in enumerate(rnd.hoofd_frames())]
    B.set_cell(44, 64)
    return np.concatenate(frames, axis=1)


def main():
    written = []
    summary = {}
    for (base, cell, nrows, stages, ch, fn) in rnd.RND_TYPES:
        if base.endswith("-cracked"):
            continue
        for st in stages:
            name = base + (f"-c{st}" if st else "")
            sh = np.asarray(Image.open(THEME / "anim" / f"{name}.png").convert("RGBA"))
            p = THEME / "characters" / f"{name}.png"
            B.save(walk_strip(sh, cell, name), p)
            written.append(p)
        if base in SOLES:
            steps, run = SD.measure(base, cell, SOLES[base])
            ok = len(set(steps)) == 1 and len(set(run)) == 1
            stride = [steps[0], run[0]]
            print(f"{base:20s} walk {steps} run {run} {'ok' if ok else 'NOT CONSISTENT'}")
        else:
            stride = ROLL
        rows = fn()
        anchors = json.loads((B.HERE / "anchors.json").read_text())
        e = {"sheet": f"anim/{base}.png", "cell": list(cell),
             "variants": {str(s): f"anim/{base}-c{s}.png" for s in stages if s},
             "moves": MOVES[base]}
        if rows["aim"]:
            e["aim_sheet"] = f"anim/{base}-aim.png"
            e["aim"] = anchors.get(base, {})
        e["stride"] = stride
        if base == "boss-buddy":
            e["cracked_sheet"] = "anim/boss-buddy-cracked.png"
            e["cracked_variants"] = {"3": "anim/boss-buddy-cracked-c3.png"}
        summary[IDS[base]] = dict(anim=e, sprite=f"characters/{base}.png", sprite_c3=f"characters/{base}-c3.png",
                                  walk_strip_frames=4, tells=rows["tells"])
    p = THEME / "characters" / "npc-hoofd-rnd.png"
    npc = npc_strip()
    edges_clear(npc, 4, "npc-hoofd-rnd")
    B.save(npc, p)
    written.append(p)
    for wn in B.WARN:
        print("  !", wn)
    for pth in written:
        im = Image.open(pth)
        print(f"{pth.relative_to(B.REPO)}  {im.width}x{im.height}")
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(summary, indent=1) + "\n")
        print("summary:", sys.argv[1])


if __name__ == "__main__":
    main()
