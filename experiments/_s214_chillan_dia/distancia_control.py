# S214: control de la coincidencia de distancias. En las 3 pérdidas la celda decisiva de la vía queda a la misma
# distancia del cráter que la Distancia_km que MIROVA publicó (1,0; 2,24; 1,41 km). Por A107 una distancia escalar
# descarta pero no identifica: aquí se mide con qué frecuencia coincide en las pasadas en que MIROVA alertó, y con qué
# frecuencia coincidiría por azar con la distancia de cualquier celda del 5 x 5 del cráter.
# Pregunta (1): puede dar 0 de N. (2): compara la distancia de la celda decisiva (pos del cráter de la grilla, 1 km por
# celda) con la Distancia_km de la tabla de MIROVA de la misma pasada (±1 min), redondeadas a 0,01 km.
# Uso: python distancia_control.py <artefacto s214> <latest_consolidado.csv>
import csv
import json
import sys
from pathlib import Path

import numpy as np


def main(art, csvp):
    ref = {}
    for r in csv.DictReader(open(csvp, encoding="utf-8")):
        if r["Volcan"] == "Nevados de Chillan" and r["Sensor"] == "MODIS" and r["Tipo_Registro"] == "ALERTA_TERMICA":
            ref[r["Fecha_Satelite_UTC"][:16]] = float(r["Distancia_km"])
    meta = json.load(open(Path(art) / "s214_grillas.json", encoding="utf-8"))["pasadas"]
    n = iguales = 0
    for p in meta:
        v = next((x for x in p["versiones"] if x.get("estado") == "ok"), None)
        if v is None or p["dt"] not in ref:
            continue
        z = np.load(Path(art) / "grillas" / v["npz"])
        pc = z["pos_crater"]
        cd = v["A"]["celda_decisiva"]
        d = float(np.hypot(cd["fila"] - pc[0], cd["col"] - pc[1]))
        ok = abs(round(d, 2) - ref[p["dt"]]) < 0.015
        n += 1
        iguales += ok
        print(f"{p['dt']} {p['cat']:11s} celda decisiva a {d:.2f} km | MIROVA {ref[p['dt']]:.2f} km | igual={ok}")
    print(f"coinciden {iguales} de {n} pasadas con alerta de MIROVA")
    dist5 = sorted({round(float(np.hypot(i, j)), 2) for i in range(-2, 3) for j in range(-2, 3)})
    print(f"distancias posibles en el 5x5 del cráter: {dist5}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
