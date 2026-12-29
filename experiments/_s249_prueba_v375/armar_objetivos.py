"""Arma objetivos.json. Usa sólo la tabla de MIROVA, su archivo público (OSF) y la hora de nuestras pasadas: ninguna potencia nuestra.
Uso: python armar_objetivos.py TABLA.csv OSF.csv OBJETIVOS_S247.json CARPETA_RECORDS SATURADAS.json"""
import collections as C
import csv
import datetime as dt
import hashlib
import json
import random
import sys
from pathlib import Path

import pandas as pd
import yaml

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI.parents[1] / "scripts"), str(AQUI.parents[1])]
from auto_audit_weekly import _solar_elevation  # noqa: E402

SEMILLA, DESDE = 249, "2026-03-01"
QUIETAS = {("NOAA", "noche"): 600, ("NOAA", "dia"): 600, ("SNPP", "noche"): 60, ("SNPP", "dia"): 60}
SEG = {"01": ("VIIRS_NOAA20", "VJ102IMG"), "02": ("VIIRS_NOAA21", "VJ202IMG"), "00": ("VIIRS_SNPP", "VNP02IMG")}   # el segundo de la hora dice el satélite (655 de 655)
NOM = {"Nevados de Chillan": "NevadosDeChillan", "Puyehue-Cordon Caulle": "PuyehueCordonCaulle"}
NOSF = (("Chait", "Chaiten"), ("Chill", "NevadosDeChillan"), ("Puyehue", "PuyehueCordonCaulle"), ("Planch", "PlanchonPeteroa"), ("Copahue", "Copahue"), ("Isluga", "Isluga"), ("Lastarria", "Lastarria"), ("Llaima", "Llaima"), ("Villarrica", "Villarrica"), ("L", "Lascar"))   # por el comienzo: las tildes del archivo varían
VOLC = {v["name"]: v for v in yaml.safe_load((AQUI.parents[1] / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
CENTRO = {"NevadosDeChillan", "Lascar", "Lastarria", "Copahue", "Isluga", "Villarrica", "PlanchonPeteroa", "Llaima"}


def luz(v, t):
    return "dia" if _solar_elevation(VOLC[v]["lat"], VOLC[v]["lon"], t.replace(tzinfo=dt.timezone.utc)) > 0 else "noche"


def main():
    tabla, osf, viejos, records, saturadas = sys.argv[1:6]
    azar = random.Random(SEMILLA)
    ya = {(o["volcan"], o["hora_utc"][:16]) for o in json.load(open(viejos, encoding="utf-8")) if o["banda"] == "VIIRS375"}
    P, calor750, todas = {}, C.Counter(), C.defaultdict(list)
    for r in csv.DictReader(open(tabla, encoding="utf-8")):
        h, w = r["Fecha_Satelite_UTC"], float(r["VRP_MW"])
        if h < DESDE or h[17:] not in SEG:
            continue
        if r["Sensor"] == "VIIRS" and w > 0:
            calor750[h] += 1
        if r["Sensor"] != "VIIRS375":
            continue
        todas[h].append(w)
        v = NOM.get(r["Volcan"], r["Volcan"])
        if (v, h[:16]) in ya:
            continue
        s, p = SEG[h[17:]]
        P[v, h] = dict(grupo="A", volcan=v, sensor=s, producto=p, hora_utc=h[:16], luz=luz(v, dt.datetime.fromisoformat(h)), estrato="calor" if w > 0 else "quieta", mirova_mw=w, dist_km=float(r["Distancia_km"]), tipo=r["Tipo_Registro"], _h=h)
    for o in P.values():   # pasadas que MIROVA no midió en 375: cero en todos los volcanes y calor en 750
        o["mirova_sin_375"] = not any(todas[o["_h"]]) and calor750[o.pop("_h")] > 0
    P = [P[k] for k in sorted(P)]
    out, pob = [o for o in P if o["estrato"] == "calor"], {}
    for (s, l), n in QUIETAS.items():
        T = [o for o in P if o["estrato"] == "quieta" and o["luz"] == l and ("SNPP" in o["sensor"]) == (s == "SNPP")]
        pob[f"{s} {l}"] = len(T)
        out += azar.sample(T, n)
    # grupo B: 2024 y 2025 contra el archivo público, que trae celdas, radiancia y fondo
    d = pd.read_csv(osf, encoding="latin-1")
    d = d[(d.Resolution == 375) & d.Volc_LAT.between(-43.5, -19) & d.Volc_LON.between(-74, -66.5)].copy()
    d["t"] = pd.to_datetime(d.timeUTC, format="%d/%m/%Y %H:%M")
    d = d[d.t >= "2024-01-01"].sort_values(["t", "Volc_Name"])
    sat = {(x[0], x[1][:16]) for x in json.load(open(saturadas)) if x[1] < "2026"}
    B, filas = [], set()
    for r in d.itertuples():
        v, h, n20 = next(b for a, b in NOSF if r.Volc_Name.startswith(a)), r.t.strftime("%Y-%m-%d %H:%M"), r.Satellite == 4
        filas.add((v, h))
        o = dict(grupo="B", volcan=v, sensor="VIIRS_NOAA20" if n20 else "VIIRS_SNPP", producto="VJ102IMG" if n20 else "VNP02IMG", hora_utc=h, luz=luz(v, r.t.to_pydatetime()), mirova_mw=r.VRP / 1e6,
                 mirova_npix=int(r.Npix), mirova_l_hot=r.Tot_Lmir_hot, mirova_l_bk=r.Tot_Lmir_bk, dist_km=r.Max_Dist / 1000)
        o["estrato"] = "fuerte" if (v, h) in sat or r.VRP >= 1.5e7 else "dia" if o["luz"] == "dia" else "resto"
        B.append(o)
    T = {"chillan": [o for o in B if o["estrato"] == "resto" and "NOAA" in o["sensor"] and o["volcan"] == "NevadosDeChillan"],
         "centro": [o for o in B if o["estrato"] == "resto" and "NOAA" in o["sensor"] and o["volcan"] in CENTRO - {"NevadosDeChillan"}],
         "caulle_chaiten": [o for o in B if o["estrato"] == "resto" and "NOAA" in o["sensor"] and o["volcan"] not in CENTRO],
         "snpp": [o for o in B if o["estrato"] == "resto" and "SNPP" in o["sensor"]]}
    elegidas = [o for o in B if o["estrato"] != "resto"]
    for k, n in (("chillan", 10**6), ("centro", 160), ("caulle_chaiten", 40), ("snpp", 30)):
        elegidas += azar.sample(T[k], min(n, len(T[k])))
    sin = []
    for v in sorted(CENTRO):   # NOAA-20 de noche sin fila en el archivo: sólo se informa
        for r in json.load(open(f"{records}/{v}.json", encoding="utf-8"))["records"]:
            h = r["datetime_utc"][:16]
            if r["sensor"] == "VIIRS_NOAA20" and h < "2026" and (v, h) not in filas and luz(v, dt.datetime.fromisoformat(h)) == "noche":
                sin.append(dict(grupo="B", volcan=v, sensor="VIIRS_NOAA20", producto="VJ102IMG", hora_utc=h, luz="noche", estrato="sin_fila", mirova_mw=0.0))
    out += elegidas + azar.sample(sin, 100)
    for i, o in enumerate(out):
        o["id"] = i
    (AQUI / "objetivos.json").write_text("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n]\n", encoding="utf-8")
    sha = {Path(f).name: hashlib.sha256(open(f, "rb").read()).hexdigest()[:16] for f in (tabla, osf, viejos)}
    (AQUI / "poblacion.json").write_text(json.dumps({"quietas_total": pob, "quietas_muestra": {f"{s} {l}": n for (s, l), n in QUIETAS.items()}, "insumos_sha256": sha, "semilla": SEMILLA}, indent=1), encoding="utf-8")
    L = [f"objetivos {len(out)}, gránulos {len({(o['producto'], o['hora_utc']) for o in out})}, quietas en total {pob}", "", "grupo luz estrato: NOAA-20, NOAA-21, Suomi NPP"]
    c = C.Counter((o["grupo"], o["luz"], o["estrato"], o["sensor"][6:]) for o in out)
    L += [f"{g} {l} {e}: " + ", ".join(str(c[g, l, e, s]) for s in ("NOAA20", "NOAA21", "SNPP")) for g, l, e in sorted({k[:3] for k in c})]
    L += ["", "volcán: A calor noche, A calor día, A quieta noche, A quieta día, B"]
    q = C.Counter((o["volcan"], o["grupo"], o["estrato"] if o["grupo"] == "A" else "", o["luz"] if o["grupo"] == "A" else "") for o in out)
    L += [f"{v}: " + ", ".join(str(q[(v, *k)]) for k in (("A", "calor", "noche"), ("A", "calor", "dia"), ("A", "quieta", "noche"), ("A", "quieta", "dia"), ("B", "", ""))) for v in sorted({o["volcan"] for o in out})]
    a = [o for o in out if o["grupo"] == "A" and o["estrato"] == "calor"]
    L += ["", f"A, 1 MW o más: {sum(o['mirova_mw'] >= 1 for o in a)}; de día fuera de Chillán: {sum(o['luz'] == 'dia' and o['volcan'] != 'NevadosDeChillan' for o in a)}; pasadas marcadas sin 375 de MIROVA: {sum(o.get('mirova_sin_375', False) for o in out)}"]
    (AQUI / "conteos.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
