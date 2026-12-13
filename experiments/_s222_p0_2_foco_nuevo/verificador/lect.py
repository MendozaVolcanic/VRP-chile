import json, collections, datetime as dt, sys, gzip, csv, statistics
sys.stdout.reconfigure(encoding="utf-8")
R="D:/vrp-trabajo/worktrees/p0_2/data/mirova_equivalent/"
# 1. nubes: que miden los records vacios
for v in ("Lascar","Villarrica","NevadosDeChillan"):
    d=json.load(open(R+v+".json",encoding="utf-8"))["records"]
    noct=[r for r in d if r.get("via_codigo_mirova") is True and r["datetime_utc"]>="2025-02-15" and (r.get("diag_codigo_mirova") or {}).get("dayflag") in (0,None) and (r.get("solar_zenith_deg") is None or r["solar_zenith_deg"]>90) and not (r.get("diag_codigo_mirova") or {}).get("motivo_vacio")]
    sd=collections.Counter(min(3,(r["diag_codigo_mirova"] or {}).get("celdas_sin_dato",-1)) for r in noct)
    nz=collections.Counter(bool(r.get("anomaly_pixels")) for r in noct)
    print(v,"nocturnas",len(noct),"con pixeles",nz[True],"celdas_sin_dato(0,1,2,3+)",dict(sd))
    pn=collections.Counter(); 
    for r in noct:
        t=dt.datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M")-dt.timedelta(hours=12); pn[t.date()]+=1
    print("  pasadas por noche min/mediana/max",min(pn.values()),statistics.median(pn.values()),max(pn.values()),"noches con 1 sola pasada",sum(1 for x in pn.values() if x==1))
    print("  campos diag:", [k for k in noct[0]["diag_codigo_mirova"] if "nub" in k.lower() or "cloud" in k.lower()], "t_bg_k none:", sum(1 for r in noct if r.get("t_bg_k") is None))
# 2. composicion de avisos recomendada
rows=list(csv.DictReader(gzip.open("D:/vrp-trabajo/temporales/s222_p0_2/avisos_todos.csv.gz","rt",encoding="utf-8")))
def comp(u,N,M):
    c=collections.Counter(); per=collections.defaultdict(collections.Counter)
    for r in rows:
        if r["unidad"]==u and int(r["N"])==N and int(r["M"])==M:
            s=r["sector"].split(":")[0]; c[s]+=1; per[r["volcan"]][s]+=1
    return c,per
for k in [("celda",60,2),("celda",30,2),("sector",30,1)]:
    c,per=comp(*k); print(k,dict(c),sum(c.values()))
c,per=comp("celda",60,2)
print({v:dict(x) for v,x in per.items()})
for r in rows:
    if r["unidad"]=="celda" and r["N"]=="60" and r["M"]=="2": print(r["volcan"],r["noche"],r["sector"],r["dist_km"],r["bt_k"],r["n_celdas"])
