# cut figures out of a generated sheet (flat slate background) and reduce them to game scale
from lib import *
import numpy as np
from scipy import ndimage
def figures(path,n,thr=38,cuts=None):
    im=Image.open(path).convert('RGB'); a=np.asarray(im).astype(int)
    bg=np.median(np.concatenate([a[:20].reshape(-1,3),a[-20:].reshape(-1,3)]),axis=0)
    m=np.abs(a-bg).sum(axis=2)>thr
    m=ndimage.binary_opening(m,iterations=1); m=ndimage.binary_closing(m,iterations=3); m=ndimage.binary_fill_holes(m)
    cols=m.sum(axis=0)>0
    # split into n groups by the n-1 widest gaps
    xs=np.where(cols)[0]; gaps=[(xs[i+1]-xs[i],xs[i],xs[i+1]) for i in range(len(xs)-1) if xs[i+1]-xs[i]>1]
    gaps=sorted(sorted(gaps,reverse=True)[:n-1],key=lambda g:g[1])
    if cuts: gaps=[(0,c-1,c) for c in cuts]
    bounds=[xs[0]]+[v for g in gaps for v in (g[1],g[2])]+[xs[-1]]
    out=[]
    for i in range(0,len(bounds),2):
        x0,x1=bounds[i],bounds[i+1]+1; rows=np.where(m[:,x0:x1].sum(axis=1)>0)[0]; y0,y1=rows[0],rows[-1]+1
        rgba=np.dstack([a[y0:y1,x0:x1],m[y0:y1,x0:x1]*255]).astype('uint8'); out.append(Image.fromarray(rgba,'RGBA'))
    return out
def reduce(fig,scale,colors=15):
    w,h=max(1,round(fig.width*scale)),max(1,round(fig.height*scale))
    s=fig.resize((w,h),Image.BOX); a=np.asarray(s).copy(); al=a[...,3]>110
    q=Image.fromarray(a[...,:3],'RGB').quantize(colors,method=Image.MEDIANCUT,dither=Image.NONE).convert('RGB')
    o=np.dstack([np.asarray(q),al*255]).astype('uint8')
    # 1px ink outline
    out=np.zeros((h+2,w+2,4),'uint8'); out[1:-1,1:-1]=o; body=out[...,3]>0
    edge=ndimage.binary_dilation(body)&~body; out[edge]=(22,18,30,255)
    return Image.fromarray(out,'RGBA')
