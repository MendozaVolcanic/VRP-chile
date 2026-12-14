import json,glob,os,collections,math,sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
exec(open(B+r'\verificador\v2_conteos.py',encoding='utf-8').read().split('# duplicados en el 11')[0])
def T(s): return datetime.strptime(s[:16],'%Y-%m-%d %H:%M')
def noche(r): return (r.get('solar_zenith_deg') or 0)>90 and r['datetime_utc'][:10]>='2025-02-15'
VENT='2026-09-15 00:00'
# universo de la ventana
U={}
for n,(g,R) in vols.items():
    for r in R:
        if r['sensor'] in V375 and noche(r) and (r.get('vrp_mw') or 0)>0 and r['datetime_utc'][:16]>=VENT:
            key=(n,r['sensor'][6:],r['datetime_utc'][:16].replace(' ','T').replace(':',''))
            U[key]=(g,r)
print('alertas ventana',len(U),collections.Counter(g for g,_ in U.values()))
# npz por clave
files={}
for sub in('censo','validacion'):
    for f in glob.glob(B+rf'\{sub}\crudo\*.npz'):
        b=os.path.basename(f)[:-4]; _,n,s,t=b.split('_'); files.setdefault((n,s,t),[]).append(f)
print('npz',sum(len(v) for v in files.values()),'claves',len(files),'dups',sum(1 for v in files.values() if len(v)>1))
miss=[k for k in U if k not in files]; print('sin npz',len(miss),miss[:5]); extra=[k for k in files if k not in U]; print('npz sin alerta',len(extra),extra[:5])
def B_(lam,T):
    return 1.191042e8/lam**5/(np.exp(14387.77/(lam*T))-1)
def ring(A,i,j):
    w=A[i-1:i+2,j-1:j+2].astype(float).copy(); w[1,1]=np.nan
    return w[~np.isnan(w)] if False else w.ravel()[[0,1,2,3,5,6,7,8]]
def medir(z):
    I4,I5,M=z['I04_bt'],z['I05_bt'],z['M13_bt']; f0,c0=int(z['f0']),int(z['c0'])
    i0,j0=int(z['f_obj'])-f0,int(z['c_obj'])-c0
    best=None
    for i in range(i0-2,i0+3):
        for j in range(j0-2,j0+3):
            if i<1 or j<1 or i>=I4.shape[0]-1 or j>=I4.shape[1]-1 or not np.isfinite(I4[i,j]): continue
            nb=ring(I4,i,j)
            if np.isfinite(nb).sum()<6: continue
            d=I4[i,j]-np.nanmedian(nb)
            if best is None or d>best[0]+0 : best=(d,i,j)
    if best is None: return None
    d4,i,j=best; nb=ring(I4,i,j)
    out=dict(dT4=float(d4),dT4min=float(I4[i,j]-np.nanmax(nb)),dT5=float(I5[i,j]-np.nanmedian(ring(I5,i,j))))
    mi=(f0+i)//2-f0//2; mj=(c0+j)//2-c0//2
    out['mi'],out['mj']=mi,mj
    if 1<=mi<M.shape[0]-1 and 1<=mj<M.shape[1]-1 and np.isfinite(M[mi,mj]):
        nm=ring(M,mi,mj); out['dM13']=float(M[mi,mj]-np.nanmax(nm))
        if d4>=5:
            dL4=B_(3.74,I4[i,j])-B_(3.74,np.nanmedian(nb)); dL13=B_(4.05,M[mi,mj])-B_(4.05,np.nanmedian(nm))
            out['r']=float(dL13/(0.9*dL4/4))
    return out
res={}
for k,fl in files.items():
    if k not in U: continue
    z=np.load(fl[0]); m=medir(z)
    res[k]=m
print('medidas',len(res),'None',sum(1 for v in res.values() if v is None))
import pickle; pickle.dump((U,res),open(B+r'\verificador\med.pkl','wb'))
