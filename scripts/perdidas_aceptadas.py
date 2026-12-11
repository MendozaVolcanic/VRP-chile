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
  - entrada mal escrita (volcán vacío, sensor fuera de SENSORES, fecha que no es 'YYYY-MM-DD HH:MM' o no existe en el
    calendario, VRP no numérico, no finito, negativo o sobre VRP_MAX_MW): no se acepta;
  - pasada anotada dos veces (en uno o en dos archivos): si las anotaciones dicen lo mismo (`misma_decision`: VRP,
    motivo y protegida), se acepta una vez y sin aviso; si discrepan, es una entrada ambigua y no se acepta ninguna
    (R14FAB-101, acta de la ronda 14, decisión 2; antes se aceptaba el VRP menor y la vigilancia se quedaba con el
    último, así que cada lector callaba distinto).
La vigilancia dueña de cada archivo sigue leyéndolo con su lector estricto (`vigilancia_sombra.leer_juzgadas`), que cae
ante una entrada mal escrita o ambigua (con las mismas reglas: `fecha_valida`, `vrp_valido`, `misma_decision`) y abre el
issue «el script falló»: ese es el aviso fuerte, acotado a una vigilancia.
⚠️ S219 (A113; decisión 11 del bloque S219, Nicolás, 2026-12-11): ese lector YA NO CAE ante una entrada. Caer dejaba la
vigilancia ciega para todos los volcanes por una errata. Ahora hace lo mismo que este registro: no acepta la entrada
mala o ambigua (vuelve a poder disparar) y la deja en `juzgadas_saltadas` del JSON de la vigilancia, con la que el
workflow de cada guardia abre el issue «juzgada mal escrita». Sólo un archivo ilegible entero (JSON roto, sin lista
`pasadas`) la sigue haciendo caer. Prueba: tests/test_juzgadas_saltan_con_aviso_s219.py.
Prueba: tests/test_perdidas_aceptadas_fuente_unica_s217.py.

Sin dependencias del resto de scripts/: lo importan auto_audit_weekly y las vigilancias, que se importan entre sí.
"""
import json
import math
import os
import re
from datetime import datetime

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
    vigilancias (`vigilancia_sombra.leer_juzgadas`, que caía y desde S219 también salta con aviso). POR QUÉ: el JSON de Python escribe y lee Infinity y NaN.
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


def fecha_valida(s):
    """¿`s` es un minuto UTC 'YYYY-MM-DD HH:MM' que existe en el calendario? Nunca lanza.

    La única regla de fecha, compartida por este registro (que no acepta y avisa) y por el lector estricto de las
    vigilancias (que caía y desde S219 también salta con aviso). POR QUÉ (R14FAB-103, acta de la ronda 14, decisión 5): con sólo la expresión regular,
    «2026-99-99 88:77» quedaba aceptada sin aviso. Nunca calza con una pasada real, así que la alerta seguía como flag,
    pero el registro daba por aplicada una aceptación que no se aplicaba. La expresión regular se mantiene porque
    strptime acepta un dígito donde el formato pide dos.
    """
    if not isinstance(s, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", s) is None:
        return False
    try:
        datetime.strptime(s, "%Y-%m-%d %H:%M")
    except ValueError:
        return False
    return True


def misma_decision(p, q):
    """¿Dos anotaciones válidas de la misma pasada dicen lo mismo (VRP, motivo y protegida)? R14FAB-101.

    La única regla de duplicado, compartida por este registro y por el lector estricto de las vigilancias. Si discrepan,
    la pasada es ambigua: no hay forma segura de elegir (el menor callaba a la vigilancia, el último al audit), así que
    el registro no la acepta y la vigilancia tampoco (hasta S218 caía; desde S219 la salta con aviso). Una anotación
    idéntica repetida se acepta una vez.
    """
    return (abs(vrp_valido(p.get("vrp_mirova_mw")) - vrp_valido(q.get("vrp_mirova_mw"))) <= 1e-9
            and _motivo(p) == _motivo(q) and p.get("protegida") == q.get("protegida"))


def _valida(p):
    return (isinstance(p, dict) and isinstance(p.get("volcano"), str) and bool(p.get("volcano"))
            and p.get("sensor") in SENSORES
            and fecha_valida(p.get("fecha_utc"))
            and vrp_valido(p.get("vrp_mirova_mw")) is not None)


def aceptadas_con_avisos(rutas=FUENTES):
    """({clave: motivo}, {clave: vrp aceptado}, [avisos]) de la unión de las pasadas juzgadas; clave (volcán, sensor,
    minuto). Nunca lanza: ver el docstring del módulo."""
    motivos, vrp, avisos = {}, {}, []
    primera, ambiguas = {}, set()   # la primera anotación de cada clave; las claves con anotaciones que discrepan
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
                              f"{SENSORES}, fecha_utc 'YYYY-MM-DD HH:MM' que exista en el calendario y "
                              f"vrp_mirova_mw numérico, finito, entre 0 y {VRP_MAX_MW:g} MW")
                continue
            k, m, v = (p["volcano"], p["sensor"], p["fecha_utc"]), _motivo(p), vrp_valido(p["vrp_mirova_mw"])
            if k in ambiguas:
                continue   # ya avisada: otra anotación no la rehabilita
            if k in primera:
                if misma_decision(primera[k], p):
                    continue   # la misma decisión anotada dos veces: se acepta una vez
                avisos.append(f"pérdida aceptada {k} anotada dos veces con VRP, motivo o protegida distintos (otra vez "
                              f"en {ruta}, {v} MW contra {vrp[k]} MW): no se acepta (vuelve a ser flag); dejar una "
                              f"sola entrada")
                ambiguas.add(k)
                del motivos[k], vrp[k]
                continue
            primera[k], motivos[k], vrp[k] = p, m, v
    return motivos, vrp, avisos


def aceptadas(rutas=FUENTES):
    """({clave: motivo}, {clave: vrp aceptado}): `aceptadas_con_avisos` sin los avisos."""
    motivos, vrp, _ = aceptadas_con_avisos(rutas)
    return motivos, vrp
