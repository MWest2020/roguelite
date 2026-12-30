#!/usr/bin/env python3
"""Style A's other drawings of a figure (phase 2), made by rule from its finished sheets: a figure's
`skins` in stylea/figures.json, the same layout as its own sheet (game/stylea/figures.gd picks one).

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/figures/skins.py [id ...]

Run it after build.py (build.py writes a figure's entry anew and calls this at its end).

- `c1`, corruption stage 1 ("subtle", floor 4; floors.json `corruption`): the skin goes a sickly
  grey-beige, one ramp step for one ramp step (SICK), on every sheet of the figure (main, glow
  untouched, moves). Floor 4's own types and every colleague with a stage-1 sprite in the game
  (enemies.json `variants` "1") get it; `variants` {"1": "c1"} says so.
- a boss's late phase (enemies.json `phase_sprite`, under `below` of its hit points): a skin named
  in PHASE, its colours mapped as written there (Purpose's rainbow scarf goes grey).
Only palette colours are used (a map from palette colour to palette colour), so the sheets stay on
the palette with alpha 0 or 255.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
OUT = ROOT / "themes" / "b_helpdesk" / "stylea"
ENEMIES = ROOT / "themes" / "b_helpdesk" / "enemies.json"

# The two skin ramps of the palette (art/stylea/palette.py) and the colours the figures' faces
# came out in, each to a greyer, paler tone of the palette: possessed for longer, not a monster yet.
SICK = {
    "#7A4A3A": "#6C5949", "#B8765A": "#937A5D", "#E0A07A": "#C8B48E", "#F6C8A0": "#E0CBA3", "#FFE4C8": "#F4F1E8",
    "#3A2218": "#302A2F", "#5C3626": "#4B3F3A", "#86523A": "#6C5949", "#AE7450": "#937A5D", "#B88466": "#937A5D",
}
# A boss's late phase: skin name and a colour map (None: its saturated colours to greys); the share
# of hit points at or under which it shows is the game's own (enemies.json `phase_sprite.below`).
PHASE = {
    # (floor 4 gate round 1: only the lanyard and the heart went grey; the suit goes a silver grey too, as the
    # game's own grey sprite has it, so the late phase shows at a glance)
    "boss-purpose": ("grey", None, {"#415161": "#6A7182", "#3A3F4E": "#56607A", "#2B3140": "#3A3F4E", "#1E2230": "#2B3140"}),
}
# (phase 3, f4 gate round 3: the grey phase kept his warm skin, so the overhead drawing read as another man than
# the grey suit; in these phases the skin and hair go the way of corruption stage 1, SICK, too)
PHASE_SICK = {"boss-purpose"}


def _hex(c) -> str:
    return "#%02X%02X%02X" % tuple(int(v) for v in c[:3])


def _remap(path: pathlib.Path, out: pathlib.Path, cmap: dict) -> None:
    a = np.array(Image.open(path).convert("RGBA"))
    keys = {tuple(int(k[i:i + 2], 16) for i in (1, 3, 5)): tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in cmap.items()}
    rgb = a[..., :3]
    solid = a[..., 3] > 0
    res = rgb.copy()
    for src, dst in keys.items():
        m = solid & np.all(rgb == src, axis=-1)
        res[m] = dst
    a[..., :3] = res
    Image.fromarray(a, "RGBA").save(out, optimize=True)


def _grey_map(paths: list) -> dict:
    """Every saturated colour of these sheets to the palette grey of its lightness (a rainbow goes
    to a run of greys; skin, ink and what glows keep theirs)."""
    pal = json.loads((HERE.parent / "palette.json").read_text())["colors"][:96]
    greys = [c for c in pal if max(int(c[i:i + 2], 16) for i in (1, 3, 5)) - min(int(c[i:i + 2], 16) for i in (1, 3, 5)) < 18]
    glv = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in greys], float)
    keep = set(SICK) | set(SICK.values()) | {"#14121C", "#2DE2C4", "#A8F0FF", "#00E5FF", "#12A5B0", "#6B3FD8", "#3F2578", "#24163F", "#B14DFF"}
    out = {}
    for p in paths:
        a = np.array(Image.open(p).convert("RGBA"))
        cols = {tuple(c) for c in a[a[..., 3] > 0][:, :3]}
        for c in cols:
            h = _hex(c)
            if h in keep or max(c) - min(c) < 40:
                continue
            lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
            out[h] = greys[int(np.abs(glv @ np.array([0.3, 0.59, 0.11]) - lum).argmin())]
    return out


def stage_one_ids() -> list:
    """Colleagues (no bosses: their only variant is stage 3) with a stage-1 sprite in the game."""
    data = json.loads(ENEMIES.read_text())
    return [e["id"].replace("_", "-") for e in data["enemies"] if not e.get("boss") and "1" in e.get("variants", {})]


def phase_below(fid: str) -> float:
    data = json.loads(ENEMIES.read_text())
    for e in data["enemies"]:
        if e["id"].replace("_", "-") == fid:
            return float(e.get("phase_sprite", {}).get("below", 0.5))
    return 0.5


def apply(ids=None) -> None:
    path = OUT / "figures.json"
    data = json.loads(path.read_text())
    figs = data["figures"]
    want = set(stage_one_ids())
    for fid, m in figs.items():
        if ids and fid not in ids:
            continue
        m.pop("skins", None)
        m.pop("variants", None)
        m.pop("phase", None)
        skins = {}
        sheets = [("sheet", m["sheet"], m.get("glow"))] + [(k, mv["sheet"], mv.get("glow")) for k, mv in m.get("moves", {}).items()]
        if fid in want and m.get("class") != "hero":
            sk = {}
            for key, rel, glow in sheets:
                new = rel.replace(".png", "-c1.png")
                _remap(OUT / rel, OUT / new, SICK)
                ent = {"sheet": new}
                if glow:
                    ent["glow"] = glow
                if key == "sheet":
                    sk.update(ent)
                else:
                    sk.setdefault("moves", {})[key] = ent
            skins["c1"] = sk
            m["variants"] = {"1": "c1"}
        if fid in PHASE:
            name, cmap = PHASE[fid][:2]
            below = phase_below(fid)
            cmap = dict(cmap or _grey_map([OUT / rel for _, rel, _ in sheets]))
            # (a third entry: colours mapped on top of that, what else changes in the phase)
            cmap.update(PHASE[fid][2] if len(PHASE[fid]) > 2 else {})
            if fid in PHASE_SICK:
                cmap.update({k: v for k, v in SICK.items() if k not in cmap})
            sk = {}
            for key, rel, glow in sheets:
                new = rel.replace(".png", f"-{name}.png")
                _remap(OUT / rel, OUT / new, cmap)
                ent = {"sheet": new}
                if glow:
                    ent["glow"] = glow
                if key == "sheet":
                    sk.update(ent)
                else:
                    sk.setdefault("moves", {})[key] = ent
            skins[name] = sk
            m["phase"] = {"below": below, "skin": name}
        if skins:
            m["skins"] = skins
        print(fid, ", ".join(skins) or "-")
    path.write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    apply([a for a in sys.argv[1:] if not a.startswith("-")] or None)
