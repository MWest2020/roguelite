#!/usr/bin/env python3
"""v0.15 characters (docs/design/v0.15 topic 2; Mark, mail 17 Dec 2026 on the design sheets: "Ow man,
I LOVE these. Please tell me they will be anywhere as near in the game?").

* Vera, the network engineer (new playable): her model sheet (art/model-sheets/raw/ms15-vera.jpg, agy,
  the sheet Mark saw) through the same chain as the other three players (art/detail-v13/build.py
  `figure` + `chibi`: palette-majority reduction to 47 px, form light, ink outline, floor shadow, the
  4-frame step, the v0.12 head) -> characters/speler-vera.png. Hand clean-up on the grid after it:
  the cardigan to one mustard ramp (the reduction leans it to the player's orange, a gameplay signal
  only the lanyard may carry), the orange lanyard drawn in (too thin to survive the reduction), a
  catch-light in each eye.
* Mike's slim headset: mike.py (hand edit of speler.png and wear/headset.png).
* Portraits for the pick screen: the four busts of art/model-sheets/raw/ms15-portraits.jpg (agy, from
  the design's portraits with Mike's slim headset) -> portraits/<id>.png, 48x64 game pixels:
  the panel quantised to 24 colours, every game pixel the most common colour of its block (no
  averaging, so no blur), then a 1-pixel ink frame.

Run: uv run --quiet --with numpy --with pillow python art/characters-v15/build.py
Provenance: art/model-sheets/provenance.yml (ms15-*).
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CHAR = REPO / "themes/b_helpdesk/characters"
DOCS = REPO / "docs/images/v0.15"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


d13 = _load("d13", REPO / "art/detail-v13/build.py")
mike = _load("mike15", HERE / "mike.py")
cb = d13.cb

INK = (20, 18, 28)
ORANGE = (255, 159, 28)
# The mustard ramp of her cardigan: light, mid, shade.
MUSTARD = [(238, 196, 84), (214, 160, 52), (164, 112, 36)]
GLINT = (236, 240, 250)
SKIN = (245, 184, 138)
EYE = (5, 4, 6)
BROW = (90, 51, 60)
MOUTH = (208, 132, 97)
PORTRAIT = (48, 64)
PORTRAITS = ["eerstelijns", "hotdesker", "sysadmin", "vera"]


def vera() -> Image.Image:
    cb.CHARS.append(("speler-vera", "ms15-vera", 40, [], {"off_orange": 16}))
    base = d13.figure("speler-vera")
    out, _, _ = d13.chibi(base, {})
    a = np.asarray(out).copy()
    fw = a.shape[1] // 4
    # Mustard: every yellow-ochre pixel to the ramp by its brightness.
    rgb = a[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ochre = (a[..., 3] > 0) & (r > 120) & (g > 90) & (b < 110) & (r - b > 90) & (g - b > 60)
    lum = rgb.sum(2)
    for y, x in zip(*np.where(ochre)):
        k = 0 if lum[y, x] > 480 else (1 if lum[y, x] > 330 else 2)
        a[y, x, :3] = MUSTARD[k]
    top0 = np.where(a[:, :fw, 3].any(1))[0][0]
    for k in range(4):
        f = a[:, k * fw:(k + 1) * fw]
        dy = np.where(f[..., 3].any(1))[0][0] - top0
        # The lanyard: two strands from the collar to the badge (frame 0 grid, v0.15 build).
        for x, y in ((20, 32), (20, 33), (21, 34), (21, 35), (22, 36), (22, 37),
                     (24, 32), (24, 33), (24, 34), (24, 35), (23, 36), (23, 37)):
            f[y + dy, x] = (*ORANGE, 255)
        # The face redrawn on the grid: the reduction leaves hair strands and a pencil shadow
        # across it and two eyes of different sizes. Skin, two 2x4 eyes with a catch-light, brows,
        # a small mouth.
        for y in range(16, 24):
            for x in range(17, 29):
                f[y + dy, x] = (*SKIN, 255)
        for x0 in (19, 26):
            for x in (x0, x0 + 1):
                f[16 + dy, x - 1 + (x0 == 26)] = (*BROW, 255)
                for y in range(18, 22):
                    f[y + dy, x] = (*EYE, 255)
            f[18 + dy, x0] = (*GLINT, 255)
        f[16 + dy, 20] = (*BROW, 255)
        f[16 + dy, 25] = (*BROW, 255)
        for x in (22, 23):
            f[24 + dy, x] = (*MOUTH, 255)
    img = Image.fromarray(a, "RGBA")
    img.save(CHAR / "speler-vera.png", optimize=True)
    print("wrote speler-vera.png", img.size)
    return img


def portraits() -> list[Image.Image]:
    src = Image.open(REPO / "art/model-sheets/raw/ms15-portraits.jpg").convert("RGB")
    im = np.asarray(src).astype(int)
    outer = im[20, 20]
    panel = im[200, 50]
    boxes = [36, 363, 690, 1017]
    w, h = 291, 388
    y0 = 150
    outs = []
    for k, x0 in enumerate(boxes):
        crop = im[y0:y0 + h, x0:x0 + w].copy()
        # Above the panel the sheet's outer slate shows round the heads: the panel's colour there.
        near = np.abs(crop - outer).sum(2) < 24
        near[185 - y0:] = False
        crop[near] = panel
        q = Image.fromarray(crop.astype(np.uint8), "RGB").quantize(24, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        idx = np.asarray(q)
        pal = np.array(q.getpalette()[:72]).reshape(-1, 3)
        W, H = PORTRAIT
        out = np.zeros((H, W, 4), np.uint8)
        for Y in range(H):
            ya, yb = int(Y * h / H), int((Y + 1) * h / H)
            for X in range(W):
                xa, xb = int(X * w / W), int((X + 1) * w / W)
                blk = idx[ya:yb, xa:xb].ravel()
                cnt = np.bincount(blk, minlength=len(pal)).astype(float)
                # Dark lines weigh more, so outlines and eyes survive the reduction.
                cnt[pal.sum(1) < 150] *= 1.5
                out[Y, X, :3] = pal[cnt.argmax()]
                out[Y, X, 3] = 255
        out[0, :, :3] = INK
        out[-1, :, :3] = INK
        out[:, 0, :3] = INK
        out[:, -1, :3] = INK
        img = Image.fromarray(out, "RGBA")
        (CHAR.parent / "portraits").mkdir(exist_ok=True)
        img.save(CHAR.parent / "portraits" / f"{PORTRAITS[k]}.png", optimize=True)
        outs.append(img)
    print("wrote", len(outs), "portraits")
    return outs


def preview(v: Image.Image, ps: list[Image.Image]) -> None:
    strips = [Image.open(CHAR / f"{n}.png").convert("RGBA") for n in ["speler", "speler-snel", "speler-zwaar"]] + [v]
    cells = []
    for p, s in zip(ps, strips):
        fw = s.width // 4
        c = Image.new("RGBA", (p.width + fw + 6, max(p.height, s.height)), (59, 69, 88, 255))
        c.alpha_composite(p, (0, 0))
        c.alpha_composite(s.crop((0, 0, fw, s.height)), (p.width + 4, c.height - s.height))
        cells.append(c)
    W = sum(c.width for c in cells) + 8 * (len(cells) + 1)
    H = max(c.height for c in cells) + 16
    out = Image.new("RGBA", (W, H), (30, 34, 46, 255))
    x = 8
    for c in cells:
        out.alpha_composite(c, (x, 8))
        x += c.width + 8
    DOCS.mkdir(parents=True, exist_ok=True)
    out.resize((W * 4, H * 4), Image.NEAREST).save(DOCS / "characters.png")


def main(argv: list[str]) -> None:
    mike.main()
    v = vera()
    ps = portraits()
    preview(v, ps)


if __name__ == "__main__":
    main(sys.argv[1:])
