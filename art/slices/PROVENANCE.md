# Provenance of the style slices' art

Every picture under `themes/b_helpdesk/slice/` comes from one of the pictures below.

- **Model:** agy `generate_image` (Google's image model through the Antigravity CLI, Mark's Ultra
  login; the tool reported `gemini-nano-banana-3`), called by `gen.sh`.
- **Date:** 28 Dec 2026.
- **Reference images:** per picture below (`refs.json`). `frames/` is `docs/images/art-overhaul/`,
  our own style frames of the same day; `ref/` holds crops of those frames (`a-hero-crop`: the
  hero of frame A, enlarged four times; `a-enemies-crop`: its three colleagues, enlarged three
  times; `b-klant-crop`: the third figure of `frame-b-enemy`); `src/` is an earlier sheet here.
- **Edits:** none on the pictures in `src/` (saved as delivered, JPEG, 1344 x 756). Everything
  after that is done by `build.py` and can be run again.
- **Tries:** one per picture, except `b-hero-act-f` (the first try's third and fourth figures
  overlapped and the third had turned its back; made again with a sharper prompt) and style A's
  figures (first tried as one row per facing, `a-hero-first` among them: those sprites came out
  70 pixels tall; the three-row sheets are the ones kept). Calls that failed on the service's
  capacity were sent again unchanged.
- **Wording:** the sentence about the gap between two figures in the `b-*` prompts was sharpened
  after the first eight sheets were made (`b-*-walk-f`, `b-klant-act-f`, `b-hero-walk-b`,
  `b-hero-act-b`, `b-klant-walk-b`); for those the prompt read "evenly spaced, never touching or
  overlapping,". The rest of each prompt file is the wording behind the kept picture.
- `src/fx-b.jpg` (style B's shots and hearts) is from the first slices, made without a reference.
- No prompt names a game, a studio or an artist (AGENTS.md rule 2).

## src/a-hero.jpg

Used for: style A: `a/hero.png`.

References: `frames/frame-a-pixel-office.jpg`, `src/a-hero-first.jpg`.

Prompt (`prompts/a-hero.txt`):

> A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the characters inside the first reference image (a game screenshot): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step shading lit from the top left, the same limited palette of slate, teal, violet, warm amber and hot pink. The character is the orange-haired helpdesk hero (the second image shows him: copy that design exactly): orange hair, a dark headset with a microphone, an orange shirt with grey sleeves and a lanyard, dark blue trousers, white-brown shoes, holding a light grey mechanical keyboard. Lay out TWENTY-ONE sprites of this one character in three rows of seven, widely and evenly spaced, never touching, all at exactly the same small scale (each sprite about one fifth of the image height), each row standing on its own ground line. In every row the seven poses are: 1 standing idle; 2, 3, 4, 5 a four-frame walk cycle (2 one leg forward, foot landing; 3 legs passing; 4 the other leg forward, foot landing; 5 legs passing), arms swinging opposite to the legs; 6 the keyboard raised high behind the head, winding up; 7 the keyboard swung down in front at full stretch. TOP row: the character facing RIGHT (side view). MIDDLE row: the character facing the viewer (front view, walking down the screen). BOTTOM row: the character seen from BEHIND (back view, walking up the screen, we see the back of the head and the back, no face). All as seen from the game's high three-quarter top-down camera. The design, colours and size are identical in all sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines, no frames. No text, no numbers, no labels.

## src/a-hero-first.jpg

Used for: only as a reference for `a-hero` (a first sheet of two rows; its sprites are not in the build).

References: `frames/frame-a-pixel-office.jpg`, `ref/a-hero-crop.jpg`.

Prompt (`prompts/a-hero-first.txt`):

> A pixel art sprite sheet for a 2D game, drawn at exactly the same tiny scale and in exactly the same pixel style as the characters inside the first reference image (a game screenshot): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step shading lit from the top left, the same limited palette. The character is the orange-haired helpdesk hero from that screenshot (the second image is an enlarged crop of him): orange hair, a dark headset with a microphone, an orange shirt with grey sleeves and a lanyard, dark blue trousers, white-brown shoes, holding a light grey mechanical keyboard. IMPORTANT SIZE: every sprite is SMALL, exactly as small as the hero is in the screenshot: about one seventh of the image height (roughly 105 image pixels tall), drawn with the same coarse pixels as in the screenshot, so the sheet is mostly empty background. Lay out FOURTEEN sprites in two rows of seven, widely spaced, never touching, all the same scale, each row on its own ground line. Top row, the character facing RIGHT (side view from the game's high three-quarter top-down camera): 1 standing idle; 2, 3, 4, 5 a four-frame walk cycle (2 one leg forward, foot landing; 3 legs passing; 4 the other leg forward, foot landing; 5 legs passing), arms swinging; 6 the keyboard raised high behind the head, winding up; 7 the keyboard swung down in front at full stretch. Bottom row: the same seven poses with the character facing the viewer (front view, walking down the screen). Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines. No text, no numbers, no labels.

## src/a-klant.jpg

Used for: style A: `a/klant.png`.

References: `frames/frame-a-pixel-office.jpg`, `ref/a-enemies-crop.jpg`.

Prompt (`prompts/a-klant.txt`):

> A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the characters inside the first reference image (a game screenshot): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step shading lit from the top left, the same limited palette of slate, teal, violet, warm amber and hot pink. The character is 'the Customer', a possessed office visitor in the style of the possessed colleagues in the screenshot (the second image is an enlarged crop of them): a stocky, balding, furious middle-aged man in a mustard-yellow coat over a beige shirt, dark grey trousers and brown shoes, with glowing cyan eyes and small dark violet tentacles curling up from his collar. Lay out TWENTY-ONE sprites of this one character in three rows of seven, widely and evenly spaced, never touching, all at exactly the same small scale (each sprite about one fifth of the image height), each row standing on its own ground line. In every row the seven poses are: 1 standing idle; 2, 3, 4, 5 a four-frame walk cycle (2 one leg forward, foot landing; 3 legs passing; 4 the other leg forward, foot landing; 5 legs passing), arms swinging opposite to the legs; 6 leaning back with one fist raised high, winding up; 7 lunging forward, slamming the fist down, mouth wide open. TOP row: the character facing RIGHT (side view). MIDDLE row: the character facing the viewer (front view, walking down the screen). BOTTOM row: the character seen from BEHIND (back view, walking up the screen, we see the back of the head and the back, no face). All as seen from the game's high three-quarter top-down camera. The design, colours and size are identical in all sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines, no frames. No text, no numbers, no labels.

## src/a-pm.jpg

Used for: style A: `a/pm.png`.

References: `frames/frame-a-pixel-office.jpg`, `ref/a-enemies-crop.jpg`.

Prompt (`prompts/a-pm.txt`):

> A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the characters inside the first reference image (a game screenshot): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step shading lit from the top left, the same limited palette of slate, teal, violet, warm amber and hot pink. The character is 'the Project Manager', a possessed office manager in the style of the possessed colleagues in the screenshot (the second image is an enlarged crop of them): tall, slicked-back dark hair, a slate-blue suit, a white shirt with a hot pink tie, black shoes, with glowing cyan eyes and small dark violet tentacles curling up from his collar. Lay out TWENTY-ONE sprites of this one character in three rows of seven, widely and evenly spaced, never touching, all at exactly the same small scale (each sprite about one fifth of the image height), each row standing on its own ground line. In every row the seven poses are: 1 standing idle; 2, 3, 4, 5 a four-frame walk cycle (2 one leg forward, foot landing; 3 legs passing; 4 the other leg forward, foot landing; 5 legs passing), arms swinging opposite to the legs; 6 one arm drawn far back holding a hot pink paper ticket, winding up; 7 the arm whipped forward at full stretch, throwing the ticket. TOP row: the character facing RIGHT (side view). MIDDLE row: the character facing the viewer (front view, walking down the screen). BOTTOM row: the character seen from BEHIND (back view, walking up the screen, we see the back of the head and the back, no face). All as seen from the game's high three-quarter top-down camera. The design, colours and size are identical in all sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines, no frames. No text, no numbers, no labels.

## src/a-stagiair.jpg

Used for: style A: `a/stagiair.png`.

References: `frames/frame-a-pixel-office.jpg`, `ref/a-enemies-crop.jpg`.

Prompt (`prompts/a-stagiair.txt`):

> A pixel art sprite sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the characters inside the first reference image (a game screenshot): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline, three-step shading lit from the top left, the same limited palette of slate, teal, violet, warm amber and hot pink. The character is 'the Intern', a possessed young office worker in the style of the possessed colleagues in the screenshot (the second image is an enlarged crop of them): skinny, neat dark hair, a pale blue shirt with a loose violet tie, beige trousers and white sneakers, a paper coffee cup in one hand, with glowing cyan eyes, a wide grin and small dark violet tentacles curling up from his collar. Lay out TWENTY-ONE sprites of this one character in three rows of seven, widely and evenly spaced, never touching, all at exactly the same small scale (each sprite about one fifth of the image height), each row standing on its own ground line. In every row the seven poses are: 1 standing idle; 2, 3, 4, 5 a four-frame walk cycle (2 one leg forward, foot landing; 3 legs passing; 4 the other leg forward, foot landing; 5 legs passing), arms swinging opposite to the legs; 6 crouched low like a sprinter, winding up; 7 lunging forward at full stretch, the cup thrust out. TOP row: the character facing RIGHT (side view). MIDDLE row: the character facing the viewer (front view, walking down the screen). BOTTOM row: the character seen from BEHIND (back view, walking up the screen, we see the back of the head and the back, no face). All as seen from the game's high three-quarter top-down camera. The design, colours and size are identical in all sprites. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no grid lines, no frames. No text, no numbers, no labels.

## src/b-hero-act-b.jpg

Used for: style B: `b/hero_b.png` (frames 6-11).

References: `src/b-hero-walk-f.jpg`, `frames/frame-b-hero.jpg`.

Prompt (`prompts/b-hero-act-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is exactly the helpdesk worker hero from the first reference image: same friendly face with a calm focused expression, messy orange hair, round glasses, teal headset with a small microphone, cream short-sleeved shirt, orange lanyard with a badge, dark slate-purple trousers, grey-teal sneakers, holding a black mechanical keyboard, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, relaxed, keyboard held ready in both hands; frame 2 anticipation: knees bent, body twisted back, the keyboard raised high behind the shoulder; frame 3 the swing in mid air: body uncoiling, the keyboard a stretched fast arc in front of him; frame 4 the end of the swing: arms fully stretched forward and down, body leaning far forward on the front leg; frame 5 recovering, pulling the keyboard back; frame 6 flinching from a hit: knocked backward, shoulders up, one foot off the ground, eyes shut. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-hero-act-f.jpg

Used for: style B: `b/hero_f.png` (frames 6-11).

References: `frames/frame-b-hero.jpg`, `src/b-hero-walk-f.jpg`.

Prompt (`prompts/b-hero-act-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is exactly the helpdesk worker hero from the first reference image: same friendly face with a calm focused expression, messy orange hair, round glasses, teal headset with a small microphone, cream short-sleeved shirt, orange lanyard with a badge, dark slate-purple trousers, grey-teal sneakers, holding a black mechanical keyboard, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or keyboard of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, relaxed, keyboard held ready in both hands; frame 2 anticipation: knees bent, body twisted back, the keyboard raised high behind the shoulder; frame 3 the swing in mid air: still facing right, body uncoiling, both arms sweeping the keyboard forward at shoulder height; frame 4 the end of the swing: arms fully stretched forward and down, body leaning far forward on the front leg; frame 5 recovering, pulling the keyboard back; frame 6 flinching from a hit: knocked backward, shoulders up, one foot off the ground, eyes shut. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-hero-walk-b.jpg

Used for: style B: `b/hero_b.png` (frames 0-5).

References: `src/b-hero-walk-f.jpg`, `frames/frame-b-hero.jpg`.

Prompt (`prompts/b-hero-walk-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is exactly the helpdesk worker hero from the first reference image: same friendly face with a calm focused expression, messy orange hair, round glasses, teal headset with a small microphone, cream short-sleeved shirt, orange lanyard with a badge, dark slate-purple trousers, grey-teal sneakers, holding a black mechanical keyboard, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-hero-walk-f.jpg

Used for: style B: `b/hero_f.png` (frames 0-5).

References: `frames/frame-b-hero.jpg`, `frames/frame-b-office.jpg`.

Prompt (`prompts/b-hero-walk-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The character is exactly the helpdesk worker hero from the first reference image: same friendly face with a calm focused expression, messy orange hair, round glasses, teal headset with a small microphone, cream short-sleeved shirt, orange lanyard with a badge, dark slate-purple trousers, grey-teal sneakers, holding a black mechanical keyboard, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-klant-act-b.jpg

Used for: style B: `b/klant_b.png` (frames 6-11).

References: `src/b-klant-walk-f.jpg`, `ref/b-klant-crop.jpg`.

Prompt (`prompts/b-klant-act-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Customer', exactly as in the first reference image: a stocky, furious, balding middle-aged man in a mustard-yellow coat over a beige shirt, dark grey trousers and brown shoes, a crumpled white receipt in one fist, possessed: glowing cyan eyes, an angry open mouth, small dark violet tentacles curling out of his collar and sleeves, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, hunched and fuming, fists clenched; frame 2 winding up: leaning far back, chest out, fist with the receipt raised high, taking a huge breath; frame 3 lunging forward: body stretched forward, slamming the fist with the receipt down in front of him; frame 4 a heavy stomp forward, shouting, both arms flung wide; frame 5 flinching from a hit: knocked backward, head thrown back, arms loose; frame 6 freed from the possession: the same man but ordinary, no glowing eyes and no tentacles, normal brown eyes, standing confused and dazed, scratching his head. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-klant-act-f.jpg

Used for: style B: `b/klant_f.png` (frames 6-11).

References: `src/b-klant-walk-f.jpg`, `ref/b-klant-crop.jpg`.

Prompt (`prompts/b-klant-act-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Customer', exactly as in the first reference image: a stocky, furious, balding middle-aged man in a mustard-yellow coat over a beige shirt, dark grey trousers and brown shoes, a crumpled white receipt in one fist, possessed: glowing cyan eyes, an angry open mouth, small dark violet tentacles curling out of his collar and sleeves, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, hunched and fuming, fists clenched; frame 2 winding up: leaning far back, chest out, fist with the receipt raised high, taking a huge breath; frame 3 lunging forward: body stretched forward, slamming the fist with the receipt down in front of him; frame 4 a heavy stomp forward, shouting, both arms flung wide; frame 5 flinching from a hit: knocked backward, head thrown back, arms loose; frame 6 freed from the possession: the same man but ordinary, no glowing eyes and no tentacles, normal brown eyes, standing confused and dazed, scratching his head. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-klant-walk-b.jpg

Used for: style B: `b/klant_b.png` (frames 0-5).

References: `src/b-klant-walk-f.jpg`, `ref/b-klant-crop.jpg`.

Prompt (`prompts/b-klant-walk-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Customer', exactly as in the first reference image: a stocky, furious, balding middle-aged man in a mustard-yellow coat over a beige shirt, dark grey trousers and brown shoes, a crumpled white receipt in one fist, possessed: glowing cyan eyes, an angry open mouth, small dark violet tentacles curling out of his collar and sleeves, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-klant-walk-f.jpg

Used for: style B: `b/klant_f.png` (frames 0-5).

References: `ref/b-klant-crop.jpg`.

Prompt (`prompts/b-klant-walk-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The character is 'the Customer', exactly as in the first reference image: a stocky, furious, balding middle-aged man in a mustard-yellow coat over a beige shirt, dark grey trousers and brown shoes, a crumpled white receipt in one fist, possessed: glowing cyan eyes, an angry open mouth, small dark violet tentacles curling out of his collar and sleeves, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-pm-act-b.jpg

Used for: style B: `b/pm_b.png` (frames 6-11).

References: `src/b-pm-walk-f.jpg`.

Prompt (`prompts/b-pm-act-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Project Manager': a tall, smug office manager with slicked-back dark hair, a slate-blue suit jacket over a white shirt with a hot pink tie, slate-blue suit trousers and black shoes, possessed: glowing cyan eyes, a thin cold smile, a few small dark violet tentacles curling out of his collar, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, upright and smug, one hand adjusting his tie; frame 2 winding up: leaning back, pulling a hot pink paper ticket from his jacket, arm drawn far back; frame 3 the throw: arm whipped forward at full stretch, flicking the pink ticket, body leaning forward; frame 4 follow-through: arm across his body, jacket swinging; frame 5 flinching from a hit: knocked backward, hair out of place, arms up; frame 6 freed from the possession: the same man but ordinary, no glowing eyes and no tentacles, normal eyes, standing confused, straightening his jacket. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-pm-act-f.jpg

Used for: style B: `b/pm_f.png` (frames 6-11).

References: `src/b-pm-walk-f.jpg`.

Prompt (`prompts/b-pm-act-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Project Manager': a tall, smug office manager with slicked-back dark hair, a slate-blue suit jacket over a white shirt with a hot pink tie, slate-blue suit trousers and black shoes, possessed: glowing cyan eyes, a thin cold smile, a few small dark violet tentacles curling out of his collar, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, upright and smug, one hand adjusting his tie; frame 2 winding up: leaning back, pulling a hot pink paper ticket from his jacket, arm drawn far back; frame 3 the throw: arm whipped forward at full stretch, flicking the pink ticket, body leaning forward; frame 4 follow-through: arm across his body, jacket swinging; frame 5 flinching from a hit: knocked backward, hair out of place, arms up; frame 6 freed from the possession: the same man but ordinary, no glowing eyes and no tentacles, normal eyes, standing confused, straightening his jacket. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-pm-walk-b.jpg

Used for: style B: `b/pm_b.png` (frames 0-5).

References: `src/b-pm-walk-f.jpg`.

Prompt (`prompts/b-pm-walk-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Project Manager': a tall, smug office manager with slicked-back dark hair, a slate-blue suit jacket over a white shirt with a hot pink tie, slate-blue suit trousers and black shoes, possessed: glowing cyan eyes, a thin cold smile, a few small dark violet tentacles curling out of his collar, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-pm-walk-f.jpg

Used for: style B: `b/pm_f.png` (frames 0-5).

References: `frames/frame-b-office.jpg`.

Prompt (`prompts/b-pm-walk-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The character is 'the Project Manager': a tall, smug office manager with slicked-back dark hair, a slate-blue suit jacket over a white shirt with a hot pink tie, slate-blue suit trousers and black shoes, possessed: glowing cyan eyes, a thin cold smile, a few small dark violet tentacles curling out of his collar, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-stagiair-act-b.jpg

Used for: style B: `b/stagiair_b.png` (frames 6-11).

References: `src/b-stagiair-walk-f.jpg`.

Prompt (`prompts/b-stagiair-act-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Intern': a skinny, over-eager young office intern with neat dark hair, a pale blue shirt that is too big for him, a loose violet tie, beige chinos and white sneakers, a paper coffee cup in one hand, possessed: glowing cyan eyes, a wide fixed grin, a few small dark violet tentacles curling out of his collar, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, twitchy, bouncing on his toes; frame 2 winding up: crouched low like a sprinter, the coffee cup pulled back; frame 3 darting forward: body stretched nearly horizontal in a lunge, the coffee cup thrust forward; frame 4 skidding to a stop, arms windmilling, tie flying; frame 5 flinching from a hit: knocked backward, limbs flailing; frame 6 freed from the possession: the same young man but ordinary, no glowing eyes and no tentacles, normal eyes, standing confused and sheepish, looking into his empty cup. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-stagiair-act-f.jpg

Used for: style B: `b/stagiair_f.png` (frames 6-11).

References: `src/b-stagiair-walk-f.jpg`.

Prompt (`prompts/b-stagiair-act-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Intern': a skinny, over-eager young office intern with neat dark hair, a pale blue shirt that is too big for him, a loose violet tie, beige chinos and white sneakers, a paper coffee cup in one hand, possessed: glowing cyan eyes, a wide fixed grin, a few small dark violet tentacles curling out of his collar, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames: frame 1 standing idle, twitchy, bouncing on his toes; frame 2 winding up: crouched low like a sprinter, the coffee cup pulled back; frame 3 darting forward: body stretched nearly horizontal in a lunge, the coffee cup thrust forward; frame 4 skidding to a stop, arms windmilling, tie flying; frame 5 flinching from a hit: knocked backward, limbs flailing; frame 6 freed from the possession: the same young man but ordinary, no glowing eyes and no tentacles, normal eyes, standing confused and sheepish, looking into his empty cup. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-stagiair-walk-b.jpg

Used for: style B: `b/stagiair_b.png` (frames 0-5).

References: `src/b-stagiair-walk-f.jpg`.

Prompt (`prompts/b-stagiair-walk-b.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The first reference image is this exact character in the same style (copy the design, proportions, colours and linework exactly; the last reference image, if there are two, is the same character from the model sheet). The character is 'the Intern': a skinny, over-eager young office intern with neat dark hair, a pale blue shirt that is too big for him, a loose violet tie, beige chinos and white sneakers, a paper coffee cup in one hand, possessed: glowing cyan eyes, a wide fixed grin, a few small dark violet tentacles curling out of his collar, seen in three-quarter BACK view from slightly above, facing and moving AWAY from the viewer toward the upper RIGHT of the image (we see the back of the head, the back and one side; the face is mostly hidden). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/b-stagiair-walk-f.jpg

Used for: style B: `b/stagiair_f.png` (frames 0-5).

References: `frames/frame-b-office.jpg`.

Prompt (`prompts/b-stagiair-walk-f.txt`):

> An animation sprite sheet for a 2D game, in the same hand-painted 2D game illustration style as the reference: clean confident dark linework, cel-shaded colour with soft gradients. The character is 'the Intern': a skinny, over-eager young office intern with neat dark hair, a pale blue shirt that is too big for him, a loose violet tie, beige chinos and white sneakers, a paper coffee cup in one hand, possessed: glowing cyan eyes, a wide fixed grin, a few small dark violet tentacles curling out of his collar, seen in three-quarter side view from slightly above, facing and moving to the RIGHT of the image (we see the front and one side). Draw the character SIX times in one horizontal row, evenly spaced with a clear empty gap between every two figures (no limb or prop of one figure may touch or overlap another figure), all at exactly the same scale and proportions, the soles on one common ground line, full body from head to shoes with margin in every frame. The face, the hair and the clothes are identical in every frame; only the pose changes. The six frames are the consecutive frames of one smooth looping walk cycle: frame 1 the leading foot lands, heel contact, the other leg stretched back; frame 2 the weight sinks on the leading leg, body lowest; frame 3 the back leg passes, body highest; frame 4 the other foot lands, heel contact; frame 5 the weight sinks on it, body lowest; frame 6 the first leg passes, body highest. The opposite arm swings with each leg, the torso leans into the walk, the head bobs, loose things (hair, tie, coat hem, lanyard, tentacles) trail a little behind the motion. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no gradients, no glow halo. No text, no numbers, no labels, no logos, no user interface.

## src/room-a.jpg

Used for: style A: `a/room.png`.

References: `frames/frame-a-pixel-office.jpg`.

Prompt (`prompts/room-a.txt`):

> Reproduce this exact pixel-art office room, same camera, same furniture, same colours, same pixel style, same lighting and the same violet glow from the door, but remove all the characters (the orange-haired hero and the three colleagues) and remove all the pink flying tickets, so the tiled floor is empty where they were. Change nothing else. No text.

## src/room-b.jpg

Used for: style B: `b/room.jpg`, `b/front.png` (mask), `b/light.png`.

References: `frames/frame-b-office.jpg`.

Prompt (`prompts/room-b.txt`):

> Reproduce this exact illustrated isometric office at night: same camera, same cubicles, desks, monitors, lamps, door with the violet glow, water cooler, same linework, same colours and same lighting. But remove all four characters (the orange-haired hero with the keyboard and the three possessed colleagues) and remove the pink flying papers and their trails, so the carpet-tile floor in the middle is empty and continues naturally where they stood, with the same pools of light. Change nothing else. No text.

## src/fx-b.jpg

Used for: style B: `b/fx/*.png` (cut by the first slices' build, commit 97d8a44).

References: none.

Prompt (`prompts/fx-b.txt`):

> A sheet of small game sprites for an original action game set in a haunted helpdesk office: eight separate items laid out in two rows of four with wide empty gaps between them, none touching or overlapping, each seen flat from the front, each complete and centred in its place: (1) a glossy red heart icon; (2) the same heart shape as an empty dark slate socket with a thin lighter rim; (3) a hot pink paper ticket stub with a notch cut from each short end, lying horizontally; (4) a hot pink glowing round orb with a bright core; (5) a hot pink diamond-shaped sticky note; (6) a hot pink folded paper plane pointing right; (7) a hot pink five-pointed star-shaped rubber stamp mark; (8) one single square pale cyan keyboard keycap, glowing, seen from above at a slight angle. Background: one perfectly flat solid pure green colour (#00FF00) with no shadows, no gradients and no floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients. No text, no letters, no logos, no user interface.
