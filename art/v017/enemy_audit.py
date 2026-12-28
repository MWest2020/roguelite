#!/usr/bin/env python3
"""Enemy art audit (docs/plans/enemy-art-audit.md): measures every type of enemies.json.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/enemy_audit.py [out dir]

Writes <out dir>/enemy-audit.json (the numbers of the audit table) and
<out dir>/enemy-generations.png (every type's first frame at 4x on the game's floor colours,
grouped by sprite generation; group separators are coloured bars, no text). Deterministic; reads
only files of this repository. Default out dir: docs/images/.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TH = ROOT / "themes/b_helpdesk"
INK = np.array([0x14, 0x12, 0x1C])


STYLE_PASS = "2026-12-24"        # art/v017/style_pass.py went over every strip on this day
STRIP_REV = "89291a4"            # the strips as the style pass left them (what art/v017/unify.py reads)


def history(rel: str) -> list:
    return subprocess.run(["git", "-C", str(ROOT), "log", "--follow", "--format=%h %ad %s", "--date=short", "--", rel],
                          capture_output=True, text=True).stdout.strip().splitlines()


def first_commit(rel: str) -> str:
    out = history(rel)
    return out[-1] if out else ""


def drawn_commit(rel: str) -> str:
    """The last commit that DREW the file: the newest one before the style pass (which only recoloured)."""
    out = [l for l in history(rel) if l.split(" ")[1] < STYLE_PASS]
    return out[0] if out else first_commit(rel)


def git_png(rel: str):
    import io
    data = subprocess.run(["git", "-C", str(ROOT), "show", f"{STRIP_REV}:{rel}"], capture_output=True).stdout
    return Image.open(io.BytesIO(data)) if data else None


def frame0(im: Image.Image, cw: int, ch: int, fx: int = 0, fy: int = 0) -> np.ndarray:
    return np.asarray(im.convert("RGBA").crop((fx * cw, fy * ch, fx * cw + cw, fy * ch + ch))).copy()


def measure(a: np.ndarray, strip: bool = False) -> dict:
    """a: one RGBA frame. In a strip the figure is the fully opaque pixels: the old strips' baked
    contact shadow (alpha 175 or 110 in the bottom rows) is not the figure. A sheet may be drawn
    partly see-through (De Caller): alpha 128 and up."""
    al = a[..., 3]
    solid = (al == 255) if strip else (al >= 128)
    soft = (al > 0) & ~solid
    if not solid.any():
        return {}
    ys, xs = np.where(solid)
    h = int(ys.max() - ys.min() + 1)
    w = int(xs.max() - xs.min() + 1)
    # The silhouette edge: solid pixels with a non-solid 4-neighbour (or the cell border).
    p = np.pad(solid, 1)
    edge = solid & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    rgb = a[..., :3].astype(int)
    # ink: the outline colour itself or something as dark and as neutral (older strips used
    # near-black navy lines).
    exact = (np.abs(rgb - INK).sum(-1) <= 6)
    luma = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]) / 255.0
    dark = luma < 0.16
    cols = {tuple(c) for c in a[solid][:, :3]}
    # Top-left light: mean luma of the upper-left half of the body minus the lower-right half.
    inner = solid & ~edge
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    cx, cy = xs.mean(), ys.mean()
    tl = inner & ((xx - cx) + (yy - cy) < 0)
    br = inner & ((xx - cx) + (yy - cy) >= 0)
    lit = float(luma[tl].mean() - luma[br].mean()) if tl.any() and br.any() else 0.0
    return {
        "h": h, "w": w,
        "feet_gap": int(a.shape[0] - 1 - ys.max()),
        "edge_ink": round(float(exact[edge].mean()), 3),
        "edge_dark": round(float((dark | exact)[edge].mean()), 3),
        "ink_share": round(float((luma[solid] <= 0.11).mean()), 3),
        "colours": len(cols),
        "soft_px": int(soft.sum()),
        "lit": round(lit, 3),
        "mean_luma": round(float(luma[inner].mean()), 3) if inner.any() else 0.0,
        "sat": round(float(((rgb.max(-1) - rgb.min(-1)) / np.maximum(rgb.max(-1), 1))[inner].mean()), 3) if inner.any() else 0.0,
    }


def load() -> tuple[list, list]:
    return json.loads((TH / "enemies.json").read_text())["enemies"], json.loads((TH / "floors.json").read_text())["floors"]


def appears(eid: str, floors: list) -> dict:
    out = {"types": [], "boss": [], "elite": [], "squads": []}
    for i, b in enumerate(floors):
        n = i + 1
        if eid in (b.get("types") or []):
            out["types"].append(n)
        if eid in (b.get("bosses") or []):
            out["boss"].append(n)
        el = b.get("elite") or {}
        if any(eid in (g.get("types") or []) for g in el.get("groups", [])):
            out["elite"].append(n)
        if eid in json.dumps(b.get("squads", "")):
            out["squads"].append(n)
        if eid in json.dumps(b.get("spawners", "")) or eid in json.dumps(b.get("host", "")):
            out.setdefault("other", []).append(n)
    return out


def audit() -> list:
    enemies, floors = load()
    rows = []
    for e in enemies:
        rel = "themes/b_helpdesk/" + e["sprite"]
        im = Image.open(ROOT / rel)
        n = int(e.get("frames", 4))
        cw, ch = im.width // n, im.height
        anim = e.get("anim") if isinstance(e.get("anim"), dict) else None
        row = {"id": e["id"], "boss": bool(e.get("boss")), "radius": e.get("radius"), "appears": appears(e["id"], floors),
               "strip": e["sprite"], "strip_cell": [cw, ch], "strip_frames": n, "strip_commit": first_commit(rel),
               "strip_drawn": drawn_commit(rel),
               "strip_m": measure(frame0(im, cw, ch), True), "variants": sorted((e.get("variants") or {}).keys()),
               "sheet": None}
        if anim and (TH / anim["sheet"]).exists():
            sim = Image.open(TH / anim["sheet"])
            c = anim["cell"]
            walk = sum(1 for x in range(sim.width // c[0]) if frame0(sim, c[0], c[1], x, 1)[..., 3].any())
            row.update({"sheet": anim["sheet"], "sheet_cell": c, "sheet_rows": sim.height // c[1], "sheet_walk": walk,
                        "sheet_commit": first_commit("themes/b_helpdesk/" + anim["sheet"]),
                        "sheet_m": measure(frame0(sim, c[0], c[1]))})
        else:
            old = git_png(rel)
            if old is not None:
                row["strip_before"] = measure(frame0(old, cw, ch), True)
        rows.append(row)
    return rows


def shown(row: dict) -> np.ndarray:
    """The frame the game shows for this type: the sheet's idle frame 0, else the strip's frame 0."""
    if row["sheet"]:
        c = row["sheet_cell"]
        return frame0(Image.open(TH / row["sheet"]), c[0], c[1])
    c = row["strip_cell"]
    return frame0(Image.open(TH / row["strip"]), c[0], c[1])


RIG = {"de_klant", "de_stagiair", "de_projectmanager", "de_scrum_master", "de_printer", "de_recruiter", "boss_manager", "boss_hr"}
GENERATIONS = {                  # key -> (label, the script that drew it)
    "A-rig": ("v0.17 rig sheet", "art/v017/build.py"),
    "B-lore": ("v0.17 lore sheet", "art/v017/rnd.py, rnd_machines.py, nyarl.py, azathoth.py, azathoth_adds.py"),
    "C-v13": ("v0.13 strip", "art/chibi-v12 figures, art/detail-v13 detail pass"),
    "D-v14": ("v0.14 strip", "art/detail-v14 detail pass"),
}


def generation(row: dict) -> str:
    if row["sheet"]:
        return "A-rig" if row["id"] in RIG else "B-lore"
    return "C-v13" if row["strip_drawn"].split(" ")[1] <= "2026-12-16" else "D-v14"


def floor_tile(look: str, w: int, h: int) -> Image.Image:
    base = TH / "room" / look / "base.png" if look else TH / "room/base.png"
    im = Image.open(base).convert("RGB").crop((40, 130, 440, 130 + h))
    out = Image.new("RGB", (w, h))
    for x in range(0, w, im.width):
        out.paste(im, (x, 0))
    return out


def contact(rows: list, out: Path, scale: int = 4) -> None:
    groups: dict[str, list] = {}
    for r in rows:
        groups.setdefault(generation(r), []).append(r)
    order = sorted(groups)
    per = 10
    cw, ch = 72, 116
    lines = []
    for g in order:
        rs = groups[g]
        for i in range(0, len(rs), per):
            lines.append((g, rs[i:i + per]))
    W, H = per * cw, len(lines) * (ch + 6)
    sheet = Image.new("RGB", (W, H), (0x14, 0x12, 0x1C))
    bars = [(0x4f, 0xe3, 0xd0), (0xf2, 0xb1, 0x3a), (0xff, 0x4a, 0x2b), (0x9a, 0x6b, 0xff), (0xd8, 0x96, 0xff), (0xff, 0xf0, 0x5a), (0x7a, 0xc8, 0x5a), (0x5a, 0x9a, 0xff)]
    looks = ["", "open", "hr", "marketing"]
    y = 0
    for li, (g, rs) in enumerate(lines):
        gi = order.index(g)
        sheet.paste(Image.new("RGB", (W, 4), bars[gi % len(bars)]), (0, y))
        y += 6
        tile = floor_tile(looks[li % len(looks)], W, ch)
        sheet.paste(tile, (0, y))
        for i, r in enumerate(rs):
            f = Image.fromarray(shown(r))
            sheet.paste(f, (i * cw + (cw - f.width) // 2, y + ch - 4 - f.height), f)
        y += ch
    sheet = sheet.resize((W * scale, H * scale), Image.NEAREST)
    sheet.save(out)
    return [(g, [r["id"] for r in rs]) for g, rs in lines]


if __name__ == "__main__":
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/images"
    outdir.mkdir(parents=True, exist_ok=True)
    rows = audit()
    layout = contact(rows, outdir / "enemy-generations.png")
    (outdir / "enemy-audit.json").write_text(json.dumps({"rows": rows, "contact_rows": layout}, indent=1) + "\n")
    for r in rows:
        m = r.get("sheet_m") or r["strip_m"]
        b = r.get("strip_before") or {}
        ap = r["appears"]
        where = "; ".join(f"{k} {','.join(map(str, v))}" for k, v in ap.items() if v) or "summoned / scripted only"
        cell = r.get("sheet_cell") or r["strip_cell"]
        print(f'| `{r["id"]}` | {where} | {generation(r)} | {(r.get("sheet_commit") or r["strip_drawn"])[:18]} | {cell[0]}x{cell[1]} | {m["h"]} | '
              f'{m["edge_ink"]:.2f}{(" (was %.2f)" % b["edge_ink"]) if b else ""} | {m["colours"]} | '
              f'{m["mean_luma"]:.2f}{(" (was %.2f)" % b["mean_luma"]) if b else ""} | {m["ink_share"]:.2f} | '
              f'{r.get("sheet_walk") or r["strip_frames"]} | {"yes, %d rows" % r["sheet_rows"] if r["sheet"] else "no"} |')
    for g, ids in layout:
        print(g, ids)
