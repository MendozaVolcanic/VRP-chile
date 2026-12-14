import sys,glob,os,collections,pickle
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
rows=pickle.load(open(B+r'\verificador\rows.pkl','rb'))
fs={}
for sub in('censo','validacion'):
    for f in glob.glob(B+rf'\{sub}\crudo\*.npz'):
        b=os.path.basename(f)[:-4]; _,n,s,t=b.split('_'); fs[(n,s,t)]=f
par=collections.Counter()
def P(lam,T): return 1.191042e8/lam**5/(np.exp(14387.77/(lam*T))-1)
def ring(A,i,j):
    w=A[i-1:i+2,j-1:j+2].astype(float); return w.ravel()[[0,1,2,3,5,6,7,8]]
# controles de calor real: alertas >=3 px, dist<=1 km, con alerta vecina, dT4>=5
sel=[x for x in rows if x['npx']>=3 and x['dist']<=1 and x['m'] and x['m'].get('r') is not None and x['m']['dT4']>=5]
print('controles',len(sel))
out=collections.defaultdict(list); dM=collections.defaultdict(list)
for x in sel:
    z=np.load(fs[x['k']]); f0,c0=int(z['f0']),int(z['c0']); par[(f0%2,c0%2)]+=1
    M=z['M13_bt']; I4=z['I04_bt']; m=x['m']
    # reconstruir i,j (volver a seleccionar) a través de mi,mj guardados -> desde med
    mi,mj=m['mi'],m['mj']
    # buscar i,j consistentes: usa M recorte; probamos offsets en M
    for di in(-1,0,1):
        for dj in(-1,0,1):
            a,b=mi+di,mj+dj
            if 1<=a<M.shape[0]-1 and 1<=b<M.shape[1]-1 and np.isfinite(M[a,b]):
                dM[(di,dj)].append(M[a,b]-np.nanmax(ring(M,a,b)))
for k in sorted(dM): print('offset M',k,'n',len(dM[k]),'mediana dM13 vs max vecinos',round(float(np.median(dM[k])),2))
print('paridad f0,c0',par)
