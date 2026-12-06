"""M5 (auditoría S213, frente F): qué falta para la etapa 2 de los 87 (ranking de riesgo SERNAGEOMIN 2023).

Insumo: D:/vrp-trabajo/temporales/s207/v87/ranking2023.json (texto de la tabla del ranking, sacado en S207; no lo
re-extraje del PDF: es un insumo heredado y lo digo) y volcanoes.yaml de main e956bd923.

Para cada sistema del ranking: el volcán más cercano de volcanoes.yaml y su distancia. Un sistema está «vigilado» si hay
una entrada activa a 5 km o menos. Para los que faltan: categoría, si es antártico (lat < -60), de Isla de Pascua
(lon < -100), campo o grupo (nombre con Grupo, Campo, Campos, Pali-Aike, etc.), si cae dentro de la grilla de 50 km
(±25 km) de un volcán ya vigilado (choque de vecindad) y si su nombre se repite en un display_name ya usado (choque de
nombre). Además lista las entradas de volcanoes.yaml cuyo display_name junta dos sistemas que el ranking separa.

Pregunta 1: si faltara un volcán o un choque, ¿se vería? Sí: cada sistema sale con su clase. Control positivo: Hornopirén
(13,3 km de Yate-Hornopirén) tiene que salir «cerca de otro» y con choque de nombre.
Pregunta 2: instrumento muerto = 0 filas leídas; la cuenta sale arriba.
"""
import io
import json
import math
import sys
from pathlib import Path

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
rk = json.loads(Path("D:/vrp-trabajo/temporales/s207/v87/ranking2023.json").read_text(encoding="utf-8"))
volc = yaml.safe_load(Path("D:/vrp-trabajo/temporales/s213-audit/main/volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]
print(f"filas del ranking: {len(rk)}; entradas de volcanoes.yaml: {len(volc)} ({sum(1 for v in volc if v.get('active'))} activas)")


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    x = dl * math.cos((p1 + p2) / 2)
    return 6371.0 * math.hypot(x, p2 - p1)


def caja_km(a, b):
    """|dx|, |dy| aproximados en km (para el criterio de grilla de ±25 km)."""
    dy = (b[0] - a[0]) * 111.2
    dx = (b[1] - a[1]) * 111.2 * math.cos(math.radians((a[0] + b[0]) / 2))
    return abs(dx), abs(dy)


CAMPO = ("grupo", "campo", "campos", "pali", "monogen", "volcanes de", "cayutué", "caburga", "aysén")
vig, faltan = [], []
uso_entrada = {}
for f in rk:
    p = (f["lat"], f["lon"])
    cands = sorted(((km(p, (v["lat"], v["lon"])), v) for v in volc), key=lambda t: t[0])
    d, v = cands[0]
    if d <= 5 and v.get("active"):
        vig.append((f, v, d))
        uso_entrada.setdefault(v["name"], []).append(f["nombre"])
    else:
        faltan.append((f, cands))
print(f"vigilados (entrada activa a <= 5 km): {len(vig)}; faltan: {len(faltan)}")
print("\nentradas de volcanoes.yaml que cubren más de un sistema del ranking:",
      {k: x for k, x in uso_entrada.items() if len(x) > 1} or "ninguna")

print("\nlos que faltan, por categoría:")
clases = {}
for f, cands in sorted(faltan, key=lambda t: t[0]["posicion"]):
    p = (f["lat"], f["lon"])
    n = f["nombre"].lower()
    tags = []
    if f["lat"] < -60:
        tags.append("ANTARTICA")
    if f["lon"] < -100:
        tags.append("ISLA_DE_PASCUA")
    if any(c in n for c in CAMPO):
        tags.append("CAMPO_O_GRUPO")
    vecinos = []
    for d, v in cands:
        if not v.get("active"):
            continue
        dx, dy = caja_km(p, (v["lat"], v["lon"]))
        if dx <= 25 and dy <= 25:
            vecinos.append(f"{v['name']} {d:.1f} km")
    if vecinos:
        tags.append("DENTRO_DE_GRILLA_DE: " + ", ".join(vecinos))
    inact = [f"{v['name']} {d:.1f} km (inactivo)" for d, v in cands if d <= 5 and not v.get("active")]
    if inact:
        tags.append("ENTRADA_INACTIVA: " + ", ".join(inact))
    palabras = [w for w in n.replace("-", " ").split() if len(w) > 3 and w not in ("volcán", "volcan", "grupo", "cerro", "nevado", "nevados", "monte")]
    choque = [v["display_name"] for v in volc if any(w in str(v.get("display_name", "")).lower() for w in palabras)]
    if choque:
        tags.append("NOMBRE_YA_USADO: " + ", ".join(choque))
    for t in tags:
        clases[t.split(":")[0]] = clases.get(t.split(":")[0], 0) + 1
    print(f"  {f['posicion']:>2} c{f['categoria']} {f['nombre']} ({f['lat']}, {f['lon']}); más cercano "
          f"{cands[0][1]['name']} {cands[0][0]:.1f} km; {'; '.join(tags) or 'continental, sin choque'}")
print("\nresumen de marcas entre los que faltan:", clases)
por_cat = {}
for f, _ in faltan:
    por_cat[f["categoria"]] = por_cat.get(f["categoria"], 0) + 1
print("faltan por categoría:", dict(sorted(por_cat.items())))
print("\nentradas activas de volcanoes.yaml que no están en el ranking (a más de 5 km de todo sistema):")
for v in volc:
    if not v.get("active"):
        continue
    d = min(km((v["lat"], v["lon"]), (f["lat"], f["lon"])) for f in rk)
    if d > 5:
        print(f"  {v['name']} ({v.get('display_name')}): {d:.1f} km del sistema más cercano")
