# -*- coding: utf-8 -*-
"""¿Terra tiene el mismo corrimiento? Foco INPE menos foco FIRMS estándar, por pasada y mes, en Terra y en Aqua.
Uso: python terra.py CARPETA_FOCOS SALIDA.json"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import scripts.posicion_aqua as P  # noqa: E402

C, R = sys.argv[1], {}
F = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in glob.glob(f"{C}/firms_modis_202[45]_*.csv.gz")])
for sat in ("TERRA", "AQUA"):
    b = F[F.satellite.str.upper().str.startswith(sat[0])]
    h = b.acq_time.str.zfill(4)
    b = pd.DataFrame({"t": pd.to_datetime(b.acq_date + " " + h.str[:2] + ":" + h.str[2:]), "la": b.latitude.astype(float), "lo": b.longitude.astype(float),
                      "p": b.frp.astype(float).round(1)}).sort_values("t")
    for f in sorted(glob.glob(f"{C}/inpe_202[45]??.csv.gz")):
        a = pd.read_csv(f, dtype=str, keep_default_na=False)
        a = a[a.satelite.str.contains(sat)]
        a = pd.DataFrame({"t": pd.to_datetime(a.data_hora_gmt), "la": pd.to_numeric(a.lat), "lo": pd.to_numeric(a.lon),
                          "p": pd.to_numeric(a.frp, errors="coerce").round(1)}).dropna()
        if not len(a):
            continue
        q = b[(b.t >= a.t.min() - pd.Timedelta("5min")) & (b.t <= a.t.max() + pd.Timedelta("5min"))].copy()
        a["m"], q["m"] = a.t.dt.round("4min"), q.t.dt.round("4min")
        x = a.merge(q, on=["m", "p"])
        dn = (x.la_x - x.la_y) * P.M_POR_GRADO
        de = (x.lo_x - x.lo_y) * P.M_POR_GRADO * np.cos(np.radians(x.la_x))
        x = x.assign(dn=dn, de=de)[np.hypot(dn, de) < 20000]
        x = x[~x.duplicated(["t_x", "la_x", "lo_x"], keep=False)].sort_values("t_x")
        x["pas"] = (x.t_x.diff() > pd.Timedelta("40min")).cumsum()
        r = [(np.hypot(g.dn.median(), g.de.median()), abs(g.dn - g.dn.median()).median()) for _, g in x.groupby("pas") if len(g) >= 5]
        r = np.array([z[0] for z in r if z[1] <= 15])
        if len(r):
            R[f"{sat} {Path(f).name[5:11]}"] = [len(r), round(float(np.median(r)), 1), round(float(np.percentile(r, 90)), 1), round(float(r.max()), 1)]
            print(sat, Path(f).name[5:11], *R[f"{sat} {Path(f).name[5:11]}"], flush=True)
Path(sys.argv[2]).write_text(json.dumps(R, indent=0))
