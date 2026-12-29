"""Alertas nocturnas débiles de NOAA-20 en el archivo público de MIROVA cuya celda más lejana cae a la distancia en que las dos cajas difieren.
Uso: python armar.py VRP_GLOBAL_ARCHIVE_2025.csv. No mira ninguna potencia nuestra."""
import collections as C
import json
import random
import sys
from pathlib import Path

A = Path(__file__).resolve().parent
sys.path[:0] = [str(A.parents[1] / "scripts"), str(A.parents[1]), str(A.parent / "_s249_prueba_v375")]
import armar_objetivos as S9  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import reglas as R  # noqa: E402

TOPE = {"Lascar": 120, "PlanchonPeteroa": 110, "Lastarria": 60, "Copahue": 50}   # en los demás, todas


def main():
    azar = random.Random(2502)
    ya = {(o["volcan"], o["hora_utc"][:16]) for o in json.loads((A.parent / "_s249_prueba_v375" / "objetivos.json").read_text(encoding="utf-8"))}
    d = pd.read_csv(sys.argv[1], encoding="latin-1")
    d = d[(d.Resolution == 375) & (d.Satellite == 4) & d.Volc_LAT.between(-43.5, -19) & d.Volc_LON.between(-74, -66.5) & (d.VRP < 1e6)].copy()
    d["v"] = [next(b for a, b in S9.NOSF if x.startswith(a)) for x in d.Volc_Name]
    d["t"] = pd.to_datetime(d.timeUTC, format="%d/%m/%Y %H:%M")
    d = d[(d.t >= "2022-01-01") & (d.t < "2026-01-01")].sort_values(["t", "v"])
    out, t = [], []
    for v in sorted(S9.CENTRO):
        f, c = np.nonzero((R.caja(v, "") == 2) != (R.caja(v, "c") == 2))
        k = 0.375 * np.hypot(f - 67, c - 66)
        q = [r for r in d[d.v == v].itertuples() if k.min() - .01 <= r.Max_Dist / 1000 <= k.max() + .01 and (v, r.t.strftime("%Y-%m-%d %H:%M")) not in ya and S9.luz(v, r.t.to_pydatetime()) == "noche"]
        s = azar.sample(q, min(TOPE.get(v, 10**6), len(q)))
        t.append(f"{v}: {len(q)} en la banda de {k.min():.2f} a {k.max():.2f} km, elegidas {len(s)}")
        out += [dict(volcan=v, sensor="VIIRS_NOAA20", producto="VJ102IMG", hora_utc=r.t.strftime("%Y-%m-%d %H:%M"), luz="noche", mirova_mw=r.VRP / 1e6, mirova_npix=int(r.Npix), mirova_l_hot=r.Tot_Lmir_hot,
                     mirova_l_bk=r.Tot_Lmir_bk, dist_km=r.Max_Dist / 1000) for r in s]
    for i, o in enumerate(out):
        o["id"] = i
    (A / "objetivos.json").write_text("[\n" + ",\n".join(json.dumps(o) for o in out) + "\n]\n", encoding="utf-8")
    t.append(f"objetivos {len(out)}, granulos {len({o['hora_utc'] for o in out})}, por anio {dict(C.Counter(o['hora_utc'][:4] for o in out))}")
    (A / "conteos.txt").write_text("\n".join(t) + "\n", encoding="utf-8")
    print("\n".join(t))


main()
