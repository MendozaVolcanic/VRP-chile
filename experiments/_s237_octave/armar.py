"""Arma las entradas (float32, las mismas que quedan guardadas) y corre el port de main sobre ellas."""
import sys,glob,json,os
from pathlib import Path
import numpy as np, yaml
from scipy.io import loadmat,savemat
from scipy.ndimage import binary_dilation
from multiprocessing import Pool
A=Path(__file__).parent; sys.path.insert(0,str(A/'port'))
from pipeline import mirova_v750_codigo as M
R=Path('RAIZ_DEL_REPO'); T=Path('CARPETA_DE_TEMPORALES')
yv=yaml.safe_load(open(A/'port/volcanoes.yaml',encoding='utf-8')); yv=yv.get('volcanoes',yv) if isinstance(yv,dict) else yv
V={(v.get('name') or v.get('id')):v for v in yv} if isinstance(yv,list) else yv
def vent(n):
    v=V[n]; return v.get('vent_lat') or v['lat'], v.get('vent_lon') or v['lon']
PRELIM=[k for k in yaml.safe_load(open(A/'port/pipeline/grillas_mirova.yaml',encoding='utf-8'))['volcanes']][11:]
def caja(fam,n):
    c=M.FAMILIAS[fam]; g=M.grilla_del_volcan(n,c['paso_m'],c['clave_roi']) if fam!='VIIRS375' else M.grilla_del_volcan(n,c['paso_m'])
    la,lo=vent(n)
    if fam=='VIIRS375': return g,M.caja_v375(g,la,lo)
    roi=g.get('roi') or 'def'
    kw=dict(celda_crater=M.celda_de(g,la,lo),inner_km=float(V[n].get('inner_radius_km') or 5))
    if roi=='circulo': kw['pos_centro']=M.posicion_centro_grilla(g)
    return g,M.caja_roi(roi,n=g['n'],lado_sensible=c['lado_sensible'],lado_anillo=c['lado_anillo'],paso_m=c['paso_m'],**kw)
import hashlib
OMITIDAS=[]
def grillar(la,lo,a,b,g):
    k=hashlib.sha1(b''.join(np.ascontiguousarray(np.asarray(x,float)).tobytes() for x in (la,lo,a,b))+repr(sorted((c,str(v)) for c,v in g.items())).encode()).hexdigest(); p=A/f'cache/{k}.npz'
    if p.exists(): d=np.load(p); return d['m'],d['t']
    m,t=M.remuestrear_grilla(la,lo,a,b,g); p.parent.mkdir(exist_ok=True); np.savez(p,m=m,t=t); return m,t
def puerto(e):
    f=e[0]; c=M.FAMILIAS[f]; mir=e[3].astype(float); tir=e[4].astype(float); n=mir.shape[0]
    m,d=M.detectar_mirova(mir,tir,e[5],e[6],e[7],devolver_diag=True,lam_mir=c['lam_mir'],lam_tir=c['lam_tir'])
    al=sorted((np.flatnonzero(m.ravel(order='F'))+1).tolist()); re=np.zeros((n,n)); enm=np.zeros((n,n)); o=dict(motivo=d.get('motivo'))
    if al:
        cap={}; orig=M._fillmissing2_lineal
        def espia(X): cap['e']=X.copy(); cap['r']=orig(X); return cap['r']
        M._fillmissing2_lineal=espia
        try: v=M.vrp_mirova(mir,m,coef=c['coef'])
        finally: M._fillmissing2_lineal=orig
        re,enm=cap['r'],cap['e']; o.update(vrp=v['VRP_MW'],dl=v['deltaL'],npix=v['npix'],sin_fondo=v['n_sin_fondo'])
    return al,re,enm,o
E=[]  # (familia, grupo, etiqueta, mir, tir, box, day, sg)
def ag(f,g,e,mir,tir,box,day,sg): E.append((f,g,e,np.asarray(mir,np.float32),np.asarray(tir,np.float32),np.asarray(box,np.float32),int(day),float(sg)))
rng=np.random.default_rng(237)
def sint(f,mir,tir,box,k,day):
    """k focos sobre una escena real; tipo rotativo: focos sueltos, borde de dato (fondo 0), manto extenso (>30 celdas)."""
    mir=mir.copy();tir=tir.copy();n=mir.shape[0];t=['focos','borde','manto','huecos'][k%4]
    if t=='borde':
        c=int(rng.integers(n//2+1,n-4)); mir[:,c:]=np.nan;tir[:,c:]=np.nan; i=int(rng.integers(3,n-3)); mir[i,c-1]*=rng.uniform(3,25)
        if k%8==1: mir[max(i-1,0):i+2,c-3:c]*=6
    elif t=='manto':
        i,j=rng.integers(n//3,2*n//3,2); r=int(rng.integers(3,6)); mir[i-r:i+r+1,j-r:j+r+1]*=rng.uniform(2,12,(2*r+1,2*r+1))
    else:
        for _ in range(int(rng.integers(2,7))):
            i,j=rng.integers(4,n-4,2); s=int(rng.integers(1,4)); mir[i:i+s,j:j+s]*=rng.uniform(1.3,20 if not day else 6)
        if t=='huecos':
            q=rng.random((n//6+1,n//6+1))<rng.uniform(.1,.55); q=np.kron(q,np.ones((6,6),bool))[:n,:n]; mir[q]=np.nan; tir[q]=np.nan
    return t,mir,tir
if __name__=='__main__':
    # VIIRS 750
    z=loadmat(R/'experiments/_s158_d17_diseno/osf_codigo_mirova/Example/VIIRS750_example.mat')
    ag('VIIRS750','etna','etna',z['ZI_M13'],z['ZI_M15'],z['BOX'],0,113.1165)
    z=loadmat(R/'experiments/_s163_o2/entradas_o2.mat'); O=z
    for i in range(0,311,2): ag('VIIRS750','o2_noche',f'o2_{i}',z['M13'][:,:,i],z['M15'][:,:,i],z['BOX'][:,:,i],z['DAY'][0,i],z['SG'][0,i])
    for i in range(1,311,8): ag('VIIRS750','o2_dia1',f'o2_{i}_dia',z['M13'][:,:,i],z['M15'][:,:,i],z['BOX'][:,:,i],1,90)
    for sg in (11.999,12,12.001,np.nan): ag('VIIRS750','reflejo',f'etna_sg{sg}',E[0][3],E[0][4],E[0][5],0,sg)
    # dia real, Chillan, 750 y 375
    for f,p,b in (('VIIRS750','750',('M13','M15')),('VIIRS375','375',('I04','I05'))):
        g,box=caja(f,'NevadosDeChillan')
        for q in sorted(glob.glob(str(T/f's231/chillan_4_diurnas/grilla/recortes/*_{p}_*.npz'))):
            d=np.load(q); m,t=grillar(d['lat'],d['lon'],d[b[0]],d[b[1]],g)
            i=np.nanargmin(M._haversine(d['lat'],d['lon'],g['centro_lat'],g['centro_lon'])); s=M.sunglint_deg(*[float(d[c].flat[i]) for c in ('sensor_zenith','solar_zenith','sensor_azimuth','solar_azimuth')])
            ag(f,'dia_real',Path(q).stem,m,t,box,1,s)
    # noche real sobre grillas de preliminares vecinos de Villarrica
    qs=sorted(glob.glob(str(T/'s225/villarrica/recortes_nodd/v375/*.npz'))); d=np.load(qs[0]); print('nodd',d.files,d[d.files[0]].shape)
    bm=[c for c in d.files if 'I04' in c.upper() and 'QF' not in c.upper()]; bt=[c for c in d.files if 'I05' in c.upper() and 'QF' not in c.upper()]
    if bm and bt:
        for n in ('Quetrupillan','Lanin'):
            g,box=caja('VIIRS375',n)
            for q in qs[::14]:
                d=np.load(q); la,lo=[next(d[c] for c in d.files if c.lower().startswith(x)) for x in ('lat','lon')]
                
                try: m,t=grillar(la,lo,d[bm[0]],d[bt[0]],g)
                except ValueError as x: OMITIDAS.append((n,Path(q).stem,str(x)[:40])); continue
                ag('VIIRS375','preliminar_real',n+'_'+Path(q).stem,m,t,box,0,90)
    # noche real 375 y MODIS
    for f,pat,step in (('VIIRS375','s162_v375/run_*/s162-v375-*',5),('MODIS','s162_negmodis/run_*/s162-negmodis-MODIS-*',1)):
        L=[]
        for rj in sorted(glob.glob(str(T/pat/'resultados*.json'))):
            for r in json.load(open(rj,encoding='utf-8')):
                q=glob.glob(str(Path(rj).parent/f"grilla_{r['id']}.npz")) or glob.glob(str(Path(rj).parent/f"grilla_{r['id']:03d}.npz"))
                if q and r.get('sunglint') is not None: L.append((r,q[0]))
        print(f,'grillas con resultado',len(L)); L=L[::step]; cj={}
        for k,(r,q) in enumerate(L):
            n=r['volcan']
            if n not in cj: cj[n]=caja(f,n)[1]
            d=np.load(q); ag(f,'noche_real',f"{n}_{r['hora_utc']}_{r['id']}",d['mir'],d['tir'],cj[n],r['dayflag'],r['sunglint'])
            if k%6==0: ag(f,'noche_como_dia',f"{n}_{r['id']}_dia",d['mir'],d['tir'],cj[n],1,90)
            if k%5==0:
                p=PRELIM[(k//5)%len(PRELIM)]; ag(f,'caja_preliminar',f"{p}_sobre_{r['id']}",d['mir'],d['tir'],caja(f,p)[1],0,90)
    for f,N in (('VIIRS750',160),('VIIRS375',120),('MODIS',160)):
        base=[e for e in E if e[0]==f and e[1] in('noche_real','o2_noche') and np.isfinite(e[3]).mean()>.98]
        for k in range(N):
            b=base[int(rng.integers(len(base)))]; day=int(k%5==4); t,m,ti=sint(f,b[3],b[4],b[5],k,day); ag(f,'sint_'+t,f'sint{k}_{b[2]}',m,ti,b[5],day,90)
    print(len(E),'escenas; omitidas',len(OMITIDAS),OMITIDAS[:3],flush=True)
    with Pool(4) as p: res=p.map(puerto,E,chunksize=4)
    ind=[]
    for f in M.FAMILIAS:
        I=[i for i,e in enumerate(E) if e[0]==f]; nl=4 if f=='VIIRS375' else 1
        for l in range(nl):
            J=I[l::nl]; st=lambda k:np.stack([E[i][k] for i in J],2); rs=lambda k:np.stack([res[i][k] for i in J],2)
            savemat(A/f'ent/{f}_{l}.mat',dict(MIR=st(3),TIR=st(4),BOX=st(5),DAY=np.array([[E[i][6] for i in J]],float),SG=np.array([[E[i][7] for i in J]]),RELLENO=rs(1),ENM=rs(2)),do_compression=True)
            for k,i in enumerate(J): ind.append(dict(lote=f'{f}_{l}',k=k,familia=f,grupo=E[i][1],etiqueta=E[i][2],day=E[i][6],sg=repr(E[i][7]),alertas=res[i][0],**res[i][3]))
    json.dump(ind,open(A/'port_resultados.json','w'))
    from collections import Counter
    print(Counter((x['familia'],x['grupo'],bool(x['alertas'])) for x in ind))
