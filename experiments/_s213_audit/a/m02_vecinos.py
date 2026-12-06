"""M02. Pares de volcanes del tablero cuyas cumbres (inner) o grillas se superponen (base e956bd923).
Pregunta 1: si dos volcanes compartieran cumbre, la distancia < suma de radios lo muestra. Pregunta 2: imprime el total de pares
evaluados (53*52/2=1378); 0 pares evaluados = instrumento muerto. Control positivo: Lascar contra si mismo desplazado 1 km.
"""
import json, subprocess, sys, io, math, yaml
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
A = json.loads(subprocess.run(["node", "D:/vrp-trabajo/temporales/s213-audit/a/m01_tmp.js"], capture_output=True, text=True, encoding="utf-8").stdout)
A = [a for a in A if a["name"] not in ("OlcaParuma", "Putana")]
y = yaml.safe_load(open("D:/vrp-trabajo/temporales/s213-audit/main/volcanoes.yaml", encoding="utf-8"))
vols = {v["name"]: v for v in (y["volcanoes"] if isinstance(y, dict) else y)}
def hav(a, b, c, d):
    R = 6371.0; r = math.pi / 180
    x = math.sin((c - a) * r / 2) ** 2 + math.cos(a * r) * math.cos(c * r) * math.sin((d - b) * r / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))
for a in A:
    a["inner"] = a.get("inner_radius_km", 5)
n = 0; rows = []
for i in range(len(A)):
    for j in range(i + 1, len(A)):
        n += 1
        a, b = A[i], A[j]
        d = hav(a["lat"], a["lon"], b["lat"], b["lon"])
        if d < 25.5:
            rows.append((round(d, 1), a["name"], a["inner"], b["name"], b["inner"], "CUMBRES SE TOCAN" if d < a["inner"] + b["inner"] else ""))
print("pares evaluados:", n)
print("pares a menos de 25,5 km (uno cae dentro del radio de 25 km del otro):", len(rows))
for r in sorted(rows): print("   ", r)
print("radio de proceso en yaml de los nuevos y vecinos:")
for k in ["YateHornopiren", "Hornopiren", "ApagadoHualaihue", "CorcovadoYanteles", "Yanteles", "Lonquimay", "Tolhuaca", "Socompa", "Maipo", "Fui", "Lanin", "Lautaro", "Reclus", "MonteBurney", "PuntiagudoCordonCenizos", "SanJose"]:
    v = vols.get(k, {})
    print("   ", k, {kk: v.get(kk) for kk in ("lat", "lon", "radius_km", "inner_radius_km", "active", "mirova_monitored", "display_name", "name_display")})
lc = [x for x in A if x["name"] == "Lascar"][0]
print("control positivo Lascar vs Lascar+0.009 lat (1 km):", round(hav(lc["lat"], lc["lon"], lc["lat"] + 0.009, lc["lon"]), 2), "km")
