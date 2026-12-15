# -*- coding: utf-8 -*-
"""Genera frontend/esquinas_grillas.js: las cuatro esquinas, en lat/lon WGS84, de la grilla UTM fija de MIROVA de cada
volcán y cada familia de sensor (S226, descarga de miniaturas y KMZ de las últimas pasadas).

POR QUÉ. Cada miniatura del panel «Últimas 10 pasadas» es el NTI de la grilla de MIROVA del volcán, un cuadrado UTM de
51 km de lado. Para ponerla en Google Earth bajo los píxeles alertados (GroundOverlay con gx:LatLonQuad) hay que saber
dónde caen sus cuatro esquinas. El navegador no tiene pyproj; en vez de portar la proyección inversa de UTM a
JavaScript, este script calcula las esquinas una vez con la misma regla que usa la vía (grilla_del_volcan de
pipeline/mirova_v750_codigo.py, que lee pipeline/grillas_mirova.yaml) y las deja en un archivo chico. Sólo display: no
cambia ninguna detección ni ningún valor publicado.

La esquina es el BORDE EXTERIOR de la grilla (no el centro de la celda extrema): oeste ul_x, este ul_x + n paso, norte
ul_y y sur ul_y - n paso, con ul_x, ul_y y n de grilla_del_volcan. Orden de gx:LatLonQuad: SO, SE, NE, NO.

Uso: python scripts/generar_esquinas_grillas.py            (escribe el archivo)
     python scripts/generar_esquinas_grillas.py --revisar  (sale 1 si el archivo no está al día)
Prueba: tests/test_miniaturas_descarga_s226.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from pipeline.mirova_v750_codigo import (PASO_MODIS_M, PASO_V375_M, PASO_V750_M,  # noqa: E402
                                         _referencias, grilla_del_volcan)

SALIDA = RAIZ / "frontend" / "esquinas_grillas.js"
# Familias de data/miniaturas/<volcán>/indice.json (pipeline/miniaturas.py, FAMILIAS) y el paso de su grilla.
PASOS = {"VIIRS375": PASO_V375_M, "VIIRS750": PASO_V750_M, "MODIS": PASO_MODIS_M}


def esquinas(volcan: str, paso: float) -> dict:
    """{epsg, paso, n, quad: [[lon, lat] SO, SE, NE, NO]} del borde exterior de la grilla."""
    from pyproj import Transformer
    g = grilla_del_volcan(volcan, paso_m=paso)
    t = Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True)
    oeste, norte = g["ul_x"], g["ul_y"]
    este, sur = oeste + g["n"] * paso, norte - g["n"] * paso
    quad = [t.transform(x, y) for x, y in ((oeste, sur), (este, sur), (este, norte), (oeste, norte))]
    return {"epsg": g["epsg"], "paso": paso, "n": g["n"],
            "quad": [[round(lon, 7), round(lat, 7)] for lon, lat in quad]}


def contenido() -> str:
    datos = {v: {fam: esquinas(v, paso) for fam, paso in PASOS.items()} for v in _referencias()}
    lineas = [
        "// GENERADO por scripts/generar_esquinas_grillas.py desde pipeline/grillas_mirova.yaml: no editar a mano.",
        "// FICHA (Resolución CPLT N°372): dato de presentación del tablero; no detecta ni cambia ningún valor publicado.",
        "// POR QUÉ: las 4 esquinas (borde exterior, lon/lat WGS84, orden SO, SE, NE, NO) de la grilla UTM fija de MIROVA",
        "// de cada volcán y sensor, para poner la miniatura de cada pasada en Google Earth (frontend/miniaturas.js).",
        "// Prueba: tests/test_miniaturas_descarga_s226.py",
        "(function (raiz) {",
        "  const E = {",
    ]
    for v, fams in datos.items():
        lineas.append("    " + json.dumps(v) + ": " + json.dumps(fams, separators=(",", ":")) + ",")
    lineas += [
        "  };",
        "  if (typeof module !== \"undefined\" && module.exports) { module.exports = E; return; }",
        "  raiz.EsquinasGrillas = E;",
        "})(typeof window !== \"undefined\" ? window : this);",
        "",
    ]
    return "\n".join(lineas)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):   # consola de Windows en cp1252: los mensajes llevan tildes
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--revisar", action="store_true", help="no escribe; sale 1 si el archivo no está al día")
    a = ap.parse_args()
    texto = contenido()
    if a.revisar:
        al_dia = SALIDA.exists() and SALIDA.read_text(encoding="utf-8") == texto
        print("al día" if al_dia else "DESACTUALIZADO: correr scripts/generar_esquinas_grillas.py")
        return 0 if al_dia else 1
    SALIDA.write_text(texto, encoding="utf-8", newline="\n")
    print(f"escrito {SALIDA} ({len(texto)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
