#!/usr/bin/env python3
"""v0.14 detail pass over everything v0.13 left in the old format (code only, no image model).

Mark, 17 Dec 2026, on v0.13: "NPCs like the janitor and the other guy are still in the old sprite
format" -> "bring all NPCs, bosses and remaining enemies to the v0.13 detail level", and "clearer
sprite details (like the clarity of a top-down roguelite with readable silhouettes)".

The same chain as art/detail-v13/build.py (its functions are loaded, not copied): every sprite is
re-reduced from our own model sheet (art/model-sheets/raw) with 15 colours (v0.10-v0.12: 8 or
the v0.3 reduction), one strict noise pass, the top-left form light, a solid ink outline, the floor
shadow and the step (or hover) cycle; then the v0.12 head (art/chibi-v12 chibi_frame) for the
humanoids, the v0.12 box scale for De Grote Printer, and the corruption variants carried over from
v0.10 (art/clean-v11 transfer_variant).

Sizes, so the Core's hitboxes stay valid (sprites never touch the sim):
* the bosses, the elder Greats, C.T.H.U.L.H.U. and the familiars at their own v0.10 height (same
  footprint as v0.13 within a pixel or two);
* the NPCs (the canteen host, the janitor, the colleague) at the colleagues' height (x1.18, as
  v0.13 did for the colleagues and the players: they stood a head shorter than everyone else);
* De Melding at its v0.11 size (x1.18).
De Chief Purpose Officer keeps the v0.10 rainbow scarf, lanyard, badge and heart redrawn on the
grid (art/characters/build.py EDITS); her grey "1 July" look is greyed from the new strip again
(the rainbow pixels by nearest colour). The canteen host's eldritch stages e1-e3 and the bosses'
c3 are carried over from v0.10 like the colleagues' c1-c3.
De Zwam, the duck and the fan were drawn on the grid (art/spawner, art/props-v03): they get the
form light only.

Old sprites are read from git, so a re-run gives the same files.
Run: uv run --quiet --with numpy --with pillow --with scipy python art/detail-v14/build.py [name ...]
Writes: themes/b_helpdesk/characters/*.png, docs/images/v0.14/art-detail-before-after.png
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
THEME = REPO / "themes" / "b_helpdesk"
CHAR_DIR = THEME / "characters"
DOCS = REPO / "docs" / "images" / "v0.14"
V13 = "6a90bec"   # main after v0.13 (#80, #82, #83): the "before"
FRAMES = 4


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dv = _load("detail13", "art/detail-v13/build.py")
cv, ch, cb = dv.cv, dv.ch, dv.cb
INK = cb.INK

NPCS = ["npc-collega", "npc-concierge", "npc-kantine"]
BOSSES = ["boss-manager", "boss-hr", "boss-kater", "boss-ambitie", "boss-klant", "boss-ceo", "boss-cfo",
          "boss-cto", "boss-purpose"]
BOXES = ["boss-printer"]
NO_HEAD = ["great-meeting", "great-deepsea", "great-deadline", "boss-cthulhu", "snort", "snorkast", "de-melding"]
GRID = ["de-zwam", "duck", "fan"]
SCALE = {n: 1.18 for n in NPCS + ["de-melding"]}
# Karen's crop catches two scraps of the first view's receipt (a floating "!" by her feet): keep
# only the biggest shape, as art/characters/build.py does for the floor-4 sheets.
EXTRA_OPTS = {"boss-klant": {"largest": True}}
VARIANTS = ["c1", "c2", "c3", "e1", "e2", "e3"]
for v in ("e1", "e2", "e3"):
    cv.STAGES.setdefault(v, (0, 0))


def figure(name: str) -> Image.Image:
    """One sprite reduced with detail at its height (x SCALE), outlined, padded and stepping."""
    entry = next(c for c in cb.CHARS if c[0] == name)
    key, raw, height, keep = entry[:4]
    opts = dict(entry[4]) if len(entry) > 4 else {}
    opts.update(EXTRA_OPTS.get(name, {}))
    cb.TEAL_STRICT = bool(opts.get("teal_strict"))
    view, bg = dv.view_of(raw, opts)
    new_h = round(height * SCALE.get(name, 1.0))
    px = dv.reduce_detail(view, bg, new_h, keep)
    sp = Image.fromarray(px, "RGBA")
    if opts.get("largest"):
        sp = cb.largest_shape(sp)
    if "warm_to" in opts:
        sp = cb.warm_to(sp, opts["warm_to"])
    if "off_orange" in opts:
        sp = cb.off_orange(sp, opts["off_orange"])
    sp = cb.lift_darks(sp, amount=0.5, below=160)
    arr = np.asarray(sp).copy()
    arr = dv.form_light(arr, dv.signal(arr))
    sp = cv.outline(cv.trim_lone(arr))
    edits = cb.EDITS.get(key, [])
    if edits and SCALE.get(name, 1.0) == 1.0:
        # the grid edits were made on the v0.10 reduction of the same sheet at the same height
        # (outline included, before the shadow pad): the same grid, so they land again
        sp = sp.copy()
        p = sp.load()
        for x, y, c in edits:
            if 0 <= x < sp.width and 0 <= y < sp.height:
                p[x, y] = tuple(c) + (255,)
    return cb.hover_frames(cb.shadow_pad(sp)) if opts.get("float") else cb.walk_frames(cb.shadow_pad(sp))


def variants_of(name: str, base11: Image.Image) -> dict:
    old10 = dv.git_png(dv.V10, f"characters/{name}.png")
    out = {}
    for stage in VARIANTS:
        ov = dv.git_png(dv.V10, f"characters/{name}-{stage}.png")
        if ov is not None and old10 is not None:
            out[stage] = cv.transfer_variant(old10, ov, base11, stage)
    return out


def build(name: str) -> tuple[Image.Image, Image.Image]:
    before = dv.git_png(V13, f"characters/{name}.png")
    base = figure(name)
    variants = variants_of(name, base)
    if name in NPCS or name in BOSSES:
        out, vout, _ = dv.chibi(base, variants)
    elif name in BOXES:
        out, vout = dv.box_scale(base, variants)
    else:
        out, vout = base, variants
    out.save(CHAR_DIR / f"{name}.png", optimize=True)
    for v, img in vout.items():
        img.save(CHAR_DIR / f"{name}-{v}.png", optimize=True)
    print("wrote", name, before.size if before else None, "->", out.size, sorted(vout))
    return before, out


def grey_purpose() -> None:
    """The "1 July" look: every pixel of a rainbow stripe colour turns to that stripe's grey
    (art/corruption-v10 GREY_LT / GREY_DK)."""
    cr = _load("corr10", "art/corruption-v10/build.py")
    im = Image.open(CHAR_DIR / "boss-purpose.png").convert("RGBA")
    px = np.asarray(im).copy()
    src, dst = [], []
    for i, (lt, dk) in enumerate(cb.RAINBOW):
        src += [lt, dk]
        dst += [cr.GREY_LT[i], cr.GREY_DK[i]]
    src = np.array(src, float)
    rgb = px[..., :3].astype(float)
    d = ((rgb[..., None, :] - src[None, None]) ** 2).sum(-1)
    idx = d.argmin(-1)
    # exact colours only: the grid edits keep RAINBOW's values through the head transform and the
    # step (nearest-neighbour copies), and the heart's reds (close to the red stripe) stay red
    near = (d.min(-1) < 1) & (px[..., 3] > 0)
    for k in range(len(dst)):
        px[near & (idx == k), :3] = dst[k]
    assert near.sum() > 0
    Image.fromarray(px, "RGBA").save(CHAR_DIR / "boss-purpose-grijs.png", optimize=True)
    print("wrote boss-purpose-grijs", int(near.sum()), "rainbow pixels greyed")


def grid_light(name: str) -> tuple[Image.Image, Image.Image]:
    """Sprites drawn on the grid: the form light per frame, from the v0.13 file."""
    before = dv.git_png(V13, f"characters/{name}.png")
    a = np.asarray(before).copy()
    fw = a.shape[1] // FRAMES
    for k in range(FRAMES):
        f = a[:, k * fw:(k + 1) * fw]
        solid = f.copy()
        solid[f[..., 3] < 255] = 0          # leave the half-alpha floor shadow alone
        ink = (np.abs(f[..., :3].astype(int) - np.array(INK)).sum(-1) < 30) & (f[..., 3] == 255)
        inner = solid.copy()
        inner[ink] = 0                       # light the body inside its outline
        lit = dv.form_light(inner, dv.signal(inner) | (inner[..., 3] == 0))
        m = inner[..., 3] == 255
        f[m] = lit[m]
        a[:, k * fw:(k + 1) * fw] = f
    out = Image.fromarray(a, "RGBA")
    out.save(CHAR_DIR / f"{name}.png", optimize=True)
    print("wrote", name, "(form light)")
    return before, out


# --- The Picket Line (v0.14, a new floor-4 boss) ---------------------------------------------------
PICKET_H = 74      # banner top to feet, game pixels (the bosses stand 60 + their v0.12 head)
INDIGO = -45       # degrees: the hoodie's teal turns a leaf green (teal is the possession signal)


def picket_sheet() -> tuple[Image.Image, tuple]:
    """The group's sheet (one view), prepared: the possessed eyes (a pale cyan glow on the sheet)
    become the exact possessed teal so the reduction keeps them; every other teal pixel (the right
    marcher's hoodie) is turned leaf green, so only the eyes carry the signal."""
    import colorsys
    im = Image.open(REPO / "art" / "model-sheets" / "raw" / "ms14-picket.jpg").convert("RGB")
    a = np.asarray(im).astype(int).copy()
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    eye = (g > 215) & (b > 200) & (r < 215) & (g - r > 28)
    teal = cb.is_teal(a.astype(float)) & ~eye
    ys, xs = np.where(teal)
    for y, x in zip(ys, xs):
        h, l, s_ = colorsys.rgb_to_hls(*(a[y, x] / 255.0))
        rr, gg, bb = colorsys.hls_to_rgb((h + INDIGO / 360.0) % 1.0, l, s_)
        a[y, x] = (int(rr * 255), int(gg * 255), int(bb * 255))
    a[eye] = cb.TEAL_HI
    im = Image.fromarray(a.astype(np.uint8), "RGB")
    bg = im.getpixel((8, 8))
    # The navy trousers are almost the sheet's slate background: the background is what a flood
    # fill from the corners reaches; every other pixel near the background colour is darkened,
    # so the reduction's mask keeps the legs.
    from PIL import ImageDraw
    probe = im.copy()
    for xy in ((0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)):
        ImageDraw.floodfill(probe, xy, (255, 0, 255), thresh=14)
    is_bg = (np.asarray(probe) == np.array((255, 0, 255))).all(2)
    a = np.asarray(im).astype(int).copy()
    diff = np.abs(a - np.array(bg)).sum(2)
    close = (diff < 48) & (diff >= 16) & ~is_bg
    a[close] = (a[close] * 0.45).astype(int)
    im = Image.fromarray(a.astype(np.uint8), "RGB")
    m = np.abs(np.asarray(im).astype(int) - np.array(bg)).sum(2) >= 48
    ys, xs = np.where(m)
    box = (xs.min(), ys.min(), xs.max(), ys.max())
    return im.crop((box[0] - 8, box[1] - 8, box[2] + 8, box[3] + 8)), bg


def build_picket() -> tuple[None, Image.Image]:
    view, bg = picket_sheet()
    px = dv.reduce_detail(view, bg, PICKET_H, ["teal"])
    sp = cb.largest_shape(Image.fromarray(px, "RGBA"))
    sp = cb.lift_darks(sp, amount=0.5, below=160)
    arr = np.asarray(sp).copy()
    arr = dv.form_light(arr, dv.signal(arr))
    sp = cv.outline(cv.trim_lone(arr))
    strip = cb.walk_frames(cb.shadow_pad(sp))
    strip.save(CHAR_DIR / "boss-picket.png", optimize=True)
    # c3, as the other bosses' third corruption stage: the possession spreads (art/corruption c3
    # look, drawn here): a void-violet tint creeping up from the feet, teal glints on the banner
    # poles, the banner's pictograms glowing teal.
    c3 = corrupt_c3(strip)
    c3.save(CHAR_DIR / "boss-picket-c3.png", optimize=True)
    print("wrote boss-picket", strip.size, "and -c3", c3.size)
    return None, strip


VOID = (58, 36, 102)


def corrupt_c3(strip: Image.Image) -> Image.Image:
    a = np.asarray(strip).copy()
    fw = a.shape[1] // FRAMES
    for k in range(FRAMES):
        f = a[:, k * fw:(k + 1) * fw]
        solid = f[..., 3] == 255
        ys, xs = np.where(solid)
        top, bottom = ys.min(), ys.max()
        ink = np.abs(f[..., :3].astype(int) - np.array(INK)).sum(-1) < 30
        body = solid & ~ink & ~dv.signal(f)
        for y in range(top, bottom + 1):
            t = (y - top) / max(bottom - top, 1)
            w = max(0.0, (t - 0.55) / 0.45) * 0.55       # the lower legs go void violet
            row = body[y]
            f[y, row, :3] = (f[y, row, :3] * (1 - w) + np.array(VOID) * w).astype(np.uint8)
        # the banner's red pictograms (the top quarter) glow teal
        # the banner: the rows from the top down to the last one with a run of its pale cloth
        cloth = body & (f[..., :3].astype(int).sum(-1) > 600)
        rows = [y for y in range(top, top + (bottom - top) // 2) if cloth[y].sum() >= 8]
        q = (max(rows) + 2) if rows else top + (bottom - top) // 4
        reds = body[:q] & (f[:q, :, 0].astype(int) > 150) & (f[:q, :, 1].astype(int) < 110)
        f[:q][reds, :3] = cb.TEAL
        a[:, k * fw:(k + 1) * fw] = f
    return Image.fromarray(a, "RGBA")


# --- Karen goes ballistic (v0.14): the "yell" pose frame ------------------------------------------
# Mark, 17 Dec 2026: "Karen gets a yell/complain attack ('Karen goes ballistic', hand in the air)".
# One frame, the size of a frame of the strip and on the same feet line: frame 0 with the arm on
# the viewer's right raised (whatever it held goes), the hand open above the hair, the mouth wide
# open. game/ draws `<sprite>-<pose>.png` instead of the strip's frame while that pose runs.
YELL = ["boss-klant", "de-klant"]
# Where the closed mouth is in frame 0 of the v0.14 strips (x, y): it is painted over with skin
# and the open mouth is drawn centred there (found by eye on the build's output; the build is
# deterministic, so the spot stays).
OLD_MOUTH = {"boss-klant": (31, 32), "de-klant": (22, 23)}
MOUTH_IN, TONGUE = (96, 24, 40), (214, 92, 104)


def _common(px: np.ndarray, mask: np.ndarray, default):
    cols = [tuple(c) for c in px[mask][:, :3]]
    return max(set(cols), key=cols.count) if cols else default


def yell_frame(name: str) -> Image.Image:
    strip = Image.open(CHAR_DIR / f"{name}.png").convert("RGBA")
    f = ch.frames_of(strip)[0].copy()
    g = ch.head_geometry(f)
    H, W = f.shape[:2]
    solid = f[..., 3] == 255
    ink = ch.is_ink(f)
    rgb = f[..., :3].astype(int)
    skin_m = solid & ~ink & (rgb[..., 0] > 200) & (rgb[..., 1] > 130) & (rgb[..., 1] < 205) & (rgb[..., 2] > 90) & (rgb[..., 2] < 175)
    upper = skin_m.copy()
    upper[g["neck"]:] = False
    skin = _common(f, upper, (241, 193, 156))
    skin_dk = tuple(int(c * 0.82) for c in skin)
    torso = np.zeros_like(solid)
    torso[g["neck"] + 7:g["neck"] + 16] = True
    bright = (rgb.sum(-1) > 150) & (rgb.sum(-1) < 560)
    sleeve = _common(f, torso & solid & ~ink & ~skin_m & bright, (150, 50, 64))
    sleeve_hi = tuple(min(255, int(c * 1.2) + 10) for c in sleeve)
    sleeve_dk = tuple(int(c * 0.72) for c in sleeve)
    rights = [np.nonzero(solid[y])[0].max() for y in range(g["neck"] + 2, g["neck"] + 8) if solid[y].any()]
    edge = int(np.median(rights)) - 4
    feet_right = edge + 2
    knee = g["top"] + int((H - g["top"]) * 0.74)
    # 1. the old arm and what it held on that side go: right of the torso's edge from the shoulder
    #    to the knee, and right of the feet below it
    f[g["neck"] + 3:knee, edge + 1:] = 0
    f[knee:H - 3, feet_right + 2:] = 0
    # and any scrap of it left hanging free of the body (the solid pixels outside the biggest
    # 8-connected shape; the half-alpha floor shadow stays)
    from scipy import ndimage
    lab, n = ndimage.label(f[..., 3] == 255, structure=np.ones((3, 3)))
    if n > 1:
        keep = np.bincount(lab.ravel())[1:].argmax() + 1
        f[(lab > 0) & (lab != keep)] = 0
    # 2. the raised arm at the side of the head: a 4-px sleeve (lit left edge), the open hand
    #    above the hair with spread fingers
    ax = W - 6
    top = 1
    for y in range(top + 6, g["neck"] + 8):
        for x in range(ax, ax + 4):
            f[y, x] = (sleeve_hi if x == ax else (sleeve_dk if x == ax + 3 else sleeve)) + (255,)
    for y in range(top + 2, top + 7):
        for x in range(ax, ax + 4):
            f[y, x] = (skin if x < ax + 3 else skin_dk) + (255,)
    for x in (ax, ax + 2):
        f[top + 1, x] = skin + (255,)
    f[top + 4, ax - 1] = skin + (255,)        # the thumb
    # the sleeve joins the shoulder: a bridge from the torso's edge to the raised arm
    for y in range(g["neck"] + 3, g["neck"] + 8):
        for x in range(edge - 1, ax + 4):
            if f[y, x, 3] < 255 or x >= edge:
                f[y, x] = (sleeve_dk if y == g["neck"] + 7 else sleeve) + (255,)
    # 3. the mouth wide open where the old one was: the old mouth is the mid-dark, non-skin pixels
    #    enclosed by skin in the lower part of the face; it takes the skin colour, the open mouth
    #    is drawn centred on it
    cx, my = OLD_MOUTH[name]
    for y in range(my - 1, my + 2):
        for x in range(cx - 1, cx + 2):
            if skin_m[y - 1:y + 2, x - 1:x + 2].sum() >= 4 and not skin_m[y, x] and f[y, x, 3] == 255 \
                    and 80 <= rgb[y, x].sum() < 330:
                f[y, x] = skin + (255,)
    mw = 4 if W < 40 else 5
    mh = 3 if W < 40 else 4
    x0 = cx - mw // 2
    my = my - 1
    for y in range(my, my + mh):
        for x in range(x0, x0 + mw):
            corner = (y in (my, my + mh - 1)) and x in (x0, x0 + mw - 1)
            if corner:
                continue
            border = y in (my, my + mh - 1) or x in (x0, x0 + mw - 1)
            f[y, x] = (INK if border else (TONGUE if y == my + mh - 2 else MOUTH_IN)) + (255,)
    # outline: round the hand and the arm where they stand out, and the cut side of the body
    a = f[..., 3] == 255
    p = np.pad(a, 1)
    ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~a
    zone = np.zeros_like(a)
    zone[0:g["neck"] + 9, ax - 2:] = True
    zone[g["neck"] + 3:H - 3, edge - 1:] = True
    f[ring & zone] = INK + (255,)
    # the arm stands in front of the hair: an ink line down its left side
    for y in range(top + 7, g["neck"] + 3):
        if f[y, ax - 1, 3] == 255:
            f[y, ax - 1] = INK + (255,)
    out = Image.fromarray(f, "RGBA")
    out.save(CHAR_DIR / f"{name}-yell.png", optimize=True)
    print("wrote", f"{name}-yell", out.size)
    return out


def main(argv: list[str]) -> None:
    only = set(argv)
    pairs = []
    for name in NPCS + BOSSES + BOXES + NO_HEAD:
        if only and name not in only:
            continue
        pairs.append(build(name))
        if name == "boss-purpose":
            grey_purpose()
    for name in YELL:
        if not only or name in only or "yell" in only:
            yell_frame(name)
    if not only or "boss-picket" in only:
        pairs.append(build_picket())
    for name in GRID:
        if only and name not in only:
            continue
        pairs.append(grid_light(name))
    if not only:
        dv.DOCS = DOCS
        DOCS.mkdir(parents=True, exist_ok=True)
        dv.preview(pairs, [])


if __name__ == "__main__":
    main(sys.argv[1:])
