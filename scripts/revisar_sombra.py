"""S167: revisa que una corrida de la sombra (.github/workflows/sombra-codigo-mirova.yml) haya producido records de la vía.

POR QUÉ. run_pipeline.py atrapa toda excepción por gránulo, imprime `ERROR processing` y termina con salida 0. Si en el
runner falta una dependencia de la vía (sin pyproj, cada gránulo da error) o el MxD03 no calza, el job queda verde con
«sin cambios» y la sombra no mide nada durante semanas sin que nadie lo note: el pipeline zombie del CLAUDE.md global
(regla 6). Y si la vía no puede correr en un gránulo (`via_codigo_mirova` = "sin_grilla", "sin_mxd03" o
"geo_distinta"), el procesador cae a K y el record de K queda en la carpeta de la sombra: el lector lo tiene que poder
filtrar, pero además hay que verlo el mismo día.

S169 (experiments/_s169/audit_patrones/f3/INFORME_F3.md P3-02 y P3-03, verificador VF3-01, en loop/activo). Hasta
S168 se contaban los records de TODA la ventana de 8 días, que el JSON del checkout ya trae de las corridas
anteriores: desde el segundo día una corrida que no produjo nada salía verde con los records de ayer, un sensor entero
podía faltar mientras los otros dos sostenían el verde, y un record de K caído un día dejaba el job rojo los 8 días
siguientes, tapando cualquier falla nueva. Las rondas 2 y 3 de verificación (experiments/_s169/vigilancia_sombra/
INFORME.md) mostraron que juzgar sólo «lo que escribió hoy» deja pasar un día perdido desde el día siguiente y deja que
la víspera tape un catálogo vacío de hoy. Por eso se juzgan dos cosas distintas:

QUÉ HACE.
  1. ¿Corrió? «De esta corrida» = record de la ventana con `processed_utc` igual o posterior al inicio de la corrida
     (lo anota el workflow antes de llamar a run_pipeline) y con `regimen.codigo_sha` igual al sha del disparo.
     pipeline/store.py reescribe los dos campos cada vez que guarda un record (nuevo o reemplazo NRT->estándar) y no
     toca los que ya estaban. Si esta corrida no escribió ningún record de la vía, es FALLA (corrida muerta).
     S178: salvo que no quedara nada que escribir: si cada día juzgado (control 2) ya tenía su record de la vía por
     sensor escrito ANTES del inicio de la corrida, o prueba de que no hubo pasada, escribir 0 es lo normal de una
     segunda corrida del día y va como NOTA (`escrito_antes`).
  1b. S178: sólo se juzgan los días con la noche cerrada al inicio de la corrida (`noche_cerrada`: las
     HORA_NOCHE_CERRADA_UTC, 12 UTC, del día); los otros van en una NOTA y los juzga la corrida siguiente. Una ventana
     sin ningún día juzgable es FALLA (no hay nada que juzgar).
  2. ¿Está la ventana completa? Después del commit, para cada día d de la ventana desde el 2026-11-03
     (scripts/ventana_sombra.py::FECHA_MINIMA; los días anteriores no son de la sombra) y cada sensor (MODIS, VIIRS 750,
     VIIRS 375), tiene que haber al menos un record de la vía con pasada del día d en el JSON, lo haya escrito esta
     corrida o una anterior. Si no lo hay, la única excusa es una prueba escrita de que no hubo pasada: la cobertura de
     ESTA corrida dice que todas las plataformas vivas del sensor respondieron sin gránulos el día d (incidencia
     `sin_granulos` de pipeline/fetch.py), o que el log de ESTA corrida dice que el filtro nocturno les dejó 0
     gránulos ese día (VR3-01: MODIS con sólo pasadas de día, ver `_solo_de_dia`), o están retiradas por cese
     anunciado. Eso va en una línea NOTA. S211: también es NOTA una noche MODIS suelta con el volcán en el borde de la
     franja de Aqua (`_bordes_de_franja`). Sin esa
     prueba es FALLA, sea el día de hoy o uno anterior: un día perdido se sigue viendo hasta que sale de la ventana.
     Un record de K caído no cuenta como record de la vía.
  3. Catálogo vacío (VV169-02): si un mismo día quedan «sin pasada» los tres sensores, o VIIRS 750 y VIIRS 375 a la
     vez, es FALLA. Con dos plataformas VIIRS vivas y 3.000 km de franja, que ninguna pase de noche sobre un volcán
     chileno no es físico: es un catálogo de CMR vacío, como el del 2026-10-18 (R2-13, comentario S159 en fetch.py).
  4. Otras FALLAS: `ERROR processing` en el log; cobertura ausente o ilegible; JSON de la sombra ilegible;
     `--desde-utc` vacío o ilegible; búsquedas o descargas fallidas del día `fin` o sin fecha; algún record de esta
     corrida que no es de la vía. Una falla de búsqueda de un día ANTERIOR a `fin` es NOTA (VV169-03): si ese día quedó
     sin records, el control 2 lo marca por su cuenta.
  5. K caídos (VV169-05): un record de K no se reemplaza solo (pipeline/store.py sólo reemplaza con overwrite o NRT a
     estándar), así que el rojo del día en que se escribe dura una corrida y el record queda. Por eso cada revisión
     escribe, también en verde y también si algo no se pudo leer, la línea «K caídos en la ventana: N», en la salida y
     en el resumen del job (GITHUB_STEP_SUMMARY).
  6. Vecinos (S173, decisión 3 de tasks/BLOQUE_ARRANQUE_S173.md §b): si el JSON está en data/sombra_34/ y el volcán
     tiene otro volcán en su grilla (experiments/_s172_sombra34/vecinos.yaml), el resumen da aparte las pasadas de la
     vía con un alertado o el cúmulo dentro del radio de un vecino (4 km, o el inner_radius_km del vecino si es mayor,
     medido desde su cráter y su punto nominal; scripts/vecinos_sombra_34.py), porque ese calor
     puede ser del vecino. No cambia los controles 1 a 5. Una lista de vecinos ilegible es FALLA.
  Nunca sale con traceback por un insumo malo: lo dice en la línea FALLA. Salida 0 = verde, 1 = rojo.

Uso: python scripts/revisar_sombra.py --json data/sombra_codigo_mirova/<Volcan>.json --log pipeline.log
       --cobertura-json cobertura.json --ini A --fin B --desde-utc AAAA-MM-DDTHH:MM:SSZ --sha <GITHUB_SHA>
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SENSORES = ("MODIS", "VIIRS750", "VIIRS375")
FECHA_MINIMA = "2026-11-03"   # la misma de scripts/ventana_sombra.py (lo vigila tests/test_revisar_sombra_corrida_s169.py)


def familia(nombre):
    """Sensor o plataforma (MODIS_AQUA, VIIRS_NOAA20, VIIRS_NOAA20_750) a su familia; la convención es la de A48."""
    s = str(nombre or "")
    if s.startswith("MODIS"):
        return "MODIS"
    if s.startswith("VIIRS"):
        return "VIIRS750" if s.endswith("_750") else "VIIRS375"
    return None


def _utc(texto):
    try:
        t = datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


# S178 POR QUÉ (noche cerrada). Un día UTC d sólo se puede juzgar cuando su noche chilena ya pasó y LANCE ya la
# publicó. «Noche», en el código, es el filtro nocturno de pipeline/fetch.py::_filter_nighttime_granules (sol bajo el
# horizonte en el volcán) sobre la búsqueda del día UTC d. En Chile (70° W, hora solar = UTC - 4 h 40 min) las pasadas
# nocturnas de los satélites heliosincrónicos caen en la madrugada UTC de d: en los 76.824 records de
# data/mirova_equivalent/ de main e7cfbaf54, VIIRS entre las 04 y las 07 UTC y MODIS entre las 00 y las 03 (Terra) y
# entre las 05 y las 09 (Aqua). La última, hacia las 09 UTC, más la latencia mínima de LANCE NRT que usa
# pipeline/fetch.py::dia_incompleto (LATENCIA_MINIMA_NRT_H, 3 h), da las 12 UTC. Hay además pasadas de MODIS en el
# crepúsculo de invierno (Terra a las 12 UTC, 9 records; Aqua a las 21 UTC, 43): no hacen falta para el control, que
# pide al menos un record por sensor y día, y la corrida siguiente las recoge porque la ventana es de 8 días.
# La hora se compara con el INICIO de la corrida (--desde-utc), no con la de la revisión: lo que importa es si la noche
# estaba en el catálogo cuando la corrida buscó. Una corrida que arranca antes de las 12 UTC (un despacho de madrugada,
# o un cron atrasado que cruza la medianoche, como la guardia K de VIIRS y la sombra del 2026-11-10) no juzga el día
# en curso: lo juzga la corrida siguiente, porque sigue en su ventana. Sin esto daban rojo falso por «catálogo vacío».
ULTIMA_PASADA_NOCTURNA_UTC_H = 9
LATENCIA_NRT_H = 3          # = pipeline/fetch.py::LATENCIA_MINIMA_NRT_H (lo vigila tests/test_revisores_noche_cerrada_s178.py)
HORA_NOCHE_CERRADA_UTC = ULTIMA_PASADA_NOCTURNA_UTC_H + LATENCIA_NRT_H


def noche_cerrada(dia, desde):
    """True si la noche del día UTC `dia` (AAAA-MM-DD) estaba cerrada al inicio de la corrida `desde` (datetime UTC).
    Con `desde` ilegible (None) se juzgan todos los días, como antes: esa corrida ya es FALLA por el --desde-utc."""
    inicio = _utc(dia + "T00:00:00Z")
    if desde is None or inicio is None:
        return True
    return desde >= inicio + timedelta(hours=HORA_NOCHE_CERRADA_UTC)


def escrito_antes(r, desde):
    """True si el record ya estaba escrito antes del inicio de la corrida (lo escribió una corrida anterior).

    S178 POR QUÉ (corrida que escribe 0). pipeline/store.py no reescribe un record que ya está, así que una segunda
    corrida del mismo día, con la noche ya escrita por la primera, escribe 0: eso no es una corrida muerta. Lo es si
    quedaba una noche cerrada que nadie había escrito ni probado sin pasada. «Antes» es `processed_utc` anterior al
    inicio; un record escrito después del inicio con otro sha no es de esta corrida ni de una anterior, y no excusa."""
    t = _utc(r.get("processed_utc"))
    return desde is not None and t is not None and t < desde


def _dias(ini, fin):
    """Los días AAAA-MM-DD de [max(ini, FECHA_MINIMA), fin]; vacío si las fechas no se leen."""
    try:
        a = max(date.fromisoformat(ini), date.fromisoformat(FECHA_MINIMA))
        b = date.fromisoformat(fin)
    except (TypeError, ValueError):
        return []
    return [(a + timedelta(days=i)).isoformat() for i in range((b - a).days + 1)]


_CABECERA = re.compile(r"^>>> .* \| (\d{4}-\d{2}-\d{2})\s*$")
_FILTRO_NOCHE = re.compile(r"^\s*(\S+): kept (\d+) of (\d+) granules \(night filter\)\s*$")


def _solo_de_dia(log_txt):
    """{(día, plataforma)} cuya búsqueda trajo gránulos y el filtro nocturno los descartó TODOS.

    VR3-01 (S170, experiments/_s169/vigilancia_sombra_verificador/ronda3/INFORME_VERIFICACION_R3.md en loop/activo):
    Terra y Aqua pasan de día y de noche, así que la búsqueda de MODIS casi nunca responde vacía, y pipeline/fetch.py
    no deja `sin_granulos` cuando el filtro nocturno vacía la lista (`if not l1b_granules: continue`). La única
    prueba escrita de que esa noche no hubo pasada es la línea «kept 0 of N granules (night filter)» que fetch.py
    imprime bajo la cabecera «>>> volcán | día» de run_pipeline.py. Si el mismo día y plataforma dejó algún gránulo
    nocturno en otra línea, no es prueba."""
    dia, cero, algo = None, set(), set()
    for ln in log_txt.splitlines():
        m = _CABECERA.match(ln)
        if m:
            dia = m.group(1)
            continue
        m = _FILTRO_NOCHE.match(ln)
        if m and dia is not None:
            (cero if int(m.group(2)) == 0 else algo).add((dia, m.group(1)))
    return cero - algo


def _sin_pasada(sensor, cobertura, dia, solo_de_dia=frozenset()):
    """Lista de plataformas vivas de `sensor` si TODAS respondieron sin gránulos el día `dia`, o sólo con gránulos de
    día (`solo_de_dia`, del log), o están retiradas por cese desde antes de ese día; None si alguna pudo traer gránulos
    nocturnos o si la cobertura no nombra ninguna."""
    plataformas = [p for p in (cobertura.get("plataformas") or {}) if familia(p) == sensor]
    if not plataformas:
        return None
    vacias = {i.get("plataforma") for i in cobertura.get("incidencias") or []
              if i.get("tipo") == "sin_granulos" and i.get("fecha") == dia}
    vacias |= {p for d, p in solo_de_dia if d == dia}
    inicio_dia = _utc(dia + "T00:00:00Z")
    vivas = []
    for p in plataformas:
        c = cobertura["plataformas"][p] or {}
        cese = _utc(c.get("cese_desde")) if c.get("retirada") else None
        if cese is not None and inicio_dia is not None and inicio_dia >= cese:
            continue                                   # retirada ese día (pipeline/fetch.py::cese_cumplido)
        if p not in vacias:
            return None
        vivas.append(p)
    return vivas or None


# S211: noches de borde que caben en la ventana de 8 días. Medido en 626 días de data/historia_34: hasta 2; 3 sólo en
# ventanas contadas de 4 volcanes del extremo norte. Más que eso es la vía descartando de más, no la órbita.
MAX_NOCHES_DE_BORDE = 2


def _granulos_de_noche(log_txt):
    """{(día, plataforma): gránulos nocturnos que se iban a bajar}, de las líneas «kept N of M granules (night filter)»."""
    dia, n = None, {}
    for ln in log_txt.splitlines():
        m = _CABECERA.match(ln)
        if m:
            dia = m.group(1)
            continue
        m = _FILTRO_NOCHE.match(ln)
        if m and dia is not None:
            n[(dia, m.group(1))] = n.get((dia, m.group(1)), 0) + int(m.group(2))
    return n


def _bordes_de_franja(cobertura, log_txt, solo_de_dia, hay, dias, sensor="MODIS"):
    """{día: plataformas} de las noches MODIS en que el volcán quedó en el borde de la franja.

    S211 (issue #1187). POR QUÉ: Terra cesó el 2026-12-01 y MODIS quedó sólo con Aqua. En el extremo norte (18 a 22° S)
    las franjas de Aqua de noches seguidas no se tocan: cada 5 a 8 días el volcán cae en el borde de la imagen, la vía
    descarta la medición a propósito (171-01) y no hay record. Esa noche no es una corrida rota, y con una ventana de 8
    días dejaba el trabajo rojo para siempre. `sin_record` por sí solo no prueba nada (va «sin juicio» en
    pipeline/fetch.py), así que se exige todo esto:
      - sólo MODIS (VIIRS tiene dos satélites y 3.000 km de franja);
      - TODOS los gránulos nocturnos de esa noche quedaron `sin_record` (el log dice cuántos eran): si Aqua pasó dos
        veces y se perdió la pasada buena, sigue rojo (verificador S211, D1);
      - ninguna búsqueda ni descarga fallida, error ni geolocalización ausente de MODIS esa noche;
      - las dos noches vecinas (las que la ventana juzga) con record de la vía o probadas sin pasada, y al menos una con
        record. Lo segundo por el 2026-12-04: a NASA le faltó Aqua de 07:30 a 09:20 UTC y la noche del 3 quedaba roja;
      - a lo más MAX_NOCHES_DE_BORDE en la ventana (verificador S211, D2).
    Costo declarado: si la vía empezara a descartar todo, la primera noche sale verde y la segunda roja.
    Guard: tests/test_revisar_sombra_borde_aqua_s211.py"""
    de_noche, out = _granulos_de_noche(log_txt), {}

    def fallidas(d):
        return [f for f in cobertura.get("fallas") or []
                if str(f.get("fecha") or d) == d and familia(f.get("plataforma") or f.get("producto")) == sensor]

    for i, dia in enumerate(dias):
        if (dia, sensor) in hay:
            continue
        del_dia = [x for x in cobertura.get("incidencias") or []
                   if x.get("fecha") == dia and familia(x.get("plataforma")) == sensor]
        if fallidas(dia) or any(x.get("tipo") in ("error_procesamiento", "sin_geolocalizacion") for x in del_dia):
            continue
        sin_record = {}
        for x in del_dia:
            if x.get("tipo") == "sin_record":
                sin_record[x["plataforma"]] = sin_record.get(x["plataforma"], 0) + 1
        if not sin_record or any(de_noche.get((dia, p)) != n for p, n in sin_record.items()):
            continue
        if not _sin_pasada(sensor, cobertura, dia, set(solo_de_dia) | {(dia, p) for p in sin_record}):
            continue
        vecinas = dias[max(0, i - 1):i] + dias[i + 1:i + 2]
        if i == 0:   # la noche anterior a la ventana también está en el JSON (si no está, no cuenta)
            vecinas += [v for v in [(date.fromisoformat(dia) - timedelta(days=1)).isoformat()] if (v, sensor) in hay]
        medidas = [v for v in vecinas if (v, sensor) in hay]
        if medidas and all(v in medidas or (_sin_pasada(sensor, cobertura, v, solo_de_dia) and not fallidas(v))
                           for v in vecinas):
            out[dia] = sorted(sin_record)
    return out if len(out) <= MAX_NOCHES_DE_BORDE else {}


def revisar(registros, log_txt, ini, fin, desde_utc, cobertura, sha=None, sensores=SENSORES, errores_lectura=(),
            vecinos=None):
    """(ok, resumen). ini y fin en AAAA-MM-DD, inclusive, sobre la fecha UTC de la pasada. `registros`: los records
    del JSON de la sombra, o None si no se pudo leer. `desde_utc`: inicio de la corrida (ISO UTC). `cobertura`: el dict
    de --cobertura-json de run_pipeline, o None. `sha`: el del disparo (GITHUB_SHA); si viene, un record sólo es de esta
    corrida si lo trae. `errores_lectura`: insumos que main no pudo leer, que van como FALLA.
    `vecinos` (S173, decisión 3): {vecino: {"puntos", "radio_km"}} del volcán en la sombra de los 34; si viene no
    vacío, el resumen da aparte las pasadas de la vía con un alertado o el cúmulo dentro del radio de un vecino
    (scripts/vecinos_sombra_34.py). No cambia ningún control ni el veredicto: una pasada cerca del vecino también
    prueba que la vía corrió ese día. Sin vecinos el resumen es el de siempre."""
    fallas, notas = list(errores_lectura), []
    # VR3-02 (S170): con --ini o --fin ilegibles `_dias` da [] y ningún día se juzgaba: la corrida salía verde.
    try:
        date.fromisoformat(ini)
        date.fromisoformat(fin)
    except (TypeError, ValueError):
        fallas.append(f"--ini o --fin ilegibles ({ini!r}, {fin!r}): no se puede juzgar la ventana por día")
    desde = _utc(desde_utc) if desde_utc else None
    if desde is None:
        fallas.append(f"--desde-utc vacío o ilegible ({desde_utc!r}): no se sabe qué escribió esta corrida")
    json_ok = registros is not None
    en_ventana = [r for r in (registros or []) if ini <= str(r.get("datetime_utc") or "")[:10] <= fin]

    def de_esta_corrida(r):
        t = _utc(r.get("processed_utc"))
        if desde is None or t is None or t < desde:
            return False
        return sha is None or (r.get("regimen") or {}).get("codigo_sha") == sha

    nuevos = [r for r in en_ventana if de_esta_corrida(r)]
    via_nuevos = sum(1 for r in nuevos if r.get("via_codigo_mirova") is True)
    otros = {}
    for r in nuevos:
        if r.get("via_codigo_mirova") is not True:
            k = str(r.get("via_codigo_mirova"))
            otros[k] = otros.get(k, 0) + 1
    k_ventana = {}
    for r in en_ventana:
        if r.get("via_codigo_mirova") is not True:
            k = str(r.get("via_codigo_mirova"))
            k_ventana[k] = k_ventana.get(k, 0) + 1
    # pasadas de la vía por (día, sensor), lo haya escrito esta corrida o una anterior
    hay = set()
    for r in en_ventana:
        if r.get("via_codigo_mirova") is True:
            hay.add((str(r.get("datetime_utc") or "")[:10], familia(r.get("sensor"))))
    errores = sum(1 for ln in log_txt.splitlines() if "ERROR processing" in ln)

    if errores:
        fallas.append(f"{errores} gránulos con ERROR processing")
    # S178: sólo se juzgan los días con la noche cerrada al inicio de la corrida (noche_cerrada, POR QUÉ arriba).
    todos = _dias(ini, fin)
    dias = [d for d in todos if noche_cerrada(d, desde)]
    if cobertura is None:
        fallas.append("no hay JSON de cobertura legible: no se sabe qué se buscó")
    else:
        # VV169-03: sólo las del último día (o sin fecha) dejan rojo; las de días anteriores van como NOTA.
        # S190 (#1027, tests/test_sombra_cmr_s190.py): «el último día» es el último JUZGADO. Con el cron atrasado la
        # corrida cruza la medianoche UTC y `fin` es un día sin noche cerrada que esta revisión no juzga: sus búsquedas
        # caídas van como NOTA y las juzga la corrida siguiente, que lo vuelve a buscar (ventana de 8 días). Hasta S189
        # dejaban rojo (PlanchonPeteroa y NevadosDeChillan, 2026-11-16, sólo por búsquedas del 2026-11-17).
        ultimo = dias[-1] if dias else fin
        de_hoy, viejas, abiertas = 0, {}, {}
        for fl in cobertura.get("fallas") or []:
            fecha = str(fl.get("fecha") or "")
            if fecha and fecha < ultimo:
                viejas[fecha] = viejas.get(fecha, 0) + 1
            elif fecha and fecha > ultimo and fecha in todos and fecha not in dias:
                abiertas[fecha] = abiertas.get(fecha, 0) + 1
            else:
                de_hoy += 1
        if de_hoy:
            fallas.append(f"cobertura incompleta: {de_hoy} búsquedas o descargas fallidas del {ultimo} o sin fecha")
        for fecha in sorted(viejas):
            notas.append(f"{viejas[fecha]} búsquedas o descargas fallidas del {fecha}, día anterior al último "
                         f"(el control por día dice si ese día quedó sin records)")
        for fecha in sorted(abiertas):
            notas.append(f"{abiertas[fecha]} búsquedas o descargas fallidas del {fecha}, día sin la noche cerrada al "
                         f"inicio de la corrida (lo juzga la corrida siguiente)")
    if "Cobertura INCOMPLETA" in log_txt and not (cobertura and cobertura.get("fallas")):
        fallas.append("el log dice «Cobertura INCOMPLETA»")
    if otros:
        fallas.append(f"records de esta corrida que no son de la vía: {otros}")
    for d in todos:
        if d not in dias:
            notas.append(f"{d}: la noche no estaba cerrada al inicio de la corrida (antes de las "
                         f"{HORA_NOCHE_CERRADA_UTC} UTC del día): no se juzga en esta corrida")
    if todos and not dias:
        fallas.append("ningún día de la ventana tenía la noche cerrada al inicio de la corrida: no hay nada que juzgar")
    solo_de_dia = _solo_de_dia(log_txt)
    # S211: noches MODIS de borde. Con TODOS los records, no sólo los de la ventana: su primera noche tiene vecina anterior.
    hay_todo = {(str(r.get("datetime_utc") or "")[:10], familia(r.get("sensor"))) for r in registros or []
                if isinstance(r, dict) and r.get("via_codigo_mirova") is True}
    bordes = _bordes_de_franja(cobertura or {}, log_txt, solo_de_dia, hay_todo, dias)
    if json_ok and desde is not None and via_nuevos == 0:
        # S178: escribir 0 es corrida muerta sólo si quedaba una noche cerrada que nadie había escrito antes ni
        # probado sin pasada (escrito_antes, POR QUÉ arriba); si no, no había nada que escribir.
        previos = {(str(r.get("datetime_utc") or "")[:10], familia(r.get("sensor"))) for r in en_ventana
                   if r.get("via_codigo_mirova") is True and escrito_antes(r, desde)}
        def excusado(s, d):
            """Prueba de que no hubo pasada de `s` el día `d`, salvo catálogo vacío (VV169-02, abajo)."""
            vacios = {o for o in sensores if _sin_pasada(o, cobertura or {}, d, solo_de_dia)}
            return s in vacios and not (set(sensores) <= vacios or {"VIIRS750", "VIIRS375"} <= vacios)

        pendientes = [f"{s} {d}" for d in dias for s in sensores if (d, s) not in previos and not excusado(s, d)
                      and not (s == "MODIS" and d in bordes)]
        if pendientes:
            fallas.append(f"ningún record de la vía escrito en esta corrida y nadie había escrito {', '.join(pendientes)}"
                          f": la corrida no produjo nada")
        elif not todos:
            # VS178-977-01: sin ningún día en la ventana (fechas al revés o todas antes de FECHA_MINIMA) no hay noche
            # que excuse escribir 0; como en origin/main, es corrida muerta
            fallas.append("ningún record de la vía escrito en esta corrida y la ventana no tiene ningún día de la "
                          "sombra: la corrida no produjo nada")
        elif dias:
            notas.append("ningún record de la vía escrito en esta corrida: las noches cerradas de la ventana ya estaban "
                         "escritas por una corrida anterior o probadas sin pasada")

    if json_ok:
        for d in dias:
            sin_pasada_d = []
            for s in sensores:
                if (d, s) in hay:
                    continue
                vacias = _sin_pasada(s, cobertura or {}, d, solo_de_dia)
                if vacias:
                    sin_pasada_d.append(s)
                    de_dia = [p for p in vacias if (d, p) in solo_de_dia]
                    notas.append(f"{s} {d}: sin records de la vía; miró y no hubo pasada "
                                 f"(búsqueda sin gránulos en {', '.join(vacias)}"
                                 + (f"; de ellas sólo con gránulos de día: {', '.join(de_dia)}" if de_dia else "")
                                 + ")")
                elif s == "MODIS" and d in bordes:
                    notas.append(f"{s} {d}: sin records de la vía; el volcán quedó en el borde de la franja de "
                                 f"{', '.join(bordes[d])} (todos sus gránulos procesados sin record y noches vecinas "
                                 "medidas o sin pasada)")
                else:
                    fallas.append(f"{s} {d}: ningún record de la vía y ninguna prueba de que no hubo pasada")
            # VV169-02: ningún sensor, o ningún VIIRS, con pasada el mismo día es un catálogo vacío, no la órbita
            if set(sensores) <= set(sin_pasada_d) or {"VIIRS750", "VIIRS375"} <= set(sin_pasada_d):
                fallas.append(f"{d}: sin pasada a la vez en {', '.join(sin_pasada_d)}: catálogo de CMR vacío, "
                              f"no la órbita")

    if dias:
        juzgados = f"{dias[0]} a {dias[-1]}"
    elif todos:
        juzgados = "ninguno (sin noche cerrada al inicio de la corrida)"
    else:
        juzgados = "ninguno (antes del %s)" % FECHA_MINIMA
    resumen = (f"ventana {ini} a {fin} (días juzgados: {juzgados}): {len(en_ventana)} records, {len(nuevos)} "
               f"escritos en esta corrida (desde {desde_utc}; {via_nuevos} de la vía), {sum(otros.values())} de "
               f"otra fuente en esta corrida, {errores} errores de gránulo")
    if json_ok:
        resumen += (f"\n  K caídos en la ventana: {sum(k_ventana.values())}"
                    + (f" {k_ventana} (quedan en el JSON: pipeline/store.py no los reemplaza)" if k_ventana else ""))
    else:
        resumen += "\n  K caídos en la ventana: sin dato (el JSON de la sombra no se pudo leer)"
    if json_ok and vecinos:
        if str(Path(__file__).resolve().parent) not in sys.path:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
        try:
            import vecinos_sombra_34 as VS
            resumen += "\n  " + VS.linea_resumen([r for r in en_ventana if r.get("via_codigo_mirova") is True],
                                                 vecinos)
        except Exception as e:   # sin pyproj o con un record raro: la separación no puede quedar callada (S156)
            fallas.append(f"no se pudo separar las pasadas cerca de un vecino ({type(e).__name__}: {e})")
    for n in notas:
        resumen += "\n  NOTA " + n
    if fallas:
        resumen += "\n  FALLA: " + "; ".join(fallas)
    return not fallas, resumen


def _leer_json(ruta, nombre, errores):
    """El contenido de `ruta`, o None si no existe o no se puede leer (y el motivo va a `errores`)."""
    p = Path(ruta)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        errores.append(f"{nombre} ilegible ({type(e).__name__})")
        return None


def _cobertura_bien_formada(c):
    """La forma que escribe scripts/run_pipeline.py::informar_cobertura: `plataformas` objeto de objetos (o null),
    `fallas` e `incidencias` listas de objetos."""
    plat = c.get("plataformas")
    plat = {} if plat is None else plat                 # `or {}` dejaría pasar una lista vacía
    if not isinstance(plat, dict) or not all(v is None or isinstance(v, dict) for v in plat.values()):
        return False
    for clave in ("fallas", "incidencias"):
        lista = c.get(clave)
        lista = [] if lista is None else lista
        if not isinstance(lista, list) or not all(isinstance(x, dict) for x in lista):
            return False
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--cobertura-json", required=True)
    ap.add_argument("--ini", required=True)
    ap.add_argument("--fin", required=True)
    ap.add_argument("--desde-utc", required=True, help="inicio de la corrida, AAAA-MM-DDTHH:MM:SSZ")
    ap.add_argument("--sha", default=None, help="GITHUB_SHA del disparo")
    ap.add_argument("--vecinos", default=None,
                    help="lista de vecinos (S173); sin ella se usa experiments/_s172_sombra34/vecinos.yaml cuando el "
                         "JSON está en una carpeta sombra_34")
    a = ap.parse_args(argv)
    errores = []
    # S173 (decisión 3): en la sombra de los 34 el resumen separa las pasadas cerca de un vecino. Se activa por la
    # carpeta del JSON (la línea del workflow no cambia) o por --vecinos; la sombra de los 11 no la toca. Una lista
    # que no se puede leer va como FALLA: no puede terminar en «ningún vecino».
    vecinos = None
    if a.vecinos or Path(a.json).parent.name == "sombra_34":
        try:
            if str(Path(__file__).resolve().parent) not in sys.path:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
            import vecinos_sombra_34 as VS
            tabla = VS.cargar_vecinos(a.vecinos) if a.vecinos else VS.cargar_vecinos()
            vecinos = tabla.get(Path(a.json).stem)
        except Exception as e:
            errores.append(f"lista de vecinos ilegible ({type(e).__name__}: {e})")
    datos = _leer_json(a.json, "JSON de la sombra", errores)
    if Path(a.json).exists() and datos is not None and not isinstance(datos, dict):
        errores.append("JSON de la sombra ilegible (no es un objeto)")
        datos = None
    if datos is None and Path(a.json).exists():
        registros = None
    else:
        registros = (datos or {}).get("records") or []
        # VR3-03 (S170): `records` como diccionario o con elementos que no son objetos daba AttributeError
        if not isinstance(registros, list) or not all(isinstance(r, dict) for r in registros):
            errores.append("JSON de la sombra con `records` de forma inesperada (no es una lista de objetos)")
            registros = None
    lg = Path(a.log)
    try:
        log_txt = lg.read_text(encoding="utf-8", errors="replace") if lg.exists() else ""
    except OSError as e:
        errores.append(f"log ilegible ({type(e).__name__})")
        log_txt = ""
    cobertura = _leer_json(a.cobertura_json, "cobertura", errores)
    if cobertura is not None and not isinstance(cobertura, dict):
        errores.append("cobertura ilegible (no es un objeto)")
        cobertura = None
    if cobertura is not None and not _cobertura_bien_formada(cobertura):
        # VR3-03 (S170): una cobertura de forma interna inesperada no prueba nada, aunque hoy no se la consulte
        errores.append("cobertura de forma inesperada (`plataformas`, `fallas` o `incidencias`)")
        cobertura = None
    try:
        ok, resumen = revisar(registros, log_txt, a.ini, a.fin, a.desde_utc, cobertura, sha=a.sha or None,
                              errores_lectura=errores, vecinos=vecinos)
    except (AttributeError, TypeError, KeyError, ValueError) as e:
        # VR3-03 (S170): un insumo bien formado pero de forma interna inesperada (un `regimen` de texto, fallas o
        # incidencias que no son objetos) no puede terminar en traceback: va como FALLA con la línea de K.
        ok = False
        resumen = (f"ventana {a.ini} a {a.fin}: no se pudo revisar\n  K caídos en la ventana: sin dato (insumo de "
                   f"forma inesperada)\n  FALLA: " + "; ".join(errores + [f"insumo de forma inesperada "
                                                                         f"({type(e).__name__}: {e})"]))
    print(resumen)
    # VV169-05: el resumen del job (GITHUB_STEP_SUMMARY) lleva siempre la línea de K caídos, también en verde
    ruta = os.environ.get("GITHUB_STEP_SUMMARY")
    if ruta:
        try:
            with open(ruta, "a", encoding="utf-8") as fh:
                fh.write("### Revisión de la sombra (%s)\n\n```\n%s\n```\n" % ("OK" if ok else "FALLA", resumen))
        except OSError:
            pass
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
