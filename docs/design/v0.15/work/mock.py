from cut import *
bg=Image.open(R+'docs/images/v0.14/art-room-helpdesk-hat.png').convert('RGBA').resize((480,270),Image.NEAREST)
def real(name): 
    im=Image.open(T+'characters/'+name+'.png').convert('RGBA'); w=im.width//4; return im.crop((0,0,w,im.height))
def put(room,spr,cx,feet): room.alpha_composite(spr,(int(cx-spr.width/2),int(feet-spr.height)))
H=56
forms={}
for k in ['tf-mike','tf-jon','tf-hank','tf-vera']:
    f=figures(D+'raw/%s.jpg'%k,3); sc=H/f[0].height; forms[k]=[reduce(x,sc) for x in f]
    for i,x in enumerate(forms[k]): x.save(D+'work/spr-%s-%d.png'%(k,i))
room=bg.copy()
base=[real('speler'),real('speler-snel'),real('speler-zwaar'),forms['tf-vera'][0]]
xs=[168,210,300,345]
for b,x in zip(base,xs): put(room,b,x,196)
for i,k in enumerate(['tf-mike','tf-jon','tf-hank','tf-vera']):
    put(room,forms[k][1],150+i*58,262)
room.save(D+'work/mock-chars-1x.png')
room.resize((1440,810),Image.NEAREST).save(D+'work/mock-chars-3x.png')
# bosses
room=bg.copy()
c=figures(D+'raw/canteen-demon.jpg',3,cuts=[400,770]); sc=58/c[0].height
put(room,reduce(c[2],sc*1.3),385,264); put(room,reduce(c[1],sc),300,200)
t=figures(D+'raw/trainee.jpg',3); put(room,reduce(t[2],70/t[0].height),200,262)
k=figures(D+'raw/cat-alts.jpg',3); put(room,reduce(k[1],72/k[0].height),90,262); k2=figures(D+'raw/cat-pastel-v2.jpg',2); put(room,reduce(k2[1],72/k2[0].height),142,262)
put(room,real('speler'),262,262)
room.save(D+'work/mock-boss-1x.png'); room.resize((1440,810),Image.NEAREST).save(D+'work/mock-boss-3x.png')
