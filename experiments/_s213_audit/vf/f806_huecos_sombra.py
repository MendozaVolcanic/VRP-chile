"""VF F-806: huecos (dia UTC x familia de sensor) en la sombra de los 32 antiguos, 2026-11-03..2026-12-04, y recuperacion tardia.
P1: si el barrido no cubriera la sombra y hubiera dias perdidos, habria celdas (volcan, dia, familia) vacias que ya no se recuperan;
    el control positivo es que MODIS (Terra cesa 1-dic, Aqua con huecos 4-5 dic) muestre celdas vacias reales.
P2: si el script no leyera, el total de celdas seria 0 (se imprime).
Denominador: 32 volcanes antiguos (matriz S190) x 32 dias (11-03..12-04) x 3 familias = 3072 celdas; fuente: 42 JSON de e956bd923.
'Dia perdido' = celda vacia cuyo dia ya salio de la ventana de 8 dias respecto de la base (dia < 2026-11-28).
Tambien: demora first_processed_utc - datetime_utc (>8 dias = recuperado fuera de ventana; solo los records con first_processed_utc)."""
import json, sys, collections
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
D = Path("D:/vrp-trabajo/temporales/s213-audit/vf/sombra_e956")
NUEVOS = {"Socompa","Maipo","Fui","PuntiagudoCordonCenizos","Hornopiren","ApagadoHualaihue","Yanteles","Lautaro","Reclus","MonteBurney"}
def u(t):
    t = datetime.fromisoformat(str(t).replace("Z","+00:00")); return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
def fam(s): return "MODIS" if "MODIS" in s else ("V750" if s.endswith("_750") else "V375")
d0, d1 = date(2026,11,3), date(2026,12,4)
dias = [d0 + timedelta(i) for i in range((d1-d0).days+1)]
hay = collections.defaultdict(set); tarde = []
vol = [p.stem for p in sorted(D.glob("*.json")) if p.stem not in NUEVOS]
for v in vol:
    for r in json.load(open(D/f"{v}.json", encoding="utf-8"))["records"]:
        if r.get("via_codigo_mirova") is True and (r.get("regimen") or {}).get("perfil") == "sombra_34":
            hay[v].add((r["datetime_utc"][:10], fam(r["sensor"])))
            if r.get("first_processed_utc"):
                tarde.append(((u(r["first_processed_utc"]) - u(r["datetime_utc"])).total_seconds()/86400, v, r["datetime_utc"], r["sensor"]))
print("volcanes antiguos:", len(vol), "| dias:", len(dias), "| celdas:", len(vol)*len(dias)*3)
vac = collections.defaultdict(list)
for v in vol:
    for dd in dias:
        for f in ("V750","V375","MODIS"):
            if (dd.isoformat(), f) not in hay[v]: vac[(dd, f)].append(v)
print("\nceldas vacias por (dia, familia) con >=1 volcan sin pasada; n_volcanos_vacios:")
tot = {"V750":0,"V375":0,"MODIS":0}
for (dd, f), vs in sorted(vac.items()):
    tot[f] += len(vs)
    if f != "MODIS" or len(vs) < len(vol):   # MODIS dia completo vacio se resume abajo
        print(f"  {dd} {f:5s} {len(vs):2d}/{len(vol)}" + (" " + ",".join(vs[:4]) if len(vs) <= 4 else ""))
print("\ncelda vacia total por familia (volcan-dia):", tot)
mod_vacio_total = sorted(dd.isoformat() for (dd, f), vs in vac.items() if f == "MODIS" and len(vs) == len(vol))
print("dias con MODIS vacio en los", len(vol), "volcanes:", mod_vacio_total)
fuera = sorted((dd.isoformat(), f, len(vs)) for (dd, f), vs in vac.items() if dd < date(2026,11,28) and f != "MODIS" and len(vs) < len(vol))
print("celdas VIIRS vacias parciales (no todos los volcanes) con dia fuera de la ventana de 8 dias (< 2026-11-28):", len(fuera), fuera[:10])
viirs_total_vacio = sorted((dd.isoformat(), f) for (dd, f), vs in vac.items() if f != "MODIS" and len(vs) == len(vol))
print("dias-familia VIIRS vacios en los 32 a la vez:", viirs_total_vacio)
tarde.sort(reverse=True)
print("\nrecords con first_processed_utc:", len(tarde), "| demora (dias) max:", round(tarde[0][0],2), tarde[0][1:], "| >7:", sum(1 for t in tarde if t[0] > 7), "| >8:", sum(1 for t in tarde if t[0] > 8))
