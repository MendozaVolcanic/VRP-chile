"""Paso 2: catalogo de reglas de fondo. fondo(M,al) -> suma del fondo bajo las alertadas."""
import sys,os
os.environ.setdefault("VRP_PROFILE","mirova_equivalent")
sys.path.insert(0,'C:/vrp-trabajo/worktrees/s247-probe-bowtie/')
import numpy as np
from scipy.ndimage import binary_dilation as dil,label
from pipeline.mirova_v750_codigo import _fillmissing2_lineal as FILL
S=np.ones((3,3),bool);X=np.array([[0,1,0],[1,1,1],[0,1,0]],bool)
def caja(k):return np.ones((2*k+1,)*2,bool)
def reglas(M,al):
    M=M.astype(float);n=al.sum();o={};D={0:al};
    for k in range(1,9):D[k]=dil(al,caja(k))
    for a in range(0,5):
        for b in range(a+1,9):
            r=D[b]&~D[a]
            o[f'media {a+1}-{b}']=n*np.nanmean(M[r])
            if b-a<=3:o[f'mediana {a+1}-{b}']=n*np.nanmedian(M[r]);o[f'min {a+1}-{b}']=n*np.nanmin(M[r])
    o['media cruz']=n*np.nanmean(M[dil(al,X)&~al])
    for h in(0,1,2,3,4):
        E=M.copy();E[D[h]]=np.nan;f,c=np.nonzero(al)
        a,b=slice(max(f.min()-12,0),f.max()+13),slice(max(c.min()-12,0),c.max()+13)
        o[f'interp halo {h}']=np.nansum(FILL(E[a,b])[al[a,b]])
        # vecino mas cercano, medias por filas y por columnas (fillmissing lineal 1-D), Laplace (regionfill)
        G=E[a,b];A=al[a,b];nan=np.isnan(G)
        for nom,Y,Z in(('fil',G,A),('col',G.T,A.T)):
            W=Y.copy()
            for j in range(len(W)):
                q=np.isnan(W[j])
                if q.any() and (~q).sum()>1:W[j,q]=np.interp(np.nonzero(q)[0],np.nonzero(~q)[0],W[j,~q])
            o[f'interp {nom} halo {h}']=W[Z].sum()
        L=np.where(nan,np.nanmean(G),G)
        for _ in range(400):
            P=np.pad(L,1,mode='edge');L=np.where(nan,(P[:-2,1:-1]+P[2:,1:-1]+P[1:-1,:-2]+P[1:-1,2:])/4,G)
        o[f'laplace halo {h}']=L[A].sum()
    # cada alertada con la media de sus vecinos no alertados en una ventana k
    for k in(1,2,3,4):
        t=0
        for f,c in np.argwhere(al):
            w=np.zeros(M.shape,bool);w[max(f-k,0):f+k+1,max(c-k,0):c+k+1]=1;w&=~al;t+=np.nanmean(M[w]) if w.any() else np.nan
        o[f'propio {2*k+1}']=t
    lab,m=label(al,S)
    for b in(1,2,3):
        t=0
        for i in range(1,m+1):
            c=lab==i;t+=c.sum()*np.nanmean(M[dil(c,caja(b))&~al])
        o[f'por cumulo 1-{b}']=t
    o['mediana escena']=n*np.nanmedian(M);o['media escena']=n*np.nanmean(M[~al])
    return o
