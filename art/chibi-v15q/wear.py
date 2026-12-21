#!/usr/bin/env python3
"""v0.15q wearables on the chibi figures: the pieces an item puts on the character (theme.json `wear`),
redrawn for the big head and the small body in the same rules as the figures (flat areas, light from
the top left, a 1 px ink outline). Each strip is 4 frames of 40x61, bottom-centred on the feet like
the walk strip; head and torso pieces follow the step's bob, a carried piece the right arm.

The mutations (m-*.png, art/mutations-v15) keep their drawing: they live in zones round the figure,
so they move with the zone (the halo and the third eye with the head top, the gills a little down
and outward with the wider head; the tentacle is drawn again from the chibi's back by
art/mutations-v15/build.py); the wings and the floor parts stay.

    uv run --quiet --with numpy --with pillow python art/chibi-v15q/wear.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402
import figures as F  # noqa: E402
import senior as SN  # noqa: E402

WEAR = B.REPO / "themes" / "b_helpdesk" / "wear"
FW, FH = B.FW, B.FH
DYS, SWING = SN.DYS, SN.SWING
HT = SN.HEAD_TOP

RED = ((150, 34, 44), (212, 58, 64), (250, 128, 120))
BROWN = ((84, 52, 30), (128, 84, 50), (172, 124, 80))
GOLD = ((170, 124, 24), (236, 190, 60), (255, 232, 140))
LENS = ((14, 16, 28), (34, 38, 58), (84, 94, 124))
BLUE = ((30, 70, 150), (56, 124, 226), (150, 196, 255))
CYAN = ((27, 120, 166), (54, 195, 242), (180, 238, 255))
GREY = ((104, 110, 130), (158, 165, 184), (214, 219, 230))
PAPER = F.RAMPS["p"]


def piece(rows: list[str], override: dict) -> np.ndarray:
    B.OVERRIDE.clear()
    B.OVERRIDE.update(override)
    try:
        return B.render(rows)
    finally:
        B.OVERRIDE.clear()


def strip(parts, anchor: str) -> Image.Image:
    """parts: [(rendered array, x, y)] on frame 0; anchor: head/body (the bob), hand (the bob and the
    right arm's swing), feet (still)."""
    frames = []
    for k in range(4):
        f = np.zeros((FH, FW, 4), np.uint8)
        dy = {"head": DYS[k], "body": DYS[k], "hand": DYS[k] + max(-SWING[k], 0), "hand_l": DYS[k] + max(SWING[k], 0), "feet": 0}[anchor]
        for arr, x, y in parts:
            B.paste(f, arr, x, y + dy)
        frames.append(f)
    return Image.fromarray(np.concatenate(frames, 1), "RGBA")


def rows(art: str) -> list[str]:
    return B.parse(art)


def headset():
    # The slim headset of Mike's head map: its band, cup and mic (letters g, G, w) on its own.
    m = [("".join(c if c in "gGw" else "." for c in r)) for r in rows(F.MIKE)]
    return strip([(piece(m, {}), 7, HT)], "head")


def hat():
    art = """
........bbbbbbbbbb........
.......bbbbbBBbbbbbb......
.......bbbbbbbbbbbbb......
.......rrrrrrrrrrrrr......
...bbbbbbbbbbbbbbbbbbbbb..
.bbbbbbbbbbbbbbbbbbbbbbbbb
"""
    return strip([(piece(rows(art), {"b": BROWN, "r": RED}), 7, HT - 4)], "head")


def partyhat():
    art = """
....w....
...yyy...
...aaa...
..yyyyy..
..aaaaa..
.yyyyyyy.
.aaaaaaa.
yyyyyyyyy
"""
    return strip([(piece(rows(art), {"y": GOLD, "a": CYAN}), 17, HT - 7)], "head")


def shades():
    art = """
ggggggggggggggg
gwggggg.gwggggg
gggggg...gggggg
.gggg.....gggg.
"""
    return strip([(piece(rows(art), {"g": LENS}), 13, HT + F.EYE_ROW - 1)], "head")


def tie():
    art = """
.rr.
rrrr
.rr.
.rr.
.rr.
rrrr
rrrr
.rr.
"""
    return strip([(piece(rows(art), {"r": RED}), 18, 42)], "body")


def badge():
    # The onboarding card on its lanyard: the same as the figures' own (every character wears one).
    m = [("".join(c if c in "op" else "." for c in r)) for r in rows(F.MIKE_BODY)]
    return strip([(piece(m, {}), 12, 41)], "body")


def medal():
    art = """
.rr.
.rr.
yyyy
yyyy
.yy.
"""
    return strip([(piece(rows(art), {"r": BLUE, "y": GOLD}), 14, 43)], "body")


def stain():
    art = """
.nn.
nnnn
nnn.
.n..
"""
    return strip([(piece(rows(art), {"n": BROWN}), 23, 45)], "body")


def cable():
    art = """
bb..........
.bb.........
..bbb.......
....bbb.....
......bbb...
........bbww
..........ww
"""
    return strip([(piece(rows(art), {"b": BLUE}), 14, 42)], "body")


def cape():
    left = """
.rr
rrr
rrr
rrr
rrr
rrr
rrr
rrr
rrr
rrr
rr.
r..
"""
    right = "\n".join(r[::-1] for r in rows(left))
    return strip([(piece(rows(left), {"r": RED}), 5, 42), (piece(rows(right), {"r": RED}), 32, 42)], "body")


def keyboard():
    art = """
gggggg
gkgkgg
ggkgkg
gkgkgg
ggkgkg
gkgkgg
ggkgkg
gkgkgg
ggkgkg
gkgkgg
ggkgkg
gkgkgg
gggggg
"""
    # Over the left shoulder, held by the left hand (the right hand holds Jonathan's cup).
    return strip([(piece(rows(art), {"g": GREY}), 4, 33)], "hand_l")


def pointer():
    art = """
.....rr
.....rr
....g..
....g..
...g...
...g...
..g....
..g....
.g.....
.g.....
g......
g......
"""
    return strip([(piece(rows(art), {"g": GREY, "r": RED}), 30, 35)], "hand")


def board():
    art = """
.cccccccccccccccccccccc.
cwcccccccccccccccccccccc
.CCCCCCCCCCCCCCCCCCCCCC.
"""
    return strip([(piece(rows(art), {"c": CYAN}), 8, 57)], "feet")


def skates():
    frames = []
    for k in range(4):
        f = np.zeros((FH, FW, 4), np.uint8)
        legs = F.LEGS[k]
        for x0, side in ((13, 0), (21, 1)):
            # The shoe's rows in this frame (a lifted foot is a row higher).
            col = x0 + (2 if side == 0 else 2) - 13
            ys = [y for y in range(len(legs)) if legs[y][col] == "X"]
            top = 57 - len(legs) + ys[0]
            boot = piece(["uuuuu", "uuuuu"], {"u": F.RAMPS["u"]})
            wheels = piece(["k.k.k"], {})
            B.paste(f, boot, x0 + (0 if side == 0 else 1), top)
            B.paste(f, wheels, x0 + (0 if side == 0 else 1), top + 2)
        frames.append(f)
    return Image.fromarray(np.concatenate(frames, 1), "RGBA")


PIECES = {"headset": headset, "hat": hat, "partyhat": partyhat, "shades": shades, "tie": tie, "badge": badge,
          "medal": medal, "stain": stain, "cable": cable, "cape": cape, "keyboard": keyboard, "pointer": pointer,
          "board": board, "skates": skates}

# The mutations: (dx, dy) of the whole strip, or for the gills (dy, outward per side).
# The tentacle is drawn again by art/mutations-v15/build.py from its new root (TENTACLE_ROOT, the
# chibi's upper back) and curve, the same numbers as theme.json `tentacle`.
# The wings stay where they were: behind the big head they come out beside it (lower, they would
# cross the crystals and the eyes on the floor; tests/unit/test_v15f.gd keeps the zones apart). The
# gills (external, frilly) stand out of the upper sides of the head.
MUTATIONS = {"m-halo": (0, 14), "m-eye3": (0, 14)}
SPLIT = {"m-gills": (4, 3)}
MUT_FRAMES = 4


def shift(a: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def mutations(src: Path) -> None:
    """Moves the zone mutations from the old figure's head and shoulders to the chibi's. `src` holds
    the v0.15o strips (the script is not run twice on its own output)."""
    for name in sorted(MUTATIONS) + sorted(SPLIT):
        for look in ("", "-blink", "-wide"):
            p = src / f"{name}{look}.png"
            if not p.exists():
                continue
            a = np.asarray(Image.open(p).convert("RGBA"))
            fw = a.shape[1] // MUT_FRAMES
            frames = []
            for k in range(MUT_FRAMES):
                f = a[:, k * fw:(k + 1) * fw]
                if name in SPLIT:
                    dy, out = SPLIT[name]
                    left, right = f.copy(), f.copy()
                    left[:, fw // 2:] = 0
                    right[:, :fw // 2] = 0
                    g = shift(left, -out, dy)
                    r = shift(right, out, dy)
                    m = r[..., 3] > 0
                    g[m] = r[m]
                    frames.append(g)
                else:
                    dx, dy = MUTATIONS[name]
                    frames.append(shift(f, dx, dy))
            Image.fromarray(np.concatenate(frames, 1), "RGBA").save(WEAR / f"{name}{look}.png", optimize=True)
            print("moved", f"{name}{look}")


def git_old(dst: Path) -> Path:
    """The v0.15o mutation strips (commit d3e4e8c) into dst."""
    import subprocess
    dst.mkdir(parents=True, exist_ok=True)
    for name in list(MUTATIONS) + list(SPLIT):
        for look in ("", "-blink", "-wide"):
            rel = f"themes/b_helpdesk/wear/{name}{look}.png"
            r = subprocess.run(["git", "-C", str(B.REPO), "show", f"d3e4e8c:{rel}"], capture_output=True)
            if r.returncode == 0:
                (dst / f"{name}{look}.png").write_bytes(r.stdout)
    return dst


def sheet() -> None:
    """Every worn piece and mutation on a figure (frame 0, 3x): docs/images/v0.15q/wear.png."""
    import json
    theme = json.loads((B.REPO / "themes/b_helpdesk/theme.json").read_text())
    behind = set(theme.get("wear_behind", []))
    below = theme.get("wear_below", {})
    keys = [k for k in theme["wear"] if not k.startswith("_") and not k.startswith("senior")]
    strips = ["speler", "speler-snel", "speler-zwaar", "speler-vera"]
    cells = []
    for i, key in enumerate(keys):
        base = Image.open(B.CHAR / f"{strips[i % 4]}.png").convert("RGBA").crop((0, 0, FW, FH))
        w = Image.open(B.REPO / "themes/b_helpdesk" / theme["wear"][key]).convert("RGBA")
        fw = w.width // 4
        f = w.crop((0, 0, fw, w.height))
        c = Image.new("RGBA", (84, 100), (52, 56, 72, 255))
        wx, wy = (84 - fw) // 2, 100 - 10 - w.height + int(below.get(key, 0))
        bx, by = (84 - FW) // 2, 100 - 10 - FH
        if key in behind:
            c.alpha_composite(f, (wx, wy))
            c.alpha_composite(base, (bx, by))
        else:
            c.alpha_composite(base, (bx, by))
            c.alpha_composite(f, (wx, wy))
        cells.append(c)
    Sc, cols = 3, 12
    out = Image.new("RGBA", (84 * cols * Sc, 100 * ((len(cells) + cols - 1) // cols) * Sc))
    for i, c in enumerate(cells):
        out.paste(c.resize((84 * Sc, 100 * Sc), Image.NEAREST), ((i % cols) * 84 * Sc, (i // cols) * 100 * Sc))
    out.save(B.DOCS / "wear.png", optimize=True)
    print("wrote", B.DOCS / "wear.png")


if __name__ == "__main__":
    for name, fn in PIECES.items():
        fn().save(WEAR / f"{name}.png", optimize=True)
        print("wrote", name)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        mutations(git_old(Path(d)))
    sheet()
