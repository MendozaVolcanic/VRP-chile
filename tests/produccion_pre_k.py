# -*- coding: utf-8 -*-
"""S153: la produccion de ANTES de adoptar K, como ancla para los tests que se escribieron sobre ella.

POR QUE. En S153 la replica adopto K (regla experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md, #848): Test 1
integrado apagado, conectiva `max` de los Tests 2 y 3 y banda 22 primaria en MODIS. Varios tests fijan una
propiedad del CODIGO medida sobre la deteccion de entonces: el golden bit a bit de S142 («los flags D22 y D25
apagados no cambian nada»), las pruebas sinteticas de las sondas MxD03 (escenas con la rama del Test 1) y la
calibracion de la vara diurna (2 K y 6 K, medida con `min`). Regenerarlos con K no protegeria lo mismo: el
golden dejaria de comparar contra el codigo previo y las escenas del Test 1 dejarian de ejercer esa rama, que
sigue viva en el laboratorio y en los brazos historicos. Lo correcto es correrlos sobre la deteccion que
midieron, y esa deteccion tiene nombre: el perfil congelado `_s146_ab_control` («produccion (C0)»).

DOS FORMAS, segun como corre el test.
- En subproceso (el arnes de S142): `VRP_PROFILE=PERFIL`.
- En el mismo proceso: los procesadores copian los flags al importarse (`from pipeline.profile import ...`),
  asi que cambiar la variable no llega (A89). `produccion_pre_k()` parchea esas copias, en los tres
  procesadores, con los valores que RESUELVE el perfil ancla.

LA PROTECCION CONTRA LA DERIVA (A117). `valores()` resuelve el ancla y la produccion con pipeline.profile en
procesos limpios y exige que difieran EXACTAMENTE en los tres flags de K. Si mañana la produccion adopta otro
cambio, o alguien toca el ancla, el parche ya no reproduce el ancla y todo test que lo use cae con un mensaje
que lo dice, en vez de medir otra cosa en silencio.
"""
import ast
import importlib
import json
import os
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PERFIL = "_s146_ab_control"
FLAGS_K = ("ENABLE_TEST1_PATH", "ENABLE_TESTS_23_PROSE_BRANCH", "ENABLE_MODIS_B22_PRIMARY")
# S172 (encendido de MOD-D, decisión de Nicolás del 2026-10-31): cambios de producción POSTERIORES a K que el ancla
# no hereda porque la producción de antes de K no los tenía. El ancla los declara apagados en su YAML
# (pipeline/profiles/_s146_ab_control.yaml) y el parche de abajo los lleva también a los procesadores. Si producción
# los apaga (un revert), dejan de diferir y valores() lo acepta igual.
# S177 B1: también la vía de VIIRS 375 (encendida en producción por B1; el ancla la declara apagada).
# S177 B2: también la vía de VIIRS 750 (encendida en producción por B2; el ancla la declara apagada).
# S193 (A/B #813, decisión de Nicolás del 2026-11-21): también el día de MODIS (encendido en producción; el ancla lo
# declara apagado, y la producción de antes de K procesaba MODIS sólo de noche).
# S216 (D-10, #813, decisión de Nicolás del 2026-12-09): también el día de VIIRS (encendido en producción; el ancla lo
# declara apagado, y la producción de antes de K procesaba VIIRS sólo de noche).
FLAGS_POSTERIORES = ("ENABLE_MODIS_CODIGO_MIROVA", "ENABLE_V375_CODIGO_MIROVA", "ENABLE_V750_CODIGO_MIROVA",
                     "ENABLE_DAYTIME_MODIS", "ENABLE_DAYTIME_VIIRS")
PROCESADORES = ("pipeline.process_modis", "pipeline.process_viirs", "pipeline.process_viirs_mod")
_COD = ("import json, pipeline.profile as p; print('@@' + json.dumps({k: repr(getattr(p, k)) for k in dir(p) "
        "if k.isupper() and k != 'VALID_PROFILES'}))")


@lru_cache(maxsize=None)
def resolver(nombre):
    """Constantes de pipeline.profile resueltas para `nombre` en un proceso limpio (nunca leyendo el YAML)."""
    out = subprocess.run([sys.executable, "-c", _COD], capture_output=True, text=True, cwd=ROOT,
                         env=dict(os.environ, VRP_PROFILE=nombre, PYTHONIOENCODING="utf-8"), check=True).stdout
    return json.loads([l for l in out.splitlines() if l.startswith("@@")][0][2:])


def valores():
    ancla, prod = resolver(PERFIL), resolver("mirova_equivalent")
    difieren = {k for k in set(ancla) | set(prod) if ancla.get(k) != prod.get(k)} - {"PROFILE_NAME", "DATA_SUBDIR"}
    assert set(FLAGS_K) <= difieren <= set(FLAGS_K) | set(FLAGS_POSTERIORES), (
        f"el ancla {PERFIL} ya no es «produccion menos K»: difiere de mirova_equivalent en {sorted(difieren)}. "
        "Si la produccion adopto otro cambio, decidir si estos tests lo heredan antes de tocar FLAGS_K")
    # S172: el ancla tiene que traer apagado todo lo posterior a K (si lo heredara, mediría otra detección)
    assert all(ancla[k] == "False" for k in FLAGS_POSTERIORES), {k: ancla[k] for k in FLAGS_POSTERIORES}
    return {k: ast.literal_eval(ancla[k]) for k in FLAGS_K}


@contextmanager
def produccion_pre_k():
    """Corre lo de adentro con los procesadores en la deteccion de antes de K (la del ancla). S172: también con lo
    posterior a K apagado (FLAGS_POSTERIORES), que la producción de antes de K no tenía."""
    vals = valores()
    posteriores = {k: False for k in FLAGS_POSTERIORES}
    with ExitStack() as pila:
        for nombre in PROCESADORES + ("pipeline.profile",):
            mod = importlib.import_module(nombre)
            for k, v in list(vals.items()) + list(posteriores.items()):
                if hasattr(mod, k):
                    pila.enter_context(patch.object(mod, k, v))
        yield vals
