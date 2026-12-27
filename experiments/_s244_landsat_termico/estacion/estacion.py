"""¿Se repite cada año la subida lenta del cráter de Chillán? Uso: python estacion.py <serie.json> <nhi serie.json> [años]. Ver CRITERIO_ESTACION.md"""
import sys,json,datetime as dt,numpy as np
s=json.load(open(sys.argv[1],encoding='utf8'));nhi=json.load(open(sys.argv[2],encoding='utf8'));anios=[int(a) for a in sys.argv[3:]] or [2023,2024,2025,2026]
D=lambda t:dt.date.fromisoformat(t['fecha_utc'][:10])
cal=sorted({D(t) for t in nhi['tomas'] if t['n_total']>0})
T=[t for t in s['tomas'] if not t['dia'] and t['util'] and t['despejada']]
ctl=lambda t:float(np.median([c for c in t['dif_controles'] if c is not None]))
VENT=((1,1),(3,15)),((5,1),(9,30));MIN=4;R=np.random.default_rng(0)
def trozo(a,v,limpias):
    i,f=dt.date(a,*VENT[v][0]),dt.date(a,*VENT[v][1])
    return [t for t in T if i<=D(t)<=f and not(limpias and any(abs((D(t)-c).days)<=10 for c in cal))]
def uno(a,limpias,f):
    x,y=[[f(t) for t in trozo(a,v,limpias)] for v in(0,1)]
    if min(len(x),len(y))<MIN: return dict(n=(len(x),len(y)),juicio='no evaluable')
    b=[np.median(R.choice(y,len(y)))-np.median(R.choice(x,len(x))) for _ in range(5000)]
    return dict(n=(len(x),len(y)),temprano=round(float(np.median(x)),1),tarde=round(float(np.median(y)),1),subida=round(float(np.median(y)-np.median(x)),1),ic90=[round(float(q),1) for q in np.percentile(b,[5,95])])
for limpias in(True,False):
    for nom,f in(('cráter',lambda t:t['dif']),('controles',ctl)):
        ref=uno(2026,limpias,f)
        for a in anios:
            r=uno(a,limpias,f)
            if nom=='cráter' and 'subida' in r and a!=2026:
                m=ref['subida']/2;r['juicio']='se repite' if r['ic90'][0]>0 and r['subida']>=m else 'no se repite' if r['ic90'][1]<m else 'no se puede decir'
            print('sin calor NHI cerca' if limpias else 'todas',nom,a,r)
