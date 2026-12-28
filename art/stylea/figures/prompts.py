#!/usr/bin/env python3
"""Writes prompts/<id>-walk.txt and prompts/<id>-act.txt and refs.json from the table below, so
every figure is asked for in the same words (docs/reference/style-a.md §6, §9).
    python3 art/stylea/figures/prompts.py"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
STYLE = ("A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the "
         "characters inside the first reference image (a game screenshot) and as the sprites in the second reference image (an "
         "approved sprite sheet of this game): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step "
         "shading lit from the top left, a limited palette of slate, teal, violet, warm amber and hot pink plus the character's own "
         "colours. PROPORTIONS AND DRAWING STYLE FROM THE FIRST TWO IMAGES, exactly: a lean adult figure about four to four and a half "
         "heads tall, the head about one quarter of the body height, long legs, a body with attitude. NOT chibi: no oversized head, "
         "no stubby body. ")
COSTUME = " Costume and colours from the third image (an older, big-headed sprite of this character: take ONLY the clothes, hair and colours from it, never its proportions)."
POSSESSED = " He is possessed: glowing cyan eyes without pupils, two or three small dark violet tentacles curling up from behind the collar; he leans forward, hunched, hands like claws, snarling or grinning."
POSSESSED_F = " She is possessed: glowing cyan eyes without pupils, two or three small dark violet tentacles curling up from behind the collar; she leans forward, hunched, hands like claws, snarling."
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
        "the legs, clearly, also in the front and back views. In the side view frames 1-4 lead with the leg nearest the viewer and "
        "frames 5-8 with the far leg. The head and what is carried stay the same, in the same hand, in all eight. ")
ACT = ("In every row the eight poses are, in order: 1 standing still, upright, weight on both feet, both feet flat on the ground side by side, arms down; 2 {wind}; 3 {strike1}; 4 {strike2}; "
       "5 flinching from a hit: knocked back, head turned away, eyes shut, arms up; 6 {end1}; 7 {end2}; 8 standing still again exactly as in pose 1, both feet flat on the ground. ")
FREED = ("freed and dazed: the same person but NOT possessed any more (normal eyes, no tentacles), swaying, one hand on the head",
         "freed and relieved: not possessed (normal eyes, no tentacles), standing upright, shoulders dropping, a small smile")
DOWN = ("falling: knees buckling, dropping backwards, arms loose", "down: sitting slumped on the floor, head hanging, legs out")

THROW = dict(wind="the right arm drawn far back behind the shoulder, about to throw, body turned", strike1="the same right arm whipped forward at full stretch, throwing, body leaning in", strike2="the follow-through: the right arm down across the body, weight on the front foot")
FIGS = {
    "eerstelijns": dict(cls="hero", size="one fifth", ref="slice-hero", costume=False, who="the helpdesk hero of the first two images (copy that design exactly): a young man with spiky orange hair, a dark headset with a microphone, an orange shirt with grey sleeves and a lanyard, dark blue trousers, white-brown shoes. He carries NOTHING in his hands (no keyboard).", **THROW),
    "hotdesker": dict(cls="hero", size="one fifth", ref="slice-hero", costume=True, who="the hot-desker hero: a slim young man with neat dark blue hair, a white shirt with rolled sleeves and a lanyard, navy trousers, brown shoes, holding a paper coffee cup in his LEFT hand in every sprite.",
                      wind="the free right arm drawn far back behind the shoulder, about to throw, the cup held close in the left hand", strike1="the same right arm whipped forward at full stretch, throwing, body leaning in", strike2="the follow-through: the right arm down across the body, weight on the front foot"),
    "sysadmin": dict(cls="hero", size="one fifth", ref="slice-hero", costume=True, who="the sysadmin hero: a big, broad, heavy man with a full brown beard, short brown hair and square glasses, a green hoodie with a lanyard, khaki trousers, dark green shoes. He carries nothing in his hands.",
                     wind="both fists raised high over the right shoulder, winding up a heavy overhead swing", strike1="both fists swung down in front at full stretch, body bent forward", strike2="the follow-through: fists low near the knees, knees bent"),
    "vera": dict(cls="hero", size="one fifth", ref="slice-hero", costume=True, who="Vera, the field engineer hero: a young woman with a purple bob haircut and pale goggles pushed up on her head, a mustard-yellow jacket over a white shirt, blue jeans, dark red boots. She carries nothing in her hands.",
                 wind="the right arm drawn far back behind the shoulder holding a coiled grey cable, about to whip it", strike1="the same right arm whipped forward at full stretch, the cable lashing out straight in front", strike2="the follow-through: the right arm down across the body, the cable trailing"),
    "de-klant": dict(cls="colleague", size="one fifth", ref="slice-klant", costume=False, who="'the Customer' of the second image (copy that design exactly): a stocky, balding, furious middle-aged man in a mustard-yellow coat over a beige shirt, dark grey trousers and brown shoes." + POSSESSED,
                     wind="leaning back with the right fist raised high, winding up, mouth open", strike1="lunging forward, slamming the same right fist down, mouth wide open", strike2="the follow-through: bent forward, the fist low, coat swinging"),
    "de-stagiair": dict(cls="colleague", size="one fifth", ref="slice-stagiair", costume=False, who="'the Intern' of the second image (copy that design exactly): a skinny young man with neat dark hair, a pale blue shirt with a loose violet tie, beige trousers and white sneakers, a paper coffee cup in his LEFT hand in every sprite, a wide grin." + POSSESSED,
                        wind="crouched low like a sprinter, winding up, grinning", strike1="lunging forward at full stretch, the cup thrust out", strike2="the follow-through: skidding to a stop, arms out for balance"),
    "de-postbode": dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True, who="'the Mail Carrier': a sturdy man with a dark blue peaked cap, short brown hair, a light blue short-sleeved shirt, dark blue shorts, white socks and dark shoes, carrying ONE small brown cardboard parcel under his LEFT arm in every sprite (nothing else, no bag). His face is clearly visible under the cap." + POSSESSED,
                        wind="the right arm drawn far back holding a second small brown parcel, about to throw it", strike1="the same right arm whipped forward at full stretch, the parcel just leaving the hand", strike2="the follow-through: the right arm down across the body, leaning forward"),
    "boss-manager": dict(cls="boss", size="one quarter", ref="slice-pm", costume=True, who="'the Manager', a boss, taller and broader than an ordinary colleague: a tall, broad-shouldered man with slicked-back black hair, a black suit, a white shirt and a red tie, black shoes, a brown leather folder in his LEFT hand in every sprite, always the left." + POSSESSED,
                         wind="the right arm drawn far back holding a fan of white paper memos, about to throw them", strike1="the same right arm swept forward at full stretch, the memos fanning out of the hand", strike2="the follow-through: the right arm across the body, leaning in, jacket swinging"),
    "boss-hr": dict(cls="boss", size="one quarter", ref="slice-pm", costume=True, who="'the Lady from HR', a boss, taller and broader than an ordinary colleague: a stout woman with big curly red hair and glasses, a burgundy blazer over a cream blouse, a dark skirt and dark shoes, a thick cream binder under her LEFT arm in every sprite." + POSSESSED_F,
                    wind="the binder raised high over her head with both hands, winding up", strike1="the binder slammed down in front at full stretch, body bent forward", strike2="the follow-through: the binder low, hair bouncing, knees bent"),
    "boss-kater": dict(cls="boss", size="one quarter", ref="slice-pm", costume=True, who="'the Hangover', a boss, taller and broader than an ordinary colleague: a tired man in a baggy grey cat onesie with a hood with two cat ears and a tail, a beige belly patch, a pale unshaven face." + POSSESSED,
                       wind="crouched low on bent legs, arms back, about to pounce", strike1="pouncing forward at full stretch, both arms out, tail up", strike2="the landing: on all fours, tail up"),
}
SLICE_REF = {}


def main():
    refs = {"_doc": "The reference pictures each sheet was generated with (gen.sh passes them to the image model, in this order). `frames/` is docs/images/art-overhaul/ (style frame A); `ref/slice-*.png` is a crop of the slice's approved sheet of that kind (art/slices/src/a-*.jpg, its first two columns: the proportions and the hand); `ref/<id>-design.png` is the game's own older sprite (mkrefs.py), for the costume only; `src/` is an earlier picture here."}
    for fid, f in FIGS.items():
        head = STYLE + "The character is " + f["who"] + (COSTUME if f["costume"] else "") + " " + LAYOUT.format(size=f["size"])
        (HERE / "prompts" / f"{fid}-walk.txt").write_text(head + WALK + ROWS + "\n")
        e1, e2 = DOWN if f["cls"] == "hero" else FREED
        act = ACT.format(wind=f["wind"], strike1=f["strike1"], strike2=f["strike2"], end1=e1, end2=e2)
        ahead = head.replace("Costume and colours from the third image", "The FOURTH image is this character's own walk sheet: the same design, proportions, size and pixel size exactly. Costume and colours from the third image") if f["costume"] else head.replace("The character is ", "The THIRD image is this character's own walk sheet: the same design, proportions, size and pixel size exactly. The character is ", 1)
        (HERE / "prompts" / f"{fid}-act.txt").write_text(ahead + act + ROWS + "\n")
        base = ["frames/frame-a-pixel-office.jpg", f"ref/{f['ref']}.png"] + ([f"ref/{fid}-design.png"] if f["costume"] else [])
        refs[f"{fid}-walk"] = base
        refs[f"{fid}-act"] = base + [f"src/{fid}-walk.jpg"]
    (HERE / "refs.json").write_text(json.dumps(refs, indent=1) + "\n")


if __name__ == "__main__":
    main()
