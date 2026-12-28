#!/usr/bin/env python3
"""Writes PROVENANCE.md from prompts/, refs.json, tries.json and fixes/ (python3 art/stylea/figures/provenance.py)."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
refs = json.loads((HERE / "refs.json").read_text())
tries = json.loads((HERE / "tries.json").read_text()) if (HERE / "tries.json").exists() else {}
out = ["# Provenance of style A's figures", "",
       "Every sheet under `themes/b_helpdesk/stylea/figures/` is built by `build.py` from the pictures below.", "",
       "- **Model:** agy `generate_image` (Google's image model through the Antigravity CLI, Mark's Ultra login), called by `gen.sh`.",
       "- **Date:** 28-29 Dec 2026.",
       "- **Phase 1b (29 Dec 2026):** the walks are built from parts by `rig.py` (side row: the generated bodies on legs drawn by rule, eight phases, a constant stride; front and back rows: the standing frame's own legs and arms redrawn per phase); the front and back rows' windup and strike come from a `<id>-strike` picture made with a drawn pose guide (`poseguide.py` -> `ref/pose-strike.png`, grey mannequins, ours) as a reference; a boss's other attacks from `<id>-move-<attack>` pictures. The image tool takes three reference images at most.",
       "- **Reference images:** per picture below (`refs.json`). `frames/` is `docs/images/art-overhaul/` (style frame A, our own); `ref/<id>-design.png` is the game's own sprite of that character (`themes/b_helpdesk/characters/`, ours), six times enlarged by `mkrefs.py`; `src/` is an earlier picture here (the action sheet is made after the walk sheet).",
       "- **Edits:** none on the pictures in `src/` (saved as delivered, JPEG, 1344 x 756). Everything after that is `build.py` (read on the picture's pixel grid, class height by dropping rows and columns, palette, ink outline, head lock, bob, breath) and the hand fixes in `fixes/<id>.json`, listed per figure.",
       "- **Tries:** one per picture unless listed. Calls that failed on the service's capacity were sent again unchanged (`genr.sh`).",
       "- No prompt names a game, a studio or an artist (AGENTS.md rule 2).", ""]
for name in sorted(k for k in refs if not k.startswith("_")):
    if not list((HERE / "src").glob(name + ".*")):
        continue
    fid = name.split("-move-")[0] if "-move-" in name else name.rsplit("-", 1)[0]
    kind = "move" if "-move-" in name else name.rsplit("-", 1)[1]
    used = {"walk": f"`stylea/figures/{fid}.png` (columns 0-7, the walk: in the rows the walk is built from parts, `rig.py`, only the bodies above the hips of the side row, and the head).",
            "act": f"`stylea/figures/{fid}.png` (columns 8-15: idle, windup, strike, hit, freed or down).",
            "strike": f"`stylea/figures/{fid}.png` (columns 10-12 of the front and back rows: windup, strike, follow-through).",
            "move": f"`stylea/figures/{fid}-moves.png` (the three columns of this attack)."}[kind]
    out += [f"## src/{sorted((HERE / 'src').glob(name + '.*'))[0].name}", "", "Used for: " + used, "",
            "References: " + ", ".join(f"`{r}`" for r in refs[name]) + ".", ""]
    if name in tries:
        out += ["Tries: " + tries[name], ""]
    fx = HERE / "fixes" / f"{fid}.json"
    if fx.exists() and name.endswith("walk"):
        fxd = json.loads(fx.read_text())
        out += ["Hand fixes (`fixes/%s.json`): %s" % (fid, fxd.get("note", "see the file")), ""]
        if "rig" in fxd:
            out += ["Built from parts (`rig` in that file): rows %s; the side row's bodies come from generated frames %s." % (", ".join(fxd["rig"].get("rows", [])), fxd["rig"].get("upper", {}).get("s", "0-7 in order")), ""]
    out += [f"Prompt (`prompts/{name}.txt`):", "", "> " + (HERE / "prompts" / f"{name}.txt").read_text().strip(), ""]
(HERE / "PROVENANCE.md").write_text("\n".join(out))
