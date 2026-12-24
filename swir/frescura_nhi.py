# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/frescura_nhi.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Que una corrida verde del laboratorio NHI garantice datos recientes: si la última toma de un
#                 área es más vieja que el máximo de config/laboratorio_nhi.yaml, la corrida queda roja.
# Lógica        : lee data/laboratorio_nhi/<id>/serie.json de cada área, toma la fecha de la última toma
#                 Sentinel-2 y la de la última Landsat (sólo si el área ya tuvo alguna) y las compara con ahora. S236:
#                 también queda roja si una toma lleva max_dias_toma_fallando días sin poder leerse, o si está por
#                 salir de la ventana diaria, y se sigue reintentando; las que ya salieron de la ventana se listan como advertencia.
# Modelo/método : regla de vigilancia determinística, sin ML. No decide alertas volcánicas.
# Datos entrada : las series del laboratorio. SIN datos personales.
# Responsable   : laboratorio VRP Chile (S231). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Compuerta de frescura del laboratorio NHI (detector de pipeline zombie dentro de la corrida).

Uso: python -m swir.frescura_nhi [--volcan Lascar]     (sale 1 si algún área está atrasada)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import yaml

from swir.laboratorio_nhi import paso_de_id

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config" / "laboratorio_nhi.yaml"


def leer_config():
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def _ultima(tomas, landsat):
    f = [t["fecha_utc"] for t in tomas if (t.get("sensor", "S2") != "S2") == landsat]
    return max(f) if f else None


# POR QUÉ Landsat sólo en áreas que ya tuvieron alguna toma: un área chica en el borde de una escena puede no tener
# nunca Landsat completo; exigirlo pintaría de rojo todos los días. Una caída total de Landsat igual se ve en las áreas
# que sí lo tenían.
def evaluar(areas, raiz, ahora, max_dias_s2, max_dias_landsat=None):
    problemas = []
    for a in areas:
        ruta = Path(raiz) / "data" / "laboratorio_nhi" / a["id"] / "serie.json"
        if not ruta.exists():
            problemas.append(f"{a['id']}: no tiene serie.json")
            continue
        tomas = json.loads(ruta.read_text(encoding="utf-8")).get("tomas", [])
        for landsat, maximo, nombre in ((False, max_dias_s2, "Sentinel-2"), (True, max_dias_landsat, "Landsat")):
            u = _ultima(tomas, landsat)
            if maximo is None or (landsat and u is None):
                continue
            if u is None:
                problemas.append(f"{a['id']}: sin tomas {nombre}")
                continue
            dias = (ahora - dt.datetime.fromisoformat(u.replace("Z", "+00:00"))).total_seconds() / 86400
            if dias > maximo:
                problemas.append(f"{a['id']}: última toma {nombre} del {u[:10]}, hace {dias:.1f} días (máximo {maximo})")
    return problemas


# POR QUÉ dos listas: la que se sigue reintentando todavía se puede salvar (rojo); la que salió de la ventana diaria ya no
# se reintenta sola, y un rojo permanente por ella taparía las fallas nuevas. Esa queda anotada y como advertencia, y se
# recupera a mano con --desde y --hasta.
DIAS_SIN_REINTENTO = 3
DIAS_VENTANA_S2, DIAS_VENTANA_LANDSAT = 15, 30       # lo que mira hacia atrás la corrida diaria (laboratorio_nhi.py)
AVISO_ANTES_DE_SALIR = 3


def fallidas(areas, raiz, ahora, max_dias):
    """(siguen fallando hace max_dias o más, ya no se reintentan), un texto por toma y área."""
    siguen, perdidas = [], []
    hace = lambda s: (ahora - dt.datetime.fromisoformat(s.replace("Z", "+00:00"))).total_seconds() / 86400
    for a in areas:
        ruta = Path(raiz) / "data" / "laboratorio_nhi" / a["id"] / "serie.json"
        if not ruta.exists():
            continue
        for i, f in json.loads(ruta.read_text(encoding="utf-8")).get("tomas_fallidas", {}).items():
            ventana = DIAS_VENTANA_S2 if i.startswith("S2") else DIAS_VENTANA_LANDSAT
            # POR QUÉ también por la edad de la toma: si llegó tarde al catálogo, o el flujo estuvo sin correr, no
            # alcanza a fallar max_dias días antes de salir de la ventana y se perdería con todo en verde.
            por_salir = hace(paso_de_id(i)[0] + "T00:00:00Z") >= ventana - AVISO_ANTES_DE_SALIR
            texto = f"{a['id']}: la toma {i} falla desde el {f['primera_utc'][:10]} ({f['dias']} días con falla, última el {f['ultima_utc'][:10]}): {f['error']}"
            if hace(f["ultima_utc"]) > DIAS_SIN_REINTENTO:
                perdidas.append(texto + ". Ya no se reintenta sola")
            elif por_salir or hace(f["primera_utc"]) >= max_dias:
                siguen.append(texto)
    return siguen, perdidas


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--volcan")
    a = p.parse_args(argv)
    cfg = leer_config()
    areas = [x for x in cfg["areas"] if not a.volcan or x["volcan"] == a.volcan]
    if not areas:
        print(f"volcán sin áreas: {a.volcan}")
        return 2
    fr = cfg["frescura"]
    ahora = dt.datetime.now(dt.timezone.utc)
    pr = evaluar(areas, RAIZ, ahora, fr["max_dias_s2"], fr.get("max_dias_landsat"))
    siguen, perdidas = fallidas(areas, RAIZ, ahora, fr.get("max_dias_toma_fallando", 5))
    pr += siguen
    for x in perdidas:
        print(f"::warning::{x}", flush=True)
    for x in pr:
        print(f"::error::{x}", flush=True)
    print(f"frescura: {len(areas)} áreas, {len(pr)} con problema", flush=True)
    return 1 if pr else 0


if __name__ == "__main__":
    sys.exit(main())
