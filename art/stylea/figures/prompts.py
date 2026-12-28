#!/usr/bin/env python3
"""Writes prompts/<id>-walk.txt and prompts/<id>-act.txt and refs.json from the table below, so
every figure is asked for in the same words (docs/reference/style-a.md §6, §9).
    python3 art/stylea/figures/prompts.py"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
STYLE = ("A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the "
         "characters inside the first reference image (a game screenshot): crisp square pixels, no anti-aliasing, no blur, a one-pixel "
         "dark outline, three-step shading lit from the top left, a limited palette of slate, teal, violet, warm amber and hot pink "
         "plus the character's own colours. Proportions as in that screenshot: a large head, about one third of the body height, a short body. ")
POSSESSED = " He is possessed: glowing cyan eyes without pupils and two or three small dark violet tentacles curling up from behind the collar."
POSSESSED_F = " She is possessed: glowing cyan eyes without pupils and two or three small dark violet tentacles curling up from behind the collar."
LAYOUT = ("Lay out exactly TWENTY-FOUR sprites of this one character in a grid of THREE rows and EIGHT columns (eight sprites in every row, count them), widely and evenly spaced, never touching, all at exactly "
          "the same small scale (each sprite about {size} of the image height, so the sheet is mostly empty background), each row "
          "standing on its own ground line. ")
ROWS = ("TOP row: the character facing RIGHT (side view). MIDDLE row: the character facing the viewer (front view, walking down the "
        "screen). BOTTOM row: the character seen from BEHIND (back view, walking up the screen, we see the back of the head and the back, "
        "no face). All as seen from the game's high three-quarter top-down camera. The design, colours, head and size are identical in "
        "all sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines, "
        "no frames. No text, no numbers, no labels.")
WALK = ("Every row is one complete eight-frame WALK CYCLE, in order, each frame clearly different from its neighbours: 1 right foot "
        "forward, heel landing, left arm forward; 2 weight sinking on the right foot, body lowest; 3 left leg passing the right, body "
        "upright; 4 pushing off, body highest, left knee up; 5 left foot forward, heel landing, right arm forward; 6 weight sinking on "
        "the left foot, body lowest; 7 right leg passing the left; 8 pushing off, body highest, right knee up. Arms swing opposite to "
        "the legs. The head and what is carried stay the same in all eight. ")
ACT = ("In every row the eight poses are, in order: 1 standing idle, relaxed, feet together; 2 {wind}; 3 {strike1}; 4 {strike2}; "
       "5 flinching from a hit: knocked back, head turned away, eyes shut, arms up; 6 {end1}; 7 {end2}; 8 standing idle again. ")
FREED = ("freed and dazed: the same person but NOT possessed any more (normal eyes, no tentacles), swaying, one hand on the head",
         "freed and relieved: not possessed (normal eyes, no tentacles), standing upright, shoulders dropping, a small smile")
DOWN = ("falling: knees buckling, dropping backwards, arms loose", "down: sitting slumped on the floor, head hanging, legs out")

FIGS = {
    "eerstelijns": dict(cls="hero", size="one sixth", who="the first-line helpdesk hero (the second image shows this design enlarged: copy it exactly): a young man with spiky orange hair, a dark headset with a microphone, a teal polo shirt with a small white badge on a lanyard, dark navy trousers, white sneakers. He carries nothing in his hands.",
                        wind="one arm drawn far back behind the shoulder, about to throw, body turned", strike1="the arm whipped forward at full stretch, throwing, body leaning in", strike2="the follow-through: the arm down across the body, weight on the front foot"),
    "hotdesker": dict(cls="hero", size="one sixth", who="the hot-desker hero (the second image shows this design enlarged: copy it exactly): a slim young man with neat dark blue hair, a white shirt with rolled sleeves and a lanyard, navy trousers, brown shoes, holding a paper coffee cup in one hand.",
                      wind="the free arm drawn far back behind the shoulder, about to throw, the cup held close", strike1="the free arm whipped forward at full stretch, throwing, body leaning in", strike2="the follow-through: the arm down across the body, weight on the front foot"),
    "sysadmin": dict(cls="hero", size="one sixth", who="the sysadmin hero (the second image shows this design enlarged: copy it exactly): a big, heavy man with a full brown beard, short brown hair and square glasses, a green hoodie with a lanyard, khaki trousers, dark green shoes. He carries nothing in his hands.",
                     wind="both fists raised high over one shoulder, winding up a heavy overhead swing", strike1="both fists swung down in front at full stretch, body bent forward", strike2="the follow-through: fists low near the knees, knees bent"),
    "vera": dict(cls="hero", size="one sixth", who="Vera, the field engineer hero (the second image shows this design enlarged: copy it exactly): a young woman with a purple bob haircut and pale goggles pushed up on her head, a mustard-yellow jacket over a white shirt, blue jeans, dark red boots. She carries nothing in her hands.",
                 wind="one arm drawn far back behind the shoulder holding a coiled grey cable, about to whip it", strike1="the arm whipped forward at full stretch, the cable lashing out straight in front", strike2="the follow-through: the arm down across the body, the cable trailing"),
    "de-klant": dict(cls="colleague", size="one sixth", who="'the Customer' (the second image shows this design enlarged: copy it): a stocky, bald, furious older man with small round glasses, a long beige trench coat over a white shirt with a dark tie, brown trousers and brown shoes." + POSSESSED,
                     wind="leaning back with one fist raised high, winding up, mouth open", strike1="lunging forward, slamming the fist down, mouth wide open", strike2="the follow-through: bent forward, fist low, coat swinging"),
    "de-stagiair": dict(cls="colleague", size="one sixth", who="'the Intern' (the second image shows this design enlarged: copy it): a skinny young man with messy brown hair, a grey hoodie with a white badge on a lanyard, black trousers and white sneakers, a paper coffee cup in one hand." + POSSESSED,
                        wind="crouched low like a sprinter, winding up, grinning", strike1="lunging forward at full stretch, the cup thrust out", strike2="the follow-through: skidding to a stop, arms out for balance"),
    "de-postbode": dict(cls="colleague", size="one sixth", who="'the Mail Carrier' (the second image shows this design enlarged: copy it): a sturdy man with a dark blue peaked cap, short brown hair, a clean light blue short-sleeved shirt, dark blue shorts, white socks and dark shoes, carrying ONE small brown cardboard parcel under one arm (nothing else, no bag). His face is clearly visible under the cap, with the same light skin as the people in the screenshot." + POSSESSED,
                        wind="one arm drawn far back holding a brown parcel, about to throw it", strike1="the arm whipped forward at full stretch, the parcel just leaving the hand", strike2="the follow-through: the arm down across the body, leaning forward"),
    "boss-manager": dict(cls="boss", size="one fifth", who="'the Manager', a boss, taller and broader than an ordinary colleague (the second image shows this design enlarged: copy it): a tall, broad-shouldered man with slicked-back black hair, a black suit, a white shirt and a red tie, black shoes, a brown leather folder in one hand." + POSSESSED,
                         wind="one arm drawn far back holding a fan of white paper memos, about to throw them", strike1="the arm swept forward at full stretch, the memos fanning out of the hand", strike2="the follow-through: the arm across the body, leaning in, jacket swinging"),
    "boss-hr": dict(cls="boss", size="one fifth", who="'the Lady from HR', a boss, taller and broader than an ordinary colleague (the second image shows this design enlarged: copy it): a stout woman with big curly red hair and glasses, a burgundy blazer over a cream blouse, a dark skirt and dark shoes, a thick cream binder under one arm." + POSSESSED_F,
                    wind="the binder raised high over her head with both hands, winding up", strike1="the binder slammed down in front at full stretch, body bent forward", strike2="the follow-through: the binder low, hair bouncing, knees bent"),
    "boss-kater": dict(cls="boss", size="one fifth", who="'the Hangover', a boss, taller and broader than an ordinary colleague (the second image shows this design enlarged: copy it): a tired man in a baggy grey cat onesie with a hood with two cat ears and a tail, a beige belly patch, a pale unshaven face, a paper coffee cup in one hand." + POSSESSED,
                       wind="crouched low on bent legs, arms back, about to pounce", strike1="pouncing forward at full stretch, both arms out, tail up", strike2="the landing: on all fours, tail up"),
}
SLICE_REF = {}


def main():
    refs = {"_doc": "The reference pictures each sheet was generated with (gen.sh passes them to the image model, in this order). `frames/` is docs/images/art-overhaul/, `ref/` this folder's design crops (mkrefs.py: the game's own sprite, six times enlarged), `src/` an earlier sheet here, `slices/` art/slices/."}
    for fid, f in FIGS.items():
        head = STYLE + "The character is " + f["who"] + " " + LAYOUT.format(size=f["size"])
        (HERE / "prompts" / f"{fid}-walk.txt").write_text(head + WALK + ROWS + "\n")
        e1, e2 = DOWN if f["cls"] == "hero" else FREED
        act = ACT.format(wind=f["wind"], strike1=f["strike1"], strike2=f["strike2"], end1=e1, end2=e2)
        (HERE / "prompts" / f"{fid}-act.txt").write_text(head.replace("(the second image shows this design enlarged: copy it exactly", "(the second image is this character's walk sheet: the same design, size and pixel size exactly; the third shows the design enlarged").replace("(the second image shows this design enlarged: copy it", "(the second image is this character's walk sheet: the same design, size and pixel size exactly; the third shows the design enlarged") + act + ROWS + "\n")
        base = ["frames/frame-a-pixel-office.jpg", f"ref/{fid}-design.png"]
        refs[f"{fid}-walk"] = base + ([SLICE_REF[fid]] if fid in SLICE_REF else [])
        refs[f"{fid}-act"] = ["frames/frame-a-pixel-office.jpg", f"src/{fid}-walk.jpg", f"ref/{fid}-design.png"]
    (HERE / "refs.json").write_text(json.dumps(refs, indent=1) + "\n")


if __name__ == "__main__":
    main()
