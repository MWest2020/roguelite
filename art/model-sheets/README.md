# Model sheets, Theme B, direction A

One sheet per character: four views (front, three-quarter, side, back) on a true pixel grid, the
anchors (pose and props) as a caption, and the character at gameplay size (1x and 4x). **These
are the fixed reference for production** once Mark approves this first batch (pending): every new sprite or animation of a character is
generated with its sheet as the reference image and checked against it (style guide §3 rule 6,
§9). They fix the character drift of the style frames (De Scrum Master's build and clothes, De
Stagiair's gender, De Klant's face changed between sheets there).

| Sheet | Anchors |
|---|---|
| `speler.png` | headset with microphone, orange lanyard (only the player wears orange), screwdriver on the belt, no bag |
| `de-klant.png` | hunched forward, pointing finger, mouth open; beige raincoat, loose green tie |
| `de-projectmanager.png` | very upright, clipboard under one arm, looks at her watch; navy suit, bun |
| `de-scrum-master.png` | one open hand raised (stand-up), a fan of blank sticky notes in the other; green hoodie, lanyard; ordinary build |
| `de-stagiair.png` | small, mid-stride, coffee cup held out; overlong lanyard, backpack, white sneakers |

- `sprites/`: (superseded in the game by `art/characters/`, the M1 art pass) the three-quarter view reduced to gameplay height (36-46 game pixels, outline included), with a 1-pixel
  ink outline. A rough reduction: production cleans it up by hand at that size (outline, eyes,
  earpiece). The projectile checks use these sprites.
- `raw/`: the generated turnarounds; `provenance.yml`: prompt, date and the reference crop of the
  approved style frame per image (7 generations, 2 rejected: the player's back view had a
  backpack the other views lacked; De Scrum Master came out heavy-set again and without his sticky
  notes in the front view).
- `build.py`: pixel snap (6 screen pixels per pixel, 64 colours), labels, gameplay-size sprites.

Known limits: De Klant's back view stands upright with both arms down (no hunch, no pointing arm):
his back-view pose is redrawn from the three-quarter view in M2. The views are the image model's, snapped to a grid afterwards, so a few edges are
soft; the takeover stages per floor depth (style guide §5) get their own sheets in M2, generated
from these.
