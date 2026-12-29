#!/usr/bin/env python3
"""Style A's figure groups (phase 2): a boss that is several people, laid out by rule from figures of their own.

The Picket Line (boss-picket, floor 4) is three protesters under one banner. The engine draws a boss as ONE figure (one
sprite, one foot point, one sheet in the layout of docs/reference/style-a.md §6), so its sheet is a group: each marcher
is a figure of its own (a "part" in build.py: its own walk and action pictures, its own rig, head lock, bob and hand
fixes, its own drift check), and this file lays the three side by side in every cell, under a banner on two poles that
is drawn here in code (one drawing, so it never changes between frames). Called by build.py's main; it writes
stylea/figures/<id>.png, <id>-glow.png, <id>-moves.png and <id>-moves-glow.png, and returns the figure's entry.

Layout, per row (fixes/<id>.json "group" may change any of it):
- front (d) and back (u): the three abreast, drummer, speaker, marcher in green from left to right on the screen in
  BOTH rows (so nobody changes place when the group turns; the bearers' back rows are mirrored, so the pole stays on
  the group's outside); the side row (s): single file facing right, the marcher in green in front, the drummer at the
  rear, the banner along the file between their poles (it faces the viewer, as a banner carried along a file does);
- the poles: through each bearer's raised fist (found in every drawing, `fist`), from under the fist to above the
  banner; the banner's corners follow the fists (a walk's bob, a pole thrust up), its tilt at most TILT pixels (the
  pole slides through the higher fist);
- the banner: cream cloth with an ink outline, folds, a rolled top edge and three symbols painted in rust red (a raised
  fist, a coffee cup, a heart); seen from behind its back, the paint showing through mirrored and faint; in the freed
  drawings it sags (column 14) and lies on the floor behind them (15).

Which drawing of each marcher a column shows (MAIN, MOVES): the group's own strike (picket_megaphone) is the speaker's
blow while the bearers stand; a move is what each does in it (the chant: all three at once). The cell is as wide as
the file and the banner need, a multiple of 4: wider than §5's boss cell, because three people stand in it.
"""
import json
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
OUT = ROOT / "themes" / "b_helpdesk" / "stylea"
FACINGS = ["s", "d", "u"]
INK = (0x14, 0x12, 0x1C)
CYAN = [(0x2D, 0xE2, 0xC4), (0xA8, 0xF0, 0xFF), (0x00, 0xE5, 0xFF), (0x12, 0xA5, 0xB0)]
NC = 25


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


# The groups: their parts, in screen order (left to right in the front and back rows; rear to front in the side row).
GROUPS = {
    "boss-picket": {
        "parts": ["picket-drum", "picket-mega", "picket-green"],
        # (each part's foot point from the group's, buffer pixels, per row)
        "dx": {"s": [-40, 0, 40], "d": [-33, 0, 33], "u": [-33, 0, 33]},
        "dy": {"s": [0, 0, 0], "d": [0, 0, 0], "u": [0, 0, 0]},
        # (drawn back to front; the speaker in front in the front row, behind in the back row)
        "order": {"s": [0, 1, 2], "d": [0, 2, 1], "u": [1, 0, 2]},
        # (parts drawn mirrored in a row: the bearers' back rows, so the raised fist is on the outside)
        "flip": {"u": [0, 1, 2]},
        # (which parts carry a pole, and on which side of their head the fist is looked for: "out" the group's outside,
        # "any" either side)
        "bearers": {"0": {"d": "left", "u": "left", "s": "any"}, "2": {"d": "right", "u": "right", "s": "any"}},
        # (a walk cycle's phase per part: the frame a part shows is (column + phase) % 8 in the walk)
        "phase": [0, 0, 0],
        "banner": {"h": 21, "gap": 3, "knob": 3, "below": 12},
        "hand": "picket-mega",
    },
}
TILT = 6
# The group's own strike and the rest of its main sheet: per column the part column each marcher shows
# ("c": the column itself; "rest": the ready stance and its breath, alternating with the column).
MAIN_ROLE = {"strike_by": 1}
# Moves: ten columns each (wind 5: the way in and four hold drawings; strike 4; recover 1), per column the part column of
# each marcher. "c" = the move's own column of the part's blow (16, 10, 17, 23, 24 / 11, 19, 20, 12 / 21), "r" = rest.
WIND, STRIKE, RECOVER = [16, 10, 17, 23, 24], [11, 19, 20, 12], [21]
BLOW = WIND + STRIKE + RECOVER
MOVES = {
    # the march: marking time in place (the windup, "paw"), then the march itself: the two contact drawings alternate
    "picket_march": [[8, 8, 8], [1, 1, 1], [3, 3, 3], [5, 5, 5], [7, 7, 7], [0, 0, 0], [4, 4, 4], [2, 2, 2], [6, 6, 6], [21, 21, 21]],
    # the banner wall ("cheer"): the marcher in green thrusts his pole up, the others cheer from their ready stance
    "picket_banner": [["r", "r", c] for c in BLOW],
    # the chant ("stomp"): all three at once
    "picket_chant": [[c, c, c] for c in BLOW],
    # the call ("beckon"): the drummer drums
    "picket_call": [[c, "r", "r"] for c in BLOW],
}


def rest_col(k):
    return 8 if k % 2 == 0 else 9


# ------------------------------------------------------------------ the banner, drawn in code

# The painted symbols, 11 x 11: "r" rust red paint, "d" its dark edge, "h" the heart's red, "k" the heart's dark, "w" a
# light dab of the cloth left in the paint.
SYMBOLS = {
    "fist": [
        "..ddddddd..",
        ".drrrrrrrd.",
        ".drdrdrdrd.",
        "ddrrrrrrrd.",
        "drrdrrrrrd.",
        "drrrrrrrrd.",
        ".ddrrrrrd..",
        "...drrrd...",
        "...drrrd...",
        "...drrrd...",
        "...ddddd...",
    ],
    "cup": [
        "...........",
        ".ddddddd...",
        ".drwwwrdd..",
        ".drrrrrd.d.",
        ".drrrrrd.d.",
        ".drrrrrdd..",
        ".drrrrrd...",
        "..drrrd....",
        "..ddddd....",
        "...........",
        "...........",
    ],
    "heart": [
        "...........",
        ".kk...kk...",
        "khhk.khhk..",
        "khwhkhhhk..",
        "khhhhhhhk..",
        ".khhhhhk...",
        "..khhhk....",
        "...khk.....",
        "....k......",
        "...........",
        "...........",
    ],
}
CLOTH = {"face": "#F4F1E8", "fold": "#E0CBA3", "top": "#C8B48E", "light": "#FFFFFF",
         "back": "#E0CBA3", "back_fold": "#C8B48E", "ghost": "#C8B48E",
         "r": "#C45623", "d": "#72301A", "h": "#E5484D", "k": "#9E2A36", "w": "#F4F1E8"}
WOOD = ["#A57438", "#7A4E2D"]


def _blit(canvas, img, x, y):
    """`img` (RGBA, alpha 0/255) onto `canvas` at (x, y), clipped."""
    h, w = img.shape[:2]
    H, W = canvas.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    src = img[y0 - y:y1 - y, x0 - x:x1 - x]
    m = src[..., 3] > 0
    canvas[y0:y1, x0:x1][m] = src[m]


def _outline(canvas, mask):
    pad = np.pad(mask, 1)
    grown = pad[1:-1, 1:-1] | pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    edge = grown & ~mask
    canvas[edge] = (*INK, 255)


def draw_pole(canvas, x, top, bottom):
    """A wooden pole two pixels wide from `top` to `bottom` (a knob of ink-outlined wood on top), with its ink outline."""
    if bottom <= top:
        return
    layer = np.zeros_like(canvas)
    layer[top:bottom, x - 1] = (*hx(WOOD[0]), 255)
    layer[top:bottom, x] = (*hx(WOOD[1]), 255)
    layer[top - 2:top, x - 1:x + 1] = (*hx(WOOD[0]), 255)
    m = layer[..., 3] > 0
    out = layer.copy()
    _outline(out, m)
    _blit(canvas, out, 0, 0)


def draw_banner(canvas, xl, xr, yl, yr, h, back=False, sag=0, wave=0):
    """The banner between two pole tops: its top edge from (xl, yl) to (xr, yr) (a straight line on the pixel grid), `h`
    rows tall, `sag` rows more in its middle (a cloth that hangs), `wave` (0-3): which fold is a row lower at the bottom."""
    W = xr - xl + 1
    layer = np.zeros_like(canvas)
    tops = []
    for i in range(W):
        t = i / max(W - 1, 1)
        top = int(round(yl + (yr - yl) * t))
        mid = 1.0 - abs(t - 0.5) * 2.0
        bot = top + h + int(round(sag * mid))
        # (the bottom edge moves a row at one fold of four: the cloth lives a little with the step)
        fold = int(t * 4) % 4
        if fold == wave and 0.08 < t < 0.92:
            bot += 1
        tops.append((top, bot))
        x = xl + i
        base = CLOTH["back"] if back else CLOTH["face"]
        foldc = CLOTH["back_fold"] if back else CLOTH["fold"]
        layer[top:bot, x] = (*hx(base), 255)
        # (three soft folds: a column of the shade colour from the top halfway down, a little offset per fold)
        if any(abs(t - f) < 0.6 / W for f in (0.25, 0.5, 0.75)):
            layer[top + 3:bot - 2, x] = (*hx(foldc), 255)
        # (the rolled top edge and a shaded lowest row)
        layer[top + 1, x] = (*hx(CLOTH["top"]), 255)
        layer[bot - 1, x] = (*hx(foldc), 255)
        if not back:
            layer[top, x] = (*hx(CLOTH["light"]), 255)
    # The symbols, painted at a third, the middle and two thirds of the cloth (seen from behind: mirrored, faint).
    names = ["fist", "cup", "heart"]
    if back:
        names = names[::-1]
    for k, nm in enumerate(names):
        cx = int(round(W * (k + 0.5) / 3.0))
        rows = SYMBOLS[nm]
        if back:
            rows = [r[::-1] for r in rows]
        for j, line in enumerate(rows):
            for i, ch in enumerate(line):
                if ch == ".":
                    continue
                x = cx - 5 + i
                if not 0 <= x < W:
                    continue
                top, bot = tops[x]
                y = top + 3 + j + (h - 3 - 11) // 2 - 1
                if y >= bot - 1:
                    continue
                c = CLOTH["ghost"] if back else CLOTH[ch]
                if back and ch in "w":
                    continue
                layer[y, xl + x] = (*hx(c), 255)
    m = layer[..., 3] > 0
    _outline(layer, m)
    _blit(canvas, layer, 0, 0)


def draw_banner_floor(canvas, xl, xr, y, back=False):
    """The banner dropped: a flat strip of cloth on the floor, its painted face up (seen at the game's steep angle as a
    band five rows deep), its poles beside it."""
    layer = np.zeros_like(canvas)
    for x in range(xl, xr + 1):
        layer[y:y + 5, x] = (*hx(CLOTH["back"] if back else CLOTH["face"]), 255)
        layer[y + 4, x] = (*hx(CLOTH["fold"]), 255)
        if (x - xl) % 9 in (0, 1) and not back:
            layer[y + 1:y + 4, x] = (*hx(CLOTH["r"]), 255)
    layer[y + 2, xl - 6:xl] = (*hx(WOOD[1]), 255)
    layer[y + 2, xr + 1:xr + 7] = (*hx(WOOD[1]), 255)
    m = layer[..., 3] > 0
    _outline(layer, m)
    _blit(canvas, layer, 0, 0)


# ------------------------------------------------------------------ the parts

class Part:
    def __init__(self, pid, meta):
        self.id = pid
        self.meta = meta
        self.px = np.array(Image.open(OUT / meta["sheet"]).convert("RGBA"))
        self.cw, self.ch = meta["cell"]
        self.foot = meta["foot"]

    def cell(self, r, c, flip=False):
        a = self.px[r * self.ch:(r + 1) * self.ch, c * self.cw:(c + 1) * self.cw].copy()
        fx, fy = self.foot
        if flip:
            a = a[:, ::-1]
            fx = self.cw - 1 - fx
        return a, (fx, fy)


def head_span(a):
    """The head's columns: the solid run at the row a sixth of the way down from the top of the drawing."""
    m = a[..., 3] > 0
    rows = np.where(m.any(1))[0]
    if not len(rows):
        return None
    top, bot = rows.min(), rows.max()
    y = top + max((bot - top) // 7, 2)
    xs = np.where(m[y])[0]
    return (xs.min(), xs.max(), top, bot) if len(xs) else None


def find_fist(a, side):
    """Where the raised fist is in a part's drawing: solid pixels in the upper part of the figure, outside the head's
    columns, on `side` ("left", "right" or "any"); returns (x, y) of the fist's middle column and top row, or None."""
    hs = head_span(a)
    if hs is None:
        return None
    hx0, hx1, top, bot = hs
    m = a[..., 3] > 0
    H = bot - top + 1
    band = m[top:top + int(H * 0.42)]
    cands = []
    for s in (("left",) if side == "left" else ("right",) if side == "right" else ("left", "right")):
        if s == "left":
            xs = [x for x in range(0, max(hx0 - 2, 0)) if band[:, x].any()]
        else:
            xs = [x for x in range(hx1 + 3, a.shape[1]) if band[:, x].any()]
        if len(xs) >= 2:
            # (the fist: the outermost few columns of what sticks out, its topmost row)
            far = xs[:4] if s == "left" else xs[-4:]
            ys = [int(np.where(band[:, x])[0].min()) for x in far]
            cands.append((len(xs), int(round(np.mean(far))), top + min(ys)))
    if not cands:
        return None
    n, x, y = max(cands)
    return (x, y)


# ------------------------------------------------------------------ the group

def compose(gid, parts_meta, fx=None):
    """Writes the group's sheets and returns its figures.json entry. parts_meta: part id -> its entry (build.py's)."""
    g = json.loads(json.dumps(GROUPS[gid]))
    for k, v in (fx or {}).get("group", {}).items():
        g[k] = v
    parts = [Part(pid, parts_meta[pid]) for pid in g["parts"]]
    fist_fix = (fx or {}).get("fist", {})
    BIG_W, BIG_H, FX, FY = 220, 170, 110, 150

    def layout(r, picks, kind):
        """One cell on a big canvas: picks = the part column per marcher; kind: "main", "freed", "hit". Returns the canvas
        and where the fists were (for the hand and the check)."""
        facing = FACINGS[r]
        canvas = np.zeros((BIG_H, BIG_W, 4), np.uint8)
        cells, fists = [], {}
        for i, p in enumerate(parts):
            a, (fx_, fy_) = p.cell(r, picks[i], i in g["flip"].get(facing, []))
            x0 = FX + g["dx"][facing][i] - fx_
            y0 = FY + g["dy"][facing][i] - fy_
            cells.append((a, x0, y0))
            side = g["bearers"].get(str(i), {}).get(facing)
            if side:
                manual = fist_fix.get(str(i), {}).get(facing, {}).get(str(picks[i]))
                got = tuple(manual) if manual else find_fist(a, side)
                if got is not None:
                    fists[i] = (got[0] + x0, got[1] + y0)
        return canvas, cells, fists

    # The banner's resting height per row: three rows above the highest head of the ready stance, poles at the fists.
    rest = {}
    for r, facing in enumerate(FACINGS):
        _, cells, fists = layout(r, [8, 8, 8], "main")
        tops = [y0 + int(np.where((a[..., 3] > 0).any(1))[0].min()) for a, x0, y0 in cells]
        rest[r] = {"bottom": min(tops) - g["banner"]["gap"], "fists": fists}

    def cell_for(r, picks, kind="main", col=0):
        facing = FACINGS[r]
        canvas, cells, fists = layout(r, picks, kind)
        b = g["banner"]
        rs = rest[r]
        bearers = sorted(int(k) for k in g["bearers"])
        xs, ys = [], []
        for i in bearers:
            f = fists.get(i) or rs["fists"].get(i)
            if f is None:
                # (no fist found even in the ready stance: the part's outer shoulder)
                a, x0, y0 = cells[i]
                hs = head_span(a)
                f = (x0 + (hs[0] - 3 if i == bearers[0] else hs[1] + 3), y0 + hs[2] + (hs[3] - hs[2]) // 3)
            base = rs["fists"].get(i, f)
            xs.append(f[0])
            ys.append(rs["bottom"] - b["h"] + (f[1] - base[1]))
        # (at most TILT rows between the two corners: the pole slides through the higher fist)
        if abs(ys[0] - ys[1]) > TILT:
            if ys[0] < ys[1]:
                ys[0] = ys[1] - TILT
            else:
                ys[1] = ys[0] - TILT
        back = facing == "u"
        wave = (col // 2) % 4
        if kind == "freed":
            if col == 15:
                floor_y = FY - 7
                draw_banner_floor(canvas, xs[0] + 2, xs[1] - 2, floor_y, back)
            else:
                # (sagging: both corners down, the left one further, the cloth hanging deep)
                draw_pole(canvas, xs[0], ys[0] + 10, ys[0] + b["h"] + b["below"] + 18)
                draw_pole(canvas, xs[1], ys[1] + 6, ys[1] + b["h"] + b["below"] + 14)
                draw_banner(canvas, xs[0], xs[1], ys[0] + 12, ys[1] + 8, b["h"], back, sag=4, wave=wave)
        else:
            for x, y, i in zip(xs, ys, bearers):
                f = fists.get(i) or rs["fists"].get(i) or (x, y + b["h"] + b["below"])
                draw_pole(canvas, x, y - b["knob"], f[1] + b["below"])
            draw_banner(canvas, xs[0], xs[1], ys[0], ys[1], b["h"], back, sag=1, wave=wave)
        for i in g["order"][facing]:
            a, x0, y0 = cells[i]
            _blit(canvas, a, x0, y0)
        return canvas, fists

    def picks_main(c):
        if c in WIND + STRIKE + RECOVER:
            return [rest_col(c), c, rest_col(c + 1)]
        if c < 8:
            return [(c + ph) % 8 for ph in g["phase"]]
        return [c, c, c]

    main = {}
    for r in range(3):
        for c in range(NC):
            kind = "freed" if c in (14, 15) else "main"
            main[(r, c)], _ = cell_for(r, picks_main(c), kind, c)
    moves = {}
    for name, cols in MOVES.items():
        for r in range(3):
            for k, spec in enumerate(cols):
                picks = [rest_col(k) if v == "r" else v for v in spec]
                moves[(name, r, k)], _ = cell_for(r, picks, "main", k)

    # One cell for all: as wide and as tall as the widest and tallest drawing needs, the foot point in its middle.
    def bbox(a):
        m = a[..., 3] > 0
        ys, xs = np.where(m)
        return xs.min(), xs.max(), ys.min(), ys.max()
    allc = list(main.values()) + list(moves.values())
    boxes = [bbox(a) for a in allc]
    half = int(max(max(FX - b_[0], b_[1] - FX) for b_ in boxes)) + 2
    top = int(FY - min(b_[2] for b_ in boxes)) + 2
    cw = (half * 2 + 3) // 4 * 4
    ch = (top + 1 + 3) // 4 * 4
    foot = (cw // 2, ch - 1)

    def crop(a):
        x0, y0 = FX - foot[0], FY - foot[1]
        return a[y0:y0 + ch, x0:x0 + cw]

    sheet = np.zeros((ch * 3, cw * NC, 4), np.uint8)
    for (r, c), a in main.items():
        sheet[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = crop(a)
    names = list(MOVES)
    msheet = np.zeros((ch * 3, cw * 10 * len(names), 4), np.uint8)
    for (name, r, k), a in moves.items():
        c = names.index(name) * 10 + k
        msheet[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = crop(a)
    for fx_op in (fx or {}).get("ops", []):
        pass  # (hand fixes on the group's own sheet: none so far; build.py's sheet_ops could be applied here)

    def glow(px, freed_cols=()):
        gl = np.zeros_like(px)
        m = np.zeros(px.shape[:2], bool)
        for c in CYAN:
            m |= (px[..., 0] == c[0]) & (px[..., 1] == c[1]) & (px[..., 2] == c[2]) & (px[..., 3] > 0)
        for c in freed_cols:
            m[:, c * cw:(c + 1) * cw] = False
        gl[m] = px[m]
        return gl
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet, "RGBA").save(OUT / "figures" / f"{gid}.png", optimize=True)
    Image.fromarray(glow(sheet, (14, 15)), "RGBA").save(OUT / "figures" / f"{gid}-glow.png", optimize=True)
    Image.fromarray(msheet, "RGBA").save(OUT / "figures" / f"{gid}-moves.png", optimize=True)
    Image.fromarray(glow(msheet), "RGBA").save(OUT / "figures" / f"{gid}-moves-glow.png", optimize=True)

    pm = parts_meta[g["parts"][0]]
    meta = {"sheet": f"figures/{gid}.png", "class": "boss", "cell": [cw, ch], "foot": list(foot), "cols": NC,
            "height": int(np.median([parts_meta[p]["height"] for p in g["parts"]])),
            "stride": float(np.median([parts_meta[p]["stride"] for p in g["parts"]])), "facings": FACINGS,
            "clips": {"walk": list(range(8)), "idle": [8, 9], "wind": WIND, "strike": STRIKE, "recover": RECOVER, "hit": [13, 22, 18], "freed": [14, 15]},
            "glow": f"figures/{gid}-glow.png", "group": g["parts"],
            # (the group's front and back drawings are never mirrored: the marchers keep their places and the banner its paint)
            "mirror_du": False}
    meta["moves"] = {name: {"sheet": f"figures/{gid}-moves.png", "glow": f"figures/{gid}-moves-glow.png", "cell": [cw, ch], "foot": list(foot),
                            "wind": [i * 10 + k for k in range(5)], "strike": [i * 10 + k for k in range(5, 9)], "recover": [i * 10 + 9]}
                     for i, name in enumerate(names)}
    # Where the group's own strike leaves the hand: the speaker's (his part's `hand`, moved to where he stands).
    hp = parts_meta.get(g["hand"], {}).get("hand", {})
    if hp:
        i = g["parts"].index(g["hand"])
        meta["hand"] = {f: [int(hp[f][0]) * (-1 if i in g["flip"].get(f, []) else 1) + g["dx"][f][i], int(hp[f][1]) + g["dy"][f][i]] for f in FACINGS if f in hp}
    # (the shadow under the whole file: as wide as the group, against a boss's own; game/main.gd reads it)
    meta["shadow"] = round(min(max((max(g["dx"]["d"]) - min(g["dx"]["d"]) + 30) / 53.0, 1.0), 3.0), 2)
    return meta


def remove_parts(data, gid):
    """The parts are not figures of the game: their sheets go, and their entries."""
    for pid in GROUPS[gid]["parts"]:
        data["figures"].pop(pid, None)
        for suffix in ("", "-glow"):
            p = OUT / "figures" / f"{pid}{suffix}.png"
            p.unlink(missing_ok=True)
            pathlib.Path(str(p) + ".import").unlink(missing_ok=True)
