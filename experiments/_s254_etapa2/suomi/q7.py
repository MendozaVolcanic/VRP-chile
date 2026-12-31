# modelo v4: como q4, pero (1) el error fijo se resta PIXEL a pixel antes de armar el mapa de terreno, iterando, (2) el error de barrido se ajusta como giro (metros/gs)
# y (3) opciones para comparar. q7.py salida NB [desde hasta]   (NB grupos de dias; el dia juzgado nunca entra)
from q4 import *
def lutpix(q,ps):
    x=q['th'].astype('f8');h=q['ham'];a=np.zeros(len(x));b=np.zeros(len(x))
    for p in range(6,-1,-1):a=a*x+ps[p];b=b*x+ps[7+p]
    return (a+h*b)*q['gs']
def ajusta3(L,it=4,cte=True,reg=.02,ridge=.5):
    ps=np.zeros(14+len(VS));M={v:np.zeros(40000) for v in VS};BV={v:[q for q in L if q['v']==v] for v in VS}
    iv=np.concatenate([np.full(len(q['K']),VS.index(q['v'])) for q in L])
    for k in range(it):
        F=[fila_base(q,M) for q in L];F=np.concatenate(F);ok=np.isfinite(F).all(1)&(F[:,6]>400);G,i2=F[ok],iv[ok]
        X=X2(G,i2,cte);X=X.copy()
        if cte:X[:,14:]/=G[:,5:6]
        w0=1/(1+(G[:,3]/1.5)**4)**.5*G[:,5]**.5;p=rob(X,G[:,0]/G[:,5],w0,np.r_[np.full(14,1e-6),np.full(len(VS) if cte else 0,reg)]);ps=np.zeros(14+len(VS));ps[:len(p)]=p
        if k==it-1:break
        for v in VS:
            m=M[v]
            for _ in range(2):
                num=np.zeros(40000);den=np.zeros(40000)
                for q in BV[v]:
                    if '_l' not in q or q['_k']!=k:q['_l']=lutpix(q,ps).astype('f4');q['_k']=k
                    e=q['s']-q['_l']-m[q['c']]*q['tz'];e=e-(med_por(e/q['gs'],q['g'],len(q['K']))[q['g']])*q['gs']
                    w=1/(1+(e/60)**2)/(.3+q['tz']**2)*.3;num+=np.bincount(q['c'],w*(e+m[q['c']]*q['tz'])*q['tz'],40000);den+=np.bincount(q['c'],w*q['tz']**2,40000)
                m=num/(den+ridge)
            M[v]=m
    pt=rob(X2(G,i2,False),G[:,1],np.ones(len(G)),np.full(14,1e-6));return M,ps,pt
def resto3(q,mod):
    """mediana por barrido del resto en giro (s/gs) y en trayectoria"""
    M,ps,pt=mod;n=len(q['K']);f=lambda e:med_por(e,q['g'],n);k=VS.index(q['v']);e=(q['s']-lutpix(q,ps)-(M[q['v']][q['c']]+ps[14+k])*q['tz'])/q['gs']
    F=fila_base(q,M);et=F[:,1]-X2(F,np.zeros(len(F),int),False)@pt
    return [[int(a),int(b),float(c),float(d),float(g)] for a,b,c,d,g in zip(q['K'],F[:,6],f(e),et,F[:,5]) if b>300]
if __name__=='__main__':
    sal,NB_=sys.argv[1],int(sys.argv[2]);d0,d1=(sys.argv[3:5]+['0','9'])[:2] if len(sys.argv)>4 else ('0','9');op=dict(x.split('=') for x in sys.argv[5:]);op={k:(float(v) if '.' in v else bool(int(v)) if k=='cte' else int(v)) for k,v in op.items()}
    t0=time.time();fs=[f for f in sorted(glob.glob(P+'*.npz')) if d0<=os.path.basename(f)[:8]<=d1];L=[prep(q) for q in carga(3,fs)];H=sorted({q['h'][:8] for q in L});gr={h:j%NB_ for j,h in enumerate(H)};print(len(L),len(H),'dias',round(time.time()-t0),flush=True);out={}
    for b in range(NB_):
        mod=ajusta3([q for q in L if gr[q['h'][:8]]!=b],**op)
        for q in L:
            if gr[q['h'][:8]]==b:out[q['n']]=dict(u=[float(x) for x in q['u']],esc=resto3(q,mod))
        json.dump(out,open(sal,'w'));print(b,round(time.time()-t0),mod[1][14:].round(1),flush=True)
