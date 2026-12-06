# -*- coding: utf-8 -*-
"""Frente D, S213. Versiones NRT y Standard de cada pasada discordante, sacadas de la historia de git hasta la base.

POR QUE. MIROVA publica desde el NRT; nuestros records de la base son casi todos Standard (d01: 2.468 de 2.497). Una
alerta de MIROVA que hoy no publicamos pudo estar publicada en el NRT y perderse al llegar el Standard (R4FA-109), o
no haber estado nunca. Lo mismo al reves: una sobrepublicacion de hoy pudo no existir en el NRT, que es lo que el
operador vio en vivo. Separar las dos versiones es lo que pide el encargo.

COMO. Para cada volcan, los commits de e956bd923 que tocaron su JSON entre la primera pasada discordante y 4 dias
despues de la ultima (git rev-list --since/--until), leidos con git cat-file --batch. De cada commit se guarda cada
version distinta (granule) del record de la pasada. La publicacion de cada version se decide con el predicado del
tablero ejecutado con node (banco_paridad.correr_node sobre frontend/index.html de la base), nunca a mano.

P1: si el NRT y el Standard fueran siempre iguales, ninguna fila tendria dos granules: se informa cuantas tienen
    solo una version y de que producto. Control positivo: la pasada Lascar VIIRS_NOAA21 2026-12-06 06:24 de la base
    es NRT (d01 la vio con granule _NRT); si el script no la encuentra en el ultimo commit, el lector esta roto.
P2: una pasada sin ninguna version en la historia se marca SIN_HISTORIA, no «igual».
"""
import collections
import csv
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

os.environ["MSYS_NO_PATHCONV"] = "1"
REPO = Path(r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile")
MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main")
HERE = Path(__file__).resolve().parent
BASE = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN / "scripts"))
import banco_paridad as bp  # noqa: E402

recs = list(csv.DictReader(open(HERE / "d01_salida" / "records_2026-11-06_2026-12-05.csv", encoding="utf-8")))
casos = [r for r in recs if r["escena_invalida"] == "False" and
         ((r["lab"] == "pos" and r["pub"] == "0") or (r["lab"] != "pos" and r["pub"] == "1"))]
casos.append({"vol": "Lascar", "sensor": "VIIRS_NOAA21_750", "dt": "2026-12-06 06:24", "lab": "control", "pub": ""})
por_vol = collections.defaultdict(list)
for c in casos:
    por_vol[c["vol"]].append(c)

inner = bp.inner_desde_html()
versiones = collections.defaultdict(dict)   # (vol, sensor, dt) -> granule -> dict
for vol, cs in por_vol.items():
    ts = [datetime.strptime(c["dt"], "%Y-%m-%d %H:%M") for c in cs]
    desde = (min(ts) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
    hasta = (max(ts) + timedelta(days=4)).strftime("%Y-%m-%dT%H:%M")
    path = f"data/mirova_equivalent/{vol}.json"
    commits = subprocess.run(["git", "rev-list", f"--since={desde}", f"--until={hasta}", BASE, "--", path],
                             cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    claves = {(c["sensor"], c["dt"]) for c in cs}
    p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=REPO, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for h in commits:
        p.stdin.write(f"{h}:{path}\n".encode()); p.stdin.flush()
        cab = p.stdout.readline().split()
        if len(cab) < 3 or cab[1] != b"blob":
            continue
        data = p.stdout.read(int(cab[2])); p.stdout.read(1)
        when = subprocess.run(["git", "show", "-s", "--format=%cI", h], cwd=REPO, capture_output=True,
                              text=True).stdout.strip()
        for r in json.loads(data)["records"]:
            k = (r.get("sensor"), r.get("datetime_utc"))
            if k in claves:
                g = r.get("granule")
                v = versiones[(vol,) + k]
                if g not in v:
                    v[g] = {"rec": r, "primer_commit": h[:10], "primer_commit_utc": when}
                v[g]["ultimo_commit_utc"] = when
    p.stdin.close(); p.wait()
    print(vol, len(commits), "commits", flush=True)

# predicado del tablero sobre cada version
lista = []
for k, vs in versiones.items():
    for g, v in vs.items():
        r = v["rec"]
        slim = {c: r.get(c) for c in bp.CAMPOS_JS if c != "anomaly_pixels"}
        if r.get("f5_core_vrp_mw") is None:
            slim["anomaly_pixels"] = [{c: p.get(c) for c in ("lat", "lon", "vrp_mw", "bt_k")}
                                      for p in (r.get("anomaly_pixels") or [])]
        lista.append((k, g, [slim, inner[k[0]]]))
pred = bp.correr_node([x[2] for x in lista]) if lista else []
out = []
for (k, g, _), pr in zip(lista, pred):
    v = versiones[k][g]; r = v["rec"]
    out.append({"vol": k[0], "sensor": k[1], "dt": k[2], "granule": g, "producto": r.get("product_version"),
                "pub": pr[4], "disp": pr[3], "vrp_mw": r.get("vrp_mw"), "n_px": r.get("n_anomalous_pixels"),
                "dc": r.get("distance_class"), "final_dist": r.get("final_hotspot_dist_km"),
                "motivo_vacio": (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"),
                "primer_commit": v["primer_commit"], "primer_commit_utc": v["primer_commit_utc"],
                "ultimo_commit_utc": v["ultimo_commit_utc"], "processed_utc": r.get("processed_utc")})
lab = {(c["vol"], c["sensor"], c["dt"]): (c["lab"], c["pub"]) for c in casos}
for o in out:
    o["lab_base"], o["pub_base"] = lab[(o["vol"], o["sensor"], o["dt"])]
sin = [k for k in lab if k not in versiones]
out.sort(key=lambda o: (o["vol"], o["sensor"], o["dt"], o["primer_commit_utc"]))
with open(HERE / "d04_salida_versiones.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print("SIN_HISTORIA:", sin)
n_vers = collections.Counter(len(v) for v in versiones.values())
print("versiones por pasada:", dict(n_vers))
