#!/usr/bin/env python3
"""v0.13 detail pass over the Theme B colleagues and the player characters (code only).

Mark, 16 Dec 2026, on v0.12: "Enemies are good size now, but lack detail ... main char can be
same size as enemies. Is anything stopping us from a higher pixel count?"

The v0.11 clean pass (art/clean-v11/build.py) re-reduced every colleague from our own model sheet
(art/model-sheets/raw) to 8 flat colours, and v0.12 (art/chibi-v12/build.py) gave them bigger
heads. This pass re-runs that same chain with more of the sheet kept, at the same size and with
the same heads, and brings the three player characters to the colleagues' height:

* Reduction (reduce_detail): the figure's own palette of SOURCE_COLOURS colours, every game pixel
  the most common of them in its block (dark lines weighted up, the possessed teal and the
  player's orange kept as signals), then down to DETAIL_COLOURS colours (v0.11: 8), merging only
  colours closer than MERGE (v0.11: 34): folds, buttons, hair strands, shoes and the shading of
  the sheet survive. Single-pixel noise goes with one strict majority pass (7 of 8 neighbours,
  v0.11: two passes at 5), so detail stays and speckle does not.
* Form light (form_light): light from the top left, as in the style guide. A body pixel on the
  silhouette's top or left edge is lifted one step, one on its bottom or right edge lowered one
  step, so a figure reads round instead of flat; signal colours and the ink stay exact.
* Then as before: near-black clothing lifted (a little less than v0.11, so the extra shades
  stay), lone pixels trimmed, a solid ink outline, the floor shadow and the 4-frame step, the
  corruption variants carried over from v0.10 (art/clean-v11 transfer_variant), and the v0.12
  head transform (art/chibi-v12 chibi_frame, HEAD_SCALE 1.4 at the neck) on base and variants.
* Players: the same reduction at the colleagues' height (40 x 1.18 = 47 game pixels, v0.12: 40),
  keeping their own darks (no lift) and the orange lanyard. De Sysadmin's rack rail (v0.9
  pre_edits) is redrawn on the new grid. Every wearable and mutation overlay (wear/*.png, drawn on
  speler's v0.10 frame) is mapped onto the new speler by the per-axis scale between the two
  figures' boxes (anchored at the feet and the centre line), then takes speler's v0.12 head
  transform, so hats, shades and the third eye stay on the head.
* Eyes (Mark: "The second shadow pickup is nice, but should blink every once in a while; same
  for tentacle. Even larger eye size on explosions"): wear/m-shadow and wear/m-tentacle (the
  tentacle gets a small teal eye near its tip) and their pickup icons get a -blink look (eyes
  shut: a lid line) and a -wide look (eyes 2x2 with a pale ring); theme.json `blink`.
* Dagon (a new eldritch colleague for v0.13, from the public-domain 1919 story's concept only: a
  big scaly fish-man): characters/de-dagon.png, drawn here on the grid (his thrown fish is a
  projectile sprite of the content branch).

Old sprites are read from git (v0.10 at V10, v0.11 at V11), so a re-run gives the same files.
Run: uv run --quiet --with numpy --with pillow python art/detail-v13/build.py [name ...]
Writes: themes/b_helpdesk/characters/*.png, themes/b_helpdesk/wear/*.png, props/icon-*-{blink,wide}.png,
docs/images/v0.13/art-detail-before-after.png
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
THEME = REPO / "themes" / "b_helpdesk"
CHAR_DIR = THEME / "characters"
WEAR_DIR = THEME / "wear"
PROPS = THEME / "props"
DOCS = REPO / "docs" / "images" / "v0.13"
V10, V11, V12 = "85c771f", "2d10cbc", "e87a0d0"
SOURCE_COLOURS = 24
DETAIL_COLOURS = 15
MERGE = 20
SCALE = 1.18
FRAMES = 4


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cv = _load("clean11", "art/clean-v11/build.py")
ch = _load("chibi12", "art/chibi-v12/build.py")
cb = cv.cb
INK = cb.INK
CARPET = (59, 69, 88, 255)

ENEMIES = ch.ENEMIES  # the 18 humanoid colleagues
BOXES = ["de-printer"]
PLAYERS = ["speler", "speler-snel", "speler-zwaar"]


def git_png(rev: str, rel: str) -> Image.Image | None:
    try:
        data = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:themes/b_helpdesk/{rel}"],
                              check=True, capture_output=True).stdout
    except subprocess.CalledProcessError:
        return None
    return Image.open(io.BytesIO(data)).convert("RGBA")


# --- reduction ------------------------------------------------------------------------------------

def palette(pixels: np.ndarray, n: int, merge: float) -> np.ndarray:
    img = Image.fromarray(pixels.reshape(1, -1, 3).astype(np.uint8))
    pal = np.array(img.quantize(colors=n, method=Image.Quantize.MEDIANCUT).getpalette()[:n * 3], float).reshape(-1, 3)
    used = np.unique(np.argmin(((pixels[:, None, :].astype(float) - pal[None]) ** 2).sum(2), 1))
    pal = pal[used]
    merged: list[np.ndarray] = []
    for col in sorted(pal.tolist(), key=sum):
        col = np.array(col)
        if merged and np.abs(merged[-1] - col).sum() < merge:
            merged[-1] = (merged[-1] + col) / 2
        else:
            merged.append(col)
    return np.array(merged)


def reduce_detail(view: Image.Image, bg, height: int, keep: list[str]) -> np.ndarray:
    src = np.asarray(view.convert("RGB")).astype(float)
    mask = np.abs(src - np.array(bg, float)).sum(2) >= 48
    ys, xs = np.where(mask)
    src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    mask = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = mask.shape
    width = max(1, round(w * height / h))
    pal = palette(src[mask], SOURCE_COLOURS, 12)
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
            if "orange" in keep and cb.is_orange(blk).mean() > 0.2:
                out[y, x] = cb.ORANGE + (255,)
                continue
            idx = np.argmin(((blk[:, None, :] - pal[None]) ** 2).sum(2), 1)
            cnt = np.bincount(idx, minlength=len(pal)).astype(float)
            cnt[lum < 120] *= 1.4
            out[y, x, :3] = pal[cnt.argmax()]
            out[y, x, 3] = 255
    sig = signal(out)
    body = (out[..., 3] > 0) & ~sig
    pal2 = palette(out[body][:, :3], DETAIL_COLOURS, MERGE)
    out[body, :3] = cv.nearest(out[body][:, :3], pal2).astype(np.uint8)
    return strict_majority(out, sig)


def signal(px: np.ndarray) -> np.ndarray:
    a = px[..., 3] > 0
    return a & (cb.is_teal(px[..., :3]) | cb.is_orange(px[..., :3]))


def strict_majority(px: np.ndarray, protect: np.ndarray) -> np.ndarray:
    """A pixel whose 8 neighbours hold one other colour at least 7 times takes it."""
    out = px.copy()
    a = px[..., 3] > 0
    h, w = a.shape
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not a[y, x] or protect[y, x]:
                continue
            nb = [tuple(px[y + dy, x + dx, :3]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if (dy or dx) and a[y + dy, x + dx]]
            if len(nb) < 7:
                continue
            best = max(set(nb), key=nb.count)
            if best != tuple(px[y, x, :3]) and nb.count(best) >= 7:
                out[y, x, :3] = best
    return out


def form_light(px: np.ndarray, protect: np.ndarray) -> np.ndarray:
    """Top/left silhouette edge one step lighter, bottom/right one step darker."""
    out = px.copy()
    a = px[..., 3] > 0
    p = np.pad(a, 1)
    up, left = ~p[:-2, 1:-1], ~p[1:-1, :-2]
    down, right = ~p[2:, 1:-1], ~p[1:-1, 2:]
    rgb = out[..., :3].astype(float)
    dark = rgb.sum(-1) < 90
    lit = a & ~protect & ~dark & (up | left) & ~(down | right)
    shade = a & ~protect & (down | right) & ~(up | left)
    rgb[lit] = rgb[lit] + (255 - rgb[lit]) * 0.16
    rgb[shade] = rgb[shade] * 0.8
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return out


def view_of(raw: str, opts: dict):
    im = Image.open(REPO / "art" / "model-sheets" / "raw" / f"{raw}.jpg").convert("RGB")
    bg = im.getpixel((8, 8))
    x0, y0, x1, y1 = opts.get("box") or cb.blobs_x(im, 4)[1]
    y1 -= int(opts.get("crop_bottom", 0))
    return im.crop((max(0, x0 - 8), max(0, y0 - 8), min(im.size[0], x1 + 8), min(im.size[1], y1 + 8))), bg


def scaled_pre_edits(ops, k: float):
    """The v0.9 grid edits (art/characters/build.py PRE_EDITS) on a grid k times as big: boxes and
    rails scale, single pixels are dropped (the hand on the rail is redrawn by the rail)."""
    out = []
    for op in ops:
        if op[0] == "pad":
            out.append(("pad", op[1], int(round(op[2] * k))))
        elif op[0] == "erase":
            out.append(("erase",) + tuple(int(round(v * k)) for v in op[1:]))
        elif op[0] == "rail":
            out.append(("rail",) + tuple(int(round(v * k)) for v in op[1:]))
    return out


def figure(name: str) -> Image.Image:
    """One colleague or player, reduced with detail, outlined, padded and stepping: a v0.11-geometry
    strip (before the v0.12 head)."""
    entry = next(c for c in cb.CHARS if c[0] == name)
    key, raw, height, keep = entry[:4]
    opts = entry[4] if len(entry) > 4 else {}
    cb.TEAL_STRICT = bool(opts.get("teal_strict"))
    view, bg = view_of(raw, opts)
    new_h = round(height * SCALE)
    px = reduce_detail(view, bg, new_h, keep)
    sp = Image.fromarray(px, "RGBA")
    if "pre_edits" in opts:
        sp = cb.pre_edit(sp, scaled_pre_edits(cb.PRE_EDITS[opts["pre_edits"]], new_h / height))
    if opts.get("largest"):
        sp = cb.largest_shape(sp)
    if "warm_to" in opts:
        sp = cb.warm_to(sp, opts["warm_to"])
    if "off_orange" in opts:
        sp = cb.off_orange(sp, opts["off_orange"])
    if not key.startswith("speler"):
        sp = cb.lift_darks(sp, amount=0.5, below=160)
    arr = np.asarray(sp).copy()
    arr = form_light(arr, signal(arr))
    sp = cv.outline(cv.trim_lone(arr))
    if key == "de-ringlamp":
        a = np.asarray(sp).copy()
        ys, xs = np.where(cb.is_teal(a[..., :3]) & (a[..., 3] > 0))
        if len(ys):
            cx, cy = int(round(xs.mean())), int(round(ys.mean()))
            a[cy, cx, :3] = INK
            a[cy - 1, cx, :3] = INK
        sp = Image.fromarray(a, "RGBA")
    return cb.hover_frames(cb.shadow_pad(sp)) if opts.get("float") else cb.walk_frames(cb.shadow_pad(sp))


# --- the v0.12 head on top ------------------------------------------------------------------------

def chibi(base: Image.Image, variants: dict[str, Image.Image]) -> tuple[Image.Image, dict, dict]:
    frames = ch.frames_of(base)
    geos = [ch.head_geometry(f) for f in frames]
    pl, pt = ch.needs(frames, geos)
    fw, h = frames[0].shape[1], frames[0].shape[0]
    out = ch.join([ch.chibi_frame(f, g, pl, pt, fw + 2 * pl, h + pt, True) for f, g in zip(frames, geos)])
    vout = {}
    for v, vimg in variants.items():
        vframes = ch.frames_of(vimg)
        vx = (vframes[0].shape[1] - fw) // 2
        vy = vframes[0].shape[0] - h
        vout[v] = ch.join([ch.chibi_frame(f, g, pl, pt, fw + 2 * pl + 2 * vx, h + pt + vy, True, vx, vy)
                           for f, g in zip(vframes, geos)])
    return out, vout, {"pad": (pl, pt), "geos": geos}


def box_scale(base: Image.Image, variants: dict[str, Image.Image]) -> tuple[Image.Image, dict]:
    frames = ch.frames_of(base)
    fw, h = frames[0].shape[1], frames[0].shape[0]
    top, bottom = ch.figure_rows(frames[0])
    pt = int(np.ceil((bottom - top + 1) * (ch.BOX_SCALE - 1))) + 2
    pl = int(np.ceil(fw * (ch.BOX_SCALE - 1) / 2)) + 2
    out = ch.join([ch.scale_box(f, fw + 2 * pl, h + pt, pl, pt) for f in frames])
    vout = {}
    for v, vimg in variants.items():
        vframes = ch.frames_of(vimg)
        vx = (vframes[0].shape[1] - fw) // 2
        vy = vframes[0].shape[0] - h
        vout[v] = ch.join([ch.scale_box(f, fw + 2 * pl + 2 * vx, h + pt + vy, pl, pt) for f in vframes])
    return out, vout


def build_colleague(name: str, box: bool) -> tuple[Image.Image, Image.Image]:
    base11 = figure(name)
    old10 = git_png(V10, f"characters/{name}.png")
    variants = {}
    for stage in cv.STAGES:
        ov = git_png(V10, f"characters/{name}-{stage}.png")
        if ov is not None:
            variants[stage] = cv.transfer_variant(old10, ov, base11, stage)
    if box:
        out, vout = box_scale(base11, variants)
    else:
        out, vout, _ = chibi(base11, variants)
    out.save(CHAR_DIR / f"{name}.png", optimize=True)
    for v, img in vout.items():
        img.save(CHAR_DIR / f"{name}-{v}.png", optimize=True)
    print("wrote", name, out.size, sorted(vout))
    return git_png(V12, f"characters/{name}.png"), out


# --- players and their wearables ------------------------------------------------------------------

def box_of(fr: np.ndarray):
    a = fr[..., 3] == 255
    ys, xs = np.where(a)
    return xs.min(), ys.min(), xs.max(), ys.max()


def map_overlay(ov: Image.Image, old_base: Image.Image, new_base: Image.Image) -> Image.Image:
    """An overlay drawn on old_base's frames, onto new_base's frames (same frame count): each new
    pixel samples the old overlay through the per-axis scale between the two figures' boxes,
    anchored at the feet row and the centre column."""
    of, nf, vf = ch.frames_of(old_base), ch.frames_of(new_base), ch.frames_of(ov)
    nh, nw = nf[0].shape[:2]
    res = []
    for k in range(FRAMES):
        bx0, by0, bx1, by1 = box_of(of[k])
        nx0, ny0, nx1, ny1 = box_of(nf[k])
        sx = (nx1 - nx0 + 1) / (bx1 - bx0 + 1)
        sy = (ny1 - ny0 + 1) / (by1 - by0 + 1)
        ocx, ncx = (bx0 + bx1 + 1) / 2, (nx0 + nx1 + 1) / 2
        out = np.zeros((nh, nw, 4), np.uint8)
        src = vf[k]
        for Y in range(nh):
            oy = int(np.floor(by1 + 1 + (Y + 0.5 - ny1 - 1) / sy))
            if not 0 <= oy < src.shape[0]:
                continue
            for X in range(nw):
                ox = int(np.floor(ocx + (X + 0.5 - ncx) / sx))
                if 0 <= ox < src.shape[1] and src[oy, ox, 3] > 0:
                    out[Y, X] = src[oy, ox]
        res.append(out)
    return ch.join(res)


def build_players(only: set[str]) -> list[tuple[Image.Image, Image.Image]]:
    pairs = []
    speler = None
    for name in PLAYERS:
        if only and name not in only and not (name == "speler" and "wear" in only):
            continue
        base11 = figure(name)
        out, _, geo = chibi(base11, {})
        out.save(CHAR_DIR / f"{name}.png", optimize=True)
        print("wrote", name, out.size)
        pairs.append((git_png(V12, f"characters/{name}.png"), out))
        if name == "speler":
            speler = (base11, geo)
    if speler is not None:
        build_wear(*speler)
    return pairs


def build_wear(base11: Image.Image, geo: dict) -> None:
    """Every overlay of wear/ at v0.11 (drawn on speler's v0.10 frame) onto the new speler."""
    old_speler = git_png(V11, "characters/speler.png")
    pl, pt = geo["pad"]
    names = subprocess.run(["git", "-C", str(REPO), "ls-tree", "--name-only", V11, "themes/b_helpdesk/wear/"],
                           check=True, capture_output=True, text=True).stdout.split()
    fw, h = base11.width // FRAMES, base11.height
    for rel in names:
        if not rel.endswith(".png"):
            continue
        ov = git_png(V11, rel.split("themes/b_helpdesk/", 1)[1])
        mapped = map_overlay(ov, old_speler, base11)
        frames = ch.frames_of(mapped)
        res = [ch.chibi_frame(f, g, pl, pt, fw + 2 * pl, h + pt, False) for f, g in zip(frames, geo["geos"])]
        ch.join(res).save(WEAR_DIR / Path(rel).name)
    print("wrote", len(names), "wearables")


# --- eyes: blink and wide -------------------------------------------------------------------------

MINT = (196, 230, 216)
EYE_WHITE = (236, 240, 250)
LID = (58, 36, 102)


def eye_mask(px: np.ndarray) -> np.ndarray:
    """The eye pixels: exactly the possessed teal or its light core."""
    rgb = px[..., :3]
    return (px[..., 3] > 0) & ((rgb == np.array(cb.TEAL_HI)).all(-1) | (rgb == np.array(cb.TEAL)).all(-1))


def grow8(m: np.ndarray, offsets=None) -> np.ndarray:
    H, W = m.shape
    out = np.zeros_like(m)
    for dy, dx in offsets or [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]:
        sh = np.zeros_like(m)
        sh[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = m[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
        out |= sh
    return out


def eye_looks(img: Image.Image) -> tuple[Image.Image, Image.Image]:
    """blink: the eyes shut (a lid in the sprite's dark violet); wide: every eye pixel grows to a
    2x2 teal eye in a pale ring with an ink edge, popping out past the silhouette if it has to
    (the startled cartoon eye)."""
    a = np.asarray(img).copy()
    eye = eye_mask(a)
    shut = a.copy()
    shut[eye] = LID + (255,)
    wide = a.copy()
    big = grow8(eye, [(0, 0), (0, 1), (1, 0), (1, 1)])
    ring = grow8(big) & ~big
    edge = grow8(big | ring) & ~(big | ring) & (a[..., 3] == 0)
    wide[edge] = INK + (255,)
    wide[ring] = EYE_WHITE + (255,)
    wide[big] = cb.TEAL + (255,)
    wide[eye] = cb.TEAL_HI + (255,)
    return Image.fromarray(shut, "RGBA"), Image.fromarray(wide, "RGBA")


def tentacle_eye(img: Image.Image, per_frame: bool) -> Image.Image:
    """The tentacle's own teal (its suckers) turns mint, then it gets one eye near its tip: a teal
    pixel in a pale one, on the third body row from the top, in the middle of that row."""
    a = np.asarray(img).copy()
    a[eye_mask(a)] = MINT + (255,)
    fw = a.shape[1] // FRAMES if per_frame else a.shape[1]
    for k in range(FRAMES if per_frame else 1):
        f = a[:, k * fw:(k + 1) * fw]
        body = (f[..., 3] > 0) & (np.abs(f[..., :3].astype(int) - np.array(INK)).sum(-1) >= 30)
        ys, xs = np.where(body)
        if not len(ys):
            continue
        rows = sorted(set(ys.tolist()))
        y = rows[min(2, len(rows) - 1)]
        cols = sorted(xs[ys == y].tolist())
        x = int(cols[len(cols) // 2])
        f[y, x] = cb.TEAL_HI + (255,)
    return Image.fromarray(a, "RGBA")


def build_eyes() -> None:
    """The wearables come fresh from build_wear; the icons from v0.12 (so a re-run is the same)."""
    for rel, strip in (("wear/m-shadow.png", True), ("wear/m-tentacle.png", True),
                       ("props/icon-schaduw.png", False), ("props/icon-tentakel.png", False)):
        path = THEME / rel
        img = git_png(V12, rel) if rel.startswith("props/") else Image.open(path).convert("RGBA")
        if "tent" in rel:
            img = tentacle_eye(img, strip)
        img.save(path)
        shut, wide = eye_looks(img)
        stem = path.with_suffix("")
        shut.save(f"{stem}-blink.png")
        wide.save(f"{stem}-wide.png")
    print("wrote eye looks")


# --- Dagon and his fish ---------------------------------------------------------------------------

SCALE_G = (64, 118, 110)    # scales, a sea green
SCALE_HI = (104, 164, 146)
SCALE_DK = (40, 78, 80)
BELLY_C = (176, 196, 160)
BELLY_DK = (132, 152, 126)
FIN = (60, 96, 140)
FIN_HI = (96, 140, 186)
TIE = (150, 40, 60)
LANYARD = (200, 200, 210)
FISH = (170, 186, 204)
FISH_DK = (104, 118, 140)


def dagon_pose() -> Image.Image:
    """Dagon, standing: a big, hunched fish-man with a crest fin, bulging eyes, gill slits, webbed
    hands and feet, a soggy office tie and a lanyard, a fish in his raised hand ready to throw.
    Drawn on a 40x60 grid (a head taller than a colleague); outline, shadow and step cycle as the
    colleagues."""
    W, H = 40, 60
    a = np.zeros((H, W, 4), np.uint8)

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            a[y, x] = tuple(c) + (255,)

    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, c)

    def ell(cx, cy, rx, ry, c):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    put(x, y, c)

    def is_(x, y, c):
        return a[y, x, 3] > 0 and tuple(a[y, x, :3]) == tuple(c)

    MOUTH = (28, 44, 50)
    # legs: thick and a little bowed, big webbed feet
    rect(12, 47, 17, 55, SCALE_DK)
    rect(23, 47, 28, 55, SCALE_DK)
    rect(13, 47, 15, 54, SCALE_G)
    rect(24, 47, 26, 54, SCALE_G)
    rect(8, 56, 18, 59, FIN)
    rect(22, 56, 32, 59, FIN)
    for x in (9, 12, 15, 23, 26, 29):
        put(x, 59, FIN_HI)
        put(x, 58, FIN_HI)
    # the right arm, raised, behind the body
    rect(30, 15, 34, 31, SCALE_G)
    rect(34, 15, 34, 31, SCALE_DK)
    rect(30, 15, 30, 28, SCALE_HI)
    # body: a barrel with a pale, plated belly
    ell(20, 36, 11.5, 13, SCALE_G)
    ell(20, 38, 7, 10, BELLY_C)
    for y in range(31, 48, 3):
        for x in range(12, 29):
            if is_(x, y, BELLY_C):
                put(x, y, BELLY_DK)
    # scales on the flanks
    for y in range(25, 48, 3):
        for x in range(8, 33, 3):
            xx = x + (y // 3) % 2
            if is_(xx, y, SCALE_G):
                put(xx, y, SCALE_HI)
            if 0 <= xx + 1 < W and y + 1 < H and is_(xx + 1, y + 1, SCALE_G):
                put(xx + 1, y + 1, SCALE_DK)
    # the left arm hangs, a webbed hand
    rect(6, 27, 10, 42, SCALE_G)
    rect(6, 27, 6, 41, SCALE_DK)
    rect(10, 27, 10, 41, SCALE_HI)
    rect(4, 42, 11, 46, FIN)
    for x in (4, 7, 10):
        put(x, 46, FIN_HI)
    # the soggy tie and the lanyard with a blank badge
    rect(19, 25, 21, 26, TIE)
    rect(19, 27, 20, 38, TIE)
    put(21, 30, (120, 30, 48))
    put(21, 34, (120, 30, 48))
    rect(18, 39, 21, 40, TIE)
    for k in range(8):
        put(14 + k // 2, 25 + k, LANYARD)
        put(26 - k // 2, 25 + k, LANYARD)
    rect(16, 33, 19, 36, (240, 240, 232))
    rect(17, 34, 18, 34, (40, 110, 200))
    # the raised webbed hand and the fish in it (head up, tail fork at the top)
    rect(29, 11, 35, 14, FIN)
    for x in (29, 32, 35):
        put(x, 10, FIN_HI)
    ell(33, 5, 2.6, 5.2, FISH)
    rect(32, 1, 33, 2, FISH_DK)
    put(31, 0, FISH)
    put(35, 0, FISH)
    put(31, 1, FISH)
    put(35, 1, FISH)
    put(34, 7, FISH_DK)
    put(33, 8, (20, 18, 28))
    for y in (4, 6):
        put(32, y, FISH_DK)
    # the head: broad and low on the shoulders, a fish's face
    ell(20, 17, 10.5, 8, SCALE_G)
    ell(20, 20, 8.5, 4, SCALE_HI)
    for x in range(11, 30):
        if is_(x, 24, SCALE_HI) or is_(x, 24, SCALE_G):
            put(x, 24, SCALE_DK)
    # the wide mouth, corners turned down
    rect(13, 21, 27, 21, MOUTH)
    put(12, 22, MOUTH)
    put(28, 22, MOUTH)
    rect(15, 22, 25, 22, BELLY_DK)
    # bulging eyes at the sides: pale, a dark rim, the possessed teal in them
    for ex in (11, 29):
        ell(ex, 14, 2.8, 2.8, (236, 240, 232))
        put(ex, 14, cb.TEAL_HI)
        put(ex + (1 if ex > 20 else -1), 14, cb.TEAL)
        put(ex, 15, cb.TEAL)
    # gill slits on the neck
    for gy in (25, 27, 29):
        rect(8, gy, 10, gy, SCALE_DK)
        rect(30, gy, 32, gy, SCALE_DK)
    # the crest fin, spines and webbing
    for x in range(12, 29):
        top = 6 + abs(x - 20) // 2
        for y in range(top, 11):
            put(x, y, FIN_HI if x % 3 == 0 else FIN)
    img = Image.fromarray(a, "RGBA")
    return img


def build_dagon() -> Image.Image:
    sp = dagon_pose()
    arr = np.asarray(sp).copy()
    arr = form_light(arr, signal(arr))
    sp = cv.outline(cv.trim_lone(arr))
    strip = cb.walk_frames(cb.shadow_pad(sp))
    strip.save(CHAR_DIR / "de-dagon.png", optimize=True)
    print("wrote de-dagon", strip.size)
    return strip


# --- preview --------------------------------------------------------------------------------------

def preview(pairs, extra) -> None:
    cells = []
    for b, a in pairs:
        if b is None:
            b = Image.new("RGBA", (4, 4))
        b0 = b.crop((0, 0, b.width // FRAMES, b.height))
        a0 = a.crop((0, 0, a.width // FRAMES, a.height))
        w = b0.width + a0.width + 6
        hh = max(b0.height, a0.height)
        c = Image.new("RGBA", (w, hh), CARPET)
        c.alpha_composite(b0, (0, hh - b0.height))
        c.alpha_composite(a0, (b0.width + 6, hh - a0.height))
        cells.append(c)
    cells += extra
    per_row = 6
    cw = max(c.width for c in cells) + 10
    chh = max(c.height for c in cells) + 8
    rows = (len(cells) + per_row - 1) // per_row
    out = Image.new("RGBA", (cw * per_row + 10, chh * rows + 8), CARPET)
    for k, c in enumerate(cells):
        out.alpha_composite(c, (10 + (k % per_row) * cw, 8 + (k // per_row) * chh + chh - 8 - c.height))
    DOCS.mkdir(parents=True, exist_ok=True)
    out.resize((out.width * 3, out.height * 3), Image.NEAREST).save(DOCS / "art-detail-before-after.png")


def main(argv: list[str]) -> None:
    only = set(argv)
    pairs = build_players(only)
    for name in ENEMIES + BOXES:
        if only and name not in only:
            continue
        pairs.append(build_colleague(name, name in BOXES))
    extra = []
    # the eyes go on the freshly mapped wearables, so a speler rebuild redraws them too
    if not only or only & {"eyes", "wear", "speler"}:
        build_eyes()
    if not only or "dagon" in only:
        d = build_dagon()
        extra.append(d.crop((0, 0, d.width // FRAMES, d.height)))
    if not only:
        preview(pairs, extra)


if __name__ == "__main__":
    main(sys.argv[1:])
