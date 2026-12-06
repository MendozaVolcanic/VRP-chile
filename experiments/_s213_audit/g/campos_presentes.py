"""Pregunta 2 del instrumento para magnitudes_en_records.py: ¿los ceros de «fondo perdido en parte» son «no hay» o «no
medí»? Cuenta, por sensor, los records de la vía con alertados que traen el campo alertados_sin_fondo entero, y desde
cuándo. Además: fracción diurna (dayflag 1) de los records con alertados, y del borde 0 < vrp <= 0,05 MW en VIIRS 375.
Uso: python campos_presentes.py <repo> <commit>"""
import io, json, subprocess, sys
from collections import defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit = sys.argv[1], sys.argv[2]
def git(*a): return subprocess.run(["git","-C",repo,*a],capture_output=True,check=True).stdout
arch=[l.split("\t")[1] for l in git("ls-tree",commit,"data/mirova_equivalent/").decode().splitlines() if l.endswith(".json")]
fam=lambda s:"MODIS" if s.startswith("MODIS") else ("VIIRS750" if s.endswith("_750") else "VIIRS375")
c=defaultdict(lambda: defaultdict(int)); primero={}
for a in arch:
    for r in json.loads(git("show",f"{commit}:{a}"))["records"]:
        if r.get("via_codigo_mirova") is not True: continue
        f=fam(str(r.get("sensor"))); d=r.get("diag_codigo_mirova") or {}; n=r.get("n_anomalous_pixels") or 0
        if n>0:
            c[f]["con_alertados"]+=1
            if isinstance(d.get("alertados_sin_fondo"),int):
                c[f]["con_campo_sin_fondo"]+=1
                if d["alertados_sin_fondo"]>0: c[f]["sin_fondo_mayor_0"]+=1
            else:
                c[f]["sin_campo"]+=1; t=r.get("datetime_utc"); primero[f]=max(primero.get(f,""),t or "")
            c[f][f"dayflag_{d.get('dayflag')}"]+=1
            v=r.get("vrp_mw") or 0
            if f=="VIIRS375" and 0<v<=0.05+1e-9: c[f][f"borde005_dayflag_{d.get('dayflag')}"]+=1
print(json.dumps({k:dict(v) for k,v in c.items()},indent=1)); print("ultimo record SIN el campo, por sensor:",primero)
