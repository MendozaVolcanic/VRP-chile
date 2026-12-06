# s301_sensores.py (VA). Verificador de 301: ¿llegó Aqua de noche desde 2026-12-03? ¿qué ve el semáforo?
# P1: si Aqua nocturna estuviera rota, ¿lo vería? Sí: cuento records MODIS_AQUA con solar_zenith>90 por día UTC.
# P2: instrumento muerto: control positivo = Terra y VIIRS_NOAA20_750 sobre los mismos días (deben tener filas).
# Denominador: records en data/mirova_equivalent/<volcan>.json de e956bd923 (Tier A, 11). Ventana: 2026-11-01..2026-12-06.
import json, subprocess, collections, sys
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
TIER_A = ["Chaiten","Copahue","Isluga","Lascar","Lastarria","Llaima","NevadosDeChillan","PlanchonPeteroa","PuyehueCordonCaulle","Tupungatito","Villarrica"]
def cargar(v):
    out = subprocess.run(["git","-C",REPO,"show",f"e956bd923:data/mirova_equivalent/{v}.json"],capture_output=True,check=True).stdout
    return json.loads(out)["records"]
por_dia = collections.defaultdict(lambda: collections.Counter())   # (sensor,noche) -> dia -> n
ultimo = {}
for v in TIER_A:
    for r in cargar(v):
        d = r["datetime_utc"][:10]
        if d < "2026-11-01": continue
        szn = r.get("solar_zenith_deg")
        noche = szn is not None and szn > 90
        k = (r["sensor"], noche)
        por_dia[k][d] += 1
        ultimo[(v,)+k] = max(ultimo.get((v,)+k,""), r["datetime_utc"])
dias = sorted({d for c in por_dia.values() for d in c})
print("sensores/noche:", sorted({k for k in por_dia}))
print("\nrecords por dia UTC (suma de 11 Tier A), solo NOCHE (szn>90)")
sens = sorted({k[0] for k in por_dia})
print("dia        " + " ".join(s[:14].ljust(14) for s in sens))
for d in dias:
    print(d, " ".join(str(por_dia[(s,True)].get(d,0)).ljust(14) for s in sens))
print("\nULTIMO record nocturno por sensor y volcan")
for s in sens:
    xs = [ultimo.get((v,s,True),"-") for v in TIER_A]
    print(s, "min=",min(xs), "max=",max(xs))
