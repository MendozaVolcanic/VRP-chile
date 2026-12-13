import numpy as np
from PIL import Image
im=np.array(Image.open('fig10_a.png').convert('RGB')).astype(int)
R,G,B=im[...,0],im[...,1],im[...,2]
blue=(B>140)&(R<110)&(G>80)&(G<160); red=(R>170)&(G<90)&(B<90)
pitch=(847.0-148.5)/60
def alt(mask,xc,top,base):
    best=0
    for x in range(int(round(xc))-4,int(round(xc))+5):
        y=base-2;n=0;gap=0
        while y>top:
            if mask[y,x]: n=base-y;gap=0
            else:
                gap+=1
                if gap>3:break
            y-=1
        best=max(best,n)
    return round(best/1.4,1)
for nom,m,t,b in (('A SWIR1',blue,184,533),('B SWIR2',red,786,1135)):
    for lo,hi in ((1214,1530),(1920,2203)):
        v=[(alt(m,x,t,b),x) for x in np.arange(lo,hi,pitch)]
        mx=max(v); print(nom,'tramo',lo,hi,'max',mx)
# linea naranja
o=(R>200)&(G>100)&(G<160)&(B<60)
cols=np.where(o[300:500,:].sum(axis=0)>150)[0]; print('linea naranja x',cols.min(),cols.max())
