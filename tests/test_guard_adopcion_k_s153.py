# -*- coding: utf-8 -*-
"""S153 - adopcion de K en la replica (regla experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md, PR #848).

POR QUE. K (sin el Test 1 integrado, conectiva `max` de Coppola 2016a, banda 22 primaria en MODIS) cumplio la
regla aprobada por Nicolas antes de evaluar V2: no pierde ninguna alerta protegida y baja la publicacion donde MIROVA
no vio nada de 85 a 4 % en VIIRS 375 (experiments/_s153_fk_v2/). Este guard fija los tres flags tal como los resuelve
el codigo (VRP_PROFILE, nunca el YAML: A89), para que una edicion suelta del perfil no revierta la adopcion sin
pasar por el tag pre-s153-adopcion-k y un git revert.

Y fija la diferencia DECLARADA con el laboratorio: `experimental` quedo congelado en la deteccion del 2026-10-09
(S150, #771) y hace de sombra de la adopcion (regla §4.9), asi que difiere de produccion exactamente en estos tres
flags, ni uno mas ni uno menos.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
COD = ("import json, pipeline.profile as p; print('@@' + json.dumps({k: repr(getattr(p, k)) for k in dir(p) "
       "if k.isupper() and k != 'VALID_PROFILES'}))")
K = {"ENABLE_TEST1_PATH": "False", "ENABLE_TESTS_23_PROSE_BRANCH": "True", "ENABLE_MODIS_B22_PRIMARY": "True"}


def _resolver(nombre):
    out = subprocess.run([sys.executable, "-c", COD], capture_output=True, text=True, cwd=RAIZ,
                         env=dict(os.environ, VRP_PROFILE=nombre, PYTHONIOENCODING="utf-8"), check=True).stdout
    return json.loads([l for l in out.splitlines() if l.startswith("@@")][0][2:])


def test_produccion_resuelve_los_tres_flags_de_k():
    prod = _resolver("mirova_equivalent")
    malos = {k: (prod.get(k), v) for k, v in K.items() if prod.get(k) != v}
    assert not malos, malos


def test_el_brazo_k_del_ab_y_produccion_son_la_misma_deteccion():
    """El perfil adoptado es el mismo que se midio (brazo _s149_ab_sin_test1_b22_max), salvo nombre y directorio."""
    brazo, prod = _resolver("_s149_ab_sin_test1_b22_max"), _resolver("mirova_equivalent")
    difieren = {k for k in set(brazo) | set(prod) if brazo.get(k) != prod.get(k)} - {"PROFILE_NAME", "DATA_SUBDIR"}
    # ⚠️ S193 (A113; A/B #813, decisión de Nicolás del 2026-11-21): producción enciende el día de MODIS y el brazo, medido
    # sólo de noche, lo declara apagado. La detección de noche sigue siendo la misma. Texto original: `assert not difieren`.
    # ⚠️ S216 (A113; D-10, #813, decisión de Nicolás del 2026-12-09): lo mismo con el día de VIIRS. Texto anterior:
    # `assert difieren == {"ENABLE_DAYTIME_MODIS"}`.
    assert difieren == {"ENABLE_DAYTIME_MODIS", "ENABLE_DAYTIME_VIIRS"}, difieren
    assert (brazo["ENABLE_DAYTIME_MODIS"], prod["ENABLE_DAYTIME_MODIS"]) == ("False", "True")
    assert (brazo["ENABLE_DAYTIME_VIIRS"], prod["ENABLE_DAYTIME_VIIRS"]) == ("False", "True")


def test_el_laboratorio_difiere_de_produccion_exactamente_en_k():
    # S172 (encendido de MOD-D, decisión de Nicolás del 2026-10-31; mini auditoría MA172-103): producción enciende la
    # vía «código MIROVA» en MODIS y el laboratorio la declara apagada (sigue congelado en C0, sombra de K), así que
    # también difieren en ese flag. La diferencia de K sigue entera.
    lab, prod = _resolver("experimental"), _resolver("mirova_equivalent")
    difieren = {k for k in set(lab) | set(prod) if lab.get(k) != prod.get(k)} - {"PROFILE_NAME", "DATA_SUBDIR"}
    # S177 B1 (encendido de la vía de VIIRS 375): lo mismo con esa vía, que el laboratorio declara apagada.
    # S177 B2 (encendido de la vía de VIIRS 750): lo mismo con esa vía, que el laboratorio declara apagada.
    # ⚠️ S193 (A113; A/B #813, decisión de Nicolás del 2026-11-21): producción enciende el día de MODIS y este perfil lo
    # declara apagado (no se midió de día), así que también difieren en ese flag. Texto original: sin ENABLE_DAYTIME_MODIS.
    # ⚠️ S216 (A113; D-10, #813, decisión de Nicolás del 2026-12-09): lo mismo con el día de VIIRS.
    assert difieren == set(K) | {"ENABLE_MODIS_CODIGO_MIROVA", "ENABLE_V375_CODIGO_MIROVA",
                                 "ENABLE_V750_CODIGO_MIROVA", "ENABLE_DAYTIME_MODIS", "ENABLE_DAYTIME_VIIRS",
                                 # S250: producción enciende nueve reglas de MIROVA (D42 a D45 y D47) y este perfil las declara apagadas.
                                 "ENABLE_V375_TECHO_367K", "ENABLE_V375_CAJA_CENTRO", "ENABLE_V375_CAJA_CAULLE",
                                 "ENABLE_V375_DIA_20_15", "ENABLE_V375_PISO_DIA_004", "ENABLE_VIIRS_FONDO_DESDE_SUR",
                                 "MODIS_BANDA32_NOCHE", "MODIS_BANDA32_DIA", "ENABLE_MODIS_CAJA_PROPIA",
                                 # S251: y las cuatro del borde de la escena (D48 y D49).
                                 "ENABLE_MODIS_RECORTE_CUADRO", "ENABLE_V375_RECORTE_CUADRO",
                                 "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA", "ENABLE_MODIS_FONDO_NULO_POR_VECINAS"}, difieren
    assert (lab["ENABLE_DAYTIME_MODIS"], prod["ENABLE_DAYTIME_MODIS"]) == ("False", "True")
    assert (lab["ENABLE_MODIS_CODIGO_MIROVA"], prod["ENABLE_MODIS_CODIGO_MIROVA"]) == ("False", "True")
    assert (lab["ENABLE_V375_CODIGO_MIROVA"], prod["ENABLE_V375_CODIGO_MIROVA"]) == ("False", "True")
    assert (lab["ENABLE_V750_CODIGO_MIROVA"], prod["ENABLE_V750_CODIGO_MIROVA"]) == ("False", "True")
