# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/comparar_variantes_nhi.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Comparar cada variante activa del NHI contra v1.5 en las mismas tomas y áreas. No decide alertas ni
#                 cambia ningún valor publicado.
# Lógica        : por área, (1) píxeles de cada una y tomas en que difieren; (2) tomas limpias (menos de la mitad del
#                 área brillante): acuerdo en presencia de píxeles NHI y mediana de la diferencia de conteo; (3) tomas
#                 que v1.5 da como no observables: en cuántas marca algo la variante; (4) áreas sin superficie caliente
#                 medida: tomas con píxeles (falsas alarmas probables) de la variante y de v1.5.
# Modelo/método : conteos sobre data/laboratorio_nhi/<id>/serie.json, sin ML.
# Datos entrada : las series del laboratorio. SIN datos personales.
# Responsable   : laboratorio VRP Chile (S234). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Comparación de variantes del NHI contra v1.5 (escribe data/laboratorio_nhi/comparacion_variantes.json)."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config" / "laboratorio_nhi.yaml"
FRAC_TAPADA = 0.5          # el mismo corte del visor para «no observable» (FRAC_705 de nhi.js)


def leer_config():
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


# POR QUÉ el control en áreas sin superficie caliente: «ve más lava» también puede ser «marca nube iluminada como
# calor». Una variante que gana píxeles y a la vez marca donde nunca hubo calor no está viendo mejor.
def comparar(series_por_area, vid):
    filas = []
    for aid, (area, serie) in series_por_area.items():
        tomas = [t for t in serie.get("tomas", []) if vid in (t.get("variantes") or {})]
        n_var = lambda t: t["variantes"][vid]["n_total"]
        limpias = [t for t in tomas if (t.get("frac_area_brillante") or 0) < FRAC_TAPADA]
        tapadas = [t for t in tomas if t["n_total"] == 0 and (t.get("frac_area_brillante") or 0) >= FRAC_TAPADA]
        fria = area.get("superficie_caliente") == "no_medida"
        filas.append({
            "area": aid, "superficie_caliente": area.get("superficie_caliente"), "tomas_comunes": len(tomas),
            "pixeles_v15": sum(t["n_total"] for t in tomas), "pixeles_variante": sum(n_var(t) for t in tomas),
            "tomas_con_diferencia": sum(n_var(t) != t["n_total"] for t in tomas), "limpias": len(limpias),
            "acuerdo_presencia_limpias": (round(sum((t["n_total"] > 0) == (n_var(t) > 0) for t in limpias) / len(limpias), 3)
                                          if limpias else None),
            "mediana_dif_n_total_limpias": (statistics.median(n_var(t) - t["n_total"] for t in limpias)
                                            if limpias else None),
            "tapadas_v15": len(tapadas), "tapadas_con_pixeles_variante": sum(n_var(t) > 0 for t in tapadas),
            "con_pixeles_variante_sin_superficie_caliente": sum(n_var(t) > 0 for t in tomas) if fria else None,
            "con_pixeles_v15_sin_superficie_caliente": sum(t["n_total"] > 0 for t in tomas) if fria else None,
        })
    return filas


def main(argv=None):
    argparse.ArgumentParser().parse_args(argv)
    cfg = leer_config()
    activas = list(cfg.get("variantes_activas") or [])
    if not activas:
        print("sin variantes activas: no hay comparación", flush=True)
        return 0
    base = RAIZ / "data" / "laboratorio_nhi"
    series = {}
    for a in cfg["areas"]:
        ruta = base / a["id"] / "serie.json"
        if ruta.exists():
            series[a["id"]] = (a, json.loads(ruta.read_text(encoding="utf-8")))
    salida = {"esquema": "lab-nhi-comparacion-v1",
              "generado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "criterio_tapada": f"frac_area_brillante >= {FRAC_TAPADA} y v1.5 sin píxeles",
              "variantes": {vid: comparar(series, vid) for vid in activas}}
    ruta = base / "comparacion_variantes.json"
    # POR QUÉ: si los conteos no cambian se conserva la hora anterior; la hora sola no es un cambio y no hay commit.
    if ruta.exists():
        previa = json.loads(ruta.read_text(encoding="utf-8"))
        if {**previa, "generado_utc": None} == {**salida, "generado_utc": None}:
            salida["generado_utc"] = previa.get("generado_utc")
    ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"comparación escrita para {activas}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
