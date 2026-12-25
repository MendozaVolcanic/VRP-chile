"""Elige las escenas que quedan en el repo y escribe tests/data/octave_s237.npz (entradas float32 y salidas del .m en Octave)."""
import json,sys; import numpy as np; from scipy.io import loadmat
ind=json.load(open('port_resultados.json')); L={x['lote'] for x in ind}; LM={'VIIRS750_0','MODIS_0','VIIRS375_0'}
E={l:loadmat(f'ent/{l}.mat') for l in L}; S={l:loadmat(f'sal/{l}_sal.mat') for l in L}
MU={m:{l:loadmat(f'mut/{m}/sal/{l}_sal.mat') for l in LM} for m in ('k1','dia','pase2','halo','reflejo')}
al=lambda s,k:sorted({int(i) for i in np.asarray(s['ALE'][k,0]).ravel()})
sys.path.insert(0,'port'); from pipeline import mirova_v750_codigo as M
orig=M._media_3x3_omitnan
def sin(a):
    n=np.isfinite(np.pad(a,1)); c=sum(n[1+f:n.shape[0]-1+f,1+g:n.shape[1]-1+g].astype(int) for f in(-1,0,1) for g in(-1,0,1)); p=np.isfinite(a)
    with np.errstate(all='ignore'): return (orig(a)*c-np.where(p,a,0))/(c-p)
def centro(x):
    e=E[x['lote']]; k=x['k']; M._media_3x3_omitnan=sin; c=M.FAMILIAS[x['familia']]
    m=M.detectar_mirova(e['MIR'][:,:,k].astype(float),e['TIR'][:,:,k].astype(float),e['BOX'][:,:,k].astype(float),x['day'],float(e['SG'][0,k]),lam_mir=c['lam_mir'],lam_tir=c['lam_tir']); M._media_3x3_omitnan=orig
    return sorted((np.flatnonzero(m.ravel(order='F'))+1).tolist())!=x['alertas']
sel=[]; cu={}; mv={}
for x in ind:
    if x['lote'] not in L: continue
    l,k=x['lote'],x['k']; a=al(S[l],k); g=(x['familia'],x['grupo'],bool(a)); tope=1 if (x['familia']=='VIIRS375' or not a) else 2
    v=[] if l not in LM else [m for m in MU if al(MU[m][l],k)!=a or (a and MU[m][l]['MASC_IGUAL'][k,0]!=1)]
    if x['familia']=='MODIS' and mv.get(('MODIS','centro'),0)<2 and centro(x): v.append('centro')
    nuevo=[m for m in v if mv.get((x['familia'],m),0)<1]
    if x['grupo'] in('reflejo','etna') or cu.get(g,0)<tope or nuevo:
        cu[g]=cu.get(g,0)+1; sel.append((x,l,k,a))
        for m in v: mv[(x['familia'],m)]=mv.get((x['familia'],m),0)+1
o={}; meta=[]
for i,(x,l,k,a) in enumerate(sel):
    e=E[l]; o[f'mir_{i}']=e['MIR'][:,:,k]; o[f'tir_{i}']=e['TIR'][:,:,k]; o[f'box_{i}']=np.where(np.isnan(e['BOX'][:,:,k]),-1,e['BOX'][:,:,k]).astype(np.int8); o[f'ale_{i}']=np.array(a,np.int32)
    meta.append(dict(familia=x['familia'],grupo=x['grupo'],etiqueta=x['etiqueta'],day=int(e['DAY'][0,k]),sg=float(e['SG'][0,k]),vrp=None if not a else float(S[l]['VRP'][k,0])))
o['meta']=np.array(json.dumps(meta,ensure_ascii=False)); np.savez_compressed(sys.argv[1],**o)
import collections,os; print(len(sel),collections.Counter(x[0]['familia'] for x in sel),mv,os.path.getsize(sys.argv[1])/1e6)
