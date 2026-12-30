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
    "de-projectmanager": dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True, who="'the Project Manager': a slim, brisk woman with dark brown hair tied up in a round bun on top of the head, a black blazer and black trousers over a white blouse, black shoes, holding ONE pale beige tablet computer clutched flat against the LEFT side of her chest with her LEFT arm (the left forearm across the body, the left hand gripping the tablet's edge) in every sprite, also while walking (only her right arm swings); nothing else in her hands. Her face is clearly visible." + POSSESSED_F,
                              wind="the right arm drawn far back behind the shoulder holding a small pink paper ticket, about to throw it, the tablet still clutched against her chest by the left arm", strike1="the same right arm whipped forward at full stretch, the pink ticket just leaving the hand, the tablet still clutched against her chest by the left arm", strike2="the follow-through: the right arm down across the body, leaning forward, the tablet still clutched against her chest by the left arm"),
    "de-scrum-master": dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True, who="'the Scrum Master': a sturdy man with short brown hair and a full brown beard, a dark headset with a microphone on his head, a dark green hoodie with a pale lanyard badge on the chest, blue jeans, brown boots. He carries NOTHING in his hands." + POSSESSED,
                            wind="the right arm drawn far back behind the shoulder, the hand holding a small fan of three pink paper tickets, about to throw it", strike1="the same right arm whipped forward at full stretch, the pink tickets just fanning out of the hand", strike2="the follow-through: the right arm down across the body, weight on the front foot"),
    # Floor 2 (phase 2, 29 Dec 2026).
    "de-developer": dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True, who="'the Developer': a young man with messy dark brown hair falling over his forehead, a charcoal grey hoodie, loose beige trousers and grey sneakers, holding ONE small open laptop (silver lid, its screen glowing pale cyan) in his LEFT hand in every sprite, at his left side, like a shield." + POSSESSED,
                         wind="the open laptop held in the left hand at his left side, the free right arm drawn far back behind the shoulder holding a small pale glowing card of code, about to throw it", strike1="the same right arm whipped forward at full stretch, the card just leaving the hand, the laptop still in the left hand", strike2="the follow-through: the right arm down across the body, leaning forward, the laptop still in the left hand"),
    "de-programmeur": dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True, who="'the Programmer': a stocky older man with untidy grey hair, a full grey beard and round glasses, a dark charcoal knitted sweater, dark grey trousers and black shoes, carrying ONE black computer keyboard clamped under his LEFT arm in every sprite (nothing else)." + POSSESSED,
                           wind="the keyboard clamped under the left arm, the free right arm drawn far back behind the shoulder, a handful of small grey key caps in the right hand, about to throw them", strike1="the same right arm whipped forward at full stretch, small grey key caps flying out of the hand, the keyboard still under the left arm", strike2="the follow-through: the right arm down across the body, leaning forward, the keyboard still under the left arm"),
    # Phase 2 (floor 3, HR).
    "de-recruiter": dict(cls="colleague", size="one fifth", ref="slice-stagiair", costume=True, who="'the Recruiter': a lean, energetic young man with swept-up brown hair in a quiff, a black jacket worn open over a plain white T-shirt, khaki trousers and white sneakers, holding ONE small white business card in his LEFT hand in every sprite (nothing else), a salesman's grin." + POSSESSED,
                         wind="crouched low and leaning forward like a sprinter, the right arm drawn back, the business card held close in the left hand, grinning", strike1="dashing forward at full stretch, the right hand thrust far out ahead, open, as if to grab a handshake", strike2="the follow-through: skidding to a stop, leaning forward, the right hand still out low"),
    "de-jurist": dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True, who="'the Lawyer': a stern older woman with grey hair pinned up in a bun, small rectangular glasses, a black trouser suit over a white blouse with a high collar, black shoes, holding ONE thick dark red law book against her chest with her LEFT hand in every sprite (nothing else)." + POSSESSED_F,
                      wind="the right arm drawn far back behind the shoulder holding a white paper form, about to throw it, the red law book held up in front of her with the left hand", strike1="the same right arm whipped forward at full stretch, the white form just leaving the fingers, the law book still in the left hand", strike2="the follow-through: the right arm down across the body, leaning forward, the law book still in the left hand"),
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
    "de-projectmanager": {k: v + " (the pale beige tablet stays clutched against her chest by her LEFT arm, clearly visible, in this sprite too)" for k, v in throw("a small pink paper ticket").items()},
    "de-scrum-master": throw("a small fan of three pink paper tickets"),
    "sysadmin": SLAM("both fists", True), "boss-hr": SLAM("the thick cream binder", True), "de-klant": SLAM("the right fist", False),
    "de-developer": {k: v + " (the open laptop stays in his LEFT hand at his left side, clearly visible, in this sprite too)" for k, v in throw("a small pale glowing card of code").items()},
    "de-programmeur": {k: v + " (the black keyboard stays clamped under his LEFT arm, clearly visible, in this sprite too)" for k, v in throw("a handful of small grey key caps").items()},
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
    "de-recruiter": dict(
        fw="the windup: crouched low facing the viewer like a sprinter, knees bent, grinning, the right hand drawn back at the hip, the business card in the left hand",
        fs="the dash straight at the viewer: the body thrown forward and down at the camera, the open right hand thrust at the viewer for a handshake, foreshortened and drawn LARGE in front of the chest, the business card still in the left hand",
        ff="the follow-through: skidding to a stop facing the viewer, knees bent, the right hand still out low, the card in the left hand",
        bw="the windup seen from behind: crouched low like a sprinter, knees bent, the back rounded, the right hand drawn back",
        bs="the dash away from the viewer: the body stretched forward up the screen, the right arm reaching up past the head, the open hand visible above the shoulder",
        bf="the follow-through seen from behind: skidding to a stop, knees bent, the right arm out low at the right side"),
    "de-jurist": {k: v + " (the thick dark red law book stays in her LEFT hand, clearly visible, in this sprite too)" for k, v in throw("a white paper form").items()},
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

# The blow with its in-betweens and the ready stance (phase 1b, second pass): `<id>-blow`, three
# rows of six (side, front, back): the ready stance (the new idle: wide, a little crouched), the
# pull-back, the contact, just after it, the recovery, the way back up. And `<id>-hurt`, three rows
# of four: the ready stance, the recoil, the stagger, the way back up. References: the figure's own
# walk sheet and action sheet (its colours and props) and a pose guide (poseguide.py).
BLOW_STYLE = ("A pixel art sprite sheet for a 2D game. The FIRST reference image is this character's own approved walk sheet and the SECOND "
              "is its approved action sheet: copy their design, proportions, head, hair, clothes, colours, shading and pixel size EXACTLY; "
              "the new sheet shows new poses of that very same sprite, in exactly those colours (not darker, not lighter, not more "
              "saturated, no new colours, no speckles). Crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step "
              "shading lit from the top left. The proportions are the walk sheet's own, measured exactly: the same LARGE head (the head "
              "with its hair is about two fifths of the standing height and nearly half as wide as the figure is tall), the same broad "
              "body, the same short legs. Never a smaller head, never a slimmer body. ")
BLOW_LAYOUT = ("Lay out exactly {n} sprites of this one character in a grid of THREE rows and {per} columns ({per} sprites in every row, "
               "count them), widely and evenly spaced, never touching, all at exactly the same scale (a standing sprite about one fifth "
               "of the image height), each row standing on its own ground line. The THIRD reference image is a POSE GUIDE of grey "
               "mannequins in the same grid: copy ONLY the poses and the layout from it, never its look. TOP row: SIDE VIEW, the character "
               "facing RIGHT in all sprites, the action goes to the right. MIDDLE row: FRONT VIEW in all sprites: the character faces the "
               "viewer squarely, the face fully visible, NEVER turned sideways, never in profile; the action goes straight TOWARD THE VIEWER "
               "(down the screen). BOTTOM row: BACK VIEW in all sprites: seen from behind, the back of the head and the back, NO face, never "
               "in profile; the action goes straight AWAY from the viewer (up the screen). All as seen from the game's high three-quarter "
               "top-down camera. ")
BLOW_END = (" {keep}The design, colours, head and size are identical in all sprites and identical to the walk sheet. Every sprite is whole: "
            "nothing is cut off. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no "
            "ground lines, no grid lines, no frames, no motion lines, no impact stars. No text, no numbers, no labels, no letters on any paper.")
READY = ("the READY STANCE: standing still but tense, like a fighter between two blows: the feet planted wide apart (clearly wider than the "
         "shoulders), both feet flat on the ground, the knees a little bent, the body a little crouched and leaning slightly forward, the arms "
         "loose and held a little away from the body{ready}")
RISE = "the way back up: straightening, half upright, the knees still bent, the feet wide, the shoulders still low, the arms coming back to the sides{rise}"


def blow_throw(hand="the bare right fist", held="", after="", ready="", rise="", out="the fist"):
    """The blow of the right arm (a punch, a throw, a lash). hand: what the right hand is; held: what it holds in the pull-back;
    out: what is at the end of the arm at the contact; after: what is seen just after."""
    return dict(
        ready=ready, rise=rise,
        s=[f"the pull-back: the body leaning back, weight on the back foot, the right arm drawn far back behind the shoulder, {hand}{held} behind the body, the left arm forward for balance",
           f"the CONTACT: a long lunge onto the front foot, the body leaning far forward, the same right arm at full stretch straight ahead at shoulder height, {out} at the end of it",
           f"just after the contact: the same lunge, the right arm already swinging down, the hand at hip height in front of the body{after}",
           "the recovery: still bent forward over the front foot, the right arm swung down across the body, the hand near the left knee"],
        d=[f"the pull-back: the body twisted, the right shoulder drawn back, {hand}{held} pulled back LOW beside the right hip, the elbow pointing out behind, the left shoulder and the left arm forward toward the viewer",
           f"the CONTACT, the blow straight at the viewer: the right shoulder dropped and thrust forward, the right arm coming at the camera strongly foreshortened, {out} drawn VERY LARGE (as large as the head), LOW at belly height and out to the side of the body, mostly CLEAR of the torso, with a thick dark outline all round it; the body leaning toward the viewer, the head lower, the face visible",
           f"just after the contact: {out} lower still, in front of the right thigh, a little smaller, the arm pointing down and forward, the shoulders dipped{after}",
           "the recovery: the right arm swung across in front of the belly to the other side, the shoulders dipped, the knees bent, still facing the viewer"],
        u=[f"the pull-back seen from behind: {hand}{held} pulled back LOW beside the right hip, toward us, the elbow sticking out to the right, the shoulders twisted",
           f"the CONTACT, the blow away from the viewer: the torso turned three-quarter to the right (we see the back and a little of the right flank, never the face), the right arm fully extended diagonally UP and OUTWARD to the right, reaching clearly PAST the outline of the head, {out} clearly visible at the end of it against the background; the body stretched forward up the screen, the right heel lifted",
           f"just after the contact: the right arm coming down, pointing out to the right side at shoulder height, the torso turning back{after}",
           "the recovery seen from behind: bent forward away from us, the back rounded, the head low, the right arm down in front of the body and hidden, only the elbow showing at the side, the knees bent"])


def blow_slam(what, both=True, ready="", rise=""):
    h = " with both hands" if both else ""
    return dict(
        ready=ready, rise=rise,
        s=[f"the pull-back: leaning back, {what} raised high over and behind the head{h}",
           f"the CONTACT: {what} slammed down in front at full stretch{h}, at chest height, the body bent far forward over the front foot",
           f"just after the contact: {what} lower, at knee height, still going down, the body bent further",
           f"the recovery: {what} low near the shins, the knees bent deep, the back rounded"],
        d=[f"the pull-back: {what} raised high above and behind the head{h}, the elbows out wide, the chest open, leaning back a little",
           f"the CONTACT, the slam straight at the viewer: {what} brought down at the camera, drawn VERY LARGE, LOW in front of the belly and hips, CLEAR of the chest, with a thick dark outline all round it; the shoulders dropped and hunched forward, the head lower, the face visible above it",
           f"just after the contact: {what} lower, in front of the knees, a little smaller, the body bent further toward the viewer",
           f"the recovery: {what} low in front of the shins, a deep knee bend, the shoulders dipped, still facing the viewer"],
        u=[f"the pull-back seen from behind: {what} drawn back down BEHIND the right shoulder: the elbows pointing up beside the head, the hands and {what} hanging low behind the neck and the upper back, toward us, drawn large and clearly visible in front of the back",
           f"the CONTACT, the slam away from the viewer: the torso turned three-quarter to the right (the back and a little of the right flank, never the face), the arms fully extended diagonally UP and OUTWARD to the right, reaching clearly PAST the outline of the head, {what} clearly visible at the end of the arms against the background; the body stretched forward up the screen",
           f"just after the contact: the arms coming down, out to the right side at shoulder height, {what} still visible at the right, the torso turning back",
           "the recovery seen from behind: bent forward away from us, the back rounded, the head low, the arms hidden in front of the body, the elbows showing at both sides, the knees bent"])


BLOWS = {
    "eerstelijns": ("throw", blow_throw()),
    "hotdesker": ("throw", blow_throw()),
    "vera": ("throw", blow_throw(hand="the right hand", held=" holding a coiled grey cable", out="the grey cable lashing out straight from the hand like a whip", after=", the grey cable trailing from the hand", rise=", the grey cable coiled up small in the right hand")),
    "de-postbode": ("throw", blow_throw(hand="the right hand", held=" holding a second small brown parcel", out="the small brown parcel just leaving the fingertips (still touching the hand)", after=", the right hand empty")),
    "boss-manager": ("throw", blow_throw(hand="the right hand", held=" holding a fan of white paper memos", out="the white memos fanning out of the hand (still touching the fingers)", after=", the last white memos leaving the open hand")),
    "de-projectmanager": ("throw", blow_throw(hand="the right hand", held=" holding a small pink paper ticket", out="the small pink ticket just leaving the fingertips (still touching the hand)", after=", the right hand empty", ready=", the tablet clutched against her chest by the left arm", rise=", the tablet clutched against her chest by the left arm")),
    "de-scrum-master": ("throw", blow_throw(hand="the right hand", held=" holding a small fan of three pink paper tickets", out="the three pink tickets just fanning out of the fingertips (still touching the hand)", after=", the right hand empty")),
    "de-developer": ("throw", blow_throw(hand="the right hand", held=" holding a small pale glowing card of code", out="the small pale card just leaving the fingertips (still touching the hand)", after=", the right hand empty", ready=", the open laptop in his left hand at his left side", rise=", the open laptop still in his left hand")),
    "de-programmeur": ("throw", blow_throw(hand="the right hand", held=" holding a handful of small grey key caps", out="small grey key caps flying out of the open hand (still close to the fingers)", after=", the right hand empty", ready=", the black keyboard clamped under his left arm", rise=", the keyboard still under his left arm")),
    "sysadmin": ("slam", blow_slam("both fists clasped together")),
    "boss-hr": ("slam", blow_slam("the thick cream binder", ready=", the binder under her left arm", rise=", the binder going back under the left arm")),
    "de-klant": ("slam", blow_slam("the big right fist", both=False)),
    "de-stagiair": ("lunge", dict(ready="", rise="",
        s=["the pull-back: crouched low like a sprinter, grinning, the cup held close",
           "the CONTACT: lunging forward at full stretch, the right clawed hand thrust out straight ahead, the back leg stretched out behind",
           "just after: touching down on the front foot, the body still stretched forward and low, the right arm dropping",
           "the recovery: skidding to a stop crouched low and leaning FORWARD (never leaning back), the knees bent deep, the right hand near the floor, the left arm out for balance"],
        d=["the pull-back: crouched low facing the viewer like a sprinter, the knees bent deep, grinning, the cup held close",
           "the CONTACT, the lunge straight at the viewer: the body thrown forward and DOWN toward the camera (not jumping up), the head low, the right clawed hand thrust at the viewer, drawn VERY LARGE, LOW at belly height and out to the side of the body, clear of the torso, with a thick dark outline all round it",
           "just after: the big clawed hand lower, in front of the right knee, a little smaller, the knees bending",
           "the recovery: crouched low facing the viewer, the knees bent deep, the arms out to both sides for balance"],
        u=["the pull-back seen from behind: crouched low like a sprinter, the knees bent deep, the back rounded",
           "the CONTACT, the lunge away from the viewer: the body stretched forward up the screen, the right arm reaching up past the head, the hand visible above the shoulder against the background",
           "just after: landing, the right arm coming down out to the right side, the knees bending",
           "the recovery seen from behind: skidding to a stop, crouched low, the knees bent deep, the arms out to both sides for balance"])),
    "boss-kater": ("lunge", dict(ready="", rise="",
        s=["the pull-back: crouched low on bent legs, the arms back, about to pounce, the tail curled",
           "the CONTACT: pouncing forward at full stretch, both arms out ahead, the tail up",
           "just after: the hands touching the floor, the body still stretched and low, the feet landing",
           "the recovery: landed on all fours, the tail up"],
        d=["the pull-back: crouched low on bent legs facing the viewer, both arms pulled back at the sides, about to pounce",
           "the CONTACT, the pounce straight at the viewer: leaping at the camera, both clawed hands thrust forward, drawn VERY LARGE and LOW at belly height, out at both sides of the body, clear of the chest, with a thick dark outline round each; the mouth open",
           "just after: landing, both hands lower, in front of the knees, a little smaller, the knees bending",
           "the recovery: crouched on all fours facing the viewer, the hands on the floor in front, the tail up behind"],
        u=["the pull-back seen from behind: crouched low on bent legs, both arms pulled back at the sides, the tail curled",
           "the CONTACT, the pounce away from the viewer: leaping up the screen, both arms reaching up past the head at both sides, the tail streaming down behind",
           "just after: landing, both arms coming down out to the sides, the knees bending",
           "the recovery seen from behind: crouched on all fours, the back rounded, the tail up"])),
    "de-recruiter": ("lunge", dict(ready=", the business card in the left hand", rise=", the business card in the left hand",
        s=["the pull-back: crouched low like a sprinter, leaning forward, grinning, the right arm drawn back behind the hip, the business card held close in the left hand",
           "the CONTACT: dashing forward at full stretch, the open right hand thrust out straight ahead at chest height as if to grab a handshake, the back leg stretched out behind",
           "just after: touching down on the front foot, the body still stretched forward and low, the right arm dropping",
           "the recovery: skidding to a stop crouched low and leaning FORWARD (never leaning back), the knees bent deep, the right hand low, the left arm with the card out for balance"],
        d=["the pull-back: crouched low facing the viewer like a sprinter, the knees bent deep, grinning, the right hand drawn back at the right hip, the card in the left hand",
           "the CONTACT, the dash straight at the viewer: the body thrown forward and DOWN toward the camera (not jumping up), the head low, the open right hand thrust at the viewer, drawn VERY LARGE, LOW at belly height and out to the side of the body, clear of the torso, with a thick dark outline all round it",
           "just after: the big open hand lower, in front of the right knee, a little smaller, the knees bending",
           "the recovery: crouched low facing the viewer, the knees bent deep, the arms out to both sides for balance, the card still in the left hand"],
        u=["the pull-back seen from behind: crouched low like a sprinter, the knees bent deep, the back rounded, the right elbow drawn back",
           "the CONTACT, the dash away from the viewer: the body stretched forward up the screen, the right arm reaching up past the head, the open hand visible above the shoulder against the background",
           "just after: landing, the right arm coming down out to the right side, the knees bending",
           "the recovery seen from behind: skidding to a stop, crouched low, the knees bent deep, the arms out to both sides for balance"])),
    "de-jurist": ("throw", blow_throw(hand="the right hand", held=" holding a white paper form", out="the white paper form just leaving the fingertips (still touching the hand)", after=", the right hand empty", ready=", the red law book held against her chest with the left hand", rise=", the red law book against her chest in the left hand")),
}
# What a figure carries or wears that must not change from sprite to sprite.
KEEP = {
    "eerstelijns": "He carries nothing; the dark headset with its microphone is on his head in every sprite. ",
    "hotdesker": "The paper coffee cup stays in his LEFT hand, clearly visible, in EVERY sprite (also from behind, where it shows at his left side); his hair is the same dark blue in every sprite. ",
    "sysadmin": "His square glasses stay on in every front and side sprite; the hoodie is the same bright green and the shoes the same dark green in every sprite. ",
    "vera": "Her hair is the same purple bob in every sprite, the pale goggles stay pushed up on her head. ",
    "de-klant": "The cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "de-stagiair": "The paper coffee cup stays in his LEFT hand, clearly visible, in EVERY sprite; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "de-postbode": "The small brown parcel stays under his LEFT arm, clearly visible, in EVERY sprite; the cap stays on; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "de-projectmanager": "The pale beige tablet stays clutched against the left side of her chest by her LEFT arm, clearly visible, in EVERY sprite (also from behind, where only its edge and her left elbow show at her left side; it never hangs at her hip, it never moves to the right hand); the round hair bun stays on top of her head; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "de-scrum-master": "The dark headset with its microphone stays on his head and the full beard on his face in every sprite; the hoodie is the same dark green in every sprite; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "boss-manager": "The brown leather folder stays in his LEFT hand in every sprite; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite; his hair is slicked back with no loose curl. ",
    "boss-hr": "Her glasses stay on; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite; her big curly red hair keeps its shape. ",
    "boss-kater": "The hood with its two cat ears keeps its round shape in every sprite, also from behind; the tail is there in every sprite; the cyan eyes glow and the violet tentacles curl from behind the collar. ",
    "de-developer": "The open laptop stays in his LEFT hand, clearly visible, in EVERY sprite (also from behind, where it shows at his left side, the picture's left); his messy brown hair keeps its shape; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "de-programmeur": "The black keyboard stays clamped under his LEFT arm, clearly visible, in EVERY sprite (also from behind, at the picture's left side); his round glasses and grey beard stay; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "de-recruiter": "The small white business card stays in his LEFT hand, clearly visible, in EVERY sprite (also from behind, where it shows at his left side); his brown quiff keeps its shape; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
    "de-jurist": "The thick dark red law book stays in her LEFT hand, clearly visible, in EVERY sprite (also from behind, where it shows at her left side); her glasses stay on and her grey bun keeps its shape; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ",
}
# A second try of a blow picture, `<id>-blow2`, kept beside the first for single poses (fixes "src": "blow2:k"): what was added to the text.
# ... and poses asked for differently in the second try: (row, pose of the four between ready stance and way back up) -> text.
POSE2 = {"de-klant": {("u", 0): "the pull-back seen from behind: the body coiled, the big right fist pulled back LOW beside the right hip, toward us, drawn large, the elbow sticking far out to the right, the shoulders twisted (the fist is NOT raised)"}}
KEEP2 = {"de-klant": "", "vera": "In poses 2, 3, 4, 5 and 6 of EVERY row the grey cable is in her right hand, clearly visible (in the recovery it hangs from the hand to the floor). "}
HURT_POSES = dict(
    s=["the IMPACT of a hit that came from the right: the upper body and the head thrown backwards (to the left), the chin up, the eyes shut, the mouth open, both arms flung forward, the front foot leaving the floor",
       "the stagger: one foot stepped far back, the knees bent, the body hunched and curled forward, the arms pulled in front of the chest, the head down, the eyes still shut; still facing right",
       "the way back up: half upright, the knees still bent, the shoulders low, the arms coming down to the sides, the eyes open again, still facing right"],
    d=["the IMPACT of a hit that came from the viewer's side: knocked back AWAY from the viewer: the chest pushed back, the head tilted back with the chin up, the eyes shut, the mouth open, both arms flung up and out to both sides; still facing the viewer squarely",
       "the stagger: the knees bent, the feet wide, the body hunched and curled forward, both arms pulled up in front of the chest as a guard, the head down, the eyes still shut; still facing the viewer squarely",
       "the way back up: half upright, the knees still bent, the shoulders low, the arms coming down to the sides, the eyes open again; facing the viewer"],
    u=["the IMPACT seen from behind: knocked back TOWARD the viewer: the back arching toward us, the head tipped back, both arms flung up and out to both sides; still seen squarely from behind",
       "the stagger seen from behind: the knees bent, the feet wide, the back hunched and rounded, the elbows out at both sides, the head sunk between the shoulders",
       "the way back up seen from behind: half upright, the knees still bent, the shoulders low, the arms coming down to the sides"])


# The side row of the blow has its own picture, `<id>-side` (two rows of three, in reading order: the same six poses):
# in the three-row picture the model draws the side row as a flat, slim profile with a small head, which is not the
# walk sheet's three-quarter side view.
SIDE_LAYOUT = ("Lay out exactly EIGHT sprites of this one character in a grid of TWO rows and FOUR columns (four sprites in every row), in "
               "reading order (top row: poses 1, 2, 3, 4; bottom row: poses 5, 6, 7, 8), widely and evenly spaced, never touching, all at "
               "exactly the same small scale (a standing sprite about one fifth of the image height, so most of the sheet is empty "
               "background), each row standing on its own ground line. The THIRD reference image is a POSE GUIDE of grey mannequins in the "
               "same grid: copy ONLY the poses, the sizes and the layout from it, never its look. ALL eight sprites are in the SIDE VIEW of "
               "the TOP ROWS of the walk sheet and of the action sheet, exactly as there: the character faces RIGHT, the head exactly as "
               "LARGE as there (about two fifths of the standing height) and turned a little toward the viewer as it is there, the body as "
               "broad as there. Never a flat thin profile, never a front view, never a smaller head. The action goes to the right. The pull-back, the contact and the recovery are the action sheet's top-row windup, "
               "strike and follow-through: draw them as they are there; the other poses are the drawings between them. All as seen from "
               "the game's high three-quarter top-down camera. ")


def side_text(fid):
    b = BLOWS[fid][1]
    r = READY.format(ready=b["ready"])
    p = [r, "the way into the pull-back: halfway between pose 1 and pose 3: the weight shifting back, the arm (or the body) only half way into the pull-back",
         b["s"][0], b["s"][1], b["s"][2], b["s"][3], RISE.format(rise=b["rise"]), "the READY STANCE again, exactly as pose 1"]
    return "The eight poses in order: " + "; ".join(f"{i + 1} {t}" for i, t in enumerate(p)) + "."


# A boss's other attacks with their in-betweens (second pass): `<id>-mv-<attack>`, three rows of five (side, front,
# back): the windup, the blow, just after it, the follow-through, the way back up. The first picture of the attack
# (`<id>-move-<attack>`) is a reference: what was good there is drawn again.
MV_LAYOUT = ("Lay out exactly FIFTEEN sprites of this one character in a grid of THREE rows and FIVE columns (five sprites in every row, "
             "count them), widely and evenly spaced, never touching, all at exactly the same scale (a standing sprite about one fifth of "
             "the image height), each row standing on its own ground line. The THIRD reference image is an earlier sheet of this same "
             "attack (three rows of three: windup, blow, follow-through): keep its design and what reads well in it, and draw the attack "
             "again as described here, with the two drawings in between. In every row the five poses are, in order: 1 the WINDUP: {wind}; "
             "2 the BLOW: {strike}; 3 just after the blow: {after}; 4 the follow-through: {follow}; 5 the way back up: {rise}. TOP row: "
             "SIDE VIEW as in the walk sheet's top row, the character facing RIGHT, the attack goes to the right. MIDDLE row: FRONT VIEW, "
             "the character faces the viewer squarely, the face visible, never in profile, the attack goes TOWARD the viewer. BOTTOM row: "
             "BACK VIEW, seen from behind, no face, never in profile, the attack goes AWAY from the viewer. All as seen from the game's "
             "high three-quarter top-down camera. ")
UP = "straightening up, half upright, the knees still bent, the arms coming back to the sides"
MV = {
    "boss-manager": {
        "memo_ring": dict(wind="crouching a little, both arms crossed over the chest clutching two stacks of white paper memos",
                          strike="both arms flung wide open to both sides, white memos flying out of both hands in all directions (every memo whole, well inside the picture)",
                          after="the arms still wide but dropping, the last white memos leaving the open hands, the body starting to sag",
                          follow="arms spread low, empty hands, the jacket swinging, catching his breath", rise=UP),
        "mgr_dash": dict(wind="crouched LOW like a bull about to charge: the knees bent deep, the right shoulder dropped far forward, the head down, one foot scraping back",
                         strike="charging at full speed in a long stride, both feet off the ground, the body leaning steeply forward, shoulder first, the red tie streaming behind (front view: the lowered shoulder and the head come at the viewer, large and low; back view: the body leans away up the screen, the sole of the back foot showing)",
                         after="still running but braking: the front foot planted hard, the body rearing up, the arms starting to spread",
                         follow="skidding to a stop, leaning back, heels dug in, arms out for balance", rise=UP),
    },
    "boss-hr": {
        "form_burst": dict(wind="holding the thick cream binder closed in front of her chest with both hands, glaring",
                           strike="the binder thrust forward wide open with both hands, white paper forms bursting out of it (in the back view: the body turned three-quarter, the open binder and the forms visible beyond her shoulder)",
                           after="the binder still open in both hands but lower, the last white forms flying off",
                           follow="snapping the binder shut in front of her with both hands, chin up",
                           rise="the binder going back under her left arm, straightening up, the knees still a little bent"),
        "mandatory_training": dict(wind="the right arm raised straight up, the index finger pointing at the ceiling, mouth open, calling, the binder under the left arm",
                                   strike="the right arm swung down, pointing straight ahead with the index finger, commanding, leaning in, the binder under the left arm (front view: pointing straight at the viewer, the arm foreshortened, the hand with its pointing finger drawn VERY LARGE, low at belly height and clear of the torso, with a thick dark outline; back view: the arm stretched up the screen past the head, the hand visible beyond the shoulder)",
                                   after="the arm still stretched out but lower, the finger pointing down at the floor ahead",
                                   follow="the right hand on her hip, chin up, waiting, the binder under the left arm", rise=UP),
    },
    "boss-kater": {
        "keyboard_spam": dict(wind="a grey computer keyboard raised high over the head in both hands, the body stretched up",
                              strike="the keyboard smashed DOWN, LOW in front of the knees, with both hands, breaking in two right there, small grey key caps flying up from it, the body bent far forward",
                              after="the two halves of the keyboard low near the floor in both hands, the key caps falling",
                              follow="the broken keyboard hanging low in the left hand, the shoulders slumped, panting", rise=UP),
        "coffee_ring": dict(wind="a big white coffee mug in the RIGHT hand, drawn back low behind the right hip, the body twisted, about to swing it (the mug is never on or over the head)",
                            strike="spinning on one foot, the mug in the same RIGHT hand swung out at arm's length at shoulder height, brown coffee drops flying off it in an arc, the tail flying",
                            after="the spin slowing, the arm with the mug swinging lower, the last drops flying",
                            follow="dizzy and wobbling, the knees bent, the mug hanging from the same right hand", rise=UP),
        "kater_nap": dict(wind="a huge yawn: both arms stretched up, the eyes shut, the mouth wide open",
                          strike="curled up asleep on the floor like a cat, the tail wrapped round, the eyes shut",
                          after="waking: propped up on one arm on the floor, the head lifting, the eyes half open",
                          follow="sitting up drowsy on the floor, rubbing one eye with a fist",
                          rise="getting up: on one knee, one hand on the floor, pushing up"),
    },
}
# One more drawing for the nap: the way down (the engine may play it at the start of the blow: figures.json "drop").


def blow_text(fid, second=False):
    kind, b = BLOWS[fid]
    rows = []
    for key, name in (("s", "TOP row (side view)"), ("d", "MIDDLE row (front view)"), ("u", "BOTTOM row (back view)")):
        mid = [POSE2.get(fid, {}).get((key, i), t) if second else t for i, t in enumerate(b[key])]
        p = [READY.format(ready=b["ready"])] + mid + [RISE.format(rise=b["rise"])]
        rows.append(f"{name}, the six poses in order: " + "; ".join(f"{i + 1} {t}" for i, t in enumerate(p)) + ".")
    return " ".join(rows)


# Said again in every pose of the hit: what the model else leaves out when the arms fly.
HURT_NOTE = {
    "hotdesker": " (the paper coffee cup still held in his left hand, clearly visible)",
    "de-stagiair": " (the paper coffee cup still held in his left hand, clearly visible; the violet tentacles still at the collar)",
    "de-postbode": " (ONLY the free right arm moves: the left arm stays clamped on the small brown parcel at his left side, the parcel clearly visible in this sprite; the cap still on)",
    "de-projectmanager": " (the pale beige tablet still clutched against her chest by her left arm, clearly visible, NEVER dropped; the hair bun still on top)",
    "de-scrum-master": " (the headset still on his head; the violet tentacles still at the collar)",
    "sysadmin": " (he still wears his big square black-rimmed glasses: draw them clearly on the face, the shut eyes behind them)",
    "boss-manager": " (the brown leather folder still in his left hand; the violet tentacles still at the collar)",
    "boss-hr": " (the glasses still on; the cream binder still under her left arm)",
    "boss-kater": " (the hood with its two cat ears still round; the tail showing)",
    "de-developer": " (ONLY the free right arm moves: the left hand keeps hold of the open laptop at his left side, the laptop clearly visible in this sprite)",
    "de-programmeur": " (ONLY the free right arm moves: the left arm stays clamped on the black keyboard at his left side, the keyboard clearly visible in this sprite; the glasses still on)",
    "de-recruiter": " (the small white business card still in his left hand; the violet tentacles still at the collar)",
    "de-jurist": " (ONLY the free right arm moves: the left hand keeps the thick dark red law book against her chest, clearly visible in this sprite; the glasses still on)",
}


# A figure whose hands are never free (phase 2) flinches with what it holds: its own hit poses.
HURT_OWN = {}


def hurt_text(fid):
    rows = []
    for key, name in (("s", "TOP row (side view)"), ("d", "MIDDLE row (front view)"), ("u", "BOTTOM row (back view)")):
        p = [READY.format(ready=BLOWS[fid][1]["ready"])] + [t + HURT_NOTE.get(fid, "") for t in HURT_OWN.get(fid, HURT_POSES)[key]]
        rows.append(f"{name}, the four poses in order: " + "; ".join(f"{i + 1} {t}" for i, t in enumerate(p)) + ".")
    return " ".join(rows)



# Third pass (motion gate 3): `<id>-fix` (and a boss's `<id>-fix2`): the single poses the review asked for again. Rows of
# four; every row names its own view and starts with the ready stance (the build takes the picture's scale from it).
# References: the walk sheet, the action sheet and the picture whose poses these replace.
VIEW = {"s": "SIDE VIEW as in the walk sheet's top row: the character faces RIGHT in all four sprites, the head as large as there and turned a little toward the viewer, the action goes to the right",
        "d": "FRONT VIEW in all four sprites: the character faces the viewer squarely, the face fully visible, never in profile; the action goes straight TOWARD THE VIEWER (down the screen)",
        "u": "BACK VIEW in all four sprites: seen from behind, the back of the head and the back, NO face, never in profile; the action goes straight AWAY from the viewer (up the screen)"}
FIX_LAYOUT = ("Lay out exactly {n} sprites of this one character in a grid of {rows} rows and FOUR columns (four sprites in every row, count "
              "them), widely and evenly spaced, never touching, all at exactly the same small scale (a standing sprite about one fifth of "
              "the image height, so most of the sheet is empty background), each row standing on its own ground line. The THIRD reference "
              "image is an earlier sheet of this same action: keep its design and scale; the poses asked for here are drawn anew, as "
              "described. All as seen from the game's high three-quarter top-down camera. ")
R1 = lambda fid, extra="": READY.format(ready=BLOWS[fid][1]["ready"]) + extra
FIX = {
    "de-klant-fix": dict(fid="de-klant", ref="blow", rows=[
        ("u", ["{ready}", "the way into the pull-back seen from behind: the right fist rising to shoulder height on the right, the elbow out to the right, the weight shifting back toward us",
               "the PULL-BACK seen from behind: the big right fist raised HIGH beside the head, on the right of the head and level with its top, clearly visible above the right shoulder, the elbow sticking out to the right, the body leaning back toward us, the left arm low",
               "just after the blow, seen from behind: the body bent forward away from us, the right arm swung down in front of the body so only its elbow shows at the right side, the right shoulder dropped, the left arm hanging at the left side (the hands are NOT at the shoulders)"]),
        ("u", ["{ready}", "the same way into the pull-back, drawn again: the right fist at shoulder height on the right, the elbow out",
               "the same PULL-BACK, drawn again: the right fist raised high beside the right of the head, the elbow out to the right, leaning back",
               "the same pose just after the blow, drawn again: bent away from us, the right arm down in front, only the elbow showing"])]),
    "sysadmin-fix": dict(fid="sysadmin", ref="blow", rows=[
        ("d", ["{ready}", "the CONTACT of a two-handed overhead slam straight at the viewer: both fists joined into one big double fist, slammed down and thrust toward the camera, strongly foreshortened: the joined fists drawn VERY LARGE (as large as his whole face), low and forward, in front of his belly and thighs, the arms short behind them, the body bent toward the viewer, the head lowered, the knees bent",
               "just after the contact: the same joined double fist, still VERY LARGE, lower still: in front of the knees, almost on the floor, the body bent deep toward the viewer",
               "the recovery: still bent forward, the two large fists coming apart at knee height, the knees bent, the head coming up"]),
        ("u", ["{ready} (seen from behind)", "the windup seen from behind: both fists joined and raised high over the head, the elbows out, the back arched",
               "the CONTACT seen from behind: the joined fists slammed down in front of him, away from us: the body bent far forward away from the viewer, so the round back fills the sprite and the head sits low between the shoulders, BOTH elbows sticking out to the left and to the right, both hands hidden in front of the body (no arm stretched to one side)",
               "the recovery seen from behind: still bent forward, both arms hanging in front, both elbows showing at the sides, the knees bent"])]),
    "vera-fix": dict(fid="vera", ref="blow", rows=[
        ("d", ["{ready}", "the pull-back: the right arm raised and bent, the hand beside the head holding a coiled grey cable, the body facing the viewer",
               "the CONTACT of a cable whip straight at the viewer: the right arm thrust at the camera, foreshortened, the fist drawn large in front of the chest, and the grey cable lashing from that fist STRAIGHT DOWN the picture toward the viewer: one clear thick grey line from the fist down past her feet to well below them, its tip the thickest part. The cable does NOT go sideways",
               "just after: the right arm low in front of her, the grey cable from the right hand lying straight down the picture on the floor in front of her feet, toward the viewer"]),
        ("u", ["{ready} (seen from behind)", "just after the blow, seen from behind: the right arm still out to the upper right, lowered to shoulder height, the grey cable hanging from the RIGHT hand (the picture's right side), falling",
               "the recovery seen from behind: bent a little forward, the right arm down at her right side, the grey cable hanging from the RIGHT hand down to the floor on the picture's right side",
               "the way back up seen from behind: straightening, the grey cable coiled in the RIGHT hand at the right hip (the picture's right side)"])]),
    "de-stagiair-fix": dict(fid="de-stagiair", ref="blow", rows=[
        ("d", ["{ready}", "the LEAP straight at the viewer: diving headfirst toward the camera, off the ground, strongly foreshortened: the head and shoulders large and low, BOTH arms stretched out toward the viewer to the lower left and lower right, both hands drawn LARGE (the paper cup in his left hand, on the picture's right), the body and the legs small behind and above the head, the feet up in the air",
               "the same leap a moment later, drawn again: still in the air, lower, both large hands reaching at the viewer, the cup in the left hand",
               "the landing: on hands and feet facing the viewer, crouched very low, the head up, the cup still in the left hand"]),
        ("u", ["{ready} (seen from behind)", "the LEAP away from the viewer, seen from behind: diving up the screen, off the ground, the body stretched out and foreshortened, the soles of both white sneakers toward us and large, both arms stretched forward past the head, the paper cup in his LEFT hand (the picture's left side)",
               "the same leap a moment later, drawn again, seen from behind, the cup in the LEFT hand (the picture's left side)",
               "the landing seen from behind: crouched low on hands and feet, the cup in the LEFT hand (the picture's left side)"])]),
    "de-postbode-fix": dict(fid="de-postbode", ref="blow", keep="There is only ONE parcel in every sprite, never two; the cap stays on; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ", rows=[
        ("d", ["{ready}, the one small brown parcel under his left arm", "the pull-back: he has taken that ONE parcel in his right hand: the right arm raised and bent, the parcel in the hand beside the head; the left arm is EMPTY, held out a little for balance (no parcel under the left arm, no second parcel)",
               "the throw straight at the viewer: the right arm thrust at the camera, foreshortened, the ONE parcel just leaving the hand, drawn large in front of the chest; the left arm empty (no second parcel)",
               "just after the throw: the right arm swung down across the belly, BOTH hands empty, no parcel anywhere"]),
        ("u", ["{ready} (seen from behind), the one small brown parcel under his left arm (the picture's left side)", "the pull-back seen from behind: that ONE parcel now in the right hand, raised beside the head on the picture's right; the left arm EMPTY, held out a little (no parcel at the left side)",
               "the throw away from the viewer: the right arm stretched up and forward past the right side of the head, the ONE parcel just above the hand; the left arm empty",
               "just after the throw, seen from behind: the right arm down in front, BOTH hands empty, no parcel anywhere"])]),
    "boss-hr-fix": dict(fid="boss-hr", ref="blow", keep="There is only ONE cream binder; her glasses stay on; the cyan eyes glow and the violet tentacles curl from behind the collar; her big curly red hair keeps its shape. ", rows=[
        ("u", ["{ready} (seen from behind)", "the PULL-BACK seen from behind: the thick cream binder gripped in both hands and pulled back LOW beside her right hip (the picture's lower right), toward us, clearly visible, the body coiled and twisted, the knees bent",
               "the CONTACT seen from behind: both arms thrust up and forward at full stretch, the cream binder held HIGH ABOVE her head, far above the hair, clearly visible, the body stretched up and away from us",
               "just after the blow, seen from behind: bent forward away from us, both arms down in front, the cream binder low in front of her, one end of it still clearly visible beside her right hip"]),
        ("s", ["{ready}", "the way into the windup: the cream binder gripped in both hands and lifted to CHEST height in front of her, on its way up, the elbows bent",
               "a moment later: the binder lifted to FOREHEAD height, just in front of and above the face, still rising, the body starting to lean back",
               "the windup: the binder raised high over her head with both hands, leaning back"])]),
    "boss-hr-fix2": dict(fid="boss-hr", ref="mv-mandatory_training", keep="The cream binder stays under her LEFT arm in every sprite (in the side view at her far side as in the walk sheet, in the front view on the picture's right, in the back view on the picture's left); her glasses stay on; the cyan eyes glow and the violet tentacles curl from behind the collar. ", rows=[
        ("s", ["{ready}", "the POINT: the right arm thrust straight out to the right at shoulder height, the index finger pointing, the body leaning in, the mouth open, commanding",
               "the follow-through: STILL facing right exactly as before (not turned to the viewer), the pointing arm lowering to hip height",
               "the way back up: STILL facing right, straightening, the right arm coming back to her side"]),
        ("d", ["{ready}", "the POINT straight at the viewer: the right arm thrust at the camera, strongly foreshortened, the pointing hand with its index finger drawn VERY LARGE, low and to the side: in front of her right shoulder and chest on the picture's LEFT, well clear of the face (the face is fully visible, nothing in front of it), the mouth open, commanding",
               "the follow-through: the pointing hand still large, lowering beside her right hip on the picture's left",
               "the way back up: straightening, the right arm coming back to her side"]),
        ("u", ["{ready} (seen from behind)", "the POINT away from the viewer: the right arm stretched up and forward to the upper right, at full stretch, the pointing hand and index finger clearly visible well above the right shoulder, beside the hair",
               "the follow-through seen from behind: the arm lowering on the right side, still stretched",
               "the way back up seen from behind: straightening, the right arm coming back to her side"])]),
    "boss-kater-fix": dict(fid="boss-kater", ref="mv-kater_nap", rows=[
        ("s", ["{ready}", "falling asleep on his feet: the end of a big yawn, the eyes closing, the head nodding forward, the arms dropping, the knees buckling, the body sinking to half its height",
               "going down for a nap: on his knees and elbows, curling down onto the floor, the back round, the head almost on the floor, the eyes shut, the tail curling round",
               "curled up asleep on the floor like a cat, exactly as in the third reference image"]),
        ("d", ["{ready}", "falling asleep on his feet, facing the viewer: the eyes closing, the head nodding, the arms dropping, the knees buckling, the body sinking to half its height",
               "going down for a nap, facing the viewer: on his knees, bent over forward, curling down onto the floor, the back round, the head low, the eyes shut",
               "curled up asleep on the floor like a cat, the face toward the viewer, as in the third reference image"]),
        ("u", ["{ready} (seen from behind)", "falling asleep on his feet, seen from behind: the head with its two cat ears nodding forward, the arms dropping, the knees buckling, the body sinking to half its height",
               "going down for a nap, seen from behind: on his knees, bent over forward, curling down onto the floor, the back round, the two cat ears low, the tail curling round",
               "curled up asleep on the floor like a cat, seen from behind, as in the third reference image"])]),
    "de-programmeur-fix": dict(fid="de-programmeur", ref="blow", keep="There is only ONE black keyboard, always clamped under his LEFT arm (on the picture's RIGHT in the front view, on the picture's LEFT in the back view); his round glasses and grey beard stay; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ", rows=[
        ("d", ["{ready}", "the pull-back: the right arm drawn back LOW beside the right hip (on the picture's LEFT), a handful of small grey key caps in that hand, the elbow out behind, the left shoulder forward with the keyboard clamped under the left arm",
               "the CONTACT, the throw straight at the viewer: the right shoulder thrust forward, the right arm coming at the camera strongly foreshortened, the open right hand drawn VERY LARGE (as large as the head), LOW at belly height on the picture's LEFT, clear of the torso, small grey key caps flying out of it toward the viewer; the body leaning toward the viewer, the face visible; the keyboard still under the left arm on the picture's right",
               "just after the throw: the large open right hand lower, in front of the right thigh on the picture's left, empty, the shoulders dipped, the keyboard still under the left arm"]),
        ("u", ["{ready} (seen from behind), the black keyboard under his left arm on the picture's LEFT", "the pull-back seen from behind: the right hand with the key caps pulled back LOW beside the right hip on the picture's RIGHT, toward us, the elbow sticking out to the right, the keyboard under the left arm on the picture's LEFT",
               "the CONTACT, the throw away from the viewer: the torso turned three-quarter to the right (the back and a little of the right flank, never the face), the right arm fully extended diagonally UP and OUTWARD to the right, reaching clearly PAST the outline of the head, the hand open, small grey key caps flying away up the screen; the keyboard still under the left arm on the picture's LEFT",
               "just after the throw, seen from behind: the right arm coming down, pointing out to the right side at shoulder height, the hand empty, the keyboard still under the left arm on the picture's LEFT"])]),
    "de-recruiter-fix": dict(fid="de-recruiter", ref="blow", keep="The small white business card stays in his LEFT hand in every sprite (from the front on the picture's right, from behind on the picture's left); the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. Every pose stands UPRIGHT on its feet: never kneeling, never on hands and knees, never crouched low. ", rows=[
        ("s", ["{ready}", "just after the dash, seen from the side: still UPRIGHT, carried forward by the run, one foot planted ahead, the knees a little bent, the body leaning forward, the right arm swinging down, the card in the left hand",
               "the recovery: an off-balance stumble on his feet, UPRIGHT (the head as high as in the walk, only the knees bent), one foot stepped forward to catch himself, the body tipping forward, both arms out for balance, the card in the left hand",
               "the way back up: straightening, the feet apart, the shoulders coming up, the arms coming back to the sides"]),
        ("d", ["{ready}", "just after the dash, facing the viewer: still UPRIGHT, one foot planted toward the viewer, the knees a little bent, the right hand swinging down at the right hip, the card in the left hand",
               "the recovery facing the viewer: an off-balance stumble on his feet, UPRIGHT (the head nearly as high as standing, only the knees bent), the feet apart, both arms out to the sides for balance, the card in the left hand",
               "the way back up facing the viewer: straightening, the arms coming back to the sides"]),
        ("u", ["{ready} (seen from behind)", "just after the dash, seen from behind: still UPRIGHT, one foot planted ahead away from us, the right arm coming down on the picture's right, the card in the left hand on the picture's left",
               "the recovery seen from behind: an off-balance stumble on his feet, UPRIGHT, only the knees bent, both arms out to the sides for balance, the card in the left hand on the picture's left",
               "the way back up seen from behind: straightening, the arms coming back to the sides"])]),
    "de-recruiter-fix2": dict(fid="de-recruiter", ref="side", keep="The small white business card is in his hand in every sprite; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ", rows=[
        ("s", ["{ready}", "the DASH seen fully from the side: a long lunge to the right at full stretch, the body almost horizontal, the head in PROFILE facing right (we see one eye, the nose and the chin in profile, the back of the head on the left), the right arm stretched straight ahead at shoulder height holding the small white business card out between two fingers, clearly visible at the end of the arm, the back leg stretched out behind",
               "the same dash a moment later, drawn again: the head in PROFILE facing right, the business card held out at the end of the straight right arm",
               "landing from the dash, seen from the side: upright again, the head in PROFILE facing right, one foot planted ahead, the right arm coming down with the card still in the hand"]),
        ("s", ["{ready}", "the same DASH drawn once more: a long lunge to the right, the body almost horizontal, the head in PROFILE facing right, the white business card held out at the end of the straight right arm",
               "the same dash a moment later, the head in PROFILE facing right, the card at the end of the straight right arm",
               "landing from the dash, upright, the head in PROFILE facing right, the card still in the right hand"])]),
}


def fix_text(name):
    f = FIX[name]
    fid = f["fid"]
    rows = []
    for i, (view, poses) in enumerate(f["rows"]):
        p = [t.replace("{ready}", READY.format(ready=BLOWS[fid][1]["ready"])) for t in poses]
        rows.append(f"Row {i + 1} of the grid: {VIEW[view]}. Its four poses in order: " + "; ".join(f"{k + 1} {t}" for k, t in enumerate(p)) + ".")
    n = {2: ("EIGHT", "TWO"), 3: ("TWELVE", "THREE")}[len(f["rows"])]
    who = FIGS[fid]["who"].replace("carrying ONE small brown cardboard parcel under his LEFT arm in every sprite (nothing else, no bag)", "who carries ONE small brown cardboard parcel (under his left arm when he stands; nothing else, no bag)")
    return (BLOW_STYLE + "The character is " + who + " " + FIX_LAYOUT.format(n=n[0], rows=n[1]) + " ".join(rows)
            + BLOW_END.format(keep=f.get("keep", KEEP[fid])))

# ---- Phase 2, floor 4: the Chief Purpose Officer (boss-purpose). Added as assignments, so the tables above stay as they were.
TABLET = "a large black tablet with a glowing white screen"
FIGS["boss-purpose"] = dict(
    cls="boss", size="one quarter", ref="slice-pm", costume=True,
    who=("'the Chief Purpose Officer', a boss, taller and broader than an ordinary colleague: a slick, smiling man with short dark-brown "
         "swept hair, a fitted charcoal-grey suit jacket and trousers over a white T-shirt with a small red heart on the chest, a long "
         "rainbow-striped scarf (red, orange, yellow, green, blue, violet stripes) hanging round his neck down to his waist on both sides, "
         "white sneakers. He holds " + TABLET + " HIGH OVER HIS HEAD with BOTH hands in every sprite, like a placard, the glowing screen "
         "facing where he faces, his face fully visible under it; when he walks his arms stay up holding it (they do not swing), only the legs and the scarf move." + POSSESSED),
    wind="the tablet swung back behind the head with both hands, the elbows high, leaning back, about to thrust it",
    strike1="the tablet thrust forward at full stretch with both hands at head height, its glowing screen facing forward, leaning in, grinning",
    strike2="the follow-through: the tablet lowered in front of the chest with both hands, leaning forward",
    freed=("freed and dazed: the same person but NOT possessed any more (normal eyes, no tentacles), swaying, the tablet hanging low in front of him in both hands",
           "freed and relieved: not possessed (normal eyes, no tentacles), standing upright, the tablet held against his chest with both hands, a small smile"))
STRIKES["boss-purpose"] = dict(
    fw="the windup: the tablet swung back behind the head with both hands, the elbows high and wide, the body facing the viewer, leaning back",
    fs="the thrust straight at the viewer: the tablet pushed at the camera with both hands at full stretch, foreshortened and drawn LARGE in front of the chest, its glowing screen facing the viewer, the face visible above it",
    ff="the follow-through: the tablet lowered in front of the belly with both hands, shoulders dipped, still facing the viewer",
    bw="the windup seen from behind: the tablet swung back behind the head with both hands, the elbows high and wide",
    bs="the thrust away from the viewer: both arms stretched up and forward past the head, the tablet held at full stretch high above and beyond the head, its black back toward us",
    bf="the follow-through seen from behind: bent forward a little, the tablet lowered in front of him and hidden, only the elbows showing at both sides")
BLOWS["boss-purpose"] = ("slam", blow_slam("the large glowing tablet", ready=", except that both hands hold the large tablet high over his head",
                                           rise=", the tablet going back up over his head in both hands"))
KEEP["boss-purpose"] = ("The large black tablet with the glowing white screen is held in BOTH hands in EVERY sprite (over his head when he stands, "
                        "walks or is hit; never in one hand, never dropped, never a second tablet); the rainbow scarf hangs from his neck in every "
                        "sprite; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. ")
HURT_NOTE["boss-purpose"] = " (the tablet still gripped in BOTH hands, clearly visible; the rainbow scarf hanging from his neck)"
MOVES["boss-purpose"] = {
    "cause_call": dict(wind="the tablet raised high overhead with both hands, the body stretched up on tiptoe, the mouth wide open, calling out",
                       strike="the tablet swept down toward himself in a big beckoning arc with both hands, held at chest level with the glowing screen out, leaning back, grinning",
                       follow="the tablet hugged to his chest with both hands, chin up, nodding"),
    "pivot_dash": dict(wind="crouched LOW like a sprinter, the knees bent deep, the tablet held flat in front of the chest in both hands like a shield, the head down",
                       strike="dashing forward at full speed in a long stride, the body leaning steeply forward, the tablet held out in front with both hands like a battering shield, the scarf streaming behind",
                       follow="skidding to a stop, leaning back, heels dug in, the tablet raised over the head in both hands"),
    "repost_ring": dict(wind="crouched and puffed up, the tablet hugged to the chest with both hands, the cheeks puffed, gathering",
                        strike="both arms thrust straight up at full stretch, the tablet held high above the head with both hands, the body stretched tall, the screen blazing white",
                        follow="the tablet lowered to the chest with both hands, the shoulders sagging, out of breath"),
    "allhands_slam": dict(wind="rising on tiptoe, the tablet raised as high as the arms reach with both hands, the body stretched up",
                          strike="the tablet slammed down FLAT onto the floor in front of him with both hands, the body bent far forward, the knees bent",
                          follow="lifting the tablet off the floor with both hands, half bent, the scarf hanging down"),
    "viral_bounce": dict(wind="crouched, the body twisted, the tablet held out to one side at arm's length in both hands, about to spin",
                         strike="spinning like a top on one foot, the tablet held out flat at arm's length in both hands, the scarf flying out round him",
                         follow="dizzy and wobbling, the knees bent, the tablet held loosely in front of him in both hands"),
}
# Phase 2 lessons (floor 2's gate): a hit is a flinch within a few pixels of the stance, never arms thrown up (with the tablet
# over his head that read as cheering); the tablet stays over his head in both hands, the head ducks under it.
HURT_OWN["boss-purpose"] = dict(
    s=["the FLINCH of a hit that came from the right: the head ducked down between the shoulders and turned away to the left, the eyes squeezed shut, the mouth grimacing, the tablet jerked back a little but still held over his head in both hands, the knees giving a little, the body only a few pixels lower than standing",
       "the stagger: one small step back, the knees bent, the head still ducked, the eyes shut, the tablet tilted but held over his head in both hands; still facing right",
       "the way back up: nearly upright, the eyes open again, the tablet back over his head in both hands, still facing right"],
    d=["the FLINCH of a hit that came from the viewer's side: the head ducked down between the shoulders, the eyes squeezed shut (the cyan glow showing through the lids), the mouth grimacing, the elbows pulled in, the tablet still held over his head in both hands, the knees giving a little, the body only a few pixels lower than standing; facing the viewer squarely",
       "the stagger: the knees bent, the feet a little wider, the head still ducked, the tablet tilted but held over his head in both hands; facing the viewer",
       "the way back up: nearly upright, the eyes open and glowing cyan, the tablet back over his head in both hands; facing the viewer"],
    u=["the FLINCH seen from behind: the head ducked down between the shoulders, the elbows pulled in, the tablet still held over his head in both hands (its black back toward us), the knees giving a little; seen squarely from behind",
       "the stagger seen from behind: the knees bent, the feet a little wider, the head ducked, the tablet tilted but held over his head in both hands",
       "the way back up seen from behind: nearly upright, the tablet back over his head in both hands"])
# Frugal (the image quota): no first `move-` pictures and no separate strike picture; each attack is drawn once with its
# in-betweens (`mv-`), from the walk and action sheets.
LEAN = {"boss-purpose"}

MV["boss-purpose"] = {mid: dict(m, after={
    "cause_call": "still leaning back, the tablet at chest level in both hands, the screen out, the arms drawing in",
    "pivot_dash": "still running but braking: the front foot planted hard, the body rearing up, the tablet coming up in both hands",
    "repost_ring": "the arms still up but bending, the tablet coming down over the head in both hands",
    "allhands_slam": "the tablet flat on the floor in front of him under both hands, the body bent deep, the head low",
    "viral_bounce": "still spinning, seen half turned, the tablet out at arm's length on the other side, the scarf flying"}[mid],
    rise="straightening up, the knees still bent, the tablet going back up over his head in both hands") for mid, m in MOVES["boss-purpose"].items()}


# ------------------------------------------------------------------ phase 2: floor 2 (29 Dec 2026)
# The Ambitious Trainee (boss_ambitie): her main blow is kpi_fan (a fan of five KPI diamonds, thrown); networking (a call
# to her network: two recruiters come), overtime_ring (a ring of sixteen shots all round her) and ambitie_dash (three
# dashes in a row) are her extra moves. The clipboard is in her LEFT hand in every sprite; the right hand throws.
FIGS["boss-ambitie"] = dict(cls="boss", size="one quarter", ref="slice-pm", costume=True,
    who="'the Ambitious Trainee', a boss, taller and broader than an ordinary colleague: a young, driven woman with a HIGH red-brown ponytail, a bright red blazer over a cream top, dark charcoal trousers and dark shoes, a beige clipboard held against her chest in her LEFT hand in every sprite (always the left)." + POSSESSED_F,
    wind="the right arm drawn far back behind the shoulder holding a fan of small white cards, about to throw them, the clipboard in the left hand",
    strike1="the same right arm swept forward at full stretch, the small white cards fanning out of the hand",
    strike2="the follow-through: the right arm across the body, leaning in, the ponytail swinging")
STRIKES["boss-ambitie"] = throw("a fan of small white cards")
BLOWS["boss-ambitie"] = ("throw", blow_throw(hand="the right hand", held=" holding a fan of small white cards", out="the small white cards fanning out of the hand (still touching the fingers)",
                                             after=", the last white cards leaving the open hand", ready=", the clipboard held against her chest in her left hand",
                                             rise=", the clipboard against her chest in the left hand"))
KEEP["boss-ambitie"] = ("The beige clipboard stays in her LEFT hand, held against her chest, clearly visible, in EVERY sprite (from behind it shows at her left side); "
                        "the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite; her high red-brown ponytail keeps its shape and colour. ")
HURT_NOTE["boss-ambitie"] = " (the beige clipboard still in her left hand; the ponytail swinging)"
MOVES["boss-ambitie"] = {
    "networking": dict(wind="a black smartphone held to her ear with the RIGHT hand, calling, the mouth open, the clipboard against her chest in the left hand",
                       strike="the right arm flung up high, the smartphone held up in it, waving people over, calling out loud, leaning forward",
                       follow="the right hand with the phone lowered in front of her, a smug smile, the clipboard against her chest"),
    "overtime_ring": dict(wind="hunched and coiled, both arms crossed tight over the chest, the clipboard pressed to her chest, the eyes wide, trembling with pressure",
                          strike="bursting open: both arms flung wide open to both sides, the body stretched upright, the head thrown back, the clipboard in the left hand held out wide",
                          follow="the arms still wide but dropping, panting, the shoulders sagging"),
    "ambitie_dash": dict(wind="crouched LOW like a sprinter at the start, the knees bent deep, leaning far forward, the clipboard tucked under the left arm",
                         strike="sprinting at full speed in a long stride, both feet off the ground, the body leaning steeply forward, the ponytail streaming behind, the clipboard under the left arm",
                         follow="skidding to a stop, leaning back, heels dug in, the right arm out for balance, the clipboard under the left arm"),
}
MV["boss-ambitie"] = {
    "networking": dict(wind="a black smartphone held to her ear with the RIGHT hand, calling, the mouth open, the clipboard against her chest in the left hand",
                       strike="the right arm flung up high, the smartphone held up in it, waving people over, calling out loud, leaning forward (front view: the raised arm beside the head, the phone above it; back view: the arm up beside the head, the phone above it)",
                       after="the right arm with the phone coming down to shoulder height, still calling",
                       follow="the right hand with the phone lowered in front of her, a smug smile, the clipboard against her chest",
                       rise="the phone going into the blazer pocket, straightening up, the clipboard against her chest"),
    "overtime_ring": dict(wind="hunched and coiled, both arms crossed tight over the chest, the clipboard pressed to her chest, the eyes wide, trembling with pressure",
                          strike="bursting open: both arms flung wide open to both sides, the body stretched upright, the head thrown back, the clipboard in the left hand held out wide",
                          after="the arms still wide but dropping, the body starting to sag",
                          follow="the arms low at the sides, panting, the shoulders sagging, the clipboard in the left hand",
                          rise="straightening up, the clipboard coming back against her chest in the left hand"),
    "ambitie_dash": dict(wind="crouched LOW like a sprinter at the start: the knees bent deep, leaning far forward, one foot scraping back, the clipboard tucked under the left arm",
                         strike="sprinting at full speed in a long stride, both feet off the ground, the body leaning steeply forward, the ponytail streaming behind, the clipboard under the left arm (front view: the head and shoulders come at the viewer, large and low; back view: the body leans away up the screen, the sole of the back foot showing)",
                         after="still running but braking: the front foot planted hard, the body rearing up, the right arm starting to spread",
                         follow="skidding to a stop, leaning back, heels dug in, the right arm out for balance, the clipboard under the left arm",
                         rise=UP + ", the clipboard against her chest"),
}

# The Printer (de_printer): a possessed office printer, no person. Its own words (the colleagues' text speaks of heads and
# legs); class "small". Its walk is made by the build from its standing pose (a waddle on its two stubby feet, see
# build.py "waddle"); the walk sheet is drawn anyway (the scale and the three views come from it). printer_feed (one paper
# sheet, aimed) is its blow; printer_toner (ten toner puffs all round) a move of its own.
PRINTER_WHO = ("The character is 'the Printer': a possessed office laser printer, a chunky light grey box with rounded edges, NOT a person, "
               "no arms. Its front is a face: two glowing cyan eyes without pupils on a small dark display panel near the top, and below "
               "them the paper output slot is its mouth, with a white sheet of paper sticking out of it like a tongue or teeth. A grey "
               "paper tray at the bottom, two short stubby dark legs with round feet under the box, and two or three small dark violet "
               "tentacles curling up from behind the lid. Costume and colours from the third image (the game's older sprite of this "
               "printer: take ONLY its look and colours). ")
PRINTER_STYLE = ("A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the "
                 "things inside the first reference image (a game screenshot: look at the office printers and computers there) and as the "
                 "sprites in the second reference image (an approved sprite sheet of this game): crisp square pixels, no anti-aliasing, no "
                 "blur, a one-pixel dark outline, three-step shading lit from the top left, a limited palette of slate, teal, violet, warm "
                 "amber and hot pink plus the thing's own greys. ")
PRINTER_ROWS = ("TOP row: SIDE VIEW, the printer facing RIGHT: we see its left side panel and, at the right edge, a little of the face turned a "
                "bit toward the viewer. MIDDLE row: FRONT VIEW, the face toward the viewer. BOTTOM row: BACK VIEW, seen from behind: the back "
                "panel with a power socket and a vent, NO face, the tentacles from behind the lid. All as seen from the game's high "
                "three-quarter top-down camera. The design, colours and size are identical in all sprites. Background: one perfectly flat "
                "solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines, no frames. No text, no numbers, no "
                "labels, no letters on any paper.")
PRINTER_LAYOUT = ("Lay out exactly TWENTY-FOUR sprites of this one printer in a grid of THREE rows and EIGHT columns (eight sprites in every "
                  "row, count them), widely and evenly spaced, never touching, all at exactly the same small scale (each sprite about one "
                  "seventh of the image height, so the sheet is mostly empty background), each row standing on its own ground line. ")
# Gate round 2 (29 Dec): single poses drawn again with one anchor per prop: the clipboard in her LEFT hand against her
# chest (from the side: the NEAR hand), the right hand (from the side: the FAR hand) holds the phone or the cards.
FIX["boss-ambitie-fix"] = dict(fid="boss-ambitie", ref="blow", rows=[
    ("s", ["{ready}",
           "calling her network: the FAR right arm (behind her body) flung up high, a black smartphone held up in that far hand above and behind her head, her mouth open calling; the NEAR left hand keeps the beige clipboard pressed flat against her chest",
           "just after: the far right hand with the black phone coming down beside her head at shoulder height, still calling; the near left hand keeps the beige clipboard against her chest",
           "flinching from a hit: the shoulders pulled up, the head turned away and down, the eyes shut, the far right fist pulled up in front of her chin; the near left hand clutches the beige clipboard tight against her chest; only TWO hands"]),
    ("d", ["{ready}",
           "flinching from a hit, facing the viewer: the shoulders pulled up, the head turned to one side and down, the eyes shut, the right fist (on the picture's left) pulled up in front of her chin; the left hand (on the picture's right) clutches the beige clipboard tight against her chest; only TWO hands, the violet tentacles still behind the collar",
           "folding the cards away after a throw: the right hand (on the picture's left) low at her right hip holding a small closed stack of white cards; the left hand (on the picture's right) holds the beige clipboard against her chest",
           "the throw straight at the viewer: the right hand (on the picture's left) thrust low at belly height holding a wide fan of white cards, drawn large; the left hand (on the picture's right) holds the beige clipboard against her chest"]),
    ("u", ["{ready} (seen from behind)",
           "flinching from a hit seen from behind: the shoulders pulled up, the head sunk between them, the elbows in; the beige clipboard in her LEFT hand (the picture's left side) clutched to her side",
           "the way back up seen from behind: half upright, the knees still bent, the beige clipboard in her LEFT hand (the picture's left side)",
           "standing seen from behind, the beige clipboard in her LEFT hand (the picture's left side), the right arm loose"]),
])

OWN = {
    "de-printer-walk": PRINTER_STYLE + PRINTER_WHO + PRINTER_LAYOUT +
        ("Every row is one eight-frame WADDLE cycle, in order: 1 standing on both feet; 2 the right foot lifted a little, the box tilted a "
         "hair to the left; 3 the right foot set down a little ahead; 4 both feet down, the box a pixel lower; 5 the left foot lifted a "
         "little, the box tilted a hair to the right; 6 the left foot set down ahead; 7 both feet down, the box a pixel lower; 8 standing "
         "again. The box itself, its face and its paper stay EXACTLY the same in all eight; only the feet and a one-pixel tilt change. ")
        + PRINTER_ROWS,
    "de-printer-act": PRINTER_STYLE + PRINTER_WHO + "The FOURTH image is this printer's own walk sheet: the same design, size and pixel size exactly. " + PRINTER_LAYOUT +
        ("In every row the eight poses are, in order: 1 standing still on both feet; 2 the windup: the box leaning BACK on its heels, the "
         "lid lifted a crack, the paper slot mouth opened wide and a white sheet of paper half fed out, the eyes narrowed; 3 the shot: the "
         "box lurching FORWARD, a white sheet of paper shooting straight out of the mouth slot (still touching the slot), the eyes wide; 4 "
         "the follow-through: the box rocking back level, the slot empty and closing, a tiny curl of paper; 5 flinching from a hit: the "
         "box jolted backward and tipped, the eyes shut tight, the feet off balance; 6 freed and dazed: NOT possessed any more: no "
         "tentacles, the display shows two plain dark dot eyes, the box tilted, a little wobbly; 7 freed and calm: not possessed, no "
         "tentacles, standing level, a small green ready light on the display, the paper neatly in the tray; 8 standing still again "
         "exactly as in pose 1. ") + PRINTER_ROWS,
    "de-printer-move-printer_toner": PRINTER_STYLE + PRINTER_WHO + "The FOURTH image is this printer's own walk sheet: the same design, size and pixel size exactly. " +
        ("Lay out exactly NINE sprites of this one printer in a grid of THREE rows and THREE columns, widely and evenly spaced, never "
         "touching, all at exactly the same scale (each sprite about one seventh of the image height), each row standing on its own ground "
         "line. In every row the three poses are, in order: 1 the windup: the box swelling and straining, crouched low on bent feet, the "
         "lid bulging up, the eyes squeezed, shaking; 2 the burst: the lid flung wide open, the box stretched up on its toes, small dark "
         "grey toner puffs bursting out of the open lid in all directions (every puff small and whole); 3 the follow-through: the lid "
         "dropping shut, the box sagging low, a last small grey puff from the lid. ") + PRINTER_ROWS,
}


# ---- Phase 2, floor 3 (HR): the Moderator and the Customer as a boss.
FIGS["de-moderator"] = dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True,
    who="'the Moderator': a lean young man with spiky dark navy-black hair with a few violet streaks, a dark headset over the hair with a small cyan light on the earpiece, a purple hoodie with the hood down, dark grey trousers and dark sneakers with pale soles, holding a small ban hammer (a short brown wooden handle with a dark red mallet head) in his RIGHT hand in every sprite, always the right." + POSSESSED,
    wind="the ban hammer in the right hand raised high over the head, about to bring it down, leaning back",
    strike1="the ban hammer in the right hand slammed down in front at full stretch, the body bent forward",
    strike2="the follow-through: the ban hammer low near the knees in the right hand, the knees bent")
FIGS["boss-klant"] = dict(cls="boss", size="one quarter", ref="slice-pm", costume=True,
    who="'the Customer who wants the manager', a boss, taller and broader than an ordinary colleague: a tall, imposing middle-aged woman with big voluminous wavy amber-blonde hair with a short swept fringe, a cream fur collar on a long dark red tartan coat (a check of dark red and deep burgundy) that reaches the knees, dark tights, brown ankle boots, a mustard-yellow leather handbag hanging from her LEFT forearm in every sprite, always the left; her right hand is free." + POSSESSED_F,
    wind="the right arm drawn far back holding a fan of white paper complaint cards, about to throw them, the handbag on the left forearm",
    strike1="the same right arm swept forward at full stretch, the white complaint cards fanning out of the hand, leaning in",
    strike2="the follow-through: the right arm across the body, leaning in, the hair swinging, the handbag on the left forearm")
STRIKES["de-moderator"] = SLAM("the small ban hammer in the right hand", False)
STRIKES["boss-klant"] = {k: v + " (the mustard handbag stays hanging from her LEFT forearm in this sprite too)" for k, v in throw("a fan of white paper complaint cards").items()}
BLOWS["de-moderator"] = ("slam", blow_slam("the small ban hammer (brown handle, dark red head) in the right hand", both=False))
BLOWS["boss-klant"] = ("throw", blow_throw(hand="the right hand", held=" holding a fan of white paper complaint cards", out="the white complaint cards fanning out of the hand (still touching the fingers)", after=", the last white cards leaving the open hand", ready=", the mustard handbag on her left forearm", rise=", the handbag on her left forearm"))
KEEP["de-moderator"] = "The ban hammer (brown handle, dark red head) stays in his RIGHT hand, clearly visible, in EVERY sprite (also from behind, where it shows at his right side); the headset stays on; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. "
KEEP["boss-klant"] = "The mustard-yellow handbag hangs from her LEFT forearm in EVERY sprite, never in the right hand: in the SIDE view (facing right) her left arm is the far arm and the bag shows BEHIND her hip, at the back of the coat on the picture's left, never in front of her; in the FRONT view it is on the picture's right; in the BACK view on the picture's left; her big wavy amber-blonde hair keeps its shape; the cream fur collar stays; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. "
HURT_NOTE["de-moderator"] = " (the ban hammer still held in his right hand, clearly visible; the headset still on)"
HURT_NOTE["boss-klant"] = " (the mustard handbag still hanging from her LEFT forearm, clearly visible: in the side view behind her hip on the picture's left, in the front view on the picture's right, in the back view on the picture's left; the fur collar on)"
MOVES["boss-klant"] = {
    "klant_slam": dict(wind="stamping: the right knee pulled up high, the right boot lifted, both fists clenched at the sides, the face furious, the handbag on the left forearm",
                       strike="the right boot STAMPED down flat on the floor with all her weight, the knees bent, both fists pushed down at the sides, the hair bouncing up",
                       follow="standing with the feet apart, the fists on her hips, chin up, glaring"),
    "klant_yell": dict(wind="the right arm thrust straight up high above the head, the index finger pointing at the ceiling, the mouth wide open, yelling, the handbag on the left forearm",
                       strike="leaning forward, yelling with the mouth wide open, the right arm swept forward pointing straight ahead with the index finger, the hair flying back",
                       follow="still leaning forward, the right fist shaking in the air at shoulder height, the mouth open"),
    "ask_manager": dict(wind="holding a small black phone to her right ear with the right hand, the mouth open, demanding, the handbag on the left forearm",
                        strike="the right arm flung out to the side, the index finger pointing down at the floor beside her, commanding, the chin up",
                        follow="the right hand on her right hip, the chin up, tapping one boot, waiting"),
}
MV["boss-klant"] = {
    "klant_slam": dict(wind="stamping: the right knee pulled up HIGH, the right boot lifted off the floor, both fists clenched at the sides, the face furious",
                       strike="the right boot STAMPED down flat on the floor with all her weight, the knees bent, both fists pushed down at the sides, the hair bouncing up (front view: the stamping boot in front, large; back view: the sole of the left boot showing behind)",
                       after="still crouched on bent knees over the stamped boot, the fists coming up, the hair settling",
                       follow="standing with the feet apart, the right fist on her right hip, chin up, glaring", rise=UP),
    "klant_yell": dict(wind="the right arm thrust straight up HIGH above the head, the index finger pointing at the ceiling, the mouth wide open, yelling",
                       strike="leaning far forward, yelling with the mouth wide open, the right arm swept forward pointing straight ahead with the index finger (front view: pointing straight at the viewer, the hand drawn VERY LARGE low at belly height, clear of the torso, with a thick dark outline; back view: the arm stretched up the screen past the head)",
                       after="still leaning forward yelling, the right arm still pointing ahead but a little lower",
                       follow="the right fist shaking in the air at shoulder height, the mouth open", rise=UP),
    "ask_manager": dict(wind="holding a small black phone to her right ear with the right hand, the mouth open, demanding",
                        strike="the right arm flung out to her right side, the index finger pointing down at the floor beside her, commanding, the chin up",
                        after="the right arm still out, the finger still pointing down, the head turned to look at the spot",
                        follow="the right hand on her right hip, the chin up, tapping one boot, waiting",
                        rise="straightening, the right hand coming off the hip back to the side"),
}


FIX["de-moderator-fix"] = dict(fid="de-moderator", ref="blow", rows=[
    ("u", ["{ready} (seen from behind; the ban hammer in his RIGHT hand, on the picture's RIGHT side, its dark red head clearly visible beside the right hip)",
           "just after the blow, seen from behind: the right arm coming down out to the right side at shoulder height, the ban hammer in the right hand, its dark red head clearly visible at the picture's right",
           "the recovery seen from behind: bent forward away from us, the back rounded, the right arm down at the right side holding the ban hammer, its dark red head beside the right knee on the picture's right",
           "the way back up seen from behind: half upright, the knees still bent, the arms coming back to the sides, the ban hammer in the right hand on the picture's right side"]),
    ("d", ["{ready} (the ban hammer in his RIGHT hand, on the picture's LEFT side)",
           "the stagger after a hit: the knees bent, the feet wide, the body hunched forward, both arms pulled up in front of the chest as a guard, the ban hammer still in his right hand (the picture's left), its dark red head beside his chin, the eyes shut",
           "the way back up after a hit: half upright, the knees still bent, the shoulders low, the arms coming down, the ban hammer in the right hand on the picture's left",
           "the way back up after the blow: straightening, half upright, the knees still bent, the feet wide, the ban hammer in the right hand low on the picture's left"])])


# ---- Phase 2, floor 4 (Marketing): three things that are no person (class small or a thing of a colleague's height).
THING_STYLE = ("A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the "
               "things inside the first reference image (a game screenshot: look at the office lamps, screens and computers there) and as the "
               "sprites in the second reference image (an approved sprite sheet of this game): crisp square pixels, no anti-aliasing, no "
               "blur, a one-pixel dark outline, three-step shading lit from the top left, a limited palette of slate, teal, violet, warm "
               "amber and hot pink plus the thing's own colours. ")
THING_ROWS = ("TOP row: SIDE VIEW, facing RIGHT. MIDDLE row: FRONT VIEW, toward the viewer. BOTTOM row: BACK VIEW, seen from behind (NO face, "
              "no glowing eyes from behind). All as seen from the game's high three-quarter top-down camera. The design, colours and size are "
              "identical in all sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no "
              "grid lines, no frames. No text, no numbers, no labels, no letters, no symbols written anywhere.")
THING_LAYOUT = ("Lay out exactly TWENTY-FOUR sprites of this one thing in a grid of THREE rows and EIGHT columns (eight sprites in every "
                "row, count them), widely and evenly spaced, never touching, all at exactly the same small scale (each sprite about {size} "
                "of the image height, so the sheet is mostly empty background), each row standing on its own ground line. ")
# Phase 3 (30 Dec 2026): the three things made again with the image model (phase 2 drew them in code when the quota was
# out). What the floor-4 gate asked for is in the texts: the Ring Light's side row a three-quarter view (no pop when it
# turns), its ring a lit warm white with a near-white inner edge that dims only after its flash; the Notification's tail
# behind it from the side and at its bottom middle from the front and behind; the Fungus's adapter without a cable (the
# cable read as a shadow that came and went) and a clear swell and pop.
THING_STYLE3 = THING_STYLE.replace("(an approved sprite sheet of this game)", "(an approved sprite sheet of this game: a possessed office "
                                   "printer, a thing of the same small class; copy its pixel size, outline and shading exactly)")
RINGLAMP_WHO = ("The character is 'the Ring Light': a possessed photo ring light on a tripod, NOT a person, no arms: a big round ring "
                "lamp (a thick glowing ring of warm white light with a NEAR-WHITE inner edge and a thin dark grey housing round its "
                "outside) on top of a thin black telescopic pole that stands on three thin black tripod legs, splayed wide. In the middle "
                "of the ring sits a small black phone in a holder; its screen is its face: ONE big glowing cyan eye without a pupil. Two "
                "small dark violet tentacles curl out from behind the top of the ring. Look and colours from the third image (the game's "
                "older sprite of this ring light: take ONLY its look and colours). ")
RINGLAMP_ROWS = ("TOP row: THREE-QUARTER VIEW turned to the RIGHT (NOT a flat profile): the ring turned only about thirty degrees, so it "
                 "is an upright oval about four fifths as wide as it is tall, the phone and its eye still clearly visible, shifted a "
                 "little to the right. MIDDLE row: FRONT VIEW, the ring a full circle facing the viewer. BOTTOM row: BACK VIEW, seen "
                 "from behind: the ring's dark back housing and the phone holder's back, NO eye, the ring's light showing only as a thin "
                 "bright rim. All as seen from the game's high three-quarter top-down camera. The design, colours and size are identical "
                 "in all sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no "
                 "grid lines, no frames. No text, no numbers, no labels, no letters, no symbols written anywhere.")
MELDING_WHO = ("The character is 'the Notification': a possessed notification badge, NOT a person: a small round hot-red badge "
               "bubble, plump and glossy, with a short pointed tail like a speech bubble's, two small white devil horns on top, and on "
               "its front a face: two glowing cyan eyes without pupils and a small wicked grin. It floats in the air (no legs, no feet). "
               "One small dark violet tentacle curls from behind it. Look and colours from the third image (the game's older sprite: "
               "take ONLY its look and colours). ")
MELDING_ROWS = ("TOP row: SIDE VIEW, facing RIGHT: the tail points DOWN and BACK, at the bubble's lower LEFT (behind it), in every "
                "sprite. MIDDLE row: FRONT VIEW, toward the viewer: the tail at the BOTTOM MIDDLE pointing straight down. BOTTOM row: "
                "BACK VIEW, seen from behind (NO face, no glowing eyes from behind): the tail at the BOTTOM MIDDLE pointing straight "
                "down. All as seen from the game's high three-quarter top-down camera. The design, colours and size are identical in all "
                "sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid "
                "lines, no frames. No text, no numbers, no labels, no letters, no symbols written anywhere.")
ZWAM_WHO = ("The character is 'the Fungus': a possessed clump of office mould, NOT a person, it never walks. It is SQUAT and WIDE, "
            "wider than it is tall: three fat mushroom caps of different sizes in a soft PALE MINT GREEN (a yellowish green like a fresh "
            "leaf, NOT turquoise, NOT cyan), the biggest in the middle and the two small ones low at its sides, with darker violet gills "
            "under the caps and SHORT thick pale cream stems, growing out of a small grey plastic power adapter brick lying on the floor. "
            "The adapter has NO cable: nothing at all trails on the floor beside it (the third image shows a cable; leave it out). A few "
            "tiny pale spore specks float just above the caps. The big cap has a FACE on its front, clearly visible in the side and front "
            "views: two small glowing CYAN eyes without pupils, low on the cap just above its rim, and a small mean frown. Take ONLY the "
            "general look from the third image (the game's older sprite), not its colours. ")
OWN["de-ringlamp-walk"] = (THING_STYLE3 + RINGLAMP_WHO + THING_LAYOUT.format(size="one fifth") +
    "Every row is one eight-frame WALK cycle on its tripod: 1 all three legs on the ground; 2 the near leg lifted a little; 3 the near "
    "leg set down ahead; 4 all legs down, the ring a pixel lower; 5 the far leg lifted a little; 6 the far leg set down ahead; 7 all legs "
    "down, the ring a pixel lower; 8 standing again. The ring, the phone face and the pole stay EXACTLY the same in all eight; only the "
    "legs change. " + RINGLAMP_ROWS)
OWN["de-ringlamp-act"] = (THING_STYLE3 + RINGLAMP_WHO + "The FOURTH image is this ring light's own walk sheet: the same design, size and pixel size exactly. " +
    THING_LAYOUT.format(size="one fifth") +
    "In every row the eight poses are, in order: 1 standing still on its tripod, the ring lit warm white; 2 the windup: the ring tilted "
    "BACK a little and glowing brighter, pure white, the phone's cyan eye narrowed, charging; 3 the flash: the ring tilted FORWARD and "
    "blazing pure white all round with short white glare spikes touching it, the eye wide; 4 the follow-through just after the flash: "
    "the ring level again and SPENT, its light out for a moment, a dull grey ring; 5 flinching from a hit: the pole bent back, the ring "
    "tipped back, STILL LIT warm white, the eye squeezed shut; 6 freed and dazed: NOT possessed any more: no tentacles, the phone screen "
    "dark with no eye, the ring tilted and dim grey; 7 freed and calm: not possessed, no tentacles, standing straight, the ring a soft "
    "warm light, the phone screen plain dark; 8 standing still again exactly as in pose 1. " + RINGLAMP_ROWS)
OWN["de-melding-walk"] = (THING_STYLE3 + MELDING_WHO + THING_LAYOUT.format(size="one tenth") +
    "Every row is one eight-frame HOVER cycle: the bubble floats, bobbing up and down by a pixel or two; the bubble, its tail, its horns "
    "and its face stay EXACTLY the same in all eight. " + MELDING_ROWS)
OWN["de-melding-act"] = (THING_STYLE3 + MELDING_WHO + "The FOURTH image is this badge's own walk sheet: the same design, size and pixel size exactly. " +
    THING_LAYOUT.format(size="one tenth") +
    "In every row the eight poses are, in order: 1 floating still; 2 the ping, a windup: the badge SWOLLEN bigger and rounder, the horns "
    "up stiff, the eyes wide and bright, a small white four-point sparkle glinting on its top edge; 3 the dart: stretched LONG in the "
    "direction of travel (in the side view stretched to the right, the tail streaming out behind it to the left; in the front and back "
    "views stretched tall), the horns swept back, the eyes narrowed; 4 the follow-through: squashed a little low and wide, wobbling; 5 "
    "flinching from a hit: knocked back and tilted, the eyes shut; 6 freed and dazed: NOT possessed any more: no horns, no tentacle, no "
    "face, a plain pale grey badge, sinking a little; 7 freed and calm: not possessed, a plain pale grey badge with a small white tick "
    "mark (a check mark shape, no letters), floating; 8 floating still again exactly as in pose 1. " + MELDING_ROWS)
OWN["de-zwam-walk"] = (THING_STYLE3 + ZWAM_WHO + THING_LAYOUT.format(size="one seventh") +
    "Every row is one eight-frame IDLE cycle (it never moves from its place): the caps slowly swell and shrink by a pixel, as if "
    "breathing, the spore specks drift up a little; the power adapter, the stems and the face stay EXACTLY the same in all eight. " + THING_ROWS)
OWN["de-zwam-act"] = (THING_STYLE3 + ZWAM_WHO + "The FOURTH image is this fungus's own walk sheet: the same design, size and pixel size exactly. " +
    THING_LAYOUT.format(size="one seventh") +
    "In every row the eight poses are, in order: 1 resting; 2 the windup: the caps SWOLLEN big and round, straining, the gills glowing, "
    "the eyes squeezed; 3 the pop: the caps puffed open wide and a burst of small pale mint spore puffs bursting up out of them (every "
    "puff small and round and touching the caps), the eyes wide; 4 the follow-through: the caps deflated and drooping a little, a last "
    "few spore specks; 5 flinching from a hit: the caps pressed down and tilted, the eyes shut; 6 freed and dazed: NOT possessed any "
    "more: no eyes, the caps a plain pale beige, drooping; 7 freed and calm: not possessed, plain small beige mushrooms, still; 8 "
    "resting again exactly as in pose 1. The power adapter is the same in all eight. " + THING_ROWS)
# ---- Phase 2, floor 4 (Marketing): the Engagement Farmer and the Brand Ambassador.
FIGS["de-engagementboer"] = dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True,
    who="'the Engagement Farmer': a wiry young man with a wide frayed straw hat, short brown hair under it, a red checked flannel shirt with rolled sleeves under blue denim dungarees, brown work boots, a small cream cloth seed bag on a strap across his body hanging at his RIGHT hip, and ONE black smartphone with a glowing pale cyan screen held up in front of his chest in his LEFT hand in every sprite, always the left (in the side view facing right his left arm is the far arm: the phone shows in front of his chest, held by the far hand; in the front view the phone is on the picture's right; in the back view only his left elbow shows on the picture's left)." + POSSESSED,
    wind="the right arm drawn far back behind the hip, the right hand holding a small fan of three pink paper cards taken from the seed bag, about to sow them, the phone still held up in front of the chest in the left hand",
    strike1="the same right arm swept forward and out at shoulder height like sowing seed, the three pink cards fanning out of the open hand, leaning in, the phone in the left hand",
    strike2="the follow-through: the right arm across the body, the hand empty, leaning forward, the phone in the left hand")
FIGS["de-ambassadeur"] = dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True,
    who="'the Brand Ambassador': an eager young man with short neat brown hair, a royal-blue polo shirt with a white lanyard badge on the chest, khaki chino trousers, white sneakers, carrying ONE blank white protest sign (a white rectangle on a short brown wooden stick) held upright in front of his body with BOTH hands on the stick in every sprite, the white sign above his head height; nothing else in his hands, no flag." + POSSESSED,
    wind="the blank sign raised high over the head with both hands on the stick, leaning back, about to slam it down",
    strike1="the blank sign slammed down in front at full stretch with both hands, the body bent forward over the front foot",
    strike2="the follow-through: the sign low in front of the knees, both hands still on the stick, the knees bent")
STRIKES["de-engagementboer"] = {k: v + " (the black smartphone stays held up in his LEFT hand in front of the chest, clearly visible, in this sprite too)" for k, v in throw("a small fan of three pink paper cards").items()}
STRIKES["de-ambassadeur"] = SLAM("the blank white sign on its stick", True)
BLOWS["de-engagementboer"] = ("throw", blow_throw(hand="the right hand", held=" holding a small fan of three pink paper cards", out="the three pink cards fanning out of the open hand (still touching the fingers)", after=", the right hand empty", ready=", the phone held up in front of the chest in the left hand", rise=", the phone held up in front of the chest in the left hand"))
BLOWS["de-ambassadeur"] = ("slam", blow_slam("the blank white sign on its stick", ready=", the sign held upright in front of him with both hands", rise=", the sign coming back upright in both hands"))
KEEP["de-engagementboer"] = "The black smartphone with its pale cyan screen stays in his LEFT hand in front of his chest in EVERY sprite, never in the right hand: in the SIDE view (facing right) it is held by the far arm in front of the chest; in the FRONT view on the picture's right; in the BACK view hidden, only the left elbow at the picture's left; the wide straw hat keeps its shape; the cream seed bag hangs at his right hip; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. "
KEEP["de-ambassadeur"] = "The ONE blank white sign on its brown stick is held with BOTH hands on the stick in EVERY sprite (also from behind, where the white sign shows above his head); there is never a second sign or a flag; the white lanyard badge stays on the blue polo; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. "
HURT_NOTE["de-engagementboer"] = " (the phone still held in his left hand in front of the chest, clearly visible; the straw hat still on)"
HURT_NOTE["de-ambassadeur"] = " (both hands still on the stick of the blank white sign, the sign clearly visible; the violet tentacles still at the collar)"
# Phase 2: the Picket Line (boss-picket, floor 4) is three protesters under one banner. Each marcher is made as a figure of
# its own (a "part": walk and action sheets, the build's rig), and art/stylea/figures/group.py lays the three side by side
# under the banner, which is drawn in code. The arm that holds a banner pole is raised in a fist in every sprite (the pole
# itself is drawn by the build, through the fist): the drummer's RIGHT, the marcher in green's LEFT; the back rows are
# mirrored by the build, so the pole stays on the group's outside.
PICKET_CLEAN = " The cyan eyes glow in EVERY sprite, also in the front view. No motion lines, no sound waves, no sparks, nothing flying off: only the figure."
PICKET_POLE = " {his} {side} arm is raised in EVERY sprite: bent at the elbow, the fist clenched beside the head at the height of the ear (a protest fist held up high and steady); that arm NEVER swings and never drops, only the other arm moves."
FIGS.update({
    "picket-drum": dict(cls="colleague", size="one quarter", ref="slice-pm", costume=True,
                        who="'the Drummer' of a picket line: a stocky young man with short curly ginger-brown hair and freckles, a tan-orange work jacket over a white shirt, dark navy trousers and brown boots; a small round red snare drum with a white top hangs at his belly on a strap in every sprite; one wooden drumstick in his LEFT hand." + PICKET_POLE.format(his="His", side="RIGHT") + POSSESSED + PICKET_CLEAN,
                        wind="the drumstick in the left hand raised high over the left shoulder, about to beat the drum, the right fist still raised", strike1="the drumstick brought down hard onto the drum's white top, the body leaning in, the mouth wide open shouting, the right fist still raised", strike2="the drumstick bouncing back up off the drum, the right fist still raised"),
    "picket-mega": dict(cls="colleague", size="one quarter", ref="slice-pm", costume=True,
                        who="'the Speaker' of a picket line: a slim man with dark brown skin and short black hair, a white shirt with rolled-up sleeves and a red tie, dark navy trousers and dark shoes, ONE white cone-shaped megaphone held in his LEFT hand in every sprite, through the windup, the shout and the recovery (nothing else, never in the other hand); when he walks the free right arm swings from the shoulder." + POSSESSED + PICKET_CLEAN,
                        wind="the megaphone lifted to the mouth with the left hand, the right hand raised beside it, leaning back, taking a deep breath", strike1="shouting into the megaphone pointed straight ahead at full stretch, leaning forward, the mouth wide open", strike2="the megaphone coming down from the mouth, still leaning forward"),
    "picket-green": dict(cls="colleague", size="one quarter", ref="slice-pm", costume=True,
                         who="'the Marcher' of a picket line: a young man with short bright red hair, a green sweater, dark navy trousers and brown boots, nothing in his hands." + PICKET_POLE.format(his="His", side="LEFT") + POSSESSED + PICKET_CLEAN,
                         wind="crouching low, the raised left fist pulled down to the shoulder, about to thrust it up", strike1="thrusting the left fist straight up high above the head at full stretch, the right fist up too, cheering, the mouth wide open, up on the toes", strike2="coming back down, the left fist back beside the head, the right arm dropping"),
})
STRIKES.update({"picket-drum": SLAM("the drumstick in the left hand", False), "picket-mega": throw("the white megaphone"), "picket-green": SLAM("the left fist", False)})
BLOWS.update({"picket-drum": ("slam", blow_slam("the drumstick in the left hand", both=False)),
              "picket-mega": ("throw", blow_throw(hand="the left hand", held=" holding the white megaphone", out="the white megaphone held at the mouth, pointed straight ahead, shouting")),
              "picket-green": ("slam", blow_slam("the left fist", both=False))})
KEEP.update({
    "picket-drum": "The red snare drum hangs at his belly in every sprite; the right fist stays raised beside the head in every sprite; the cyan eyes glow and the violet tentacles curl from behind the collar. ",
    "picket-mega": "The white megaphone stays in his left hand in every sprite; the cyan eyes glow and the violet tentacles curl from behind the collar. ",
    "picket-green": "The left fist stays raised beside the head in every sprite; the cyan eyes glow and the violet tentacles curl from behind the collar. ",
})

# Floor 4 gate: the Ambassador's slam seen from behind, the sign over the same (his LEFT) shoulder as in his back walk.
FIX["de-ambassadeur-fix"] = dict(fid="de-ambassadeur", ref="blow",
    keep="The ONE blank white sign on its brown stick is held with BOTH hands in EVERY sprite and stays on his LEFT side, which is the picture's LEFT side in this back view: it never crosses to the picture's right; there is never a second sign; the violet tentacles curl from behind the collar in every sprite. ",
    rows=[
    ("u", ["{ready} (seen from behind; the sign held upright with both hands, the white sign above his head on the picture's LEFT)",
           "the way into the windup seen from behind: both hands on the stick lifting it, the white sign tipping back over his LEFT shoulder (the picture's left)",
           "the windup seen from behind: the sign drawn far back over his LEFT shoulder with both hands, the white sign low behind the left shoulder on the picture's left, the elbows up, leaning back",
           "the SLAM away from the viewer: the body bent forward up the screen, both arms swung up and forward past the LEFT side of the head, the white sign at the end of them beyond the head on the picture's left, clearly visible"]),
    ("u", ["{ready} (seen from behind; the white sign above his head on the picture's LEFT)",
           "just after the slam seen from behind: the arms coming down in front of him on the left, the white sign lower, still on the picture's left beside the head",
           "the recovery seen from behind: bent forward, the knees bent, the sign low in front of him on the picture's left, both hands on the stick",
           "the way back up seen from behind: straightening, half upright, the sign coming back upright in both hands, the white sign rising on the picture's left"]),
])

# Phase 3 (floor 4 gate g1: from the side his hair turned tall and spiky and his body turned to the front in the windup): the side
# windup drawn again, his walk's head and hair in profile.
FIX["de-ambassadeur-fix2"] = dict(fid="de-ambassadeur", ref="side",
    keep="The ONE blank white sign on its brown stick is held with BOTH hands in EVERY sprite (never a second sign, never doubled); his head is the walk sheet's side head in EVERY sprite: the same neat short flat-top brown hair (never tall, never spiky), the same face in profile, the small cyan earpiece; the body stays in profile, turned to the right, never to the front; the violet tentacles curl from behind the collar in every sprite. ",
    rows=[
    ("s", ["{ready} (in profile facing right; the sign held upright with both hands in front of him)",
           "the way into the windup in profile: both hands on the stick lifting it, the white sign tipping back over his shoulder, the head and hair exactly as in the walk sheet",
           "the windup in profile: the sign drawn far back over his shoulder with both hands, the white sign behind his head, the elbows up, leaning back a little, the head in profile as in the walk sheet, gritting his teeth",
           "the windup held a moment longer in profile: the same pose, leaning back one step more, the sign a little lower behind him"]),
    ("s", ["{ready} (in profile facing right)",
           "the SLAM in profile: the body bent forward to the right, both arms swung down, the white sign at the end of them in front of him",
           "just after the slam in profile: bent forward, the sign low in front of him",
           "the way back up in profile: straightening, the sign coming back upright in both hands"]),
])

# ---- Phase 2, floor 4 (Marketing): the Influencer and the Marketeer. One prop each, in the hand that strikes with it.
FIGS["de-influencer"] = dict(cls="colleague", size="one fifth", ref="slice-stagiair", costume=True,
    who="'the Influencer': a slim young woman with a short fluffy pastel-pink bob, round dark-rimmed glasses, a lilac hoodie, light blue jeans and white sneakers, holding ONE small black smartphone in her RIGHT hand in every sprite, always the right; her left hand is free." + POSSESSED_F,
    wind="the right arm drawn far back behind the shoulder, the black smartphone in the right hand, about to thrust it forward",
    strike1="the same right arm thrust forward at full stretch, the smartphone held out at the end of it, its screen facing forward",
    strike2="the follow-through: the right arm swung down across the body, the phone still in the right hand, leaning forward")
FIGS["de-marketeer"] = dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True,
    who="'the Marketeer': a young man with a big mop of curly dark brown hair, big round glasses, a lime-green long-sleeved top with one orange stripe across the chest, dark grey trousers and white sneakers, holding ONE orange megaphone in his RIGHT hand in every sprite, always the right (nothing else, no tablet, no sign); his left hand is free." + POSSESSED,
    wind="the right arm drawn far back beside the shoulder, the orange megaphone in the right hand, its wide end pointing up, about to swing it forward",
    strike1="the same right arm thrust forward at full stretch, the orange megaphone held out level, its wide end pointing forward, the mouth wide open, shouting",
    strike2="the follow-through: the megaphone lowered in the right hand, the arm down across the body, leaning forward")
STRIKES["de-influencer"] = {k: v + " (the black smartphone stays in her RIGHT hand, clearly visible)" for k, v in throw("the black smartphone").items()}
STRIKES["de-marketeer"] = {k: v + " (the orange megaphone stays in his RIGHT hand, clearly visible)" for k, v in throw("the orange megaphone").items()}
BLOWS["de-influencer"] = ("throw", blow_throw(hand="the right hand", held=" holding the black smartphone", out="the black smartphone held out at the end of the arm, its screen facing forward, still in the hand", after=", the phone still in the right hand", ready=", the smartphone in the right hand", rise=", the smartphone in the right hand"))
BLOWS["de-marketeer"] = ("throw", blow_throw(hand="the right hand", held=" holding the orange megaphone", out="the orange megaphone held out level at the end of the arm, its wide end pointing forward, still in the hand, the mouth wide open shouting", after=", the megaphone still in the right hand", ready=", the orange megaphone in the right hand", rise=", the orange megaphone in the right hand"))
KEEP["de-influencer"] = "The black smartphone stays in her RIGHT hand, clearly visible, in EVERY sprite (from the front on the picture's left, from behind on the picture's right), never in the left hand; her pink bob and round glasses keep their shape; the cyan eyes glow behind the glasses and the violet tentacles curl from behind the collar in every sprite. There are no hearts, sparks or symbols in the air. "
KEEP["de-marketeer"] = "The orange megaphone stays in his RIGHT hand, clearly visible, in EVERY sprite (from the front on the picture's left, from behind on the picture's right), never in the left hand; there is no tablet and no sign; his curly hair and big glasses keep their shape; the cyan eyes glow behind the glasses and the violet tentacles curl from behind the collar in every sprite. There are no sound waves, speech bubbles or symbols in the air. "
HURT_NOTE["de-influencer"] = " (the black smartphone still held in her right hand, clearly visible; the glasses still on)"
HURT_NOTE["de-marketeer"] = " (the orange megaphone still held in his right hand, clearly visible; the glasses still on)"

FIX["de-moderator-fix2"] = dict(fid="de-moderator", ref="side", rows=[
    ("s", ["{ready} (the ban hammer hanging from his RIGHT hand at his side, the brown handle clearly visible above the dark red head)",
           "the PULL-BACK of an overhead swing: the RIGHT arm, the one nearest the viewer and drawn IN FRONT of the body, raised high with the elbow up, the ban hammer held high above and a little behind the head in that same right hand, the other arm forward for balance",
           "the CONTACT: the SAME right arm (nearest the viewer, in front of the body) brought down and forward at full stretch, the ban hammer at chest height in front of him, its head toward the right; the body leaning forward over the front foot",
           "just after the contact: the same right arm lower, the ban hammer at hip height in front of him, still in the right hand"]),
    ("s", ["{ready} (the ban hammer hanging from his RIGHT hand at his side)",
           "the IMPACT of a hit that came from the right: the upper body and the head thrown backwards, the eyes shut, the ban hammer still gripped in the right hand, swung out behind him",
           "the stagger: one foot stepped back, the knees bent, hunched forward, the ban hammer still in the right hand held low in front of the knees",
           "the way back up: half upright, the knees still bent, the ban hammer hanging from the right hand at his side"])])

P3_REDRAW = ["boss-purpose-blow", "boss-purpose-mv-cause_call", "boss-purpose-mv-allhands_slam", "boss-purpose-mv-pivot_dash"]
P3_SAY = [
    ("The proportions are the walk sheet's own, measured exactly: the same LARGE head (the head with its hair is about two fifths "
     "of the standing height and nearly half as wide as the figure is tall), the same broad body, the same short legs. Never a "
     "smaller head, never a slimmer body. ",
     "The proportions are those of the walk sheet's MIDDLE row (the front view, the tablet over his head), measured exactly, in "
     "EVERY pose of this sheet: a SLIM, lean, tall build, the shoulders narrow (hardly wider than one and a half heads), a slim "
     "waist, long legs; the head exactly as big as in that row (about one third of the standing height, never bigger), short flat "
     "hair. When he holds the tablet at his chest or bends, he is the same slim man: never broader, never squatter, never a "
     "bigger head. "),
    ("a long rainbow-striped scarf (red, orange, yellow, green, blue, violet stripes) hanging round his neck down to his waist on "
     "both sides",
     "a thin rainbow-striped lanyard (red, orange, yellow, green, blue, violet stripes) round his neck, hanging flat down both "
     "sides of his chest, with a white ID card clipped at its end on his belly (as in the walk sheet: it hangs, it never flies or "
     "streams, it is not a scarf)"),
]

# ---- Phase 3, floors 5-7 (Service, Server room, Board): the Consultant, the Account Manager, the Plumber. One prop each.
FIGS["de-consultant"] = dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True,
    who="'the Consultant': a sleek, self-assured man in his forties with neat swept-back brown hair and a clean-shaven square jaw, a sharp charcoal-black two-piece suit, a white shirt with a thin dark grey tie, polished black shoes, carrying ONE slim black leather briefcase in his LEFT hand in every sprite, always the left (nothing else in that hand)." + POSSESSED,
    wind="the right arm drawn far back behind the shoulder holding ONE white paper invoice, about to throw it, the briefcase still in the left hand",
    strike1="the same right arm whipped forward at full stretch, the white invoice just leaving the fingers, the briefcase still in the left hand",
    strike2="the follow-through: the right arm down across the body, the hand empty, leaning forward, the briefcase still in the left hand")
FIGS["de-accountmanager"] = dict(cls="colleague", size="one fifth", ref="slice-stagiair", costume=True,
    who="'the Account Manager': a slick, wiry young man with light skin and jet-black hair gelled back (neat, short, combed straight back), a wide salesman's grin, a light blue shirt with the sleeves rolled up to the elbows, a hot pink necktie, dark navy trousers and dark red-brown shoes, holding ONE small stapled white paper contract in his LEFT hand in every sprite, always the left (nothing else; his right hand is empty). Whenever he is seen from the SIDE (facing right) he is in STRICT PROFILE, head AND body: only one eye visible, the nose pointing right, the chest and shoulders seen from the side (narrow), the pink tie a thin line along the front of the chest, never the front of the shirt; the same face, light skin and black hair, at exactly the same pixel size as in the front view." + POSSESSED,
    wind="crouched low and leaning forward like a sprinter, the right arm drawn far back holding ONE small pink card, about to throw it, the contract held close in the left hand, grinning",
    strike1="lunging forward, the same right arm whipped forward at full stretch, the pink card just leaving the fingers, the contract still in the left hand",
    strike2="the follow-through: skidding to a stop, leaning forward, the right arm down across the body, the hand empty, the contract still in the left hand")
FIGS["de-loodgieter"] = dict(cls="colleague", size="one fifth", ref="slice-klant", costume=True,
    who="'the Plumber': a burly, broad-shouldered man with a grey knitted beanie, a full dark brown beard, a fluorescent yellow high-visibility safety vest over a dark grey work shirt, dark navy cargo work trousers, brown work boots, holding ONE big silver-grey pipe wrench (a long steel handle, a heavy adjustable jaw at the top) in his RIGHT hand in every sprite, always the right; his left hand is free." + POSSESSED,
    wind="the big pipe wrench raised high over the right shoulder in the right hand, the elbow up, leaning back, about to bring it down",
    strike1="the pipe wrench slammed down in front at full stretch in the right hand, the body bent forward over the front foot",
    strike2="the follow-through: the wrench low in front of the knees in the right hand, the knees bent, leaning forward")
STRIKES["de-consultant"] = {k: v + " (the black briefcase stays in his LEFT hand, clearly visible, in this sprite too)" for k, v in throw("a white paper invoice").items()}
STRIKES["de-accountmanager"] = {k: v + " (the white contract stays in his LEFT hand, clearly visible, in this sprite too)" for k, v in throw("a small pink card").items()}
STRIKES["de-loodgieter"] = SLAM("the big silver-grey pipe wrench in the right hand", False)
BLOWS["de-consultant"] = ("throw", blow_throw(hand="the right hand", held=" holding a white paper invoice", out="the white invoice just leaving the fingertips (still touching the hand)", after=", the right hand empty", ready=", the black briefcase in the left hand", rise=", the black briefcase in the left hand"))
BLOWS["de-accountmanager"] = ("throw", blow_throw(hand="the right hand", held=" holding a small pink card", out="the small pink card just leaving the fingertips (still touching the hand)", after=", the right hand empty", ready=", the white contract in the left hand", rise=", the white contract in the left hand"))
BLOWS["de-loodgieter"] = ("slam", blow_slam("the big silver-grey pipe wrench in the right hand", both=False, ready=", the pipe wrench hanging from the right hand at his side", rise=", the pipe wrench in the right hand"))
KEEP["de-consultant"] = "The ONE slim black briefcase stays in his LEFT hand, clearly visible, in EVERY sprite (from the front on the picture's right, from behind on the picture's left), never in the right hand; his tie and swept-back hair keep their shape; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. There are no papers, sparks or symbols in the air. "
KEEP["de-accountmanager"] = "The ONE small white contract stays in his LEFT hand, clearly visible, in EVERY sprite (from the front on the picture's right, from behind on the picture's left), never in the right hand; the hot pink tie and the gelled black hair keep their shape; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. There are no cards, sparks or symbols in the air. "
KEEP["de-loodgieter"] = "The ONE big silver-grey pipe wrench stays in his RIGHT hand, clearly visible, in EVERY sprite (from the front on the picture's left, from behind on the picture's right), never in the left hand; the grey beanie, the beard and the yellow safety vest keep their shape; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. "
HURT_NOTE["de-consultant"] = " (the black briefcase still held in his left hand, clearly visible)"
HURT_NOTE["de-accountmanager"] = " (the white contract still held in his left hand, clearly visible)"
HURT_NOTE["de-loodgieter"] = " (the pipe wrench still held in his right hand, clearly visible; the beanie still on)"
# ---- Phase 3 (30 Dec 2026), floors 5-7: the CFO, the CTO, the CEO and the Big Printer. Frugal (the image quota), as the
# Purpose boss: no first `move-` pictures and no strike picture; each attack drawn once with its in-betweens (`mv-`).
# Lessons from floor 4: one prop in ONE hand named in every pose; the cyan eyes in every possessed drawing (the build keeps
# them); a hit is a flinch close to the stance.
FIGS["boss-cfo"] = dict(cls="boss", size="one quarter", ref="slice-pm", costume=True,
    who="'the CFO', a boss, taller and broader than an ordinary colleague: a thin, stiff middle-aged man with short neatly combed dark grey hair, a green translucent accountant's visor on his forehead, small rectangular glasses, a grey-green knitted sweater vest over a white shirt with the sleeves rolled up, a dark tie, dark grey trousers and black shoes, holding ONE big pair of office scissors (long silver blades, dark red handles) in his RIGHT hand in every sprite, always the right, the closed blades pointing down when he walks; his left hand is free." + POSSESSED,
    wind="the right arm drawn far back behind the shoulder, the big scissors held wide open in the right hand, about to snip",
    strike1="the same right arm thrust forward at full stretch, the big scissors snapping shut at the end of it, leaning in",
    strike2="the follow-through: the right arm down across the body, the closed scissors in the right hand, leaning forward")
BLOWS["boss-cfo"] = ("throw", blow_throw(hand="the right hand", held=" holding the big scissors wide open", out="the big silver scissors snapping shut at the end of the arm, still in the hand",
                                         after=", the closed scissors still in the right hand", ready=", the big scissors in the right hand, blades down", rise=", the scissors in the right hand"))
KEEP["boss-cfo"] = ("The big scissors (silver blades, dark red handles) stay in his RIGHT hand, clearly visible, in EVERY sprite (from the front on the picture's left, from behind on the picture's right), never in the left hand, never a second pair; "
                    "the green visor and the glasses stay on; the cyan eyes glow behind the glasses and the violet tentacles curl from behind the collar in every sprite. Nothing flies through the air: no paper, no money, no coins. ")
HURT_NOTE["boss-cfo"] = " (the big scissors still held in his right hand, clearly visible; the visor and the glasses still on)"
MV["boss-cfo"] = {
    "audit_ring": dict(wind="hunched and coiled, the left arm crossed tight over the chest, the right hand holding the CLOSED scissors (the blades shut together into one point, never open, never a V) flat against the chest, the point down at his belt, glaring over the glasses, the violet tentacles curling up from behind the collar on both sides, whole and long",
                       strike="bursting open: both arms flung wide open to both sides, the body stretched upright, the chin up, the scissors held out wide open in the right hand (front view: both arms out to the sides, the scissors on the picture's left; back view: the arms out wide, the scissors on the picture's right)",
                       after="the arms still wide but dropping, the body starting to sag, the scissors in the right hand",
                       follow="the arms low at the sides, the closed scissors in the right hand, the left hand pushing the glasses up",
                       rise=UP + ", the scissors in the right hand"),
    "cfo_slam": dict(wind="rising on tiptoe, the big closed scissors raised high over the head in BOTH hands, the blades SHUT together into one single point (never open, never a V, nothing like ears), the point down, like a dagger, the violet tentacles curling up from his collar",
                     strike="a big, clear STAB: the closed scissors driven point-first DOWN into the floor in front of him with both hands, both arms straight, the body bent far forward, the knees bent deep, the visor tipping (front view: the scissors and the hands low in front of the knees, large; back view: bent forward away from us, the elbows at both sides)",
                     after="still bent over the scissors stuck in the floor, both hands on the handles",
                     follow="pulling the scissors out of the floor with the right hand, half bent, the left hand on the knee",
                     rise="straightening up, the closed scissors back in the right hand, pointing down"),
}

FIGS["boss-cto"] = dict(cls="boss", size="one quarter", ref="slice-pm", costume=True,
    who="'the CTO', a boss, taller and broader than an ordinary colleague: a lean man in his thirties with tousled brown hair, black VR goggles with a glowing cyan visor strip pushed up on his forehead, a short dark stubble beard, a black zip hoodie worn open over a dark grey T-shirt, dark blue jeans and pale grey sneakers, holding ONE pale grey tablet computer with a glowing cyan screen in his LEFT hand in every sprite, always the left, at chest height; his right hand is free." + POSSESSED,
    wind="the right arm drawn far back behind the shoulder, the right hand open, about to fling, the tablet held up in the left hand",
    strike1="the same right arm flung forward at full stretch, the open hand flicking toward the target, fingers spread, leaning in, the tablet in the left hand",
    strike2="the follow-through: the right arm down across the body, leaning forward, the tablet in the left hand")
BLOWS["boss-cto"] = ("throw", blow_throw(hand="the open right hand", out="the open right hand flicking forward, fingers spread", after=", the right hand open",
                                         ready=", the tablet held at chest height in the left hand", rise=", the tablet in the left hand"))
KEEP["boss-cto"] = ("The pale grey tablet with its glowing cyan screen stays in his LEFT hand at chest height, clearly visible, in EVERY sprite (from the front on the picture's right, from behind only its edge and his left elbow at the picture's left), never in the right hand, never a second tablet; "
                    "the black VR goggles stay pushed up on his forehead; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. Nothing flies through the air. ")
HURT_NOTE["boss-cto"] = " (the tablet still held in his left hand, clearly visible; the goggles still on his forehead)"
MV["boss-cto"] = {
    "migration_ring": dict(wind="crouched and twisted, the tablet held out to his left at arm's length in the left hand, the right arm across the body, about to spin",
                           strike="spinning on one foot, both arms flung out wide, the tablet out at arm's length in the left hand, the open hoodie flying out",
                           after="still spinning, seen half turned, the arms out wide, the tablet in the left hand",
                           follow="dizzy, the knees bent, the tablet held in front of him in the left hand", rise=UP + ", the tablet in the left hand"),
    "hire_devs": dict(wind="tapping the tablet in the left hand with the right index finger, the head bent over it",
                      strike="the right arm raised high, waving people over with the open hand, calling out, the tablet held up in the left hand (front view: the raised arm beside the head; back view: the arm up beside the head)",
                      after="the right hand coming down to shoulder height, still beckoning",
                      follow="the right thumb up, a smug grin, the tablet in the left hand", rise=UP + ", the tablet in the left hand"),
    "cto_bounce": dict(wind="crouched low on bent legs, the right arm back, about to leap, the tablet in the left hand",
                       strike="crouched on top of a flat black four-rotor drone (about as wide as his shoulders) that hovers a little above the floor, riding it like a board, the right arm out for balance, the tablet in the left hand",
                       after="still riding the black drone, leaning into a turn, the right arm out",
                       follow="jumping down off the drone, landing on bent knees, the drone gone, the tablet in the left hand", rise=UP + ", the tablet in the left hand"),
}

FIGS["boss-ceo"] = dict(cls="boss", size="one quarter", ref="slice-pm", costume=True,
    who="'the CEO', a boss, taller and broader than an ordinary colleague: a tall, imposing man in his sixties with thick swept-back silver-grey hair, a square jaw and a broad white smile, a sharp dark navy pinstripe suit, a white shirt and a bright red silk tie, black shoes, holding ONE golf club (a long thin silver shaft, a black grip, a small dark driver head) in his RIGHT hand in every sprite, always the right, the club resting on his right shoulder when he walks." + POSSESSED,
    wind="the golf club swung back high over the right shoulder with both hands on the grip, the body coiled, about to drive",
    strike1="the golf club swung through low in front at full speed with both hands, the body turning into the swing, the head down",
    strike2="the follow-through: the club wrapped high over the left shoulder with both hands, the body turned forward, grinning")
BLOWS["boss-ceo"] = ("throw", dict(ready=", the golf club resting on his right shoulder in the right hand", rise=", the golf club going back onto his right shoulder",
    s=["the pull-back of a golf drive: both hands together on the grip, the club swung back high over and behind the right shoulder, the body coiled, the weight on the back foot",
       "the CONTACT: the club swung through LOW in front at full speed with both hands, the club head at ankle height ahead of the front foot, the body turned into the swing, the head down",
       "just after the contact: the club rising in front at hip height, both hands still on the grip, the body turning on",
       "the follow-through: the club wrapped high over the LEFT shoulder with both hands, the body turned forward, the back heel lifted"],
    d=["the pull-back of a golf drive facing the viewer: both hands together on the grip beside the right shoulder (the picture's left), the club pointing up and back, the body coiled",
       "the CONTACT, the drive straight at the viewer: the body bent forward, both hands low in front of the knees, the club head swept forward at the camera, foreshortened and drawn LARGE, low and clear of the body",
       "just after the contact: the club rising across in front of the belly, both hands on the grip",
       "the follow-through: the club wrapped high over the left shoulder (the picture's right) with both hands, grinning, still facing the viewer"],
    u=["the pull-back seen from behind: both hands on the grip beside the right shoulder (the picture's right), the club pointing up and back toward us",
       "the CONTACT, the drive away from the viewer: bent forward away from us, the arms swung down and forward, the club head just visible beyond the legs, the elbows at both sides",
       "just after the contact: the arms rising out to the left side, the club shaft visible at the picture's left",
       "the follow-through seen from behind: the club wrapped high over the left shoulder (the picture's left), the body turned, the back heel lifted"]))
KEEP["boss-ceo"] = ("The ONE golf club (silver shaft, black grip, small dark head) stays in his hands in EVERY sprite: in his RIGHT hand alone when he walks or stands (resting on his right shoulder), in both hands only in the swing; never dropped, never a second club; "
                    "his silver-grey hair keeps its swept-back shape; the red tie stays; the cyan eyes glow and the violet tentacles curl from behind the collar in every sprite. Nothing flies through the air: no golf balls. ")
HURT_NOTE["boss-ceo"] = " (the golf club still held in his right hand, clearly visible)"
MV["boss-ceo"] = {
    "keynote_ring": dict(wind="standing tall like on a stage, the left arm raised presenting with the open palm up, the golf club planted on the floor like a cane in the right hand",
                         strike="both arms flung wide open to both sides like on a big stage, the golf club held out wide in the right hand, the chin up, beaming",
                         after="the arms still wide, starting a slow bow",
                         follow="a small bow, the left hand on the chest, the club planted like a cane in the right hand",
                         rise="straightening up, lifting the club back onto the right shoulder"),
    "reorg": dict(wind="the left hand raised beside the head, snapping the fingers, the club resting on the right shoulder in the right hand",
                  strike="the left arm swept out to his left side, pointing with the index finger, commanding, the club on the right shoulder (front view: pointing out to the picture's right; back view: pointing out to the picture's left)",
                  after="the left arm still out, pointing a little lower",
                  follow="both hands resting on the club planted in front of him like a cane, the chin up",
                  rise="lifting the club back onto the right shoulder with the right hand, straightening up"),
    "ceo_dash": dict(wind="crouched LOW like a sprinter, the knees bent deep, leaning far forward, the golf club tucked under the right arm",
                     strike="striding at full speed in a long stride, both feet off the ground, the body leaning steeply forward, the red tie streaming behind, the club tucked under the right arm (front view: the head and shoulders come at the viewer, large and low; back view: leaning away up the screen, the sole of the back foot showing)",
                     after="still running but braking: the front foot planted hard, the body rearing up, the club under the right arm",
                     follow="skidding to a stop, leaning back, the left hand straightening the tie, the club under the right arm",
                     rise="the club going back onto the right shoulder, straightening up"),
}
LEAN |= {"boss-cfo", "boss-cto", "boss-ceo"}

# The Big Printer (boss_printer): a possessed copier, no person, its walk made by rule (waddle) as the Printer's. paper_storm
# is its blow (the action sheet), its three other attacks a move picture each (three rows of three).
BIGPRINTER_WHO = ("The character is 'the Big Printer': a possessed huge office copier, NOT a person, no arms: a big beige-cream box with rounded "
                  "edges, wider than it is tall, a flat scanner lid on top, on its front a dark display panel with two glowing cyan eyes without "
                  "pupils, below the panel a wide paper output tray that is its mouth with white sheets of paper sticking out of it like teeth, "
                  "three grey paper drawers below that, and four short stubby dark legs with round feet under the box. Two or three dark violet "
                  "tentacles curl up from under the lid. Costume and colours from the third image (the game's older sprite of this copier: take "
                  "ONLY its look and colours). ")
BIGPRINTER_LAYOUT = ("Lay out exactly TWENTY-FOUR sprites of this one copier in a grid of THREE rows and EIGHT columns (eight sprites in every "
                     "row, count them), widely and evenly spaced, never touching, all at exactly the same scale (each sprite about one fifth "
                     "of the image height, so the sheet is mostly empty background), each row standing on its own ground line. ")
BIGPRINTER_ROWS = PRINTER_ROWS.replace("the printer", "the copier").replace("a power socket and a vent", "a power socket, a vent and a cable")
BIGPRINTER_MOVE = ("Lay out exactly NINE sprites of this one copier in a grid of THREE rows and THREE columns, widely and evenly spaced, never "
                   "touching, all at exactly the same scale (each sprite about one fifth of the image height), each row standing on its own ground "
                   "line. In every row the three poses are, in order: 1 the windup: {wind}; 2 the blow: {strike}; 3 the follow-through: {follow}. ")
OWN["boss-printer-walk"] = (PRINTER_STYLE + BIGPRINTER_WHO + BIGPRINTER_LAYOUT +
    ("Every row is one eight-frame WADDLE cycle, in order: 1 standing on all four feet; 2 the front feet lifted a little, the box tilted a "
     "hair back; 3 the front feet set down a little ahead; 4 all feet down, the box a pixel lower; 5 the back feet lifted a little, the box "
     "tilted a hair forward; 6 the back feet set down ahead; 7 all feet down, the box a pixel lower; 8 standing again. The box itself, its "
     "face, its lid and its paper stay EXACTLY the same in all eight; only the feet and a one-pixel tilt change. ") + BIGPRINTER_ROWS)
OWN["boss-printer-act"] = (PRINTER_STYLE + BIGPRINTER_WHO + "The FOURTH image is this copier's own walk sheet: the same design, size and pixel size exactly. " + BIGPRINTER_LAYOUT +
    ("In every row the eight poses are, in order: 1 standing still on all four feet; 2 the windup: the box swelling and leaning BACK on its "
     "back feet, the lid lifted a crack, the mouth tray opened wide, the eyes narrowed; 3 the blow: the box lurching FORWARD, the lid flung "
     "up, a short burst of white sheets of paper shooting out of the mouth tray (still touching the tray, every sheet whole), the eyes wide; "
     "4 the follow-through: the box rocking back level, the tray closing, the lid dropping; 5 flinching from a hit: the box jolted backward "
     "and tipped, the eyes shut tight, the lid clattering; 6 freed and dazed: NOT possessed any more: no tentacles, the display shows two "
     "plain dark dot eyes, the box tilted, a little wobbly; 7 freed and calm: not possessed, no tentacles, standing level, a small green "
     "ready light on the display, the paper neatly in the tray; 8 standing still again exactly as in pose 1. ") + BIGPRINTER_ROWS)
for _mid, _m in {
    "paper_jam": dict(wind="the box straining and shaking, the drawers rattling half open, the eyes squeezed shut",
                      strike="the lid flung wide open, the box stretched up on its feet, a long crumpled white sheet of paper rolling out of the mouth tray down to the floor in front, the eyes wide",
                      follow="the box sagging low, the drawers sliding shut, the paper gone, one eye half shut"),
    "toner_spray": dict(wind="the box leaning back on its back feet, the mouth tray opened wide, the eyes narrowed, aiming",
                        strike="the box lurching forward, a short spray of small dark grey toner puffs from the mouth tray (every puff small and whole, close to the tray)",
                        follow="the box rocking back level, a last small grey puff at the tray, the eyes blinking"),
    "printer_bounce": dict(wind="crouched low on bent stubby legs, the lid clattering, the whole box shaking",
                           strike="hopping in the air, all four feet off the ground, the lid flapping open, a few white sheets fluttering at the lid",
                           follow="landing with a thump on all four feet, the box squashed a little lower, the lid dropping shut"),
}.items():
    OWN[f"boss-printer-move-{_mid}"] = (PRINTER_STYLE + BIGPRINTER_WHO + "The FOURTH image is this copier's own walk sheet: the same design, size and pixel size exactly. " +
                                       BIGPRINTER_MOVE.format(**_m) + BIGPRINTER_ROWS)

# ---- Phase 4 (30 Dec 2026): the three Greats of quarter 2 (floors 9-14: elite groups, the bosses of floors 12-14). Elder office
# horrors of their own (corruption stage 3's floors: their drawing is already eldritch, no possession skin). Class "great": 88-104 px
# (style-a.md §5), so the pictures ask for FEWER, LARGER sprites a row (the image model draws its pixels about three picture pixels
# wide: eight a row would leave a Great 45 px of detail; fixes "walk_per", "act_per" in build.py read them). Three silhouettes that
# never read as one figure recoloured: the Meeting wide and low (a table on a ring of chair legs), the Deadline tall and narrow (a
# clock-bell on long streamers), the Deep-Sea Director a tall man with a lure over his head.
GREAT_STYLE = ("A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the "
               "things inside the first reference image (a game screenshot: look at the figures, desks and screens there) and as the sprites "
               "in the second reference image (an approved sprite sheet of this game: copy its pixel size, its one-pixel dark outline and its "
               "shading exactly): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step shading lit from the top "
               "left, a limited palette of slate, teal, violet, warm amber and hot pink plus the creature's own colours. It is a HUGE creature, "
               "an ancient horror of the office, so it is drawn LARGE on the sheet: with the same small pixels as the second image, but many "
               "more of them. ")
GREAT_ROWS = ("TOP row: SIDE VIEW, facing RIGHT (turned three-quarter, never a flat thin profile). MIDDLE row: FRONT VIEW, toward the viewer. "
              "BOTTOM row: BACK VIEW, seen from behind (no glowing eyes from behind). All as seen from the game's high three-quarter top-down "
              "camera. The design, colours and size are identical in all sprites. Background: one perfectly flat solid pure green colour "
              "(#00FF00) everywhere, no shadows, no floor, no grid lines, no frames, no motion lines, no impact stars. No text, no numbers, "
              "no labels, no letters, no symbols written anywhere.")
GREAT_LAYOUT = ("Lay out exactly TWELVE sprites of this one creature in a grid of THREE rows and FOUR columns (four sprites in every row, count "
                "them), evenly spaced, never touching, all at exactly the same LARGE scale (each sprite about {size} of the image height, "
                "filling its place in the grid), each row on its own ground line. ")
GREAT_MOVE = ("Lay out exactly NINE sprites of this one creature in a grid of THREE rows and THREE columns, evenly spaced, never touching, all at "
              "exactly the same LARGE scale (each sprite about {size} of the image height, as large as in the fourth image), each row on its "
              "own ground line. In every row the three poses are, in order: 1 the windup, a clear warning before the attack: {wind}; 2 the "
              "blow: {strike}; 3 the follow-through: {follow}. ")
MEETING_WHO = ("The character is 'the Endless Meeting', an ancient horror grown from a weekly meeting that nobody ever closed, NOT a person, no "
               "head, no arms, no legs of its own: a big OVAL CONFERENCE TABLE of warm reddish-brown wood that FLOATS a little above the floor. "
               "We look down onto its table top from the game's high camera, so the top is a wide oval. The wood grain of the top is full of "
               "small glowing cyan eyes without pupils, scattered like knots in the wood. In the middle of the table sits a dark grey "
               "three-cornered conference speakerphone with a glowing cyan ring of light on top: its mouth. SIX grey office swivel chairs have "
               "grown into the table's rim all round it: their grey backrests stand up round the edge of the table like a crown, and under the "
               "table their dark five-armed wheeled bases on grey gas-lift columns hang down and splay out like the legs of a spider, the small "
               "black wheels just above the floor. Between them a bundle of slate-grey cables and a few dark violet tentacles hangs down from "
               "under the table. It is WIDER than it is tall (about four fifths as tall as it is wide). Look and colours from the third image "
               "(the game's older sprite of it: take ONLY its look and colours, never its proportions). ")
DEADLINE_WHO = ("The character is 'the Deadline', an ancient horror of time pressure, NOT a person, no legs: a floating JELLYFISH whose round "
                "bell is a big office WALL CLOCK: a round clock face (a cream-white dial, two dark hands standing at five to five, short dark "
                "tick marks, NO numbers) in a thick round dark teal rim, with a short translucent pale teal jellyfish skirt flaring out under "
                "the clock. Small glowing cyan lights (eyes without pupils) sit along the rim. From under it hang long, thin, wavy tentacles "
                "that are office LANYARDS (cords in dusty violet and brown, two of them ending in small white ID cards), trailing down to just "
                "above the floor, with two torn white calendar pages caught in them. One longer tentacle on its right holds a long curved "
                "cream-white CLOCK HAND like a sickle blade. It floats and never touches the floor. It is TALLER than it is wide (about twice as "
                "tall as the clock is wide). Look and colours from the third image (the game's older sprite of it: take ONLY its look and "
                "colours, never its proportions). ")
GREAT_FLOAT = ("It floats: in the side view it is turned three-quarter to the right, in the front view it faces the viewer, from behind we "
               "see its back. ")
OWN["great-meeting-walk"] = (GREAT_STYLE + MEETING_WHO + GREAT_FLOAT + GREAT_LAYOUT.format(size="one quarter") +
    ("In every row the four sprites are, in order: 1 floating still, level, the chair bases hanging down, the eyes open; 2 floating still, "
     "a pixel higher, the chair bases and the cables swaying a little to the other side; 3 DEFEATED: the meeting is over: the table tipped "
     "and sagging low, every eye shut, the speakerphone dark, the chairs hanging limp, the tentacles gone limp; 4 FREED: a plain wooden "
     "conference table with six plain grey swivel chairs round it, standing on the floor, no eyes, no tentacles, the speakerphone dark. ") + GREAT_ROWS)
OWN["great-meeting-act"] = (GREAT_STYLE + MEETING_WHO + "The FOURTH image is this creature's own sheet: the same design, size and pixel size exactly. " +
    GREAT_FLOAT + GREAT_LAYOUT.format(size="one quarter") +
    ("In every row the four sprites are, in order: 1 floating still, level, exactly as in the fourth image; 2 the windup: the table tilted "
     "BACK, the speakerphone's cyan ring blazing, a small stack of white paper pages rising out of the speakerphone, every eye wide open, "
     "the chair bases drawn up; 3 the blow: the table tipped FORWARD toward where it faces, a short fan of five white paper pages flying "
     "out of the speakerphone (still touching it, every page whole and small), the eyes narrowed; 4 the follow-through: the table rocking "
     "back level, the speakerphone dimming, the chair bases swinging. ") + GREAT_ROWS)
for _mid, _m in {
    "agenda_ring": dict(wind="the table tilted back and lifted, every chair swivelled round to face outward, all the eyes wide open, the speakerphone's ring blazing",
                        strike="the whole table spinning like a top, tilted, the six chairs flung outward round it on their bases, the cables flying out in a circle",
                        follow="wobbling to a stop, the table tilted the other way, the chairs swinging back in, half the eyes shut"),
    "meeting_invite": dict(wind="the table leaning toward where it faces, the speakerphone's ring flashing, two of the chairs rolling a little out from the rim",
                           strike="two of the swivel chairs swung far out to both sides on their bases like open arms, beckoning, the speakerphone's ring blazing, the eyes all looking ahead",
                           follow="the two chairs swinging back into the rim, the table settling level"),
    "meeting_slam": dict(wind="the table rising HIGH in the air, tilted back, the chair bases drawn up under it, the eyes wide, the speakerphone's ring blazing",
                         strike="the table slammed DOWN flat onto the floor, the chair bases splayed flat out to every side, the cables spread on the floor, the eyes squeezed shut",
                         follow="lifting off the floor again, the chair bases folding back down under it"),
}.items():
    OWN[f"great-meeting-move-{_mid}"] = (GREAT_STYLE + MEETING_WHO + "The FOURTH image is this creature's own sheet: the same design, size and pixel size exactly. " +
                                         GREAT_FLOAT + GREAT_MOVE.format(size="one quarter", **_m) + GREAT_ROWS)
OWN["great-deadline-walk"] = (GREAT_STYLE + DEADLINE_WHO + GREAT_FLOAT + GREAT_LAYOUT.format(size="three tenths") +
    ("In every row the four sprites are, in order: 1 floating still, upright, the lanyard tentacles hanging down, the clock hand held low at "
     "its right; 2 floating still, a pixel higher, the bell skirt pulsing a little narrower, the tentacles swaying to the other side, the clock "
     "hand in the same tentacle; 3 DEFEATED: the clock face cracked across, the hands stopped, the cyan lights out, the bell sagging and "
     "tilted, the tentacles limp, the clock hand hanging down; 4 FREED: just a plain round office wall clock in its teal rim with a few loose "
     "lanyards hanging under it, no lights, no tentacles. ") + GREAT_ROWS)
OWN["great-deadline-act"] = (GREAT_STYLE + DEADLINE_WHO + "The FOURTH image is this creature's own sheet: the same design, size and pixel size exactly. " +
    GREAT_FLOAT + GREAT_LAYOUT.format(size="three tenths") +
    ("In every row the four sprites are, in order: 1 floating still, upright, exactly as in the fourth image; 2 the windup: the bell tilted "
     "back, the long tentacle with the curved clock hand drawn far back behind the bell, about to swing, the cyan lights blazing; 3 the blow: "
     "the clock hand swung forward at full stretch toward where it faces, the bell tipped forward, the tentacles streaming back; 4 the "
     "follow-through: the clock hand swung down across the front, the bell rocking back level. ") + GREAT_ROWS)
for _mid, _m in {
    "tick_burst": dict(wind="the bell squeezed small and tight, the clock hands spinning round, the tentacles curled up under the bell, the cyan lights blazing",
                       strike="the bell flung wide open, the skirt flared out flat, every tentacle whipped straight out in a ring all round it",
                       follow="the tentacles drifting back down, the bell pulsing back to its shape"),
    "overtime_storm": dict(wind="the bell shaking, the clock hands both pointing straight down at half past five, the tentacles wound tight round the clock hand",
                           strike="bursting: the clock face glowing, the skirt torn wide, the tentacles and the calendar pages whipping out in a full circle",
                           follow="sagging, the tentacles hanging loose and tangled, the bell tilted"),
    "deadline_bounce": dict(wind="coiling: the bell tilted onto its side, the tentacles wound tight into a spring under it, the clock hand pressed flat against the bell",
                            strike="spinning on its edge like a wheel, the clock face turned sideways, the tentacles wrapped round it in a spiral",
                            follow="uncoiling upright, the tentacles unwinding and swinging down"),
    "mgr_dash": dict(wind="leaning far back, the tentacles gathered up under the bell, the clock hand raised high, about to shoot forward",
                     strike="shooting forward bell first, tipped steeply toward where it faces, the tentacles and the clock hand streaming straight back behind it",
                     follow="braking: the bell tipped back, the tentacles flaring forward round it"),
}.items():
    OWN[f"great-deadline-move-{_mid}"] = (GREAT_STYLE + DEADLINE_WHO + "The FOURTH image is this creature's own sheet: the same design, size and pixel size exactly. " +
                                          GREAT_FLOAT + GREAT_MOVE.format(size="three tenths", **_m) + GREAT_ROWS)

# The Deep-Sea Director is a man's shape (an anglerfish head on a tall executive): he walks on drawn legs as the bosses do, with the
# humans' pictures (walk, act, blow, side, and a picture per move with its in-betweens), asked larger. His lure is what throws:
# lure_fan's glints leave it (figures.json `hand`). The briefcase stays in his LEFT hand.
FIGS["great-deepsea"] = dict(cls="boss", size="one third", ref="slice-pm", costume=True,
    who=("'the Deep-Sea Director', an ancient horror from the dark trench between the stars, a boss far taller and broader than an ordinary "
         "colleague: a tall gaunt executive with the HEAD OF A DEEP-SEA ANGLERFISH: a big pale grey-green fish head with a wide down-turned "
         "mouth, a beard of thin grey-green tentacles hanging from the chin down over his chest, and THREE round glowing cyan eyes without "
         "pupils in a triangle; from the top of the head a thin dark stalk curves up and forward and ends in a small glowing cyan LURE bulb "
         "hanging in front of his face. He wears a damp dark navy pinstripe suit with wide shoulders, a pale grey-green shirt, a dark teal "
         "tie and dark shoes, and holds ONE heavy brown leather briefcase crusted with small white barnacles in his LEFT hand in every "
         "sprite, always the left, hanging at his side; his right hand is free, grey-green and webbed. He is no possessed colleague: he is "
         "the horror itself, cold and calm."),
    wind="the head drawn back, the chin up, the lure stalk bent far back over the head, its bulb glowing bright, the right webbed hand raised beside the head, the briefcase in the left hand",
    strike1="the head and shoulders thrust forward, the lure stalk whipped forward so the glowing bulb hangs far out in front of the face, flashing, the right hand thrust forward, the briefcase in the left hand",
    strike2="the follow-through: leaning forward, the lure bulb swinging back up over the face, the right hand down across the body, the briefcase in the left hand",
    freed=("defeated and dazed: hunched and swaying, the three eyes dim and half shut, the lure dark and drooping, the briefcase hanging low in the left hand",
           "defeated: sunk down onto one knee, the head bowed, the lure dark and hanging, the briefcase on the floor beside him under his left hand"))
BLOWS["great-deepsea"] = ("throw", dict(ready=", the barnacled briefcase in the left hand at his side, the lure glowing in front of his face",
                                         rise=", the briefcase in the left hand, the lure swinging back up over the face",
    s=["the pull-back: the head and shoulders drawn back, the chin up, the lure stalk bent far back over the head so its glowing bulb is behind the head, the right webbed hand raised beside the head, the weight on the back foot",
       "the CONTACT: a long lunge onto the front foot, the head thrust far forward, the lure stalk whipped forward and down so the glowing bulb hangs far out in FRONT of the face at chest height, flashing, the right hand thrust forward",
       "just after the contact: the same lunge, the lure bulb swinging back up in front of the face, the right hand dropping",
       "the recovery: still bent forward over the front foot, the lure stalk swinging back over the head, the right hand down across the body"],
    d=["the pull-back facing the viewer: the head and shoulders drawn back, the chin up, the lure stalk bent far back so its glowing bulb is above and behind the head, the right webbed hand (the picture's left) raised beside the head",
       "the CONTACT, straight at the viewer: the head thrust down and forward at the camera, the lure stalk whipped forward so the glowing bulb hangs LOW in front of his chest, drawn large and flashing, CLEAR of the body, the right hand (the picture's left) thrust forward",
       "just after the contact: the lure bulb swinging back up in front of the face, the shoulders dipped",
       "the recovery: the right hand across in front of the belly, the lure back over the head, the knees bent, still facing the viewer"],
    u=["the pull-back seen from behind: the head drawn back toward us, the lure stalk bent back over the head so the glowing bulb hangs above the back of his head, the right hand (the picture's right) raised beside the head",
       "the CONTACT, away from the viewer: the head and shoulders thrust forward up the screen, the lure stalk whipped forward so the glowing bulb is beyond the head, just visible above it, the right arm stretched up and out to the right",
       "just after the contact: the right arm coming down at the right side, the lure bulb swinging back over the head",
       "the recovery seen from behind: bent forward away from us, the back rounded, the head low, the right elbow showing at the side"]))
KEEP["great-deepsea"] = ("The barnacled brown briefcase stays in his LEFT hand, clearly visible, in EVERY sprite (from the front on the picture's right, "
                         "from behind on the picture's left), never in the right hand, never a second one; the lure stalk always grows from the top of "
                         "his head and ends in ONE small glowing cyan bulb; the three cyan eyes glow and the tentacle beard hangs from his chin in every "
                         "sprite. Nothing flies through the air. ")
HURT_NOTE["great-deepsea"] = " (the barnacled briefcase still in his left hand, clearly visible; the lure still on its stalk over his head)"
MV["great-deepsea"] = {
    "pressure_ring": dict(wind="hunched and coiled, the throat and cheeks swelling up round like a puffer fish, the tentacle beard bristling out, the briefcase pressed to his side in the left hand",
                          strike="bursting open: both arms flung wide open to both sides, the head thrown back, the wide mouth open in a deep roar, the tentacle beard flung out, the briefcase held out wide in the left hand",
                          after="the arms still wide but dropping, the mouth closing, the beard settling",
                          follow="the arms low at the sides, hunched, the briefcase in the left hand, the lure swinging",
                          rise=UP + ", the briefcase in the left hand"),
    "deep_call": dict(wind="the right webbed hand raised to the side of the head, the lure dimming, the head tilted as if listening to the deep",
                      strike="the right arm raised high, beckoning with the webbed fingers, the lure blazing bright, the mouth open calling (front view: the raised arm beside the head; back view: the arm up beside the head)",
                      after="the right hand coming down to shoulder height, still beckoning",
                      follow="the right hand closing into a fist at his chest, the briefcase in the left hand", rise=UP + ", the briefcase in the left hand"),
    "deepsea_lunge": dict(wind="crouched LOW like a predator about to strike, the knees bent deep, the head thrust forward, the wide mouth opening, the briefcase held in front of the chest in the left hand like a shield",
                          strike="lunging forward at full speed in a long low stride, the body almost flat, the mouth gaping wide open showing rows of thin needle teeth, the lure streaming back over the head, the briefcase held in front in the left hand (front view: the gaping mouth and the head come at the viewer, large and low; back view: leaning away up the screen, the sole of the back foot showing)",
                          after="still lunging but braking: the front foot planted hard, the body rearing up, the mouth closing",
                          follow="skidding to a stop, leaning back, the right arm out for balance, the briefcase in the left hand", rise=UP + ", the briefcase in the left hand"),
}
LEAN |= {"great-deepsea"}
GREATS = ("great-meeting", "great-deadline", "great-deepsea")


def main():
    refs = {"_doc": "The reference pictures each sheet was generated with (gen.sh passes them to the image model, in this order). `frames/` is docs/images/art-overhaul/ (style frame A); `ref/slice-*.png` is a crop of the slice's approved sheet of that kind (art/slices/src/a-*.jpg, its first two columns: the proportions and the hand); `ref/<id>-design.png` is the game's own older sprite (mkrefs.py), for the costume only; `src/` is an earlier picture here."}
    for fid, f in FIGS.items():
        head = STYLE + "The character is " + f["who"] + (COSTUME if f["costume"] else "") + " " + LAYOUT.format(size=f["size"])
        (HERE / "prompts" / f"{fid}-walk.txt").write_text(head + WALK + ROWS + "\n")
        e1, e2 = DOWN if f["cls"] == "hero" else f.get("freed", FREED)
        act = ACT.format(wind=f["wind"], strike1=f["strike1"], strike2=f["strike2"], end1=e1, end2=e2)
        ahead = head.replace("Costume and colours from the third image", "The FOURTH image is this character's own walk sheet: the same design, proportions, size and pixel size exactly. Costume and colours from the third image") if f["costume"] else head.replace("The character is ", "The THIRD image is this character's own walk sheet: the same design, proportions, size and pixel size exactly. The character is ", 1)
        (HERE / "prompts" / f"{fid}-act.txt").write_text(ahead + act + ROWS + "\n")
        base = ["frames/frame-a-pixel-office.jpg", f"ref/{f['ref']}.png"] + ([f"ref/{fid}-design.png"] if f["costume"] else [])
        refs[f"{fid}-walk"] = base
        refs[f"{fid}-act"] = base + [f"src/{fid}-walk.jpg"]
        # (the image tool takes three references at most: the frame, the figure's own walk sheet, the pose guide)
        if fid in LEAN:
            continue
        shead = STRIKE_STYLE + "The character is " + f["who"] + " " + STRIKE_LAYOUT
        (HERE / "prompts" / f"{fid}-strike.txt").write_text(shead + STRIKE_ROWS.format(**STRIKES[fid]) + "\n")
        refs[f"{fid}-strike"] = ["frames/frame-a-pixel-office.jpg", f"src/{fid}-walk.jpg", "ref/pose-strike.png"]
    for fid, f in FIGS.items():
        who = "The character is " + f["who"] + " "
        (HERE / "prompts" / f"{fid}-blow.txt").write_text(BLOW_STYLE + who + BLOW_LAYOUT.format(n="EIGHTEEN", per="SIX") + blow_text(fid) + BLOW_END.format(keep=KEEP[fid]) + "\n")
        refs[f"{fid}-blow"] = [f"src/{fid}-walk.jpg", f"src/{fid}-act.jpg", f"ref/pose-blow-{BLOWS[fid][0]}.png"]
        if fid in KEEP2:
            (HERE / "prompts" / f"{fid}-blow2.txt").write_text(BLOW_STYLE + who + BLOW_LAYOUT.format(n="EIGHTEEN", per="SIX") + blow_text(fid, True) + BLOW_END.format(keep=KEEP[fid] + KEEP2[fid]) + "\n")
            refs[f"{fid}-blow2"] = refs[f"{fid}-blow"]
        (HERE / "prompts" / f"{fid}-side.txt").write_text(BLOW_STYLE + who + SIDE_LAYOUT + side_text(fid) + BLOW_END.format(keep=KEEP[fid]) + "\n")
        refs[f"{fid}-side"] = [f"src/{fid}-walk.jpg", f"src/{fid}-act.jpg", f"ref/pose-side-{BLOWS[fid][0]}.png"]
        (HERE / "prompts" / f"{fid}-hurt.txt").write_text(BLOW_STYLE + who + BLOW_LAYOUT.format(n="TWELVE", per="FOUR") + hurt_text(fid) + BLOW_END.format(keep=KEEP[fid]) + "\n")
        refs[f"{fid}-hurt"] = [f"src/{fid}-walk.jpg", f"src/{fid}-act.jpg", "ref/pose-hurt.png"]
    for fid, moves in MOVES.items():
        f = FIGS[fid]
        if fid in LEAN:
            continue
        for mid, m in moves.items():
            (HERE / "prompts" / f"{fid}-move-{mid}.txt").write_text(STRIKE_STYLE + "The character is " + f["who"] + " " + MOVE_LAYOUT.format(**m) + "\n")
            refs[f"{fid}-move-{mid}"] = ["frames/frame-a-pixel-office.jpg", f"src/{fid}-walk.jpg"]
    for fid, moves in MV.items():
        f = FIGS[fid]
        for mid, m in moves.items():
            lay = MV_LAYOUT
            if fid in LEAN:
                lay = lay.replace("The THIRD reference image is an earlier sheet of this same attack (three rows of three: windup, blow, follow-through): keep its design and what reads well in it, and draw the attack again as described here, with the two drawings in between. ", "")
            (HERE / "prompts" / f"{fid}-mv-{mid}.txt").write_text(BLOW_STYLE + "The character is " + f["who"] + " " + lay.format(**m) + BLOW_END.format(keep=KEEP[fid]) + "\n")
            refs[f"{fid}-mv-{mid}"] = [f"src/{fid}-walk.jpg", f"src/{fid}-act.jpg"] + ([] if fid in LEAN else [f"src/{fid}-move-{mid}.jpg"])
    for name, f in FIX.items():
        (HERE / "prompts" / f"{name}.txt").write_text(fix_text(name) + "\n")
        refs[name] = [f"src/{f['fid']}-walk.jpg", f"src/{f['fid']}-act.jpg", "src/" + next(HERE.glob(f"src/{f['fid']}-{f['ref']}.*")).name]
    # Phase 3 (floor 4 gate g1: his chest-high, squat and dash drawings read as another, chibi man next to the overhead
    # walk): these pictures drawn again with the overhead walk's own build named in the prompt, and the rainbow named as
    # the lanyard with its ID card that the walk sheet shows (the scarf of the text streamed in the dash).
    for name in P3_REDRAW:
        path = HERE / "prompts" / f"{name}.txt"
        t = path.read_text()
        for a, b in P3_SAY:
            assert a in t, (name, a[:40])
            t = t.replace(a, b)
        t = t.replace("the scarf streaming behind", "the lanyard and its ID card flat against his chest").replace("rainbow scarf", "rainbow lanyard").replace("scarf", "lanyard")
        path.write_text(t)
    for name, text in OWN.items():
        (HERE / "prompts" / f"{name}.txt").write_text(text + "\n")
    refs["de-printer-walk"] = ["frames/frame-a-pixel-office.jpg", "ref/slice-klant.png", "ref/de-printer-design.png"]
    refs["de-printer-act"] = refs["de-printer-walk"] + ["src/de-printer-walk.jpg"]
    refs["de-printer-move-printer_toner"] = refs["de-printer-act"]
    refs["boss-printer-walk"] = ["frames/frame-a-pixel-office.jpg", "ref/slice-klant.png", "ref/boss-printer-design.png"]
    refs["boss-printer-act"] = refs["boss-printer-walk"] + ["src/boss-printer-walk.jpg"]
    for _mid in ("paper_jam", "toner_spray", "printer_bounce"):
        refs[f"boss-printer-move-{_mid}"] = refs["boss-printer-act"]
    for fid in ("de-ringlamp", "de-melding", "de-zwam"):
        # (phase 3: the approved small thing, the Printer, as the second reference)
        refs[f"{fid}-walk"] = ["frames/frame-a-pixel-office.jpg", "src/de-printer-walk.jpg", f"ref/{fid}-design.png"]
        refs[f"{fid}-act"] = refs[f"{fid}-walk"] + [f"src/{fid}-walk.jpg"]
    # Phase 4: the Deep-Sea Director's second-pass pictures asked larger (a Great is 88-104 px: a fifth of the picture's height would
    # leave him 50 px of detail).
    for name, a, b in (("great-deepsea-blow", "a standing sprite about one fifth", "a standing sprite about one quarter"),
                       ("great-deepsea-hurt", "a standing sprite about one fifth", "a standing sprite about one quarter"),
                       ("great-deepsea-side", "a standing sprite about one fifth", "a standing sprite about one third"),
                       ("great-deepsea-mv-pressure_ring", "a standing sprite about one fifth", "a standing sprite about three tenths"),
                       ("great-deepsea-mv-deep_call", "a standing sprite about one fifth", "a standing sprite about three tenths"),
                       ("great-deepsea-mv-deepsea_lunge", "a standing sprite about one fifth", "a standing sprite about three tenths")):
        path = HERE / "prompts" / f"{name}.txt"
        tx = path.read_text()
        assert a in tx, name
        path.write_text(tx.replace(a, b))
    # Phase 4: the Greats. The second reference is an approved sheet of a figure of their kind: the Big Printer's walk for the two
    # that are no person (a thing of its size, drawn with its pixel size), the slice's boss sheet for the Deep-Sea Director.
    for fid in ("great-meeting", "great-deadline"):
        refs[f"{fid}-walk"] = ["frames/frame-a-pixel-office.jpg", "src/boss-printer-walk.jpg", f"ref/{fid}-design.png"]
        refs[f"{fid}-act"] = refs[f"{fid}-walk"] + [f"src/{fid}-walk.jpg"]
        for name in OWN:
            if name.startswith(f"{fid}-move-"):
                refs[name] = refs[f"{fid}-act"]
    (HERE / "refs.json").write_text(json.dumps(refs, indent=1) + "\n")


if __name__ == "__main__":
    main()
