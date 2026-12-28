#!/usr/bin/env python3
"""Builds the art of the two style slices (docs/plans/art-overhaul.md) from the generated sheets.

Source: art/slices/src/*.jpg, made with agy's generate_image from art/slices/prompts/*.txt
(PROVENANCE.md). Output: themes/b_helpdesk/slice/
  b/<figure>/<part>.png + b/<figure>.json   style B: cut-out parts and the rig that holds them
  b/room.jpg, b/props/*.png                 style B: the painted room and props
  a/<figure>.png + a/sheets.json            style A: pixel sheets, the same clips sampled as frames
  a/room.png, a/props/*.png                 style A: the room and props on the 480x270 grid
  check/*.png                               contact sheets for the eye (not shipped: .gdignore)

One skeleton and one set of clips (themes/b_helpdesk/slice/anims.json) serve both styles: style B
plays the clips on bones in the engine, style A is the same poses drawn small, snapped to the
32-colour palette (palette-a.json) with a one-pixel outline.

Run: cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <abs>/art/slices/build.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
import cut  # noqa: E402

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
OUT = ROOT / "themes" / "b_helpdesk" / "slice"
ANIMS = json.loads((OUT / "anims.json").read_text())
PALETTE = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in json.loads((HERE / "palette-a.json").read_text())["colors"]]
INK = PALETTE[0]

# Part textures are stored at TEX times their size on a 960x540 screen (a 1920x1080 window shows
# them one to one).
TEX = 2.0
PART_NAMES = ["head", "torso", "arm", "forearm", "thigh", "shin"]

# A figure: per part its height on a 960x540 screen (`h`), the joint to its parent as a fraction of
# the part's picture (`pivot`), and where its children hang on it (fractions too). `far` is the
# tint of the far arm and leg (the same pictures, darker).
BASE = {
    "thigh": {"h": 27, "pivot": [0.5, 0.1], "knee": [0.5, 0.9]},
    "shin": {"h": 28, "pivot": [0.27, 0.07]},
    "torso": {"h": 37, "pivot": [0.5, 0.9], "neck": [0.56, 0.07], "shoulder_f": [0.13, 0.27], "shoulder_b": [0.88, 0.27], "hip_f": -4.5, "hip_b": 4.5},
    "head": {"h": 34, "pivot": [0.55, 0.86]},
    "arm": {"h": 20, "pivot": [0.5, 0.14], "elbow": [0.5, 0.86]},
    "forearm": {"h": 23, "pivot": [0.4, 0.07], "hand": [0.6, 0.86]},
}
FIGURES = {
    "hero": {
        "group": "hero", "parts": PART_NAMES + ["keyboard"], "far": [0.78, 0.76, 0.86],
        "torso": {"h": 37, "neck": [0.5, 0.1]},
        "head": {"h": 36, "pivot": [0.56, 0.84]},
        "arm": {"h": 19},
        "forearm": {"h": 23, "pivot": [0.36, 0.06], "hand": [0.62, 0.84]},
        "shin": {"h": 29, "pivot": [0.26, 0.07]},
        "weapon": {"h": 34, "pivot": [0.5, 0.86], "part": "keyboard"},
    },
    "klant": {
        "group": "enemy", "parts": PART_NAMES, "far": [0.7, 0.68, 0.8],
        "torso": {"h": 46, "pivot": [0.48, 0.8], "neck": [0.5, 0.1], "shoulder_f": [0.12, 0.25], "shoulder_b": [0.86, 0.25], "hip_f": -6, "hip_b": 6},
        "head": {"h": 31, "pivot": [0.52, 0.82], "eyes": [0.64, 0.42]},
        "arm": {"h": 21},
        "forearm": {"h": 25, "pivot": [0.3, 0.06]},
        "thigh": {"h": 22},
        "shin": {"h": 26, "pivot": [0.27, 0.07]},
    },
    "stagiair": {
        "group": "enemy", "parts": PART_NAMES, "far": [0.72, 0.7, 0.82],
        "torso": {"h": 38, "pivot": [0.5, 0.92], "neck": [0.52, 0.08], "shoulder_f": [0.1, 0.24], "shoulder_b": [0.9, 0.24], "hip_f": -4, "hip_b": 4},
        "head": {"h": 38, "pivot": [0.52, 0.8], "eyes": [0.6, 0.38]},
        "arm": {"h": 20, "pivot": [0.5, 0.1]},
        "forearm": {"h": 34, "pivot": [0.3, 0.05]},
        "thigh": {"h": 27},
        "shin": {"h": 31, "pivot": [0.22, 0.06]},
    },
    "pm": {
        "group": "enemy", "parts": PART_NAMES, "far": [0.72, 0.7, 0.82],
        "torso": {"h": 44, "pivot": [0.5, 0.86], "neck": [0.5, 0.09], "shoulder_f": [0.1, 0.24], "shoulder_b": [0.9, 0.24], "hip_f": -4.5, "hip_b": 4.5},
        "head": {"h": 33, "pivot": [0.56, 0.84], "eyes": [0.6, 0.4]},
        "arm": {"h": 22, "pivot": [0.5, 0.1]},
        "forearm": {"h": 32, "pivot": [0.3, 0.05]},
        "thigh": {"h": 28},
        "shin": {"h": 33, "pivot": [0.2, 0.06]},
    },
}
# Style A: a figure is drawn at half of style B's size (the 480x270 grid), in cells of this size
# with the feet at FOOT.
# (wide enough for a freed colleague lying on its back)
CELL = (112, 64)
FOOT = (64, 58)
SUPER = 4


def spec(fig: str, part: str) -> dict:
    out = dict(BASE.get(part, {}))
    out.update(FIGURES[fig].get(part, {}))
    return out


def load_parts(fig: str, tmp: Path) -> dict:
    names = FIGURES[fig]["parts"]
    got = cut.pieces(cut.matte(Image.open(HERE / "src" / f"{fig}-parts.jpg")), 1)
    if len(got) < len(names):
        raise SystemExit(f"{fig}: {len(got)} pieces for {len(names)} parts")
    if len(got) > len(names):
        keep = sorted(sorted(range(len(got)), key=lambda i: -got[i].width * got[i].height)[: len(names)])
        got = [got[i] for i in keep]
    return dict(zip(names, got))


def make_rig(fig: str, parts: dict) -> tuple[dict, dict]:
    """The rig (bones with their place on the parent, pictures with size and pivot) and the
    pictures at texture size."""
    f = FIGURES[fig]
    tex = {}
    size = {}
    for bone in ["thigh", "shin", "torso", "head", "arm", "forearm", "weapon"]:
        s = spec(fig, bone)
        if not s:
            continue
        src = parts[s.get("part", bone)]
        h = float(s["h"])
        w = h * src.width / src.height
        size[bone] = (w, h)
        tex[s.get("part", bone)] = src.resize((max(round(w * TEX), 1), max(round(h * TEX), 1)), Image.LANCZOS)

    def px(bone: str, key: str) -> tuple[float, float]:
        fr = spec(fig, bone)[key]
        return (fr[0] * size[bone][0], fr[1] * size[bone][1])

    def rel(bone: str, key: str) -> list[float]:
        a, p = px(bone, key), px(bone, "pivot")
        return [round(a[0] - p[0], 2), round(a[1] - p[1], 2)]

    thigh_len = rel("thigh", "knee")[1]
    shin_len = size["shin"][1] - px("shin", "pivot")[1]
    hip_y = -(thigh_len + shin_len) + 1.0
    t = spec(fig, "torso")
    bones = {
        "hip": {"parent": "", "at": [0, round(hip_y, 2)]},
        "torso": {"parent": "hip", "at": [0, 0], "img": "torso"},
        "head": {"parent": "torso", "at": rel("torso", "neck"), "img": "head"},
        "arm_f": {"parent": "torso", "at": rel("torso", "shoulder_f"), "img": "arm"},
        "forearm_f": {"parent": "arm_f", "at": rel("arm", "elbow"), "img": "forearm"},
        "arm_b": {"parent": "torso", "at": rel("torso", "shoulder_b"), "img": "arm", "far": True},
        "forearm_b": {"parent": "arm_b", "at": rel("arm", "elbow"), "img": "forearm", "far": True},
        "thigh_f": {"parent": "hip", "at": [t["hip_f"], 0], "img": "thigh"},
        "shin_f": {"parent": "thigh_f", "at": rel("thigh", "knee"), "img": "shin"},
        "thigh_b": {"parent": "hip", "at": [t["hip_b"], 0], "img": "thigh", "far": True},
        "shin_b": {"parent": "thigh_b", "at": rel("thigh", "knee"), "img": "shin", "far": True},
    }
    if "weapon" in f:
        bones["weapon"] = {"parent": "forearm_f", "at": rel("forearm", "hand"), "img": f["weapon"]["part"]}
    for name, b in bones.items():
        if "img" in b:
            kind = "weapon" if name == "weapon" else name.split("_")[0]
            b["size"] = [round(size[kind][0], 2), round(size[kind][1], 2)]
            p = px(kind, "pivot")
            b["pivot"] = [round(p[0], 2), round(p[1], 2)]
    eyes = spec(fig, "head").get("eyes")
    if eyes:
        # Where a possessed colleague's eyes glow, from the head's joint.
        bones["head"]["eyes"] = [round(eyes[0] * size["head"][0] - px("head", "pivot")[0], 2), round(eyes[1] * size["head"][1] - px("head", "pivot")[1], 2)]
    rig = {"group": f["group"], "far": f["far"], "tex": TEX, "height": round(-hip_y + rel("torso", "neck")[1] * -1 + px("head", "pivot")[1], 1), "bones": bones}
    return rig, tex


# ---- poses -------------------------------------------------------------------------------------

def clip_keys(fig: str, clip: str) -> dict:
    keys = dict(ANIMS["clips"][clip]["keys"])
    for who in (FIGURES[fig]["group"], fig):
        keys.update(ANIMS["overrides"].get(who, {}).get(clip, {}))
    out = {}
    for bone, ks in keys.items():
        if isinstance(ks, dict):
            src = keys[ks["phase"]]
            ks = sorted([[(k[0] + 0.5) % 1.0] + list(k[1:]) for k in src])
        out[bone] = [list(k) + [0.0] * (4 - len(k)) for k in ks]
    return out


def sample(ks: list, t: float, loop: bool) -> list[float]:
    """Catmull-Rom through the keys (the engine's cubic interpolation, near enough for a frame)."""
    n = len(ks)
    if n == 1:
        return ks[0][1:]
    if loop:
        t %= 1.0
        i = max([k for k in range(n) if ks[k][0] <= t], default=n - 1)
        idx = [(i - 1) % n, i, (i + 1) % n, (i + 2) % n]
        t0 = ks[i][0] if ks[i][0] <= t else ks[i][0] - 1.0
        t1 = ks[(i + 1) % n][0] if (i + 1) < n else ks[0][0] + 1.0
    else:
        t = min(max(t, ks[0][0]), ks[-1][0])
        i = max(k for k in range(n) if ks[k][0] <= t)
        i = min(i, n - 2)
        idx = [max(i - 1, 0), i, i + 1, min(i + 2, n - 1)]
        t0, t1 = ks[i][0], ks[i + 1][0]
    u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
    out = []
    for c in range(1, 4):
        p0, p1, p2, p3 = [ks[j][c] for j in idx]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def pose(fig: str, clip: str, t: float) -> dict:
    loop = ANIMS["clips"][clip]["loop"]
    return {bone: sample(ks, t, loop) for bone, ks in clip_keys(fig, clip).items()}


def mat(tx: float, ty: float, deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, tx], [s, c, ty], [0, 0, 1.0]])


def colorize(img: Image.Image, hexes: list[str]) -> Image.Image:
    """The picture's light and dark kept, its colours replaced by a ramp (dark to light)."""
    arr = np.asarray(img).astype(np.float32)
    lum = (arr[..., 0] * 0.3 + arr[..., 1] * 0.59 + arr[..., 2] * 0.11) / 255.0
    lo, hi = np.percentile(lum[arr[..., 3] > 128], [5, 95])
    v = np.clip((lum - lo) / max(hi - lo, 0.01), 0.0, 1.0) * (len(hexes) - 1)
    ramp = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], dtype=np.float32)
    i0 = np.floor(v).astype(int).clip(0, len(hexes) - 2)
    f = (v - i0)[..., None]
    arr[..., :3] = ramp[i0] * (1 - f) + ramp[i0 + 1] * f
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def render(rig: dict, tex: dict, p: dict, scale: float, size: tuple[int, int], foot: tuple[float, float], grow: dict | None = None) -> Image.Image:
    """The figure in pose `p`, `scale` pixels per 960x540 pixel, feet at `foot`. `grow`: a part
    drawn larger about its joint (style A's bigger head)."""
    bones = rig["bones"]
    world = {}

    def m(name: str) -> np.ndarray:
        if name in world:
            return world[name]
        b = bones[name]
        r = p.get(name, [0.0, 0.0, 0.0])
        local = mat(b["at"][0] + r[1], b["at"][1] + r[2], r[0])
        world[name] = local if not b["parent"] else m(b["parent"]) @ local
        return world[name]

    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    base = np.array([[scale, 0, foot[0]], [0, scale, foot[1]], [0, 0, 1.0]])
    for name in ANIMS["order"]:
        b = bones.get(name)
        if b is None or "img" not in b:
            continue
        img = tex[b["img"]]
        if b.get("far"):
            arr = np.asarray(img).astype(np.float32)
            arr[..., :3] *= np.array(rig["far"], dtype=np.float32)
            img = Image.fromarray(arr.astype(np.uint8), "RGBA")
        g = (grow or {}).get(name, 1.0)
        sx, sy = g * b["size"][0] / img.width, g * b["size"][1] / img.height
        full = base @ m(name) @ np.array([[sx, 0, -g * b["pivot"][0]], [0, sy, -g * b["pivot"][1]], [0, 0, 1.0]])
        inv = np.linalg.inv(full)
        layer = img.transform(size, Image.AFFINE, tuple(inv[:2].flatten()), resample=Image.BICUBIC)
        canvas = Image.alpha_composite(canvas, layer)
    return canvas


# ---- style A: the pixel grid ---------------------------------------------------------------------

def _lab(rgb: np.ndarray) -> np.ndarray:
    """Oklab, for the nearest palette colour as the eye sees it."""
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    l = 0.4122214708 * c[..., 0] + 0.5363325363 * c[..., 1] + 0.0514459929 * c[..., 2]
    m_ = 0.2119034982 * c[..., 0] + 0.6806995451 * c[..., 1] + 0.1073969566 * c[..., 2]
    s = 0.0883024619 * c[..., 0] + 0.2817188376 * c[..., 1] + 0.6299787005 * c[..., 2]
    l, m_, s = np.cbrt(l), np.cbrt(m_), np.cbrt(s)
    return np.stack([0.2104542553 * l + 0.7936177850 * m_ - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m_ + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m_ - 0.8086757660 * s], axis=-1)


_PAL_LAB = _lab(np.array(PALETTE, dtype=np.uint8))


def quantize(rgb: np.ndarray, despeckle: bool = False) -> np.ndarray:
    lab = _lab(rgb)
    idx = ((lab[..., None, :] - _PAL_LAB[None, None]) ** 2).sum(-1).argmin(-1)
    if despeckle:
        # A lone pixel of its colour (the model's grain, snapped to the palette) takes the colour
        # most of its eight neighbours have (one pass, lone pixels only: lines stay): clusters, not noise.
        for _ in range(1):
            counts = np.stack([ndimage.uniform_filter((idx == k).astype(np.float32), 3, mode="nearest") * 9.0 for k in range(len(PALETTE))], axis=-1)
            own = np.take_along_axis(counts, idx[..., None], axis=-1)[..., 0]
            idx = np.where(own <= 1.0, counts.argmax(-1), idx)
    return np.array(PALETTE, dtype=np.uint8)[idx]


def pixelize(img: Image.Image, size: tuple[int, int], outline: bool = True, despeckle: bool = False) -> Image.Image:
    """Down to the grid: area average, a hard alpha edge, the palette, a one-pixel ink outline."""
    small = np.asarray(img.resize(size, Image.BOX)).astype(np.float32)
    a = small[..., 3] / 255.0
    rgb = np.where(a[..., None] > 0.01, small[..., :3] / np.maximum(a[..., None], 0.01), 0.0)
    solid = a >= 0.5
    # A touch more contrast before the snap, so three values survive on a small figure.
    rgb = np.clip((rgb - 128.0) * 1.12 + 128.0, 0, 255)
    q = quantize(rgb.astype(np.uint8), despeckle)
    out = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    out[..., :3] = q
    out[..., 3] = np.where(solid, 255, 0)
    if outline:
        ring = ndimage.binary_dilation(solid, structure=ndimage.generate_binary_structure(2, 1)) & ~solid
        out[ring] = (*INK, 255)
    return Image.fromarray(out, "RGBA")


# Style A's own drawing choices on the shared figure: a head a little larger (a face needs its
# pixels) and the keyboard in a lighter slate, so it stands off the dark trousers and the cream shirt.
A_GROW = {"head": 1.18}
A_RAMP = {"keyboard": ["#2B3140", "#56607A", "#9AA3B5"]}


def sheet_a(fig: str, rig: dict, tex: dict) -> tuple[Image.Image, dict]:
    tex = {k: (colorize(v, A_RAMP[k]) if k in A_RAMP else v) for k, v in tex.items()}
    clips = list(ANIMS["clips"])
    cols = max(int(ANIMS["clips"][c]["frames"]) for c in clips)
    sheet = Image.new("RGBA", (CELL[0] * cols, CELL[1] * len(clips)), (0, 0, 0, 0))
    meta = {}
    for row, clip in enumerate(clips):
        n = int(ANIMS["clips"][clip]["frames"])
        loop = ANIMS["clips"][clip]["loop"]
        meta[clip] = {"row": row, "frames": n, "len": ANIMS["clips"][clip]["len"], "loop": loop}
        for k in range(n):
            t = k / n if loop else k / (n - 1)
            big = render(rig, tex, pose(fig, clip, t), 0.5 * SUPER, (CELL[0] * SUPER, CELL[1] * SUPER), (FOOT[0] * SUPER, FOOT[1] * SUPER), A_GROW)
            sheet.alpha_composite(pixelize(big, CELL), (k * CELL[0], row * CELL[1]))
    return sheet, meta


# ---- rooms and props -----------------------------------------------------------------------------

PROPS = ["desk_long", "desk", "cooler", "plant", "cabinet", "chair", "trolley", "lamp"]
# A prop's width on a 960x540 screen (its picture keeps its own proportions).
PROP_W = {"desk_long": 124, "desk": 72, "cooler": 30, "plant": 40, "cabinet": 36, "chair": 34, "trolley": 48, "lamp": 110}


def build_props(style: str) -> dict:
    src = HERE / "src" / f"props-{style}.jpg"
    got = cut.pieces(cut.matte(Image.open(src)), 2)
    if len(got) != len(PROPS):
        raise SystemExit(f"props-{style}: {len(got)} pieces for {len(PROPS)} props")
    out_dir = OUT / style / "props"
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {}
    for name, img in zip(PROPS, got):
        w = PROP_W[name]
        h = w * img.height / img.width
        if style == "b":
            img = img.resize((round(w * TEX), round(h * TEX)), Image.LANCZOS)
        else:
            img = pixelize(img, (round(w / 2), round(h / 2)), despeckle=True)
        img.save(out_dir / f"{name}.png")
        meta[name] = [w, round(h, 1)]
    return meta


FX = ["heart", "heart_empty", "ticket", "orb", "diamond", "plane", "star", "key"]
# Width on a 960x540 screen.
FX_W = {"heart": 26, "heart_empty": 26, "ticket": 28, "orb": 22, "diamond": 24, "plane": 30, "star": 26, "key": 18}


def build_fx() -> None:
    """Style B's hearts and shots (style A uses the theme's own pixel sprites for these)."""
    got = cut.pieces(cut.matte(Image.open(HERE / "src" / "fx-b.jpg"), "green"), 2, join=3)
    if len(got) != len(FX):
        raise SystemExit(f"fx-b: {len(got)} pieces for {len(FX)}")
    out_dir = OUT / "b" / "fx"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, img in zip(FX, got):
        w = FX_W[name]
        img.resize((round(w * TEX * 1.5), round(w * TEX * 1.5 * img.height / img.width)), Image.LANCZOS).save(out_dir / f"{name}.png")


def build_key_a() -> None:
    """Style A's shot, drawn by hand on the grid: a keycap, 7x7, ink outline, lit from the top left."""
    rows = ["..###..", ".#LLL#.", "#LLLMM#", "#LLMMM#", "#LMMDD#", ".#DDD#.", "..###.."]
    col = {"#": INK, "L": PALETTE[7], "M": PALETTE[13], "D": PALETTE[11]}
    img = Image.new("RGBA", (7, 7), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in col:
                img.putpixel((x, y), (*col[ch], 255))
    (OUT / "a" / "fx").mkdir(parents=True, exist_ok=True)
    img.save(OUT / "a" / "fx" / "key.png")


def build_rooms() -> None:
    b = Image.open(HERE / "src" / "room-b.jpg").convert("RGB")
    b.save(OUT / "b" / "room.jpg", quality=92)
    a = Image.open(HERE / "src" / "room-a.jpg").convert("RGB").resize((480, 270), Image.BOX)
    Image.fromarray(quantize(np.asarray(a), despeckle=True), "RGB").save(OUT / "a" / "room.png")


def contact(fig: str, rig: dict, tex: dict, sheet: Image.Image) -> None:
    """One picture per figure for the eye: every clip as B poses, and the A sheet at 3x."""
    clips = list(ANIMS["clips"])
    cw, ch = 150, 150
    img = Image.new("RGBA", (cw * 8, ch * len(clips) + sheet.height * 3 + 10), (38, 46, 60, 255))
    for row, clip in enumerate(clips):
        loop = ANIMS["clips"][clip]["loop"]
        for k in range(8):
            t = k / 8 if loop else k / 7
            img.alpha_composite(render(rig, tex, pose(fig, clip, t), 1.25, (cw, ch), (cw / 2, ch - 12)), (k * cw, row * ch))
    big = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST)
    img.alpha_composite(big, (0, ch * len(clips) + 10))
    (OUT / "check").mkdir(exist_ok=True)
    img.save(OUT / "check" / f"{fig}.png")


def main() -> None:
    only = sys.argv[1:]
    (OUT / "a").mkdir(parents=True, exist_ok=True)
    (OUT / "b").mkdir(parents=True, exist_ok=True)
    (OUT / "check").mkdir(exist_ok=True)
    (OUT / "check" / ".gdignore").write_text("")
    sheets = {}
    for fig in FIGURES:
        if only and fig not in only:
            continue
        parts = load_parts(fig, OUT)
        rig, tex = make_rig(fig, parts)
        d = OUT / "b" / fig
        d.mkdir(parents=True, exist_ok=True)
        for name, img in tex.items():
            img.save(d / f"{name}.png")
        (OUT / "b" / f"{fig}.json").write_text(json.dumps(rig, indent=1) + "\n")
        sheet, meta = sheet_a(fig, rig, tex)
        sheet.save(OUT / "a" / f"{fig}.png")
        sheets[fig] = meta
        contact(fig, rig, tex, sheet)
        print(fig, "height", rig["height"])
    if not only:
        (OUT / "a" / "sheets.json").write_text(json.dumps({"cell": list(CELL), "foot": list(FOOT), "figures": sheets}, indent=1) + "\n")
        props = {s: build_props(s) for s in ("a", "b")}
        (OUT / "props.json").write_text(json.dumps(props, indent=1) + "\n")
        build_rooms()
        build_fx()
        build_key_a()


if __name__ == "__main__":
    main()
