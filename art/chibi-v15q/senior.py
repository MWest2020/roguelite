#!/usr/bin/env python3
"""v0.15q the Super Senior forms on the chibi figures (art/chibi-v15q/build.py).

The same five tiers per character as v0.15b/f (art/characters-v15/senior.py, whose drawing helpers
and colour ramps this script reuses): Mike "Escalated" (the headset glows, signal arcs, a ticket halo,
the loose cord), Jonathan "Overclocked" (afterimages, steam, speed streaks, laptops), Hank
"Greybeard" (the beard greys and grows, green lenses, the keyboard as a staff, keycaps orbiting),
Vera "Full Duplex" (the safety glasses come down and glow, patch cables from the belt, link lights).

What changed: the figure under the effects is the chibi figure, rendered by build.py with the form's
colours as ramp overrides (no recolouring by pixel colour any more), and every effect is anchored to
the chibi's head, hands, belt and feet. The canvas is PAD_X wider each side and PAD_Y taller, the
feet where the walk strip has them (the game stands every strip bottom-centred on the feet).

Writes themes/b_helpdesk/characters/senior/<character id>-<tier>.png (4 frames) and the sheet
docs/images/v0.15q/senior-tiers.png.

    uv run --quiet --with numpy --with pillow python art/chibi-v15q/senior.py
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402
import figures as F  # noqa: E402

_spec = importlib.util.spec_from_file_location("senior15", REPO / "art/characters-v15/senior.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
Layer, over, compose = S.Layer, S.over, S.compose
INK = S.INK
OUT = B.CHAR / "senior"
PAD_X, PAD_Y = S.PAD_X, S.PAD_Y
FW, FH = B.FW, B.FH
# Head bob per walk frame (the passing frames lift the body and head a row).
DYS = [0, -1, 0, -1]
SWING = [1, 0, -1, 0]

# The chibi's anchors on the 40x61 frame (build.py: head rows 18-41, cols 7-32; torso rows 41-50,
# cols 12-27; arms cols 9-11 and 28-30 from row 42; legs rows 51-56; eyes on row 31).
HEAD_TOP = 18
HEAD_CX = 19.5
EYE_Y = 18 + F.EYE_ROW
BELT_Y = 49
SHOULDER_Y = 42
HAND_R = (29, 46)


def walk(cid: str, override: dict | None = None, **kw) -> list[np.ndarray]:
    B.OVERRIDE.clear()
    B.OVERRIDE.update(override or {})
    try:
        return [B.figure(cid, F.LEGS[k], up=1 if k in (1, 3) else 0, swing=SWING[k], **kw) for k in range(4)]
    finally:
        B.OVERRIDE.clear()


def mike(tier):
    W, H = FW + 2 * PAD_X, FH + PAD_Y
    ramp = S.ORANGE if tier <= 2 else (S.GOLD if tier <= 4 else S.WHITE_GOLD)
    cup = [(236, 160, 48), (255, 222, 120), (255, 248, 214)] if tier <= 3 else [(250, 196, 90), (255, 240, 180), (255, 255, 248)]
    frames = walk("eerstelijns", {"g": tuple(cup)})
    out = []
    for k, body in enumerate(frames):
        dy = DYS[k]
        if tier >= 5:
            # Eyes glowing white-gold: the ink inside the eye boxes.
            for x0 in F.EYE_COLS:
                for y in range(EYE_Y + dy, EYE_Y + dy + 4):
                    for x in range(7 + x0, 7 + x0 + 3):
                        if body[y, x, 3] and int(body[y, x, :3].astype(int).sum()) < 100:
                            body[y, x] = (*S.WHITE_GOLD[0], 255)
        back, front = Layer(W, H), Layer(W, H)
        # The headset's glow round the cup (outside the silhouette shows).
        for y in range(HEAD_TOP + 10, HEAD_TOP + 18):
            for x in range(6, 11):
                if body[y + dy, x, 3] and body[y + dy, x, 0] > 200:
                    for ddx in range(-2, 3):
                        for ddy in range(-2, 3):
                            if abs(ddx) + abs(ddy) <= 2:
                                back.put(PAD_X + x + ddx, PAD_Y + y + dy + ddy, ramp[0], 150 if tier < 4 else 210)
        # Signal arcs out of both sides of the head (1, 2, 2, 3, 4), behind him.
        arcs = [1, 2, 2, 3, 4][tier - 1]
        al = Layer(W, H)
        acx, acy = PAD_X + HEAD_CX, PAD_Y + HEAD_TOP + 8 + dy
        for i in range(arcs):
            r = 18 + 4 * i + k % 2
            span = 30 + 3 * i
            for side in (-1, 1):
                pts = [(acx + side * r * math.cos(math.radians(t)), acy + r * math.sin(math.radians(t)) * 0.9)
                       for t in np.linspace(-span, span, 18)]
                al.path(pts, ramp[1] if i < arcs - 1 or tier < 5 else ramp[0])
        al.outline()
        over(back.a, al.a)
        # The loose cord: a lightning tail from the cup down behind him.
        tl = Layer(W, H)
        x0, y0 = PAD_X + 7, PAD_Y + HEAD_TOP + 18 + dy
        pts = [(x0, y0)] + [(x0 - 2 * i + (2 if (i + k) % 2 else -2), y0 + 3 * i) for i in range(1, 5 + min(tier, 4))]
        tl.path(pts, ramp[1])
        for p in pts[1::2]:
            tl.put(p[0], p[1], ramp[0])
        tl.outline()
        over(back.a, tl.a)
        # The ticket halo over the head, a step round per frame.
        n = [3, 4, 5, 6, 8][tier - 1]
        rx, ry = 17 + min(tier, 4), 8 + min(tier, 3)
        span = [100, 120, 140, 160, 200][tier - 1]
        cx, hy = PAD_X + HEAD_CX + 0.5, PAD_Y + HEAD_TOP + 6 + dy
        for i in range(n):
            ang = math.radians(270 - span / 2 + span * (i + 0.5) / n + k * (span / n / 4))
            tk = Layer(W, H)
            tk.stamp(S.TICKET, cx + rx * math.cos(ang) - 2, hy + ry * math.sin(ang) - 2, {"k": INK, "p": S.PAPER[0], "P": ramp[1]})
            over(back.a if math.sin(ang) > 0.35 else front.a, tk.a)
        if tier >= 3:
            for i in range(tier):
                ang = i * 2.1 + k * 0.9
                front.put(cx + math.cos(ang) * (18 + i % 3 * 3), PAD_Y + SHOULDER_Y + dy + math.sin(ang) * 12, ramp[0])
        out.append(compose(W, H, PAD_X, PAD_Y, body, back.a, front.a))
    return out


def jonathan(tier):
    W, H = FW + 2 * PAD_X, FH + PAD_Y
    frames = walk("hotdesker", shadow_on=False)
    shadows = walk("hotdesker")
    out = []
    for k, body in enumerate(frames):
        dy = DYS[k]
        back, front = Layer(W, H), Layer(W, H)
        n = [1, 2, 3, 3, 3][tier - 1]
        alphas = [170, 120, 80] if tier >= 4 else ([190] if tier == 1 else [165, 115, 75])
        for i in range(n, 0, -1):
            ghost = np.zeros((H, W, 4), np.uint8)
            lum = body[..., :3].astype(int).sum(2)
            g = np.zeros_like(body)
            g[..., :3] = np.where((lum > 420)[..., None], S.CYAN[0], np.where((lum > 200)[..., None], S.CYAN[1], S.CYAN[2]))
            g[..., 3] = np.where(body[..., 3] > 0, alphas[i - 1], 0)
            ox = PAD_X - 6 * i - (1 if k % 2 else 0)
            ghost[PAD_Y:PAD_Y + FH, max(ox, 0):ox + FW] = g[:, max(-ox, 0):]
            over(back.a, ghost)
        # Steam from the cup in his right hand (its white rim).
        cup = [(x, y) for y in range(40, 52) for x in range(27, FW) if body[y, x, 3] and int(body[y, x, :3].astype(int).sum()) > 690]
        if cup:
            cx = PAD_X + int(round(np.mean([p[0] for p in cup])))
            top = PAD_Y + min(p[1] for p in cup) - 1
            if tier < 5:
                for i in range([4, 6, 7, 8, 9][tier - 1]):
                    front.put(cx + 1 + round(math.sin((i + k) * 1.1) * 1.2), top - i, S.CYAN[0] if i % 3 else (255, 255, 255), 230 - i * 12)
            else:
                fl = Layer(W, H)
                flame = ["...w...", "..wcw..", ".wcwcw.", ".wcwww.", "wcwwwcw", ".wwwww."] if k % 2 == 0 else \
                        ["..w....", "..wcw..", ".wcwcw.", ".wwwcw.", "wcwwwcw", ".wwwww."]
                fl.stamp("\n".join(flame), cx - 1, top - 6, {"w": (255, 255, 255), "c": S.CYAN[1]})
                fl.outline(S.CYAN[2], 200)
                over(front.a, fl.a)
        for i in range(2 + tier // 2):
            y = PAD_Y + 52 + i * 2 + (k % 2)
            x1 = PAD_X + 11 - i
            front.line(x1 - (4 + tier + (i * 3 + k) % 4), y, x1, y, S.CYAN[1], 200)
        laps = [0, 0, 1, 2, 2][tier - 1]
        bob = [0, -1, 0, 1][k]
        for i, (lx, ly) in enumerate([(PAD_X - 4, PAD_Y + SHOULDER_Y - 6), (PAD_X + FW - 4, PAD_Y + SHOULDER_Y - 8)][:laps]):
            lp = Layer(W, H)
            lp.stamp(S.LAPTOP, lx, ly + dy + (bob if i == 0 else -bob),
                     {"k": INK, "s": S.CYAN[0] if tier >= 5 else (220, 232, 240), "S": S.CYAN[1], "g": S.KEYB[1]})
            over(front.a if i == 1 else back.a, lp.a)
        if tier >= 4:
            for i in range(tier):
                ang = i * 1.7 + k * 1.1
                front.put(PAD_X + 20 + math.cos(ang) * 18, PAD_Y + SHOULDER_Y + math.sin(ang) * 14, S.CYAN[0])
        # The floor shadow under the figure (the afterimages must not carry it).
        sh = shadows[k].copy()
        sh[body[..., 3] > 0] = 0
        b2 = body.copy()
        m = (b2[..., 3] == 0) & (sh[..., 3] > 0)
        b2[m] = sh[m]
        out.append(compose(W, H, PAD_X, PAD_Y, b2, back.a, front.a))
    return out


def hank(tier):
    W, H = FW + 2 * PAD_X, FH + PAD_Y
    beard = S.GREY_BROWN if tier == 1 else S.SILVER
    lens = S.GREEN if tier >= 4 else [S.GREEN[2], S.GREEN[1], S.GREEN[0]]
    frames = walk("sysadmin", {"1": (beard[2], beard[1], beard[0]), "i": (lens[2], lens[1], lens[0])})
    out = []
    for k, body in enumerate(frames):
        dy = DYS[k]
        back, front = Layer(W, H), Layer(W, H)
        # The long beard from under the chin: full, then a taper; from tier 3 it drifts in the wind.
        jx0, jx1, jy = PAD_X + 9, PAD_X + 30, PAD_Y + 41 + dy
        end = [jy + 2, PAD_Y + 46, PAD_Y + 50, PAD_Y + 53, PAD_Y + 56][tier - 1]
        bl = Layer(W, H)
        mid = (jx0 + jx1) / 2.0
        half0 = (jx1 - jx0) / 2.0 - 2
        wind = [0, 0, 2, 3, 5][tier - 1]
        for y in range(jy - 1, end + 1):
            t = (y - jy) / max(end - jy, 1)
            half = half0 * (1.0 if t < 0.2 else max(1.0 - (t - 0.2) / 0.8 * 0.9, 0.12))
            c = mid + wind * max(t - 0.3, 0) ** 1.5 * 2.0
            wob = 1 if (y + k) % 4 == 0 else 0
            lo, hi = int(round(c - half)) + wob, int(round(c + half)) - (1 - wob)
            for x in range(lo, hi + 1):
                shade = beard[0] if x - lo < max((hi - lo) // 3, 1) else (beard[2] if hi - x < max((hi - lo) // 4, 1) else beard[1])
                if (x - lo + (y // 2)) % 3 == 0 and t > 0.05 and hi - lo > 2:
                    shade = beard[2] if shade != beard[2] else beard[1]
                bl.put(x, y, shade)
        if tier >= 4:
            tx = int(round(mid + wind * 0.7 ** 1.5 * 2.0))
            for i in range(3 if tier == 4 else 4):
                bl.put(tx - i, end + (1 if i else 0), beard[1])
        if tier >= 2:
            bl.outline()
            over(front.a, bl.a)
        # The staff: the keyboard upright in his right hand, a grey pole to the floor.
        sx = PAD_X + 31
        top = PAD_Y + HEAD_TOP - 2 + dy // 2
        st = Layer(W, H)
        glow = S.GREEN if tier >= 3 else S.KEYB
        st.line(sx + 1, top + 14, sx + 1, PAD_Y + FH - 4, S.KEYB[1])
        st.line(sx + 2, top + 14, sx + 2, PAD_Y + FH - 4, S.KEYB[2])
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
        fist.stamp(".kkkk.\nkssssk\nksSssk\n.kkkk.", sx - 2, PAD_Y + HAND_R[1] - 1 + max(-SWING[k], 0) + dy,
                   {"k": INK, "s": S.SKIN_H, "S": (214, 150, 110)})
        over(front.a, fist.a)
        n = [0, 2, 4, 6, 8][tier - 1]
        for i in range(n):
            ang = 2 * math.pi * i / n + k * (math.pi / 2 / max(n, 1)) + 0.3
            kc = Layer(W, H)
            kc.stamp(S.KEYCAP, PAD_X + 18 + 21 * math.cos(ang) - 2, PAD_Y + 46 + 6 * math.sin(ang) - 2, {"k": INK, "g": S.GREEN[1], "G": S.GREEN[0]})
            over(front.a if math.sin(ang) > 0 else back.a, kc.a)
        if tier >= 5:
            for i in range(26):
                ang = 2 * math.pi * i / 26
                back.put(PAD_X + 20 + 15 * math.cos(ang), PAD_Y + FH - 3 + 2.5 * math.sin(ang), S.GREEN[1], 170)
        out.append(compose(W, H, PAD_X, PAD_Y, body, back.a, front.a))
    return out


def _glasses_down(rows: list[str]) -> list[str]:
    """Vera's head with the safety glasses off her hair (they come down over her eyes)."""
    return [r.replace("e", "r").replace("i", "r") if y < 8 else r for y, r in enumerate(rows)]


def vera(tier):
    W, H = FW + 2 * PAD_X, FH + PAD_Y
    lens = [S.BLUE[0], S.BLUE[0], S.BLUE[0], (210, 236, 255), (255, 255, 255)][tier - 1]
    frames = walk("vera", {"i": (S.BLUE[1], lens, (255, 255, 255))}, head_edit=_glasses_down, glasses=True)
    out = []
    for k, body in enumerate(frames):
        dy = DYS[k]
        back, front = Layer(W, H), Layer(W, H)
        n = [2, 4, 5, 6, 8][tier - 1]
        sway = [0, 1, 0, -1][k]
        fans = {2: [(-1, 40), (1, 40)], 4: [(-1, 25), (-1, 60), (1, 25), (1, 60)],
                5: [(-1, 20), (-1, 50), (-1, 80), (1, 30), (1, 65)],
                6: [(-1, 15), (-1, 45), (-1, 75), (1, 15), (1, 45), (1, 75)],
                8: [(-1, 8), (-1, 32), (-1, 56), (-1, 82), (1, 8), (1, 32), (1, 56), (1, 82)]}[n]
        cl = Layer(W, H)
        tips = []
        for i, (side, a) in enumerate(fans):
            sx0, sy0 = PAD_X + 20 + side * 7, PAD_Y + BELT_Y + dy
            L = 13 + tier * 2
            rad = math.radians(a)
            ex = sx0 + side * L * math.cos(rad) + (sway if i % 2 else -sway)
            ey = sy0 - 6 - L * math.sin(rad)
            cx, cy = sx0 + side * (L * math.cos(rad) * 0.8 + 3), sy0 - L * math.sin(rad) * 0.15
            pts = [((1 - t) ** 2 * sx0 + 2 * (1 - t) * t * cx + t * t * ex, (1 - t) ** 2 * sy0 + 2 * (1 - t) * t * cy + t * t * ey)
                   for t in np.linspace(0, 1, 14)]
            cl.path([(x + side, y) for x, y in pts], S.BLUE[2] if tier < 5 else S.BLUE[1])
            cl.path(pts, S.BLUE[1] if tier < 5 else S.BLUE[0])
            tips.append((ex + (side if side > 0 else 0), ey))
        cl.outline()
        for ex, ey in tips:
            cl.stamp(S.CONNECTOR, ex - 1, ey - 3, {"k": INK, "c": S.BLUE[0] if tier < 4 else (255, 255, 255), "w": (236, 244, 255)})
        over(back.a, cl.a)
        if tier >= 3:
            for i, (x, y) in enumerate([(10, 43), (10, 45), (29, 43), (29, 45)]):
                if (i + k) % 2 == 0 or tier >= 5:
                    front.put(PAD_X + x, PAD_Y + y + dy, S.GREEN[1] if i % 2 == 0 else S.AMBER)
        if tier >= 4:
            for i in range(20):
                ang = 2 * math.pi * i / 20
                if (i + k) % (2 if tier == 4 else 1) == 0:
                    (front if math.sin(ang) > 0 else back).put(PAD_X + 20 + 16 * math.cos(ang), PAD_Y + FH - 3 + 3 * math.sin(ang),
                                                               S.GREEN[1] if i % 3 else S.AMBER)
        out.append(compose(W, H, PAD_X, PAD_Y, body, back.a, front.a))
    return out


FORMS = {"eerstelijns": mike, "hotdesker": jonathan, "sysadmin": hank, "vera": vera}


def build() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    sheets = {}
    for cid in FORMS:
        base = walk(cid)[0]
        sheets[cid] = [base]
        for tier in range(1, 6):
            S.RIM_NOW[:] = [S.RIM[cid], 150 if tier == 4 else 230] if tier >= 4 else []
            fr = FORMS[cid](tier)
            Image.fromarray(np.concatenate(fr, axis=1), "RGBA").save(OUT / f"{cid}-{tier}.png", optimize=True)
            sheets[cid].append(fr[0])
        S.RIM_NOW[:] = []
        print("wrote", cid, "tiers 1-5")
    return sheets


def preview(sheets: dict) -> None:
    Sc = 3
    cw = FW + 2 * PAD_X
    ch = FH + PAD_Y
    c = Image.new("RGBA", ((cw + 4) * Sc * 6, (ch + 4) * Sc * 4), (52, 56, 72, 255))
    for r, cid in enumerate(FORMS):
        for i, a in enumerate(sheets[cid]):
            im = Image.fromarray(a, "RGBA")
            x = i * (cw + 4) * Sc + (cw - im.width) // 2 * Sc
            y = r * (ch + 4) * Sc + (ch - im.height) * Sc
            c.alpha_composite(im.resize((im.width * Sc, im.height * Sc), Image.NEAREST), (x, y))
    B.DOCS.mkdir(parents=True, exist_ok=True)
    c.save(B.DOCS / "senior-tiers.png", optimize=True)
    print("wrote", B.DOCS / "senior-tiers.png")


if __name__ == "__main__":
    preview(build())
