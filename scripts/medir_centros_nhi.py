# ════════════════════════════════════════════════════════════════════
# FICHA SDA · scripts/medir_centros_nhi.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Medir en los datos dónde está la superficie caliente de cada volcán para fijar el área del
#                 laboratorio NHI (centro y tesela) y guardar la imagen más clara del período para medir el cráter
#                 activo. No decide alertas ni cambia ningún valor publicado.
# Lógica        : busca las tomas Sentinel-2 L1C del período en Earth Search, elige la tesela con más tomas, lee
#                 un recorte de 3 × 3 km por toma (nubes de escena < 60 %), clasifica con swir/nhi.py, calcula el
#                 centroide de los píxeles NHI pesado por la radiancia de 2,2 µm y toma la mediana entre tomas.
# Modelo/método : el de swir/nhi.py (NHI Tool v1.5; Genzano et al. 2020, Remote Sensing 12:3232).
# Datos entrada : Sentinel-2 L1C (bucket público sentinel-s2-l1c) y volcanoes.yaml. SIN datos personales.
# Responsable   : laboratorio VRP Chile (S231). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Centro y tesela del área NHI de cada volcán, medidos en los datos; radio del cráter activo desde un archivo aparte.

Uso (local, unas 2 h para 8 volcanes):
  python scripts/medir_centros_nhi.py --desde 2025-01-01 --hasta 2026-12-20 --salida <medidas.json> --png <carpeta> Villarrica Copahue ...
  python scripts/medir_centros_nhi.py --yaml <medidas.json> --crateres <crateres.yaml>   (bloque de config/laboratorio_nhi.yaml)
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
import textwrap
from pathlib import Path

import numpy as np
import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from swir import nhi  # noqa: E402

SEMI_M = 1500
MIN_TOMAS_CON_NHI = 10
MAX_DISPERSION_M = 60.0
ID = {"Copahue": ("copahue_crater", "Copahue"), "Llaima": ("llaima_crater", "Llaima"),
      "Chaiten": ("chaiten_domo", "Chaitén"), "PlanchonPeteroa": ("peteroa_crater", "Planchón-Peteroa"),
      "Lastarria": ("lastarria_crater", "Lastarria"), "Isluga": ("isluga_crater", "Isluga"),
      "Tupungatito": ("tupungatito_crater", "Tupungatito"), "Villarrica": ("villarrica_control", "Villarrica")}


def centroide_pesado(sel, w, x, y):
    """Centroide (x, y) de los píxeles `sel` pesado por `w` (radiancia de 2,2 µm); None si no hay peso."""
    pesos = np.nan_to_num(np.asarray(w, dtype=np.float64)[sel])
    if not sel.any() or pesos.sum() <= 0:
        return None
    return float((x[sel] * pesos).sum() / pesos.sum()), float((y[sel] * pesos).sum() / pesos.sum())


# POR QUÉ estos cortes: 10 tomas con píxeles NHI y 60 m de dispersión (tres píxeles de 20 m) separan una fuente fija
# (el lago de Villarrica dio 11 m en 156 tomas, S230) de píxeles sueltos de nube o nieve con sol rasante.
# POR QUÉ el radio del cráter y no el de los píxeles calientes: el área tiene que contener lo que puede calentarse, no
# sólo lo que se calentó en el período medido (regla aprobada por el dueño el 2026-12-21). El percentil 95 queda como
# control: calor fuera del radio obliga a revisar a mano.
def proponer_area(m, crater):
    radio = int(crater["radio_m"])
    hay_calor = (m["n_con_nhi"] >= MIN_TOMAS_CON_NHI and m["dispersion_mediana_m"] is not None
                 and m["dispersion_mediana_m"] <= MAX_DISPERSION_M)
    lat, lon = (m["lat_medido"], m["lon_medido"]) if hay_calor else (crater["lat"], crater["lon"])
    return {"lat": lat, "lon": lon, "radio_m": radio, "recorte_m": max(300, radio + 200),
            "superficie_caliente": "medida" if hay_calor else "no_medida",
            "calor_fuera_del_radio": bool(hay_calor and m["p95_dist_m"] > radio)}


def _catalogo():
    d = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    return {v["name"]: v for v in (d["volcanoes"] if isinstance(d, dict) else d)}


def medir(nombre, v, desde, hasta, carpeta_png=None):
    import pystac_client
    from swir import laboratorio_nhi as lab
    lat = float(v.get("vent_lat", v["lat"])); lon = float(v.get("vent_lon", v["lon"]))
    cat = pystac_client.Client.open(lab.STAC)
    items = list(cat.search(collections=["sentinel-2-l1c"], intersects={"type": "Point", "coordinates": [lon, lat]},
                            datetime=f"{desde}/{hasta}").items())
    teselas = collections.Counter(i.id.split("_")[1] for i in items)
    tesela = teselas.most_common(1)[0][0]
    elegidas = [i for i in items if i.id.split("_")[1] == tesela and (i.properties.get("eo:cloud_cover") or 0) < 60]
    centros, pix, cache, n_err, crs0 = [], [], {}, 0, None
    clara = (2.0, None, None)                           # (fracción brillante, id, imagen)
    for i in elegidas:
        try:
            rad, t, crs, _ = lab.leer_toma(i, {"lat": lat, "lon": lon, "recorte_m": SEMI_M}, cache)
        except Exception:
            n_err += 1
            continue
        crs0 = crs
        valido = np.all([np.isfinite(rad[b]) for b in lab.BANDAS], axis=0)
        frac = nhi.fraccion_705_brillante(rad["b703"], np.ones_like(valido), valido)
        if frac < clara[0]:
            clara = (frac, i.id, lab.imagen_falso_color(rad["b800"], rad["b1600"], rad["b2200"]))
        media, alta, extrema = nhi.clases_nhi_s2(rad["b703"], rad["b800"], rad["b1600"], rad["b2200"])
        sel = (media | alta | extrema) & valido
        x, y = nhi._centros_xy(sel.shape, t)
        c = centroide_pesado(sel, rad["b2200"], x, y)
        if c is None:
            continue
        centros.append(c)
        pix.append(np.column_stack([x[sel], y[sel]]))
    out = {"volcan": nombre, "lat_vent": lat, "lon_vent": lon, "tesela": tesela, "teselas": dict(teselas),
           "n_revisadas": len(elegidas), "n_errores": n_err, "n_con_nhi": len(centros),
           "lat_medido": None, "lon_medido": None, "dispersion_mediana_m": None, "p95_dist_m": None,
           "dist_al_vent_m": None, "desde": desde, "hasta": hasta, "toma_mas_clara": clara[1]}
    if carpeta_png and clara[2] is not None:
        # Imagen de 3 × 3 km (150 × 150 píxeles de 20 m, centro en el vent del catálogo) para medir el borde del cráter.
        Path(carpeta_png).mkdir(parents=True, exist_ok=True)
        (Path(carpeta_png) / f"{nombre}_{clara[1]}.png").write_bytes(lab.png_rgb(clara[2]))
    if centros:
        cx = float(np.median([c[0] for c in centros])); cy = float(np.median([c[1] for c in centros]))
        todos = np.vstack(pix)
        lat_m, lon_m = nhi.xy_a_latlon(crs0, cx, cy)
        vx, vy = nhi._transformador("EPSG:4326", crs0).transform(lon, lat)
        out.update(lat_medido=round(float(lat_m), 6), lon_medido=round(float(lon_m), 6),
                   dispersion_mediana_m=round(float(np.median([math.hypot(a - cx, b - cy) for a, b in centros])), 1),
                   p95_dist_m=round(float(np.percentile(np.hypot(todos[:, 0] - cx, todos[:, 1] - cy), 95)), 1),
                   dist_al_vent_m=round(math.hypot(vx - cx, vy - cy), 1))
    return out


def bloque_yaml(medidas, crateres):
    lineas, revisar = [], []
    for m in medidas:
        if m["volcan"] == "Villarrica":
            continue                                    # control: Villarrica ya tiene su área desde S230
        aid, nombre = ID[m["volcan"]]
        c = crateres[m["volcan"]]
        p = proponer_area(m, c)
        if p["calor_fuera_del_radio"]:
            revisar.append(f"{m['volcan']}: percentil 95 del calor a {m['p95_dist_m']} m, radio del cráter {c['radio_m']} m")
            continue
        if p["superficie_caliente"] == "medida":
            fuente = (f"Centro medido en S231 con scripts/medir_centros_nhi.py sobre {m['n_con_nhi']} tomas Sentinel-2 L1C con "
                      f"píxeles NHI de {m['n_revisadas']} revisadas ({m['desde']} a {m['hasta']}, nubes de escena < 60 %, "
                      f"tesela {m['tesela']}): mediana del centroide pesado por la radiancia de 2,2 um, dispersión "
                      f"mediana {m['dispersion_mediana_m']} m, a {m['dist_al_vent_m']} m del punto vent de volcanoes.yaml; "
                      f"percentil 95 de la distancia de los píxeles NHI al centro, {m['p95_dist_m']} m.")
        else:
            n = m["n_con_nhi"]
            fuente = (f"{c['fuente_centro'][:1].upper()}{c['fuente_centro'][1:]}. Sin superficie caliente medida: {n} "
                      f"{'toma' if n == 1 else 'tomas'} con píxeles NHI de {m['n_revisadas']} revisadas ({m['desde']} a {m['hasta']}, "
                      f"scripts/medir_centros_nhi.py, S231).")
        # S231: foco y fuente_radio como campos propios, igual que lascar_crater y chillan_crater (#1404).
        que = {"domo": "complejo de domos", "lago_de_lava": "lago de lava"}.get(c["foco"], "cráter activo")
        lineas += [f"  - id: {aid}", f"    volcan: {m['volcan']}",
                   f'    nombre: "{nombre}, {que} (círculo de {p["radio_m"]} m)"',
                   f"    lat: {p['lat']}", f"    lon: {p['lon']}", "    forma: circulo", f"    radio_m: {p['radio_m']}",
                   f"    recorte_m: {p['recorte_m']}", f"    tesela: {m['tesela']}", '    desde: "2025-01-01"',
                   f"    superficie_caliente: {p['superficie_caliente']}", "    fuente_centro: >-",
                   *textwrap.wrap(fuente, 118, initial_indent="      ", subsequent_indent="      "),
                   f"    foco: {c['foco']}", "    fuente_radio: >-",
                   *textwrap.wrap(c["fuente_radio"][:1].upper() + c["fuente_radio"][1:] + ".", 118,
                                  initial_indent="      ", subsequent_indent="      ")]
    if revisar:
        raise ValueError("revisar a mano antes de escribir la configuración: " + "; ".join(revisar))
    return "\n".join(lineas) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("volcanes", nargs="*")
    ap.add_argument("--desde", default="2025-01-01"); ap.add_argument("--hasta")
    ap.add_argument("--salida"); ap.add_argument("--png")
    ap.add_argument("--yaml"); ap.add_argument("--crateres")
    a = ap.parse_args(argv)
    if a.yaml:
        sys.stdout.reconfigure(encoding="utf-8")
        crateres = yaml.safe_load(Path(a.crateres).read_text(encoding="utf-8"))
        print(bloque_yaml(json.loads(Path(a.yaml).read_text(encoding="utf-8")), crateres), end="")
        return 0
    cat = _catalogo()
    medidas = []
    for n in a.volcanes:
        m = medir(n, cat[n], a.desde, a.hasta, a.png)
        print(json.dumps({k: m[k] for k in ("volcan", "tesela", "n_revisadas", "n_con_nhi", "dispersion_mediana_m",
                                            "p95_dist_m", "dist_al_vent_m", "toma_mas_clara")}, ensure_ascii=False), flush=True)
        medidas.append(m)
        Path(a.salida).write_text(json.dumps(medidas, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
