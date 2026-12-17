from cut import *
W=1600
CON=(255,200,90); GAME=(120,220,130)
def raw(n): return Image.open(D+'raw/%s.jpg'%n).convert('RGB')
def up(spr,s=3): return spr.resize((spr.width*s,spr.height*s),Image.NEAREST)
# ---------- 1 super senior
rows=[('tf-mike','MIKE  ·  "ESCALATED"','The headset is the motif, not the hair. Tier 1: headset glows, the cord comes loose as a lightning tail, three tickets orbit. Tier 5: six cable-wings with plug tips, a full ticket halo. This also replaces the current headphones look he dislikes.'),
('tf-jon','JONATHAN  ·  "OVERCLOCKED"','Caffeine, not hair. Tier 1: afterimages trail him, the coffee steams. Tier 5: three afterimages, two laptops as wings, the cup burns white. His swing becomes a dash-through.'),
('tf-hank','HANK  ·  "GREYBEARD"','The beard grows, the head hair stays. Tier 1: a long silver beard, green glasses glint, keyboard as a staff. Tier 5 "Root": the beard in the wind, keycaps in orbit, cardigan as a cape. (Production pass: keep him clearly Hank; less generic wizard.)'),
('tf-vera','VERA (new)  ·  "FULL DUPLEX"','Cables, not hair. Tier 1: goggles down and glowing, four patch cables rise from her belt. Tier 5: eight cables fan out like a peacock tail, link lights at her feet.')]
RH=350
im,d=canvas(W,96+len(rows)*RH+250,'1  SUPER SENIOR: ONE TRANSFORMATION PER CHARACTER','Left: concept art by the image model (agy) from our own model sheets. Right: the same figures cut out and reduced by code to the game\'s sprite size, shown 3x. Not production sprites.')
for i,(k,name,txt) in enumerate(rows):
    y=96+i*RH; d.rounded_rectangle([20,y,W-20,y+RH-12],6,fill=PANEL)
    r=fit(raw(k),560,315); im.paste(r,(30,y+12))
    tag(d,(36,y+18),'CONCEPT ONLY',CON)
    for j,l in enumerate(['normal','tier 1','tier 5 (max)']): d.text((30+70+j*190,y+RH-36),l,font=F(13),fill=DIM)
    d.text((610,y+12),name,font=PX(18),fill=ORANGE); text(d,(610,y+44),txt,F(14),INK,440,19)
    x=1070; tag(d,(x,y+18),'IN-GAME-SCALE MOCK, 3x',GAME)
    for j in range(3):
        s=up(Image.open(D+'work/spr-%s-%d.png'%(k,j))); im.paste(s,(x+j*170+(160-s.width)//2,y+RH-30-s.height),s)
y=96+len(rows)*RH
d.rounded_rectangle([20,y,790,y+230],6,fill=PANEL); d.rounded_rectangle([810,y,W-20,y+230],6,fill=PANEL)
d.text((34,y+10),'OPTION A (recommended): A LEGENDARY ITEM',font=PX(15),fill=GREEN)
text(d,(34,y+40),'No bar by default. A legendary pedestal item, the "Twenty-Year Service Pin", gives that run the bar (about 1 run in 5 sees it: treasure rooms from floor 2, boss drops). The five tiers still climb per use. The Promotion Letter stays as its booster. The form you get is your character\'s own (above).\nWhy: it makes runs differ (manageable chaos), keeps the tier fantasy, and is mostly data: the meter already exists.',F(14),INK,730,19)
d.text((824,y+10),'OPTION B: A ONE-SHOT CONSUMABLE',font=PX(15),fill=CON)
text(d,(824,y+40),'No bar at all. A rare drop, the "Seniority Voucher" (bosses, the caretaker\'s quest), is one transformation: use it when you like. Each voucher used in a run is the next tier.\nWhy not: tiers 3 to 5 would almost never be seen, and the art for them is wasted; but it is the simplest to read and the rarest-feeling.',F(14),INK,730,19)
save(im,'1-super-senior.png')
# ---------- 2 characters
im,d=canvas(W,2300,'2  THE FOUR: HANK, MIKE, JONATHAN AND VERA','Portraits and Vera\'s model sheet: concept art (agy, from our model sheets). Room: a real v0.14 frame at 480x270 with sprites pasted in, shown 3x.')
p=raw('portraits').crop((30,172,1314,628)); p=p.resize((1552,int(456*1552/1284)),Image.LANCZOS); im.paste(p,(24,96)); tag(d,(30,102),'CONCEPT ONLY',CON)
y=96+p.height+8
cards=[('MIKE','First Line','Earnest, over-friendly, believes the script. Says sorry to furniture.','Kit: HEADSET CORD, the classic arc swing (the one swing that stays as it is) + the onboarding card. Balanced stats.'),
('JONATHAN','The Hotdesker','Restless, sarcastic, has not had a desk since 2022 and makes it everyone\'s problem.','Kit: DESK HOP, no swing: a short dash through colleagues that hurts what he passes. + a random active item. Fast, fragile.'),
('HANK','The Sysadmin','Deadpan, unimpressed since 2009. Answers in one word. The word is "no".','Kit: FIVE-KILO KEYBOARD as an overhead SLAM: a slow circle around him, shockwave every third. Big health, short range.'),
('VERA  (new)','The Network Engineer','Dry, practical, unflappable. Has labelled every cable in the building; trusts nothing wireless.','Kit: PATCH CABLE, a long thin whip that pulls one colleague in, and a hit jumps to the next colleague nearby (chain). No swing arc. Medium speed, -1 health, +reach.')]
for i,(n,role,pers,kit) in enumerate(cards):
    x=24+i*392; d.rounded_rectangle([x,y,x+380,y+250],6,fill=PANEL)
    d.text((x+12,y+8),n,font=PX(20),fill=ORANGE); d.text((x+12,y+38),role,font=F(14,True),fill=TEAL)
    yy=text(d,(x+12,y+62),pers,F(14),INK,356,19); text(d,(x+12,yy+8),kit,F(13),DIM,356,18)
y+=262
v=fit(raw('vera-sheet'),620,349); im.paste(v,(24,y)); tag(d,(30,y+6),'CONCEPT ONLY: VERA MODEL SHEET',CON)
text(d,(664,y+4),'VERA: LOOK',PX(16),ORANGE)
text(d,(664,y+34),'Plum bob with an undercut, safety glasses pushed up, pencil behind the ear, mustard cardigan with rolled sleeves, tool belt with a coil of blue cable, crimping tool, the player\'s orange lanyard. No headset: she is the one who does not take calls.\n\nReads at sprite size by: the plum hair + mustard cardigan (no other character or colleague uses either colour), and the blue coil at the hip.\n\nName alternatives if Vera does not land: Dana, Ines, Robin.\n\nOpen point: which of the three is "the Helpdesk" = Jonathan? We assumed the Hotdesker (the First Line with the headset is Mike).',F(14),INK,900,19)
y+=362
m=Image.open(D+'work/mock-chars-3x.png').convert('RGB'); im.paste(m,(80,y)); tag(d,(86,y+6),'IN-GAME-SCALE MOCK (480x270 shown 3x)',GAME)
text(d,(80,y+816),'Upper row: Mike, Jonathan, Hank (their real v0.14 sprites) and Vera (code reduction of the concept). Lower row: each one\'s own tier-1 transformation. The banner and the hat player belong to the old screenshot used as the room.',F(13),DIM,1440,17)
im=im.crop((0,0,W,y+860)); save(im,'2-characters.png')
# ---------- 4 bosses
im,d=canvas(W,2330,'4  BOSSES: CANTEEN LADY, SMELLY CAT, OVERLY ATTACHED TRAINEE','Concept art (agy, from our own model sheets of the canteen host, Smelly Cat and the trainee). Last panel: in-game-scale mock.')
def row(y,img,title,txt,h=380,crop=None):
    d.rounded_rectangle([20,y,W-20,y+h],6,fill=PANEL)
    r=raw(img) if isinstance(img,str) else img
    if crop: r=r.crop(crop)
    r=fit(r,660,h-24); im.paste(r,(30,y+12)); tag(d,(36,y+18),'CONCEPT ONLY',CON)
    d.text((710,y+12),title,font=PX(18),fill=ORANGE); text(d,(710,y+46),txt,F(14),INK,850,19)
row(96,'canteen-demon','THE CANTEEN LADY  ·  "LAST ORDERS"','Trigger: hit her three times. She warns twice ("Don\'t, love." / "Last warning, love."); the third hit locks the canteen doors.\nLook: hairnet torn by horns, bat wings, a tail, ember eyes; the mint dress and apron stay on. A ladle forged into a trident, a tray of flaming croquettes. Pantomime devil, PG-13, nothing sexualised.\nTough: 1100 hit points (the Greats have 850 to 1000), three phases:\n1. Service: croquette meteors (shadows first), a tray thrown as a boomerang.\n2. Rush hour: soup tide, walls of tomato soup with one gap; ladle slam.\n3. Closing time: the shutters come down and the room shrinks; she flies and dives.\nReward: every price in the canteen and the vending machines is zero for the rest of the run. She is back in her hairnet: "On the house, love. All of it."\nRisk for the player: lose, and the run is over as usual; you gambled your shop.')
cat=Image.new('RGB',(1344,756),(38,50,66)); a=raw('cat-alts'); b=raw('cat-pastel-v2')
cat.paste(a.crop((0,0,900,756)),(0,0)); cat.paste(b.crop((700,0,1144,756)),(900,0))
row(488,cat,'SMELLY CAT  ·  TWO ALTERNATE VERSIONS (drawn from the seed)','Left: the original. He stays the default.\nMiddle: "OXIDE CAT", the rewrite-everything programmer. A rust-flaked onesie, round glasses, one finger up. Moves: the Borrow (takes your current weapon for 4 s, you get it back: shots only meanwhile), Lifetimes (rings that vanish at a marked distance: stand beyond it), the Rewrite (at 50 % he starts over with full armour but no new moves, and says so). Bark: "It would be safe if you had written it properly."\nRight: "FRESHLY WASHED", the cat-boy version. The same tired senior developer, now in a pastel hoodie with ears, striped socks, a bell, a pastel keyboard. He smells of lavender and it has made him fast: pounces (three short dashes), a yarn-ball shot that bounces, a nap that heals unless you interrupt. Bark: "I showered. Fear me."\nBoth are the same adult man; fully dressed; the joke is the contrast, not the body.')
row(880,'trainee','THE OVERLY ATTACHED TRAINEE  (was: The Ambitious Trainee)','Same sprite family and red blazer; new face: eyes that never blink, a smile that never moves. She does not want your job any more. She wants you to be her mentor. For ever.\nMovement: she follows at exactly three steps, even through your dodge; stand still and she stands still, smiling.\nMoves: Matching Lanyards (she clips a lanyard on you: a leash, you cannot go further than its length until you cut it with a melee hit), Checked Your Calendar (she is already standing where you were heading), Heart Notes (a slow spiral of heart-shaped sticky notes), Two Coffees (throws yours: a puddle that slows), the Hug (a wide lunge, the one that really hurts).\nBarks: "I made us matching lanyards!"  "I saw you were online at 03:12."  "I put a recurring 1-on-1 in your calendar. Until 2061."\nOur own cartoon face, no real person and no existing picture referenced.')
m=Image.open(D+'work/mock-boss-3x.png').convert('RGB'); im.paste(m,(80,1272)); tag(d,(86,1278),'IN-GAME-SCALE MOCK (480x270 shown 3x)',GAME)
text(d,(80,1272+816),'Code reductions of the concepts beside the real player sprite (centre bottom): Oxide Cat, Freshly Washed, the Trainee\'s hug, the Canteen Lady angered and in full demon form (1.3x: the biggest thing in the room after the Greats).',F(13),DIM,1440,17)
im=im.crop((0,0,W,1272+870)); save(im,'4-bosses.png')
# ---------- 5 melee
wp=raw('weapons'); boxes=[(137,36,461,360),(510,36,833,360),(883,36,1206,360),(137,396,461,720),(510,396,833,720),(883,396,1206,720)]
items=[('CABLE MANAGEMENT','Legendary club','A desk leg wrapped in cable, zip ties and staples.','Wide heavy arc, slow. Every hit TANGLES (slow + a tick of damage for 3 s). Tangled colleagues pull each other.','"Nobody labelled anything. Now it is your problem."'),
('THE GOLDEN RULE','Legendary long blade','A one-metre steel ruler with a brass guard.','Long reach, fast, thin arc. Hits at the very tip do double ("measure twice"). Every fifth swing a straight edge flies the length of the room.','"Do unto others. First."'),
('THE FLICKER','Legendary light blade','A ceiling tube light, the power cord as its grip.','Fast, low damage, bats every shot back. It flickers: one swing in five it is dark and does nothing, the next one is double.','"Facilities said it would be fixed by Q3."'),
('CHAIN OF COMMAND','Legendary flail','An employee-of-the-month cup on a chain of lanyard clips.','Hold to spin: a full circle that grows with every turn, release to throw the cup and pull it back.','"It rolls downhill."'),
('THE RUBBER STAMP','Legendary hammer','A giant approval stamp with a red pad.','Very slow overhead slam. A circle of knockback, and stamped colleagues are stunned 1.5 s. Stamped shots are deleted.','"Approved. Denied. Same motion."'),
('THE MOP OF AGES','Legendary polearm (the Caretaker\'s reward)','The janitor\'s mop, older than the company.','The longest reach, a sweeping half circle; leaves a wet floor: colleagues slide and miss, you do not.','"Outlasted three CEOs. Will outlast you."')]
im,d=canvas(W,96+2*500+110,'5  SIX LEGENDARY MELEE WEAPONS','Our own designs and names, made of office objects. Large: concept art (agy). Small squares: the same art reduced by code to a 16-pixel pedestal icon, at 1x and 4x.')
for i,(n,kind,look,mech,fl) in enumerate(items):
    x=20+(i%3)*524; y=96+(i//3)*500; d.rounded_rectangle([x,y,x+512,y+488],6,fill=PANEL)
    c=wp.crop(boxes[i]); im.paste(c.resize((250,250),Image.LANCZOS),(x+12,y+12)); tag(d,(x+16,y+16),'CONCEPT ONLY',CON)
    ic=c.resize((16,16),Image.BOX).quantize(12,dither=Image.NONE).convert('RGB'); im.paste(ic,(x+290,y+60)); im.paste(ic.resize((64,64),Image.NEAREST),(x+330,y+36)); tag(d,(x+280,y+110),'IN-GAME-SCALE MOCK',GAME)
    d.text((x+12,y+272),n,font=PX(19),fill=ORANGE); d.text((x+12,y+300),kind,font=F(13,True),fill=TEAL)
    yy=text(d,(x+12,y+324),look,F(13),DIM,488,17); yy=text(d,(x+12,yy+4),mech,F(14),INK,488,19); d.text((x+12,y+456),fl,font=F(13,True),fill=ORANGE)
text(d,(24,96+1000+10),'Where they come from: one legendary melee per run at most, drawn from the seed: treasure rooms from floor 3, boss drops, and the Mop only from the Caretaker\'s quest. Each replaces the starting kit\'s melee slot. None uses a franchise name or a copied look; The Flicker is an ordinary office tube light with end caps and a power cord, deliberately not a hilt with a beam.',F(14),INK,1540,20)
save(im,'5-melee.png')
