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

# The strike seen from the front and from behind (phase 1b): its own picture, `<id>-strike`, two
# rows of four (front, back): standing, windup, strike, follow-through. The first sheets drew the
# side pose in all three rows; here the blow goes to the viewer (front) and away (back).
STRIKE_STYLE = ("A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the "
                "characters inside the first reference image (a game screenshot) and as the sprites in the second reference image (this "
                "character's own approved walk sheet: copy its design, proportions, head, colours and pixel size EXACTLY; these are new "
                "poses of that same sprite): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step shading "
                "lit from the top left. A lean adult figure about four heads tall, NOT chibi. ")
STRIKE_LAYOUT = ("Lay out exactly EIGHT sprites of this one character in a grid of TWO rows and FOUR columns (four sprites in every row), "
                 "widely and evenly spaced, never touching, all at exactly the same scale (each sprite about one third of the image "
                 "height), each row standing on its own ground line. The LAST reference image is a POSE GUIDE of grey mannequins in the "
                 "same grid: copy ONLY the poses and the layout from it, never its look. ")
STRIKE_ROWS = ("TOP row: FRONT VIEW in all four sprites: the character faces the viewer squarely, shoulders square, the face fully visible, "
               "NEVER turned sideways, never in profile. The attack goes straight TOWARD THE VIEWER (down the screen). The poses, in order: "
               "1 standing still, upright, both feet flat, arms down; 2 {fw}; 3 {fs}; 4 {ff}. "
               "BOTTOM row: BACK VIEW in all four sprites: the character seen from behind, we see the back of the head and the back, NO face, "
               "never in profile. The attack goes straight AWAY from the viewer (up the screen). The poses, in order: 1 standing still seen "
               "from behind, arms down; 2 {bw}; 3 {bs}; 4 {bf}. "
               "It is the same arm that winds up and strikes: the character's own RIGHT arm (on the picture's left in the front view, on the "
               "picture's right in the back view). All as seen from the game's high three-quarter top-down camera. The design, colours, "
               "head and size are identical in all eight sprites and identical to the character's walk sheet. Background: one perfectly "
               "flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines, no frames. No text, no numbers, no labels.")


def throw(thing=""):
    t = f" holding {thing}" if thing else ""
    return dict(
        fw=f"the windup: the right arm raised high and bent back above the right shoulder, the hand beside the head{t}, about to throw, the body still facing the viewer",
        fs=f"the throw straight at the viewer: the same right arm thrust at the camera, strongly foreshortened, the hand{t} drawn LARGE in front of the chest, the body leaning toward the viewer",
        ff="the follow-through: the right arm swung down and across in front of the belly, shoulders dipped, still facing the viewer",
        bw=f"the windup seen from behind: the right arm raised high and bent, the hand beside the head{t}",
        bs=f"the throw away from the viewer: the same right arm stretched up and forward past the right side of the head, the hand{t} small and far, clearly visible above the shoulder",
        bf="the follow-through seen from behind: the right arm down in front of the body, only the elbow showing at the side, shoulders dipped forward")


SLAM = lambda what, both: dict(
    fw=f"the windup: {what} raised high over the head{' with both hands' if both else ''}, elbows out, the body facing the viewer",
    fs=f"the slam straight toward the viewer: {what} brought down in front at the camera, foreshortened and drawn LARGE in front of the belly, the body bent toward the viewer, the face still visible",
    ff=f"the follow-through: {what} low in front of the knees, knees bent, shoulders dipped, still facing the viewer",
    bw=f"the windup seen from behind: {what} raised high over the head{' with both hands' if both else ''}, elbows out",
    bs=f"the slam away from the viewer: the back bent forward (away from us), the arms reaching forward past the head so that the elbows show at both sides of the body and {what} is just visible beyond the head",
    bf="the follow-through seen from behind: bent forward, the back rounded, the head low, the arms hidden in front of the body, knees bent")
STRIKES = {
    "eerstelijns": throw(),
    "hotdesker": {k: v + " (the paper coffee cup stays in his LEFT hand, clearly visible, in this sprite too)" for k, v in throw().items()}, "de-postbode": throw("a small brown parcel"),
    "boss-manager": throw("a fan of white paper memos"), "vera": throw("a coiled grey cable"),
    "sysadmin": SLAM("both fists", True), "boss-hr": SLAM("the thick cream binder", True), "de-klant": SLAM("the right fist", False),
    "de-stagiair": dict(
        fw="the windup: crouched low facing the viewer like a sprinter, knees bent, grinning, the coffee cup held close",
        fs="the lunge straight at the viewer: the body thrown forward at the camera, the right hand with claws thrust at the viewer, foreshortened and drawn LARGE in front of the chest",
        ff="the follow-through: skidding to a stop facing the viewer, knees bent, arms out to both sides for balance",
        bw="the windup seen from behind: crouched low like a sprinter, knees bent, the back rounded",
        bs="the lunge away from the viewer: the body stretched forward up the screen, the right arm reaching up past the head, the hand visible above the shoulder",
        bf="the follow-through seen from behind: skidding to a stop, knees bent, arms out to both sides for balance"),
    "boss-kater": dict(
        fw="the windup: crouched low on bent legs facing the viewer, both arms pulled back at the sides, about to pounce",
        fs="the pounce straight at the viewer: leaping at the camera, both clawed hands thrust forward, foreshortened and drawn LARGE in front of the chest, mouth open",
        ff="the landing: crouched on all fours facing the viewer, hands on the floor in front, tail up behind",
        bw="the windup seen from behind: crouched low on bent legs, both arms pulled back at the sides, the tail curled",
        bs="the pounce away from the viewer: leaping up the screen, both arms reaching up past the head at both sides, the tail streaming down behind",
        bf="the landing seen from behind: crouched on all fours, the back rounded, the tail up"),
}

# A boss's other attacks (phase 1b): one picture per attack, `<id>-move-<attack>`, three rows of
# three (side, front, back): windup, strike, follow-through. The attack the first action sheet
# shows (the Manager's memo fan, HR's binder slam, the Hangover's pounce) is not here.
MOVE_LAYOUT = ("Lay out exactly NINE sprites of this one character in a grid of THREE rows and THREE columns, widely and evenly spaced, "
               "never touching, all at exactly the same scale (each sprite about one quarter of the image height), each row standing on "
               "its own ground line. In every row the three poses are, in order: 1 the windup: {wind}; 2 the strike: {strike}; 3 the "
               "follow-through: {follow}. TOP row: SIDE VIEW, the character facing RIGHT, the attack goes to the right. MIDDLE row: FRONT "
               "VIEW, the character faces the viewer squarely, the face visible, never in profile, the attack goes TOWARD the viewer. "
               "BOTTOM row: BACK VIEW, the character seen from behind, no face, never in profile, the attack goes AWAY from the viewer. "
               "All as seen from the game's high three-quarter top-down camera. The design, colours, head and size are identical in all "
               "nine sprites and identical to the character's walk sheet. Background: one perfectly flat solid pure green colour "
               "(#00FF00) everywhere, no shadows, no floor, no grid lines, no frames. No text, no numbers, no labels, no letters on any paper.")
MOVES = {
    "boss-manager": {
        "memo_ring": dict(wind="crouching a little, both arms crossed over the chest clutching two stacks of white paper memos",
                          strike="both arms flung wide open to both sides, white memos flying out of both hands in all directions",
                          follow="arms still spread but low, empty hands, the jacket swinging, catching his breath"),
        "mgr_dash": dict(wind="the right shoulder lowered, leaning far forward, one foot planted back, like a bull about to charge",
                         strike="charging at full speed, the body leaning steeply forward, shoulder first, the red tie streaming behind",
                         follow="skidding to a stop, leaning back, heels dug in, arms out for balance"),
    },
    "boss-hr": {
        "form_burst": dict(wind="holding the thick cream binder closed in front of her chest with both hands, glaring",
                           strike="the binder thrust forward wide open with both hands, white paper forms bursting out of it",
                           follow="snapping the binder shut in front of her with both hands, chin up"),
        "mandatory_training": dict(wind="the right arm raised straight up, the index finger pointing at the ceiling, mouth open, calling, the binder under the left arm",
                                   strike="the right arm swung down, pointing straight ahead with the index finger, commanding, the binder under the left arm",
                                   follow="the right hand on her hip, chin up, waiting, the binder under the left arm"),
    },
    "boss-kater": {
        "keyboard_spam": dict(wind="holding a grey computer keyboard up at chest height in both hands",
                              strike="hammering the keyboard furiously with the right hand held high, small grey key caps flying off it",
                              follow="the keyboard hanging low in the left hand, shoulders slumped, panting"),
        "coffee_ring": dict(wind="holding a big white coffee mug high over the head with both hands",
                            strike="spinning on one foot, the mug swung out at arm's length, brown coffee drops flying off it in an arc, the tail flying",
                            follow="dizzy and wobbling, knees bent, the mug hanging from one hand"),
        "kater_nap": dict(wind="a huge yawn: both arms stretched up, the eyes shut, the mouth wide open",
                          strike="curled up asleep on the floor like a cat, the tail wrapped round, the eyes shut",
                          follow="sitting up drowsy on the floor, rubbing one eye with a fist"),
    },
}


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
        # (the image tool takes three references at most: the frame, the figure's own walk sheet, the pose guide)
        shead = STRIKE_STYLE + "The character is " + f["who"] + " " + STRIKE_LAYOUT
        (HERE / "prompts" / f"{fid}-strike.txt").write_text(shead + STRIKE_ROWS.format(**STRIKES[fid]) + "\n")
        refs[f"{fid}-strike"] = ["frames/frame-a-pixel-office.jpg", f"src/{fid}-walk.jpg", "ref/pose-strike.png"]
    for fid, moves in MOVES.items():
        f = FIGS[fid]
        for mid, m in moves.items():
            (HERE / "prompts" / f"{fid}-move-{mid}.txt").write_text(STRIKE_STYLE + "The character is " + f["who"] + " " + MOVE_LAYOUT.format(**m) + "\n")
            refs[f"{fid}-move-{mid}"] = ["frames/frame-a-pixel-office.jpg", f"src/{fid}-walk.jpg"]
    (HERE / "refs.json").write_text(json.dumps(refs, indent=1) + "\n")


if __name__ == "__main__":
    main()
