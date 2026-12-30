"""Nyarlathotep's extras (art/v017/nyarl.py), run after build.py has drawn his five sheets.

1. The 4-frame walk strips `characters/boss-nyarl.png` and `-c3.png`: frames 0, 2, 3 and 5 of the lean
   sheet's walk row, 56 x 80 cells; refused if a frame touches its left or right edge
   (tests/unit/test_v14_art.gd).
2. `props/nyarl-bulge.png`: the crawl under the carpet, 4 frames of 40 x 24 in a row, moving right:
   1-2 the bulge travelling under the lab's carpet tiles (the tiles lifted over it, a violet shadow round
   its foot, a wake of tiles still settling behind it), 3-4 it stops and swells (the tell before the
   eruption: taller, tiles split along their seams, violet light in the cracks).
3. `props/audience.png`: the Town Hall's audience, possessed colleagues seen from behind in office chairs.
   A grid of 32 x 36 cells: 3 rows (three colleagues) by 3 columns (the head turned to the left, to the
   middle, to the right), so the game can turn their heads to follow him. A row of 13 seats is 416 px:
   it fits along the bottom wall of a 480 x 270 room.
4. The item icon `props/icon-duizendste-masker.png` (16 x 16, art/items-v15n's render and check): a mask
   on a stick, its face split into the four masks' colours.
5. The strides [walk, run] of the sheets (stride.py's `measure`, by his soles' colour).
6. With a path argument: a JSON summary for enemies.json (sheets, variants, cell, moves, aim, stride).

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/nyarl_extras.py [summary.json]

No image model, no reference images; deterministic.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402  (imports rnd.py, which registers nyarl.py)
import nyarl as NYM  # noqa: E402
import stride as SD  # noqa: E402

THEME = B.THEME
INK = B.INK
SHEETS = ["boss-nyarl-lean", "boss-nyarl-team", "boss-nyarl-candour", "boss-nyarl-digital", "boss-nyarl-unmasked"]
MOVES = {
    "boss-nyarl-lean": {"nyarl_gantt": "", "nyarl_pivot": "_b", "nyarl_crawl": "_c"},
    "boss-nyarl-team": {"nyarl_volunteers": "", "nyarl_rally": "_b", "nyarl_crawl": "_c"},
    "boss-nyarl-candour": {"nyarl_candour_slam": "", "nyarl_spiral": "_b", "nyarl_crawl": "_c"},
    "boss-nyarl-digital": {"nyarl_burst": "", "nyarl_bounce": "_b", "nyarl_crawl": "_c"},
    "boss-nyarl-unmasked": {"nyarl_erupt": "", "nyarl_crescents": "_b", "nyarl_crawl": "_c"},
}
BUDDY_MOVES = {"buddy_prompts": "", "buddy_print": "_b", "buddy_rush": "_c", "buddy_spinner": "_d", "buddy_citations": "_e"}


def put(a, x, y, col):
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*col, 255)


def fill(a, x0, y0, x1, y1, col):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            put(a, x, y, col)


def ink_outline(a):
    solid = a[..., 3] > 0
    ring = np.zeros_like(solid)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring |= np.roll(np.roll(solid, dy, 0), dx, 1)
    ring &= ~solid
    a[ring] = (*INK, 255)
    return a


# ------------------------------------------------------------------ 1. walk strips
def walk_strip(sheet, cell, name):
    CW, CH = cell
    out = np.zeros((CH, CW * 4, 4), np.uint8)
    for i, c in enumerate((0, 2, 3, 5)):
        out[:, i * CW:(i + 1) * CW] = sheet[CH:2 * CH, c * CW:(c + 1) * CW]
    for k in range(4):
        assert not out[:, k * CW, 3].any() and not out[:, k * CW + CW - 1, 3].any(), f"{name} frame {k} touches its side"
    return out


# ------------------------------------------------------------------ 2. the bulge
TILE, TILE_HI, TILE_SH, SEAM = (72, 62, 96), (146, 132, 178), (44, 36, 64), (30, 24, 44)
UNDER = (122, 78, 214)          # the violet seeping out under the lifted edge (it hurts to touch)
GLOW, GLOW_HI = (154, 107, 255), (214, 190, 255)
SHADOW = (26, 16, 48)


def bulge_frame(k):
    """One frame, 40 x 24, the floor line at row 21. k 0-1: crawling (the mound 6 px high, its wake
    shifted by k); k 2-3: swelling (8, then 11 px high, the tiles splitting, violet light in the seams)."""
    W, H, F = 40, 24, 21
    a = np.zeros((H, W, 4), np.uint8)
    cx = 22
    hgt = (6, 6, 8, 11)[k]
    half = (11, 11, 10, 9)[k]
    for x in range(cx - half - 3, cx + half + 4):            # the violet shadow round its foot, violet seeping at its edge
        d = abs(x - cx) / (half + 3)
        if d <= 1:
            fill(a, x, F, x, F + 1, SHADOW)
            if d > 0.72 or x % 3 == 0:
                put(a, x, F + 1, UNDER)
    for x in range(cx - half, cx + half + 1):                # the mound: carpet tiles lifted over it
        d = (x - cx) / half
        top = F - int(round(hgt * (1 - d * d) ** (0.8 if k < 2 else 0.6)))
        for y in range(top, F + 1):
            fill(a, x, y, x, y, TILE)
        put(a, x, top, TILE_HI if d < 0.4 else TILE)          # lit on its top and its near (left) side
        if d < -0.2:
            put(a, x, top + 1, TILE_HI)
        if d > 0.45:
            for y in range(top, F + 1):
                put(a, x, y, TILE_SH)
    for sx in range(cx - half + 3 + (k % 2), cx + half - 1, 6):      # the tile seams over the mound
        d = (sx - cx) / half
        top = F - int(round(hgt * (1 - d * d) ** (0.8 if k < 2 else 0.6)))
        for y in range(top + 1, F + 1):
            put(a, sx, y, GLOW if k >= 2 and y < F - 1 else SEAM)
        if k >= 2:
            put(a, sx, top, GLOW_HI)
    if k >= 2:                                               # the swell: tiles splitting, light spilling, a ring of lifted edges
        for (dx, dy) in ((-half - 2, 0), (half + 2, 0), (-half - 4, 1), (half + 4, 1)):
            fill(a, cx + dx, F - 1 - (k - 1), cx + dx + 1, F - 1, TILE_HI)
        for (dx, dy) in ((-3, -hgt - 2), (2, -hgt - 3), (5, -hgt - 1), (-6, -hgt)):
            put(a, cx + dx, F + dy, GLOW_HI if k == 3 else GLOW)
    else:                                                    # the wake: tiles behind it still settling, a ripple
        for i, x0 in enumerate((cx - half - 6 + k * 2, cx - half - 13 + k * 2)):
            hh = 2 - i
            fill(a, x0, F - hh, x0 + 3, F, TILE)
            put(a, x0, F - hh, TILE_HI); put(a, x0 + 1, F - hh, TILE_HI)
            put(a, x0 + 3, F - hh, TILE_SH)
        fill(a, cx + half + 1, F - 1, cx + half + 2, F, TILE)            # the tiles ahead just starting to lift
    return ink_outline(a)


def bulge_strip():
    return np.concatenate([bulge_frame(k) for k in range(4)], axis=1)


# ------------------------------------------------------------------ 3. the audience
CHAIR, CHAIR_HI, CHAIR_SH = (70, 74, 100), (118, 124, 156), (46, 48, 68)
TEAL, MINT = B.TEAL, (226, 255, 250)
COLLEAGUES = [
    # hair, its shade, its light, the top they wear, its shade, the skin (stage 3 as on floor 15), a hair style
    dict(hair=(112, 62, 44), hair_sh=(72, 40, 34), hair_hi=(168, 100, 64), top=(80, 108, 196), top_sh=(54, 74, 142), style="bun"),
    dict(hair=(176, 172, 160), hair_sh=(122, 120, 122), hair_hi=(214, 212, 204), top=(64, 168, 92), top_sh=(40, 116, 68), style="bald"),
    dict(hair=(206, 78, 40), hair_sh=(148, 50, 34), hair_hi=(246, 138, 66), top=(238, 182, 58), top_sh=(184, 126, 34), style="curls"),
]
SKIN, SKIN_SH = B.SKINS[3]


def audience_cell(c, look):
    """One seated colleague from behind, 32 x 36: the back of an office chair (a headrest, the mesh
    back, the armrests, the gas lift and two casters showing under it), the shoulders out to its sides,
    the head over it from behind; `look` -1 left, 0 ahead, 1 right: the head turns, a cheek, an ear and
    one possessed teal eye showing on that side."""
    W, H = 32, 36
    a = np.zeros((H, W, 4), np.uint8)
    cx = 16
    sp = COLLEAGUES[c]
    fill(a, cx - 11, 19, cx + 11, 25, sp["top"])             # the shoulders and arms, out beside the chair back
    fill(a, cx + 7, 19, cx + 11, 25, sp["top_sh"])
    fill(a, cx - 12, 22, cx - 9, 27, sp["top_sh"]); fill(a, cx + 9, 22, cx + 12, 27, sp["top_sh"])
    hx = cx + look * 3                                       # the head, turned
    for y in range(4, 19):
        hw = int(round(6.2 * math.sqrt(max(0.0, 1 - ((y - 11.5) / 7.8) ** 2))))
        fill(a, hx - hw, y, hx + hw, y, SKIN)
    fill(a, hx - 2, 16, hx + 2, 19, SKIN_SH)                  # the neck
    for y in range(3, 17):                                   # the hair from behind
        hw = int(round(6.6 * math.sqrt(max(0.0, 1 - ((y - 10) / 7.6) ** 2))))
        if sp["style"] == "bald":
            if y < 9:
                continue
            for x in range(hx - hw, hx + hw + 1):
                if abs(x - hx) >= hw - 2:
                    put(a, x, y, sp["hair"])
            continue
        x0, x1 = hx - hw, hx + hw
        if look:                                             # the cheek side shows skin: a wedge of the face in profile
            if look > 0:
                x1 -= 4 if y > 7 else 1
            else:
                x0 += 4 if y > 7 else 1
        fill(a, x0, y, x1, y, sp["hair"])
        put(a, x0 + 1, y, sp["hair_hi"]); put(a, x1, y, sp["hair_sh"])
    if sp["style"] == "bun":
        fill(a, hx - 2, 0, hx + 2, 3, sp["hair"]); put(a, hx - 1, 1, sp["hair_hi"])
    if sp["style"] == "curls":
        for (dx, dy) in ((-7, 8), (7, 8), (-7, 12), (7, 12), (-6, 15), (6, 15), (-3, 2), (3, 2)):
            fill(a, hx + dx, dy, hx + dx + 1, dy + 1, sp["hair"])
            put(a, hx + dx, dy, sp["hair_hi"])
    if sp["style"] == "bald":
        put(a, hx - 3, 6, (190, 222, 210)); put(a, hx - 2, 5, (190, 222, 210))      # a glint on the crown
    if look:                                                 # the turned side: an ear, the cheek and nose in profile, one teal eye
        ex = hx + look * 3
        fill(a, ex - 1, 9, ex + 1, 12, SKIN_SH)              # the ear
        put(a, ex, 10, (60, 70, 74))
        put(a, hx + look * 6, 10, TEAL); put(a, hx + look * 6, 11, TEAL); put(a, hx + look * 6, 10, MINT)
        put(a, hx + look * 7, 12, SKIN); put(a, hx + look * 7, 13, SKIN)      # the nose past the cheek
    else:                                                    # ahead: the glowing earpieces on both sides
        put(a, hx - 7, 11, TEAL); put(a, hx + 7, 11, TEAL)
    # the chair: the back (a frame with a mesh), the seat edge, the lift, casters
    fill(a, cx - 8, 19, cx + 8, 29, CHAIR)                   # the back
    fill(a, cx - 8, 19, cx + 8, 19, CHAIR_HI); fill(a, cx - 8, 19, cx - 8, 29, CHAIR_HI)
    fill(a, cx + 7, 19, cx + 8, 29, CHAIR_SH)
    for y in range(20, 28, 2):                               # the mesh
        for x in range(cx - 6, cx + 6, 2):
            put(a, x + (y // 2) % 2, y, CHAIR_SH)
    fill(a, cx - 9, 29, cx + 9, 30, CHAIR_SH)                # the seat's edge
    fill(a, cx - 1, 31, cx + 1, 32, (150, 156, 180))         # the gas lift
    fill(a, cx - 8, 33, cx + 8, 33, CHAIR_SH)                # the base and two casters
    fill(a, cx - 9, 34, cx - 7, 34, (40, 40, 56)); fill(a, cx + 7, 34, cx + 9, 34, (40, 40, 56))
    return ink_outline(a)


def audience_sheet():
    rows = [np.concatenate([audience_cell(c, lk) for lk in (-1, 0, 1)], axis=1) for c in range(3)]
    return np.concatenate(rows, axis=0)


# ------------------------------------------------------------------ 4. the item icon
ICON = """
...pppyyy...
.ppnppyyyyy.
ppnnnpyyyyyy
pnnnnnyykkyy
ppnnppyyyyYy
ppnnppyYyyyy
eeeeeegggggg
eEeeeeGGGGGg
eeEeeegggggg
.eeEkegggggw
..eekkgggg..
.....bb.....
.....bb.....
.....BB.....
"""


def icon():
    spec = importlib.util.spec_from_file_location("items_v15n_build", B.REPO / "art" / "items-v15n" / "build.py")
    v15n = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v15n)
    art = ICON
    im = v15n.render(art)
    errs = v15n.check("duizendste_masker", art, im, "ny")     # (its four colours are the point: green and gold, as the duck's own)
    return im, errs


# ------------------------------------------------------------------ 5-6. strides and the summary
def main():
    written = []
    lean = np.asarray(Image.open(THEME / "anim" / "boss-nyarl-lean.png").convert("RGBA"))
    lean3 = np.asarray(Image.open(THEME / "anim" / "boss-nyarl-lean-c3.png").convert("RGBA"))
    for name, sh in (("boss-nyarl", lean), ("boss-nyarl-c3", lean3)):
        p = THEME / "characters" / f"{name}.png"
        B.save(walk_strip(sh, (56, 80), name), p)
        written.append(p)
    p = THEME / "props" / "nyarl-bulge.png"
    B.save(bulge_strip(), p); written.append(p)
    p = THEME / "props" / "audience.png"
    B.save(audience_sheet(), p); written.append(p)
    im, errs = icon()
    p = THEME / "props" / "icon-duizendste-masker.png"
    im.save(p); written.append(p)
    for e in errs:
        print("  ! icon:", e)
    anchors = json.loads((B.HERE / "anchors.json").read_text())
    summary = {"boss_nyarlathotep": {"sheets": {}}, "boss_buddy": {}}
    for base in SHEETS:
        steps, run = SD.measure(base, (56, 80), NYM.SOLE)
        ok = len(set(steps)) == 1 and len(set(run)) == 1
        print(f"{base:22s} walk {steps} run {run} {'ok' if ok else 'NOT CONSISTENT'}")
        fn = dict((t[0], t[5]) for t in NYM.NYARL_TYPES)[base]
        rows = fn()
        e = {"sheet": f"anim/{base}.png", "variants": {"3": f"anim/{base}-c3.png"}, "cell": [56, 80],
             "moves": MOVES[base], "tells": rows["tells"], "stride": [steps[0], run[0]]}
        if rows["aim"]:
            e["aim_sheet"] = f"anim/{base}-aim.png"
            e["aim"] = anchors.get(base, {})
        else:
            e["aim"] = {}
        summary["boss_nyarlathotep"]["sheets"][base] = e
    summary["boss_nyarlathotep"].update(
        sprite="characters/boss-nyarl.png", sprite_c3="characters/boss-nyarl-c3.png", walk_strip_frames=4,
        prop_row11_frame6="the empty lanyard and the signed resignation letter (dropped prop)",
        bulge={"path": "props/nyarl-bulge.png", "frame": [40, 24], "frames": 4, "floor_row": 21, "faces": "right",
               "order": ["crawl 1", "crawl 2", "swell 1 (the tell)", "swell 2 (the tell, biggest)"]},
        audience={"path": "props/audience.png", "cell": [32, 36], "grid": [3, 3],
                  "order": "rows: colleague 0 (bun, blue cardigan), 1 (bald, green shirt), 2 (red curls, mustard); "
                           "columns: head looking left, centre, right",
                  "row_fit": "13 seats = 416 px along the bottom wall of a 480 x 270 room"},
        icon="props/icon-duizendste-masker.png",
        # art round 4: the Town Hall's furniture (art/nyarl-props/build.py)
        arena={"av_rack": {"path": "props/av-rack.png", "size": [22, 52], "note": "a cover pillar, drawn twice (mid-left, mid-right)"},
               "projector": {"path": "props/projector.png", "size": [96, 40], "note": "on the back wall, lit and empty",
                             "slides": [f"props/projector-{k}.png" for k in range(5)],
                             "slide_order": ["lean", "team", "candour", "digital", "unmasked"]},
               "stage_lip": {"path": "props/stage-lip.png", "size": [32, 12], "tile": "horizontal",
                             "note": "the stage's front edge between the arena and the audience; row 11 is a half-transparent shadow"}})
    br = dict((t[0], t[5]) for t in B.TYPES)["boss-buddy"]()
    summary["boss_buddy"] = {"sheet": "anim/boss-buddy.png", "cracked_sheet": "anim/boss-buddy-cracked.png",
                             "variants": {"3": "anim/boss-buddy-c3.png"}, "cracked_variants": {"3": "anim/boss-buddy-cracked-c3.png"},
                             "cell": [56, 80], "rows": 17, "moves": BUDDY_MOVES, "tells": br["tells"],
                             "aim_sheet": "anim/boss-buddy-aim.png", "aim": anchors.get("boss-buddy", {}), "stride": [3, 6],
                             "row_sets": {"windup_d": [13, 3], "attack_d": [14, 3], "windup_e": [15, 3], "attack_e": [16, 3]}}
    for wn in B.WARN:
        print("  !", wn)
    for pth in written:
        im_ = Image.open(pth)
        print(f"{pth.relative_to(B.REPO)}  {im_.width}x{im_.height}")
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(summary, indent=1) + "\n")
        print("summary:", sys.argv[1])


if __name__ == "__main__":
    main()
