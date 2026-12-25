"""El port de main contra las salidas de MATLAB R2026b guardadas (O2 VIIRS 750 y O2-375): VRP, L_bk y alertas."""
import sys; from pathlib import Path
import numpy as np
from scipy.io import loadmat
from multiprocessing import Pool
A=Path(__file__).parent; sys.path.insert(0,str(A/'port'))
from pipeline import mirova_v750_codigo as M
R=Path('RAIZ_DEL_REPO/experiments')
def a750(i):
    e=E[i]; m=M.detectar_mirova(*e[:5]); v=M.vrp_mirova(e[0],m)
    return sorted((np.flatnonzero(m.ravel(order='F'))+1).tolist()),v['VRP_MW'],v['L_bk']
def a375(i):
    rad,idx=F[i]; m=np.zeros(rad.shape,bool).ravel(order='F'); m[idx-1]=True; m=m.reshape(rad.shape,order='F'); v=M.vrp_mirova(rad,m,coef=1.0); return v['deltaL'],v['L_bk']
z=loadmat(R/'_s163_o2/entradas_o2.mat'); s=loadmat(R/'_s163_o2/resultado_o2.mat')
E=[(z['M13'][:,:,i],z['M15'][:,:,i],z['BOX'][:,:,i],z['DAY'][0,i],z['SG'][0,i]) for i in range(311)]
q=loadmat(R/'_s162_v375/o2_375/entradas_v375.mat'); w=loadmat(R/'_s162_v375/o2_375/resultado_v375.mat')
F=[(q['RAD'][:,:,i],q['ALE'][i,:int(q['NAL'][0,i])].astype(int)) for i in range(422)]
if __name__=='__main__':
    with Pool(4) as p: r=p.map(a750,range(311),chunksize=8); t=p.map(a375,range(422),chunksize=8)
    al=[np.sort(np.asarray(x[0],float).ravel()).tolist() for x in s['ALERTAS']]
    print('V750 alertas distintas a MATLAB',sum(a!=b[0] for a,b in zip(al,r)),'de 311; con alerta',sum(bool(a) for a in al))
    V=s['VRP'].ravel(); P=np.array([x[1] for x in r]); k=np.isfinite(V); print('V750 VRP: n',k.sum(),'NaN distinto',(np.isfinite(P)!=k).sum(),'max dif rel',np.nanmax(abs(P[k]/V[k]-1)))
    D=w['DL'].ravel(); B=w['LBK'].ravel(); print('V375 dL: n',len(D),'max dif abs',np.nanmax(abs(D-[x[0] for x in t])),'L_bk',np.nanmax(abs(B-[x[1] for x in t])))
