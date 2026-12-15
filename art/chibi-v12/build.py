#!/usr/bin/env python3
"""v0.12 chibi pass over the Theme B character sprites (no image model; code only).

Mark, 15 Dec 2026, on v0.11: "I think we can do the art style even a bit bigger heads, computers
similar". This pass gives every humanoid character a clearly bigger head (HEAD_SCALE x, anchored
at the neck) on top of the v0.11 clean sprites, and the two printer types a chunkier body. Our own
sprites in, our own sprites out; no other game's art, proportions sheet or palette is used.

Per frame of a 4-frame walk strip:

* The figure's rows (alpha > 0, the floor-shadow rows below the feet excluded) give its top and
  height. The NECK is the narrowest row (fewest opaque pixels) between 18 % and 46 % of the
  figure's height; the last of equal rows wins, so the anchor sits on the shoulders.
* The HEAD is the 4-connected component of opaque pixels above the neck that holds the topmost
  pixel; its bounding box (widened by one pixel) is the head region. Everything of the frame in
  that box above the neck row is the head: hair, hats, a raised hand right next to the face.
* The head's outer ink outline is taken off, its inside is scaled by HEAD_SCALE (nearest
  neighbour) around the anchor (the box's centre column, the neck row), and a fresh 1-pixel ink
  outline (8-neighbour, the solid ink of art/characters/build.py) is drawn round it. The body
  below is untouched; the old head pixels are cleared first.
* The canvas grows on top and on both sides by what the biggest frame needs, so the strip stays
  bottom-centred over the same feet (game/main.gd draws it from its bottom centre).

The same geometric transform (the base frame's neck, box and anchor, shifted by the variant's own
padding) is applied to:

* the corruption variants <name>-c1/-c2/-c3.png (and the canteen host's e1-e3): every pixel of the
  variant inside the head box above the neck moves with the head, so extra eyes or a crown stay
  where they were drawn;
* every player wearable and mutation overlay (themes/b_helpdesk/wear/*.png, 24x44 frames drawn
  over speler.png): their pixels in the head box are scaled with speler's head (no re-outline:
  they sit on the head's new inside), so a party hat, the shades or the third eye stay on the
  face. Overlays are also padded like speler, so they keep their alignment.

Box-shaped "colleagues" (De Printer, De Grote Printer) have no neck: their whole figure is scaled
by BOX_SCALE ("computers similar") and re-outlined.

Old sprites are read from git at BASE_REV (v0.11), so a re-run gives the same files.
Run: uv run --quiet --with numpy --with pillow python art/chibi-v12/build.py [--debug DIR] [name ...]
Writes: themes/b_helpdesk/characters/*.png, themes/b_helpdesk/wear/*.png,
docs/images/v0.12/chibi-before-after.png
"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CHAR_DIR = REPO / "themes" / "b_helpdesk" / "characters"
WEAR_DIR = REPO / "themes" / "b_helpdesk" / "wear"
DOCS = REPO / "docs" / "images" / "v0.12"
BASE_REV = "2d10cbc"  # v0.11 (#78): the sprites this pass starts from
HEAD_SCALE = 1.4
BOX_SCALE = 1.22
FRAMES = 4
INK = (20, 18, 28)

PLAYERS = ["speler", "speler-snel", "speler-zwaar"]
ENEMIES = [
    "de-klant", "de-stagiair", "de-postbode", "de-projectmanager", "de-scrum-master", "de-developer",
    "de-programmeur", "de-recruiter", "de-jurist", "de-moderator", "de-influencer",
    "de-engagementboer", "de-ambassadeur", "de-ringlamp", "de-marketeer",
    "de-consultant", "de-accountmanager", "de-loodgieter",
]
BOSSES = ["boss-ambitie", "boss-ceo", "boss-cfo", "boss-cto", "boss-hr", "boss-kater", "boss-klant",
          "boss-manager", "boss-purpose", "boss-purpose-grijs"]
NPCS = ["npc-collega", "npc-concierge", "npc-kantine"]
BOXES = ["de-printer", "boss-printer"]
# Left as they are: De Melding (a notification bubble), De Zwam (a mushroom), the elder Greats,
# C.T.H.U.L.H.U., the familiars (duck, fan, snort, Snorkast): no human head to enlarge.
VARIANTS = ["c1", "c2", "c3", "e1", "e2", "e3"]
CARPET = (59, 69, 88, 255)


def old_png(rel: str) -> Image.Image | None:
    try:
        data = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE_REV}:themes/b_helpdesk/{rel}"],
                              check=True, capture_output=True).stdout
    except subprocess.CalledProcessError:
        return None
    return Image.open(io.BytesIO(data)).convert("RGBA")


def frames_of(strip: Image.Image) -> list[np.ndarray]:
    fw = strip.width // FRAMES
    return [np.asarray(strip.crop((k * fw, 0, (k + 1) * fw, strip.height))).copy() for k in range(FRAMES)]


def join(frames: list[np.ndarray]) -> Image.Image:
    return Image.fromarray(np.concatenate(frames, axis=1).astype(np.uint8), "RGBA")


def is_ink(px: np.ndarray) -> np.ndarray:
    return (px[..., 3] > 0) & (np.abs(px[..., :3].astype(int) - np.array(INK)).sum(-1) < 30)


# --- the head geometry of one base frame --------------------------------------------------------

def figure_rows(px: np.ndarray) -> tuple[int, int]:
    """Top row and the last row of the figure (solid pixels; the dithered shadow is half alpha or
    sparse: a row counts when it has a run of 3+ solid pixels)."""
    solid = px[..., 3] >= 250
    rows = [y for y in range(px.shape[0]) if solid[y].sum() >= 3]
    return rows[0], rows[-1]


def head_geometry(px: np.ndarray) -> dict:
    top, bottom = figure_rows(px)
    h = bottom - top + 1
    solid = px[..., 3] > 0
    counts = solid.sum(1)
    lo, hi = top + int(h * 0.18), top + int(h * 0.46)
    neck = lo
    for y in range(lo, hi + 1):
        if counts[y] <= counts[neck]:
            neck = y
    # The component above the neck holding the topmost pixel.
    xs = np.nonzero(solid[top])[0]
    seed = (top, int(xs[len(xs) // 2]))
    seen = np.zeros_like(solid)
    stack = [seed]
    seen[seed] = True
    while stack:
        y, x = stack.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < neck and 0 <= nx < solid.shape[1] and solid[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                stack.append((ny, nx))
    ys, xs = np.nonzero(seen)
    x0, x1 = max(int(xs.min()) - 1, 0), min(int(xs.max()) + 1, solid.shape[1] - 1)
    return {"neck": neck, "x0": x0, "x1": x1, "top": top, "ax": (x0 + x1 + 1) / 2.0}


# --- the transform --------------------------------------------------------------------------------

def scale_region(src: np.ndarray, mask: np.ndarray, ax: float, ay: float, s: float, out_shape, dx: int, dy: int):
    """Nearest-neighbour scale of the masked pixels of `src` by s around (ax, ay) (pixel edges),
    placed into a canvas of out_shape shifted by (dx, dy). Returns (pixels, mask)."""
    H, W = out_shape
    out = np.zeros((H, W, 4), np.uint8)
    om = np.zeros((H, W), bool)
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return out, om
    y0 = int(np.floor(ay - (ay - ys.min()) * s)) - 1
    x0 = int(np.floor(ax - (ax - xs.min()) * s)) - 1
    x1 = int(np.ceil(ax + (xs.max() + 1 - ax) * s)) + 1
    for y in range(y0, int(ay) + 1):
        sy = int(np.floor(ay + (y + 0.5 - ay) / s))
        if sy < 0 or sy >= src.shape[0]:
            continue
        for x in range(x0, x1):
            sx = int(np.floor(ax + (x + 0.5 - ax) / s))
            if sx < 0 or sx >= src.shape[1] or not mask[sy, sx]:
                continue
            ty, tx = y + dy, x + dx
            if 0 <= ty < H and 0 <= tx < W:
                out[ty, tx] = src[sy, sx]
                om[ty, tx] = True
    return out, om


def outline_around(canvas: np.ndarray, mask: np.ndarray) -> None:
    """Ink on every transparent pixel 8-next to `mask`."""
    H, W = mask.shape
    grow = np.zeros_like(mask)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            sh = np.zeros_like(mask)
            sh[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = mask[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
            grow |= sh
    edge = grow & ~mask & (canvas[..., 3] == 0)
    canvas[edge] = (*INK, 255)


def outer_outline(px: np.ndarray, region: np.ndarray) -> np.ndarray:
    """The region's ink pixels that touch a transparent pixel (or the frame edge), 8-neighbour."""
    solid = px[..., 3] > 0
    H, W = solid.shape
    pad = np.zeros((H + 2, W + 2), bool)
    pad[1:-1, 1:-1] = solid
    touch = np.zeros((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            touch |= ~pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx]
    return region & is_ink(px) & touch


def chibi_frame(px: np.ndarray, g: dict, pad_l: int, pad_t: int, out_w: int, out_h: int, outline: bool,
                sx: int = 0, sy: int = 0) -> np.ndarray:
    """One frame with its head scaled. g: the base frame's geometry; (sx, sy) the variant's padding
    over the base frame (its pixels sit that far right/down); the output is padded by pad_l/pad_t
    (plus the same variant padding)."""
    neck = g["neck"] + sy
    x0, x1, ax = g["x0"] + sx, g["x1"] + sx, g["ax"] + sx
    region = np.zeros(px.shape[:2], bool)
    region[:neck, x0:x1 + 1] = px[:neck, x0:x1 + 1, 3] > 0
    body = px.copy()
    body[region] = 0
    canvas = np.zeros((out_h, out_w, 4), np.uint8)
    canvas[pad_t:pad_t + px.shape[0], pad_l:pad_l + px.shape[1]] = body
    inner = region & ~outer_outline(px, region) if outline else region
    head, hm = scale_region(px, inner, ax, float(neck), HEAD_SCALE, (out_h, out_w), pad_l, pad_t)
    canvas[hm] = head[hm]
    if outline:
        outline_around(canvas, hm)
    return canvas


def needs(px_frames: list[np.ndarray], geos: list[dict]) -> tuple[int, int]:
    """Padding (left/right, top) the scaled heads need."""
    pl = pt = 0
    for px, g in zip(px_frames, geos):
        W = px.shape[1]
        head_h = g["neck"] - 0  # rows 0..neck-1 can hold head pixels (hats above `top` too)
        rows = np.nonzero((px[:g["neck"], g["x0"]:g["x1"] + 1, 3] > 0).any(1))[0]
        first = int(rows.min()) if len(rows) else g["neck"]
        new_top = g["neck"] - (g["neck"] - first) * HEAD_SCALE - 2
        pt = max(pt, int(np.ceil(-new_top)))
        left = g["ax"] - (g["ax"] - g["x0"]) * HEAD_SCALE - 2
        right = g["ax"] + (g["x1"] + 1 - g["ax"]) * HEAD_SCALE + 2
        pl = max(pl, int(np.ceil(-left)), int(np.ceil(right - W)))
        del head_h
    return pl, pt


def build_humanoid(name: str, debug: Path | None) -> dict:
    base = old_png(f"characters/{name}.png")
    frames = frames_of(base)
    geos = [head_geometry(f) for f in frames]
    pl, pt = needs(frames, geos)
    fw, h = frames[0].shape[1], frames[0].shape[0]
    out = [chibi_frame(f, g, pl, pt, fw + 2 * pl, h + pt, True) for f, g in zip(frames, geos)]
    join(out).save(CHAR_DIR / f"{name}.png")
    if debug is not None:
        dbg = []
        for f, g in zip(frames, geos):
            d = f.copy()
            d[g["neck"], :, :] = (255, 0, 255, 255)
            d[:g["neck"], g["x0"], :] = (255, 255, 0, 255)
            d[:g["neck"], g["x1"], :] = (255, 255, 0, 255)
            dbg.append(d)
        join(dbg).resize((base.width * 4, base.height * 4), Image.NEAREST).save(debug / f"{name}-geo.png")
    for v in VARIANTS:
        vimg = old_png(f"characters/{name}-{v}.png")
        if vimg is None:
            continue
        vframes = frames_of(vimg)
        vx = (vframes[0].shape[1] - fw) // 2
        vy = vframes[0].shape[0] - h
        vout = [chibi_frame(f, g, pl, pt, fw + 2 * pl + 2 * vx, h + pt + vy, True, vx, vy) for f, g in zip(vframes, geos)]
        join(vout).save(CHAR_DIR / f"{name}-{v}.png")
    return {"pad": (pl, pt), "geos": geos, "before": base, "after": Image.open(CHAR_DIR / f"{name}.png")}


def scale_box(px: np.ndarray, out_w: int, out_h: int, pad_l: int, pad_t: int) -> np.ndarray:
    """The whole figure scaled by BOX_SCALE from its bottom centre, re-outlined."""
    top, bottom = figure_rows(px)
    solid = px[..., 3] > 0
    fig = np.zeros_like(solid)
    fig[:bottom + 1] = solid[:bottom + 1]
    inner = fig & ~outer_outline(px, fig)
    canvas = np.zeros((out_h, out_w, 4), np.uint8)
    # the shadow rows stay as they were (below the feet)
    canvas[pad_t + bottom + 1:pad_t + px.shape[0], pad_l:pad_l + px.shape[1]] = px[bottom + 1:]
    ax = px.shape[1] / 2.0
    body, bm = scale_region(px, inner, ax, float(bottom), BOX_SCALE, (out_h, out_w), pad_l, pad_t)
    canvas[bm] = body[bm]
    outline_around(canvas, bm)
    return canvas


def build_box(name: str) -> dict:
    base = old_png(f"characters/{name}.png")
    frames = frames_of(base)
    fw, h = frames[0].shape[1], frames[0].shape[0]
    top, bottom = figure_rows(frames[0])
    pt = int(np.ceil((bottom - top + 1) * (BOX_SCALE - 1))) + 2
    pl = int(np.ceil(fw * (BOX_SCALE - 1) / 2)) + 2
    out = [scale_box(f, fw + 2 * pl, h + pt, pl, pt) for f in frames]
    join(out).save(CHAR_DIR / f"{name}.png")
    for v in VARIANTS:
        vimg = old_png(f"characters/{name}-{v}.png")
        if vimg is None:
            continue
        vframes = frames_of(vimg)
        vx = (vframes[0].shape[1] - fw) // 2
        vy = vframes[0].shape[0] - h
        vout = [scale_box(f, fw + 2 * pl + 2 * vx, h + pt + vy, pl, pt) for f in vframes]
        join(vout).save(CHAR_DIR / f"{name}-{v}.png")
    return {"before": base, "after": Image.open(CHAR_DIR / f"{name}.png")}


def build_wear(speler: dict) -> None:
    """Every overlay drawn over speler.png gets speler's head transform and padding."""
    pl, pt = speler["pad"]
    out = subprocess.run(["git", "-C", str(REPO), "ls-tree", "--name-only", BASE_REV, "themes/b_helpdesk/wear/"],
                         check=True, capture_output=True, text=True).stdout.split()
    for rel in out:
        if not rel.endswith(".png"):
            continue
        img = old_png(rel.split("themes/b_helpdesk/", 1)[1])
        frames = frames_of(img)
        fw, h = frames[0].shape[1], frames[0].shape[0]
        res = [chibi_frame(f, g, pl, pt, fw + 2 * pl, h + pt, False) for f, g in zip(frames, speler["geos"])]
        join(res).save(WEAR_DIR / Path(rel).name)


def sheet(pairs: list[tuple[Image.Image, Image.Image]], path: Path, z: int = 3, per_row: int = 6) -> None:
    cells = []
    for b, a in pairs:
        b0 = b.crop((0, 0, b.width // FRAMES, b.height))
        a0 = a.crop((0, 0, a.width // FRAMES, a.height))
        w = b0.width + a0.width + 6
        hh = max(b0.height, a0.height)
        c = Image.new("RGBA", (w, hh), CARPET)
        c.alpha_composite(b0, (0, hh - b0.height))
        c.alpha_composite(a0, (b0.width + 6, hh - a0.height))
        cells.append(c)
    cw = max(c.width for c in cells) + 10
    ch = max(c.height for c in cells) + 8
    rows = (len(cells) + per_row - 1) // per_row
    out = Image.new("RGBA", (cw * per_row + 10, ch * rows + 8), CARPET)
    for k, c in enumerate(cells):
        out.alpha_composite(c, (10 + (k % per_row) * cw, 8 + (k // per_row) * ch + ch - 8 - c.height))
    out.resize((out.width * z, out.height * z), Image.NEAREST).save(path)


def main(argv: list[str]) -> None:
    debug = None
    if "--debug" in argv:
        k = argv.index("--debug")
        debug = Path(argv[k + 1])
        debug.mkdir(parents=True, exist_ok=True)
        argv = argv[:k] + argv[k + 2:]
    only = set(argv)
    pairs = []
    speler = None
    for name in PLAYERS + ENEMIES + BOSSES + NPCS:
        if only and name not in only:
            continue
        r = build_humanoid(name, debug)
        pairs.append((r["before"], r["after"]))
        if name == "speler":
            speler = r
    for name in BOXES:
        if only and name not in only:
            continue
        r = build_box(name)
        pairs.append((r["before"], r["after"]))
    if speler is not None:
        build_wear(speler)
    if not only:
        DOCS.mkdir(parents=True, exist_ok=True)
        sheet(pairs, DOCS / "chibi-before-after.png")
    print(f"built {len(pairs)} strips")


if __name__ == "__main__":
    main(sys.argv[1:])
