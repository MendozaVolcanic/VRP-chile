# -*- coding: utf-8 -*-
"""Resumen descriptivo del resultado de la vía rápida (anexo A), para el informe. No cambia el veredicto.
POR QUÉ: el informe da sensores, fechas, distancia al cráter y radio de cada unidad juzgada, y el mínimo de
confirmadas que habría hecho falta, sin transcribir números a mano.
Uso: python experiments/_s220_lab_swir/resumen_via_rapida.py resultado_via_rapida.json"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluar_swir as V  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
an = V.anclas()
for clase, clave in (("S", "unidades_S"), ("A", "unidades_A")):
    us = r[clave]
    print("== unidades %s: %d" % (clase, len(us)))
    for vol in ("NevadosDeChillan", "Villarrica"):
        u = [x for x in us if x["vol"] == vol]
        et = collections.Counter(x["etiqueta"] for x in u)
        print("  %s: %s | sensores juzgadas %s" % (vol, dict(et), dict(collections.Counter(
            x["b"] for x in u if x["etiqueta"] != V.SIN_DATO))))
        if clase == "S":
            for x in u:
                if x["etiqueta"] != V.SIN_DATO:
                    d = float(V.E._hav_km(x["lat"], x["lon"], an[vol][0], an[vol][1]))
                    print("    %s %-8s %-10s a %.2f km del cráter, radio %.2f, q %.3f" % (
                        x["noche"], x["b"], x["etiqueta"], d, x["radio_km"], x["q"]))
c = r["conjunto"]
qs = [x["q"] for x in r["unidades_S"] if x["vol"] in r["votan"] and x["etiqueta"] != V.SIN_DATO and x["q"] is not None]
cmin = next((k for k in range(len(qs) + 1) if V.p_poisson_binomial(k, qs) < V.ALFA), None)
print("conjunto que vota %s: J %d, C %d, p %.3f; mínimo de confirmadas para p < 0,05: %s; para CUMPLE: %s"
      % (r["votan"], c["J"], c["C"], c["p"], cmin, None if cmin is None else max(cmin, -(-c["J"] // 2))))
