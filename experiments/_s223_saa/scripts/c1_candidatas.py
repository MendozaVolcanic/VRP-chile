# -*- coding: utf-8 -*-
"""S223, ruido de la Anomalía Magnética del Atlántico Sur (SAA) en VIIRS 375 nocturno: candidatas desde los records.

POR QUÉ. Un protón de la SAA que golpea un detector de I4 sube 15 a 30 K la temperatura de brillo de UN píxel, en UNA
pasada, sin tocar I5 ni M13 (Schroeder et al. 2014, p. PDF 4 y 7). Imita un foco débil. Si esos destellos entran como
alertas de la vía, deben verse como alertas de un solo píxel, sin par en el M13 de la misma pasada (registro V750 del
mismo satélite) ni en las otras pasadas de la misma noche, y repartidas al azar dentro de la caja C13 (no en el cráter).

Entradas (copias de origin/main, ver datos_main/COMMIT.txt): records de la vía de los 11 (data/mirova_equivalent) y de
los 32 (data/historia_34 + data/sombra_34). Salida: candidatas.json y candidatas_salida.txt (todas las cifras).
Uso: python -I c1_candidatas.py <carpeta ruido_saa>
"""
import collections, glob, io, json, math, os, sys
from datetime import datetime, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
V375 = ("VIIRS_SNPP", "VIIRS_NOAA20", "VIIRS_NOAA21")
V750 = tuple(s + "_750" for s in V375)
INICIO = "2025-02-15"
VEC_MIN, VEC_MAX = 20, 180   # minutos: otra pasada (otro satélite) de la misma noche (A109 pide 45 a 120; se informa la distribución)


def dt(r):
    return datetime.strptime(r["datetime_utc"][:16], "%Y-%m-%d %H:%M")


def cargar():
    out = {}
    for f in sorted(glob.glob(os.path.join(B, "datos_main", "*.json"))):
        R = json.load(open(f, encoding="utf-8"))["records"]
        v = [r for r in R if r.get("via_codigo_mirova")]
        if v:
            out[os.path.basename(f)[:-5]] = ("11", v)
    for f in sorted(glob.glob(os.path.join(B, "datos_historia_34", "*.json"))):
        nom = os.path.basename(f)[:-5]
        d = json.load(open(f, encoding="utf-8"))
        R = d["records"] if isinstance(d, dict) else d
        fs = os.path.join(B, "datos_sombra_34", nom + ".json")
        if os.path.exists(fs):
            d2 = json.load(open(fs, encoding="utf-8"))
            R = R + (d2["records"] if isinstance(d2, dict) else d2)
        vis, v = set(), []
        for r in R:
            if not r.get("via_codigo_mirova"):
                continue
            k = (r.get("sensor"), r["datetime_utc"][:16])
            if k in vis:
                continue
            vis.add(k)
            v.append(r)
        out[nom] = ("32", v)
    return out


def noche(r):
    return (r.get("solar_zenith_deg") or 0) > 90 and r["datetime_utc"][:10] >= INICIO


def alerta(r):
    return (r.get("vrp_mw") or 0) > 0


def main():
    vols = cargar()
    cand, resumen = [], []
    sep_vec = collections.Counter()
    for vol, (grupo, R) in vols.items():
        R = [r for r in R if noche(r)]
        r375 = [r for r in R if r.get("sensor") in V375]
        r750 = [r for r in R if r.get("sensor") in V750]
        idx = sorted(((dt(r), r) for r in R), key=lambda x: x[0])
        n_al = n_1 = n_ais = 0
        for r in r375:
            if not alerta(r):
                continue
            n_al += 1
            t, sat = dt(r), r["sensor"]
            # M13 de la misma pasada: el record V750 del mismo satélite a menos de 5 min
            m = [x for x in r750 if x["sensor"] == sat + "_750" and abs((dt(x) - t).total_seconds()) <= 300]
            m_al = any(alerta(x) for x in m)
            # pasadas vecinas: otro satélite, misma noche, 20 a 180 min
            vec = [x for tx, x in idx if not x["sensor"].startswith(sat)
                   and VEC_MIN <= abs((tx - t).total_seconds()) / 60 <= VEC_MAX]
            vec_al = [x for x in vec if alerta(x)]
            ap = r.get("anomaly_pixels") or []
            p0 = ap[0] if ap else {}
            rec = {"vol": vol, "grupo": grupo, "sat": sat, "t": r["datetime_utc"][:16], "granule": r.get("granule"),
                   "vrp_mw": r.get("vrp_mw"), "n_px": r.get("n_anomalous_pixels"),
                   "bt_k": p0.get("bt_k"), "t_bg_k": r.get("t_bg_k"), "lat": p0.get("lat"), "lon": p0.get("lon"),
                   "dist_km": p0.get("dist_km"), "fila": p0.get("fila"), "col": p0.get("col"),
                   "final_dist_km": r.get("final_hotspot_dist_km"), "distance_class": r.get("distance_class"),
                   "vza": r.get("sensor_zenith_deg"), "vaz": r.get("sensor_azimuth_deg"),
                   "m13_rec": len(m), "m13_alerta": m_al, "n_vec": len(vec), "n_vec_alerta": len(vec_al),
                   "min_vec": min([abs((dt(x) - t).total_seconds()) / 60 for x in vec], default=None)}
            if r.get("n_anomalous_pixels") == 1:
                n_1 += 1
                rec["c1"] = True
                rec["c2"] = (not m_al) and len(vec_al) == 0
                n_ais += rec["c2"]
                for x in vec:
                    sep_vec[int(abs((dt(x) - t).total_seconds()) / 60 // 10 * 10)] += 1
            else:
                rec["c1"] = rec["c2"] = False
            cand.append(rec)
        resumen.append({"vol": vol, "grupo": grupo, "pasadas_noche_v375": len(r375), "alertas": n_al, "c1_un_px": n_1,
                        "c2_aisladas": n_ais})
    json.dump({"alertas": cand, "resumen": resumen}, open(os.path.join(B, "candidatas.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print("vol grupo pasadas alertas un_px aisladas  (tasa aisladas por 1000 pasadas)")
    for s in sorted(resumen, key=lambda s: (s["grupo"], s["vol"])):
        print(f"{s['vol']:22s} {s['grupo']} {s['pasadas_noche_v375']:5d} {s['alertas']:5d} {s['c1_un_px']:5d} "
              f"{s['c2_aisladas']:5d}  {1000 * s['c2_aisladas'] / max(s['pasadas_noche_v375'], 1):6.2f}")
    T = collections.Counter()
    for s in resumen:
        for k in ("pasadas_noche_v375", "alertas", "c1_un_px", "c2_aisladas"):
            T[(s["grupo"], k)] += s[k]
    print(dict(T))
    print("separación a las pasadas vecinas (min, bins de 10):", sorted(sep_vec.items()))


if __name__ == "__main__":
    main()
