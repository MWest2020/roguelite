"""Build the Theme B character sprites (direction A) for the 480x270 game grid.

Source: the approved model sheets' three-quarter view (art/model-sheets/raw/, provenance there).
Steps, all on the real grid, no image model involved:
  1. cut the three-quarter view out of the flat background;
  2. reduce it to gameplay height with a palette-mode filter: every game pixel takes the most
     common colour of its source block from the character's own 28-colour palette (dark lines
     weighted up), so colours stay the sheet's colours instead of averaged mud;
  3. keep the signal details a plain reduction loses: the possessed teal of eyes and earpieces
     (enemies) and the player's orange lanyard, whenever a block holds enough of them;
  4. a 1-pixel ink outline and a 1-pixel rim of light on the top-left edges (light from the top
     left, style guide §10), so the silhouette reads on the carpet;
  5. hand edits per character (EDITS: pixel, colour), the clean-up pass on the grid;
  6. a clean-up of single-pixel noise (clean(): an interior pixel whose neighbours mostly share
     one similar colour takes it), then near-black clothing lifted towards charcoal violet
     (lift_darks, enemies only) so suits separate from the dark carpet, both before the outline;
  7. a firmer dithered floor shadow and a 4-frame step cycle (pose, left leg lifted, passing
     with a 1-pixel bob, right leg lifted), side by side in one strip.
Run: python3 art/characters/build.py   (needs Pillow and numpy)
Writes: themes/b_helpdesk/characters/<name>.png (strip of FRAMES frames) and art/characters/preview.png.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

S = Path(__file__).resolve().parent
REPO = S.parent.parent
sys.path.insert(0, str(REPO / "art" / "style-frames"))
from compose import blobs_x  # noqa: E402

OUT = REPO / "themes" / "b_helpdesk" / "characters"
INK = (20, 18, 28)
TEAL = (45, 226, 196)
TEAL_HI = (190, 255, 240)
ORANGE = (255, 159, 28)
FRAMES = 4

# name, raw turnaround, height in game pixels (outline excluded), signal colours to keep
# v0.2 (Mark's playtest of 4 Dec 2026: "enemies mogen meer dezelfde stijl als main character"):
# the enemies come from the ms2-* sheets, drawn by agy in the player's stocky proportions with the
# player's sheet as the style reference; the bosses and familiars are new (provenance.yml).
CHARS = [
    ("speler", "ms-player-v2", 40, ["orange"]),
    ("de-klant", "ms2-klant", 40, ["teal"]),
    ("de-projectmanager", "ms2-pm", 42, ["teal"]),
    ("de-scrum-master", "ms2-scrum", 41, ["teal"]),
    ("de-stagiair", "ms2-stagiair", 38, ["teal"]),
    ("boss-manager", "ms2-boss-manager", 60, ["teal"]),
    ("boss-hr", "ms2-boss-hr", 58, ["teal"]),
    ("snort", "ms2-snort", 22, []),
    ("snorkast", "ms2-snorkast", 24, []),
    # v0.3 (Mark's playtest of 4 Dec 2026: "no new enemies, no new bosses"): five new enemies and
    # five new bosses, drawn by agy with the player's sheet as the style reference.
    ("de-printer", "ms3-printer", 30, ["teal"]),
    ("de-recruiter", "ms3-recruiter", 40, ["teal"]),
    ("de-influencer", "ms3-influencer", 40, ["teal"]),
    ("de-consultant", "ms3-consultant", 41, ["teal"]),
    ("de-melding", "ms3-melding", 18, ["teal"]),
    ("boss-kater", "ms3-boss-kater", 60, ["teal"]),
    ("boss-ambitie", "ms3-boss-ambitie", 60, ["teal"]),
    ("boss-klant", "ms3-boss-klant", 60, ["teal"]),
    ("boss-printer", "ms3-boss-printer", 68, ["teal"]),
    ("boss-cthulhu", "ms3-boss-cthulhu", 104, ["teal"]),
]

# Hand edits after the reduction: (x, y, colour) in sprite pixels (outline included, before the
# shadow padding). Eyes get a bright teal core so the possession reads at gameplay size.
# (The M1 sheets needed De Klant's eyes and mouth redrawn; the v0.2 sheets reduce cleanly.)
EDITS = {}


def is_teal(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g > 150) & (b > 130) & (r < 150) & (g - r > 60)


def is_orange(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 200) & (g > 90) & (g < 190) & (b < 90)


def reduce(view, bg, height, keep):
    src = np.asarray(view.convert("RGB")).astype(float)
    mask = np.abs(src - np.array(bg, float)).sum(2) >= 48
    ys, xs = np.where(mask)
    src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    mask = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = mask.shape
    width = max(1, round(w * height / h))
    subj = Image.fromarray(np.where(mask[..., None], src, 0).astype("uint8"))
    pal = np.array(subj.quantize(colors=28, method=Image.Quantize.MEDIANCUT).getpalette()[:28 * 3], float).reshape(-1, 3)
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
            if "teal" in keep and is_teal(blk).mean() > 0.12:
                out[y, x] = TEAL_HI + (255,) if is_teal(blk).mean() > 0.3 else TEAL + (255,)
                continue
            if "orange" in keep and is_orange(blk).mean() > 0.2:
                out[y, x] = ORANGE + (255,)
                continue
            idx = np.argmin(((blk[:, None, :] - pal[None]) ** 2).sum(2), 1)
            cnt = np.bincount(idx, minlength=len(pal)).astype(float)
            cnt[lum < 120] *= 1.6  # dark lines survive the reduction
            out[y, x, :3] = pal[cnt.argmax()]
            out[y, x, 3] = 255
    return Image.fromarray(out, "RGBA")


def outline_and_rim(sp):
    w, h = sp.size
    a = np.asarray(sp.getchannel("A")) > 0
    big = np.zeros((h + 2, w + 2), bool)
    big[1:-1, 1:-1] = a
    ring = np.asarray(Image.fromarray(big.astype("uint8") * 255).filter(ImageFilter.MaxFilter(3))) > 0
    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    out[ring] = INK + (255,)
    px = np.asarray(sp).copy()
    # rim light: pixels whose upper or left neighbour is outside the silhouette
    up = np.zeros_like(a)
    up[1:] = ~a[:-1]
    up[0] = True
    left = np.zeros_like(a)
    left[:, 1:] = ~a[:, :-1]
    left[:, 0] = True
    rim = a & (up | left)
    col = px[..., :3].astype(int)
    col[rim] = np.minimum(255, col[rim] * 1.25 + 18)
    px[..., :3] = col.astype(np.uint8)
    inner = out[1:-1, 1:-1]
    inner[a] = px[a]
    return Image.fromarray(out, "RGBA")


def shadow_pad(sp):
    """Adds two rows below the feet and a dithered ellipse shadow behind them."""
    w, h = sp.size
    W = w + 4
    out = Image.new("RGBA", (W, h + 2), (0, 0, 0, 0))
    a = np.asarray(sp.getchannel("A")) > 0
    cols = np.where(a[-3:].any(0))[0]
    cx = (cols.min() + cols.max()) / 2 + 2 if len(cols) else W / 2
    rx = max(6, (cols.max() - cols.min()) / 2 + 3) if len(cols) else W / 3
    px = out.load()
    for y in range(h - 3, h + 2):
        for x in range(W):
            dx = (x - cx) / rx
            dy = (y - (h - 0.5)) / 2.2
            if dx * dx + dy * dy <= 1 and ((x + y) % 2 == 0 or dx * dx + dy * dy < 0.7):
                px[x, y] = (10, 12, 20, 175)
    out.alpha_composite(sp, (2, 0))
    return out


def walk_frames(sp):
    """Four frames from one pose, a real step cycle instead of a shuffle: 0 the pose (also the
    idle frame), 1 the left lower leg lifted 3 px (its foot leaves the floor), 2 passing (the body
    up 1 px), 3 the right leg lifted. The lifted lower leg is drawn over the body above it, the
    planted one stays on the shadow, so every frame differs at gameplay size (the old cycle moved
    the lower legs by one pixel and read as standing still)."""
    w, h = sp.size
    arr = np.asarray(sp)
    a = arr[..., 3] > 0
    body = np.zeros_like(a)
    body[:-2] = a[:-2]
    rows = np.where(body.any(1))[0]
    top, bottom = rows.min(), rows.max()
    knee = top + int((bottom - top) * 0.74)
    cols = np.where(body[knee:].any(0))[0]
    mid = (cols.min() + cols.max() + 1) // 2 if len(cols) else w // 2
    figure = np.where(body[..., None], arr, 0).astype(np.uint8)
    ground = np.where(body[..., None], 0, arr).astype(np.uint8)  # the shadow rows and dither
    strip = Image.new("RGBA", (w * FRAMES, h), (0, 0, 0, 0))
    for k in range(FRAMES):
        bob = 1 if k == 2 else 0
        lift_left = k == 1
        lift_right = k == 3
        layer = np.zeros_like(arr)
        # body above the knee: rises by `bob` on the passing frames
        for y in range(top, knee):
            for x in range(w):
                if figure[y, x, 3]:
                    layer[y - bob, x] = figure[y, x]
        if bob:
            # the knee row stays, so the body does not tear from the legs
            for x in range(w):
                if figure[knee - 1, x, 3] and not layer[knee - 1, x, 3]:
                    layer[knee - 1, x] = figure[knee - 1, x]
        # lower legs: the planted one first, the lifted one 3 px higher on top of it
        for lifted in (False, True):
            for y in range(knee, h):
                for x in range(w):
                    if not figure[y, x, 3]:
                        continue
                    left = x < mid
                    up = 3 if (left and lift_left) or (not left and lift_right) else 0
                    if (up > 0) != lifted:
                        continue
                    layer[y - up, x] = figure[y, x]
        frame = Image.fromarray(ground, "RGBA")
        frame.alpha_composite(Image.fromarray(layer, "RGBA"))
        strip.alpha_composite(frame, (k * w, 0))
    return strip


def lift_darks(sp, target=(78, 74, 98), amount=0.45, below=150):
    """Near-black clothing (the suits) moves part of the way to a charcoal violet, so a dark
    figure still separates from the dark carpet and its ink outline reads around it."""
    px = np.asarray(sp).copy()
    a = px[..., 3] > 0
    rgb = px[..., :3].astype(float)
    dark = a & (rgb.sum(2) < below) & ~is_teal(px[..., :3])
    rgb[dark] += (np.array(target, float) - rgb[dark]) * amount
    px[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return Image.fromarray(px, "RGBA")


def clean(sp, keep):
    """Crisper sprites: an interior pixel whose four neighbours mostly share one other, similar
    colour takes that colour (the reduction's single-pixel noise), signal colours excepted."""
    px = np.asarray(sp).copy()
    a = px[..., 3] > 0
    h, w = a.shape
    out = px.copy()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not a[y, x]:
                continue
            c = tuple(px[y, x, :3])
            if ("teal" in keep and is_teal(px[y, x, :3][None])[0]) or ("orange" in keep and is_orange(px[y, x, :3][None])[0]):
                continue
            nb = [tuple(px[y + dy, x + dx, :3]) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if a[y + dy, x + dx]]
            if len(nb) < 4:
                continue
            best = max(set(nb), key=nb.count)
            if best != c and nb.count(best) >= 3 and sum(abs(int(p) - int(q)) for p, q in zip(best, c)) < 150:
                out[y, x, :3] = best
    return Image.fromarray(out, "RGBA")


def build(key, raw, height, keep):
    im = Image.open(REPO / "art" / "model-sheets" / "raw" / f"{raw}.jpg").convert("RGB")
    bg = im.getpixel((8, 8))
    x0, y0, x1, y1 = blobs_x(im, 4)[1]
    view = im.crop((max(0, x0 - 8), max(0, y0 - 8), min(im.size[0], x1 + 8), min(im.size[1], y1 + 8)))
    sp = clean(reduce(view, bg, height, keep), keep)
    if key != "speler":
        sp = lift_darks(sp)
    sp = outline_and_rim(sp).copy()
    px = sp.load()
    for x, y, c in EDITS.get(key, []):
        px[x, y] = tuple(c) + (255,)
    strip = walk_frames(shadow_pad(sp))
    OUT.mkdir(parents=True, exist_ok=True)
    strip.save(OUT / f"{key}.png", optimize=True)
    print("wrote", OUT / f"{key}.png", strip.size)
    return strip


def main():
    strips = [build(*c) for c in CHARS]
    fw = [s.width // FRAMES for s in strips]
    H = max(s.height for s in strips) + 4
    W = sum(w + 4 for w in fw) + 4
    prev = Image.new("RGBA", (W, H * FRAMES), (70, 82, 104, 255))
    x = 4
    for s, w in zip(strips, fw):
        for k in range(FRAMES):
            prev.alpha_composite(s.crop((k * w, 0, (k + 1) * w, s.height)), (x, k * H + H - s.height - 2))
        x += w + 4
    prev.resize((W * 6, H * FRAMES * 6), Image.Resampling.NEAREST).save(S / "preview.png", optimize=True)


if __name__ == "__main__":
    main()
