import sys, json, math, datetime as dt, collections, pickle
import numpy as np, yaml
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R = Path("D:/vrp-trabajo/worktrees/p0_2")
sys.path.insert(0, str(R / "experiments/_s194_areas"))
import particion as P   # solo Areas.asignar y FAMILIAS/familia_de
conf = yaml.safe_load((R/"config/areas_laboratorio.yaml").read_text(encoding="utf-8"))
vy = {v["name"]: v for v in yaml.safe_load((R/"volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
VOLC = list(conf["volcanes"])
K = 7
base0 = dt.date(2025, 1, 1)
def di(date): return (date - base0).days

def cargar(v):
    A = P.Areas(v, R, conf, vy[v])
    d = json.loads((R/"data/mirova_equivalent"/f"{v}.json").read_text(encoding="utf-8"))
    obs=set(); cel=collections.defaultdict(set); sec=collections.defaultdict(set)
    nrec=0
    for r in d["records"]:
        if r.get("via_codigo_mirova") is not True: continue
        s = r["datetime_utc"]
        if s[:10] < "2025-02-15": continue
        dg = r.get("diag_codigo_mirova") or {}
        # nocturna: dayflag 0/None y sza>90 o None
        if dg.get("dayflag") not in (0, None): continue
        z = r.get("solar_zenith_deg")
        if z is not None and not (z > 90): continue
        if dg.get("motivo_vacio"): continue
        t = dt.datetime.strptime(s[:16], "%Y-%m-%d %H:%M") - dt.timedelta(hours=12)
        n = di(t.date()); obs.add(n); nrec+=1
        medio = P.FAMILIAS[P.familia_de(r["sensor"])]["paso_m"]/2000.0
        for q in r.get("anomaly_pixels") or []:
            if q.get("lat") is None: continue
            area,_,campo = A.asignar(q["lat"], q["lon"], q["dist_km"], medio)
            x = (q["lon"]-A.lon0)*111.320*math.cos(math.radians(A.lat0))
            y = (q["lat"]-A.lat0)*110.574
            cel[n].add((int(x//1), int(y//1)))
            sec[n].add(f"geotermia:{campo}" if area=="geotermia" else area)
    return obs, cel, sec, nrec

def avisos(obs, alert, N, M, celda):
    """alert: dict noche->set unidades. Devuelve (lista avisos [(d, unidad_o_grupo)], set evaluables)"""
    lo, hi = min(obs), max(obs)
    T = hi - lo + 1
    off = lo
    obsarr = np.zeros(T+1, int)
    for n in obs: obsarr[n-off+1] = 1
    cobs = np.cumsum(obsarr)  # cobs[i+1]-cobs[a]
    # timelines por unidad
    tl = collections.defaultdict(lambda: np.zeros(T, bool))
    for n, us in alert.items():
        for u in us: tl[u][n-off] = True
    def neigh(u):
        us = [(u[0]+a,u[1]+b) for a in(-1,0,1) for b in(-1,0,1)] if celda else [u]
        arr = np.zeros(T, bool)
        for w in us:
            if w in tl: arr |= tl[w]
        return arr
    cum_cache = {}
    def cum(u):
        if u not in cum_cache:
            cum_cache[u] = np.concatenate([[0], np.cumsum(neigh(u))])
        return cum_cache[u]
    ev = set()
    ini = []
    for d in range(lo+N, hi-(K-1)+1):
        i = d-off
        nob = cobs[i] - cobs[i-N]   # noches observadas en [i-N, i-1]
        if nob*2 < N: continue
        ev.add(d)
        for u in alert.get(d, ()):
            c = cum(u)
            if c[i] - c[i-N] != 0: continue          # base [i-N,i-1] limpia
            if c[i+K] - c[i] >= M: ini.append((d,u))  # [i,i+K-1]
    if not celda:
        return [(d,u) for d,u in ini], ev
    por = collections.defaultdict(set)
    for d,u in ini: por[d].add(u)
    av=[]
    for d,us in por.items():
        us=set(us)
        while us:
            s=us.pop(); st=[s]; g=[s]
            while st:
                c=st.pop()
                for a in(-1,0,1):
                    for b in(-1,0,1):
                        w=(c[0]+a,c[1]+b)
                        if w in us: us.remove(w); st.append(w); g.append(w)
            av.append((d,tuple(sorted(g))))
    return av, ev

if __name__=="__main__":
    DATA={}
    for v in VOLC:
        DATA[v]=cargar(v)
        print(v, "noches obs", len(DATA[v][0]), "recs", DATA[v][3], dt.date.fromordinal(base0.toordinal()+min(DATA[v][0])), dt.date.fromordinal(base0.toordinal()+max(DATA[v][0])))
    pickle.dump(DATA, open("datos.pkl","wb"))
