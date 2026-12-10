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

NUNCA LANZA (verificador de #1269). auto_audit_weekly lee este registro AL IMPORTARSE y las tres vigilancias lo importan:
una excepción aquí apagaría el audit y las tres vigilancias a la vez por una errata en un JSON. Lo que no se puede aceptar
con seguridad NO se acepta (vuelve a ser flag del audit: más avisos, no menos) y queda en la lista de avisos, que el
audit imprime como ::warning:: en su corrida:
  - archivo ausente o ilegible: no aporta ninguna pasada;
  - entrada mal escrita (volcán vacío, sensor fuera de SENSORES, fecha que no es 'YYYY-MM-DD HH:MM', VRP no numérico,
    no finito, negativo o sobre VRP_MAX_MW): no se acepta;
  - pasada en dos archivos: si las dos entradas dicen lo mismo (VRP y motivo), se acepta una vez y sin aviso; si
    discrepan, se acepta el VRP MENOR (lo conservador: la pérdida vuelve a ser flag antes si MIROVA sube) y se avisa.
La vigilancia dueña de cada archivo sigue leyéndolo con su lector estricto (`vigilancia_sombra.leer_juzgadas`), que cae
ante una entrada mal escrita y abre el issue «el script falló»: ese es el aviso fuerte, acotado a una vigilancia.
Prueba: tests/test_perdidas_aceptadas_fuente_unica_s217.py.

Sin dependencias del resto de scripts/: lo importan auto_audit_weekly y las vigilancias, que se importan entre sí.
"""
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JUZGADAS_SOMBRA_K = os.path.join(ROOT, "experiments", "_s151_prereg_fk_11", "sombra_pasadas_juzgadas.json")
JUZGADAS_GUARDIA_MODIS = os.path.join(ROOT, "experiments", "_s171_modd_adopcion", "sombra_pasadas_juzgadas_modis.json")
JUZGADAS_GUARDIA_VIIRS = os.path.join(ROOT, "experiments", "_s176_v375e_adopcion", "sombra_pasadas_juzgadas_viirs.json")
FUENTES = (JUZGADAS_SOMBRA_K, JUZGADAS_GUARDIA_MODIS, JUZGADAS_GUARDIA_VIIRS)
SENSORES = ("MODIS", "VIIRS375", "VIIRS750")
# Tope físico del VRP aceptado (verificador de #1273). El mayor VRP del consolidado de MIROVA (51.549 filas en
# origin/main el 2026-12-10) es 347,13 MW: un millón de MW sólo puede ser una errata, y un tope evita que un número
# enorme (1e308) haga lo mismo que un infinito: tapar para siempre la pasada.
VRP_MAX_MW = 1e6


def _motivo(p):
    if p.get("motivo_audit"):
        return p["motivo_audit"]
    return f"{p.get('decision')} ({p.get('quien')}, {p.get('fecha_decision')}); {p.get('evidencia')}"


def vrp_valido(v):
    """El VRP de MIROVA de una pasada juzgada o aceptada como float, o None si no es un VRP. Nunca lanza.

    La única regla de validez, compartida por este registro (que no acepta y avisa) y por el lector estricto de las
    vigilancias (`vigilancia_sombra.leer_juzgadas`, que cae). POR QUÉ: el JSON de Python escribe y lee Infinity y NaN.
    Un VRP juzgado infinito o NaN taparía esa pasada para siempre (`vrp_hoy <= inf` siempre es verdadero; con NaN,
    `vrp_hoy > nan` siempre es falso) y la vigilancia dejaría de avisar por grande que fuera la pérdida futura
    (verificadores de #1269 y #1273). Negativos no son un VRP. Un entero JSON enorme pasa el isinstance y desborda al
    convertirlo (OverflowError): se trata igual, como entrada mal escrita. Sobre VRP_MAX_MW, errata.
    """
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    try:
        f = float(v)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(f) or f < 0 or f > VRP_MAX_MW:
        return None
    return f


def _valida(p):
    return (isinstance(p, dict) and isinstance(p.get("volcano"), str) and bool(p.get("volcano"))
            and p.get("sensor") in SENSORES
            and isinstance(p.get("fecha_utc"), str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", p["fecha_utc"]) is not None
            and vrp_valido(p.get("vrp_mirova_mw")) is not None)


def aceptadas_con_avisos(rutas=FUENTES):
    """({clave: motivo}, {clave: vrp aceptado}, [avisos]) de la unión de las pasadas juzgadas; clave (volcán, sensor,
    minuto). Nunca lanza: ver el docstring del módulo."""
    motivos, vrp, avisos = {}, {}, []
    for ruta in rutas:
        if not os.path.exists(ruta):
            avisos.append(f"{ruta} no existe: sus pérdidas aceptadas no se aplican (vuelven a ser flag)")
            continue
        try:
            with open(ruta, encoding="utf-8") as fh:
                pasadas = json.load(fh)["pasadas"]
            if not isinstance(pasadas, list):
                raise TypeError("'pasadas' no es una lista")
        except (OSError, ValueError, KeyError, TypeError) as e:
            avisos.append(f"{ruta} ilegible ({type(e).__name__}: {e}): sus pérdidas aceptadas no se aplican")
            continue
        for p in pasadas:
            if not _valida(p):
                avisos.append(f"entrada inválida en {ruta}, no se acepta: {p!r}; se espera volcano, sensor de "
                              f"{SENSORES}, fecha_utc 'YYYY-MM-DD HH:MM' y vrp_mirova_mw numérico, finito, "
                              f"entre 0 y {VRP_MAX_MW:g} MW")
                continue
            k, m, v = (p["volcano"], p["sensor"], p["fecha_utc"]), _motivo(p), vrp_valido(p["vrp_mirova_mw"])
            if k in vrp:
                if abs(vrp[k] - v) <= 1e-9 and motivos[k] == m:
                    continue   # la misma decisión anotada dos veces: se acepta una vez
                avisos.append(f"pérdida aceptada {k} anotada dos veces con VRP o motivo distintos (otra vez en {ruta}, "
                              f"{v} MW contra {vrp[k]} MW): se acepta el VRP menor; dejar una sola entrada")
                if v < vrp[k]:
                    motivos[k], vrp[k] = m, v
                continue
            motivos[k], vrp[k] = m, v
    return motivos, vrp, avisos


def aceptadas(rutas=FUENTES):
    """({clave: motivo}, {clave: vrp aceptado}): `aceptadas_con_avisos` sin los avisos."""
    motivos, vrp, _ = aceptadas_con_avisos(rutas)
    return motivos, vrp
