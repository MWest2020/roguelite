#!/usr/bin/env python3
"""Design references for the figure prompts: the first frame of each of the game's own strips,
six times enlarged on a grey ground (ref/<id>-design.png), and the slice's sheets as hand references.
    cd /tmp && uv run --quiet --with pillow python <repo>/art/stylea/figures/mkrefs.py"""
import pathlib
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent
CH = HERE.parent.parent.parent / "themes" / "b_helpdesk" / "characters"
SRC = {"eerstelijns": ("speler.png", 8), "hotdesker": ("speler-snel.png", 8), "sysadmin": ("speler-zwaar.png", 8), "vera": ("speler-vera.png", 8),
       "de-klant": ("de-klant.png", 4), "de-stagiair": ("de-stagiair.png", 4), "de-postbode": ("de-postbode.png", 4),
       "boss-manager": ("boss-manager.png", 4), "boss-hr": ("boss-hr.png", 4), "boss-kater": ("boss-kater.png", 4)}
# Floors 2-4 (phase 2, 29 Dec 2026): the game's own strips of the colleagues and bosses of the open plan, HR and Marketing.
for _fid in ("de-projectmanager", "de-scrum-master", "de-developer", "de-printer", "de-programmeur", "boss-ambitie",
             "de-recruiter", "de-jurist", "de-moderator", "boss-klant", "de-influencer", "de-engagementboer", "de-ambassadeur",
             "de-ringlamp", "de-marketeer", "de-melding", "boss-purpose", "boss-picket"):
    SRC[_fid] = (_fid + ".png", 4)
SRC["de-zwam"] = ("de-zwam.png", 4)
for fid, (name, n) in SRC.items():
    im = Image.open(CH / name).convert("RGBA")
    w = im.width // n
    out = Image.new("RGB", (w * 2 * 6 + 36, im.height * 6 + 24), (112, 120, 128))
    for k, f in enumerate((0, n // 2)):
        fr = im.crop((f * w, 0, (f + 1) * w, im.height)).resize((w * 6, im.height * 6), Image.NEAREST)
        out.paste(fr, (12 + k * (w * 6 + 12), 12), fr)
    out.save(HERE / "ref" / f"{fid}-design.png")
    print(fid, im.size, n)
