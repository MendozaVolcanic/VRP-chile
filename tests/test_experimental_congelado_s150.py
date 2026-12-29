# -*- coding: utf-8 -*-
"""S150 - el laboratorio (`experimental`) queda congelado en la deteccion de produccion del 2026-10-09.

POR QUE. La replica va a cambiar para parecerse mas a MIROVA (conectiva max, sin Test 1, banda 22, etiqueta
MODIS desde el cumulo, quizas sin tope D9 ni compuerta D22), y casi todos esos cambios hacen que vea MENOS. El
laboratorio existe para ver lo que MIROVA no publica; como hereda de `mirova_equivalent`, sin valores propios se
arrastraria con la replica (es el defecto de S147 por otra puerta: un laboratorio mas ciego que el producto).

QUE MIDE: (1) hoy el laboratorio resuelve IGUAL que produccion en todo salvo nombre y directorio (no se
introdujo ninguna diferencia por accidente al congelarlo; EL DIA QUE LA REPLICA ADOPTE UN CAMBIO este test cae
a proposito y se reemplaza por la lista de diferencias declaradas entre los dos perfiles); (2) los parametros congelados tienen los valores de
produccion de hoy, resueltos como los resuelve el codigo (VRP_PROFILE, nunca leyendo el YAML: A89).

LAS DOS PREGUNTAS DEL INSTRUMENTO: si alguien borrara un valor congelado y la replica cambiara, el test 2
fallaria (resuelve el valor efectivo); si la resolucion de perfiles fallara, `_resolver` levanta un error y el
test cae en rojo, no en verde.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
COD = ("import json, pipeline.profile as p; print('@@' + json.dumps({k: repr(getattr(p, k)) for k in dir(p) "
       "if k.isupper() and k != 'VALID_PROFILES'}))")
CONGELADOS = {
    "ENABLE_TEST1_PATH": "True",
    "ENABLE_TESTS_23_PROSE_BRANCH": "False",
    "ENABLE_TESTS_23_NO_BT_GATE_VIIRS375": "False",
    "ENABLE_MODIS_B22_PRIMARY": "False",
    "ENABLE_MODIS_DISTANCE_CLASS_FROM_CLUSTER": "False",
    "PATH_D_ONLY_CAP_MW": "5.0",
}


def _resolver(nombre):
    out = subprocess.run([sys.executable, "-c", COD], capture_output=True, text=True, cwd=RAIZ,
                         env=dict(os.environ, VRP_PROFILE=nombre, PYTHONIOENCODING="utf-8"), check=True).stdout
    return json.loads([l for l in out.splitlines() if l.startswith("@@")][0][2:])


# S153: la replica adopto K (regla #848). Como anunciaba el docstring, el test que exigia laboratorio == produccion
# cayo a proposito y se reemplaza por la lista DECLARADA de diferencias: exactamente los tres flags de K.
# S172 (encendido de MOD-D, decisión de Nicolás del 2026-10-31): producción enciende la vía «código MIROVA» en MODIS
# y el laboratorio la declara apagada (sigue en C0, es la sombra de K), así que también difieren en ese flag.
# S177 B1 (encendido de la vía de VIIRS 375): lo mismo con esa vía; el laboratorio la declara apagada.
# S177 B2 (encendido de la vía de VIIRS 750): lo mismo con esa vía; el laboratorio la declara apagada.
# ⚠️ S193 (A113; A/B #813, decisión de Nicolás del 2026-11-21): producción enciende el día de MODIS y este perfil lo
# declara apagado (no se midió de día), así que también difieren en ese flag. Texto original: sin ENABLE_DAYTIME_MODIS.
DIFERENCIAS_DECLARADAS = {"ENABLE_TEST1_PATH", "ENABLE_TESTS_23_PROSE_BRANCH", "ENABLE_MODIS_B22_PRIMARY",
                          "ENABLE_MODIS_CODIGO_MIROVA", "ENABLE_V375_CODIGO_MIROVA", "ENABLE_V750_CODIGO_MIROVA",
                          "ENABLE_DAYTIME_MODIS",
                          # ⚠️ S216 (A113; D-10, #813, decisión de Nicolás del 2026-12-09): lo mismo con el día de VIIRS.
                          "ENABLE_DAYTIME_VIIRS",
                          # S250: producción enciende nueve reglas de MIROVA (D42 a D45 y D47) y este perfil las declara apagadas.
                          "ENABLE_V375_TECHO_367K", "ENABLE_V375_CAJA_CENTRO", "ENABLE_V375_CAJA_CAULLE",
                          "ENABLE_V375_DIA_20_15", "ENABLE_V375_PISO_DIA_004", "ENABLE_VIIRS_FONDO_DESDE_SUR",
                          "MODIS_BANDA32_NOCHE", "MODIS_BANDA32_DIA", "ENABLE_MODIS_CAJA_PROPIA",
                          # S251: y las cuatro del borde de la escena (D48 y D49).
                          "ENABLE_MODIS_RECORTE_CUADRO", "ENABLE_V375_RECORTE_CUADRO",
                          "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA", "ENABLE_MODIS_FONDO_NULO_POR_VECINAS"}


def test_el_laboratorio_difiere_de_produccion_solo_en_lo_declarado():
    lab, prod = _resolver("experimental"), _resolver("mirova_equivalent")
    difieren = {k for k in set(lab) | set(prod) if lab.get(k) != prod.get(k)} - {"PROFILE_NAME", "DATA_SUBDIR"}
    assert difieren == DIFERENCIAS_DECLARADAS, difieren


def test_los_valores_congelados_son_los_de_produccion_del_2026_10_09():
    lab = _resolver("experimental")
    malos = {k: (lab.get(k), v) for k, v in CONGELADOS.items() if lab.get(k) != v}
    assert not malos, malos
