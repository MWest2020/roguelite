"""Pieces that recolour the figure itself: one picture per hero, laid out as the hero's sheet,
made from that sheet (build.py). Shoes: the pixels of the hero's own shoes in other colours, so
they walk with the feet in every frame."""
import numpy as np
from scipy import ndimage as ndi

from lib import INK, RGB


# The columns in which the hero falls and lies (no feet on the floor there).
DOWN = (14, 15)


def _shoe_mask(fig: dict, src: np.ndarray) -> np.ndarray:
    """The shoes in every frame of a sheet: the hero's shoe colours wherever they are part of
    something in the lowest third of the frame's figure."""
    cw, ch = fig["cell"]
    foot = fig["foot"][1]
    # The shoe colours: what the lowest rows of the standing and walking frames show more of
    # than the knees do (a trouser leg's colour is no shoe colour), over all three facings.
    low, knee = {}, {}
    for r in range(3):
        for c in [k for k in range(fig["cols"]) if k not in DOWN]:
            cell = src[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            for rows, count in ((cell[foot - 3:foot], low), (cell[foot - 18:foot - 8], knee)):
                for p in rows.reshape(-1, 4):
                    if p[3] > 0 and tuple(p[:3]) != INK:
                        count[tuple(p[:3])] = count.get(tuple(p[:3]), 0) + 1
    cols = {k for k, n in low.items() if n >= 6 and n > 1.5 * knee.get(k, 0)}
    mask = np.zeros(src.shape[:2], bool)
    for r in range(3):
        for c in range(fig["cols"]):
            cell = src[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            is_shoe = np.zeros(cell.shape[:2], bool)
            for k in cols:
                is_shoe |= (cell[..., :3] == k).all(-1) & (cell[..., 3] > 0)
            solid = cell[..., 3] > 0
            rows = np.where(solid.any(1))[0]
            if not len(rows):
                continue
            lab, n = ndi.label(is_shoe)
            keep = np.zeros_like(is_shoe)
            for i in range(1, n + 1):
                part = lab == i
                ys = np.where(part.any(1))[0]
                # a shoe: small, and in the lower third of the figure
                if part.sum() >= 3 and ys.min() >= rows.max() - 9:
                    keep |= part
            if c not in DOWN:
                # And by shape (a walk built from parts draws a shoe in the leg's colours): the
                # lowest three rows of whatever ends within eight rows of the figure's soles.
                bottom = rows.max()
                for x in np.where(solid.any(0))[0]:
                    yb = np.where(solid[:, x])[0].max()
                    if yb >= bottom - 8:
                        for y in range(yb - 3, yb + 1):
                            if solid[y, x] and tuple(cell[y, x, :3]) != INK:
                                keep[y, x] = True
            mask[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = keep
    return mask


def _shoes(ramp: str, sole: str):
    def make(hero: str, fig: dict, src: np.ndarray) -> np.ndarray:
        mask = _shoe_mask(fig, src)
        out = np.zeros_like(src)
        lum = src[..., :3].astype(float) @ np.array([0.3, 0.59, 0.11])
        vals = sorted(set(np.round(lum[mask], 1)))
        # the shoe's own steps, dark to light, onto the new ramp (light, base, shade)
        for i, v in enumerate(vals):
            step = 2 - min(2, int(3 * i / max(len(vals), 1)))
            out[mask & (np.round(lum, 1) == v)] = (*RGB[ramp[step]], 255)
        below = np.zeros_like(mask)
        below[:-1] = mask[1:]
        solid_below = np.zeros_like(mask)
        solid_below[:-1] = (src[1:, :, :3] != np.array(INK)).any(-1) & (src[1:, :, 3] > 0)
        out[mask & ~below & ~solid_below] = (*RGB[sole], 255)
        return out
    return make


# Jonathan's start item (the Desk Hop): white running shoes with a cyan flash.
SNEAKERS = {"key": "sneakers", "sheet": _shoes("WCk", "w")}




def _wheels(letters: str, every: int = 2, recolour=None, bracket: str = ""):
    """Wheels under the soles (the one free row under a figure's feet), the shoes in other
    colours when `recolour` (a ramp and a sole) is given, and with `bracket` (two letters) the
    shoe's two lowest rows as the wheels' fork, so the piece shows on any shoe."""
    def make(hero: str, fig: dict, src: np.ndarray) -> np.ndarray:
        mask = _shoe_mask(fig, src)
        out = _shoes(*recolour)(hero, fig, src) if recolour else np.zeros_like(src)
        ch = fig["cell"][1]
        h, w = mask.shape
        if bracket:
            below1 = np.zeros_like(mask)
            below1[:-1] = mask[1:]
            below2 = np.zeros_like(mask)
            below2[:-2] = mask[2:]
            out[mask & ~below1] = (*RGB[bracket[1]], 255)
            out[mask & below1 & ~below2] = (*RGB[bracket[0]], 255)
        for y in range(h - 1):
            if (y + 1) % ch != fig["foot"][1]:
                continue                     # only on the floor line: a lifted foot shows no wheel
            for x in range(w):
                # under the ink of a sole that stands on the floor line
                if src[y, x, 3] > 0 and src[y + 1, x, 3] == 0 and y > 0 and mask[y - 1, x]:
                    k = (x // every) % len(letters)
                    if letters[k] != ".":
                        out[y + 1, x] = (*RGB[letters[k]], 255)
                        # (the wheel is two rows high: it takes the sole's ink row too)
                        out[y, x] = (*RGB[letters[k]], 255)
        return out
    return make


# Garments, per hero: the colours of what is worn on the chest (read off the sheets).
GARMENT = {
    "sysadmin": ["#16382B", "#22603A", "#3C9A48"],
    "eerstelijns": ["#ED812D", "#D9621A", "#C45623", "#A64C27", "#FF9F1C", "#72301A"],
    "hotdesker": ["#DCE6EC", "#C4C8CC", "#F4F1E8", "#99AFBA", "#828C91"],
    "vera": ["#D9A51E", "#C89440", "#A57438", "#8A6A10"],
}


# How far above the collar's anchor a top reaches (Hank's hood lies behind his head; Mike's
# hair has his waistcoat's colours and starts right above the collar).
RISE = {"sysadmin": 8, "eerstelijns": 1}


def _shirt(ramp: str, pattern):
    """The hero's own top in another cloth: its pixels keep their step (light, base, shade) and
    take the new ramp; `pattern(dx, dy)` (from the chest's anchor, so the print moves with the
    body) gives a letter or None."""
    def make(hero: str, fig: dict, src: np.ndarray) -> np.ndarray:
        cw, ch = fig["cell"]
        cols = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in GARMENT[hero]]
        lum = src[..., :3].astype(float) @ np.array([0.3, 0.59, 0.11])
        steps = sorted({round(float(np.array(c) @ np.array([0.3, 0.59, 0.11])), 1) for c in cols})
        out = np.zeros_like(src)
        for r, row in enumerate(fig["facings"]):
            for c in range(fig["cols"]):
                cell = src[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
                m = np.zeros(cell.shape[:2], bool)
                for k in cols:
                    m |= (cell[..., :3] == k).all(-1) & (cell[..., 3] > 0)
                tx, ty = fig["anchors"]["torso"][row][c]
                ny = fig["anchors"]["neck"][row][c][1]
                ys, xs = np.mgrid[0:ch, 0:cw]
                # the chest and the sleeves: from the collar to the hips
                whole = m.copy()
                m &= (ys >= ny - RISE.get(hero, 2)) & (ys <= ty + 13)
                lab, n = ndi.label(m)
                keep = np.zeros_like(m)
                for i in range(1, n + 1):
                    part = lab == i
                    py, px = np.where(part)
                    near = (np.hypot(px - tx, py - ty)).min()
                    if near <= 12 and not (hero == "hotdesker" and part.sum() < 30 and (np.abs(px - tx) > 5).all()):
                        keep |= part
                # A sleeve that is raised over the collar belongs to the top it is joined to (not for
                # Mike: his hair would join in).
                if hero != "eerstelijns":
                    wl, wn = ndi.label(whole)
                    for i in range(1, wn + 1):
                        if (keep & (wl == i)).any():
                            keep |= wl == i
                o = out[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
                cl = lum[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
                for y, x in zip(*np.where(keep)):
                    i = steps.index(round(float(cl[y, x]), 1))
                    step = 2 - min(2, int(3 * i / len(steps)))
                    letter = ramp[step]
                    p = pattern(x - tx, y - ty)
                    if p is not None:
                        letter = p
                    o[y, x] = (*RGB[letter], 255)
        return out
    return make


def _flowers(dx: int, dy: int):
    if dy % 3 == 0 and (dx + dy // 3 * 2) % 4 == 0:
        return "y"
    if dy % 3 == 1 and (dx + 2 + dy // 3 * 2) % 4 == 0:
        return "l"
    return None


def _stripes(dx: int, dy: int):
    return "P" if dx % 3 == 0 else None


# The loud shirt: red with yellow flowers and green leaves.
LOUDSHIRT = {"key": "loudshirt", "sheet": _shirt("Rrq", _flowers)}
# The pyjama top: pale blue, white stripes.
PYJAMA = {"key": "pyjama", "sheet": _shirt("AAa", _stripes)}
# Rollerblades: red boots on a row of wheels.
SKATES = {"key": "skates", "sheet": _wheels("d5", 2, ("Rrq", "S"))}
# The office chair's castors under the shoes.
CASTORS = {"key": "castors", "sheet": _wheels("S5.", 2, None, "St")}
# The wobbly wheel: a trolley wheel under each shoe, amber.
WOBBLE = {"key": "wobblewheel", "sheet": _wheels("on", 3, None, "Oo")}
# Slippers: soft and pink.
SLIPPERS = {"key": "slippers", "sheet": _shoes("Iih", "i")}

PIECES = [SNEAKERS, LOUDSHIRT, PYJAMA, SKATES, CASTORS, WOBBLE, SLIPPERS]
