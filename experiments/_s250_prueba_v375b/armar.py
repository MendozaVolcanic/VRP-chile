"""Arma objetivos.json. Sólo mira la tabla de MIROVA y las listas de las cohortes: ninguna potencia nuestra.
Uso: python armar.py TABLA.csv OBJETIVOS_S247.json"""
import collections as C
import csv
import datetime as dt
import json
import random
import sys
from pathlib import Path

A = Path(__file__).resolve().parent
sys.path[:0] = [str(A.parents[1] / "scripts"), str(A.parents[1]), str(A.parent / "_s249_prueba_v375")]
import armar_objetivos as S9  # noqa: E402

TRES = ("Chaiten", "Copahue", "PuyehueCordonCaulle")
SEMILLA, NOCHES, DIAS = 250, 340, 110


def main():
    azar = random.Random(SEMILLA)
    ya = {(o["volcan"], o["hora_utc"][:16]) for o in json.load(open(sys.argv[2], encoding="utf-8")) if o["banda"] == "VIIRS375"}
    out = []
    for o in json.loads((A.parent / "_s249_prueba_v375" / "objetivos.json").read_text(encoding="utf-8")):
        if "NOAA" not in o["sensor"]:
            continue
        if o["grupo"] == "A" and o["estrato"] == "calor" and (o["luz"] == "dia" or o["volcan"] in TRES):
            out.append(o)
        elif o["grupo"] == "B" and o["volcan"] in TRES and o["mirova_mw"] > 0:
            out.append(o)
    # quietas: horas en que MIROVA dejó en 0 a los tres volcanes (un gránulo sirve para los tres)
    H, calor750, todas = C.defaultdict(dict), C.Counter(), C.defaultdict(list)
    for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
        h, w, v = r["Fecha_Satelite_UTC"], float(r["VRP_MW"]), S9.NOM.get(r["Volcan"], r["Volcan"])
        if h < S9.DESDE or h[17:] not in ("01", "02"):
            continue
        if r["Sensor"] == "VIIRS" and w > 0:
            calor750[h] += 1
        if r["Sensor"] == "VIIRS375":
            todas[h].append(w)
            if v in TRES:
                H[h][v] = w
    pob = {}
    for l, tope in (("noche", NOCHES), ("dia", DIAS)):
        # cada hora aporta los volcanes que MIROVA dejó en 0 y que no se han usado; primero al azar las horas que sirven para más volcanes (menos bajadas)
        q = {h: [v for v in TRES if H[h].get(v) == 0 and (v, h[:16]) not in ya] for h in sorted(H)
             if not (calor750[h] and not any(todas[h])) and all(S9.luz(v, dt.datetime.fromisoformat(h)) == l for v in TRES)}
        pob[l] = {v: sum(v in x for x in q.values()) for v in TRES}
        van, orden = C.Counter(), sorted((h for h in q if q[h]), key=lambda h: (-len(q[h]), azar.random()))
        for h in orden:
            s, p = S9.SEG[h[17:]]
            usa = [v for v in q[h] if van[v] < tope]
            van.update(usa)
            out += [dict(grupo="A", volcan=v, sensor=s, producto=p, hora_utc=h[:16], luz=l, estrato="quieta", mirova_mw=0.0, dist_km=0.0, mirova_sin_375=False) for v in usa]
    for i, o in enumerate(out):
        o["id_s249"], o["id"] = o.get("id"), i
    (A / "objetivos.json").write_text("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n]\n", encoding="utf-8")
    c = C.Counter((o["grupo"], o["estrato"], o["luz"], o["volcan"] if o["volcan"] in TRES else "otros") for o in out)
    t = "\n".join([f"objetivos {len(out)}, granulos {len({(o['producto'], o['hora_utc']) for o in out})}, horas quietas disponibles {pob}"] + [f"{' '.join(k)}: {n}" for k, n in sorted(c.items())]) + "\n"
    (A / "conteos.txt").write_text(t, encoding="utf-8")
    print(t)


main()
