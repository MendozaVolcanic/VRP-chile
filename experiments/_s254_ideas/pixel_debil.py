"""S254, prueba C de CRITERIO_UTILIDAD.md: índice de píxel débil en el cráter de Chillán (Sentinel-2)."""
import sys, json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from swir import laboratorio_nhi as lab, nhi

area = next(a for a in lab.cargar_areas() if a["id"] == "chillan_crater")
lugar = lab.lugar_de_grupo([area])
P = {"base": ("2024-09-01", "2025-03-31"), "e2026": ("2026-06-01", "2026-10-31"), "e2017": ("2017-10-01", "2018-01-06")}

def una(item):
    for intento in range(3):
        try:
            rad, transform, crs, meta = lab.leer_toma(item, lugar, {})
            rad, tr = lab.recortar(rad, transform, crs, area["lat"], area["lon"], area["recorte_m"])[:2]
            break
        except Exception as e:
            err = repr(e)[:150]; time.sleep(5)
    else:
        return {"id": item.id, "error": err}
    b7, b16, b22 = rad["b703"], rad["b1600"], rad["b2200"]
    dentro = nhi.mascara_circulo(b22.shape, tr, crs, area["lat"], area["lon"], area["radio_m"])
    with np.errstate(invalid="ignore", divide="ignore"):
        nd = (b22 - b16) / (b22 + b16)
    ok = np.isfinite(nd) & (b22 > 0.5) & (b7 < 90)
    f, anillo = ok & dentro, ok & ~dentro
    ind = float(np.max(nd[f]) - np.percentile(nd[anillo], 99)) if f.sum() and anillo.sum() > 100 else None
    return {"id": item.id, "fecha": item.id.split("_")[2], "indice": ind,
            "nubes": item.properties.get("eo:cloud_cover"), "n_validos": int(f.sum())}

sal = {}
for nombre, (a, b) in P.items():
    items = lab.buscar({**lugar, "tesela": area["tesela"]}, a, b)
    with ThreadPoolExecutor(6) as ex:
        sal[nombre] = sorted(ex.map(una, items), key=lambda r: r["id"].split("_")[2])
    print(nombre, len(items), "errores", sum("error" in r for r in sal[nombre]), flush=True)
Path(__file__).with_name("pixel_debil.json").write_text(json.dumps(sal), encoding="utf-8")
base = [r["indice"] for r in sal["base"] if r.get("indice") is not None and (r["nubes"] or 0) < 30]
u = max(base); print("base: tomas", len(base), "umbral", round(u, 3))
for nombre in ("e2017", "e2026"):
    ut = [r for r in sal[nombre] if r.get("indice") is not None and (r["nubes"] or 0) < 30]
    print(nombre, "útiles", len(ut), "sobre umbral:", [(r["fecha"], round(r["indice"], 2)) for r in ut if r["indice"] > u][:14])
