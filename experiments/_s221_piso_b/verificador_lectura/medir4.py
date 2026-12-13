import numpy as np, json
from PIL import Image
im=np.array(Image.open('fig10_a.png').convert('RGB')).astype(int)
R,G,B=im[...,0],im[...,1],im[...,2]
blue=(B>140)&(R<110)&(G>80)&(G<160)
red=(R>170)&(G<90)&(B<90)
serie=json.load(open('serie.json'))
x0=148.5; pitch=(847.0-148.5)/60
def altura(mask,xc,top,base):
    best=0
    for x in range(int(round(xc))-4,int(round(xc))+5):
        y=base-2; n=0
        # tolerar hasta 2px de hueco (linea de rejilla gris / tick)
        gap=0
        while y>top:
            if mask[y,x]: n=base-y; gap=0
            else:
                gap+=1
                if gap>3: break
            y-=1
        best=max(best,n)
    return round(best/1.4,1), best
# residuo: centros de barras detectadas (todas) vs grilla
def centros(mask,top,base):
    col=mask[base-8:base-1,:].any(axis=0)
    out=[];s=None
    for i,v in enumerate(col):
        if v and s is None: s=i
        if not v and s is not None:
            if i-s>=3: out.append((s+i-1)/2)
            s=None
    return out
for nom,mask,top,base in (('A',blue,184,533),('B',red,786,1135)):
    cs=[c for c in centros(mask,top,base) if c<2150]
    res=[(c-x0)/pitch for c in cs]
    print(nom,'residuo medio a la grilla (px):',np.round([ (r-round(r))*pitch for r in res],1)[:40])
rows=[]
for i,(f,s,pr,nom) in enumerate(serie):
    xc=x0+i*pitch
    hA,pA=altura(blue,xc,184,533); hB,pB=altura(red,xc,786,1135)
    rows.append((i,f,s,pr,round(xc,1),hA,hB))
json.dump(rows,open('tabla.json','w'))
for r in rows:
    if '20130101'<=r[1]<='20130731': print(r)
print('--- toda la serie con barras >0')
for r in rows: print(r) if False else None
