"""S254, pruebas A y B del criterio CRITERIO_UTILIDAD.md. Uso: python utilidad.py <CSV OSF de MIROVA>"""
import json, sys, subprocess, datetime as dt, collections
import numpy as np, pandas as pd

def show(p): return json.loads(subprocess.check_output(["git", "show", f"origin/main:{p}"]).decode("utf-8"))
NOMBRE = {"NevadosDeChillan": "Chillán, Nevados de", "Lascar": "Láscar", "PlanchonPeteroa": "Planchón-Peteroa",
          "PuyehueCordonCaulle": "Puyehue-Cordón Caulle", "Chaiten": "Chaitén"}
osf = pd.read_csv(sys.argv[1], usecols=["timeUTC", "Dayflag", "VRP", "Volc_Name", "Resolution", "LAT", "LON", "Volc_LAT", "Volc_LON"])
osf = osf[(osf.Dayflag == 0) & (osf.Resolution == 375)].copy()
osf["km"] = np.hypot((osf.LAT - osf.Volc_LAT) * 111, (osf.LON - osf.Volc_LON) * 111 * np.cos(np.radians(osf.Volc_LAT)))
osf = osf[osf.km <= 5]
AREAS = ["chillan_crater", "lascar_crater", "villarrica_crater", "peteroa_crater", "tupungatito_crater", "isluga_crater", "chaiten_domo", "caulle_crater"]
for a in AREAS:
    d = show(f"data/laboratorio_nhi/{a}/serie.json"); vol = d["area"]["volcan"]
    o = osf[(osf.Volc_Name == NOMBRE.get(vol, vol))]
    det = collections.defaultdict(float)
    t = pd.to_datetime(o.timeUTC, dayfirst=True)
    for f, w in zip(t, o.VRP):
        if f.year <= 2025: det[f.date()] = max(det[f.date()], w / 1e6)
    for f, w, sensor, clase in d["vrp"].get("vrp_chile", []):
        if f >= "2026" and clase == "summit" and sensor.startswith("VIIRS") and not sensor.endswith("750"):
            k = dt.date.fromisoformat(f[:10]); det[k] = max(det[k], w)
    con_vrp = det and True
    utiles = sorted((x for x in d["tomas"] if (x.get("nubes_escena_pct") or 0) < 30 and (x.get("frac_area_brillante") or 0) < .5), key=lambda x: x["fecha_utc"])
    tab = collections.defaultdict(lambda: [0, 0])
    for x in utiles:
        k = dt.date.fromisoformat(x["fecha_utc"][:10]); w = max(det.get(k, 0), det.get(k + dt.timedelta(1), 0))
        g = "sin" if w == 0 else "<0,5" if w < .5 else "0,5-1" if w < 1 else "1-5" if w < 5 else ">=5"
        tab[g][0] += 1; tab[g][1] += x["n_total"] > 0
    print(f"== {a}: útiles {len(utiles)} de {len(d['tomas'])}; (VIIRS: tomas, con píxel)", {g: tuple(tab[g]) for g in ("sin", "<0,5", "0,5-1", "1-5", ">=5") if g in tab})
    ult, ceros = None, []
    for x in utiles:
        f = dt.date.fromisoformat(x["fecha_utc"][:10])
        if x["n_total"] == 0:
            ceros.append(f); continue
        desde = ult or dt.date.fromisoformat(utiles[0]["fecha_utc"][:10])
        if x["n_total"] >= 2 and (f - desde).days >= 90 and sum(c > desde for c in ceros) >= 5:
            prev = [w for k, w in det.items() if f - dt.timedelta(30) <= k < f]
            print(f"   aviso {f}: {x['n_total']} px; VIIRS 30 días antes: {len(prev)} noches, máx {max(prev, default=0):.2f} MW")
        ult = f
