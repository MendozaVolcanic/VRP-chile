# -*- coding: utf-8 -*-
"""S223 SAA, enmienda 1 del preregistro: censo de la ventana que NODD conserva (91 días, desde 2026-09-14).

POR QUÉ. La muestra al azar de dos años (muestra.json) cayó en un 86 % fuera de la retención de NODD: GMTCO y M13 sólo
existen desde 2026-09-14 en los tres buckets (probado el 2026-12-14). En vez de una muestra, se leen TODAS las alertas
de uno y dos píxeles desde 2026-09-15 00:00 UTC (un día de margen por si el 09-14 se borra hoy) y 60 controles
positivos al azar (3 píxeles o más y 1 MW o más), más todas las aisladas de 1 MW o más de la ventana. Mismas clases y
mismos estratos que c5_clases_y_muestra.py; c6_medir_crudo.py no cambia.
Uso: python -I c5b_censo_ventana.py <carpeta ruido_saa>
"""
import collections, json, os, random, sys

B = sys.argv[1]
sys.path.insert(0, os.path.join(B, "scripts"))
import c1_candidatas as C  # noqa: E402
import c5_clases_y_muestra as C5  # noqa: E402,F401

VENTANA = "2026-09-15 00:00"
SEMILLA = 20261214


def main():
    al = json.load(open(os.path.join(B, "candidatas.json"), encoding="utf-8"))["alertas"]
    cl = {(a["vol"], a["sat"], a["t"]): a for a in json.load(open(os.path.join(B, "clases.json"), encoding="utf-8"))}
    vols = C.cargar()
    mas_caliente = {}
    for vol, (grupo, R) in vols.items():
        for r in R:
            if r.get("sensor") in C.V375 and C.noche(r) and C.alerta(r) and r["datetime_utc"][:16] >= VENTANA:
                ap = [p for p in (r.get("anomaly_pixels") or []) if p.get("fila") is not None]
                if ap:
                    mas_caliente[(vol, r["sensor"], r["datetime_utc"][:16])] = max(ap, key=lambda p: p.get("bt_k") or 0)
    sel, P = [], []
    for a in al:
        if a["t"] < VENTANA:
            continue
        k = (a["vol"], a["sat"], a["t"])
        if k in cl:
            e = "U" if not cl[k]["recurrente"] else "R"
        elif a["c1"]:
            e = "S"
        elif a["n_px"] == 2:
            e = "D"
        else:
            if (a["n_px"] or 0) >= 3 and (a["vrp_mw"] or 0) >= 1:
                P.append(a)
            continue
        px = mas_caliente.get(k) if e == "D" else None
        lat, lon = (px["lat"], px["lon"]) if px else (a["lat"], a["lon"])
        sel.append({"id": f"{e}_{a['vol']}_{a['sat'][6:]}_{a['t'].replace(' ', 'T').replace(':', '')}", "estrato": e,
                    "vol": a["vol"], "grupo": a["grupo"], "sat": a["sat"], "t": a["t"], "lat": lat, "lon": lon,
                    "vrp_mw": a["vrp_mw"], "dist_km": a["dist_km"], "recurrente": cl[k]["recurrente"] if k in cl else None})
    rnd = random.Random(SEMILLA)
    for a in rnd.sample(P, min(60, len(P))):
        px = mas_caliente.get((a["vol"], a["sat"], a["t"]))
        sel.append({"id": f"P_{a['vol']}_{a['sat'][6:]}_{a['t'].replace(' ', 'T').replace(':', '')}", "estrato": "P",
                    "vol": a["vol"], "grupo": a["grupo"], "sat": a["sat"], "t": a["t"], "lat": px["lat"], "lon": px["lon"],
                    "vrp_mw": a["vrp_mw"], "dist_km": a["dist_km"], "recurrente": None})
    json.dump(sel, open(os.path.join(B, "muestra_censo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("censo:", dict(collections.Counter((x["grupo"], x["estrato"]) for x in sel)), "total", len(sel),
          "| población P", len(P), "| aisladas >=1 MW en la ventana:",
          [x["id"] for x in sel if x["estrato"] in ("U", "R") and (x["vrp_mw"] or 0) >= 1])


if __name__ == "__main__":
    main()
