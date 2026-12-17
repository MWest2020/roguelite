"""v0.15 Mike's slim headset (Mark disliked the big over-ear headphones): a hand clean-up on the
pixel grid of the v0.13 speler.png (read from git, so a re-run gives the same file). The thick
black cup and band round the left of his head become hair with an ink outline; a thin grey band
runs over the hair and down to ONE small ear pad; a thin boom runs to his mouth with an orange
foam tip (orange: the player's colour). Reference: art/model-sheets/raw/ms15-mike-slim.jpg (agy).
wear/headset.png (the Wired Headset's worn look, which Mike always carries) is redrawn to match:
no white cushions any more, a light line on the band, a lit pad and the boom's tip."""
import io
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
CHAR = REPO / "themes/b_helpdesk/characters/speler.png"
WEAR = REPO / "themes/b_helpdesk/wear/headset.png"
V13 = "37d3137"
INK = (20, 18, 28)
BAND = (58, 70, 80)
BAND_HI = (112, 128, 138)
PAD = (44, 52, 60)
PAD_HI = (150, 164, 172)
HAIR = (255, 159, 28)
HAIR_DK = (167, 61, 28)
TIP = (255, 159, 28)
SKIN = (237, 169, 123)


def git_png(rev: str, rel: str) -> np.ndarray:
    data = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{rel}"], check=True, capture_output=True).stdout
    return np.asarray(Image.open(io.BytesIO(data)).convert("RGBA")).copy()


def dark(p) -> bool:
    return p[3] > 0 and int(p[0]) + int(p[1]) + int(p[2]) < 200


def content(p) -> bool:
    return p[3] > 0 and not dark(p)


def put(f, x, y, c):
    if 0 <= y < f.shape[0] and 0 <= x < f.shape[1]:
        f[y, x] = (*c, 255)


def edit(f: np.ndarray, wear: np.ndarray, dy: int) -> None:
    """One frame (frame 0's head rows, shifted by dy)."""
    # The left side, rows 5-27: everything left of the head's own edge goes; the edge gets ink.
    for r in range(5, 28):
        y = r + dy
        edge = next((x for x in range(9, 24) if content(f[y, x])), None)
        if edge is None:
            continue
        # The dark rows of the face edge at 12-13 stay (his cheek line), only the cup goes.
        if r in range(16, 24):
            edge = 12
        for x in range(0, edge - 1):
            f[y, x] = 0
        put(f, edge - 1, y, INK)
    # The right side, rows 7-27: the far cup goes. Beside the right eye (rows 17-22) a column of
    # skin comes back, then the ink.
    for r in range(7, 28):
        y = r + dy
        last = next((x for x in range(31, 13, -1) if content(f[y, x])), None)
        if last is None:
            continue
        if r in range(17, 23):
            put(f, 28, y, SKIN)
            last = 28
        for x in range(last + 2, f.shape[1]):
            if x < 34:
                f[y, x] = 0
        put(f, last + 1, y, INK)
    # The thick band on top (rows 2-4) goes to one row of outline over a grey band.
    for x in range(0, f.shape[1]):
        col = [r for r in range(0, 12) if content(f[r + dy, x])]
        if not col:
            continue
        t = col[0]
        for r in range(0, t - 1):
            f[r + dy, x] = 0
        put(f, x, t - 1 + dy, INK)
    # Re-close the outline where the top met the sides.
    a = f[..., 3] > 0
    for y in range(f.shape[0]):
        for x in range(f.shape[1]):
            if not a[y, x] and any(0 <= y + v < f.shape[0] and 0 <= x + u < f.shape[1] and a[y + v, x + u] and content(f[y + v, x + u])
                                   for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))) and y - dy < 28:
                put(f, x, y, INK)
    # The thin band: across the top of the hair, then down the left side to the pad.
    band = []
    for x in range(13, 24):
        t = next(r for r in range(0, 14) if content(f[r + dy, x]))
        band.append((x, t))
    for x, t in band:
        put(f, x, t + dy, BAND)
    x0, t0 = band[0]
    for r in range(t0, 16):
        put(f, 12, r + dy, BAND)
    # Stray bits of the old cup at the top left.
    for r in range(5, 12):
        for x in range(0, 11):
            f[r + dy, x] = 0
        if f[r + dy, 11, 3] > 0:
            put(f, 11, r + dy, INK)
    # One small pad on the ear: 4 wide, 5 high, over the head's left edge.
    for r in range(15, 21):
        for x in range(9, 14):
            edge = r in (15, 20) or x in (9, 13)
            put(f, x, r + dy, INK if edge else PAD)
    put(f, 10, 16 + dy, PAD_HI)
    put(f, 11, 16 + dy, PAD_HI)
    # The boom: from the pad down along the cheek to the mouth, an orange tip.
    for x, r in ((13, 21), (14, 22), (15, 23), (16, 23), (17, 23)):
        put(f, x, r + dy, INK)
    put(f, 18, 23 + dy, TIP)
    # The worn look on top: a light line on the band, the lit pad, the tip.
    for x, t in band[2:-2]:
        put(wear, x, t + dy, BAND_HI)
    for r in (17, 18):
        put(wear, 10, r + dy, PAD_HI)
    put(wear, 18, 23 + dy, TIP)


def main() -> None:
    a = git_png(V13, "themes/b_helpdesk/characters/speler.png")
    fw = a.shape[1] // 4
    wear = np.zeros_like(a)
    for k in range(4):
        dy = -1 if k == 2 else 0
        f = a[:, k * fw:(k + 1) * fw].copy()
        wf = np.zeros_like(f)
        edit(f, wf, dy)
        a[:, k * fw:(k + 1) * fw] = f
        wear[:, k * fw:(k + 1) * fw] = wf
    Image.fromarray(a.astype(np.uint8), "RGBA").save(CHAR, optimize=True)
    Image.fromarray(wear.astype(np.uint8), "RGBA").save(WEAR, optimize=True)
    print("wrote", CHAR.name, WEAR.name)


if __name__ == "__main__":
    main()
