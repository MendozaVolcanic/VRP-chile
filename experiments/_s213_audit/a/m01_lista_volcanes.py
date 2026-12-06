"""M01. Lista de volcanes del tablero contra volcanoes.yaml y data/sombra_34 (base e956bd923).
Pregunta 1 (si estuviera roto, lo veria?): si; compara nombre a nombre, coordenada a coordenada y orden de latitud.
Pregunta 2 (instrumento muerto?): imprime los conteos de cada fuente; un 0 en cualquier conteo es instrumento muerto.
Control positivo: se inyecta un volcan falso fuera de orden y debe aparecer en la lista de desorden.
"""
import json, re, subprocess, sys, io, yaml, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
MAIN = "D:/vrp-trabajo/temporales/s213-audit/main/"
html = open(MAIN + "frontend/index.html", encoding="utf-8").read()
i = html.index("const VOLCANOES_ALL = [")
j = html.index("\n];", i)
arr = html[i + len("const VOLCANOES_ALL = "): j + 3]
js = "const A=" + arr + ";\nconsole.log(JSON.stringify(A));"
open("D:/vrp-trabajo/temporales/s213-audit/a/m01_tmp.js", "w", encoding="utf-8").write(js)
out = subprocess.run(["node", "D:/vrp-trabajo/temporales/s213-audit/a/m01_tmp.js"], capture_output=True, text=True, encoding="utf-8")
A = json.loads(out.stdout)
print("VOLCANOES_ALL entradas:", len(A))
y = yaml.safe_load(open(MAIN + "volcanoes.yaml", encoding="utf-8"))
vols = y["volcanoes"] if isinstance(y, dict) and "volcanoes" in y else y
ymap = {}
for v in vols:
    ymap[v["name"]] = v
print("volcanoes.yaml entradas:", len(ymap))
sombra = subprocess.run(["git", "-C", "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile", "ls-tree", "--name-only", "e956bd923", "data/sombra_34/"], capture_output=True, text=True).stdout.split()
sombra = [s.split("/")[-1][:-5] for s in sombra if s.endswith(".json")]
print("data/sombra_34 archivos:", len(sombra))
names = [a["name"] for a in A]
shown = [a for a in A if a["name"] not in ("OlcaParuma", "Putana")]
print("mostrados (sin OlcaParuma, Putana):", len(shown), " con hasMirova:", sum(1 for a in shown if a.get("hasMirova")))
print("duplicados en la lista:", [n for n in set(names) if names.count(n) > 1])
print("sombra sin tarjeta:", sorted(set(sombra) - set(names)))
print("tarjeta no-MIROVA sin archivo de sombra:", sorted(n["name"] for n in shown if not n.get("hasMirova") and n["name"] not in sombra))
print("en tablero y no en yaml:", sorted(set(names) - set(ymap)))
print("activos del yaml no en tablero:", sorted(k for k, v in ymap.items() if v.get("active", True) and k not in names))
def desorden(lst):
    bad = []
    for a, b in zip(lst, lst[1:]):
        if b["lat"] > a["lat"] + 1e-9:
            bad.append((a["name"], a["lat"], b["name"], b["lat"]))
    return bad
print("pares fuera de orden norte a sur (lat sube):")
for b in desorden(shown):
    print("   ", b)
ctrl = shown[:3] + [{"name": "CONTROL", "lat": -10.0}] + shown[3:]
print("control positivo, pares fuera de orden con un falso a -10:", len(desorden(ctrl)) - len(desorden(shown)), "(debe ser >=1)")
def hav(a, b, c, d):
    R = 6371.0; r = math.pi / 180
    x = math.sin((c - a) * r / 2) ** 2 + math.cos(a * r) * math.cos(c * r) * math.sin((d - b) * r / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))
print("coordenadas tablero vs yaml (km), > 0.5 km:")
for a in A:
    v = ymap.get(a["name"])
    if not v: continue
    d = hav(a["lat"], a["lon"], v["lat"], v["lon"])
    if d > 0.5:
        print("   ", a["name"], round(d, 2), "km", (a["lat"], a["lon"]), (v["lat"], v["lon"]))
print("inner_radius tablero vs yaml (11):")
for a in A:
    v = ymap.get(a["name"])
    if a.get("hasMirova") and v:
        if a.get("inner_radius_km") != v.get("inner_radius_km"):
            print("   DIFIERE", a["name"], a.get("inner_radius_km"), v.get("inner_radius_km"))
print("display con acentos / nombres cercanos:")
for a in shown:
    print("   ", round(a["lat"], 3), a["name"], "|", a["display"], "|", a.get("region"))
