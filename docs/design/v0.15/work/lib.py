from PIL import Image, ImageDraw, ImageFont
import json, math
R='/home/agent/roguelite/'
T=R+'themes/b_helpdesk/'
D='/home/agent/.local/state/experiments/roguelite-design-v015/'
BG=(24,28,40); PANEL=(38,45,62); INK=(232,236,244); DIM=(150,160,180); ORANGE=(255,140,40); TEAL=(64,224,208); RED=(240,90,90); GREEN=(120,220,130)
def F(s,b=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),s)
def PX(s): return ImageFont.truetype(T+'fonts/Silkscreen-Regular.ttf',s)
def wrap(d,text,font,w):
    out=[]
    for para in text.split('\n'):
        line=''
        for word in para.split():
            t=(line+' '+word).strip()
            if d.textlength(t,font=font)<=w: line=t
            else: out.append(line); line=word
        out.append(line)
    return out
def text(d,xy,s,font,fill=INK,w=None,lh=None):
    x,y=xy; lh=lh or int(font.size*1.3)
    for l in (wrap(d,s,font,w) if w else s.split('\n')):
        d.text((x,y),l,font=font,fill=fill); y+=lh
    return y
def tag(d,xy,s,col):
    f=F(13,True); w=d.textlength(s,font=f)+12
    d.rounded_rectangle([xy[0],xy[1],xy[0]+w,xy[1]+20],4,fill=col); d.text((xy[0]+6,xy[1]+2),s,font=f,fill=(16,18,24)); return xy[0]+w+6
def canvas(w,h,title,sub):
    im=Image.new('RGB',(w,h),BG); d=ImageDraw.Draw(im)
    d.text((24,16),title,font=PX(30),fill=ORANGE); d.text((24,56),sub,font=F(15),fill=DIM)
    return im,d
def fit(im,w,h):
    s=min(w/im.width,h/im.height); return im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))),Image.LANCZOS)
def frame0(name,frames=4,scale=3):
    im=Image.open(T+'characters/'+name+'.png').convert('RGBA'); w=im.width//frames
    f=im.crop((0,0,w,im.height)); return f.resize((w*scale,im.height*scale),Image.NEAREST)
def save(im,name,colors=255):
    im.quantize(colors,method=Image.MEDIANCUT,dither=Image.NONE).save(D+'sheets/'+name,optimize=True)
    import os; print(name, im.size, os.path.getsize(D+'sheets/'+name)//1024,'KB')
