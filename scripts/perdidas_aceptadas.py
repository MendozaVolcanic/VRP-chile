# -*- coding: utf-8 -*-
"""Pérdidas aceptadas: el registro único de las alertas de MIROVA que una persona ya decidió no perseguir.

POR QUÉ (S217). Hasta S216 la misma decisión se escribía dos veces: en las pasadas juzgadas de las vigilancias (los JSON
de abajo, uno por vigilancia) y en `PERDIDAS_ACEPTADAS` de scripts/auto_audit_weekly.py. El 2026-12-09 hubo que escribir
Chillán en los dos (#1216, #1232) y en S207 una anotación llegó a la guardia y no al audit (#1162). Si uno se queda atrás,
una vigilancia vuelve a avisar lo decidido o deja de avisar lo que el otro no aceptó. Desde S217 la decisión se anota UNA
vez, como pasada juzgada en el JSON de la vigilancia de su sensor, y el audit la lee de ahí.

QUÉ SE LEE. Las tres listas de pasadas juzgadas, cada pasada en un solo archivo:
  - JUZGADAS_SOMBRA_K: la sombra de K antes de su adopción (scripts/vigilancia_sombra.py); PCC VIIRS 750 2026-10-10.
  - JUZGADAS_GUARDIA_MODIS: la guardia K de MODIS (scripts/vigilancia_guardia_modis.py).
  - JUZGADAS_GUARDIA_VIIRS: la guardia K de VIIRS 375 y 750 (scripts/vigilancia_guardia_viirs.py).
Las vigilancias toman de aquí la ruta de su archivo; el audit toma la unión (`aceptadas`). Medido al unir (S217): la
unión eran las mismas 6 pasadas que el audit tenía escritas a mano, con el mismo VRP aceptado.

Cada pasada lleva `vrp_mirova_mw` (el VRP de MIROVA que se aceptó; si MIROVA lo relee con más, deja de valer: R8FU-106)
y, para el issue del audit, `motivo_audit` (si falta, el motivo se arma con decision, quien, fecha_decision y evidencia).
El formato estricto de volcán y sensor lo exige además `vigilancia_sombra.leer_juzgadas`, que corre cada día; aquí se
exige lo que el audit necesita para no aceptar en silencio una pasada mal escrita. Prueba:
tests/test_perdidas_aceptadas_fuente_unica_s217.py.

Sin dependencias del resto de scripts/: lo importan auto_audit_weekly y las vigilancias, que se importan entre sí.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JUZGADAS_SOMBRA_K = os.path.join(ROOT, "experiments", "_s151_prereg_fk_11", "sombra_pasadas_juzgadas.json")
JUZGADAS_GUARDIA_MODIS = os.path.join(ROOT, "experiments", "_s171_modd_adopcion", "sombra_pasadas_juzgadas_modis.json")
JUZGADAS_GUARDIA_VIIRS = os.path.join(ROOT, "experiments", "_s176_v375e_adopcion", "sombra_pasadas_juzgadas_viirs.json")
FUENTES = (JUZGADAS_SOMBRA_K, JUZGADAS_GUARDIA_MODIS, JUZGADAS_GUARDIA_VIIRS)
SENSORES = ("MODIS", "VIIRS375", "VIIRS750")


def _motivo(p):
    if p.get("motivo_audit"):
        return p["motivo_audit"]
    return f"{p.get('decision')} ({p.get('quien')}, {p.get('fecha_decision')}); {p.get('evidencia')}"


def aceptadas(rutas=FUENTES):
    """({clave: motivo}, {clave: vrp aceptado}) de la unión de las pasadas juzgadas; clave (volcán, sensor, minuto).

    Archivo ausente = ninguna pasada (como `vigilancia_sombra.leer_juzgadas`: el audit ve entonces MÁS flags, no menos).
    Entrada mal escrita o pasada en dos archivos = ValueError."""
    motivos, vrp = {}, {}
    for ruta in rutas:
        if not os.path.exists(ruta):
            continue
        with open(ruta, encoding="utf-8") as fh:
            d = json.load(fh)
        for p in d["pasadas"]:
            v = p.get("vrp_mirova_mw")
            if (not p.get("volcano") or p.get("sensor") not in SENSORES
                    or not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", p.get("fecha_utc") or "")
                    or isinstance(v, bool) or not isinstance(v, (int, float))):
                raise ValueError(f"pérdida aceptada inválida en {ruta}: {p!r}; se espera volcano, sensor de {SENSORES}, "
                                 "fecha_utc 'YYYY-MM-DD HH:MM' y vrp_mirova_mw numérico")
            k = (p["volcano"], p["sensor"], p["fecha_utc"])
            if k in vrp:
                raise ValueError(f"pérdida aceptada {k} anotada dos veces (otra vez en {ruta}): va en un solo archivo")
            motivos[k], vrp[k] = _motivo(p), float(v)
    return motivos, vrp

