# v502: latencia de la alarma si Aqua muere. Simula la muerte de Aqua tras cada pasada real de los ultimos 40 dias
# (se borran los records de Aqua posteriores a esa pasada) y corre evaluar() a las 12:00 UTC de cada dia (cron diario
# de nrt-healthcheck.yml) hasta que salga la alarma. Mide horas entre ultimo record de Aqua y la alarma.
# P1: si la regla estuviera rota (ventana nula), esto veria alarma inmediata o nunca. P2: control + = el mismo calculo
# con Terra (cese confirmado, no alarma) y con ventana 0 (alarma al primer ciclo).
import json,sys,importlib.util,statistics
from pathlib import Path
from datetime import datetime,timedelta,timezone
spec=importlib.util.spec_from_file_location("vp","D:/vrp-trabajo/temporales/s213-audit/main/scripts/vigilar_plataformas.py");vp=importlib.util.module_from_spec(spec);sys.modules["vp"]=vp;spec.loader.exec_module(vp)
D=Path("D:/vrp-trabajo/temporales/s213-audit/vc/base_data")
regs=[]
for v in vp.TIER_A:
    for r in json.load(open(D/f"{v}.json"))["records"]:
        s,t=r.get("sensor"),r.get("datetime_utc")
        if s and t: regs.append((s,vp._utc(t)))
ceses=vp.cargar_ceses()
aq=sorted({t for s,t in regs if s=="MODIS_AQUA"})
cand=[t for t in aq if t>=datetime(2026,10,25,tzinfo=timezone.utc) and t<=datetime(2026,11,25,tzinfo=timezone.utc)]
res=[]
for T in cand:
    sim=[(s,t) for s,t in regs if not (s=="MODIS_AQUA" and t>T)]
    c=T.replace(hour=12,minute=0)
    if c<=T: c+=timedelta(days=1)
    for k in range(10):
        v=vp.evaluar(sim,c,ceses)
        if any(a["plataforma"]=="Aqua" for a in v["alarmas"]): res.append(((c-T).total_seconds()/3600,T,c)); break
        c+=timedelta(days=1)
    else: res.append((None,T,None))
hs=[h for h,_,_ in res if h is not None]
print("pasadas simuladas",len(cand),"con alarma",len(hs),"sin alarma en 10 dias",len(cand)-len(hs))
print("latencia ultimo-record->alarma (h): min %.1f mediana %.1f max %.1f"%(min(hs),statistics.median(hs),max(hs)))
print("ejemplos:");[print(" ",T,"->",c,round(h,1)) for h,T,c in res[:3]+res[-3:]]
# control: limite exacto: ultimo record a las 12:00 y ahora=+72h: no alarma?; +72h+1min alarma?
T=datetime(2026,11,20,8,0,tzinfo=timezone.utc)
base=[("MODIS_TERRA",T),("VIIRS_NOAA20",T+timedelta(hours=80)),("MODIS_AQUA",T)]
for dh in (71,72,72.02):
    v=vp.evaluar(base+[("VIIRS_NOAA21",T+timedelta(hours=dh))],T+timedelta(hours=dh),[]); print("control sintetico: ahora=T+%sh -> estado %s alarmas %s"%(dh,v["estado"],[a["plataforma"] for a in v["alarmas"]]))
