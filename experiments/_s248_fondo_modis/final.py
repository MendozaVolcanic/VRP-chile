import os,sys,json,glob,re,pickle,math
os.environ["VRP_PROFILE"]="mirova_equivalent"
W='C:/vrp-trabajo/worktrees/s247-probe-bowtie/';sys.path[:0]=[W,W+'experiments/_s247_bowtie_modis','C:/vrp-trabajo/temporales/s248/fondo']
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def bk(M,al):
    n=int(al.sum());h=1 if n<=4 else(2 if n<=30 else 3);t=0.
    for f,c in np.argwhere(al):
        w=np.zeros(M.shape,bool);w[max(f-h,0):f+h+1,max(c-h,0):c+h+1]=1;w&=~al;v=M[w]
        t+=np.nanmean(v) if np.isfinite(v).any() else np.nan
    return t
O26={o['id']:o for o in json.load(open(W+'experiments/_s247_bowtie_modis/objetivos.json',encoding='utf-8'))}
def una(a):
    import grillas as G
    i,out=G.una(a);return i,{f:out[f] for f in('lat_g','todos_m')}
if __name__=='__main__':
    O={o['id']:o for o in json.load(open(W+'experiments/_s248_fondo_modis/objetivos.json',encoding='utf-8'))};R=pickle.load(open('grillas.pkl','rb'))
    X=[]
    for i in R:
        o=O[i];d=R[i]['lat_g']
        if o['mes']%2 or o['luz']!='noche' or len(d['al'])!=o['N']:continue
        al=np.zeros(d['M'].shape,bool);al[tuple(d['al'].T)]=1;M=d['M'].astype(float)
        if abs(M[al].sum()/o['H']-1)>.005:continue
        X.append((o['N'],bk(M,al)/o['B']-1,o['sensor'],o['volcan'],o['hora_utc'][:16]))
    g=[x for x in X if x[0]>4];print('PARES N>=5:',sum(abs(x[1])<.005 for x in g),'de',len(g),[(x[0],round(x[1],4),x[2][6:]) for x in g]);print('PARES todo:',np.mean([abs(x[1])<.005 for x in X]).round(3),'de',len(X))
    print('no calzan',[(x[3],x[4],x[2][6:],x[0],round(x[1],3)) for x in X if not abs(x[1])<.005])
    # paso 4: 2026 sin ajustar nada
    import yaml
    V={v["name"]:v for v in yaml.safe_load(open(W+"volcanoes.yaml",encoding="utf-8"))["volcanoes"]}
    F={int(re.search(r'n_(\d+)',f)[1]):f for f in glob.glob('C:/vrp-trabajo/temporales/s248/modis/**/n_*.npz',recursive=True)}
    with ProcessPoolExecutor(4) as ex:Q=dict(ex.map(una,[(F[i],O26[i],V[O26[i]['volcan']]) for i in sorted(F)],chunksize=4))
    pickle.dump(Q,open('grillas26.pkl','wb'));import pipeline.mirova_v750_codigo as MV
    P={}
    for i in Q:
        r={}
        for f in('lat_g','todos_m'):
            d=Q[i][f];M=d['M'].astype(float);al=np.zeros(M.shape,bool);al[tuple(d['al'].T)]=1
            for n,b in((f+' propio',bk),(f+' hoy',lambda M,al:MV.vrp_mirova(M,al,coef=18.9)['L_bk'])):r[n]=18.9*(M[al].sum()-b(M,al)) if al.any() else 0.
        P[i]=r
    pickle.dump(P,open('pot26.pkl','wb'))
    for luz in('noche','dia'):
        for sat in('MODIS_TERRA','MODIS_AQUA'):
            S=[i for i in P if O26[i]['luz']==luz and O26[i]['sensor']==sat and O26[i]['mirova_mw']>0];print(luz,sat,'alertas',len(S))
            for n in('todos_m hoy','lat_g hoy','todos_m propio','lat_g propio'):
                q=np.array([P[i][n]/O26[i]['mirova_mw'] for i in S]);e=np.array([abs(P[i][n]-O26[i]['mirova_mw'])<=max(.01*O26[i]['mirova_mw'],.01) for i in S]);v=q[q>0];print(f"   {n:15s} calzan {e.mean():.2f} a 10 % {np.mean(abs(q-1)<.1):.2f} vistas {len(v)} razon {np.median(v):.3f} p10-p90 {np.percentile(v,10):.2f}-{np.percentile(v,90):.2f}")
