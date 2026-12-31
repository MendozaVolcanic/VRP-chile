# modelo v2: terreno por volcan sin el movimiento del barrido (se resta la mediana de cada barrido), y error fijo + constante por volcan sobre las medianas por barrido.
# q4.py [rec]  -> q4.json (dias cruzados en NB grupos) y, con rec, q4r.json (modelo de todo septiembre y octubre a los recortes viejos)
from q3 import *
NB=5
VS=sorted(CEN)
def med_por(e,g,n):
    """mediana por grupo g (0..n-1)"""
    o=np.lexsort((e,g));gg=g[o];i=np.searchsorted(gg,np.arange(n));j=np.searchsorted(gg,np.arange(n),side='right');m=np.full(n,np.nan);k=j>i;m[k]=e[o][((i+j-1)//2)[k]];return m
def prep(q):
    u,g=np.unique(q['esc'],return_inverse=True);q['K']=u;q['g']=g;return q
def fila_base(q,M):
    """por barrido: medianas de s (sin terreno relativo) y t (sin efecto de detector), th, tz, ham, gs"""
    n=len(q['K']);m=M.get(q['v']);s=(q['s']-(m[q['c']]*q['tz'] if m is not None else 0));f=lambda e:med_por(e,q['g'],n)
    return np.c_[f(s),f(q['t']),f(q['th']),f(q['tz']),q['ham'][np.searchsorted(q['g'],np.arange(n))] if np.all(np.diff(q['g'])>=0) else f(q['ham']),f(q['gs']),np.bincount(q['g'],minlength=n)]
def X2(F,iv,terr):
    x=F[:,2];h=F[:,4];c=[z*x**p for z in(np.ones(len(x)),h) for p in range(7)]
    if terr:c+=[(iv==j)*F[:,3] for j in range(len(VS))]
    return np.stack(c,-1)
def rob(X,y,w0,reg):
    w=w0.copy()
    for _ in range(12):
        A=X*w[:,None];p=np.linalg.solve(A.T@X+np.diag(reg),A.T@y);e=y-X@p;s=1.4826*np.median(abs(e));w=w0/np.maximum(1,abs(e)/(1.5*s))
    return p
def mapas(L,it=3):
    M={}
    for v in VS:
        Q=[q for q in L if q['v']==v];m=np.zeros(40000)
        for _ in range(it):
            num=np.zeros(40000);den=np.zeros(40000)
            for q in Q:
                e=q['s']-m[q['c']]*q['tz'];e=e-med_por(e,q['g'],len(q['K']))[q['g']]
                w=1/(1+(e/60)**2)/(.3+q['tz']**2)*.3;num+=np.bincount(q['c'],w*(e+m[q['c']]*q['tz'])*q['tz'],40000);den+=np.bincount(q['c'],w*q['tz']**2,40000)
            m=num/(den+.5)
        M[v]=m.astype('f4')
    return M
def ajusta2(L):
    M=mapas(L);F=[fila_base(q,M) for q in L];iv=np.concatenate([np.full(len(f),VS.index(q['v'])) for f,q in zip(F,L)]);F=np.concatenate(F);ok=np.isfinite(F).all(1)&(F[:,6]>400);F,iv=F[ok],iv[ok]
    w0=1/(1+(F[:,3]/1.5)**4)**.5
    ps=rob(X2(F,iv,True),F[:,0],w0,np.r_[np.full(14,1e-6),np.full(len(VS),.02)]);pt=rob(X2(F,iv,False),F[:,1],w0*0+1,np.full(14,1e-6));return M,ps,pt
def resto2(q,mod):
    M,ps,pt=mod;F=fila_base(q,M);iv=np.full(len(F),VS.index(q['v']));es=(F[:,0]-X2(F,iv,True)@ps)/F[:,5];et=F[:,1]-X2(F,iv,False)@pt
    return [[int(k),int(f[6]),float(a),float(b),float(f[5])] for k,f,a,b in zip(q['K'],F,es,et) if f[6]>300]
if __name__=='__main__':
    t0=time.time();L=[prep(q) for q in carga(2)];H=sorted({q['h'][:8] for q in L});gr={h:j%NB for j,h in enumerate(H)};print(len(L),'pasadas',len(H),'dias',round(time.time()-t0),flush=True);out={}
    for b in range(NB):
        mod=ajusta2([q for q in L if gr[q['h'][:8]]!=b])
        for q in L:
            if gr[q['h'][:8]]==b:out[q['n']]=dict(u=[float(x) for x in q['u']],esc=resto2(q,mod))
        json.dump(out,open('q4.json','w'));print('grupo',b,round(time.time()-t0),dict(zip([v[:5] for v in VS],mod[1][14:].round(1))),flush=True)
