# -*- coding: utf-8 -*-
"""S223 SAA, enmienda 2: las alertas de 3 píxeles o más de la ventana NODD que no se leyeron en el estrato P (validación).
Uso: python -I c5c_resto_ventana.py <carpeta ruido_saa>"""
import json, os, sys
B = sys.argv[1]
sys.path.insert(0, os.path.join(B, "scripts"))
import c1_candidatas as C  # noqa: E402
VENTANA = "2026-09-15 00:00"
ya = {x["id"][2:] for x in json.load(open(os.path.join(B, "censo", "muestra.json"), encoding="utf-8"))}
al = json.load(open(os.path.join(B, "candidatas.json"), encoding="utf-8"))["alertas"]
vols = C.cargar()
mc = {}
for vol, (g, R) in vols.items():
    for r in R:
        if r.get("sensor") in C.V375 and C.noche(r) and C.alerta(r) and r["datetime_utc"][:16] >= VENTANA:
            ap = [p for p in (r.get("anomaly_pixels") or []) if p.get("fila") is not None]
            if ap:
                mc[(vol, r["sensor"], r["datetime_utc"][:16])] = max(ap, key=lambda p: p.get("bt_k") or 0)
sel = []
for a in al:
    if a["t"] < VENTANA or (a["n_px"] or 0) < 3:
        continue
    idn = f"M_{a['vol']}_{a['sat'][6:]}_{a['t'].replace(' ', 'T').replace(':', '')}"
    if idn[2:] in ya:
        continue
    px = mc[(a["vol"], a["sat"], a["t"])]
    sel.append({"id": idn, "estrato": "M", "vol": a["vol"], "grupo": a["grupo"], "sat": a["sat"], "t": a["t"],
                "lat": px["lat"], "lon": px["lon"], "vrp_mw": a["vrp_mw"], "dist_km": a["dist_km"], "recurrente": None})
os.makedirs(os.path.join(B, "validacion"), exist_ok=True)
json.dump(sel, open(os.path.join(B, "validacion", "muestra.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("validación:", len(sel))
