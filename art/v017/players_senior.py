"""v0.17 the Super Senior forms on the style-A players (art/v017/players.py).

The same five tiers per character as v0.15 (art/chibi-v15q/senior.py; the drawing helpers, colour
ramps and small stamps of art/characters-v15/senior.py are reused by import): Mike "Escalated" (the
headset glows, signal arcs, a ticket halo, the loose cord), Jonathan "Overclocked" (afterimages,
steam, speed streaks, laptops), Hank "Greybeard" (the beard greys and grows, green lenses, the
keyboard as a staff, keycaps orbiting), Vera "Full Duplex" (the safety glasses come down and glow,
patch cables from the belt, link lights); each tier a step further.

The figure under the effects is rendered by players.py with the form's colours put into the
head's palette (and, for Vera, the head map with the glasses down), and every effect hangs on
that frame's own anchors (head box, eyes, hands, shirt, feet), so nothing is placed by guesswork.
The canvas is 18 px wider each side and 16 px taller than the 40 x 61 walk cell (76 x 77), the
feet where the walk strip has them (the game stands every strip bottom-centred on the feet).

Writes themes/b_helpdesk/characters/senior/<character id>-<tier>.png (the walk's frames: 8 since 28 Dec 2026, players.py WALK_N; 6 since anim pass round 5) and the
sheet docs/images/v0.17/players-senior.png. Deterministic: no random numbers. Run as
  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/players_senior.py
"""
import copy
import importlib.util
import io
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import players as P  # noqa: E402

REPO = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("senior15", REPO / "art/characters-v15/senior.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
Layer, over = S.Layer, S.over
INK = P.INK
OUT = P.CHARS / "senior"
SHEET = REPO / "docs" / "images" / "v0.17" / "players-senior.png"
PX, PY = S.PAD_X, S.PAD_Y
FW, FH = P.FW, P.FH
W, H = FW + 2 * PX, FH + PY
BY_NAME = {c.name: c for c in P.ALL}


def walk(name, pal=None, head_map=None):
    """The walk frames (players.py WALK_N: eight) of a character (cells without the floor shadow) and their anchors,
    with palette letters of the head replaced and, if given, another head map."""
    c = BY_NAME[name]
    keep = copy.deepcopy(P.HEADS[name])
    try:
        P.HEADS[name]["pal"].update(pal or {})
        if head_map:
            P.HEADS[name]["map"] = head_map
        poses, _ = P.frames_of(c)
        return [P.render(c, _tag=f"senior{k}", **p) for k, p in enumerate(poses)]
    finally:
        P.HEADS[name] = keep


def compose(cell, back, front, rim=None):
    """Floor shadow, the effects behind, the figure (with the tier's rim of light), the effects in front."""
    canvas = np.zeros((H, W, 4), np.uint8)
    for y, half in ((P.FEET, 12), (P.FEET + 1, 11), (P.FEET + 2, 8)):
        canvas[PY + y, PX + FW // 2 - half:PX + FW // 2 + half] = P.SHADOW
    over(canvas, back)
    b = np.zeros((H, W, 4), np.uint8)
    b[PY:PY + FH, PX:PX + FW] = cell
    if rim:
        b = S.rim(b, rim[0], rim[1])
    over(canvas, b)
    over(canvas, front)
    return canvas


def rim_of(cid, tier):
    return (S.RIM[cid], 150 if tier == 4 else 230) if tier >= 4 else None


def mike(tier):
    ramp = S.ORANGE if tier <= 2 else (S.GOLD if tier <= 4 else S.WHITE_GOLD)
    cup = [(236, 160, 48), (255, 222, 120), (255, 248, 214)] if tier <= 3 else [(250, 196, 90), (255, 240, 180), (255, 255, 248)]
    pal = dict(g=cup[0], G=cup[0], j=cup[1], J=cup[2])
    if tier >= 5:                                       # the eyes glow white-gold
        pal.update(k=S.WHITE_GOLD[1], w=S.WHITE_GOLD[0])
    out = []
    for k, (cell, A) in enumerate(walk("mike", pal)):
        hx0, hy0, hx1, hy1 = A["head"]
        back, front = Layer(W, H), Layer(W, H)
        ex, ey = PX + hx0 + 6, PY + hy0 + 12             # the ear cup
        for ddx in range(-4, 5):                         # its glow, showing outside the silhouette
            for ddy in range(-5, 6):
                if abs(ddx) + abs(ddy) <= 5 + (tier >= 4):
                    back.put(ex + ddx - 2, ey + ddy, ramp[0], 150 if tier < 4 else 210)
        arcs = [1, 2, 2, 3, 4][tier - 1]                 # signal arcs out of both sides of the head
        al = Layer(W, H)
        acx, acy = PX + (hx0 + hx1) / 2, PY + hy0 + 10
        for i in range(arcs):
            r = 16 + 4 * i + k % 2
            span = 30 + 3 * i
            for side in (-1, 1):
                pts = [(acx + side * r * math.cos(math.radians(t)), acy + r * math.sin(math.radians(t)) * 0.9)
                       for t in np.linspace(-span, span, 18)]
                al.path(pts, ramp[1] if i < arcs - 1 or tier < 5 else ramp[0])
        al.outline()
        over(back.a, al.a)
        tl = Layer(W, H)                                 # the loose cord: a lightning tail behind him
        x0, y0 = PX + hx0 + 4, PY + hy0 + 16
        pts = [(x0, y0)] + [(x0 - 2 * i + (2 if (i + k) % 2 else -2), y0 + 3 * i) for i in range(1, 5 + min(tier, 4))]
        tl.path(pts, ramp[1])
        for p in pts[1::2]:
            tl.put(p[0], p[1], ramp[0])
        tl.outline()
        over(back.a, tl.a)
        n = [3, 4, 5, 6, 8][tier - 1]                    # the ticket halo, a step round per frame
        rx, ry = 16 + min(tier, 4), 7 + min(tier, 3)
        span = [100, 120, 140, 160, 200][tier - 1]
        cx, hy = PX + (hx0 + hx1) / 2 + 0.5, PY + hy0 + 5
        for i in range(n):
            ang = math.radians(270 - span / 2 + span * (i + 0.5) / n + k * (span / n / 4))
            tk = Layer(W, H)
            tk.stamp(S.TICKET, cx + rx * math.cos(ang) - 2, hy + ry * math.sin(ang) - 2, {"k": INK, "p": S.PAPER[0], "P": ramp[1]})
            over(back.a if math.sin(ang) > 0.35 else front.a, tk.a)
        if tier >= 3:
            ty = PY + A["torso"][1] + 3
            for i in range(tier):
                ang = i * 2.1 + k * 0.9
                front.put(cx + math.cos(ang) * (17 + i % 3 * 3), ty + math.sin(ang) * 12, ramp[0])
        out.append(compose(cell, back.a, front.a, rim_of("eerstelijns", tier)))
    return out


def jonathan(tier):
    out = []
    for k, (cell, A) in enumerate(walk("jonathan")):
        back, front = Layer(W, H), Layer(W, H)
        n = [1, 2, 3, 3, 3][tier - 1]                    # the afterimages trail behind him
        alphas = [170, 120, 80] if tier >= 4 else ([190] if tier == 1 else [165, 115, 75])
        lum = cell[..., :3].astype(int).sum(2)
        g = np.zeros_like(cell)
        g[..., :3] = np.where((lum > 420)[..., None], S.CYAN[0], np.where((lum > 200)[..., None], S.CYAN[1], S.CYAN[2]))
        for i in range(n, 0, -1):
            ghost = np.zeros((H, W, 4), np.uint8)
            g[..., 3] = np.where(cell[..., 3] > 0, alphas[i - 1], 0)
            ox = PX - 6 * i - (1 if k % 2 else 0)
            ghost[PY:PY + FH, max(ox, 0):ox + FW] = g[:, max(-ox, 0):]
            over(back.a, ghost)
        cx, top = PX + A["hand_l"][0] + 1, PY + A["hand_l"][1] - 7      # above the cup's lid
        if tier < 5:
            for i in range([4, 6, 7, 8, 9][tier - 1]):
                front.put(cx + round(math.sin((i + k) * 1.1) * 1.2), top - i, S.CYAN[0] if i % 3 else (255, 255, 255), 230 - i * 12)
        else:                                            # a cold flame on the cup
            fl = Layer(W, H)
            flame = ["...w...", "..wcw..", ".wcwcw.", ".wcwww.", "wcwwwcw", ".wwwww."] if k % 2 == 0 else \
                    ["..w....", "..wcw..", ".wcwcw.", ".wwwcw.", "wcwwwcw", ".wwwww."]
            fl.stamp("\n".join(flame), cx - 3, top - 5, {"w": (255, 255, 255), "c": S.CYAN[1]})
            fl.outline(S.CYAN[2], 200)
            over(front.a, fl.a)
        for i in range(2 + tier // 2):                   # speed streaks behind the feet
            y = PY + 50 + i * 2 + (k % 2)
            x1 = PX + 9 - i
            front.line(x1 - (4 + tier + (i * 3 + k) % 4), y, x1, y, S.CYAN[1], 200)
        laps = [0, 0, 1, 2, 2][tier - 1]
        bob = [0, -1, -1, 0, 0, 1, 1, 0][k]              # (eight walk frames since 28 Dec 2026)
        sy = PY + A["torso"][1]
        for i, (lx, ly) in enumerate([(PX - 6, sy - 8), (PX + FW - 3, sy - 16)][:laps]):
            lp = Layer(W, H)
            lp.stamp(S.LAPTOP, lx, ly + (bob if i == 0 else -bob),
                     {"k": INK, "s": S.CYAN[0] if tier >= 5 else (220, 232, 240), "S": S.CYAN[1], "g": S.KEYB[1]})
            over(front.a if i == 1 else back.a, lp.a)
        if tier >= 4:
            for i in range(tier):
                ang = i * 1.7 + k * 1.1
                front.put(PX + 20 + math.cos(ang) * 18, sy + 4 + math.sin(ang) * 14, S.CYAN[0])
        out.append(compose(cell, back.a, front.a, rim_of("hotdesker", tier)))
    return out


def hank(tier):
    beard = S.GREY_BROWN if tier == 1 else S.SILVER      # light, base, dark
    lens = S.GREEN[1] if tier < 4 else S.GREEN[0]
    pal = dict(B=beard[1], b=beard[2], e=beard[0], i=lens)
    if tier >= 3:                                        # the hair goes with the beard
        pal.update(H=(150, 146, 150), h=(104, 100, 110), L=(200, 198, 206), D=(104, 100, 110))
    if tier >= 4:                                        # the lenses light up: the eyes behind them go
        pal.update(w=S.GREEN[0], k=(255, 255, 255))
    out = []
    for k, (cell, A) in enumerate(walk("hank", pal)):
        hx0, hy0, hx1, hy1 = A["head"]
        back, front = Layer(W, H), Layer(W, H)
        # the long beard from the chin: full, then a taper; from tier 3 it drifts behind him
        jx0, jx1, jy = PX + hx0 + 5, PX + hx1 - 4, PY + hy1 - 1
        end = [jy, jy + 4, jy + 8, jy + 11, jy + 14][tier - 1]
        bl = Layer(W, H)
        mid, half0 = (jx0 + jx1) / 2.0, (jx1 - jx0) / 2.0
        wind = [0, 0, 2, 3, 5][tier - 1]
        for y in range(jy - 1, end + 1):
            t = (y - jy) / max(end - jy, 1)
            half = half0 * (1.0 if t < 0.15 else max(1.0 - (t - 0.15) / 0.85 * 0.92, 0.1))
            c = mid - wind * max(t - 0.3, 0) ** 1.5 * 2.0
            wob = 1 if (y + k) % 4 == 0 else 0
            lo, hi = int(round(c - half)) + wob, int(round(c + half)) - (1 - wob)
            for x in range(lo, hi + 1):
                shade = beard[0] if x - lo < max((hi - lo) // 3, 1) else (beard[2] if hi - x < max((hi - lo) // 4, 1) else beard[1])
                if (x - lo + (y // 2)) % 3 == 0 and t > 0.05 and hi - lo > 2:
                    shade = beard[2] if shade != beard[2] else beard[1]
                bl.put(x, y, shade)
        if tier >= 2:
            bl.outline()
            bl.a[:int(jy)] = 0                           # no ink over the face's own beard
            over(front.a, bl.a)
        # the staff: the keyboard upright in his forward hand, a grey pole to the floor
        sx = PX + A["hand_l"][0]
        top = PY + hy0 + 1
        st = Layer(W, H)
        glow = S.GREEN if tier >= 3 else S.KEYB
        st.line(sx + 1, top + 14, sx + 1, PY + P.FEET - 1, S.KEYB[1])
        st.line(sx + 2, top + 14, sx + 2, PY + P.FEET - 1, S.KEYB[2])
        for y in range(top, top + 15):
            for x in range(sx - 1, sx + 5):
                edge = x in (sx - 1, sx + 4) or y in (top, top + 14)
                key = (x + y) % 2 == 0 and not edge
                st.put(x, y, S.KEYB[0] if edge else (glow[1] if key and tier >= 3 else (S.KEYB[2] if key else S.KEYB[1])))
        st.outline()
        if tier >= 4:
            st.outline(S.GREEN[1], 150 if tier == 4 else 220)
        over(front.a, st.a)
        fist = Layer(W, H)
        fist.stamp(".kkkk.\nkssssk\nksSssk\nkssSSk\n.kkkk.", sx - 2, PY + A["hand_l"][1] - 2,
                   {"k": INK, "s": P.SKIN[1], "S": P.SKIN[0]})
        over(front.a, fist.a)
        n = [0, 2, 4, 6, 8][tier - 1]                    # keycaps in orbit round the belly
        oy = PY + A["torso"][1] + 9
        for i in range(n):
            ang = 2 * math.pi * i / n + k * (math.pi / 2 / max(n, 1)) + 0.3
            kc = Layer(W, H)
            kc.stamp(S.KEYCAP, PX + 19 + 24 * math.cos(ang) - 2, oy + 7 * math.sin(ang) - 2, {"k": INK, "g": S.GREEN[1], "G": S.GREEN[0]})
            over(front.a if math.sin(ang) > 0 else back.a, kc.a)
        if tier >= 5:
            for i in range(30):
                ang = 2 * math.pi * i / 30
                back.put(PX + 20 + 17 * math.cos(ang), PY + P.FEET + 1 + 2.5 * math.sin(ang), S.GREEN[1], 170)
        out.append(compose(cell, back.a, front.a, rim_of("sysadmin", tier)))
    return out


def vera_map(tier):
    """Vera's head with the safety glasses down over her eyes (and off her hair)."""
    rows = P.VERA.strip("\n").split("\n")
    for y in range(2, 6):
        rows[y] = rows[y].replace("v", "R").replace("x", "R").replace("X", "L")
    eyes = "kk" if tier < 4 else "Xx"                     # from tier 4 the lenses are all light
    far = "k" if tier < 4 else "x"
    rows[9] = ".rRRRRRRrsvvvvvvvvvvvv."
    rows[10] = ".vvvvvvvvvvxXx" + eyes + "vvxX" + far + "v."
    rows[11] = ".rRRRRrSsSvxxx" + eyes + "vSxx" + far + "vT"
    rows[12] = ".rRRRRrSsSvvvvvvvSvvvvs"
    return "\n".join(rows)


def vera(tier):
    lens = [S.BLUE[0], S.BLUE[0], S.BLUE[0], (210, 236, 255), (255, 255, 255)][tier - 1]
    pal = dict(x=lens, X=(255, 255, 255), v=(120, 130, 156))
    out = []
    for k, (cell, A) in enumerate(walk("vera", pal, vera_map(tier))):
        back, front = Layer(W, H), Layer(W, H)
        tx0, ty0, tx1, ty1 = A["torso"]
        n = [2, 4, 5, 6, 8][tier - 1]
        sway = [0, 1, 1, 1, 0, -1, -1, -1][k]            # (eight walk frames since 28 Dec 2026)
        fans = {2: [(-1, 40), (1, 40)], 4: [(-1, 25), (-1, 60), (1, 25), (1, 60)],
                5: [(-1, 20), (-1, 50), (-1, 80), (1, 30), (1, 65)],
                6: [(-1, 15), (-1, 45), (-1, 75), (1, 15), (1, 45), (1, 75)],
                8: [(-1, 8), (-1, 32), (-1, 56), (-1, 82), (1, 8), (1, 32), (1, 56), (1, 82)]}[n]
        cl = Layer(W, H)
        tips = []
        mx = (tx0 + tx1) / 2
        for i, (side, a) in enumerate(fans):             # patch cables from the belt
            sx0, sy0 = PX + mx + side * 5, PY + ty1 - 1
            L = 14 + tier * 2
            rad = math.radians(a)
            ex = sx0 + side * L * math.cos(rad) + (sway if i % 2 else -sway)
            ey = sy0 - 8 - L * math.sin(rad)
            cx, cy = sx0 + side * (L * math.cos(rad) * 0.8 + 4), sy0 - L * math.sin(rad) * 0.15
            pts = [((1 - t) ** 2 * sx0 + 2 * (1 - t) * t * cx + t * t * ex, (1 - t) ** 2 * sy0 + 2 * (1 - t) * t * cy + t * t * ey)
                   for t in np.linspace(0, 1, 14)]
            cl.path([(x + side, y) for x, y in pts], S.BLUE[2] if tier < 5 else S.BLUE[1])
            cl.path(pts, S.BLUE[1] if tier < 5 else S.BLUE[0])
            tips.append((ex + (side if side > 0 else 0), ey))
        cl.outline()
        for ex, ey in tips:
            cl.stamp(S.CONNECTOR, ex - 1, ey - 3, {"k": INK, "c": S.BLUE[0] if tier < 4 else (255, 255, 255), "w": (236, 244, 255)})
        over(back.a, cl.a)
        if tier >= 3:                                    # link lights on the cardigan's fronts
            for i, (x, y) in enumerate([(tx0 + 2, ty0 + 5), (tx0 + 2, ty0 + 8), (tx1 - 2, ty0 + 5), (tx1 - 2, ty0 + 8)]):
                if (i + k) % 2 == 0 or tier >= 5:
                    front.put(PX + x, PY + y, S.GREEN[1] if i % 2 == 0 else S.AMBER)
        if tier >= 4:
            for i in range(20):
                ang = 2 * math.pi * i / 20
                if (i + k) % (2 if tier == 4 else 1) == 0:
                    (front if math.sin(ang) > 0 else back).put(PX + 20 + 16 * math.cos(ang), PY + P.FEET + 1 + 3 * math.sin(ang),
                                                               S.GREEN[1] if i % 3 else S.AMBER)
        out.append(compose(cell, back.a, front.a, rim_of("vera", tier)))
    return out


FORMS = {"eerstelijns": ("mike", mike), "hotdesker": ("jonathan", jonathan), "sysadmin": ("hank", hank), "vera": ("vera", vera)}


def head_git(path):
    raw = subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{path}"], capture_output=True, check=True).stdout
    return np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sc = 3
    sheet = Image.new("RGBA", (12 + 6 * W * sc, 8 * (H * sc + 4)), (*P.B.FLOOR, 255))
    for r, (cid, (name, fn)) in enumerate(FORMS.items()):
        plain = np.zeros((H, W, 4), np.uint8)
        plain = compose(walk(name)[0][0], plain, plain)
        after = [plain]
        before = [np.zeros((H, W, 4), np.uint8)]
        for tier in range(1, 6):
            fr = fn(tier)
            assert all(f.shape == (H, W, 4) for f in fr)
            Image.fromarray(np.concatenate(fr, axis=1), "RGBA").save(OUT / f"{cid}-{tier}.png", optimize=True)
            after.append(fr[0])
            before.append(head_git(f"themes/b_helpdesk/characters/senior/{cid}-{tier}.png")[:, :W])
        for j, (bar, row) in enumerate((((255, 120, 90), before), ((120, 230, 140), after))):
            y = (2 * r + j) * (H * sc + 4)
            sheet.paste(Image.new("RGBA", (6, H * sc), (*bar, 255)), (2, y + 2))
            for i, a in enumerate(row):
                im = Image.fromarray(a, "RGBA").resize((W * sc, H * sc), Image.NEAREST)
                sheet.alpha_composite(im, (12 + i * W * sc, y + 2))
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(SHEET)
    for wn in P.B.WARN:
        print("WARN", wn)
    print("ok")


if __name__ == "__main__":
    main()
