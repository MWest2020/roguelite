#!/usr/bin/env python3
"""v0.15b the Super Senior per character (design v0.15 topic 1; Mark, 17 Dec 2026: "the super senior
hair is the same for all and it shows. It looks bad. Need a different transformation for every
sprite"). The hair stays as it is; each character gets its own form, five tiers:

* Mike, "Escalated" (the headset): the headset glows (orange -> gold -> white-gold), the cord comes
  loose as a lightning tail (every tier), blank tickets orbit as a halo (3, 4, 5, 6, 8), the headset broadcasts
  signal arcs out of both sides of his head (1, 2, 2, 3, 4; v0.15f: they replaced the cable-wings,
  which made his tier 5 look like Vera's), at tier 5 his eyes glow.
* Jonathan, "Overclocked" (caffeine and speed): cyan afterimages trail him (1, 2, 3, 3, 3; v0.15f: tier 1's is crisper, with the speed streaks), the
  coffee steams harder, speed streaks at his feet, open laptops float at his shoulders (tier 3 one,
  4-5 two), at tier 5 the cup burns white.
* Hank, "Greybeard" (the beard): the beard greys and grows (chin, chest, belt, knees, boots), the
  glasses glint terminal-green, the keyboard leaves his shoulder and becomes a staff in his hand,
  keycaps orbit (0, 2, 4, 6, 8). Production pass on the design's weak spot ("Hank's tier 5 reads
  as a generic wizard"): no cape, no robe, no hat; the hoodie, lanyard, khakis, glasses and short
  hair stay at every tier, so the top tier is still Hank with a very long beard.
* Vera, "Full Duplex" (patch cables): the safety glasses come down over her eyes and glow, patch
  cables with connector tips rise from her belt (2, 4, 5, 6, 8), link lights blink on her sleeves
  (tier 3+), a ring of link lights at her feet (tier 4+), at tier 5 the glasses burn white.
Tiers 4 and 5 add a one-pixel rim of the form's colour round the body (not round the effects).

How: drawn on the pixel grid by this script, over each character's own 4-frame walk strip
(characters/speler*.png), on a canvas PAD_X wider each side and PAD_Y taller, the body at the same
place relative to the feet (the game stands every strip bottom-centred on the feet, so wearables and
the hitbox stay where they were). Every element is placed per frame (head bob, Hank's slam frame)
and orbits move a step per frame. The reference for every element is agy's five-tier concept per
character (art/model-sheets/raw/ms15b-ss-*.jpg, provenance in art/model-sheets/provenance.yml);
nothing is cut out of those images: the reductions of the design sheet were too muddy at 60 px.

Writes themes/b_helpdesk/characters/senior/<character id>-<tier>.png (4 frames) and the preview
docs/images/v0.15/senior-tiers.png.

Run: uv run --quiet --with numpy --with pillow python art/characters-v15/senior.py
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CHAR = REPO / "themes/b_helpdesk/characters"
OUT = CHAR / "senior"
DOCS = REPO / "docs/images/v0.15"
PAD_X = 18
PAD_Y = 16
FRAMES = 4
INK = (20, 18, 28)

# Ramps per form: light, mid, deep.
ORANGE = [(255, 226, 150), (255, 159, 28), (214, 104, 22)]
GOLD = [(255, 244, 196), (255, 206, 84), (222, 150, 40)]
WHITE_GOLD = [(255, 255, 240), (255, 236, 170), (240, 190, 90)]
CYAN = [(200, 252, 255), (96, 222, 244), (40, 150, 196)]
SILVER = [(236, 238, 244), (196, 200, 212), (146, 150, 166)]
GREY_BROWN = [(170, 160, 150), (120, 100, 84), (86, 64, 50)]
GREEN = [(176, 255, 196), (84, 226, 124), (28, 140, 74)]
BLUE = [(150, 196, 255), (56, 124, 226), (30, 70, 150)]
PAPER = [(250, 248, 240), (214, 208, 190)]
KEYB = [(190, 196, 210), (122, 128, 145), (41, 46, 58)]
AMBER = (255, 192, 64)
SKIN_H = (245, 192, 150)
HAIR_V = [(150, 72, 108), (112, 48, 80), (80, 32, 58)]

RIM = {"eerstelijns": GOLD[1], "hotdesker": CYAN[1], "sysadmin": GREEN[1], "vera": BLUE[0]}
GLOW = {
    "eerstelijns": ["#FFB23A", "#FFC050", "#FFCF6A", "#FFDF8A", "#FFF4D0"],
    "hotdesker": ["#7FE8F8", "#8CECFA", "#9EF2FC", "#B8F6FF", "#E6FEFF"],
    "sysadmin": ["#7FE0A0", "#8CE8AA", "#9CF0B8", "#B2F6C8", "#DCFFE6"],
    "vera": ["#7FB4FF", "#8CBEFF", "#9CC8FF", "#B6D8FF", "#E4F0FF"],
}
SOURCES = {"eerstelijns": "speler", "hotdesker": "speler-snel", "sysadmin": "speler-zwaar", "vera": "speler-vera"}


class Layer:
    """One RGBA layer the size of a padded frame; drawing clips at the edges."""

    def __init__(self, w: int, h: int):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.w, self.h = w, h

    def put(self, x, y, c, alpha=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = (*c[:3], alpha)

    def line(self, x0, y0, x1, y1, c, alpha=255):
        x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.put(x0, y0, c, alpha)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def path(self, pts, c, alpha=255):
        for p, q in zip(pts, pts[1:]):
            self.line(p[0], p[1], q[0], q[1], c, alpha)

    def stamp(self, art: str, x0, y0, pal: dict):
        rows = art.strip("\n").split("\n")
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch != ".":
                    self.put(x0 + x, y0 + y, pal[ch])

    def outline(self, c=INK, alpha=255):
        """A 1-pixel outline round everything opaque on the layer (4-neighbours)."""
        m = self.a[..., 3] > 0
        ring = np.zeros_like(m)
        ring[1:] |= m[:-1]
        ring[:-1] |= m[1:]
        ring[:, 1:] |= m[:, :-1]
        ring[:, :-1] |= m[:, 1:]
        ring &= ~m
        self.a[ring] = (*c[:3], alpha)
        return self


def over(dst: np.ndarray, src: np.ndarray) -> None:
    """src over dst, in place (straight alpha)."""
    sa = src[..., 3:4].astype(float) / 255.0
    da = dst[..., 3:4].astype(float) / 255.0
    oa = sa + da * (1 - sa)
    rgb = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[..., :3] = np.where(oa > 0, rgb, 0).round().clip(0, 255).astype(np.uint8)
    dst[..., 3:4] = (oa * 255).round().astype(np.uint8)


def rim(frame: np.ndarray, c, alpha: int) -> np.ndarray:
    """A 1-pixel rim of colour c outside the figure's silhouette."""
    m = frame[..., 3] > 40
    ring = np.zeros_like(m)
    ring[1:] |= m[:-1]
    ring[:-1] |= m[1:]
    ring[:, 1:] |= m[:, :-1]
    ring[:, :-1] |= m[:, 1:]
    ring &= ~m
    out = frame.copy()
    out[ring] = (*c[:3], alpha)
    return out


def load(name: str):
    a = np.asarray(Image.open(CHAR / f"{name}.png").convert("RGBA")).copy()
    fw = a.shape[1] // FRAMES
    frames = [a[:, k * fw:(k + 1) * fw].copy() for k in range(FRAMES)]
    tops = [int(np.where(f[..., 3].any(1))[0][0]) for f in frames]
    return frames, fw, a.shape[0], [t - tops[0] for t in tops]


def is_ink(px) -> bool:
    return px[3] > 0 and int(px[0]) + int(px[1]) + int(px[2]) < 100


# ------------------------------------------------------------------ shapes on the grid
TICKET = """
kkkkk
kpppk
kpPpk
kkkkk"""
PLUG = """
.kkk.
kwwyk
kwyyk
.kkk."""
KEYCAP = """
kkkk
kggk
kGgk
kkkk"""
LAPTOP = """
.kkkkkkk.
.kssssSk.
.ksSsssk.
.kssssSk.
kkkkkkkkk
kgggggggk
.kkkkkkk."""
CONNECTOR = """
kkkk
kcck
kwwk
kkkk"""


def mike(frames, fw, h, dys, tier):
    W, H = fw + 2 * PAD_X, h + PAD_Y
    ramp = ORANGE if tier <= 2 else (GOLD if tier <= 4 else WHITE_GOLD)
    # The headset in a pale gold that reads against his orange hair, whiter by tier.
    cup_ramp = [(255, 248, 214), (255, 222, 120), (236, 160, 48)] if tier <= 3 else [(255, 255, 248), (255, 240, 180), (250, 196, 90)]
    out = []
    for k, f in enumerate(frames):
        dy = dys[k]
        body = f.copy()
        cups = []
        # The headset: every dark slate pixel (not ink) of the cup left of the face and of the band
        # over the head takes the form's ramp; the white cushion pixel its light.
        for y in range(0, 28):
            for x in range(0, fw):
                px = body[y, x]
                if px[3] == 0 or is_ink(px):
                    continue
                r, g, b = int(px[0]), int(px[1]), int(px[2])
                slate = abs(r - g) < 24 and b >= r and r + g + b < 260
                cup = 7 <= x <= 13 and 13 + dy <= y <= 23 + dy
                band = y <= 8 + dy
                if slate and (cup or band):
                    body[y, x] = (*cup_ramp[1 if (x + 2 * y) % 4 else 2], 255)
                    if cup:
                        cups.append((x, y))
                elif cup and r + g + b > 450 and abs(r - b) < 40:
                    body[y, x] = (*cup_ramp[0], 255)
                    cups.append((x, y))
        if tier >= 5:
            # Eyes glowing white-gold: the pupils' black, not the outline.
            for (x0, x1) in ((17, 19), (26, 28)):
                for y in range(17 + dy, 23 + dy):
                    for x in range(x0, x1 + 1):
                        if is_ink(body[y, x]):
                            body[y, x] = (*WHITE_GOLD[0], 255)
        back = Layer(W, H)
        front = Layer(W, H)
        # Its glow: a soft ring round the cup, seen only outside his silhouette (the back layer).
        for (x, y) in cups:
            for ddx in range(-2, 3):
                for ddy in range(-2, 3):
                    if abs(ddx) + abs(ddy) <= 2:
                        back.put(PAD_X + x + ddx, PAD_Y + y + ddy, ramp[0], 150 if tier < 4 else 210)
        cx, hy = PAD_X + 20, PAD_Y + 12 + dy
        # v0.15f (forms-1, F4: Mike's tier 5 and Vera's shared a silhouette, cables fanning out with
        # plugs): no cable-wings any more. The headset broadcasts: signal arcs out of both sides of
        # the head, more and wider by tier (1, 2, 2, 3, 4), behind him. Vera keeps the cables.
        arcs = [1, 2, 2, 3, 4][tier - 1]
        al = Layer(W, H)
        acx, acy = PAD_X + 19.5, PAD_Y + 22 + dy
        pulse = k % 2
        for i in range(arcs):
            r = 17 + 4 * i + pulse
            span = 30 + 3 * i
            for side in (-1, 1):
                pts = []
                for t in np.linspace(-span, span, 18):
                    a_ = math.radians(t)
                    pts.append((acx + side * r * math.cos(a_), acy + r * math.sin(a_) * 0.9))
                al.path(pts, ramp[1] if i < arcs - 1 or tier < 5 else ramp[0])
        al.outline()
        over(back.a, al.a)
        # The loose cord: a lightning tail from the cup down behind him (tiers 1-3).
        # v0.15f: the cord stays at tiers 4-5 too (agy: it vanished mid-climb).
        if tier <= 5:
            tl = Layer(W, H)
            x0, y0 = PAD_X + 9, PAD_Y + 22 + dy
            n = 4 + min(tier, 4)
            pts = [(x0, y0)]
            for i in range(1, n + 1):
                pts.append((x0 - 2 * i + (1 if (i + k) % 2 else -1) * 2, y0 + 3 * i))
            tl.path(pts, ramp[1])
            for p in pts[1::2]:
                tl.put(p[0], p[1], ramp[0])
            tl.outline()
            over(back.a, tl.a)
        # The ticket halo: tickets on an arc over the head, a step round per frame.
        n = [3, 4, 5, 6, 8][tier - 1]
        rx, ry = 14 + min(tier, 4), 9 + min(tier, 3)
        span = [100, 120, 140, 160, 200][tier - 1]
        for i in range(n):
            t = (i + 0.5) / n
            ang = math.radians(270 - span / 2 + span * t + k * (span / n / FRAMES))
            x = cx + rx * math.cos(ang) - 2
            y = hy + ry * math.sin(ang) - 2
            tk = Layer(W, H)
            tk.stamp(TICKET, x, y, {"k": INK, "p": PAPER[0], "P": ramp[1]})
            over(back.a if math.sin(ang) > 0.35 else front.a, tk.a)
        # Sparks.
        if tier >= 3:
            for i in range(tier):
                ang = (i * 2.1 + k * 0.9)
                front.put(cx + math.cos(ang) * (16 + i % 3 * 3), PAD_Y + 30 + dy + math.sin(ang) * 14, ramp[0])
        out.append(compose(W, H, PAD_X, PAD_Y, body, back.a, front.a))
    return out


def jonathan(frames, fw, h, dys, tier):
    W, H = fw + 2 * PAD_X, h + PAD_Y
    out = []
    for k, f in enumerate(frames):
        dy = dys[k]
        body = f.copy()
        back = Layer(W, H)
        front = Layer(W, H)
        # Afterimages: the frame in a cyan ramp by its brightness, behind and to the back.
        # v0.15f (forms-1, F5: tier 1 hardly differed from the base):
        # one crisp afterimage at tier 1, two at tier 2, three from tier 3, and the speed streaks from tier 1.
        n = [1, 2, 3, 3, 3][tier - 1]
        alphas = [170, 120, 80] if tier >= 4 else ([190] if tier == 1 else [165, 115, 75])
        for i in range(n, 0, -1):
            ghost = np.zeros((H, W, 4), np.uint8)
            lum = body[..., :3].astype(int).sum(2)
            g = np.zeros_like(body)
            g[..., :3] = np.where((lum > 420)[..., None], CYAN[0], np.where((lum > 200)[..., None], CYAN[1], CYAN[2]))
            g[..., 3] = np.where(body[..., 3] > 0, alphas[i - 1], 0)
            ox = PAD_X - 6 * i - (1 if k % 2 else 0)
            ghost[PAD_Y:PAD_Y + h, max(ox, 0):ox + fw] = g[:, max(-ox, 0):]
            over(back.a, ghost)
        # The cup: the white pixels at his right hand.
        cup = [(x, y) for y in range(28, 46) for x in range(25, fw) if body[y, x, 3] > 0 and int(body[y, x, :3].astype(int).sum()) > 690]
        if cup:
            cx = PAD_X + int(round(np.mean([p[0] for p in cup])))
            top = PAD_Y + min(p[1] for p in cup) - 1
            hgt = [4, 6, 7, 8, 9][tier - 1]
            if tier < 5:
                for i in range(hgt):
                    x = cx + round(math.sin((i + k) * 1.1) * 1.2)
                    front.put(x, top - i, CYAN[0] if i % 3 else (255, 255, 255), 230 - i * 12)
            else:
                # The cup burns white: a flame of steam.
                fl = Layer(W, H)
                flame = """
...w...
..wcw..
.wcwcw.
.wcwww.
wcwwwcw
.wwwww.""" if k % 2 == 0 else """
..w....
..wcw..
.wcwcw.
.wwwcw.
wcwwwcw
.wwwww."""
                fl.stamp(flame, cx - 3, top - 6, {"w": (255, 255, 255), "c": CYAN[1]})
                fl.outline(CYAN[2], 200)
                over(front.a, fl.a)
        # Speed streaks behind the feet.
        if tier >= 1:
            for i in range(2 + tier // 2):
                y = PAD_Y + 52 + i * 2 + (k % 2)
                x1 = PAD_X + 8 - i
                front.line(x1 - (4 + tier + (i * 3 + k) % 4), y, x1, y, CYAN[1], 200)
        # Laptops at the shoulders.
        laps = [0, 0, 1, 2, 2][tier - 1]
        bob = [0, -1, 0, 1][k]
        for i, (lx, ly) in enumerate([(PAD_X - 6, PAD_Y + 28), (PAD_X + fw - 2, PAD_Y + 26)][:laps]):
            lp = Layer(W, H)
            lp.stamp(LAPTOP, lx, ly + dy + (bob if i == 0 else -bob),
                     {"k": INK, "s": CYAN[0] if tier >= 5 else (220, 232, 240), "S": CYAN[1], "g": KEYB[1]})
            over(front.a if i == 1 else back.a, lp.a)
        # Sparks.
        if tier >= 4:
            for i in range(tier):
                ang = i * 1.7 + k * 1.1
                front.put(PAD_X + 20 + math.cos(ang) * 17, PAD_Y + 32 + math.sin(ang) * 16, CYAN[0])
        out.append(compose(W, H, PAD_X, PAD_Y, body, back.a, front.a))
    return out


def _hank_marks(f):
    """The glasses row (most ink in the face band) and the beard's pixels (the dark brown under it)."""
    best, row = -1, 17
    for y in range(12, 24):
        n = sum(1 for x in range(10, 27) if is_ink(f[y, x]))
        if n > best:
            best, row = n, y
    beard = []
    for y in range(row + 1, row + 10):
        for x in range(9, 28):
            r, g, b, a = (int(v) for v in f[y, x])
            if a and 40 < r < 120 and g < 80 and b < 60 and r > b + 12:
                beard.append((x, y))
    return row, beard


def hank(frames, fw, h, dys, tier):
    W, H = fw + 2 * PAD_X, h + PAD_Y
    out = []
    for k, f in enumerate(frames):
        body = f.copy()
        grow, beard = _hank_marks(body)
        # Off the shoulder: the keyboard ends that stick out left and right go (the hand will hold
        # it upright); the outline closes over the gap.
        for y in range(18, 32):
            for x in list(range(0, 10)) + list(range(27, fw)):
                body[y, x] = 0
        _reink(body)
        # The beard greys from tier 1 (grey-brown), silver from 2.
        ramp = GREY_BROWN if tier == 1 else SILVER
        for (x, y) in beard:
            lum = int(body[y, x, :3].astype(int).sum())
            body[y, x] = (*ramp[0 if lum > 230 else (1 if (x + y) % 2 else 2)], 255)
        # Glasses: the light lens pixels glint terminal-green.
        for x in range(9, 28):
            for y in (grow, grow + 1):
                r, g, b, a = (int(v) for v in body[y, x])
                if a and r + g + b > 560:
                    body[y, x] = (*GREEN[0 if tier >= 4 else 1], 255)
        back = Layer(W, H)
        front = Layer(W, H)
        # The long beard: from the jaw down. Full under the chin, a slow taper, wavy edges, strands;
        # from tier 3 the lower half drifts to his left ("in the wind") and the tip curls.
        if beard and tier >= 1:
            jx0 = min(p[0] for p in beard) + PAD_X
            jx1 = max(p[0] for p in beard) + PAD_X
            jy = max(p[1] for p in beard) + PAD_Y
            end = [jy + 3, PAD_Y + 34, PAD_Y + 41, PAD_Y + 48, PAD_Y + 55][tier - 1]
            bl = Layer(W, H)
            mid = (jx0 + jx1) / 2.0
            half0 = (jx1 - jx0) / 2.0 + 0.5
            wind = [0, 0, 2, 4, 7][tier - 1]
            ramp = GREY_BROWN if tier == 1 else SILVER
            for y in range(jy - 2, end + 1):
                t = (y - jy) / max(end - jy, 1)
                # Full for the first third, then a taper to a point.
                half = half0 * (1.0 if t < 0.25 else max(1.0 - (t - 0.25) / 0.75 * 0.9, 0.12))
                if tier == 1:
                    half = half0 * (1.0 - 0.5 * max(t, 0))
                c = mid + wind * max(t - 0.3, 0) ** 1.5 * 2.0
                wob = 1 if (y + k) % 4 == 0 else 0
                lo, hi = int(round(c - half)) + wob, int(round(c + half)) - (1 - wob)
                for x in range(lo, hi + 1):
                    if x - lo < max((hi - lo) // 3, 1):
                        shade = ramp[0]
                    elif hi - x < max((hi - lo) // 4, 1):
                        shade = ramp[2]
                    else:
                        shade = ramp[1]
                    # Strands: a darker pixel every third column, stepping with the rows.
                    if (x - lo + (y // 2)) % 3 == 0 and t > 0.05 and hi - lo > 2:
                        shade = ramp[2] if shade != ramp[2] else ramp[1]
                    bl.put(x, y, shade)
            # The curled tip (tiers 4-5): a hook back towards the middle.
            if tier >= 4:
                tx = int(round(mid + wind * max(1 - 0.3, 0) ** 1.5 * 2.0))
                for i in range(3 if tier == 4 else 4):
                    bl.put(tx - i, end + (1 if i else 0), ramp[1])
            bl.outline()
            over(front.a, bl.a)
            # The mouth stays visible: a dark line over the beard's top.
            mx0, mx1 = int(mid) - 2, int(mid) + 1
            for x in range(mx0, mx1 + 1):
                front.put(x, jy - 3, (110, 70, 64))
        # The staff: the keyboard upright in his right hand (frame-fixed x), a grey pole to the floor.
        sx = PAD_X + 30
        top = PAD_Y + 4 + dys[k] // 2
        st = Layer(W, H)
        glow = GREEN if tier >= 3 else KEYB
        st.line(sx + 1, top + 14, sx + 1, PAD_Y + h - 4, KEYB[1])
        st.line(sx + 2, top + 14, sx + 2, PAD_Y + h - 4, KEYB[2])
        for y in range(top, top + 15):
            for x in range(sx - 1, sx + 5):
                edge = x in (sx - 1, sx + 4) or y in (top, top + 14)
                key = (x + y) % 2 == 0 and not edge
                st.put(x, y, KEYB[0] if edge else (glow[1] if key and tier >= 3 else (KEYB[2] if key else KEYB[1])))
        st.outline()
        if tier >= 4:
            st.outline(GREEN[1], 150 if tier == 4 else 220)
        over(front.a, st.a)
        # His fist round the pole.
        fist = Layer(W, H)
        fist.stamp("""
.kkkk.
kssssk
ksSssk
.kkkk.""", sx - 2, PAD_Y + 36 + (1 if k == 2 else 0), {"k": INK, "s": SKIN_H, "S": (214, 150, 110)})
        over(front.a, fist.a)
        # Keycaps orbit round his middle: the back half behind him, the front half in front.
        n = [0, 2, 4, 6, 8][tier - 1]
        for i in range(n):
            ang = 2 * math.pi * i / n + k * (math.pi / 2 / max(n, 1)) + 0.3
            x = PAD_X + 18 + 21 * math.cos(ang) - 2
            y = PAD_Y + 38 + 7 * math.sin(ang) - 2
            kc = Layer(W, H)
            kc.stamp(KEYCAP, x, y, {"k": INK, "g": GREEN[1], "G": GREEN[0]})
            over(front.a if math.sin(ang) > 0 else back.a, kc.a)
        # A green glow at his feet (tier 5).
        if tier >= 5:
            for i in range(26):
                ang = 2 * math.pi * i / 26
                back.put(PAD_X + 18 + 15 * math.cos(ang), PAD_Y + h - 3 + 2.5 * math.sin(ang), GREEN[1], 170)
        out.append(compose(W, H, PAD_X, PAD_Y, body, back.a, front.a))
    return out


def _reink(f):
    """Ink every transparent pixel that touches a coloured (not ink) one: closes an outline after a cut."""
    # Only where a body pixel that is not ink touches: an existing outline needs no second one
    # (agy's review of #89: counting the ink too doubled Hank's whole outline).
    m = (f[..., 3] > 0) & (f[..., :3].astype(int).sum(2) >= 100)
    ring = np.zeros_like(m)
    ring[1:] |= m[:-1]
    ring[:-1] |= m[1:]
    ring[:, 1:] |= m[:, :-1]
    ring[:, :-1] |= m[:, 1:]
    ring &= f[..., 3] == 0
    f[ring] = (*INK, 255)


def vera(frames, fw, h, dys, tier):
    W, H = fw + 2 * PAD_X, h + PAD_Y
    lens = [BLUE[0], BLUE[0], BLUE[0], (210, 236, 255), (255, 255, 255)][tier - 1]
    out = []
    for k, f in enumerate(frames):
        dy = dys[k]
        body = f.copy()
        # The safety glasses leave her head: their grey and cream pixels in the hair band become hair.
        for y in range(5 + dy, 16 + dy):
            for x in range(10, fw):
                r, g, b, a = (int(v) for v in body[y, x])
                if not a or is_ink(body[y, x]):
                    continue
                greyish = abs(r - g) < 30 and abs(g - b) < 30 and r > 60
                cream = r > 200 and g > 170
                tan = r > 180 and 100 < g < 160 and b < 120
                if greyish or cream or tan:
                    body[y, x] = (*HAIR_V[1 if (x + y) % 3 else 2], 255)
                elif r < 50 and g < 50 and b < 60:
                    body[y, x] = (*HAIR_V[2], 255)
        # ...and sit over her eyes: two round lenses, a bridge.
        for x0 in (17, 24):
            ey = 17 + dy
            for (x, y, c) in [(x0 + i, ey, INK) for i in range(1, 5)] + [(x0 + i, ey + 5, INK) for i in range(1, 5)] + \
                    [(x0, ey + j, INK) for j in range(1, 5)] + [(x0 + 5, ey + j, INK) for j in range(1, 5)]:
                body[y, x] = (*c, 255)
            for x in range(x0 + 1, x0 + 5):
                for y in range(ey + 1, ey + 5):
                    body[y, x] = (*(lens if (x - x0 + y - ey) > 3 else (255, 255, 255) if (x - x0, y - ey) == (1, 1) else lens), 255)
            if tier <= 3:
                body[ey + 3, x0 + 3] = (*BLUE[1], 255)
                body[ey + 4, x0 + 4] = (*BLUE[1], 255)
        body[19 + dy, 23] = (*INK, 255)
        back = Layer(W, H)
        front = Layer(W, H)
        # Patch cables from the belt, fanning out behind her, a connector at each tip.
        n = [2, 4, 5, 6, 8][tier - 1]
        sway = [0, 1, 0, -1][k]
        fans = {2: [(-1, 40), (1, 40)], 4: [(-1, 25), (-1, 60), (1, 25), (1, 60)],
                5: [(-1, 20), (-1, 50), (-1, 80), (1, 30), (1, 65)],
                6: [(-1, 15), (-1, 45), (-1, 75), (1, 15), (1, 45), (1, 75)],
                8: [(-1, 8), (-1, 32), (-1, 56), (-1, 82), (1, 8), (1, 32), (1, 56), (1, 82)]}[n]
        cl = Layer(W, H)
        tips = []
        for i, (side, a) in enumerate(fans):
            sx0 = PAD_X + 20 + side * 7
            sy0 = PAD_Y + 43 + dy
            L = 16 + tier * 2
            rad = math.radians(a)
            ex = sx0 + side * L * math.cos(rad) + (sway if i % 2 else -sway)
            ey = sy0 - 6 - L * math.sin(rad)
            pts = []
            for t in np.linspace(0, 1, 14):
                # out first, then up: a quadratic curve through a control point beside the hip.
                cx, cy = sx0 + side * (L * math.cos(rad) * 0.8 + 3), sy0 - L * math.sin(rad) * 0.15
                x = (1 - t) ** 2 * sx0 + 2 * (1 - t) * t * cx + t * t * ex
                y = (1 - t) ** 2 * sy0 + 2 * (1 - t) * t * cy + t * t * ey
                pts.append((x, y))
            # Two pixels thick: the cable's lit side and its shade.
            cl.path([(x + side, y) for x, y in pts], BLUE[2] if tier < 5 else BLUE[1])
            cl.path(pts, BLUE[1] if tier < 5 else BLUE[0])
            tips.append((ex + (side if side > 0 else 0), ey))
        cl.outline()
        for ex, ey in tips:
            cl.stamp(CONNECTOR, ex - 1, ey - 3, {"k": INK, "c": BLUE[0] if tier < 4 else (255, 255, 255), "w": (236, 244, 255)})
        over(back.a, cl.a)
        # Link lights on the sleeves (tier 3+), blinking by frame.
        if tier >= 3:
            for i, (x, y) in enumerate([(12, 37), (13, 40), (29, 37), (28, 40)]):
                if (i + k) % 2 == 0 or tier >= 5:
                    front.put(PAD_X + x, PAD_Y + y + dy, GREEN[1] if i % 2 == 0 else AMBER)
        # A ring of link lights at her feet (tier 4+).
        if tier >= 4:
            for i in range(20):
                ang = 2 * math.pi * i / 20
                if (i + k) % (2 if tier == 4 else 1) == 0:
                    lay = front if math.sin(ang) > 0 else back
                    lay.put(PAD_X + 20 + 16 * math.cos(ang), PAD_Y + h - 3 + 3 * math.sin(ang), GREEN[1] if i % 3 else AMBER)
        out.append(compose(W, H, PAD_X, PAD_Y, body, back.a, front.a))
    return out


## Tiers 4 and 5: [colour, alpha] of the rim round the body (set by build per form and tier).
RIM_NOW = []


def compose(W, H, px, py, body, back, front):
    canvas = np.zeros((H, W, 4), np.uint8)
    over(canvas, back)
    b = np.zeros((H, W, 4), np.uint8)
    b[py:py + body.shape[0], px:px + body.shape[1]] = body
    if RIM_NOW:
        b = rim(b, RIM_NOW[0], RIM_NOW[1])
    over(canvas, b)
    over(canvas, front)
    return canvas


FORMS = {"eerstelijns": mike, "hotdesker": jonathan, "sysadmin": hank, "vera": vera}


def build() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    sheets = {}
    for cid, src in SOURCES.items():
        frames, fw, h, dys = load(src)
        sheets[cid] = [Image.fromarray(frames[0], "RGBA")]
        for tier in range(1, 6):
            RIM_NOW[:] = [RIM[cid], 150 if tier == 4 else 230] if tier >= 4 else []
            fr = FORMS[cid](frames, fw, h, dys, tier)
            strip = np.concatenate(fr, axis=1)
            img = Image.fromarray(strip, "RGBA")
            img.save(OUT / f"{cid}-{tier}.png", optimize=True)
            sheets[cid].append(Image.fromarray(fr[0], "RGBA"))
        print("wrote", cid, "tiers 1-5", sheets[cid][1].size)
    return sheets


def preview(sheets: dict) -> None:
    S = 3
    cw = max(im.width for row in sheets.values() for im in row)
    ch = max(im.height for row in sheets.values() for im in row)
    c = Image.new("RGBA", ((cw + 4) * S * 6, (ch + 4) * S * 4), (52, 56, 72, 255))
    for r, cid in enumerate(SOURCES):
        for i, im in enumerate(sheets[cid]):
            x = i * (cw + 4) * S + (cw - im.width) // 2 * S
            y = r * (ch + 4) * S + (ch - im.height) * S
            c.alpha_composite(im.resize((im.width * S, im.height * S), Image.NEAREST), (x, y))
    DOCS.mkdir(parents=True, exist_ok=True)
    c.save(DOCS / "senior-tiers.png", optimize=True)
    print("wrote", DOCS / "senior-tiers.png", c.size)


PIN = """
...kkkkk....
..kyyyYYk...
.kyswwyYYk..
.kysttsyYk..
.kystttsYk..
.kyysttyYk..
..kyyyYYk...
...kkkkk....
...kRk.kRk..
..kRRk.kRRk.
..kRk...kRk.
..kk.....kk.
............"""


def pin_icon() -> None:
    """The Twenty-Year Service Pin's icon (12x13, the item icons' size): a gold enamel pin with a
    teal centre on a red ribbon. Drawn here on the grid; no text."""
    lay = Layer(12, 13)
    lay.stamp(PIN, 0, 0, {"k": INK, "y": (235, 202, 66), "Y": (189, 148, 32), "s": (250, 236, 120),
                          "w": (255, 255, 255), "t": (64, 196, 178), "R": (179, 40, 48)})
    Image.fromarray(lay.a, "RGBA").save(REPO / "themes/b_helpdesk/props/icon-dienstjarenspeld.png", optimize=True)
    print("wrote icon-dienstjarenspeld.png")


if __name__ == "__main__":
    pin_icon()
    preview(build())
