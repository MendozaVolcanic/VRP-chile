# ajusta error fijo de NOAA (LUT) + diferencia de terreno por volcan en una mitad de las pasadas y entrega el resto por barrido en la otra
import sys,json,time
from q2 import *
import warnings;warnings.filterwarnings('ignore')
D='D:/claude/vrp-chile/vrp-trabajo/s251_suomi/';RT,HS=6378137.,833e3
CEN=json.load(open('vol.json'))
def base(th,ham,det,g=6):
    x=th/1.0;e=(det-15.5)/16.;c=[]
    for h in(1.,ham):
        for p in range(g+1):c.append(h*x**p)
        for p in range(4):c.append(h*e*x**p)
    return np.stack(np.broadcast_arrays(*c),-1).astype('f4')
def carga(paso=1,fs=None,nom=None):
    L=[]
    for f in fs or sorted(glob.glob(P+'*.npz')):
        n=nom or os.path.basename(f)[:-4];d=lee(f);k=d['ok'].copy()
        if k.sum()<5000:continue
        v=n[14:];w=np.zeros_like(k);w[:, ::paso]=True;k&=w;I=np.nonzero(k);la0,lo0=CEN[v]
        x=(d['lo'][k]-lo0)*np.cos(np.radians(la0))*111195;y=(d['la'][k]-la0)*111195
        c=(np.clip((x+30000)//300,0,199)*200+np.clip((y+30000)//300,0,199)).astype(int)
        zen=d['zen'][k];rho=np.cos(zen)*-RT+np.sqrt((RT*np.cos(zen))**2+HS**2+2*RT*HS)
        L.append(dict(n=n,v=v,h=n[:13],s=d['s'][k].astype('f4'),t=d['t'][k].astype('f4'),th=d['th'][k],ham=d['ham'][I[0]].astype('f4'),det=d['det'][I[0]],esc=d['esc'][I[0]],tz=np.tan(zen)*np.sign(d['th'][k]),gs=(rho/np.cos(zen)/HS).astype('f4'),c=c,u=d['u']))
    return L
def ajusta(L,it=3):
    """L: pasadas de entrenamiento. Devuelve coeficientes y mapas de terreno"""
    S=[slice(None,None,9)]*len(L);X=np.concatenate([base(q['th'][::9],q['ham'][::9],q['det'][::9]) for q in L]);T=np.concatenate([q['t'][::9] for q in L]);SS=np.concatenate([q['s'][::9] for q in L])
    V=sorted({q['v'] for q in L});M={v:np.zeros(40000,'f4') for v in V}
    def ls(X,y):
        w=np.ones(len(y),'f4')
        for _ in range(6):
            A=X*w[:,None];p=np.linalg.solve(A.T@X+1e-3*np.eye(X.shape[1]),A.T@y);e=y-X@p;s=1.4826*np.median(abs(e));w=1/np.maximum(1,abs(e)/(1.5*s))
        return p
    ct=ls(X,T);cs=None
    for _ in range(it):
        y=SS-np.concatenate([M[q['v']][q['c'][::9]]*q['tz'][::9] for q in L]);cs=ls(X,y)
        num={v:np.zeros(40000) for v in V};den={v:np.zeros(40000) for v in V}
        for q in L:
            e=q['s']-base(q['th'],q['ham'],q['det'])@cs;e-=M[q['v']][q['c']]*q['tz'];r=np.median(e/q['gs']);e=e-r*q['gs']*.5+M[q['v']][q['c']]*q['tz'];e=np.clip(e,-250,250)
            num[q['v']]+=np.bincount(q['c'],e*q['tz'],40000);den[q['v']]+=np.bincount(q['c'],q['tz']**2,40000)
        for v in V:M[v]=(num[v]/(den[v]+2)).astype('f4')
    return cs,ct,M
def resto(q,mod):
    cs,ct,M=mod;X=base(q['th'],q['ham'],q['det']);m=M.get(q['v'],np.zeros(40000));es=(q['s']-X@cs-m[q['c']]*q['tz'])/q['gs'];et=q['t']-X@ct;o=[]
    for k in np.unique(q['esc']):
        w=q['esc']==k
        if w.sum()<400:continue
        o.append([int(k),int(w.sum()),float(np.median(es[w])),float(np.median(et[w])),float(np.median(q['gs'][w])),float(np.std(np.clip(es[w],-100,100))),float(np.std(np.clip(et[w],-100,100)))])
    return o
if __name__=='__main__':
    t0=time.time();L=carga(2);H=sorted({q['h'][:8] for q in L});A={h for j,h in enumerate(H) if j%2==0};print(len(L),'pasadas',len(H),'dias',round(time.time()-t0));out={}
    for a in(True,False):
        mod=ajusta([q for q in L if (q['h'][:8] in A)==a]);np.save('mod_%d.npy'%a,np.array([mod[0],mod[1]]));print('ajuste',round(time.time()-t0),{v[:5]:round(float(np.median(m[m!=0])),1) for v,m in mod[2].items()})
        for q in L:
            if (q['h'][:8] in A)!=a:out[q['n']]=dict(u=[float(x) for x in q['u']],esc=resto(q,mod))
    json.dump(out,open('q3.json','w'))
    if len(sys.argv)>1:
        import q2;sys.path.insert(0,'C:/vrp-trabajo/temporales/s250/snpp')
        from comun import OB
        mod=ajusta(L);np.save('mod_todo.npy',np.array([mod[0],mod[1]]));np.savez_compressed('mapas_todo.npz',**mod[2]);del L[:];rr={}
        for f in glob.glob(D+'parR/*.npz'):
            i=int(os.path.basename(f)[:-4]);h=OB[i]['hora_utc'].replace('-','').replace(' ','_').replace(':','')
            if h>='20260901':continue
            for q in carga(2,[f],h+'_'+OB[i]['volcan']):rr[i]=dict(u=[float(x) for x in q['u']],esc=resto(q,mod))
        json.dump(rr,open('q3r.json','w'));print('REC',len(rr))
    for n in sorted(out)[:12]+sorted(out)[-12:]:
        e=np.array(out[n]['esc']);print(n,'roll',np.round(e[:,2]).astype(int),'tray',np.round(e[:,3]).astype(int))
    print('fin',round(time.time()-t0))
