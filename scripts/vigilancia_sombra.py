#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vigilancia de la sombra de K (S156, arreglo 4 de docs/AUDIT_S155.md §5, hallazgo V1-04).

POR QUÉ (fenómeno → mecanismo): el detector K (adoptado el 2026-10-18, #850) dejó de usar el Test 1
integrado en el ROI, que era lo que veía la señal térmica débil en un volcán nevado: un foco incandescente
chico, sub-píxel, al empezar una fase efusiva. Con K la réplica publica mucho menos ruido, pero el costo
posible es justamente ese evento incipiente de baja energía. La regla de adopción
(experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md §4, paso 9) dejó una SOMBRA para vigilarlo: el
laboratorio `experimental`, congelado en el detector anterior (C0), corre a diario en data/experimental_v2/.
Si MIROVA publica una alerta, la sombra la publica y producción calla, K está perdiendo algo que C0 veía.
Hasta S156 la regla existía y el código no.

Lectura decidida por Nicolás el 2026-10-19 (marca al inicio del paso 9 de la regla): la unidad es la PASADA
y la vigilancia cuenta desde la ADOPCIÓN (CAMBIO_DETECTOR_UTC de frontend/cambio_detector.js). Lo anterior
(datos reprocesados con K que la sombra también cubre) se informa como RETROSPECTIVO y no dispara.

Qué mide, con el predicado del tablero ejecutado con node (banco de paridad) para producción y para la sombra:
- REVERSIÓN (pre-autorizada): una alerta protegida A (alerta del scraper de 1 MW o más) nocturna que la
  sombra publica y producción calla. El script NO revierte: lo dice. La regla pide confirmarla en la cabecera
  de la imagen de MIROVA y que la sesión que la detecte haga `git revert` del PR de adopción.
- INVESTIGAR (sin reversión): (i) alertas Muy Bajo (bajo 1 MW, sin las mínimas de D-9) de VIIRS 375 que la sombra
  publica y producción calla, por volcán, si la cota inferior de Wilson de su tasa supera la cota superior del
  A/B con la misma regla (SE: 7 de 161 en V1, 12 de 343 en V2; ver COTAS_AB); en MODIS y VIIRS 750 el A/B no
  guardó la pérdida diferencial y se informa sin disparar;
  (ii) persistencia, tres noches seguidas en un volcán con una alerta que la sombra publica y producción no;
  (iii) publicación de VIIRS 375 de producción en negativos limpios, si la cota inferior de Wilson supera la
  cota superior del A/B (la mayor de V1 y V2), también con la etiqueta original. La reversión y la
  persistencia usan D-9 SN: una alerta mínima no es alerta.
- Duración: hasta ver 29 protegidas A nocturnas en la sombra después de la adopción, o 120 días.
- Vigilancia ciega: la sombra dejó de producir, no hay frontera o adopción declaradas, o la «sombra» trae
  records de producción. Una vigilancia ciega no da error: da VERDE. Por eso cada caso tiene su veredicto.
- SIN_OBJETO (S193, auditoría Codex ronda 2, F11-106): ningún sensor de producción sigue en K (los tres con la vía
  desde el 2026-11-11 y la historia reemplazada el 2026-11-12): no hay K que comparar con la sombra C0. No abre issue.

Salida: data/audit_continuous/sombra_latest.json y una línea en sombra_history.jsonl.
"""
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from math import sqrt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import auto_audit_weekly as aa  # noqa: E402
import clase_mirova as cm  # noqa: E402
import perdidas_aceptadas as pa  # noqa: E402  S217

SOMBRA = os.path.join(ROOT, "data", "experimental_v2")
PERFIL_SOMBRA = "experimental"
PERFIL_PRODUCCION = "mirova_equivalent"
OUTDIR = aa.OUTDIR
PROTEGIDAS_OBJETIVO = 29     # con 29, una pérdida de 1 de cada 10 se ve con 95 % (1 − 0,9^29), paso 9
DIAS_MAXIMOS = 120
MAX_DIAS_SOMBRA_SIN_DATOS = 3   # experimental-diario corre una vez al día; tres días sin datos es falla
TOL_S = cm.VENTANA_S            # el pareo del etiquetador (banco_paridad.TOL_S)

# Cotas del A/B de adopción (detector K, lectura A), sección 6 de experiments/_s153_fk_v2/v1.log y v2.log:
# «Muy Bajo perdidas k de n» y «negativos publicados k de n». Para los negativos la regla dice «se usa la mayor
# de V1 y V2». Para las Muy Bajo cita V1, 16 de 194, que es VIIRS 375: ahí C0 no perdió ninguna (0 de 194), así
# que la pérdida de K ES la diferencial (sombra publica, producción calla) que mide el disparador. En MODIS y
# VIIRS 750 C0 también perdía (4 de 4 y 10 de 30 en V1) y el A/B no guardó el detalle por pasada: no hay cota
# diferencial y (i) se informa sin disparar (verificador de S156, hallazgo 3). Lo vigila
# tests/test_vigilancia_sombra_s156.py contra el log.
#
# DECISIÓN de Nicolás (2026-10-19, después de los verificadores): el disparador (i) es coherente con D-9. Las
# mínimas (0,05 MW o menos en VIIRS 375, NONE en el banner de MIROVA) NO cuentan, y la cota es la del A/B medida con
# la misma regla, SE (`reglas_d9.SE` de experiments/_s153_fk_v2/v1.json y v2.json): K pierde 7 Muy Bajo en V1 (suma
# SE 28 menos 21 negativos, que SE no cambia) y 12 en V2 (49 menos 37). Las 16 y 26 de la etiqueta original incluían
# 9 y 14 mínimas. El denominador con SE no quedó guardado: 33 pasadas pasan de «pos» a «mínima» en V1 y 45 en V2, y
# no todas estaban en el denominador de Muy Bajo (el verificador 4 lo acotó a 163 a 166 en V1, por las sólo OCR de
# Suomi NPP que el A/B excluye, y a cerca de 350 en V2, por las de marzo que `decide_sensor` deja fuera). Se toma 161
# y 343, el menor posible, que da la cota MÁS ALTA (0,0870 contra 0,0845 a 0,086 con el real): dispara menos, igual
# que «la mayor de V1 y V2». Con la etiqueta original, el único disparo con datos reales habría sido Llaima
# VIIRS 375 2026-10-03 07:06, 0,01 MW, una pasada que MIROVA llama NONE (verificador 3).
COTAS_AB = {
    "muy_bajo": {"VIIRS375": {"V1_SE": (7, 161), "V2_SE": (12, 343)}},
    "negativos": {"VIIRS375": {"V1": (21, 832), "V2": (37, 1010)}},
}
# DECISIÓN de Nicolás (2026-10-19): las pasadas ya juzgadas se anotan en un archivo versionado, junto a la regla, y no
# vuelven a disparar; sin eso una candidata sale todos los días hasta 120 días y cerrar su issue lo reabre.
# S217: la ruta se declara en scripts/perdidas_aceptadas.py, que el audit semanal también lee (registro único).
JUZGADAS = pa.JUZGADAS_SOMBRA_K


def wilson(k, n, z=1.96):
    """Intervalo de Wilson al 95 % de k/n. (None, None) si n = 0."""
    if not n:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    m = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - m), min(1.0, c + m))


def cota_superior(tipo, sensor):
    """La mayor de las cotas superiores de V1 y V2, o None si el A/B no dejó cota para ese sensor."""
    cotas = COTAS_AB[tipo].get(sensor)
    return max(wilson(k, n)[1] for k, n in cotas.values()) if cotas else None


def leer_adopcion(path=aa.CAMBIO_DETECTOR_JS):
    """Instante 'YYYY-MM-DD HH:MM:SS' (UTC) del merge de adopción de K (CAMBIO_DETECTOR_UTC), o None.
    Con segundos: la adopción fue a las 09:57:30 y una pasada de las 09:57:10 es todavía de antes."""
    try:
        with open(path, encoding="utf-8") as fh:
            m = re.search(r'CAMBIO_DETECTOR_UTC\s*=\s*"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})(:\d{2})?', fh.read())
    except OSError:
        return None
    return f"{m.group(1)} {m.group(2)}{m.group(3) or ':00'}" if m else None


def _diurna_por_defecto():
    coords = aa._coords_por_volcan()

    def diurna(b, vol, dt):
        ll = coords.get(vol)
        return bool(ll) and aa.es_pasada_diurna_descartada(b, ll[0], ll[1], dt)
    return diurna


def _publica(cands):
    return None if not cands else any(r["pub"] for r in cands)


def pasadas_de_alerta(filas, prod, sombra, win, diurna=None):
    """Cada pasada nocturna de la ventana con alerta de MIROVA (lectura A: ALERTA_TERMICA u ALERTA_TERMICA_OCR,
    nunca las filas sin geometría), con lo que hicieron producción y sombra en el MISMO sensor:
    `prod_pub` / `sombra_pub` = True o False si hay record a ±120 s, None si no miró.

    `minima`: la pasada es mínima según D-9 (todas sus alertas de 0,05 MW o menos en VIIRS 375). La regla SN
    dice que ahí MIROVA no vio nada: no cuenta para la reversión, la persistencia ni el disparador (i) (decisión
    de Nicolás del 2026-10-19: (i) coherente con D-9, contra la cota SE del A/B).
    """
    diurna = diurna or _diurna_por_defecto()
    minimas = cm.aplicar_regla_minimas(filas, "SN").minimas
    por_pasada = defaultdict(list)
    for f in filas:
        if f.get("tipo") in cm.TIPOS_ALERTA and win[0] <= f["fecha_utc"][:10] <= win[1]:
            por_pasada[cm.clave_pasada(f)].append(f)
    idx = {"prod": defaultdict(list), "sombra": defaultdict(list)}
    for nombre, recs in (("prod", prod), ("sombra", sombra)):
        for r in recs:
            idx[nombre][(r["vol"], r["b"])].append(r)
    out = []
    for clave, fs in sorted(por_pasada.items()):
        vol, b, minuto = clave
        try:
            dt = datetime.fromisoformat(fs[0]["fecha_utc"][:19]).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if diurna(b, vol, dt):
            continue
        # El pareo es por volcán Y sensor: en PCC el 2026-10-10 K publicó la pasada en VIIRS 375 y calló en
        # VIIRS 750; parear sin sensor borra justo la pérdida (mutación M1 del verificador 2).
        cerca = {n: [r for r in idx[n].get((vol, b), []) if abs((r["dt"] - dt).total_seconds()) <= TOL_S]
                 for n in idx}
        vrps = [f["vrp_mw"] for f in fs if f.get("vrp_mw") is not None]
        protegidas = [f for f in fs if cm.alerta_protegida(f)]
        # A119, como en el auto-audit: una protegida que descansa sólo en el OCR de Suomi NPP antes del hito
        # puede llevar la distancia de otra pasada (el VRP sí es suyo).
        sospechosa = (bool(protegidas) and {f.get("source") for f in protegidas} == {"OCR"}
                      and minuto[:10] < aa.HITO_OCR_SUOMI_NPP
                      and any("SNPP" in (r.get("sensor") or "") for n in cerca for r in cerca[n]))
        out.append({"volcano": vol, "sensor": b, "fecha_utc": minuto,
                    "instante_utc": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "vrp_mirova_mw": round(max(vrps), 3) if vrps else None,
                    "protegida": bool(protegidas), "minima": clave in minimas,
                    "referencia_sospechosa": sospechosa,
                    "prod_pub": _publica(cerca["prod"]), "sombra_pub": _publica(cerca["sombra"])})
    return out


def _corridas(fechas, largo=3):
    """Corridas de noches consecutivas de `largo` o más."""
    dias = sorted({date.fromisoformat(f) for f in fechas})
    out, actual = [], []
    for d in dias:
        if actual and (d - actual[-1]).days == 1:
            actual.append(d)
        else:
            if len(actual) >= largo:
                out.append(actual)
            actual = [d]
    if len(actual) >= largo:
        out.append(actual)
    return [[d.isoformat() for d in c] for c in out]


def _sombra_si_produccion_no(pasadas):
    """Pasadas que la sombra publica y producción, que SÍ miró, calla. Sin record de producción no es «calla»."""
    return [p for p in pasadas if p["sombra_pub"] is True and p["prod_pub"] is False]


def _persistencia(calla):
    por_volcan = defaultdict(list)
    for p in calla:
        por_volcan[p["volcano"]].append(p["fecha_utc"][:10])
    return [{"volcano": v, "noches": c} for v, fs in sorted(por_volcan.items()) for c in _corridas(fs)]


def _instante(adopcion):
    return datetime.strptime(adopcion, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)


def leer_juzgadas(path=JUZGADAS, saltadas=None):
    """Claves (volcán, sensor, minuto) de las pasadas ya juzgadas, con su registro. Archivo ausente = ninguna;
    archivo ilegible (JSON roto, sin lista `pasadas`) = error: una lista de excepciones que no se puede leer no se
    ignora en silencio y el workflow abre el issue «el script falló».

    S219 (decisión 11 del bloque S219, Nicolás, 2026-12-11). POR QUÉ: hasta S218 una sola ENTRADA mal escrita hacía
    caer el script entero y la vigilancia quedaba ciega para todos los volcanes hasta que alguien corrigiera el JSON.
    Ahora la entrada mal escrita o ambigua se SALTA: no se acepta (esa pasada vuelve a poder disparar, el lado seguro:
    más avisos, no menos), las demás se leen y el aviso se agrega a `saltadas`. Cada vigilancia lo deja en
    `juzgadas_saltadas` de su JSON de salida y su workflow abre con eso el issue «juzgada mal escrita». Sin lista, el
    aviso se imprime en el log: nunca se salta en silencio. Mismo criterio que el registro del audit
    (perdidas_aceptadas.aceptadas_con_avisos), con las mismas reglas (`pa.fecha_valida`, `pa.vrp_valido`,
    `pa.misma_decision`). Prueba: tests/test_juzgadas_saltan_con_aviso_s219.py.
    """
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    pasadas = d["pasadas"]
    if not isinstance(pasadas, list):
        raise ValueError(f"{path} ilegible: 'pasadas' no es una lista")

    def saltar(texto):
        texto = f"{texto}; no se acepta: la pasada vuelve a poder disparar hasta que se corrija la entrada"
        if saltadas is None:
            print("AVISO:", texto)
        else:
            saltadas.append(texto)

    out, ambiguas = {}, set()
    for p in pasadas:
        # Formato estricto: una entrada mal escrita («T», hora sin cero, nombre de volcán distinto) no calzaría con
        # ninguna pasada y la candidata seguiría disparando sin que nadie entienda por qué (verificador 4, hallazgo 4).
        # Hasta S218 el script caía; desde S219 la entrada se salta con aviso (ver el docstring).
        if (not isinstance(p, dict) or p.get("volcano") not in aa.VOLS or p.get("sensor") not in aa.SENSORS
                or not pa.fecha_valida(p.get("fecha_utc"))):
            # S217 (R14FAB-103, acta de la ronda 14, decisión 5): la fecha se valida con la misma regla que el audit
            # (pa.fecha_valida, con calendario); «2026-99-99 88:77» pasaba el formato y nunca calzaba con una pasada.
            saltar(f"entrada inválida en {path}: {p!r}; se espera volcano de {aa.VOLS}, sensor de {aa.SENSORS} y "
                   "fecha_utc 'YYYY-MM-DD HH:MM' que exista en el calendario")
            continue
        # S210 (R8FU-106, acta de la ronda 10, decisión 1): lo que se juzgó, para saber si MIROVA cambió después.
        # S217 (verificador de #1273, gravedad 3): el VRP se valida con la misma regla que el audit
        # (pa.vrp_valido). Antes pasaban Infinity y NaN: con ellos `juzgada()` nunca ve subir a MIROVA y una pasada de
        # 500 MW quedaba como juzgada, con la vigilancia callada.
        if pa.vrp_valido(p.get("vrp_mirova_mw")) is None or not isinstance(p.get("protegida"), bool):
            saltar(f"entrada inválida en {path}: {p!r}; desde S210 cada juzgada lleva vrp_mirova_mw (el VRP de MIROVA "
                   f"juzgado, número finito entre 0 y {pa.VRP_MAX_MW:g} MW) y protegida (true o false)")
            continue
        # S217 (R14FAB-101, acta de la ronda 14, decisión 2): una pasada anotada dos veces con VRP, motivo o protegida
        # distintos es ambigua. Antes ganaba la última (1 y 50 MW: la vigilancia callaba hasta 50 y el audit volvía a
        # dar flag sobre 1). Misma regla que el audit (pa.misma_decision): ambigua, no se acepta NINGUNA de sus
        # anotaciones (hasta S218 caía); idéntica, se lee una vez. Una tercera anotación no la rehabilita.
        k = (p["volcano"], p["sensor"], p["fecha_utc"])
        if k in ambiguas:
            continue
        if k in out:
            if not pa.misma_decision(out[k], p):
                saltar(f"pasada {k} juzgada dos veces en {path} con VRP, motivo o protegida distintos "
                       f"({out[k].get('vrp_mirova_mw')!r} y {p.get('vrp_mirova_mw')!r} MW); dejar una sola entrada")
                ambiguas.add(k)
                del out[k]
            continue
        out[k] = p
    return out


def juzgada(p, juzgadas) -> bool:
    """¿La pasada `p` sigue cubierta por su juzgada? S210 (R8FU-106 y R10FX-101/105; acta de la ronda 10, decisión 1).

    POR QUÉ no basta la clave (volcán, sensor, minuto): MIROVA relee sus pasadas (latest.php y el OCR se corrigen) y una
    alerta marginal juzgada con 1 MW puede volver con 50 MW; eso ya no es lo que se juzgó y la vigilancia debe avisar.
    La juzgada deja de valer si hoy MIROVA dice más VRP que el juzgado (el de la decisión, que cubre el máximo de sus
    filas; con una pasada sólo OCR, no el piso truncado que calcula la vigilancia, ver el esquema de los JSON) o si la
    pasada pasó a protegida. Una juzgada sin esos campos (armada a mano en una prueba antigua; los
    archivos los exigen, ver leer_juzgadas) vale por clave, como antes. Prueba: tests/test_r8fu106_juzgadas_caducan_s210.py.
    """
    j = (juzgadas or {}).get(_clave(p))
    if j is None:
        return False
    vrp_juzgado, vrp_hoy = j.get("vrp_mirova_mw"), p.get("vrp_mirova_mw")
    if vrp_juzgado is not None and vrp_hoy is not None and vrp_hoy > vrp_juzgado + 1e-6:
        return False
    if j.get("protegida") is False and p.get("protegida") is True:
        return False
    return True


def leer_rachas_juzgadas(path=JUZGADAS):
    """Noches de persistencia ya juzgadas, por volcán: {volcán: {noche, ...}}. DECISIÓN de Nicolás (2026-10-19):
    una racha de tres noches que ya se investigó deja de disparar; si se alarga con una noche nueva, vuelve a disparar,
    porque es evidencia nueva. Sin esto la racha disparaba todos los días para siempre (verificador 5, hallazgo 1).
    Mismo archivo y mismo formato estricto que las pasadas."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    out = defaultdict(set)
    for r in d.get("rachas", []):
        noches = r.get("noches") or []
        if (r.get("volcano") not in aa.VOLS or not noches
                or not all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", n or "") for n in noches)):
            raise ValueError(f"racha inválida en {path}: {r!r}; se espera volcano de {aa.VOLS} y noches "
                             "'YYYY-MM-DD'")
        out[r["volcano"]].update(noches)
    return dict(out)


def _clave(p):
    return (p["volcano"], p["sensor"], p["fecha_utc"][:16])


def disparadores(pasadas, negs_prod, hoy, adopcion=None, juzgadas=None, rachas_juzgadas=None):
    """Los tres niveles del paso 9 sobre las pasadas POSTERIORES a la adopción; lo anterior, retrospectivo.

    `adopcion`: 'YYYY-MM-DD HH:MM:SS' UTC (por defecto, la del tablero). `negs_prod`: records de producción
    etiquetados por el banco, con `dt` y `lab_original`. Sin adopción declarada no hay nada prospectivo.
    `juzgadas`: {(volcán, sensor, minuto): registro} de las pasadas ya decididas. Una juzgada sale SÓLO de la
    reversión (lo que se decidió fue si revertir): sigue contando en la persistencia, en los conteos y en la
    duración, porque la sombra la vio igual (verificador 4 de S156, hallazgo 2).
    """
    adopcion = adopcion or leer_adopcion()
    juzgadas = juzgadas or {}
    rachas_juzgadas = rachas_juzgadas or {}
    corte = adopcion or "9999-99-99 99:99:99"
    pros = [p for p in pasadas if p["instante_utc"] >= corte]
    retro = [p for p in pasadas if p["instante_utc"] < corte]

    # Plazo de la regla PASADA POR PASADA (verificador 4, hallazgo 1): «hasta ver 29 protegidas» o 120 días. Una
    # protegida está dentro del plazo si es una de las primeras 29 vistas en la sombra (la 29.ª incluida) y su
    # instante es anterior al vencimiento, que es el INSTANTE de adopción más 120 días (no la medianoche: verificador
    # 5). La clase todavía puede cambiar si entra o sale de la referencia una protegida ANTERIOR (fila tardía o
    # perdida); en los snapshots semanales no se ha visto con protegidas (verificador 5, e2).
    vence = ((date.fromisoformat(adopcion[:10]) + timedelta(days=DIAS_MAXIMOS)).isoformat()
             if adopcion else None)
    vence_utc = ((_instante(adopcion) + timedelta(days=DIAS_MAXIMOS)).strftime("%Y-%m-%d %H:%M:%S")
                 if adopcion else None)
    vistas_pros = sorted((p for p in pros if p["protegida"] and p["sombra_pub"] is not None),
                         key=lambda p: (p["instante_utc"], p["volcano"], p["sensor"]))
    orden = {_clave(p): i + 1 for i, p in enumerate(vistas_pros)}

    def dentro_de_plazo(p):
        return (bool(vence_utc) and orden.get(_clave(p), 10 ** 9) <= PROTEGIDAS_OBJETIVO
                and p["instante_utc"] < vence_utc)

    calla = _sombra_si_produccion_no(pros)
    candidatas = [p for p in calla if p["protegida"] and not juzgada(p, juzgadas)]
    reversion = [p for p in candidatas if dentro_de_plazo(p)]
    fuera_de_plazo = [p for p in candidatas if not dentro_de_plazo(p)]

    # (i) Muy Bajo de VIIRS 375 por volcán, coherente con D-9 (decisión de Nicolás): sin las mínimas, y contra la
    # cota del A/B medida con la regla SE.
    muy_bajo = {}
    conteo = defaultdict(lambda: [0, 0])
    for p in pros:
        if p["protegida"] or p["minima"] or p["prod_pub"] is None or p["sombra_pub"] is None:
            continue
        c = conteo[(p["volcano"], p["sensor"])]
        c[1] += 1
        c[0] += bool(p["sombra_pub"] and not p["prod_pub"])
    for (vol, s), (kk, n) in sorted(conteo.items()):
        lo, hi = wilson(kk, n)
        cota = cota_superior("muy_bajo", s)
        muy_bajo[f"{vol}|{s}"] = {"k": kk, "n": n, "wilson": [round(lo, 4), round(hi, 4)],
                                  "cota_ab": round(cota, 4) if cota is not None else None,
                                  "dispara": cota is not None and lo > cota}

    # (ii) persistencia: «una alerta de MIROVA»; con D-9 SN, las mínimas no son alertas.
    rachas = _persistencia([p for p in calla if not p["minima"]])
    # Una racha cuyas noches están TODAS juzgadas no dispara; si suma una noche nueva, sí (decisión de Nicolás).
    persistencia = [r for r in rachas if not set(r["noches"]) <= rachas_juzgadas.get(r["volcano"], set())]
    persistencia_juzgada = [r for r in rachas if r not in persistencia]

    # (iii) negativos limpios de VIIRS 375 con la etiqueta ORIGINAL, la misma con que se midió la cota del A/B:
    # SN convierte en negativo una pasada donde MIROVA vio algo de 0,05 MW o menos y casi duplica la tasa
    # (verificador 2 de S156, hallazgo 6).
    corte_dt = _instante(adopcion) if adopcion else None
    negs = [r for r in negs_prod if r["b"] == "VIIRS375" and r.get("lab_original") == "neg_limpio"
            and corte_dt is not None and r["dt"] >= corte_dt]
    kn = sum(bool(r["pub"]) for r in negs)
    lo, hi = wilson(kn, len(negs))
    cota = cota_superior("negativos", "VIIRS375")
    negativos = {"k": kn, "n": len(negs), "wilson": [round(lo, 4), round(hi, 4)] if negs else None,
                 "cota_ab": round(cota, 4), "dispara": bool(negs) and lo > cota}

    vistas = len(vistas_pros)
    duracion = {"protegidas_vistas_en_sombra": vistas, "objetivo": PROTEGIDAS_OBJETIVO,
                "adopcion": adopcion, "vence": vence, "vence_utc": vence_utc,
                "cumplida": vistas >= PROTEGIDAS_OBJETIVO or bool(vence and hoy >= vence)}

    calla_retro = _sombra_si_produccion_no(retro)
    retrospectivo = {
        "nota": "anterior a la adopción (datos K reprocesados): se informa y no dispara; una pérdida protegida "
                "se investiga con un issue abierto a mano (el retrospectivo es fijo: la sombra no crece hacia "
                "atrás). REGLA_ADOPCION §4 paso 9, lectura del 2026-10-19",
        "n_pasadas": len(retro),
        "protegidas_vistas_en_sombra": sum(1 for p in retro if p["protegida"] and p["sombra_pub"] is not None),
        "protegidas_que_la_sombra_publica_y_k_calla": [p for p in calla_retro if p["protegida"]],
        "muy_bajo_que_la_sombra_publica_y_k_calla": sum(1 for p in calla_retro if not p["protegida"]),
        "persistencia": _persistencia([p for p in calla_retro if not p["minima"]]),
    }

    # Fuera del plazo, una candidata se sigue informando pero ya no está pre-autorizada (decisión de Nicolás).
    if reversion:
        veredicto = "REVERSION_CANDIDATA"
    elif fuera_de_plazo:
        veredicto = "CANDIDATA_FUERA_DE_PLAZO"
    elif persistencia or negativos["dispara"] or any(m["dispara"] for m in muy_bajo.values()):
        veredicto = "INVESTIGAR"
    else:
        veredicto = "VERDE"
    return {"veredicto": veredicto, "reversion": reversion, "fuera_de_plazo": fuera_de_plazo, "muy_bajo": muy_bajo,
            "persistencia": persistencia, "persistencia_juzgada": persistencia_juzgada,
            "negativos_VIIRS375": negativos, "duracion": duracion,
            "retrospectivo": retrospectivo,
            "juzgadas": [dict(p, juicio=juzgadas[_clave(p)]) for p in pasadas if juzgada(p, juzgadas)]}


def _avisos_frescura(recs, hoy, nombre, revisar, vols=None, sensores=None):
    """Frescura POR VOLCÁN Y SENSOR. Si un lado muere en un solo volcán o en un solo sensor, sumar todo lo deja
    verde: el verificador 2 lo mostró con la sombra de Chillán (protegida de 5 MW, VERDE) y el 3 con la sombra
    sin MODIS (13 protegidas MODIS sin mirar, VERDE)."""
    # S180 (#989): None es «sin indicación» y vale los tres sensores; una lista vacía es «ningún sensor sigue en K» (los
    # tres con la vía desde 2026-11-11) y no exige nada. Con `or`, la lista vacía volvía a los tres y daba MODIS ciego.
    # Guard: tests/test_vigilancia_sombra_sin_k_s180.py
    vols = aa.VOLS if vols is None else vols
    sensores = aa.SENSORS if sensores is None else sensores
    ultima = defaultdict(str)
    for r in recs:
        ultima[(r["vol"], r["b"])] = max(ultima[(r["vol"], r["b"])], r["noche"])
    av = []
    for v in vols:
        for s in sensores:
            u = ultima.get((v, s))
            if not u:
                av.append(f"no hay records de {nombre} de {v} en {s} en la ventana: ese volcán y sensor están ciegos")
                continue
            dias = (date.fromisoformat(hoy) - date.fromisoformat(u)).days
            if dias > MAX_DIAS_SOMBRA_SIN_DATOS:
                av.append(f"{nombre} de {v} en {s} no produce hace {dias} días (último dato {u}): revisar "
                          f"{revisar}; mientras tanto ese volcán y sensor están ciegos")
    return av


def avisos_sombra(sombra, hoy, vols=None, sensores=None):
    return _avisos_frescura(sombra, hoy, "la sombra", "experimental-diario.yml", vols, sensores)


def avisos_produccion(prod, hoy, vols=None, sensores=None):
    """Producción sin records de K en un volcán o sensor (por ejemplo, si el filtro por `codigo_sha` deja
    todo afuera) tampoco puede «callar»: la vigilancia no la ve (verificador 3, hallazgo 1)."""
    return _avisos_frescura(prod, hoy, "producción (K)", "nrt.yml y la marca de régimen", vols, sensores)


def avisos_referencia(filas, hoy):
    """Una referencia de MIROVA vacía o detenida no da alertas y la vigilancia sale VERDE sin mirar nada
    (verificador 3, hallazgo 1). Se mide sobre TODAS las filas, RUTINA incluidas, como el auto-audit
    (`MAX_GT_STALE_DAYS`): un período sin alertas es legítimo, un archivo que no crece no."""
    fechas = [f["fecha_utc"][:10] for f in filas if (f.get("fecha_utc") or "")[:4].isdigit()]
    if not fechas:
        return ["la referencia de MIROVA está vacía: no hay contra qué vigilar"]
    dias = (date.fromisoformat(hoy) - date.fromisoformat(max(fechas))).days
    if dias > aa.MAX_GT_STALE_DAYS:
        return [f"la referencia de MIROVA no registra nada hace {dias} días (última fila {max(fechas)}): "
                "es el scraper de Mirova-v1, no los volcanes"]
    return []


def avisos_referencia_por_volcan(filas, hoy, sensores=None, vols=None):
    """S211, R10FX-108 (acta r10, decisión 2). POR QUÉ: MIROVA anota una fila por pasada de cada volcán, haya o no
    anomalía; si el scraper deja de leer UN volcán, la fecha global y la de su sensor siguen frescas con los otros
    diez y la vigilancia salía VERDE con ese volcán sin referencia. La misma regla de `MAX_GT_STALE_DAYS`, por volcán
    y sensor. Medido en la referencia viva (2026-12-03): desde enero de 2026 ningún par pasó más de 2 días sin fila,
    así que no da falsas alarmas. Si TODOS los volcanes de un sensor están atrasados se da un solo aviso de sensor
    (el motivo es el sensor, no once volcanes). Guard: tests/test_r10fx108_referencia_por_volcan_s211.py"""
    vols = aa.VOLS if vols is None else vols
    sensores = aa.SENSORS if sensores is None else sensores
    ultima = {}
    for f in filas:
        d = (f.get("fecha_utc") or "")[:10]
        if d[:4].isdigit():
            k = (f.get("volcano"), f.get("sensor_bucket"))
            ultima[k] = max(ultima.get(k, ""), d)
    av = []
    for s in sensores:
        del_sensor = []
        for v in vols:
            u = ultima.get((v, s))
            if not u:
                del_sensor.append(f"la referencia de MIROVA no trae ninguna fila de {v} en {s}: ese volcán y sensor "
                                  "no tienen contra qué vigilarse (¿el scraper de Mirova-v1 dejó de leerlo?)")
                continue
            dias = (date.fromisoformat(hoy) - date.fromisoformat(u)).days
            if dias > aa.MAX_GT_STALE_DAYS:
                del_sensor.append(f"la referencia de MIROVA no registra {v} en {s} hace {dias} días (última fila {u}) "
                                  "aunque el resto sigue llegando: es el scraper de Mirova-v1 o la tabla de MIROVA, "
                                  "no el volcán")
        if vols and len(del_sensor) == len(vols):
            av.append(f"la referencia de MIROVA no registra ningún volcán en {s} hace más de {aa.MAX_GT_STALE_DAYS} "
                      "días: es el scraper de Mirova-v1 o la tabla de MIROVA, no los volcanes")
        else:
            av.extend(del_sensor)
    return av


def avisos_de_referencia(filas, hoy):
    """S211 (R10FX-108): frescura de la referencia global y, si la global está bien, por volcán y sensor. Con la
    global fresca, un volcán sin filas pasaba; con la global ya detenida, su aviso dice el motivo y los de cada par
    sólo lo repetirían."""
    ref_global = avisos_referencia(filas, hoy)
    return ref_global or avisos_referencia_por_volcan(filas, hoy)


def avisos_perfiles(prod, sombra):
    """Una «sombra» que trae records de producción, o al revés, hace que las dos digan lo mismo: la vigilancia
    da VERDE sin mirar nada (mutación del verificador de S156). La marca de régimen dice el perfil cuando
    existe (en la sombra falta en unos 75 % de los records, que no cuentan ni a favor ni en contra)."""
    av = []
    mal_s = sum(1 for r in sombra if r.get("perfil") == PERFIL_PRODUCCION)
    mal_p = sum(1 for r in prod if r.get("perfil") == PERFIL_SOMBRA)
    if mal_s:
        av.append(f"{mal_s} records de la sombra traen el perfil {PERFIL_PRODUCCION}: no es la sombra")
    if mal_p:
        av.append(f"{mal_p} records de producción traen el perfil {PERFIL_SOMBRA}: no es producción")
    return av


def claves_via():
    """S172 (mini auditoría MA172-101/302): claves (volcán, sensor, 'YYYY-MM-DD HH:MM') de los records de producción con
    `via_codigo_mirova: true`, leídas de data/mirova_equivalent/ con la misma función del auto-audit. El banco de paridad
    no copia esa marca, así que se cruza por clave. S176: de cualquier sensor, para el encendido de los dos VIIRS."""
    return aa.claves_via(aa.cargar_records()[0])


def sensores_de_k(via):
    """S176: los sensores de producción que siguen en K: los que no tienen records de la vía. Sin esto, la vigilancia de
    K quedaría ciega tres días después del encendido de cualquier sensor."""
    con_via = {aa.our_bucket(str(k[1] or "")) for k in (via or ())}
    return [s for s in aa.SENSORS if s not in con_via]


def cargar_insumos(win, via=None):
    """Referencia unificada, records de producción (sólo K) y de la sombra, con el predicado del tablero.
    Los de producción quedan etiquetados por el banco con la regla original en `lab_original` (para los
    negativos limpios, como la cota del A/B) y con D-9 SN en `lab`.

    S172 (MA172-101/302): «sólo K» se decidía por `codigo_sha`, y desde el encendido de MODIS los records de la vía
    también lo traen; se quitan por clave (`via`, por defecto claves_via()). Sin esto, una protegida que la vía calla y
    C0 publica abría el issue que pide revertir K. La pérdida de la vía la vigila scripts/vigilancia_guardia_modis.py."""
    import banco_paridad as bp  # noqa: E402  (node; se carga en runtime)
    from referencia_mirova_unificada import cargar_referencia_unificada  # noqa: E402
    via = claves_via() if via is None else via
    coords = aa._coords_por_volcan()
    inner = bp.inner_desde_html()
    filas = cargar_referencia_unificada(aa.CONS, aa.OCR)
    prod = [r for r in bp.cargar_nuestros(coords, inner, win) if r.get("sha")   # sólo records de K
            and (not via or (r["vol"], r.get("sensor"), r["dt"].strftime("%Y-%m-%d %H:%M")) not in via)]
    sombra = bp.cargar_nuestros(coords, inner, win, data=SOMBRA)
    bp.etiquetar(prod, *bp.indexar_referencia(filas, coords, win)[:3])
    for r in prod:
        r["lab_original"] = r["lab"]
    bp.etiquetar(prod, *bp.indexar_referencia(filas, coords, win, regla_minimas="SN")[:3])
    return filas, prod, sombra


def evaluar(hoy):
    """Todo menos escribir: devuelve el dict de salida."""
    frontera, adopcion = aa.leer_frontera_k(), leer_adopcion()
    out = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "regla": "experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md §4 paso 9 (lectura del 2026-10-19)",
           "frontera_datos_k": frontera, "adopcion_k_utc": adopcion}
    if frontera is None or adopcion is None:
        out.update({"veredicto": "VIGILANCIA_CIEGA", "avisos": [
            "no se leyeron DATOS_K_DESDE_UTC y CAMBIO_DETECTOR_UTC de frontend/cambio_detector.js: no se sabe "
            "desde cuándo vigilar"]})
        return out
    win = (frontera, hoy)
    via = claves_via()
    filas, prod, sombra = cargar_insumos(win, via=via)
    pasadas = pasadas_de_alerta(filas, prod, sombra, win)
    # S219 (decisión 11 del bloque S219): una juzgada mal escrita se salta con aviso en vez de tumbar la vigilancia;
    # el aviso va a `juzgadas_saltadas` y el workflow abre el issue «juzgada mal escrita».
    saltadas = []
    d = disparadores(pasadas, prod, hoy, adopcion, juzgadas=leer_juzgadas(JUZGADAS, saltadas),
                     rachas_juzgadas=leer_rachas_juzgadas())
    # S172: desde el encendido de la vía, MODIS de producción ya no es K y su frescura de K no se exige (si no, esta
    # vigilancia quedaría ciega para siempre tres días después del encendido). Sin records de la vía, lo de siempre.
    sensores_k = sensores_de_k(via)
    # S211 (R10FX-108): la referencia también por volcán y sensor (avisos_de_referencia).
    avisos = (avisos_de_referencia(filas, hoy) + avisos_sombra(sombra, hoy)
              + avisos_produccion(prod, hoy, sensores=sensores_k) + avisos_perfiles(prod, sombra))
    # Un aviso no tapa una reversión ni una investigación: sólo impide que la falta de disparos se lea como VERDE.
    veredicto = d["veredicto"]
    if veredicto == "VERDE" and avisos:
        veredicto = "VIGILANCIA_CIEGA"
    # S193 (auditoría Codex ronda 2, F11-106). POR QUÉ: esta vigilancia compara C0 contra K DE PRODUCCIÓN. Desde el
    # reemplazo de la historia del 2026-11-12 los tres sensores son de la vía y no queda K que comparar (0 de 73.779
    # records cumplían el filtro); salía VERDE todos los días sin mirar nada, contra su propio principio (una vigilancia
    # ciega no da error, da VERDE). Ahora dice SIN_OBJETO y no abre issue: la pérdida de la vía la vigilan las guardias
    # (vigilancia_guardia_*.py) y retirar la sombra C0 lo decide Nicolás (D1 de docs/PLAN_EXPERIMENTAL_S190.md). Un
    # disparador de K residual (caída a K) manda sobre SIN_OBJETO; los avisos quedan en `avisos`.
    sin_objeto = None
    if via and not sensores_k and veredicto in ("VERDE", "VIGILANCIA_CIEGA"):
        veredicto = "SIN_OBJETO"
        sin_objeto = ("sin K en producción: los tres sensores son de la vía «código MIROVA» y esta vigilancia no tiene "
                      f"K que comparar con la sombra C0 ({len(prod)} records de K en la ventana). La pérdida de la vía la "
                      "vigilan las guardias; retirar la sombra C0 lo decide Nicolás (D1, docs/PLAN_EXPERIMENTAL_S190.md)")
    out.update({"ventana": list(win), "veredicto": veredicto, "avisos": avisos,
                # S219: aparte de `avisos` a propósito: la vigilancia sí mira (no es ciega); la pasada saltada vuelve a
                # poder disparar. Abre su propio issue.
                "juzgadas_saltadas": saltadas,
                "sombra_desde": min((r["noche"] for r in sombra), default=None),
                "sombra_hasta": max((r["noche"] for r in sombra), default=None),
                "n_pasadas_alerta": len(pasadas),
                "n_pasadas_alerta_con_sombra": sum(1 for p in pasadas if p["sombra_pub"] is not None),
                **{k: v for k, v in d.items() if k != "veredicto"},
                "protegidas_sin_publicar_k": [p for p in pasadas if p["protegida"] and p["prod_pub"] is False]})
    if via:
        out["via_modis_excluida"] = len(via)   # S172: sólo con records de la vía, para no cambiar la salida de antes
        out["sensores_k"] = sensores_k         # S180: lista vacía = ningún sensor de producción sigue en K
    if sin_objeto:
        out["sin_objeto"] = sin_objeto         # S193, F11-106
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Vigilancia de la sombra de K (REGLA_ADOPCION.md §4 paso 9)")
    ap.add_argument("--cons", help="CSV consolidado de Mirova-v1 (por defecto, el snapshot del repo)")
    ap.add_argument("--ocr", help="CSV OCR de Mirova-v1 (por defecto, el snapshot del repo)")
    a = ap.parse_args(argv)
    # El workflow diario baja la referencia fresca a una carpeta temporal y la pasa acá: el consolidado del
    # snapshot sólo se refresca los lunes (audit-weekly), y una alerta de ayer tiene que poder disparar hoy.
    if a.cons:
        aa.CONS = a.cons
    if a.ocr:
        aa.OCR = a.ocr
    hoy = datetime.now(timezone.utc).date().isoformat()
    out = evaluar(hoy)
    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, "sombra_latest.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    linea = {"date": hoy, "veredicto": out["veredicto"], "adopcion_k_utc": out.get("adopcion_k_utc"),
             "n_reversion": len(out.get("reversion", [])), "n_fuera_de_plazo": len(out.get("fuera_de_plazo", [])),
             "protegidas_vistas_en_sombra": (out.get("duracion") or {}).get("protegidas_vistas_en_sombra"),
             "negativos_VIIRS375": out.get("negativos_VIIRS375")}
    with open(os.path.join(OUTDIR, "sombra_history.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(linea, ensure_ascii=False) + "\n")
    imprimir(out)


def imprimir(out):
    print(f"Vigilancia de la sombra: {out['veredicto']} · ventana {out.get('ventana')} · adopción "
          f"{out.get('adopcion_k_utc')} · sombra {out.get('sombra_desde')} a {out.get('sombra_hasta')}")
    if out.get("sin_objeto"):
        print("SIN OBJETO:", out["sin_objeto"])
    for a in out.get("avisos", []):
        print("AVISO:", a)
    for a in out.get("juzgadas_saltadas", []):
        print("JUZGADA SALTADA:", a)
    for p in out.get("reversion", []):
        print(f"  REVERSIÓN CANDIDATA: {p['volcano']} {p['sensor']} {p['fecha_utc']} UTC, MIROVA "
              f"{p['vrp_mirova_mw']} MW: la sombra publica y producción calla. Confirmar en la cabecera de la "
              "imagen de MIROVA antes de revertir (REGLA_ADOPCION.md §4 paso 9)")
    for p in out.get("fuera_de_plazo", []):
        print(f"  CANDIDATA FUERA DE PLAZO: {p['volcano']} {p['sensor']} {p['fecha_utc']} UTC, MIROVA "
              f"{p['vrp_mirova_mw']} MW: la sombra publica y producción calla, fuera del plazo de la regla; sin "
              "pre-autorización, decide Nicolás")
    estado = {True: "publica", False: "no publica", None: "sin record"}
    for p in out.get("protegidas_sin_publicar_k", []):
        print(f"  protegida que K no publica: {p['volcano']} {p['sensor']} {p['fecha_utc']} MIROVA "
              f"{p['vrp_mirova_mw']} MW · sombra: {estado[p['sombra_pub']]}"
              f"{' · referencia sospechosa (A119)' if p.get('referencia_sospechosa') else ''}")
    for k, m in (out.get("muy_bajo") or {}).items():
        if m["k"]:
            print(f"  Muy Bajo que la sombra publica y K no: {k} {m['k']} de {m['n']} · Wilson {m['wilson']} "
                  f"contra cota {m['cota_ab']}{' · DISPARA' if m['dispara'] else ''}")
    for p in out.get("persistencia", []):
        print(f"  PERSISTENCIA: {p['volcano']} noches {p['noches']}")
    for p in out.get("persistencia_juzgada", []):
        print(f"  persistencia ya juzgada (no dispara): {p['volcano']} noches {p['noches']}")
    n = out.get("negativos_VIIRS375")
    if n:
        print(f"  K VIIRS 375 en negativos limpios desde la adopción: {n['k']} de {n['n']} · Wilson {n['wilson']} "
              f"contra cota {n['cota_ab']}{' · DISPARA' if n['dispara'] else ''}")
    du = out.get("duracion")
    if du:
        print(f"  duración: {du['protegidas_vistas_en_sombra']} de {du['objetivo']} protegidas vistas en la "
              f"sombra desde la adopción; vence {du['vence']}")
    r = out.get("retrospectivo")
    if r:
        print(f"  retrospectivo (no dispara): {r['protegidas_vistas_en_sombra']} protegidas vistas en la sombra; "
              f"{len(r['protegidas_que_la_sombra_publica_y_k_calla'])} que la sombra publica y K calla")
        for p in r["protegidas_que_la_sombra_publica_y_k_calla"]:
            print(f"    {p['volcano']} {p['sensor']} {p['fecha_utc']} MIROVA {p['vrp_mirova_mw']} MW")
    for p in out.get("juzgadas", []):
        print(f"  ya juzgada (no dispara): {p['volcano']} {p['sensor']} {p['fecha_utc']} · "
              f"{p['juicio'].get('decision')} ({p['juicio'].get('fecha_decision')})")


if __name__ == "__main__":
    main()
