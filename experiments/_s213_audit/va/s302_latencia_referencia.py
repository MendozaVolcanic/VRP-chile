# s302_latencia_referencia.py (VA). Cuanto despues de la pasada aparece la fila en la referencia (Fecha_Proceso_UTC - Fecha_Satelite_UTC).
# P1: si el hallazgo fuera falso (la referencia llega junto con la pasada) la mediana seria ~0; mide el retraso real.
# P2: instrumento: columnas leidas del CSV de e956bd923; control: filas con retraso negativo o nulo se cuentan aparte.
# Denominador: filas de latest_consolidado.csv (copia del repo en la base) con Fecha_Satelite_UTC entre 2026-11-06 y 2026-12-06, todas las clasificaciones.
import csv, statistics, collections
from datetime import datetime
rows=list(csv.DictReader(open(r"D:/vrp-trabajo/temporales/s213-audit/main/latest_consolidado.csv",encoding="utf-8")))
f="%Y-%m-%d %H:%M:%S"
lags=collections.defaultdict(list); malos=0; tot=0
for r in rows:
    s=r["Fecha_Satelite_UTC"]
    if not ("2026-11-06" <= s[:10] <= "2026-12-06"): continue
    try:
        t0=datetime.strptime(s,f); t1=datetime.strptime(r["Fecha_Proceso_UTC"].replace("T"," ").replace("Z",""),f)
    except Exception: malos+=1; continue
    tot+=1
    lags[r["Sensor"]].append((t1-t0).total_seconds()/3600)
print("filas con fecha en ventana y parseables:", tot, "no parseables:", malos)
for k,v in sorted(lags.items()):
    v=sorted(v); n=len(v)
    print(f"{k:10s} n={n:5d} mediana={statistics.median(v):.2f} h  p25={v[n//4]:.2f}  p75={v[3*n//4]:.2f}  p90={v[int(n*.9)]:.2f}  max={v[-1]:.2f}  <1h={sum(x<1 for x in v)/n:.0%}  <2h={sum(x<2 for x in v)/n:.0%}")
