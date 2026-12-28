"""Check sheets for the players' eight-frame walk (art/v017/players.py, 28 Dec 2026).

Per character, into the folder given:
  walk8-<name>.png   the six-frame walk as it was (git BEFORE) above the eight new frames, at 4x on
                     the game's dark floor, with a floor line and a mark under the planted foot's
                     toe (it must step back by the same amount every frame)
  walk8-<name>.gif   the old walk next to the new one at the game's own rate, at 4x: the frame is
                     chosen as game/main.gd does it (one frame per `stride` screen pixels covered
                     at the character's speed), over floor marks that scroll at that speed, so a
                     foot that slides is seen against them
No image model: it only lays out what players.py drew. Run as
  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/walk_check.py <out dir>
"""
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CHARS = REPO / "themes" / "b_helpdesk" / "characters"
BEFORE = "a9a1f43"                       # the six-frame walk (anim pass round 5)
FW, FH, FEET = 40, 61, 57
FLOOR = (27, 31, 46)
MARK = (58, 66, 92)
S = 4
# name, strip, the old stride (px a frame, of 6), speed on screen in px/s (170 world px/s x 0.5,
# the level's 0.95 and the character's own moveSpeed)
WHO = [("mike", "speler", 4, 80.75), ("jonathan", "speler-snel", 5, 98.5), ("hank", "speler-zwaar", 3, 71.1),
       ("vera", "speler-vera", 3, 80.75)]
TICK = 0.02                              # a GIF frame: 20 ms


def before(strip):
    raw = subprocess.run(["git", "-C", str(REPO), "show", f"{BEFORE}:themes/b_helpdesk/characters/{strip}.png"],
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def frames(im, n):
    return [im.crop((k * FW, 0, (k + 1) * FW, FH)) for k in range(n)]


def sheet(name, old, new, toes):
    W = 8 * FW + 8
    im = Image.new("RGBA", (W, 2 * FH + 14), (*FLOOR, 255))
    for row, fr in enumerate((old, new)):
        y = 4 + row * (FH + 6)
        for x in range(W):
            im.putpixel((x, y + FEET + 1), MARK)
        for k, f in enumerate(fr):
            im.alpha_composite(f, (4 + k * FW, y))
            if row == 1:
                tx = 4 + k * FW + toes[k]
                for dy in (2, 3):
                    im.putpixel((tx, y + FEET + dy), (255, 232, 84, 255))
    return im.resize((im.width * S, im.height * S), Image.NEAREST).convert("RGB")


def gif(name, old, new, d_old, d_new, speed):
    step = speed * TICK
    cyc = np.lcm(6 * d_old, 8 * d_new)
    n = min(range(40, 200), key=lambda q: abs((q * step / cyc) - round(q * step / cyc)) + q * 1e-5)
    out = []
    for t in range(n):
        dist = t * step
        im = Image.new("RGBA", (2 * FW + 12, FH + 8), (*FLOOR, 255))
        for x in range(im.width):
            if int(x + dist) % 8 == 0:
                for dy in (3, 4):
                    im.putpixel((x, 4 + FEET + dy - 1), MARK)
        im.alpha_composite(old[int(dist / d_old) % 6], (4, 4))
        im.alpha_composite(new[int(dist / d_new) % 8], (FW + 8, 4))
        out.append(im.resize((im.width * S, im.height * S), Image.NEAREST).convert("P", palette=Image.ADAPTIVE, colors=64))
    return out


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    anchors = json.loads((HERE / "players-anchors.json").read_text())["characters"]
    theme = json.loads((REPO / "themes" / "b_helpdesk" / "theme.json").read_text())
    for name, strip, d_old, speed in WHO:
        a = next(v for v in anchors.values() if v["name"] == name)
        cid = next(k for k, v in anchors.items() if v["name"] == name)
        d_new = next(c["stride"] for c in theme["characters"]["list"] if c["id"] == cid)
        old = frames(before(strip), 6)
        new = frames(Image.open(CHARS / f"{strip}.png").convert("RGBA"), 8)
        toes = [f["feet"]["near" if k < 4 else "far"]["box"][2] for k, f in enumerate(a["walk"])]
        sheet(name, old, new, toes).save(out / f"walk8-{name}.png")
        g = gif(name, old, new, d_old, d_new, speed)
        g[0].save(out / f"walk8-{name}.gif", save_all=True, append_images=g[1:], duration=int(TICK * 1000), loop=0, optimize=True)
        print(name, "stride", d_old, "->", d_new, "gif frames", len(g))


if __name__ == "__main__":
    main()
