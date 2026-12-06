"""M06. Hasta cuando llega la referencia de MIROVA que lee el tablero (data/mirova/<v>.json) y cuantas de nuestras
publicaciones quedan DESPUES de ese corte, donde el tablero dice «sin publicacion de MIROVA en esta pasada» sin saberlo.
Fuente: e956bd923 y, para el estado vivo, el sitio publicado (curl, hora anotada). Denominador: publicaciones nuestras
(predicado de index ejecutado por node en m04, aqui aproximado por vrp>0 summit; se declara) en los 11 volcanes.
Pregunta 1: si la referencia estuviera atrasada, la fila con fecha maxima lo muestra. Pregunta 2: si el archivo no se leyera,
el conteo de filas seria 0 y se imprime. Control positivo: la fila mas vieja debe ser anterior a la mas nueva.
"""
import json, subprocess, sys, io, urllib.request, datetime as dt
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
VOLS = ["Isluga","Lascar","Lastarria","Tupungatito","PlanchonPeteroa","NevadosDeChillan","Copahue","Llaima","Villarrica","PuyehueCordonCaulle","Chaiten"]
def filas(d):
    return d if isinstance(d, list) else (d.get("records") or d.get("data") or [])
print("hora local de la medicion UTC:", dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M"))
for fuente in ("base", "vivo"):
    print("==", fuente)
    for v in VOLS:
        if fuente == "base":
            raw = subprocess.run(["git", "-C", REPO, "show", "e956bd923:data/mirova/" + v + ".json"], capture_output=True).stdout
        else:
            raw = urllib.request.urlopen("https://mendozavolcanic.github.io/VRP-chile/data/mirova/" + v + ".json", timeout=60).read()
        d = json.loads(raw)
        fs = filas(d)
        ts = sorted(str(f.get("datetime_utc")) for f in fs if f.get("datetime_utc"))
        porsensor = {}
        for f in fs:
            s = str(f.get("sensor") or f.get("Sensor")); t = str(f.get("datetime_utc"))
            if t > porsensor.get(s, ""): porsensor[s] = t
        meta = {k: d[k] for k in d if k not in ("records", "data")} if isinstance(d, dict) else {}
        print(v, "filas", len(fs), "min", ts[0] if ts else None, "max", ts[-1] if ts else None, "| por sensor:", {k: x[5:16] for k, x in porsensor.items()}, "| meta:", json.dumps(meta)[:200])
