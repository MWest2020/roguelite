#!/usr/bin/env python3
"""One palette and one skin ramp per figure, across all its sheets: the check.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/figures/drift.py [id ...] [-v]

A figure's reference frames are its ready stance (clips.idle's first column) in the three rows of its main sheet. Their
colours, grouped into material classes, are the figure's own set:
  skin      the reference's colours on the palette's skin ramps (palette.json names them skin_light / skin_dark)
  hair      the class that lies mostly above the neck in the reference
  garment   every other class: colours of one hue family (or the greys), named after its commonest colour
  prop      colours the stance does not show but the figure carries or throws in some drawing (a mug, a keyboard, the
            sole of a shoe): fixes/<id>.json "drift": {"props": ["#RRGGBB", ...]}; "also": {"#RRGGBB": "#class colour"}
            puts one more shade in a class (a shadow tone the stance happens not to show); "tone_ok": [[row, column], ...] frames
            whose face was looked at and matches (brown hair in the skin ramps tipping the measure; [row, column, "moves"] for a
            frame of the moves sheet only); "low": [[row, column], ...]
            names main-sheet frames in which a hand comes down to the shins (a fist towards the viewer): no legs check
Ink, the cyan of what possesses and the glow are nobody's material and are not counted.

Every drawn frame of the main sheet and of a boss's moves sheet is then compared, per row, with that set:
  out       the share of its pixels in colours outside the figure's own set            (flag above OUT_MAX)
  skin      the share of its skin-ramp pixels in tones the reference skin does not have (flag above SKIN_MAX, when
            the frame has at least SKIN_MIN such pixels)
  tone      side and front rows: how far the lit skin's lightness (the mean L* of the lightest LIT part of the skin in
            the frame's upper HEAD_PART: the face) is from that of the same row's reference frame (flag above TONE_MAX,
            when both have at least TONE_MIN skin pixels there): a face that turns orange between two drawings
  legs      in the lowest LEG_BAND of a frame that stands (as tall as the stance, feet on the floor): the share of
            pixels whose colour is further than LEG_DE (CIE76) from every colour of the reference frames' own lowest
            band: legs that turn yellow, hair colours on a shin                             (flag above LEG_MAX)
The freed / down columns are another drawing of the figure (the colleague without what possesses) and are skipped.
It prints one line per figure and one per flagged frame, and exits 1 when any frame is flagged. `build.py --check`
runs it after the build."""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
OUT = ROOT / "themes" / "b_helpdesk" / "stylea"
INK = (0x14, 0x12, 0x1C)
CYAN = [(0x2D, 0xE2, 0xC4), (0xA8, 0xF0, 0xFF), (0x00, 0xE5, 0xFF), (0x12, 0xA5, 0xB0)]
OUT_MAX = 0.03
SKIN_MAX, SKIN_MIN = 0.12, 8
TONE_MAX, TONE_MIN, HEAD_PART, LIT = 4.0, 24, 0.45, 0.4
LEG_BAND, LEG_MAX, LEG_DE = 0.22, 0.18, 16.0
HUE_STEP, GREY = 32.0, 9.0


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def name(c):
    return "#%02X%02X%02X" % tuple(int(v) for v in c)


def lab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def skin_ramps():
    d = json.loads((HERE.parent / "palette.json").read_text())
    return {hx(c) for c, n in zip(d["colors"], d["names"]) if n.startswith("skin_")}


def counts(cell):
    """colour -> pixels of a cell, without ink and the glow."""
    a = cell[..., 3] > 0
    cs, n = np.unique(cell[a][:, :3], axis=0, return_counts=True)
    return {tuple(int(v) for v in c): int(k) for c, k in zip(cs, n) if tuple(c) != INK and tuple(c) not in CYAN}


def neck_row(a):
    rows = np.where(a.any(1))[0]
    top, h = rows.min(), rows.max() - rows.min() + 1
    lo, hi = top + int(h * 0.28), top + int(h * 0.58)
    w = a[lo:hi].sum(1).astype(float)
    return lo + int(np.where(w <= w.min() + 0.5)[0].max())


def classes(refs, skin_all, also):
    """The reference frames' colours in material classes: {colour: class name}."""
    total, above = {}, {}
    for cell in refs:
        a = cell[..., 3] > 0
        nr = neck_row(a)
        for c, k in counts(cell).items():
            total[c] = total.get(c, 0) + k
        for c, k in counts(cell[:nr]).items():
            above[c] = above.get(c, 0) + k
    own = {c for c, k in total.items() if k >= 2}
    cls = {c: "skin" for c in own if c in skin_all}
    rest = sorted((c for c in own if c not in cls), key=lambda c: -total[c])
    groups = []          # [colours], the commonest first
    for c in rest:
        L, A, B = lab(np.array(c, np.uint8))
        ch, hue = float(np.hypot(A, B)), float(np.degrees(np.arctan2(B, A)))
        for g in groups:
            L0, A0, B0 = lab(np.array(g[0], np.uint8))
            ch0, hue0 = float(np.hypot(A0, B0)), float(np.degrees(np.arctan2(B0, A0)))
            if (ch < GREY and ch0 < GREY) or (ch >= GREY and ch0 >= GREY and abs((hue - hue0 + 180) % 360 - 180) < HUE_STEP):
                g.append(c)
                break
        else:
            groups.append([c])
    hair_done = False
    for g in groups:
        n, up = sum(total[c] for c in g), sum(above.get(c, 0) for c in g)
        label = "garment " + name(g[0])
        if not hair_done and up > 0.6 * n:
            label, hair_done = "hair " + name(g[0]), True
        for c in g:
            cls[c] = label
    for c, to in also.items():
        cls[hx(c)] = cls.get(hx(to), "skin" if hx(to) in skin_all else "garment " + to)
    return cls


def frames_of(fid, m):
    """(sheet name, row, column, cell) of every drawn frame; and the reference frames."""
    def cut(path, cell):
        px = np.asarray(Image.open(OUT / path).convert("RGBA"))
        cw, ch = cell
        return px, cw, ch, px.shape[1] // cw
    px, cw, ch, n = cut(m["sheet"], m["cell"])
    skip = set(m["clips"].get("freed", []) + m["clips"].get("down", []))
    out = [("main", r, c, px[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]) for r in range(3) for c in range(n) if c not in skip]
    refs = [px[r * ch:(r + 1) * ch, m["clips"]["idle"][0] * cw:(m["clips"]["idle"][0] + 1) * cw] for r in range(3)]
    seen = set()
    for mv in m.get("moves", {}).values():
        if mv["sheet"] in seen:
            continue
        seen.add(mv["sheet"])
        px, cw, ch, n = cut(mv["sheet"], mv["cell"])
        out += [("moves", r, c, px[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]) for r in range(3) for c in range(n)]
    return [f for f in out if (f[3][..., 3] > 0).any()], refs


def check(fid, m, verbose=False):
    fxp = HERE / "fixes" / f"{fid}.json"
    cfg = (json.loads(fxp.read_text()) if fxp.exists() else {}).get("drift", {})
    skin_all = skin_ramps()
    frames, refs = frames_of(fid, m)
    cls = classes(refs, skin_all, cfg.get("also", {}))
    props = {hx(c) for c in cfg.get("props", [])}
    # (what fixes name as a prop is never skin, though it shares a colour with the skin ramps: a white sign)
    skin_all = {c for c in skin_all if c not in props}
    own = set(cls) | props
    ref_skin = {c for c, k in cls.items() if k == "skin"}
    L = {c: float(lab(np.array(c, np.uint8))[0]) for c in skin_all}

    def tone(cell):
        # (the face: the skin in the upper HEAD_PART of what is drawn)
        rows = np.where((cell[..., 3] > 0).any(1))[0]
        cn = counts(cell[rows.min():rows.min() + max(int((rows.max() - rows.min() + 1) * HEAD_PART), 1)])
        n = sum(k for c, k in cn.items() if c in skin_all)
        # (the lit skin: the lightest LIT part of it; a mouth or a shadow that a pose opens does not count)
        left, tot = LIT * n, 0.0
        for c in sorted((c for c in cn if c in skin_all), key=lambda c: -L[c]):
            take = min(cn[c], left)
            tot, left = tot + L[c] * take, left - take
        return (tot / (LIT * n), n) if n else (0.0, 0)
    ref_tones = [tone(c) for c in refs]          # (per row: a back view shows other skin than a face)

    def band(cell):
        a = cell[..., 3] > 0
        rows = np.where(a.any(1))[0]
        return cell[rows.max() + 1 - max(int((rows.max() - rows.min() + 1) * LEG_BAND), 1):rows.max() + 1], rows
    ref_legs = set()
    for c in refs:
        cn = counts(band(c)[0])
        ref_legs |= {k for k, v in cn.items() if v >= 0.02 * sum(cn.values())}
    leg_lab = lab(np.array(sorted(ref_legs), np.uint8))

    def far(k):
        return k not in props and float(np.sqrt(((lab(np.array(k, np.uint8)) - leg_lab) ** 2).sum(-1)).min()) > LEG_DE
    stand = int(np.median([np.ptp(np.where((c[..., 3] > 0).any(1))[0]) + 1 for c in refs]))
    flags = []
    for sheet, r, c, cell in frames:
        cn = counts(cell)
        n = sum(cn.values())
        if n < 20:
            continue
        why = []
        foreign = {k: v for k, v in cn.items() if k not in own}
        if sum(foreign.values()) > OUT_MAX * n:
            why.append("out %.0f%% %s" % (100.0 * sum(foreign.values()) / n, " ".join("%s:%d" % (name(k), v) for k, v in sorted(foreign.items(), key=lambda kv: -kv[1])[:5])))
        sk = {k: v for k, v in cn.items() if k in skin_all}
        bad = {k: v for k, v in sk.items() if k not in ref_skin}
        if sum(sk.values()) >= SKIN_MIN and sum(bad.values()) > SKIN_MAX * sum(sk.values()):
            why.append("skin %.0f%% %s" % (100.0 * sum(bad.values()) / sum(sk.values()), " ".join("%s:%d" % (name(k), v) for k, v in sorted(bad.items(), key=lambda kv: -kv[1])[:4])))
        t, tn = tone(cell)
        if [r, c] not in cfg.get("tone_ok", []) and [r, c, sheet] not in cfg.get("tone_ok", []) and r < 2 and ref_tones[r][1] >= TONE_MIN and tn >= TONE_MIN and abs(t - ref_tones[r][0]) > TONE_MAX:
            why.append("tone %+.0f L (%.0f against the stance's %.0f)" % (t - ref_tones[r][0], t, ref_tones[r][0]))
        legs, rows = band(cell)
        if [r, c] not in cfg.get("low", []) and sheet == "main" and rows.max() >= cell.shape[0] - 3 and abs(rows.max() - rows.min() + 1 - stand) <= 5:
            ln = counts(legs)
            odd = {k: v for k, v in ln.items() if far(k)}
            if ln and sum(odd.values()) > LEG_MAX * sum(ln.values()):
                why.append("legs %.0f%% %s" % (100.0 * sum(odd.values()) / sum(ln.values()), " ".join("%s:%d" % (name(k), v) for k, v in sorted(odd.items(), key=lambda kv: -kv[1])[:4])))
        if why:
            flags.append((sheet, "sdu"[r], c, "; ".join(why)))
    kinds = {}
    for c, k in cls.items():
        kinds.setdefault(k, []).append(name(c))
    print("%-13s %3d frames, %2d flagged   classes: %s%s" % (fid, len(frames), len(flags), ", ".join("%s (%d)" % (k, len(v)) for k, v in sorted(kinds.items())), ", props (%d)" % len(props) if props else ""))
    if verbose:
        for k, v in sorted(kinds.items()):
            print("      %s: %s" % (k, " ".join(sorted(v))))
    for sheet, r, c, why in flags:
        print("   DRIFT %-5s row %s column %2d: %s" % (sheet, r, c, why))
    return len(flags)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    meta = json.loads((OUT / "figures.json").read_text())["figures"]
    bad = sum(check(fid, meta[fid], "-v" in sys.argv) for fid in (args or meta))
    print("drift: %d frame(s) flagged" % bad if bad else "drift: clean")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
