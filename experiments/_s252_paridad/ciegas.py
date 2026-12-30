# H3: pasadas MODIS sin el crater a la vista (0 MW, sin motivo_vacio) que el reemplazo trata como medidas, y si alguna borra una alerta
import json,glob,os,collections
P='C:/vrp-trabajo/temporales/s251/e1n/tot/'; M=51*51//2; c=collections.Counter(); borra=[]; lista=[]
K=lambda r:(str(r['datetime_utc'])[:16].replace('T',' '),r['sensor'])
def ciega(r,corte=True):
    d=r.get('diag_codigo_mirova') or {}
    return r['sensor'].startswith('MODIS') and not r.get('n_anomalous_pixels') and not d.get('motivo_vacio') and (not corte or (d.get('celdas_sin_dato') or 0)>=M) and (d.get('crater_sin_posicion') is True or (d.get('px_mir_hueco_crater') or 0)>0)
for f in sorted(glob.glob(P+'des/*.json')):
    v=os.path.basename(f)[:-5]; pub={K(r):r for r in json.load(open(P+'pub/'+v+'.json'))['records']}
    for r in json.load(open(f))['records']:
        if not '2026-09-01'<=K(r)[0][:10]<='2026-12-28': continue
        a=pub.get(K(r)); al=a is not None and bool(a.get('n_anomalous_pixels')) and (a.get('vrp_mw') or 0)>0
        for n,x in (('mitad vacia',ciega(r)),('cualquier hueco en el crater',ciega(r,False))):
            if x:
                c[n]+=1; c[n,'antes no medida']+=bool(((a or {}).get('diag_codigo_mirova') or {}).get('motivo_vacio'))
                if al: borra.append((n,v,*K(r),a['vrp_mw'],a.get('distance_class')))
        c['alertas publicadas antes']+=al
        if al and not (r.get('n_anomalous_pixels') and (r.get('vrp_mw') or 0)>0): c['alertas que quedan en 0']+=1
print(dict(c)); print('borran alerta:',borra)
