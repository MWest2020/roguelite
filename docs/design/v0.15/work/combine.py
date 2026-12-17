from lib import *
import os
ns=['1-super-senior.png','2-characters.png','3-enemies.png','4-bosses.png','5-melee.png']
ims=[Image.open(D+'sheets/'+n).convert('RGB') for n in ns]
W=1600; ims=[i if i.width==W else i.resize((W,int(i.height*W/i.width)),Image.LANCZOS) for i in ims]
head=Image.new('RGB',(W,90),BG); d=ImageDraw.Draw(head)
d.text((24,14),'ROGUELITE v0.15  ·  DESIGN PREVIEW (nothing built yet)',font=PX(26),fill=INK)
d.text((24,54),'17 Dec 2026. Yellow tag = concept art only. Green tag = mock at the game\'s 480x270 scale (code reductions, not production sprites). Details and questions: design.md.',font=F(14),fill=DIM)
out=Image.new('RGB',(W,90+sum(i.height for i in ims)),BG); out.paste(head,(0,0)); y=90
for i in ims: out.paste(i,(0,y)); y+=i.height
out.quantize(255,method=Image.MEDIANCUT,dither=Image.NONE).save(D+'overview.png',optimize=True)
print(out.size, os.path.getsize(D+'overview.png')//1024,'KB')
