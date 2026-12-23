# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/frescura_nhi.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Que una corrida verde del laboratorio NHI garantice datos recientes: si la última toma de un
#                 área es más vieja que el máximo de config/laboratorio_nhi.yaml, la corrida queda roja.
# Lógica        : lee data/laboratorio_nhi/<id>/serie.json de cada área, toma la fecha de la última toma
#                 Sentinel-2 y la de la última Landsat (sólo si el área ya tuvo alguna) y las compara con ahora.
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
    pr = evaluar(areas, RAIZ, dt.datetime.now(dt.timezone.utc), fr["max_dias_s2"], fr.get("max_dias_landsat"))
    for x in pr:
        print(f"::error::{x}", flush=True)
    print(f"frescura: {len(areas)} áreas, {len(pr)} con problema", flush=True)
    return 1 if pr else 0


if __name__ == "__main__":
    sys.exit(main())
