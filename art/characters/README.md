# Character sprites, Theme B, direction A

The production sprites of the M1 art pass, for the 480x270 game grid: the player 42 game pixels
high, De Klant, De Projectmanager and De Scrum Master 46-48, De Stagiair 42.

- `build.py` writes `themes/b_helpdesk/characters/<name>.png` (a strip of 4 walk frames) and
  `preview.png` (all frames at 6x). Run: `python3 art/characters/build.py` (Pillow, numpy).
- Source: the three-quarter view of each approved model sheet (`art/model-sheets/raw/`); no new
  generation. The reduction keeps the sheet's own colours (palette mode, not averaging), keeps the
  possessed teal of eyes and earpieces and the player's orange lanyard, adds an ink outline, a
  rim of light on the top-left edges and a dithered floor shadow. `EDITS` holds the hand
  clean-up per character (De Klant's eyes and open mouth).
- The walk cycle (contact, lower legs apart with a 1-pixel bob, contact, lower legs crossed) is
  made by script from the one pose: cheap and readable at gameplay speed. Hand-drawn cycles and
  the other views (back, side) come with the M2 animation pass.
