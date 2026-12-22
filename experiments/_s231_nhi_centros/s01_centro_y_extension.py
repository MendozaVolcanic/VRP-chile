"""S231: centro del cráter activo y extensión de la superficie caliente NHI en Nevados de Chillán y Láscar.

Método del centro: el mismo de Villarrica (S230, scripts/s03_nhi_series.py): en cada toma Sentinel-2 L1C con al menos
5 píxeles NHI a menos de 1200 m del punto de partida, el centroide de esos píxeles ponderado por la radiancia de
2,2 um; el centro es la mediana de esos centroides; la dispersión es la distancia de cada centroide a la mediana.
Punto de partida: vent_lat/vent_lon de volcanoes.yaml en Láscar; en Chillán (sin vent) mirova_center.
Extensión (para el radio): distancia al centro de cada píxel NHI de esas tomas; P50, P90, P95 y P99 de todos los
píxeles, y el radio por toma que contiene el 95 % de sus píxeles.
Lee con swir.laboratorio_nhi.leer_toma (radiancia TOA, corrección L2A->L1C) y clasifica con swir.nhi.clases_nhi_s2.
Sólo tomas con nubosidad de escena bajo nubes_max_pct (60 % por defecto; Chillán se midió con 5 %, ver su JSON).
Salida: s01_<volcan>.json y s01_salida.txt en la carpeta del guion.
Uso: python s01_centro_y_extension.py <volcan> <desde> <hasta> [nubes_max_pct, 60 por defecto]
"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import numpy as np
W = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W))          # raíz del repo
from swir import laboratorio_nhi as lab, nhi
SAL = Path(__file__).resolve().parent
VOL = {"Lascar": {"lat": -23.36293, "lon": -67.731416, "tesela": "19KFQ", "partida": "vent de volcanoes.yaml"},
       "Villarrica": {"lat": -39.42015, "lon": -71.93989, "tesela": "19HBS", "partida": "centro medido en S230 (config/laboratorio_nhi.yaml)"},
       "NevadosDeChillan": {"lat": -36.86483, "lon": -71.38068, "tesela": "19HBV", "partida": "mirova_center de volcanoes.yaml"}}
volcan, desde, hasta = sys.argv[1:4]
v = VOL[volcan]
lugar = {"lat": v["lat"], "lon": v["lon"], "recorte_m": 1500, "tesela": v["tesela"]}
NUBES_MAX = float(sys.argv[4]) if len(sys.argv) > 4 else 60.0      # Chillán: 5 (muestra; 1035 tomas con < 60 %)
items = [i for i in lab.buscar(lugar, desde, hasta) if (i.properties.get("eo:cloud_cover") or 0) < NUBES_MAX]
print(volcan, len(items), f"tomas con nubes < {NUBES_MAX:g} %", flush=True)

def una(item):
    for k in range(3):
        try:
            rad, t, crs, meta = lab.leer_toma(item, lugar, {})
            break
        except Exception:
            if k == 2: raise
            time.sleep(5 * (k + 1))
    media, alta, extrema = nhi.clases_nhi_s2(rad["b703"], rad["b800"], rad["b1600"], rad["b2200"])
    valido = np.all([np.isfinite(rad[b]) for b in rad], axis=0)
    caliente = (media | alta | extrema) & valido
    d = nhi.distancia_m(caliente.shape, t, crs, v["lat"], v["lon"])
    sel = caliente & (d < 1200)
    if sel.sum() < 5:
        return {"id": item.id, "n": int(sel.sum())}
    from swir.nhi import _centros_xy
    x, y = _centros_xy(caliente.shape, t)
    w = np.nan_to_num(rad["b2200"][sel])
    cx, cy = float(np.sum(x[sel] * w) / w.sum()), float(np.sum(y[sel] * w) / w.sum())
    return {"id": item.id, "n": int(sel.sum()), "cx": cx, "cy": cy, "crs": crs,
            "px": [[float(a), float(b)] for a, b in zip(x[sel], y[sel])]}

res, err = [], []
with ThreadPoolExecutor(8) as ex:
    fut = {ex.submit(una, i): i.id for i in items}
    for f in as_completed(fut):
        try: res.append(f.result())
        except Exception as e: err.append([fut[f], repr(e)[:150]])
utiles = [r for r in res if "cx" in r]
crs = utiles[0]["crs"]; assert all(r["crs"] == crs for r in utiles)
cx = float(np.median([r["cx"] for r in utiles])); cy = float(np.median([r["cy"] for r in utiles]))
lat, lon = nhi.xy_a_latlon(crs, cx, cy)
disp = np.hypot([r["cx"] - cx for r in utiles], [r["cy"] - cy for r in utiles])
dpx = np.concatenate([np.hypot(np.array(r["px"])[:, 0] - cx, np.array(r["px"])[:, 1] - cy) for r in utiles])
r95_toma = [float(np.percentile(np.hypot(np.array(r["px"])[:, 0] - cx, np.array(r["px"])[:, 1] - cy), 95)) for r in utiles]
x0, y0 = nhi._transformador("EPSG:4326", crs).transform(v["lon"], v["lat"])
out = {"volcan": volcan, "desde": desde, "hasta": hasta, "nubes_max_pct": NUBES_MAX, "partida": v["partida"], "tomas_leidas": len(res), "errores": len(err),
       "tomas_con_5_o_mas_px": len(utiles), "centro_lat": round(lat, 6), "centro_lon": round(lon, 6),
       "dist_a_partida_m": round(float(np.hypot(cx - x0, cy - y0)), 1),
       "dispersion_m_mediana": round(float(np.median(disp)), 1), "dispersion_m_p90": round(float(np.percentile(disp, 90)), 1),
       "px_nhi_total": int(len(dpx)), "dist_px_p50_m": round(float(np.percentile(dpx, 50)), 1),
       "dist_px_p90_m": round(float(np.percentile(dpx, 90)), 1), "dist_px_p95_m": round(float(np.percentile(dpx, 95)), 1),
       "dist_px_p99_m": round(float(np.percentile(dpx, 99)), 1), "r95_por_toma_mediana_m": round(float(np.median(r95_toma)), 1),
       "r95_por_toma_p90_m": round(float(np.percentile(r95_toma, 90)), 1),
       "n_px_por_toma_mediana": float(np.median([r["n"] for r in utiles])), "n_px_por_toma_max": int(max(r["n"] for r in utiles)),
       "fechas_utiles_primera_ultima": [min(r["id"].split("_")[2] for r in utiles), max(r["id"].split("_")[2] for r in utiles)],
       "por_anio": {a: sum(1 for r in utiles if r["id"].split("_")[2][:4] == a) for a in sorted({r["id"].split("_")[2][:4] for r in res})}}
(SAL / f"s01_{volcan}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
with open(SAL / "s01_salida.txt", "a", encoding="utf-8") as f:
    f.write(json.dumps(out, ensure_ascii=False) + "\n")
print(json.dumps(out, ensure_ascii=False, indent=1))
