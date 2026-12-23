"""S234. Cifras de la serie publicada: estados, avisos con toma por tramo de MW y mejor caso reciente. Uso: python cifras.py"""
import collections
import json
from pathlib import Path

s = json.loads((Path(__file__).resolve().parents[2] / "data/laboratorio_noche/villarrica/serie.json").read_text(encoding="utf-8"))
print("tomas", len(s["tomas"]), dict(collections.Counter(t["estado"] for t in s["tomas"])), "| pendientes", s["pendientes"])
print("de", s["tomas"][0]["fecha_utc"], "a", s["tomas"][-1]["fecha_utc"])
A = [f for f in s["fichas"] if f["aviso"]]
for nombre, a, b in (("toda la serie", "2022", "2027"), ("2022-09-02 a 2024-05-13", "2022-09-02", "2024-05-13"), ("2025", "2025", "2026"), ("2026", "2026", "2027")):
    for corte, q in (("todo VRP mayor que cero", 0), ("1 MW o más", 1)):
        x = [f for f in A if a <= f["noche"] <= b and f["aviso"]["mw"] >= q]; t = [f for f in x if f["toma"]]
        print(f"{nombre}, {corte}: {len(x)} noches con aviso, {len(t)} con toma ({100 * len(t) / max(1, len(x)):.0f} %)", dict(collections.Counter(f["respuesta"] for f in t)))
print("tomas sin aviso:", dict(collections.Counter(f["respuesta"] for f in s["fichas"] if not f["aviso"])))
print("últimas fichas con toma:", [(f["noche"], f["respuesta"], (f["aviso"] or {}).get("mw")) for f in s["fichas"] if f["toma"]][-8:])
print("tomas sin aviso con luz, 2025 en adelante:", [f["noche"] for f in s["fichas"] if not f["aviso"] and f["respuesta"].startswith("luz") and f["noche"] > "2025"])
