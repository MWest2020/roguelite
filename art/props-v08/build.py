#!/usr/bin/env python3
"""v0.8 item icons, drawn by hand as pixel maps (no generator, no references): tray 2's paper-jam
turret and the calendar blocker. 12x13 like the v0.5/v0.7 icons, theme palette only.
Run: python3 art/props-v08/build.py  (writes themes/b_helpdesk/props/icon-*.png)."""
import os, struct, zlib

PAL = {
    ".": None,
    "k": (0x14, 0x12, 0x1C),  # ink
    "s": (0x3B, 0x45, 0x58),  # slate
    "w": (0x8C, 0x93, 0xA3),  # wall
    "p": (0xF4, 0xF1, 0xE8),  # paper
    "d": (0xC8, 0xB4, 0x8E),  # desk
    "a": (0xE5, 0x48, 0x4D),  # alert
    "t": (0x2D, 0xE2, 0xC4),  # possessed teal
}

ICONS = {
    # A printer tray (number 2 on its front) with a crumpled sheet jammed out of the top.
    "icon-lade2.png": [
        "....kkkk....",
        "...kppppk...",
        "..kpppkppk..",
        "..kppkppkk..",
        ".kkkkkkkkkk.",
        "kwwwwwwwwwwk",
        "kwsssssssswk",
        "kwskkkkkkswk",
        "kwsktpptksk.",
        "kwskkpkkkswk",
        "kwsspppkkswk",
        "kwwwwwwwwwwk",
        ".kkkkkkkkkk.",
    ],
    # A calendar page, every slot blocked, one red block on top: busy.
    "icon-agenda.png": [
        ".k.k...k.k..",
        "kkkkkkkkkkkk",
        "kaaaaaaaaaak",
        "kkkkkkkkkkkk",
        "kpppppppppk.",
        "kpaaaaaaapkk",
        "kpaaaaaaapk.",
        "kpppppppppkk",
        "kpwwwwwwwpk.",
        "kpwwwwwwwpkk",
        "kpppppppppk.",
        "kpdddddddpkk",
        "kkkkkkkkkkkk",
    ],
}


def png(rows):
    h, w = len(rows), len(rows[0])
    raw = b""
    for r in rows:
        assert len(r) == w, r
        raw += b"\x00"
        for ch in r:
            c = PAL[ch]
            raw += bytes(c + (255,)) if c else b"\x00\x00\x00\x00"
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


out = os.path.join(os.path.dirname(__file__), "..", "..", "themes", "b_helpdesk", "props")
for name, rows in ICONS.items():
    with open(os.path.join(out, name), "wb") as f:
        f.write(png(rows))
    print(name)
