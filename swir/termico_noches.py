# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/termico_noches.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Completar la serie térmica de laboratorio con las noches de Landsat 8/9 que faltan en Nevados de Chillán y
#                 Villarrica. No decide alertas ni cambia ningún valor publicado.
# Lógica        : lista en USGS M2M las escenas nocturnas que contienen el cráter, descarta las que ya están en la serie, lee la
#                 banda 10 en una caja de 14 km y la mide con swir/termico_landsat.py.
# Modelo/método : el mismo criterio sellado de la serie (experiments/_s244_landsat_termico/CRITERIO.md), sin ML.
# Límites       : los de swir/termico_landsat.py. Se corre a mano (termico-noches.yml) y deja el resultado como archivo de la
#                 corrida: entra al repo por PR.
# Datos entrada : Landsat 8/9 C2 nivel 1 (USGS M2M); data/laboratorio_termico/<área>/serie.json; swir/datos/termico_*.npz.
#                 SIN datos personales.
# Responsable   : laboratorio VRP Chile (S244). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Noches de Landsat que faltan en la serie térmica.

Uso: python -m swir.termico_noches --area chillan_crater --area villarrica_crater --desde 2025-12-28 --hasta 2026-12-27

POR QUÉ una noche que no se pudo leer sigue en `noches_sin_bajar`: que falte la imagen no quiere decir que no hubiera calor."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from swir.recorte import sin_url
from swir.termico_landsat import Geometria, juzgar, medir, reservas, texto_serie, una_por_paso

RAIZ = Path(__file__).resolve().parent.parent
AREAS = ("chillan_crater", "villarrica_crater")      # Láscar no tiene tomas nocturnas desde 2020
ARCHIVOS = {"b10": "_B10.TIF", "mtl": "_MTL.txt"}
MAX_MIN = 60


def geometria(area):
    g = np.load(Path(__file__).resolve().parent / "datos" / f"termico_{area}.npz")
    return Geometria(g["z"], g["x0"], g["y0"], g["cx"], g["cy"], float(g["radio_m"]), int(g["epsg"]))


def ruta_serie(area, raiz=RAIZ):
    return Path(raiz) / "data" / "laboratorio_termico" / area / "serie.json"


def _paso(id_):
    p = id_.split("_")
    return p[3], p[0]


def _iso(f):
    return f"{f[:4]}-{f[4:6]}-{f[6:]}"


def leer_escena(item, cliente, geo):
    """(temperatura de brillo de B10 en °C, fecha UTC) de una escena nocturna."""
    from swir import lector_landsat as ll
    from swir.noche_landsat import _leer_banda
    id_ = item["id_escena"]
    urls = cliente.urls(item["entity_id"], id_, ARCHIVOS)
    faltan = sorted(set(ARCHIVOS) - set(urls))
    if faltan:
        raise RuntimeError(f"USGS no entregó {faltan}")
    texto = ll._bajar_mtl(urls["mtl"], id_)
    if id_ not in texto:
        raise RuntimeError("el MTL bajado es de otra escena")
    mtl = ll.parsear_mtl(texto)
    v = lambda k: ll.valor_mtl(mtl, k)
    if float(v("SUN_ELEVATION")) >= 0:
        raise ValueError("no es una escena nocturna")
    rad = ll.dn_a_radiancia_landsat(_leer_banda(urls["b10"], "B10", geo), v("RADIANCE_MULT_BAND_10"), v("RADIANCE_ADD_BAND_10"))
    return ll.temperatura_brillo(rad, v("K1_CONSTANT_BAND_10"), v("K2_CONSTANT_BAND_10")) - 273.15, ll.fecha_utc_mtl(mtl)


def correr(serie, geo, escenas, leer, max_s=MAX_MIN * 60, reloj=time.monotonic, pausa=15, intentos=2):
    """Agrega a `serie` las noches que faltan, de la más nueva a la más vieja. Devuelve {leidas, fallas, quedan, codigo}.

    POR QUÉ se detiene ante RATE_LIMIT: la cuenta de USGS es la misma de otros flujos; insistir los apaga a todos (S231)."""
    t0 = reloj()
    hay = {_paso(t["id"]) for t in serie["tomas"] if not t["dia"]}
    grupos = {}
    for e in escenas:
        if _paso(e["id_escena"]) not in hay:
            grupos.setdefault(_paso(e["id_escena"]), []).append({**e, "id": e["id_escena"]})
    leidas, fallas, hechos, parar = 0, [], 0, False
    for paso in sorted(grupos, reverse=True):
        if parar or reloj() - t0 > max_s:
            break
        resto, motivo = grupos[paso], None
        # Si la escena elegida no cubre el cráter o no se lee, se prueba la fila vecina del mismo paso.
        while resto and not parar:
            e = una_por_paso(resto)[0]
            resto = [x for x in resto if x is not e]
            for k in range(intentos):
                try:
                    tb, fecha = leer(e)
                    m = medir(tb, geo, False)
                    motivo = None if "t_max" in m else "la escena no trae datos en el cráter"
                    break
                except Exception as x:
                    motivo = sin_url(str(x))[:160] or type(x).__name__
                    parar = "RATE_LIMIT" in motivo.upper()
                    if parar:
                        break
                    if k < intentos - 1:
                        time.sleep(pausa)
            if motivo is None:
                serie["tomas"].append({"id": e["id"], "fecha_utc": fecha, "plataforma": "L" + e["id"][3], "dia": False, **m})
                serie["noches_sin_bajar"] = [d for d in serie["noches_sin_bajar"] if d != _iso(paso[0])]
                leidas += 1
                print(f"{e['id']}: {'despejada' if m['despejada'] else 'tapada'}, diferencia {m['dif']} °C", flush=True)
                break
            print(f"::warning::{e['id']}: {motivo}", flush=True)
        if motivo is not None:
            fallas.append({"id": e["id"], "motivo": motivo})
        if not parar:
            hechos += 1
    serie["tomas"].sort(key=lambda t: t["fecha_utc"])
    serie["veredicto"] = juzgar(serie["tomas"], serie["desde"], serie["hasta"])
    serie["reservas"] = reservas(serie)      # se levanta sola cuando ya no falta ninguna noche del último año
    quedan = len(grupos) - hechos
    return {"leidas": leidas, "fallas": fallas, "quedan": quedan, "codigo": int(bool(fallas or quedan))}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--area", action="append", choices=AREAS)
    p.add_argument("--desde", required=True)
    p.add_argument("--hasta", required=True)
    p.add_argument("--max-min", type=float, default=MAX_MIN)
    a = p.parse_args(argv)
    from swir.lector_landsat import ClienteM2M
    from swir.noche_landsat import buscar_noches
    fin, codigo = time.monotonic() + a.max_min * 60, 0
    # Una sola sesión para todo: dos ingresos a la vez bloquean la cuenta (S231). Sin credenciales corta aquí con SystemExit.
    with ClienteM2M() as cliente:
        for area in a.area or AREAS:
            ruta = ruta_serie(area)
            serie, geo = json.loads(ruta.read_text(encoding="utf-8")), geometria(area)
            escenas = buscar_noches(cliente, serie["area"], a.desde, a.hasta)
            if not escenas:
                print(f"::error::{area}: el catálogo no devolvió ninguna noche entre {a.desde} y {a.hasta}", flush=True)
                codigo = 1
                continue
            r = correr(serie, geo, escenas, lambda e: leer_escena(e, cliente, geo), max_s=max(0, fin - time.monotonic()))
            ruta.write_text(texto_serie(serie), encoding="utf-8", newline="\n")
            print(f"{area}: {r['leidas']} noches nuevas, {len(r['fallas'])} sin leer, {r['quedan']} sin alcanzar; "
                  f"de noche en 12 meses: {serie['veredicto']['12_meses']['noche']}", flush=True)
            codigo = codigo or r["codigo"]
            if any("RATE_LIMIT" in f["motivo"].upper() for f in r["fallas"]):
                print("::error::USGS puso límite a la cuenta: se detiene todo", flush=True)
                break
    return codigo


if __name__ == "__main__":
    sys.exit(main())
