# v505: workflows activos de la base que pasan EARTHDATA_USERNAME/PASSWORD (par vencido) y cuantos tienen el guard de token vacio.
# P1: si el guard no existiera, ¿se vería? Sí: cuenta de guard por archivo. P2: control +: nrt.yml debe dar guard>=1 (se sabe que lo tiene, l.201).
import re,glob,os,yaml
W="D:/vrp-trabajo/temporales/s213-audit/main/.github/workflows/"
guard=re.compile(r'-z\s+"\$\{?EARTHDATA_TOKEN\}?"')
sin=[];con=[];tot=0
for f in sorted(glob.glob(W+"*.yml")):
    t=open(f,encoding="utf-8").read()
    if "EARTHDATA_USERNAME" not in t: continue
    tot+=1
    on=yaml.safe_load(t); on=on.get("on",on.get(True,{}))
    trig=list(on.keys()) if isinstance(on,dict) else on
    (con if guard.search(t) else sin).append((os.path.basename(f),trig))
print("workflows activos con USERNAME:",tot,"| con guard:",len(con),"| sin guard:",len(sin))
print("CON guard:");[print("  ",n,t) for n,t in con]
print("SIN guard:");[print("  ",n,t) for n,t in sin]
print("sin guard y con schedule o workflow_run:",[n for n,t in sin if "schedule" in t or "workflow_run" in t])
