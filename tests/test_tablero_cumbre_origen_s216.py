# -*- coding: utf-8 -*-
"""S216, decisión 6 (verificador de #1251, D1): la marca «también hay calor en la cumbre» sigue a la clase.

POR QUÉ. Con enable_via_clase_desde_centro_grilla la vía decide cumbre o lejana midiendo desde (X0, Y0), el centro de la
grilla de MIROVA (decisión de Nicolás del 2026-12-09), mientras el dist_km de cada píxel sigue midiendo desde el cráter
(es lo que el tablero rotula «del cráter»). frontend/cumbre.js marcaba la pasada lejana si algún píxel caía a dist_km
<= inner_radius_km: con los dos orígenes mezclados, una pasada que la clase pone lejos porque su cúmulo está a 8,7 km
de (X0, Y0) encendía «también hay calor en la cumbre» con ese mismo cúmulo a 3,8 km del cráter, y el título decía «a
8,7 km del cráter» (escenario del verificador, D:/vrp-trabajo/temporales/s216/verif_1251/VEREDICTO.md). Ahora la marca
compara con el radio la distancia de cada píxel desde el MISMO origen que la clase (dist_clase_km cuando el record la
trae) y el título dice desde dónde se mide el radio; las distancias «del cráter» del texto son al cráter.

Records sin el campo nuevo (toda la historia publicada) se marcan como siempre (lo vigila tests/test_tablero_cumbre_s194.py).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MODULO = RAIZ / "frontend" / "cumbre.js"
INNER = 7.0

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(cuerpo, datos):
    js = ("'use strict';\nconst C = require(" + json.dumps(str(MODULO)) + ");\n"
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + cuerpo)
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _rec(pixeles, final_km, centroide_km=8.7):
    """Record como lo escribe la vía con el flag encendido (mirova_v750_codigo.procesar_grilla con pos_clase)."""
    return {"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-09 06:00", "via_codigo_mirova": True, "vrp_mw": 0.5,
            "distance_class": "far", "origen_dist_clase": "centro_grilla_x0y0", "final_hotspot_dist_km": final_km,
            "primary_cluster": {"vrp_mw": 0.5, "n_pixels": len(pixeles), "centroid_dist_km": centroide_km,
                                "centroid_dist_vent_km": final_km},
            "anomaly_pixels": pixeles}


# El único cúmulo de la pasada: a 3,8 km del cráter y 8,7 de (X0, Y0); la clase lo pone lejos.
SOLO_LEJANO = _rec([{"lat": 0, "lon": 0, "dist_km": 3.8, "dist_clase_km": 8.7, "bt_k": 330.0}], 3.8)
# Cúmulo lejano a 12 km del cráter (13 de X0Y0) y un píxel tibio a 6,5 km de (X0, Y0), que está a 9 km del cráter.
CON_CUMBRE = _rec([{"lat": 0, "lon": 0, "dist_km": 12.0, "dist_clase_km": 13.0, "bt_k": 330.0},
                   {"lat": 0, "lon": 0, "dist_km": 9.0, "dist_clase_km": 6.5, "bt_k": 300.0}], 12.0, 13.0)

CUERPO = ("const out = DATOS.map(r => { const m = C.calorEnCumbre(r, %s); "
          "return {m, titulo: C.tituloCumbre(m, r, %s), texto: C.textoCumbre(m)}; });\n"
          "process.stdout.write(JSON.stringify(out));" % (INNER, INNER))


def test_no_marca_cumbre_con_el_mismo_cumulo_que_la_clase_pone_lejos():
    (r,) = _node(CUERPO, [SOLO_LEJANO])
    assert r["m"] is None


def test_marca_con_un_pixel_dentro_del_radio_medido_desde_el_origen_de_la_clase():
    (r,) = _node(CUERPO, [CON_CUMBRE])
    assert r["m"] is not None and r["m"]["n"] == 1
    t = r["titulo"]
    # el radio dice desde dónde se mide, y las distancias que se rotulan «del cráter» son al cráter
    assert "centro de la grilla de MIROVA" in t
    # S216 (re-verificación, R1): el «por eso lejos» va con la distancia del centro; la del cráter entre paréntesis
    assert "a 13 km del centro de la grilla de MIROVA (12 km del cráter)" in t, t
    assert "a 12 km del cráter y por eso" not in t
    assert "a 6,5 km de ese centro (9,0 km del cráter)" in t, t


def test_control_sin_el_campo_nuevo_la_marca_es_la_de_siempre():
    """Un record de la historia (sin origen_dist_clase ni dist_clase_km) marca con dist_km, como antes."""
    viejo = {k: v for k, v in SOLO_LEJANO.items() if k != "origen_dist_clase"}
    viejo["anomaly_pixels"] = [{"lat": 0, "lon": 0, "dist_km": 3.8, "bt_k": 330.0}]
    (r,) = _node(CUERPO, [viejo])
    assert r["m"] is not None and r["m"]["n"] == 1
    assert "centro de la grilla" not in r["titulo"]
