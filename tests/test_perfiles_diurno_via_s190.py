# -*- coding: utf-8 -*-
"""S190, adenda V (experiments/_s190_diurno/ADENDA_VIA.md, sellada): los brazos del A/B diurno sobre la vía.

POR QUÉ. El A/B sólo mide la palanca si el control ES producción (la vía en los tres sensores) y el brazo diurno
difiere de él sólo en los dos flags del día. Se comprueba resolviendo TODAS las constantes de pipeline.profile, no
leyendo el YAML (A89), y con el aislamiento de directorio que exige A47.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTROL, DIURNO = "_s190_ab_diurno_via_control", "_s190_ab_diurno_via_on"

_RESOLVER = """
import importlib, json, os, sys
out = {}
for n in sys.argv[1:]:
    os.environ["VRP_PROFILE"] = n
    import pipeline.profile as p
    p = importlib.reload(p)
    out[n] = {k: repr(getattr(p, k)) for k in dir(p) if k.isupper()}
print("@@" + json.dumps(out))
"""


def _resolver(*nombres):
    r = subprocess.run([sys.executable, "-c", _RESOLVER, *nombres], capture_output=True, text=True, cwd=ROOT,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"), check=True)
    return json.loads([l for l in r.stdout.splitlines() if l.startswith("@@")][0][2:])


def _distintos(a, b):
    return {k for k in set(a) | set(b) if a.get(k) != b.get(k)}


def test_los_perfiles_escriben_en_su_propio_directorio():
    for n in (CONTROL, DIURNO):
        cfg = yaml.safe_load((ROOT / "pipeline" / "profiles" / f"{n}.yaml").read_text(encoding="utf-8"))
        assert cfg["extends"] == "mirova_equivalent"
        assert cfg["output"]["data_subdir"] == n


def test_control_es_produccion_y_diurno_difiere_solo_en_los_dos_flags_del_dia():
    res = _resolver("mirova_equivalent", CONTROL, DIURNO)
    prod, c, d = res["mirova_equivalent"], res[CONTROL], res[DIURNO]
    assert len(prod) > 100
    # ⚠️ S193 (A113; A/B #813, decisión de Nicolás del 2026-11-21): producción enciende el día de MODIS con el
    # resultado de este A/B, así que el control (producción de cuando se midió, sólo de noche) deja de ser producción
    # justo en ese flag. Base nueva: control = producción menos el día de MODIS, y nada más; el brazo diurno sigue
    # difiriendo del control sólo en los dos flags del día. Texto original: `_distintos(prod, c) == {"PROFILE_NAME",
    # "DATA_SUBDIR"}` (el control ERA producción).
    # ⚠️ S216 (A113; D-10, #813, decisión de Nicolás del 2026-12-09): producción enciende también el día de VIIRS y el
    # control lo declara apagado, así que difieren en los dos flags del día. Texto original: control = producción menos
    # el día de MODIS, con `prod["ENABLE_DAYTIME_VIIRS"] == c["ENABLE_DAYTIME_VIIRS"] == "False"`.
    # ⚠️ S216 (A113; decisión 6 del acta S213, Nicolás 2026-12-09): producción mide la clase cumbre o lejana desde
    # (X0, Y0) sólo hacia adelante; este brazo ya medido lo declara apagado (A117), así que también difiere ahí. Texto
    # anterior: {"PROFILE_NAME", "DATA_SUBDIR", "ENABLE_DAYTIME_MODIS"}. (Unión de #1251 y #1254 al mergear.)
    # ⚠️ S217 (A113; A45 de Nicolás del 2026-12-10, tag pre-s217-saturacion-v375): producción lleva las I04 saturadas de
    # VIIRS 375 al techo del sensor; este brazo ya medido lo declara apagado, así que también difiere ahí. Texto
    # anterior: el mismo conjunto sin "ENABLE_V375_SATURADAS_AL_TECHO".
    # S248 (A45 del 2026-12-28): producción traza los triángulos de VIIRS en grados; este brazo ya medido, en metros.
    assert _distintos(prod, c) == {"PROFILE_NAME", "DATA_SUBDIR", "ENABLE_DAYTIME_MODIS", "ENABLE_DAYTIME_VIIRS",
                                   "ENABLE_VIA_CLASE_DESDE_CENTRO_GRILLA", "ENABLE_V375_SATURADAS_AL_TECHO",
                                   "ENABLE_VIIRS_TRIANGULOS_EN_GRADOS", "ENABLE_MODIS_FILAS_GRADOS_FONDO",
                                   # S250: producción enciende nueve reglas de MIROVA (D42 a D45 y D47) y este perfil las declara apagadas.
                                   "ENABLE_V375_TECHO_367K", "ENABLE_V375_CAJA_CENTRO", "ENABLE_V375_CAJA_CAULLE",
                                   "ENABLE_V375_DIA_20_15", "ENABLE_V375_PISO_DIA_004", "ENABLE_VIIRS_FONDO_DESDE_SUR",
                                   "MODIS_BANDA32_NOCHE", "MODIS_BANDA32_DIA", "ENABLE_MODIS_CAJA_PROPIA",
                                   # S251: y las cuatro del borde de la escena (D48 y D49).
                                   "ENABLE_MODIS_RECORTE_CUADRO", "ENABLE_V375_RECORTE_CUADRO",
                                   "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA", "ENABLE_MODIS_FONDO_NULO_POR_VECINAS"}, \
        sorted(_distintos(prod, c))
    assert (prod["ENABLE_V375_SATURADAS_AL_TECHO"], c["ENABLE_V375_SATURADAS_AL_TECHO"]) == ("True", "False")
    assert (prod["ENABLE_VIA_CLASE_DESDE_CENTRO_GRILLA"], c["ENABLE_VIA_CLASE_DESDE_CENTRO_GRILLA"]) == ("True", "False")
    assert (prod["ENABLE_DAYTIME_MODIS"], c["ENABLE_DAYTIME_MODIS"]) == ("True", "False")
    assert (prod["ENABLE_DAYTIME_VIIRS"], c["ENABLE_DAYTIME_VIIRS"]) == ("True", "False")
    assert _distintos(c, d) == {"PROFILE_NAME", "DATA_SUBDIR", "ENABLE_DAYTIME_VIIRS", "ENABLE_DAYTIME_MODIS"}, \
        sorted(_distintos(c, d))
    for k in ("ENABLE_DAYTIME_VIIRS", "ENABLE_DAYTIME_MODIS"):
        assert (c[k], d[k]) == ("False", "True")
    for x in (c, d):
        for k in ("ENABLE_MODIS_CODIGO_MIROVA", "ENABLE_V375_CODIGO_MIROVA", "ENABLE_V750_CODIGO_MIROVA"):
            assert x[k] == "True", k
