# ajuste final sobre q8_*.npz: correccion global + funcion suave propia de cada volcan, sin MIROVA. q9.py salida opcion
import sys,json,glob,numpy as np
from q4 import rob,VS
D='D:/claude/vrp-chile/vrp-trabajo/s251_suomi/par/'
def Xg(R,op):
    th,h,tz,gs,iv=R[:,3],R[:,5],R[:,4],R[:,6],R[:,9].astype(int);c=[z*th**p for z in(np.ones(len(R)),h) for p in range(7)];r=[1e-6]*14
    # columnas R: K, s_med, t_med, th, tz, ham, gs, n, s_giro, iv, juzgado
    for g,reg in op:
        for v in range(len(VS)):c.append((iv==v)*g(tz)/gs);r.append(reg)
    return np.stack(c,-1),np.array(r)
OP={'tz':[(lambda z:z,.02)],
    'par':[(lambda z:z,.02),(lambda z:1+0*z,.02),(lambda z:z*abs(z),.02),(lambda z:z*z,.02)],
    'lados':[(lambda z,a=a,b=b:np.clip(1-abs(z-a)/b,0,None),2.) for a,b in((-2.4,.7),(-1.7,.7),(-1.1,.6),(-.5,.6),(0,.5),(.5,.6),(1.1,.6),(1.7,.7),(2.4,.7))]}
if __name__=='__main__':
    sal,op=sys.argv[1:3];o={}
    U={}
    for f in sorted(glob.glob('q8_?.npz')):
        z=np.load(f);R,I=z['R'],z['I'];ok=np.isfinite(R).all(1)&(R[:,7]>300*.5);R,I=R[ok],I[ok];tr=R[:,10]==0;te=~tr
        X,r=Xg(R,OP[op]);w=np.minimum(1,R[:,7]/600.);p=rob(X[tr],R[tr,8],w[tr],r)
        c=[z_*R[:,3]**p_ for z_ in(np.ones(len(R)),R[:,5]) for p_ in range(7)];Y=np.stack(c,-1);pt=rob(Y[tr],R[tr,2],w[tr],np.full(14,1e-6))
        es=R[:,8]-X@p;et=R[:,2]-Y@pt
        for j in np.nonzero(te)[0]:o.setdefault(I[j],[]).append([int(R[j,0]),int(R[j,7]),float(es[j]),float(et[j]),float(R[j,6])])
    out={k:dict(u=[float(x) for x in np.load(D+k+'.npz')['u']],esc=v) for k,v in o.items()};json.dump(out,open(sal,'w'));print(sal,op,len(out))
