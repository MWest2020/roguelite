#!/usr/bin/env python3
"""v0.17 the worn pieces re-seated on the style-A players (art/v017/players.py).

28 Dec 2026: the player walks in eight frames (six since anim pass round 5); every strip is now
ten frames, the eight walk frames and the idle's two breath poses (8-9), each re-seated from the
old frame of the same moment (OLD_OF) onto the new frame's anchors; a hand keeps its piece through the swing (by identity, not
by which side it is on), and a piece in the far hand is cut behind the body while that arm is back.

The 105 wear strips (themes/b_helpdesk/wear/) were drawn on the v0.15q chibi figures (one frame
geometry for all four: a 28 px front-facing head on rows 16-42, the hands on rows 44-46). The new
figures are 3/4 view, the head 23-24 px wide on rows 9-30, the hands on rows 33-40, and each
character stands its own way. This script moves every piece, frame by frame, from where it sat on
the old figure to the same place on the new one, by its zone (theme.json `wear_zones`):

  head_top   x scaled from the old head's width to the new one's, y moved with the head's top
  ears/mouth the old head box mapped onto the new one (both axes)
  eyes       x through the two eye centres, y with the eyes
  neck/torso the old torso box mapped onto the new one; the torso patterns (`wear_variants`) are
             sampled into each figure's own shirt pixels again
  hands      moved with the hand (right_hand: the hand on the viewer's right, left_hand: the left)
  feet       each half with its foot (a board, castors, a wheel: as one piece with both feet)
  back, m_*  x with the torso, y from the head's top to the hips (m_halo, m_eye3 with the head's
             top; m_shadow stays on the floor)

It reads the pieces as they were before the move from git (SRC_COMMIT), so a re-run starts from
the same pixels. Output: wear/<key>-<character id>.png for every piece and character (theme.json
`wear_variants`, written by --theme), and wear/<key>.png as the fallback (Mike's). The mutations
(m_*) stay one strip each (their blink frames swap by the base path), fitted to Mike's figure: the
four figures' heads and torsos lie within a pixel or two. Mike's own headset is drawn on his
figure, so his variant of the headset piece is empty.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/wear_remap.py [--theme] [--sheet]
"""
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
THEME = REPO / "themes" / "b_helpdesk"
WEAR = THEME / "wear"
SRC_COMMIT = "703b0db"
sys.path.insert(0, str(REPO / "art" / "chibi-v15q"))

FW, FH = 40, 61
CHARS = ["eerstelijns", "hotdesker", "sysadmin", "vera"]
UNDER_FEET = {"board", "castors", "wobblewheel"}
HEAD_TOP_M = {"m_halo", "m_eye3"}
FLOOR_M = {"m_shadow"}


def git_png(rel):
    raw = subprocess.run(["git", "-C", str(REPO), "show", f"{SRC_COMMIT}:themes/b_helpdesk/{rel}"],
                         capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(raw)).convert("RGBA")).copy()


def old_anchors():
    """The chibi figure's anchors per character and walk frame (replicates chibi build.figure())."""
    import build as B
    import figures as F
    out = {}
    for cid, (strip, head, body, arm_spec, *_r) in F.CHARACTERS.items():
        fr = []
        for k in range(4):
            up = 1 if k in (1, 3) else 0
            swing = [1, 0, -1, 0][k]
            lh = len(F.LEGS[k]) + up
            brows = B.parse(body)
            bt = B.FEET - lh - len(brows)
            hrows = B.parse(head)
            htop = bt + 1 - len(hrows)
            arm = B.arm(arm_spec)
            rows_s = [i for i, r in enumerate(arm) if "s" in r]
            hy = (rows_s[0] + rows_s[-1]) / 2
            fr.append(dict(
                head=[6, htop - 1, 33, htop + len(hrows)],
                eyes=[[7 + c + 1, htop + F.EYE_ROW + 1.5] for c in F.EYE_COLS],
                hand_l=[10, bt + 1 + max(swing, 0) + hy],      # the viewer's left
                hand_r=[29, bt + 1 + max(-swing, 0) + hy],     # the viewer's right
                torso=[12, bt, 12 + len(brows[0]) - 1, bt + len(brows) - 1],
                feet=[[15, 55.5 - (1 if k == 0 else 0)], [24, 55.5 - (1 if k == 2 else 0)]]))
        out[cid] = fr
    return out


# 28 Dec 2026: the player's walk is eight frames (contact, down, passing, up, twice; six since anim
# pass round 5); a worn piece has those eight and the idle's two breath poses (frames 8-9;
# game/main.gd IDLE_WEAR). Each new frame takes its pixels from the old chibi frame of the same
# moment (OLD_OF: the chibi's four were a contact and a raised step per leg) and its place from the
# new figure's own anchors.
WALK_N = 8
OLD_OF = [0, 0, 1, 1, 2, 2, 3, 3, 0, 1]
FRAMES = len(OLD_OF)


def new_anchors():
    a = json.loads((HERE / "players-anchors.json").read_text())["characters"]
    out = {}
    for cid, c in a.items():
        fr = []
        for f in list(c["walk"]) + [c["idle"][0], c["idle"][1]]:
            # (round 5: a hand keeps its piece through the swing: the near hand (the character's
            # right, the image's left at rest) takes what the old figure held on the viewer's left,
            # whichever side of the body it swings to; sorting by x swapped them mid-stride)
            feet = sorted([f["feet"]["near"]["box"], f["feet"]["far"]["box"]], key=lambda b: b[0])
            fr.append(dict(head=f["head"], eyes=sorted(f["eyes"], key=lambda p: p[0]), hand_l=f["hand_r"], hand_r=f["hand_l"],
                           hand_r_behind=bool(f.get("hand_l_behind", False)),
                           torso=f["torso"], feet=[[(b[0] + b[2]) / 2, (b[1] + b[3]) / 2 + 0.5] for b in feet]))
        out[cid] = dict(frames=fr, shirt=[tuple(int(c["shirt"][k][i:i + 2], 16) for i in (1, 3, 5)) for k in ("dark", "base", "light")])
    return out


def lin(o0, o1, n0, n1):
    """The inverse of the map that takes [o0, o1] onto [n0, n1]: new coordinate -> old."""
    s = (o1 - o0) / max(n1 - n0, 1e-6)
    return lambda v: o0 + (v - n0) * s


def mapper(zone, key, o, n):
    """(fx, fy): new frame coordinates -> old, for one frame, or None to keep the piece where it is."""
    oh, nh = o["head"], n["head"]
    ot, nt = o["torso"], n["torso"]
    if key in FLOOR_M:
        return None
    if zone == "head_top" or key in HEAD_TOP_M:
        dy = oh[1] - nh[1]
        return lin(oh[0], oh[2], nh[0], nh[2]), (lambda y: y + dy)
    if zone in ("ears", "mouth"):
        return lin(oh[0], oh[2], nh[0], nh[2]), lin(oh[1], oh[3], nh[1], nh[3])
    if zone == "eyes":
        dy = o["eyes"][0][1] - n["eyes"][0][1]
        return lin(o["eyes"][0][0], o["eyes"][1][0], n["eyes"][0][0], n["eyes"][1][0]), (lambda y: y + dy)
    if zone in ("neck", "torso"):
        return lin(ot[0], ot[2], nt[0], nt[2]), lin(ot[1], ot[3], nt[1], nt[3])
    if zone in ("right_hand", "left_hand"):
        h = "hand_r" if zone == "right_hand" else "hand_l"
        dx, dy = o[h][0] - n[h][0], o[h][1] - n[h][1]
        return (lambda x: x + dx), (lambda y: y + dy)
    if zone == "feet":
        if key in UNDER_FEET:
            dx = sum(p[0] for p in o["feet"]) / 2 - sum(p[0] for p in n["feet"]) / 2
            dy = sum(p[1] for p in o["feet"]) / 2 - sum(p[1] for p in n["feet"]) / 2
            return (lambda x: x + dx), (lambda y: y + dy)
        return "feet"
    # back pieces and the other mutations: x with the torso's centre, y from the head's top to the
    # torso's bottom (a pack that rises over the head stays on the head, the bottom on the hips).
    dx = (ot[0] + ot[2]) / 2 - (nt[0] + nt[2]) / 2
    return (lambda x: x + dx), lin(oh[1], ot[3], nh[1], nt[3])


def remap_frame(src, m, o, n, pad, top):
    """One frame. src: the old frame (strip coordinates); pad/top: the strip's offset of the
    player's frame (x + pad, y + top)."""
    h, w = src.shape[:2]
    if m is None:
        return src.copy()
    out = np.zeros_like(src)
    ys, xs = np.mgrid[0:h, 0:w]
    px, py = xs - pad, ys - top                          # in the player's frame
    if m == "feet":
        # each half of the old strip with its foot (the viewer's left half with the left foot)
        sx = np.empty(px.shape, float)
        sy = np.empty(py.shape, float)
        mid_n = (n["feet"][0][0] + n["feet"][1][0]) / 2
        for i in (0, 1):
            sel = (px < mid_n) if i == 0 else (px >= mid_n)
            sx[sel] = px[sel] + o["feet"][i][0] - n["feet"][i][0]
            sy[sel] = py[sel] + o["feet"][i][1] - n["feet"][i][1]
        # a pixel may only come from its own half of the old strip
        mid_o = (o["feet"][0][0] + o["feet"][1][0]) / 2
        ok_half = np.where(px < mid_n, sx < mid_o, sx >= mid_o)
    else:
        fx, fy = m
        sx, sy = fx(px.astype(float)), fy(py.astype(float))
        ok_half = np.ones(px.shape, bool)
    ix = np.floor(sx + 0.5).astype(int) + pad
    iy = np.floor(sy + 0.5).astype(int) + top
    ok = ok_half & (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h)
    out[ok] = src[iy[ok], ix[ok]]
    return out


def shirt_mask(fig, shirt, box):
    """The new figure's shirt pixels: near one of its three tones, inside the torso box (+1)."""
    rgb = fig[..., :3].astype(int)
    d = np.min([np.abs(rgb - np.array(c)).sum(-1) for c in shirt], axis=0)
    m = (d <= 40) & (fig[..., 3] > 0)
    # round 5: never on the figure's edge pixels (next to transparent or to ink), so a pattern
    # stays inside the shirt's outline
    solid = fig[..., 3] > 0
    ink = solid & (fig[..., :3].astype(int).sum(-1) < 110)
    bad = ~solid | ink
    near = np.zeros_like(bad)
    near[1:] |= bad[:-1]; near[:-1] |= bad[1:]; near[:, 1:] |= bad[:, :-1]; near[:, :-1] |= bad[:, 1:]
    m &= ~near
    keep = np.zeros_like(m)
    keep[max(box[1] - 1, 0):box[3] + 2, max(box[0] - 1, 0):box[2] + 2] = True
    return m & keep


def pour(src_frame, mask, o, n, pad, top):
    """A torso pattern into the new shirt: every shirt pixel takes the old pattern's pixel at the
    mapped place, or the nearest pattern pixel when that falls outside the old shirt."""
    ot, nt = o["torso"], n["torso"]
    fx, fy = lin(ot[0], ot[2], nt[0], nt[2]), lin(ot[1], ot[3], nt[1], nt[3])
    out = np.zeros_like(src_frame)
    have = src_frame[..., 3] > 0
    hy, hx = np.nonzero(have)
    if not len(hy):
        return out
    for y, x in zip(*np.nonzero(mask)):
        sx, sy = fx(float(x)) + pad, fy(float(y)) + top
        ix, iy = int(np.floor(sx + 0.5)), int(np.floor(sy + 0.5))
        if 0 <= iy < src_frame.shape[0] and 0 <= ix < src_frame.shape[1] and have[iy, ix]:
            out[y + top, x + pad] = src_frame[iy, ix]
        else:
            k = np.argmin((hy - sy) ** 2 + (hx - sx) ** 2)
            out[y + top, x + pad] = src_frame[hy[k], hx[k]]
    return out


def main():
    theme = json.loads((THEME / "theme.json").read_text())
    wear = {k: v for k, v in theme["wear"].items() if not k.startswith("_")}
    zones = {k: v for k, v in theme["wear_zones"].items() if not k.startswith("_")}
    below = theme.get("wear_below", {})
    # the pieces' own per-character strips as they were at SRC_COMMIT (a re-run reads the same)
    src_theme = json.loads(subprocess.run(["git", "-C", str(REPO), "show", f"{SRC_COMMIT}:themes/b_helpdesk/theme.json"],
                                          capture_output=True, check=True).stdout)
    variants = {k: v for k, v in src_theme["wear_variants"].items() if not k.startswith("_")}
    blink = {k: v for k, v in theme["blink"].items() if not k.startswith("_") and k.startswith("wear/")}
    OLD, NEW = old_anchors(), new_anchors()
    figs = {}
    for cid in CHARS:
        strip = {"eerstelijns": "speler", "hotdesker": "speler-snel", "sysadmin": "speler-zwaar", "vera": "speler-vera"}[cid]
        walk_ = np.asarray(Image.open(THEME / "characters" / f"{strip}.png").convert("RGBA"))
        idle_ = np.asarray(Image.open(THEME / "characters" / f"{strip}-idle.png").convert("RGBA"))
        figs[cid] = np.concatenate([walk_[:, :WALK_N * FW], idle_[:, :2 * FW]], 1)      # the figure under frames 0-9
    new_variants = {}
    written = 0
    for key, rel in wear.items():
        zone = zones.get(key, "m")
        alts = [rel] + list(blink.get(rel, {}).values())
        per_char = not key.startswith("m_")
        for alt in alts:
            for cid in (CHARS if per_char else ["eerstelijns"]):
                src_rel = variants.get(key, {}).get(cid, alt) if alt == rel else alt
                src = git_png(src_rel)
                fh, sw = src.shape[0], src.shape[1] // 4
                pad, top = (sw - FW) // 2, fh - int(below.get(key, 0)) - FH
                frames = []
                for j in range(FRAMES):
                    k = OLD_OF[j]
                    s = src[:, k * sw:(k + 1) * sw]
                    o, n = OLD[cid][k], NEW[cid]["frames"][j]
                    if zone == "torso" and key in variants:
                        fig = figs[cid][:, j * FW:(j + 1) * FW]
                        frames.append(pour(s, shirt_mask(fig, NEW[cid]["shirt"], n["torso"]), o, n, pad, top))
                    elif key == "headset" and cid == "eerstelijns":
                        frames.append(np.zeros_like(s))      # Mike's own headset is on his figure
                    else:
                        fr_ = remap_frame(s, mapper(zone, key, o, n), o, n, pad, top)
                        # (round 5: while the far arm swings back behind the body, what its hand
                        # holds is behind the body too: cut where the figure is. In the eight-frame
                        # walk that arm hangs from behind the chest; players.py says for which
                        # frames it is on the back half of its swing (three in a row for Mike, Hank
                        # and Vera, none for Jonathan's cup arm), so no piece blinks for one frame)
                        if zone == "right_hand" and n["hand_r_behind"]:
                            fig = figs[cid][:, j * FW:(j + 1) * FW]
                            body = np.zeros(fr_.shape[:2], bool)
                            body[top:top + FH, pad:pad + FW] = fig[..., 3] > 0
                            fr_[body] = 0
                        frames.append(fr_)
                img = Image.fromarray(np.concatenate(frames, 1), "RGBA")
                base = Path(alt).stem
                if per_char:
                    img.save(WEAR / f"{key_file(base, key)}-{cid}.png", optimize=True)
                    new_variants.setdefault(key, {})[cid] = f"wear/{key_file(base, key)}-{cid}.png"
                    written += 1
                fallback = "hotdesker" if key == "headset" else "eerstelijns"
                if cid == fallback or not per_char:
                    img.save(WEAR / f"{base}.png", optimize=True)
                    written += 1
    print("wrote", written, "strips")
    if "--theme" in sys.argv:
        txt = (THEME / "theme.json").read_text()
        start = txt.index('"wear_variants": {')
        end = txt.index("\n  },", start) + 5
        lines = ['"wear_variants": {']
        body = [f'    "{k}": ' + json.dumps(v, ensure_ascii=False) for k, v in new_variants.items()]
        # (the doc sits beside the block as "_doc_wear_v17": code iterates wear_variants' values)
        doc_v17 = (
            "v0.17 (round 4: the players redrawn in style A, art/v017/players.py): every worn piece "
            "re-seated per character on the new figures by art/v017/wear_remap.py (zone by zone, from "
            "players-anchors.json); the plain wear/<key>.png is Mike's fit and the fallback.")
        lines.append(",\n".join(body))
        lines.append("  },")
        txt = txt[:start] + "\n".join(lines) + txt[end:]
        (THEME / "theme.json").write_text(txt)
        print("theme.json wear_variants:", len(new_variants), "keys")
    if "--sheet" in sys.argv:
        sheet(wear, zones, new_variants, figs)


def key_file(base, key):
    """The variant file's stem: the base strip's stem (a blink frame keeps its own: m-eye3-blink)."""
    return base


def sheet(wear, zones, new_variants, figs):
    """docs/images/v0.17/wear-v17.png: every piece on the four figures (walk frame 0), at 3x."""
    keys = [k for k in wear if not k.startswith("m_")] + [k for k in wear if k.startswith("m_")]
    behind = set(json.loads((THEME / "theme.json").read_text()).get("wear_behind", []))
    below = json.loads((THEME / "theme.json").read_text()).get("wear_below", {})
    S, CW, CH = 3, 88, 100
    cols = 4
    rows = (len(keys) + cols - 1) // cols
    W = cols * (CW * 4 + 6) * S
    im = Image.new("RGB", (W, rows * CH * S), (27, 31, 46))
    d = ImageDraw.Draw(im)
    for i, key in enumerate(keys):
        gx, gy = (i % cols) * (CW * 4 + 6) * S, (i // cols) * CH * S
        d.text((gx + 4, gy + 2), key, fill=(230, 230, 240))
        for j, cid in enumerate(CHARS):
            rel = new_variants.get(key, {}).get(cid, wear[key])
            w = Image.open(THEME / rel).convert("RGBA")
            sw = w.width // FRAMES
            wf = w.crop((0, 0, sw, w.height))
            fig = Image.fromarray(figs[cid][:, :FW].copy(), "RGBA")
            cell = Image.new("RGBA", (CW, CH), (27, 31, 46, 255))
            fx, fy = (CW - FW) // 2, CH - FH - 12
            wx, wy = fx - (sw - FW) // 2, fy + FH + int(below.get(key, 0)) - w.height
            if key in behind:
                cell.alpha_composite(wf, (wx, wy))
                cell.alpha_composite(fig, (fx, fy))
            else:
                cell.alpha_composite(fig, (fx, fy))
                cell.alpha_composite(wf, (wx, wy))
            cell = cell.resize((CW * S, CH * S), Image.NEAREST)
            im.paste(cell.convert("RGB"), (gx + j * CW * S, gy + 12))
    out = REPO / "docs" / "images" / "v0.17" / "wear-v17.png"
    im.save(out, optimize=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
