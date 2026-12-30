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
  banner; the banner's corners follow the fists (a walk's bob, a pole thrust up), its tilt at most TILT pixels and never onto a head (the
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
        # (phase 3: in the side row the speaker walks at the head of the file, his megaphone forward and clear; it
        # pointed into the back of the marcher in green, f4 gate r3)
        "dx": {"s": [-44, 44, 0], "d": [-33, 0, 33], "u": [-33, 0, 33]},
        "dy": {"s": [0, 0, 0], "d": [0, 0, 0], "u": [0, 0, 0]},
        # (drawn back to front; the speaker in front in the front row, behind in the back row)
        "order": {"s": [0, 2, 1], "d": [0, 2, 1], "u": [1, 0, 2]},
        # (parts drawn mirrored in a row: the bearers' back rows, so the raised fist is on the outside)
        "flip": {"u": [0, 1, 2]},
        # (which parts carry a pole, and on which side of their head the fist is looked for ("any": either side): the
        # group's outside in the front and back rows, in front of the face in the side row)
        "bearers": {"0": {"d": "left", "u": "left", "s": "right"}, "2": {"d": "right", "u": "right", "s": "right"}},
        # (a walk cycle's phase per part: the frame a part shows is (column + phase) % 8 in the walk)
        "phase": [0, 0, 0],
        "banner": {"h": 21, "gap": 3, "knob": 3, "below": 12},
        "hand": "picket-mega",
        # (phase 3, f4 gate 2: where the group's own strike, the megaphone's slogans, leaves: the bell, measured on
        # the composed sheet's strike columns (11, 19, 20, 12); the speaker's part hand moved by dx put the side
        # row's at his belly, 44 px short of the bell. The back row keeps the computed point: the bell is not seen.)
        "hand_at": {"s": [66, -39], "d": [4, -40]},
    },
}
TILT = 14
SLIDE = 3
LIFT = 4
# The drummer's stick through a march's four beats (front and back): on the drum as the left knee comes up (his blow's
# contact, column 11), resting (the stance), raised as the right knee comes up (the blow's pull-back, 10), resting.
DRUM_BEAT = {"picket-drum": {0: 11, 2: 10}}
# The group's own strike and the rest of its main sheet: per column the part column each marcher shows
# ("c": the column itself; "rest": the ready stance and its breath, alternating with the column).
MAIN_ROLE = {"strike_by": 1}
# Moves: ten columns each (wind 5: the way in and four hold drawings; strike 4; recover 1), per column the part column of
# each marcher. "c" = the move's own column of the part's blow (16, 10, 17, 23, 24 / 11, 19, 20, 12 / 21), "r" = rest.
WIND, STRIKE, RECOVER = [16, 10, 17, 23, 24], [11, 19, 20, 12], [21]
BLOW = WIND + STRIKE + RECOVER
# A bearer's windup that keeps his fist on the pole: the ready stance two and three pixels lower (the build's 21 and 18).
DIP = [21, 18, 21, 18, 21]
MOVES = {
    # the march: marking time in place (the windup, "paw": a four-beat step by rule, group.Part.march, each marcher a
    # beat after the one beside him), then the march itself. Its blow is the whole four-beat cycle (MOVE_META strike_cycle: the engine plays every strike drawing in turn,
    # four ticks each, and the last in the recovery): the drummer and the marcher in green in step, the speaker on the
    # other foot, all three feet down in the last drawing; the recovery the ready stance. (Phase 2 had the walk's two
    # contact drawings here, all three in step: from the front the legs barely changed and the group slid, f4 gate r3.)
    "picket_march": [[8, 8, 8]] + [["m%d" % (b + i) for i in range(3)] for b in range(4)]
                    + [["m%d" % j, "m%d" % (j + 2), "m%d" % j] for j in range(4)] + [[8, 8, 8]],
    # the banner wall ("cheer"): the marcher in green thrusts his pole up, the others cheer from their ready stance. His
    # windup is a dip with the fist still up on the pole (DIP), not his own crouch: there the fist comes down to the
    # shoulder and the pole stood on without a hand (floor 4's gate, round 1)
    "picket_banner": [["r", "r", c] for c in DIP + STRIKE + RECOVER],
    # the chant ("stomp"): all three at once (the bearer in green dips, as above)
    "picket_chant": [[c, c, d] for c, d in zip(BLOW, DIP + STRIKE + RECOVER)],
    # the call ("beckon"): the drummer drums
    "picket_call": [[c, "r", "r"] for c in BLOW],
}


# What a move's entry in figures.json says beyond its columns (phase 3: the march's blow cycles all four drawings).
MOVE_META = {"picket_march": {"strike_cycle": True}}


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


def draw_pole(canvas, x, top, bottom, x_top=None):
    """A wooden pole two pixels wide from (x, bottom) up to (x_top, top) (a pole pushed out of the upright leans: a
    straight line on the pixel grid), a knob on top, with its ink outline."""
    if bottom <= top:
        return
    x_top = x if x_top is None else x_top
    layer = np.zeros_like(canvas)
    for y in range(top, bottom):
        t = (bottom - 1 - y) / max(bottom - 1 - top, 1)
        xx = int(round(x + (x_top - x) * t))
        layer[y, xx - 1] = (*hx(WOOD[0]), 255)
        layer[y, xx] = (*hx(WOOD[1]), 255)
    layer[top - 2:top, x_top - 1:x_top + 1] = (*hx(WOOD[0]), 255)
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
        if isinstance(c, str) and c.startswith("m"):
            return self.march(r, int(c[1:]), flip)
        a = self.px[r * self.ch:(r + 1) * self.ch, c * self.cw:(c + 1) * self.cw].copy()
        fx, fy = self.foot
        if flip:
            a = a[:, ::-1]
            fx = self.cw - 1 - fx
        return a, (fx, fy)

    def march(self, r, k, flip=False):
        """Phase 3 (f4 gate r3: the march slid, the legs barely changed): a marching step by rule, k = 0..3 of a cycle:
        0 the left knee up, 1 both feet down, 2 the right knee up, 3 both feet down (left and right on the screen). From
        the side the walk's own drawings (contact, passing, contact, passing: the side walk shows its steps). From the
        front and behind the ready stance (column 8) with the lower leg of one side lifted LIFT pixels (the knee bends,
        the foot leaves the floor) and the body above the hips a pixel higher on that beat, so the banner in the fists
        rises a pixel with every step."""
        k %= 4
        if r == 0:
            return self.cell(r, 2 * k, flip)
        a, (fx, fy) = self.cell(r, 8, flip)
        m = a[..., 3] > 0
        rows = np.where(m.any(1))[0]
        H = fy - rows.min()
        knee = fy - int(round(H * 0.24))
        hip = fy - int(round(H * 0.40))
        arms = DRUM_BEAT.get(self.id, {}).get(k)
        if arms is not None:
            # (the drummer beats the drum on the step: above the hips the drawing of his blow that has the stick where
            # this beat wants it, under them the stance's legs)
            up, _ = self.cell(r, arms, flip)
            a = a.copy()
            a[:hip + 1] = up[:hip + 1]
        if k in (1, 3):
            return a, (fx, fy)
        out = a.copy()
        cols = slice(0, fx) if k == 0 else slice(fx, a.shape[1])
        low = a[knee:fy + 1, cols].copy()
        out[knee:fy + 1, cols] = 0
        lm = low[..., 3] > 0
        dst = out[knee - LIFT:fy + 1 - LIFT, cols]
        dst[lm] = low[lm]
        # (the body a pixel up on the step: the rows above the hips move up, the hip row is drawn twice)
        body = out[:hip + 1].copy()
        out[:hip] = body[1:hip + 1]
        return out, (fx, fy)


def head_span(a):
    """The head's columns: at the row a seventh of the way down from the top of the drawing, the solid run under the
    middle of the hair's top (a raised fist beside the head is another run on that row)."""
    m = a[..., 3] > 0
    rows = np.where(m.any(1))[0]
    if not len(rows):
        return None
    top, bot = rows.min(), rows.max()
    y = top + max((bot - top) // 7, 2)
    crown = np.where(m[top:top + 3].any(0))[0]
    cx = int(np.median(crown))
    if not m[y, cx]:
        xs = np.where(m[y])[0]
        if not len(xs):
            return None
        cx = int(xs[np.argmin(np.abs(xs - cx))])
    x0 = x1 = cx
    while x0 > 0 and m[y, x0 - 1]:
        x0 -= 1
    while x1 < m.shape[1] - 1 and m[y, x1 + 1]:
        x1 += 1
    return (x0, x1, top, bot)


def find_fist(a, side):
    """Where the raised fist is in a part's drawing: the HIGHEST thing in the upper part of the figure outside the head's
    columns, on `side` ("left", "right" or "any": the side whose highest point is higher); a tentacle or a shoulder lies
    lower than a fist held up at the ear. Returns (x, y): the middle of the fist's columns and its top row, or None."""
    hs = head_span(a)
    if hs is None:
        return None
    hx0, hx1, top, bot = hs
    m = a[..., 3] > 0
    H = bot - top + 1
    band = m[top:top + int(H * 0.42)]
    cands = []
    for s in (("left",) if side == "left" else ("right",) if side == "right" else ("left", "right")):
        xs = [x for x in range(0, max(hx0 - 1, 0)) if band[:, x].any()] if s == "left" else \
             [x for x in range(hx1 + 2, a.shape[1]) if band[:, x].any()]
        if len(xs) < 2:
            continue
        tops = {x: int(np.where(band[:, x])[0].min()) for x in xs}
        y = min(tops.values())
        # (the fist: the columns whose top is within two rows of the highest, joined to it)
        best = [x for x in xs if tops[x] <= y + 2]
        x0 = min(best, key=lambda x: (tops[x], abs(x - np.mean(best))))
        run = [x0]
        for step in (-1, 1):
            x = x0 + step
            while x in tops and tops[x] <= y + 3:
                run.append(x)
                x += step
        cands.append((-y, int(round(np.mean(run))), top + y))
    if not cands:
        return None
    _, x, y = max(cands)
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
        xs, ys, fx_ = [], [], []
        for i in bearers:
            f = fists.get(i) or rs["fists"].get(i)
            if f is None:
                # (no fist found even in the ready stance: the part's outer shoulder)
                a, x0, y0 = cells[i]
                hs = head_span(a)
                f = (x0 + (hs[0] - 3 if i == bearers[0] else hs[1] + 3), y0 + hs[2] + (hs[3] - hs[2]) // 3)
            base = rs["fists"].get(i, f)
            # (the banner's corner keeps its place across within SLIDE pixels: a fist that goes further pushes the pole
            # out of the upright, the cloth does not stretch)
            fx_.append(f[0])
            xs.append(base[0] + max(-SLIDE, min(SLIDE, f[0] - base[0])))
            ys.append(rs["bottom"] - b["h"] + (f[1] - base[1]))
        # (the corners follow the fists, so a bearer who crouches takes his end of the banner down with him, the pole
        # in his hand; at most TILT rows between the two corners, and the cloth never comes down onto a head of THIS
        # drawing: where it would, the lower corner goes up again and its pole slides through the fist)
        if abs(ys[0] - ys[1]) > TILT:
            if ys[0] < ys[1]:
                ys[1] = ys[0] + TILT
            else:
                ys[0] = ys[1] + TILT
        heads = []
        for a, x0, y0 in cells:
            hs = head_span(a)
            if hs is not None:
                heads.append(((hs[0] + hs[1]) / 2.0 + x0, hs[2] + y0))
        for _ in range(40):
            bad = None
            for hxm, htop in heads:
                t = min(max((hxm - xs[0]) / max(xs[1] - xs[0], 1), 0.0), 1.0)
                if ys[0] + (ys[1] - ys[0]) * t + b["h"] + 1 > htop - 2:
                    bad = t
                    break
            if bad is None:
                break
            k = 0 if (ys[0] > ys[1] or (ys[0] == ys[1] and bad < 0.5)) else 1
            ys[k] -= 1
        back = facing == "u"
        wave = (col // 2) % 4
        if kind == "freed":
            if col == 15:
                floor_y = FY - 7
                draw_banner_floor(canvas, xs[0] + 2, xs[1] - 2, floor_y, back)
            else:
                # (sagging: the poles lean out, both corners a little down, the left one further, the cloth hanging; it
                # stays clear of the heads)
                draw_pole(canvas, xs[0] - 2, ys[0] + 4, ys[0] + b["h"] + b["below"] + 18, xs[0] - 6)
                draw_pole(canvas, xs[1] + 2, ys[1] + 2, ys[1] + b["h"] + b["below"] + 14, xs[1] + 5)
                draw_banner(canvas, xs[0] - 6, xs[1] + 5, ys[0] + 5, ys[1] + 3, b["h"] - 2, back, sag=3, wave=wave)
        else:
            for x, y, i, xf in zip(xs, ys, bearers, fx_):
                f = fists.get(i) or rs["fists"].get(i) or (x, y + b["h"] + b["below"])
                draw_pole(canvas, xf, y - b["knob"], f[1] + b["below"], x)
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
                            "wind": [i * 10 + k for k in range(5)], "strike": [i * 10 + k for k in range(5, 9)], "recover": [i * 10 + 9],
                            **MOVE_META.get(name, {})}
                     for i, name in enumerate(names)}
    # Where the group's own strike leaves the hand: the speaker's (his part's `hand`, moved to where he stands).
    hp = parts_meta.get(g["hand"], {}).get("hand", {})
    if hp:
        i = g["parts"].index(g["hand"])
        meta["hand"] = {f: [int(hp[f][0]) * (-1 if i in g["flip"].get(f, []) else 1) + g["dx"][f][i], int(hp[f][1]) + g["dy"][f][i]] for f in FACINGS if f in hp}
    for f, at in g.get("hand_at", {}).items():
        meta.setdefault("hand", {})[f] = list(at)
    # (the shadow under the whole file: as wide as the group, against the boss shadow style A draws
    # (26 units, 26 x 4/3 buffer pixels: game/main.gd _shadow_child); game/main.gd reads it)
    meta["shadow"] = round(min(max((max(g["dx"]["d"]) - min(g["dx"]["d"]) + 30) / (26.0 * 4.0 / 3.0), 1.0), 3.0), 2)
    return meta


def remove_parts(data, gid):
    """The parts are not figures of the game: their sheets go, and their entries."""
    for pid in GROUPS[gid]["parts"]:
        data["figures"].pop(pid, None)
        for suffix in ("", "-glow"):
            p = OUT / "figures" / f"{pid}{suffix}.png"
            p.unlink(missing_ok=True)
            pathlib.Path(str(p) + ".import").unlink(missing_ok=True)
