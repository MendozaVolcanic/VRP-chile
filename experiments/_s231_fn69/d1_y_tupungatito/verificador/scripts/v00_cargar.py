import json, sys, io
import pandas as pd
BASE=r'C:\vrp-trabajo\temporales\s230'
MAIN=BASE+r'\discrepancias\main'
def cargar_unidades():
    u=pd.read_csv(BASE+r'\discrepancias\salidas\unidades.csv')
    return u
_cache={}
def records(vol):
    if vol not in _cache:
        _cache[vol]=json.load(open(f'{MAIN}\\data\\mirova_equivalent\\{vol}.json'))['records']
    return _cache[vol]
def record_de(vol,sensor,dt):
    out=[r for r in records(vol) if r['sensor']==sensor and r['datetime_utc']==dt]
    return out
if __name__=='__main__':
    sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
    u=cargar_unidades()
    d=u[u.cat.isin(['D1a','D1b'])]
    from collections import Counter
    keys=Counter(); dkeys=Counter(); n_rec=Counter()
    for _,x in d.iterrows():
        rs=record_de(x.vol,x.sensor,x['dt'])
        n_rec[len(rs)]+=1
        for r in rs:
            keys.update(r.keys()); dkeys.update(r['diag_codigo_mirova'].keys())
    print('n records por unidad',n_rec)
    print(keys); print(dkeys)
