"""M4 (auditoría S213, frente F): grillas y vecinos de los 42 volcanes de la sombra, recalculados aparte.

Qué mide, con la instantánea de main e956bd923 (D:/vrp-trabajo/temporales/s213-audit/main):
  1. Que (X0, Y0) de pipeline/grillas_mirova.yaml sea el UTM del lat/lon de volcanoes.yaml en la zona declarada, y que
     la zona sea la de la longitud (regla de los 34). Error en metros.
  2. Vecinos: todo volcán de volcanoes.yaml (activo o no, de los 11 o de la sombra) cuyo punto cae dentro de la grilla
     de 50 km (centros X0 ± 25 km) de un volcán de la sombra; se compara con experiments/_s172_sombra34/vecinos.yaml.
  3. Pares a menos de 15 km y nombres que se repiten dentro de otro nombre (choque de nombre).

Pregunta 1: si una grilla estuviera corrida o un vecino faltara, ¿se vería? Sí: el error en metros y la diferencia de
conjuntos salen por volcán. Control positivo: se corre también sobre una grilla corrida 1 km a propósito.
Pregunta 2: si el instrumento estuviera muerto, la cuenta de grillas leídas y de pares comparados sale en 0.
"""
import io
import math
import sys
from pathlib import Path

import yaml
from pyproj import Transformer

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
MAIN = Path("D:/vrp-trabajo/temporales/s213-audit/main")
REPO_EXP = Path(sys.argv[1])   # vecinos.yaml de e956bd923 (lo extrae el comando del informe)

volc = {v["name"]: v for v in yaml.safe_load((MAIN / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
grillas = yaml.safe_load((MAIN / "pipeline/grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"]
wf = yaml.safe_load((MAIN / ".github/workflows/sombra-34.yml").read_text(encoding="utf-8"))
matriz = wf["jobs"]["process"]["strategy"]["matrix"]["volcano"]
vec_yaml = yaml.safe_load(REPO_EXP.read_text(encoding="utf-8"))["volcanes"]

print(f"volcanes en volcanoes.yaml: {len(volc)}; grillas: {len(grillas)}; matriz de la sombra: {len(matriz)}")
faltan = [v for v in matriz if v not in grillas]
print("en la matriz sin grilla:", faltan or "ninguno")
sin_yaml = [v for v in matriz if v not in volc]
print("en la matriz sin entrada en volcanoes.yaml:", sin_yaml or "ninguno")

_tr = {}


def tr(epsg):
    if epsg not in _tr:
        _tr[epsg] = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return _tr[epsg]


def zona(lon):
    return int((lon + 180) // 6) + 1


print("\n1. (X0, Y0) contra el UTM del lat/lon de volcanoes.yaml")
for v in matriz:
    g, y = grillas[v], volc[v]
    x, yy = tr(g["epsg"]).transform(y["lon"], y["lat"])
    err = math.hypot(x - g["x0"], yy - g["y0"])
    z = zona(y["lon"])
    zdecl = g["epsg"] - 32700
    marca = "" if err < 5 and z == zdecl else "   <-- revisar"
    print(f"  {v}: error {err:.1f} m; zona por longitud {z}, declarada {zdecl}; centro "
          f"{g['centro_lat']},{g['centro_lon']} contra yaml {y['lat']},{y['lon']}{marca}")
# control positivo
g = dict(grillas["Antuco"])
g["x0"] += 1000
x, yy = tr(g["epsg"]).transform(volc["Antuco"]["lon"], volc["Antuco"]["lat"])
print(f"  CONTROL positivo (Antuco corrido 1 km): error {math.hypot(x - g['x0'], yy - g['y0']):.1f} m")

print("\n2. vecinos dentro de la grilla (|dx| y |dy| <= 25 km en la UTM del volcán)")
pares = 0
dif = 0
for v in matriz:
    g = grillas[v]
    calc = {}
    for w, yw in volc.items():
        if w == v:
            continue
        x, yy = tr(g["epsg"]).transform(yw["lon"], yw["lat"])
        dx, dy = x - g["x0"], yy - g["y0"]
        pares += 1
        if abs(dx) <= 25000 and abs(dy) <= 25000:
            calc[w] = (round(math.hypot(dx, dy) / 1000, 1), yw.get("active"))
    decl = {x["vecino"] for x in (vec_yaml.get(v) or [])}
    falta = sorted(set(calc) - decl)
    sobra = sorted(decl - set(calc))
    if calc or decl:
        print(f"  {v}: calculados {calc}; en vecinos.yaml {sorted(decl)}"
              + (f"; FALTAN {falta}" if falta else "") + (f"; SOBRAN {sobra}" if sobra else ""))
    dif += len(falta) + len(sobra)
print(f"pares comparados: {pares}; diferencias contra vecinos.yaml: {dif}")

print("\n3. pares a menos de 15 km y choques de nombre (todo volcanoes.yaml)")
nombres = list(volc)
geod_km = lambda a, b: 6371.0 * 2 * math.asin(math.sqrt(
    math.sin(math.radians(b["lat"] - a["lat"]) / 2) ** 2 + math.cos(math.radians(a["lat"])) *
    math.cos(math.radians(b["lat"])) * math.sin(math.radians(b["lon"] - a["lon"]) / 2) ** 2))
for i, a in enumerate(nombres):
    for b in nombres[i + 1:]:
        d = geod_km(volc[a], volc[b])
        if d < 15:
            print(f"  cerca: {a} ({volc[a].get('display_name')}) y {b} ({volc[b].get('display_name')}): {d:.1f} km")
        da, db = str(volc[a].get("display_name") or a).lower(), str(volc[b].get("display_name") or b).lower()
        for x, y in ((da, db), (db, da)):
            partes = [p for p in x.replace("-", " ").replace(" o ", " ").split() if len(p) > 3]
            if any(p in y for p in partes):
                print(f"  nombre: «{volc[a].get('display_name')}» y «{volc[b].get('display_name')}» comparten "
                      f"{[p for p in partes if p in y]} ({d:.1f} km)")
                break
