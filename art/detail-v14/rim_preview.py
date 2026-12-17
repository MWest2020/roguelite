#!/usr/bin/env python3
"""v0.14: the before/after of the rim light (game/silhouette.gdshader) on the darkest floor (the
deep sea) and the helpdesk floor, for docs/images/v0.14/art-silhouette-rim.png. The rim is drawn
here as the shader draws it: every transparent pixel next to a solid one, theme.json silhouette.
    uv run --quiet --with numpy --with pillow python art/detail-v14/rim_preview.py
"""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2] / "themes" / "b_helpdesk")
from PIL import Image; import numpy as np, sys
RIM=np.array((200,214,255))
def rim(im, alpha):
    a=np.asarray(im.convert('RGBA')).astype(float); s=a[...,3]>=252
    p=np.pad(s,1); n=(p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:])&(a[...,3]<3)
    out=a.copy(); out[n,:3]=RIM; out[n,3]=alpha*255
    return Image.fromarray(out.astype(np.uint8))
names=['speler','speler-snel','de-klant','boss-ceo','npc-concierge','de-consultant','great-meeting']
rows=[]
for base,alpha in (('room/deep/base.png',0),('room/deep/base.png',0.5),('room/base.png',0),('room/base.png',0.3)):
    bg=Image.open(base).convert('RGBA').crop((100,110,100+330,110+90))
    x=4
    for n in names:
        im=Image.open(f'characters/{n}.png'); f=im.crop((0,0,im.width//4,im.height))
        if alpha: f=rim(f,alpha)
        bg.alpha_composite(f,(x,90-f.height-2)); x+=f.width+2
    rows.append(bg)
out=Image.new('RGBA',(330,90*len(rows)))
for i,r in enumerate(rows): out.alpha_composite(r,(0,90*i))
Path('../../docs/images/v0.14').mkdir(parents=True, exist_ok=True)
out.resize((330*4,90*len(rows)*4),Image.NEAREST).save('../../docs/images/v0.14/art-silhouette-rim.png')
