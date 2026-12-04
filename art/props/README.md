# Props, pickups and the eraser (v0.2), Theme B, direction A

Small sprites for the v0.2 floors (Mark's playtest of 4 December 2026), drawn **as code** on the
480x270 game grid, as style guide §9 asks for sprites under about 32 game pixels: the lore
terminal (and its lit state), the breakable screen (and what is left of it), the parcel and the
lunchbox (closed and open), the uptime and firewall pickups, the pedestal, the way up (`lift`),
the onboarding card, the dust burst of the eraser (3 frames) and the eraser projectile.

- `build.py` writes them to `themes/b_helpdesk/props/` (the eraser to
  `themes/b_helpdesk/projectiles/`) and `preview.png` (all of them at 8x on the carpet colour).
  Run: `python3 art/props/build.py` (Pillow, numpy). Deterministic: no image model, no RNG.
- Provenance: the script was written by agy (Antigravity CLI, Gemini, Mark's Google AI Ultra
  sign-in) on 4 December 2026 from the brief in `brief.txt`, with the room kit and the player's
  sprite as the look reference; the coding session reviewed the preview, pointed the output at
  the theme folder and the palette at `theme.json`. No text, letters or logos; the signal
  magenta and the player's orange are refused by the script.
- Approved by: nobody yet (Mark sees them in the v0.2 mail).
