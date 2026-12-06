# v501: pasadas MODIS por noche en los 11 Tier A (datos de la base e956bd923) y veredicto de vigilar_plataformas.
# P1: si MODIS nocturno estuviera roto, ¿esto lo ve? Si, cuenta pasadas con solar_zenith>90 por UTC-fecha y volcan.
# P2: instrumento muerto: control positivo = quitar Aqua sintetico y ver que evaluar() alarme.
import json, sys, importlib.util, collections
from pathlib import Path
from datetime import datetime, timedelta, timezone
BASE=Path("D:/vrp-trabajo/temporales/s213-audit/main/scripts/vigilar_plataformas.py")
spec=importlib.util.spec_from_file_location("vp",BASE); vp=importlib.util.module_from_spec(spec); sys.modules["vp"]=vp; spec.loader.exec_module(vp)
D=Path("D:/vrp-trabajo/temporales/s213-audit/vc/base_data")
regs=[];pas=[]
for v in vp.TIER_A:
    for r in json.load(open(D/f"{v}.json"))["records"]:
        s=r.get("sensor");t=r.get("datetime_utc")
        if s and t:
            dt=vp._utc(t); regs.append((s,dt))
            if s.startswith("MODIS"): pas.append((dt,s,v,r.get("solar_zenith_deg"),r.get("regimen",{}).get("origen"),r.get("product_version")))
print("records totales",len(regs),"ultimo record global",max(t for _,t in regs))
print("== pasadas MODIS desde 2026-11-28 (UTC; sza>90 = noche) ==")
por=collections.defaultdict(list)
for dt,s,v,sza,o,pv in sorted(pas):
    if dt>=datetime(2026,11,28,tzinfo=timezone.utc):
        por[(dt.strftime("%Y-%m-%d %H:%M"),s)].append((v,sza,pv))
for (t,s),l in sorted(por.items()):
    szas=[x[1] for x in l if x[1] is not None]
    print(t,s,"n_volc",len(l),"sza min/max",(min(szas),max(szas)) if szas else None, "pv",{x[2] for x in l})
ceses=vp.cargar_ceses()
for h in ["2026-12-06 09:08","2026-12-06 06:00","2026-12-05 12:00","2026-12-04 12:00","2026-12-03 12:00"]:
    v=vp.evaluar(regs,vp._utc(h),ceses)
    print("\nevaluar a",h,"->",v["estado"],"conteo MODIS",{k:v["conteo"][k] for k in ("MODIS_AQUA","MODIS_TERRA")},"ultimo",{k:v["ultimo_utc"][k] for k in ("MODIS_AQUA","MODIS_TERRA")},"alarmas",v["alarmas"],"confirmados",[c["plataforma"] for c in v["ceses_confirmados"]])
# control positivo: sin Aqua en la ventana
ahora=vp._utc("2026-12-06 09:08")
sin=[(s,t) for s,t in regs if not (s=="MODIS_AQUA" and t>ahora-timedelta(hours=72))]
v=vp.evaluar(sin,ahora,ceses); print("\nCONTROL +: sin Aqua en 72h ->",v["estado"],v["alarmas"])
# nocturnas por noche (sza>90) por UTC fecha
print("\n== Aqua: pasadas nocturnas (sza>90) y diurnas por fecha UTC, 11 Tier A ==")
c=collections.defaultdict(lambda:[0,0])
for dt,s,v_,sza,o,pv in pas:
    if s=="MODIS_AQUA" and dt>=datetime(2026,11,20,tzinfo=timezone.utc):
        c[dt.strftime("%Y-%m-%d")][0 if (sza or 0)>90 else 1]+=1
for k in sorted(c): print(k,"noche",c[k][0],"dia",c[k][1])
