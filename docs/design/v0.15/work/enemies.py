from lib import *
import random
en={e['id']:e for e in json.load(open(T+'enemies.json'))['enemies']}
P=(0.84,0.5)
def line(a,b,n=2): return [a,b]
def spiral():
    C=(0.6,0.5); return [(C[0]-0.52*(1-t)*math.cos(9*t), C[1]+0.46*(1-t)*math.sin(9*t)) for t in [i/80 for i in range(74)]]
def sine(amp0,amp1,cycles):
    return [(0.06+t*(P[0]-0.12), 0.5+ (amp0+(amp1-amp0)*t)*math.sin(t*cycles*2*math.pi)) for t in [i/60 for i in range(61)]]
def zig(n,a): 
    pts=[(0.06,0.5)]
    for i in range(1,n+1):
        pts.append((0.06+i*(P[0]-0.14)/n, 0.5+(a if i%2 else -a)*(1 if i<n else 0)))
    return pts
random.seed(15)
flop=[(0.2,0.7)]
for i in range(7): flop.append((min(.95,max(.05,flop[-1][0]+random.uniform(-.25,.3))),min(.9,max(.1,flop[-1][1]+random.uniform(-.4,.4)))))
# id, sprite, pattern name, kind, path(s), dashed?, extra, line
E_=[
('de_klant','de-klant','BEELINE','straight',[[(0.06,0.5),(0.74,0.5)]],'Walks dead straight at you, never dodges, never detours; stops only to rant.','Dash (crouch), complaint shot (draw), rant (hand up)','"I pay your salary."'),
('de_stagiair','de-stagiair','OVERSHOOT','loop',[[(0.06,0.75),(0.5,0.55),(0.95,0.32),(0.97,0.14),(0.8,0.1),(0.72,0.3),(0.8,0.46)]],'Sprints at you, cannot brake, skids past, loops back. Fast but always half a second late.','Eager dash (paw the floor)','"Sorry! Sorry! Coffee?"'),
('de_projectmanager','de-projectmanager','ON THE CLOCK','stopgo',[[(0.3,0.1),(0.22,0.3)],[(0.22,0.3),(0.2,0.5)],[(0.2,0.5),(0.22,0.7)],[(0.22,0.7),(0.3,0.9)]],'Keeps her distance and sidesteps exactly one second, stands exactly one second (looks at her watch). Hit her in the pause.','Rally (cheer), ticket shot (draw)','"We are 40 seconds behind."'),
('de_scrum_master','de-scrum-master','STAND-UP CIRCLE','spiral',[spiral()],'Circles you and tightens the circle every lap; other colleagues nearby join the ring.','Timebox stomp, sticky-note fan (wind)','"Let\'s take that offline. Here."'),
('de_printer','de-printer','CARRIAGE','manhattan',[[(0.06,0.85),(0.06,0.25),(0.4,0.25),(0.4,0.7),(0.62,0.7),(0.62,0.5)]],'Moves like a print head: only left-right or up-down, never diagonal, in jerky feeds.','Paper feed (draw), toner cloud (inflate)','*grinding noise*'),
('de_recruiter','de-recruiter','BEHIND YOUR BACK','flank',[[(0.1,0.2),(0.5,0.08),(0.9,0.12),(0.98,0.4),(0.93,0.5)]],'Moves only while you are not facing him; saunters and looks away when watched. Strikes from behind.','Call-in (beckon), pitch dash (paw)','"Quick call? Two minutes."'),
('de_influencer','de-influencer','FIND THE ANGLE','kite',[[(0.45,0.5),(0.3,0.45)],[(0.3,0.45),(0.26,0.2)],[(0.26,0.2),(0.4,0.12)],[(0.3,0.45),(0.3,0.78)]],'Backs away facing you, strafes for a flattering angle, then freezes to pose (vulnerable while live).','Aimed like (draw), goes live = rally (cheer)','"Don\'t hit record yet."'),
('de_consultant','de-consultant','THE LONG WAY ROUND','arc',[[(0.06,0.5),(0.2,0.12),(0.55,0.05),(0.9,0.12),(0.86,0.38)]],'Never the shortest path: a wide, unhurried billable detour. Pauses every few steps to write an hour.','Invoice shot (wind), billable stomp','"I\'ll scope that for you."'),
('de_melding','de-melding','PING','blink',[[(0.1,0.8),(0.3,0.25)],[(0.3,0.25),(0.55,0.75)],[(0.55,0.75),(0.7,0.3)],[(0.7,0.3),(0.8,0.46)]],'Does not walk: pops from spot to spot (short blinks), hovers a beat, pops again.','Ping dash (crouch)','*ding*'),
('de_developer','de-developer','SPRINT, THEN COMPILE','burst',[[(0.06,0.2),(0.4,0.34)],[(0.42,0.36),(0.7,0.75)],[(0.7,0.73),(0.8,0.56)]],'Head down, a straight sprint in whatever direction you were, then stands still compiling (2 s, free hits).','Merge shot (wind), rush dash (paw)','"Works on my machine."'),
('de_accountmanager','de-accountmanager','SLALOM','zigzag',[zig(7,0.3)],'Smooth zigzag approach; every turn is a chance to slip past your aim.','Closing dash (crouch), offer shot (draw)','"Let me circle back. And back."'),
('de_jurist','de-jurist','MIRROR','mirror',[[(0.2,0.25),(0.2,0.75)]],'Moves only when you move, in the opposite direction, always keeping a desk between you.','Objection (wind), injunction stomp, fine print ring (draw)','"Objection. To you."'),
('de_moderator','de-moderator','PERIMETER PATROL','patrol',[[(0.05,0.08),(0.95,0.08),(0.95,0.92),(0.05,0.92),(0.05,0.14)]],'Walks the walls of the room clockwise like a guard and shoots inward; never comes to you.','Warning shot (draw), ban dash (crouch), lock wall (inflate)','"This thread is closed."'),
('de_marketeer','de-marketeer','THE FUNNEL','sine',[sine(0.4,0.03,3)],'Big sweeping waves that narrow as she gets closer: wide at the top, tight at the bottom.','Megaphone (wind), campaign = rally (cheer)','"You are now in my funnel."'),
('de_postbode','de-postbode','DELIVERY ROUND','route',[[(0.05,0.5),(0.3,0.06),(0.75,0.06),(0.95,0.6),(0.6,0.94),(0.2,0.94),(0.05,0.5)]],'Runs door to door on his round and ignores you completely; you just happen to be on the route. Parcels fly as he passes. (Mark\'s favourite: unchanged in spirit.)','Parcel throw (draw), run (crouch), express (wind)','"Sign here. Or don\'t."'),
('de_programmeur','de-programmeur','DESK-CHAIR GLIDE','glide',[[(0.25,0.3),(0.7,0.06)],[(0.7,0.06),(0.97,0.22)]],'Sits and types. Hit him and the chair rolls away in a straight line, bouncing off walls.','Syntax burst (wind), refactor stomp, loop (spin)','"Not now. In the zone."'),
('de_loodgieter','de-loodgieter','THROUGH THE PIPES','wall',[[(0.05,0.94),(0.6,0.94)],[(0.8,0.06),(0.82,0.38)]],'Vanishes into one wall, comes out of another, lunges straight out. Watch the walls drip.','Wrench slam (rise), wrench throw (draw)','"Found your leak. It\'s you."'),
('de_zwam','de-zwam','ROOTED','static',[],'Does not move. Its patch grows a ring every few seconds; stand in it and you slow.','Spore call (beckon), spore ring (inflate)','*breathes*'),
('de_engagementboer','de-engagementboer','PLOUGHING ROWS','rows',[[(0.06,0.12),(0.94,0.12),(0.94,0.37),(0.06,0.37),(0.06,0.63),(0.94,0.63),(0.94,0.88),(0.06,0.88)]],'Ploughs the room in rows, back and forth, sowing bait behind him. Ignores you unless you stand in his furrow.','Bait shot (wind), sowing = summon (beckon)','"Comment YES to survive."'),
('de_ambassadeur','de-ambassadeur','MARCH IN STEP','march',[[(0.06,0.25),(0.5,0.25),(0.5,0.42)],[(0.06,0.5),(0.42,0.5),(0.42,0.66)],[(0.06,0.75),(0.34,0.75),(0.34,0.9)]],'Marches abreast with the others in a line and turns ninety degrees together, on the beat.','March dash (crouch), chant stomp (rise)','"We LOVE this brand!"'),
('de_ringlamp','de-ringlamp','TRIPOD HOP','hop',[[(0.1,0.7),(0.3,0.7)],[(0.3,0.7),(0.5,0.7)],[(0.5,0.7),(0.5,0.4)]],'Three little hops, a pause, three hops; only moves to keep you lit (line of sight).','Light ring (spin), flash (wind)','*click*'),
('de_dagon','de-dagon','WADE AND SWAY','sway',[sine(0.12,0.12,2)],'Wades in slowly from the wet edge with a heavy sway. Unbothered. Throws fish.','Fish throw (wind), school (draw), tide stomp','"Ph\'nglui. Fish?"'),
('fish',None,'NEW: FLOP','flop',[[(0.1,0.8),(0.22,0.3),(0.35,0.7),(0.3,0.15),(0.55,0.5),(0.45,0.88),(0.7,0.75),(0.62,0.2),(0.9,0.15)]],'A thrown fish that misses does not vanish: it flops about at random for 5 s, paying you no attention. It hurts only if you step on it.','None. It is a fish.','*flop*'),
]
CW,CH=392,300; COLS=4; rows=math.ceil((len(E_)+1)/COLS)
im,d=canvas(COLS*CW+40,96+rows*CH+20,'3  ENEMY BEHAVIOUR CATALOGUE','In-game sprites (v0.14, 2x) + movement diagrams. Orange dot = you, teal = the colleague\'s path. Diagrams are design intent, not yet in the game: today all 22 types use chase, flank or ranged.')
def arrow(d,a,b,col,w=3):
    ang=math.atan2(b[1]-a[1],b[0]-a[0])
    for s in (2.6,-2.6): d.line([b,(b[0]+11*math.cos(ang+s),b[1]+11*math.sin(ang+s))],fill=col,width=w)
for i,(eid,spr,pat,kind,paths,desc,atk,bark) in enumerate(E_):
    x=20+(i%COLS)*CW; y=96+(i//COLS)*CH
    d.rounded_rectangle([x,y,x+CW-10,y+CH-10],6,fill=PANEL)
    name={'de_klant':'The Client','de_stagiair':'The Intern','de_projectmanager':'The Project Manager','de_scrum_master':'The Scrum Master','de_printer':'The Printer','de_recruiter':'The Recruiter','de_influencer':'The Influencer','de_consultant':'The Consultant','de_melding':'The Notification','de_developer':'The Developer','de_accountmanager':'The Account Manager','de_jurist':'The Lawyer','de_moderator':'The Moderator','de_marketeer':'The Marketeer','de_postbode':'The Mail Carrier','de_programmeur':'The Programmer','de_loodgieter':'The Plumber','de_zwam':'The Fungus','de_engagementboer':'The Engagement Farmer','de_ambassadeur':'The Brand Ambassador','de_ringlamp':'The Ring Light','de_dagon':'Dagon','fish':'Flopping Fish'}[eid]
    d.text((x+10,y+6),name,font=F(16,True),fill=INK)
    w=d.textlength(pat,font=PX(13)); d.text((x+CW-22-w,y+9),pat,font=PX(13),fill=TEAL)
    if spr:
        s=frame0(spr,en[eid].get('frames',4),2); im.paste(s,(x+12+(84-s.width)//2,y+34+(128-s.height)),s)
    else:
        s=Image.open(T+'projectiles/e-fish.png').convert('RGBA'); s=s.resize((s.width*5,s.height*5),Image.NEAREST); im.paste(s,(x+54-s.width//2,y+90-s.height//2),s)
    bx,by,bw,bh=x+108,y+34,CW-130,128
    d.rectangle([bx,by,bx+bw,by+bh],fill=(20,24,34),outline=(70,80,104))
    M=lambda p:(bx+8+p[0]*(bw-16),by+8+p[1]*(bh-16))
    if kind=='static':
        c=M((0.3,0.5))
        for r in (14,28,42): d.ellipse([c[0]-r,c[1]-r,c[0]+r,c[1]+r],outline=TEAL,width=2)
        d.ellipse([c[0]-4,c[1]-4,c[0]+4,c[1]+4],fill=TEAL)
    if kind=='mirror':
        a,b=M((P[0],0.75)),M((P[0],0.25)); d.line([a,b],fill=ORANGE,width=3); arrow(d,a,b,ORANGE)
        d.rectangle([M((0.45,0.35))[0],M((0.45,0.35))[1],M((0.58,0.65))[0],M((0.58,0.65))[1]],outline=DIM,width=2)
    if kind=='flank':
        a=M(P); d.line([a,(a[0]-26,a[1])],fill=ORANGE,width=3); arrow(d,a,(a[0]-26,a[1]),ORANGE)
    for path in paths:
        pts=[M(p) for p in path]
        if kind in('blink','hop'):
            for j in range(0,10,2):
                a,b=pts[0],pts[-1]; d.line([(a[0]+(b[0]-a[0])*j/10,a[1]+(b[1]-a[1])*j/10),(a[0]+(b[0]-a[0])*(j+1)/10,a[1]+(b[1]-a[1])*(j+1)/10)],fill=TEAL,width=2)
            d.ellipse([pts[-1][0]-4,pts[-1][1]-4,pts[-1][0]+4,pts[-1][1]+4],fill=TEAL)
        else:
            d.line(pts,fill=TEAL,width=3,joint='curve'); arrow(d,pts[-2],pts[-1],TEAL)
            if kind in('stopgo','burst','kite'): d.ellipse([pts[-1][0]-5,pts[-1][1]-5,pts[-1][0]+5,pts[-1][1]+5],outline=INK,width=2)
        d.ellipse([pts[0][0]-3,pts[0][1]-3,pts[0][0]+3,pts[0][1]+3],fill=TEAL)
    if kind not in('flop','patrol','route','rows','static') or True:
        c=M(P if kind not in('patrol','route','rows','spiral','flop') else ((0.5,0.5) if kind!='spiral' else (0.6,0.5)) if kind!='flop' else (0.85,0.6)); d.ellipse([c[0]-6,c[1]-6,c[0]+6,c[1]+6],fill=ORANGE)
    yy=text(d,(x+10,y+168),desc,F(12),INK,CW-34,15)
    yy=text(d,(x+10,yy+3),'Attack + tell: '+atk,F(11),DIM,CW-34,14)
    d.text((x+10,y+CH-30),bark,font=F(12,True),fill=ORANGE)
# legend cell
i=len(E_); x=20+(i%COLS)*CW; y=96+(i//COLS)*CH
d.rounded_rectangle([x,y,x+CW-10,y+CH-10],6,outline=(70,80,104))
text(d,(x+12,y+10),'HOW TO READ',PX(14),ORANGE)
text(d,(x+12,y+38),'Sprites: the real v0.14 walk frame, 2x.\nDiagram: one room, seen from above.\nOrange dot: the player. Teal line: where this colleague walks. White ring: it stands still there (your opening). Dashes: a blink or hop.\n\nRule: no two types share a diagram. Overlap is allowed in attacks (dash, shot, stomp exist already) but never in how they cross the room.\n\nBosses keep their v0.14 move sets; their movement gets one signature each (design.md, topic 3).',F(12),INK,CW-36,16)
save(im,'3-enemies.png')
