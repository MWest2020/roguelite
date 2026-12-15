#!/usr/bin/env python3
"""v0.11 clean pass over the Theme B character sprites (no image model; code only).

Mark, 15 Dec 2026: the sprites should have "less detail, a bit larger". This pass makes a first
version of that look from our own approved model sheets (art/model-sheets/raw), never from another
game's art:

* Ordinary enemies (floors 1-4 and the other ordinary colleagues): re-reduced from their sheet at
  SCALE x the v0.10 height (40 -> 47 game pixels), with a small palette (PALETTE colours per sprite,
  found by median cut over the figure's own pixels only, near-equal colours merged) instead of 28,
  so shading becomes flat two-tone areas. The possessed teal stays a signal colour on top. Then:
  single-pixel noise removed (two majority passes), lone silhouette pixels cut, near-black clothing
  lifted as before (art/characters/build.py lift_darks), a solid 1-pixel ink outline and NO rim of
  light (the rim was the speckle), the same dithered floor shadow and the same 4-frame step cycle.
* Their corruption variants (<name>-c1/-c2/-c3.png, drawn by art/corruption/build.py and
  art/corruption-v10/build.py with per-sprite pixel coordinates of the old size): the pixels a
  variant added or changed over its v0.10 base are carried onto the new base frame by frame, by
  the same per-axis scale that maps the old figure's box onto the new one (anchored at the feet),
  nearest neighbour. The padding scheme stays (pad_x on both sides, pad_top on top, none below;
  scaled with the figure), so a variant is still drawn bottom-centred over the same spot.
* The three player characters keep their exact silhouette and frame geometry (24x44 frames for
  speler.png): the wear overlays (art/props-v03/build.py, art/mutations-v10/build.py) are drawn at
  fixed pixel coordinates of that frame, so only the colours change: the rim light is taken out,
  the colours are reduced to a small shared palette over the four frames, the orange lanyard and
  the ink stay exact, and single-pixel noise is cleaned.

Old sprites are read from git at BASE_REV (v0.10), so a re-run gives the same files.
Run: uv run --quiet --with numpy --with pillow python art/clean-v11/build.py [name ...]
Writes: themes/b_helpdesk/characters/<name>.png and <name>-c*.png, docs/images/v0.11/sprites-before-after.png
"""
from __future__ import annotations

import importlib.util
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CHAR_DIR = REPO / "themes" / "b_helpdesk" / "characters"
DOCS = REPO / "docs" / "images" / "v0.11"
BASE_REV = "85c771f"  # v0.10 (#74): the sprites this pass starts from
SCALE = 1.18
PALETTE = 8
FRAMES = 4

spec = importlib.util.spec_from_file_location("charbuild", REPO / "art" / "characters" / "build.py")
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)
INK = np.array(cb.INK)

PLAYERS = ["speler", "speler-snel", "speler-zwaar"]
ENEMIES = [
    "de-klant", "de-stagiair", "de-postbode", "de-projectmanager", "de-scrum-master", "de-developer",
    "de-printer", "de-programmeur", "de-recruiter", "de-jurist", "de-moderator", "de-influencer",
    "de-engagementboer", "de-ambassadeur", "de-ringlamp", "de-marketeer", "de-melding",
    "de-consultant", "de-accountmanager", "de-loodgieter",
]
STAGES = {"c1": (2, 1), "c2": (4, 3), "c3": (6, 5)}  # pad_x, pad_top of art/corruption/build.py
CARPET = (59, 69, 88, 255)


def old_png(rel: str) -> Image.Image | None:
    try:
        data = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE_REV}:themes/b_helpdesk/characters/{rel}"],
                              check=True, capture_output=True).stdout
    except subprocess.CalledProcessError:
        return None
    return Image.open(io.BytesIO(data)).convert("RGBA")


def frames_of(strip: Image.Image) -> list[np.ndarray]:
    fw = strip.width // FRAMES
    return [np.asarray(strip.crop((k * fw, 0, (k + 1) * fw, strip.height))).copy() for k in range(FRAMES)]


# --- palette -------------------------------------------------------------------------------------

def small_palette(pixels: np.ndarray, n: int) -> np.ndarray:
    """Median cut over the given RGB pixels only, then colours closer than 34 merged."""
    img = Image.fromarray(pixels.reshape(1, -1, 3).astype(np.uint8))
    pal = np.array(img.quantize(colors=n, method=Image.Quantize.MEDIANCUT).getpalette()[:n * 3], float).reshape(-1, 3)
    used = np.unique(np.argmin(((pixels[:, None, :].astype(float) - pal[None]) ** 2).sum(2), 1))
    pal = pal[used]
    merged: list[np.ndarray] = []
    for c in sorted(pal.tolist(), key=sum):
        c = np.array(c)
        if merged and np.abs(merged[-1] - c).sum() < 34:
            merged[-1] = (merged[-1] + c) / 2
        else:
            merged.append(c)
    return np.array(merged)


def nearest(rgb: np.ndarray, pal: np.ndarray) -> np.ndarray:
    return pal[np.argmin(((rgb[..., None, :].astype(float) - pal) ** 2).sum(-1), -1)]


def majority(px: np.ndarray, protect: np.ndarray, passes: int = 2) -> np.ndarray:
    """An opaque pixel whose 8 neighbours mostly (>= 5) share one other colour takes it."""
    px = px.copy()
    h, w = px.shape[:2]
    for _ in range(passes):
        a = px[..., 3] > 0
        out = px.copy()
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                if not a[y, x] or protect[y, x]:
                    continue
                nb = [tuple(px[y + dy, x + dx, :3]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                      if (dy or dx) and a[y + dy, x + dx]]
                if len(nb) < 6:
                    continue
                best = max(set(nb), key=nb.count)
                if best != tuple(px[y, x, :3]) and nb.count(best) >= 5:
                    out[y, x, :3] = best
        px = out
    return px


# --- enemies -------------------------------------------------------------------------------------

def reduce_clean(view, bg, height, keep):
    """art/characters/build.py reduce(), with a small palette from the figure's own pixels."""
    src = np.asarray(view.convert("RGB")).astype(float)
    mask = np.abs(src - np.array(bg, float)).sum(2) >= 48
    ys, xs = np.where(mask)
    src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    mask = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = mask.shape
    width = max(1, round(w * height / h))
    pal = small_palette(src[mask], PALETTE + 4)
    lum = pal.sum(1)
    out = np.zeros((height, width, 4), np.uint8)
    for y in range(height):
        y0 = int(y * h / height)
        y1 = max(y0 + 1, int((y + 1) * h / height))
        for x in range(width):
            x0 = int(x * w / width)
            x1 = max(x0 + 1, int((x + 1) * w / width))
            m = mask[y0:y1, x0:x1]
            if m.mean() < 0.45:
                continue
            blk = src[y0:y1, x0:x1][m]
            if "teal" in keep and cb.is_teal(blk).mean() > 0.12:
                out[y, x] = cb.TEAL_HI + (255,) if cb.is_teal(blk).mean() > 0.3 else cb.TEAL + (255,)
                continue
            idx = np.argmin(((blk[:, None, :] - pal[None]) ** 2).sum(2), 1)
            cnt = np.bincount(idx, minlength=len(pal)).astype(float)
            cnt[lum < 120] *= 1.6
            out[y, x, :3] = pal[cnt.argmax()]
            out[y, x, 3] = 255
    # Down to PALETTE colours over the reduced figure (teal stays as it is).
    teal = cb.is_teal(out[..., :3]) & (out[..., 3] > 0)
    body = (out[..., 3] > 0) & ~teal
    pal2 = small_palette(out[body][:, :3], PALETTE)
    out[body, :3] = nearest(out[body][:, :3], pal2).astype(np.uint8)
    out = majority(out, teal)
    return out


def trim_lone(px: np.ndarray) -> np.ndarray:
    """Cuts silhouette pixels with at most one opaque 8-neighbour (stray dots and spike tips; thin
    diagonal lines such as a tripod leg stay)."""
    px = px.copy()
    for _ in range(2):
        a = px[..., 3] > 0
        p = np.pad(a, 1).astype(int)
        n = sum(p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
                for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        px[a & (n <= 1)] = 0
    return px


def outline(px: np.ndarray) -> Image.Image:
    """A solid 1-pixel ink outline (8-connected), no rim light."""
    h, w = px.shape[:2]
    a = px[..., 3] > 0
    big = np.pad(a, 2)
    ring = np.zeros_like(big)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(big, dy, 0), dx, 1)
    ring = ring[1:-1, 1:-1]
    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    out[ring] = cb.INK + (255,)
    out[1:-1, 1:-1][a] = px[a]
    return Image.fromarray(out, "RGBA")


def build_enemy(name: str) -> Image.Image:
    entry = next(c for c in cb.CHARS if c[0] == name)
    key, raw, height, keep = entry[:4]
    opts = entry[4] if len(entry) > 4 else {}
    cb.TEAL_STRICT = bool(opts.get("teal_strict"))
    new_h = round(height * SCALE)
    im = Image.open(REPO / "art" / "model-sheets" / "raw" / f"{raw}.jpg").convert("RGB")
    bg = im.getpixel((8, 8))
    x0, y0, x1, y1 = opts.get("box") or cb.blobs_x(im, 4)[1]
    y1 -= int(opts.get("crop_bottom", 0))
    view = im.crop((max(0, x0 - 8), max(0, y0 - 8), min(im.size[0], x1 + 8), min(im.size[1], y1 + 8)))
    px = reduce_clean(view, bg, new_h, keep)
    sp = Image.fromarray(px, "RGBA")
    if opts.get("largest"):
        sp = cb.largest_shape(sp)
    if "warm_to" in opts:
        sp = cb.warm_to(sp, opts["warm_to"])
    if "off_orange" in opts:
        sp = cb.off_orange(sp, opts["off_orange"])
    # stronger than v0.10 (0.45): with fewer colours a dark suit is one flat tone, and it must
    # still separate from the ink outline and the carpet.
    sp = cb.lift_darks(sp, amount=0.6, below=170)
    sp = outline(trim_lone(np.asarray(sp).copy()))
    if key == "de-ringlamp":
        # the slit pupil in the phone-screen eye (v0.10 EDITS), placed on the new eye
        a = np.asarray(sp).copy()
        ys, xs = np.where(cb.is_teal(a[..., :3]) & (a[..., 3] > 0))
        if len(ys):
            cx, cy = int(round(xs.mean())), int(round(ys.mean()))
            a[cy, cx, :3] = cb.INK
            a[cy - 1, cx, :3] = cb.INK
        sp = Image.fromarray(a, "RGBA")
    strip = cb.hover_frames(cb.shadow_pad(sp)) if opts.get("float") else cb.walk_frames(cb.shadow_pad(sp))
    return strip


def figure_box(fr: np.ndarray):
    """The figure's box (opaque, full alpha: the shadow is half alpha), feet row and centre."""
    a = fr[..., 3] == 255
    ys, xs = np.where(a)
    return xs.min(), ys.min(), xs.max(), ys.max()


def transfer_variant(old_base: Image.Image, old_var: Image.Image, new_base: Image.Image, stage: str) -> Image.Image:
    pad_x, pad_top = STAGES[stage]
    ob, ov, nb = frames_of(old_base), frames_of(old_var), frames_of(new_base)
    ofw, oh = ob[0].shape[1], ob[0].shape[0]
    vfw, vh = ov[0].shape[1], ov[0].shape[0]
    px_, pt_ = (vfw - ofw) // 2, vh - oh  # the padding the old variant really has
    nfw, nh = nb[0].shape[1], nb[0].shape[0]
    bx0, by0, bx1, by1 = figure_box(ob[0])
    nx0, ny0, nx1, ny1 = figure_box(nb[0])
    sx = (nx1 - nx0 + 1) / (bx1 - bx0 + 1)
    sy = (ny1 - ny0 + 1) / (by1 - by0 + 1)
    npx, npt = int(np.ceil(px_ * sx)), int(np.ceil(pt_ * sy))
    out_w, out_h = nfw + 2 * npx, nh + npt
    strip = Image.new("RGBA", (out_w * FRAMES, out_h), (0, 0, 0, 0))
    # centre x and feet row of the figure, in each padded frame
    ocx, ofeet = (bx0 + bx1) / 2 + px_, by1 + pt_
    ncx, nfeet = (nx0 + nx1) / 2 + npx, ny1 + npt
    for k in range(FRAMES):
        base_p = np.zeros((vh, vfw, 4), np.uint8)
        base_p[pt_:, px_:px_ + ofw] = ob[k]
        var = ov[k]
        diff = (np.abs(var.astype(int) - base_p.astype(int)).sum(2) > 12)
        new = np.zeros((out_h, out_w, 4), np.uint8)
        new[npt:, npx:npx + nfw] = nb[k]
        res = new.copy()
        for Y in range(out_h):
            sy_ = int(np.floor(ofeet + (Y + 0.5 - nfeet - 0.5) / sy + 0.5))
            if not 0 <= sy_ < vh:
                continue
            for X in range(out_w):
                sx_ = int(np.floor(ocx + (X + 0.5 - ncx - 0.5) / sx + 0.5))
                if not 0 <= sx_ < vfw or not diff[sy_, sx_]:
                    continue
                src = var[sy_, sx_]
                was_body = base_p[sy_, sx_, 3] == 255
                here = new[Y, X]
                is_ink_here = here[3] == 255 and np.abs(here[:3].astype(int) - INK).sum() < 30
                if was_body and here[3] < 255:
                    continue  # a recolour of the old body falls outside the new body
                if was_body and is_ink_here and np.abs(src[:3].astype(int) - INK).sum() > 60:
                    continue  # keep the new outline crisp
                res[Y, X] = src
        strip.alpha_composite(Image.fromarray(res, "RGBA"), (k * out_w, 0))
    return strip


# --- players -------------------------------------------------------------------------------------

def clean_player(old: Image.Image) -> Image.Image:
    """Same silhouette and frame geometry, fewer colours, no rim light."""
    frs = frames_of(old)
    is_ink = lambda p: np.abs(p[..., :3].astype(int) - INK).sum(-1) < 40
    # accents: a small, clearly different colour (De Hotdesker's red sneakers) that a small palette
    # would swallow; such pixels stay exactly as they are
    opaque = np.concatenate([fr[fr[..., 3] == 255][:, :3] for fr in frs])
    pal0 = small_palette(opaque, PALETTE + 3)
    cols, counts = np.unique(opaque, axis=0, return_counts=True)
    accents = [c for c, n in zip(cols.tolist(), counts.tolist())
               if n >= 6 and np.abs(pal0 - np.array(c, float)).sum(1).min() > 100]
    prot = []
    for fr in frs:
        a = fr[..., 3] == 255
        orange = cb.is_orange(fr[..., :3]) & a
        for c in accents:
            orange |= (fr[..., :3] == np.array(c, np.uint8)).all(-1) & a
        ink = is_ink(fr) & a
        # rim light (light from the top left): a body pixel whose upper or left neighbour is ink or
        # outside takes the colour of the pixel below or right of it when that is a body pixel too.
        body = a & ~ink & ~orange
        for y in range(1, fr.shape[0] - 1):
            for x in range(1, fr.shape[1] - 1):
                if not body[y, x]:
                    continue
                up_out = not body[y - 1, x]
                left_out = not body[y, x - 1]
                if not (up_out or left_out):
                    continue
                for dy, dx in ((1, 0), (0, 1), (1, 1)):
                    if body[y + dy, x + dx]:
                        c, d = fr[y, x, :3].astype(int), fr[y + dy, x + dx, :3].astype(int)
                        if (c - d).sum() > 0 and np.abs(c - d).sum() < 150:
                            fr[y, x, :3] = d
                        break
        prot.append((a, orange, ink, body))
    allpx = np.concatenate([fr[p[3]][:, :3] for fr, p in zip(frs, prot)])
    pal = small_palette(allpx, PALETTE + 3)
    out = Image.new("RGBA", old.size, (0, 0, 0, 0))
    fw = old.width // FRAMES
    for k, (fr, (a, orange, ink, body)) in enumerate(zip(frs, prot)):
        fr[body, :3] = nearest(fr[body][:, :3], pal).astype(np.uint8)
        fr = majority(fr, ~body, passes=1)
        out.alpha_composite(Image.fromarray(fr, "RGBA"), (k * fw, 0))
    return out


# --- preview -------------------------------------------------------------------------------------

def preview(pairs):
    cells = []
    for name, before, after in pairs:
        b0 = before.crop((0, 0, before.width // FRAMES, before.height))
        a0 = after.crop((0, 0, after.width // FRAMES, after.height))
        cells.append((b0, a0))
    cols = 6
    cw = max(b.width + a.width for b, a in cells) + 14
    ch = max(max(b.height, a.height) for b, a in cells) + 8
    rows = (len(cells) + cols - 1) // cols
    canvas = Image.new("RGBA", (cols * cw, rows * ch), CARPET)
    for i, (b, a) in enumerate(cells):
        r, c = divmod(i, cols)
        x = c * cw + 4
        yb = (r + 1) * ch - 4
        canvas.alpha_composite(b, (x, yb - b.height))
        canvas.alpha_composite(a, (x + b.width + 4, yb - a.height))
    DOCS.mkdir(parents=True, exist_ok=True)
    canvas.resize((canvas.width * 4, canvas.height * 4), Image.Resampling.NEAREST).save(DOCS / "sprites-before-after.png", optimize=True)


def main():
    only = set(sys.argv[1:])
    pairs = []
    for name in PLAYERS:
        if only and name not in only:
            continue
        old = old_png(f"{name}.png")
        new = clean_player(old.copy())
        assert new.size == old.size
        assert (np.asarray(new)[..., 3] == np.asarray(old)[..., 3]).all(), name
        new.save(CHAR_DIR / f"{name}.png", optimize=True)
        print("wrote", name, new.size)
        pairs.append((name, old, new))
    for name in ENEMIES:
        if only and name not in only:
            continue
        old = old_png(f"{name}.png")
        new = build_enemy(name)
        new.save(CHAR_DIR / f"{name}.png", optimize=True)
        print("wrote", name, old.size, "->", new.size)
        pairs.append((name, old, new))
        for stage in STAGES:
            ov = old_png(f"{name}-{stage}.png")
            if ov is None:
                continue
            nv = transfer_variant(old, ov, new, stage)
            nv.save(CHAR_DIR / f"{name}-{stage}.png", optimize=True)
            print("  wrote", f"{name}-{stage}", ov.size, "->", nv.size)
    if not only:
        preview(pairs)


if __name__ == "__main__":
    main()
