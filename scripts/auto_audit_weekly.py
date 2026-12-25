#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auto-audit semanal de paridad vs MIROVA (S120, propuesta §8 AUDIT_S119).

POR QUÉ (fenómeno → mecanismo): la paridad con MIROVA se validaba en auditorías
episódicas (A51, cada ~20 sesiones). Entre auditorías, una regresión silenciosa
(un flip de flag, un cambio NASA, un drift del ground truth) puede correr semanas
sin detección. Este script empaqueta los criterios EXACTOS del Eje 2 de la
auditoría S119 (experiments/_s119_audit/eje2_recall_magnitud.py) en una corrida
semanal con ventana rodante → data/audit_continuous/latest.json. El workflow
audit-weekly.yml lo corre por cron y abre un issue si algo sale de banda.

Criterios (idénticos a S119, regla S91 — no re-derivar):
  - CRÁTER: pc.vrp_mw>0 AND pc.centroid_dist_km<=inner AND vrp<=50000 (A10), o más si trae
    `vrp_exceeds_sanity_cap` (S238: el tablero lo publica).
  - DASHBOARD: CRÁTER AND distance_class in {summit, None}.
  - Recall por bucket de sensor sobre noches ALERTA del loader canónico (A11).
  - Magnitud: mediana per-vol de max(dash)/max(MIROVA VRP) por noche común.

Bandas (referencia S119 − margen 5pp; magnitud: banda de la mediana [0.7, 1.4], S124):
  - recall crater VIIRS375 >= 93.4 (ref 98.4), VIIRS750 >= 79.5 (ref 84.5),
    MODIS >= 95.0 (ref 100), solo si n_noches >= MIN_N_RECALL. S238: cuentan sólo las pasadas de noche.
  - S238: recall de día, por pasada, con su propio límite (RECALL_DIA_MIN) y al menos MIN_N_DIA pasadas.
  - magnitud: mediana de un volcán y sensor fuera de banda con n>=5 → flag, sin
    excepción por volcán (S215, R5FCD-107: ver el comentario junto a RATIO_BAND_MEDIAN).
    [SUPERADO en S215 por R5FCD-107 y en S124 por la banda de la mediana, texto
    conservado: «Bandas (referencia S119 − margen 5pp; magnitud banda paridad
    (0.5 a 2.0)) ... magnitud: vol fuera de banda con n>=5 → flag. Excepción
    documentada: Lastarria sub-banda es cat-b Lazufre conocido (AUDIT_S119 §2.3),
    solo flaggea si ratio > 2.0 (sobre-estimación, que sí sería nuevo).»]
  - integridad: parse errors o duplicados (datetime_utc, sensor) > 0 → flag.
  - S237: pérdidas pasada a pasada contra la tabla de MIROVA sola, de noche: más de 17 en VIIRS 375, 14 en
    VIIRS 750 o 7 en MODIS → flag (PERDIDAS_MAX_TABLA_NOCHE).
"""
import bisect
import csv
import sys
import io
import json
import math
import os
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import clase_mirova as cm  # noqa: E402  S156: D-9 y alerta protegida, una sola implementación
import perdidas_aceptadas as pa  # noqa: E402  S217: registro único de pérdidas aceptadas
from pipeline.mirova_csv_loader import load_mirova_alertas  # noqa: E402
from pipeline.store import _reject_daytime, _solar_elevation  # noqa: E402
from pipeline.diurno import flag_viirs_diurno  # noqa: E402  S151 D-10
import yaml  # noqa: E402

SNAP = os.path.join(ROOT, "data", "mirova_reference", "mirova_v1_snapshot")
CONS = os.path.join(SNAP, "registro_vrp_consolidado.csv")
OCR = os.path.join(SNAP, "registro_vrp_ocr.csv")
# S151 (loop, pendiente i de la tarea 0.1): filas que el consolidado remoto perdio en silencio (#778).
HISTORICO = os.path.join(ROOT, "data", "mirova_reference", "union_historica", "consolidado_filas_perdidas.csv")
OUTDIR = os.path.join(ROOT, "data", "audit_continuous")
VOLCANOES_YAML = os.path.join(ROOT, "volcanoes.yaml")

WINDOW_DAYS = 60
# S142: primer día del régimen vigente para la métrica de falsas publicaciones. POR QUÉ: #535
# (2026-08-28) apagó la máscara de nube de 260 K, que dejaba sin fondo las pasadas de invierno
# (nieve fría leída como nube) y así ocultaba la sobre-publicación; #571 (2026-08-31) quitó el piso
# VRP. V375 pasó de 62,1 % a 87,1 % de publicación en negativos limpios
# (experiments/_s142_linea_base/linea_base_post535.json). Una ventana que cruza el corte mezcla
# regímenes y el número sube solo. Recall y magnitud no se recortan: el recall no se movió.
INICIO_REGIMEN_FALSAS = "2026-09-01"


def alertas_mirova(cons=CONS, ocr=OCR, historico=HISTORICO):
    """ALERTAs de MIROVA del snapshot (CONS u OCR) mas las que el remoto perdio (union historica, #778).

    POR QUE: el consolidado de Mirova-v1 perdio 40 ALERTA_TERMICA en cinco caidas y el snapshot las hereda.
    Sin esta capa una alerta perdida no cuenta como alerta y su noche sale del recall. La fila del snapshot
    gana siempre; la historica solo agrega pasadas (volcan, sensor, minuto) que no estan. `historico=None`
    apaga la capa (control).
    """
    alertas = load_mirova_alertas(cons_path=cons, ocr_path=ocr)
    if historico is None:
        return alertas
    clave = lambda a: (a["volcano"], a["sensor_bucket"], (a["fecha_utc"] or "")[:16])  # noqa: E731
    vistas = {clave(a) for a in alertas}
    for a in load_mirova_alertas(cons_path=historico, ocr_path=None):
        if clave(a) not in vistas:
            vistas.add(clave(a))
            alertas.append(a)
    return alertas


def ventana_falsas(today):
    """Ventana de falsas publicaciones: la rodante de WINDOW_DAYS, sin empezar antes del régimen."""
    inicio = max((today - timedelta(days=WINDOW_DAYS)).isoformat(), INICIO_REGIMEN_FALSAS)
    return (inicio, today.isoformat())


MIN_N_RECALL = 15   # noches ALERTA mínimas para que el recall del bucket sea flaggeable
MIN_N_RATIO = 5     # noches comunes mínimas para que el ratio per-vol sea flaggeable

# --- S124: guarda de COBERTURA ---
# Sin esto la auditoría tiene una asimetría perversa: grita cuando fallamos
# nosotros y se calla cuando falla la REFERENCIA. Dos modos concretos, ambos
# ya ocurridos:
#   (a) el NRT se cae (20-jul→04-ago, token expirado) y MIROVA sigue publicando
#       → las noches en que no miramos entran al DENOMINADOR del recall y el
#       veredicto culpa a la detección. Abrió 3 issues seguidos por un problema
#       que no era de detección (#499/#500/#504).
#   (b) el scraper de mirovaweb se congela → en la ventana rodante `n` cae bajo
#       los mínimos, los flags se SALTAN y el veredicto sale VERDE. La referencia
#       muerta se lee como "todo bien".
# Un veredicto solo es interpretable si la ventana tuvo cobertura de AMBOS lados.
MAX_GT_STALE_DAYS = 7      # días sin ALERTA nueva de MIROVA → referencia sospechosa
MIN_COVERAGE_PCT = 80.0    # % de días de la ventana con datos nuestros

VOLS = ["Lascar", "Lastarria", "Isluga", "Llaima", "Villarrica", "Chaiten",
        "Tupungatito", "Copahue", "PlanchonPeteroa", "PuyehueCordonCaulle",
        "NevadosDeChillan"]
INNER = {"Lascar": 5, "Lastarria": 3, "Tupungatito": 7, "PlanchonPeteroa": 3,
         "NevadosDeChillan": 5, "Chaiten": 5, "Villarrica": 5, "Llaima": 5,
         "Copahue": 4, "Isluga": 5, "PuyehueCordonCaulle": 20}
SENSORS = ["MODIS", "VIIRS750", "VIIRS375"]
CAP = 50000
RECALL_MIN = {"VIIRS375": 93.4, "VIIRS750": 79.5, "MODIS": 95.0}
# --- S124: DOS bandas, no una ---
# `~memory/reference_paridad_mirova_umbrales.md` las distingue por una razón
# física. MIROVA declara ±30 % de error en el método MIR, así que el ratio de una
# noche PUNTUAL fluctúa naturalmente entre 0,54 y 1,85 sin que haya nada roto —
# de ahí la banda ancha. Pero una MEDIANA sobre decenas de noches ya no fluctúa:
# textual, *"más estricto que individual porque mide tendencia central, no
# outliers puntuales. Mediana 2.0 = sesgo sistemático, no ruido"*.
#
# Hasta S124 este script aplicaba la banda ANCHA a la mediana: 4× de ancho donde
# el criterio propio pide 2×. Con eso, cuatro volcanes sub-reportando 35-50 %
# quedaban invisibles (Lascar 0,62 · Isluga 0,61 · Lastarria 0,47 · Llaima 0,36)
# y dos selecciones de cluster que difieren 17 % "pasaban" las dos.
# Ver docs/S124_LA_PARIDAD_ESCONDE_UN_PROBLEMA.md.
RATIO_BAND_INDIVIDUAL = (0.5, 2.0)   # una detección suelta (referencia, no se usa acá)
RATIO_BAND_MEDIAN = (0.7, 1.4)       # la mediana per-volcán: lo que este script juzga
RATIO_BAND = RATIO_BAND_MEDIAN       # compat con lectores externos del módulo
# S215 (auditoría de Codex, ronda 5, R5FCD-107; acta de la ronda 5: «quitar la excepción cuando se toque la auditoría
# semanal»). POR QUÉ ya no hay excepción de sub-banda: con la vía «código MIROVA» la magnitud de Láscar, Isluga y
# Lastarria volvió a la banda (en la corrida semanal del 2026-12-07, Láscar V375 0,997 con n=26, Isluga V375 1,0 con
# n=21, Lastarria V375 0,978 con n=20), así que la excepción ya no callaba un aviso repetido sino que callaría una caída
# nueva de esos tres volcanes. Quitarla no abre aviso con los datos de hoy: 0 flags nuevos en las cuatro corridas
# semanales del 2026-11-16 al 2026-12-07 (D:/vrp-trabajo/temporales/s215/s215-vigentes/pr3/medir_sin_excepcion.py y
# su salida). Prueba: tests/test_audit_ratio_band_s124.py::test_sin_excepcion_de_sub_banda_s215.
# [SUPERADO en S215 por R5FCD-107, texto conservado:] Excepciones documentadas: sub-banda esperada, no flaggear.
# - Lastarria: cat-b Lazufre (AUDIT_S119 §2.3), excepción física.
# - Lascar e Isluga (S141, decisión Nicolás 2026-09-14): déficit de régimen débil de S124
#   (docs/S124_LA_PARIDAD_ESCONDE_UN_PROBLEMA.md), que es el objeto de la Fase 1 del plan de
#   paridad (docs/superpowers/specs/2026-09-13-plan-definitivo-paridad-design.md §4). Salieron
#   en el issue semanal cuatro semanas seguidas (#511, #568, #603, #661) por lo mismo; un aviso
#   que repite lo sabido deja de leerse y tapa la regresión real. QUITARLOS al cerrar la Fase 1.
#   La magnitud sigue medida en latest.json; sólo deja de abrir issue por debajo de la banda.


def evaluar_ratio_mediano(volcan: str, ratio: float, n_noches: int, sensor: str = None):
    """Veredicto del ratio mediano de un volcán (o de un volcán y sensor). None = en banda / no concluyente.

    S156 (F3-07 de AUDIT_S155): el texto ya no ATRIBUYE la causa al déficit de régimen débil de S124.
    #779 lo decía de Tupungatito cuando la caída de esa ventana venía en parte del cambio de detector y
    de publicar menos pasadas por noche. S124 queda nombrado como antecedente, no como diagnóstico.
    """
    if n_noches < MIN_N_RATIO:
        return None
    lo, hi = RATIO_BAND_MEDIAN
    etiqueta = f"{volcan} {sensor}" if sensor else volcan
    if ratio > hi:
        return (f"magnitud {etiqueta} {ratio}x > {hi} (SOBRE-estima, n={n_noches})")
    if ratio < lo:   # S215 (R5FCD-107): sin excepción por volcán, ver arriba
        return (f"magnitud {etiqueta} {ratio}x < {lo} (SUB-estima, n={n_noches}; causa sin medir, "
                f"antecedente: déficit de régimen débil S124, "
                f"docs/S124_LA_PARIDAD_ESCONDE_UN_PROBLEMA.md)")
    return None


# --- S140 (Fase 0, tarea 6): falsas publicaciones, SIN alarma ---
# POR QUÉ: la brecha con MIROVA es sobre-publicación (S139): en pasadas donde MIROVA
# miró el volcán y no vio nada, el dashboard publica igual. Este script sólo medía
# recall y magnitud, así que esa brecha no se veía semana a semana. Ahora se mide con
# el banco de paridad (scripts/banco_paridad.py), por sensor y por régimen.
# DECISIÓN de Nicolás (2026-09-14): medir SIN alarma. V375 está hoy en ~64 % contra
# una banda de terminado de 10 %: con flag, el workflow abriría un issue cada lunes
# hasta cerrar la Fase 1 y taparía las regresiones reales. La banda va al lado.
FALSAS_BANDA_TERMINADO = {"focal": 10.0, "nevado": 15.0}   # spec §2 revisada (§7.5)
# Partición de régimen de S131 (scripts/build_c2ab_windows.py:41-42).
REGIMEN = {**{v: "focal" for v in ("Lascar", "Lastarria", "Isluga",
                                   "PlanchonPeteroa", "PuyehueCordonCaulle")},
           **{v: "nevado" for v in ("Llaima", "Copahue", "Villarrica",
                                    "NevadosDeChillan", "Tupungatito", "Chaiten")}}


def _pct_falsas(recs, campo="lab"):
    neg = [r for r in recs if r[campo] == "neg_limpio"]
    pub = sum(r["pub"] for r in neg)
    return {"n_neg_limpio": len(neg), "n_publica": pub,
            "falsas_pub_pct": round(100.0 * pub / len(neg), 1) if neg else None}


def resumir_falsas(recs, flags):
    """Falsas publicaciones por sensor y por régimen, sobre pasadas etiquetadas por el banco.

    Recibe `flags` para dejar explícito el contrato: esta métrica NO los modifica.
    """
    por_sensor = {s: _pct_falsas([r for r in recs if r["b"] == s]) for s in SENSORS}
    por_regimen = {}
    for reg, banda in FALSAS_BANDA_TERMINADO.items():
        por_regimen[reg] = {}
        for s in SENSORS:
            d = _pct_falsas([r for r in recs if r["b"] == s and REGIMEN.get(r["vol"]) == reg])
            d["banda_terminado_pct"] = banda
            d["sobre_banda_terminado"] = (d["falsas_pub_pct"] > banda
                                          if d["falsas_pub_pct"] is not None else None)
            por_regimen[reg][s] = d
    return {"por_sensor": por_sensor, "por_regimen": por_regimen, "alarma": False,
            "nota": ("medición sin alarma (decisión Nicolás S140); la banda es la de "
                     "terminado de la spec §2, no un umbral de regresión")}


def banco_ventana(win):
    """Etiqueta con el banco de paridad las pasadas nocturnas de la ventana. Devuelve (recs, filas).

    Usa el predicado del dashboard ejecutado con node desde frontend/index.html, igual
    que el banco; la referencia es la unión consolidado + OCR + respaldo (tarea 2).
    S156: `lab` lleva la regla D-9 decidida (SN, issue #811) y `lab_original` la etiqueta del
    scraper, que se informa al lado. La etiqueta de una pasada depende sólo de su noche, así que
    filtrar estos recs a una ventana más corta da lo mismo que etiquetar esa ventana.
    """
    import banco_paridad as bp  # noqa: E402  (importa este módulo: se carga en runtime)
    from referencia_mirova_unificada import cargar_referencia_unificada  # noqa: E402
    coords = _coords_por_volcan()
    inner = bp.inner_desde_html()
    filas = cargar_referencia_unificada(CONS, OCR)
    # S185 (b.1): una escena que la vía no pudo medir no es una pasada «sin anomalía»: no entra a recall ni a negativos.
    recs = bp.cargar_nuestros(coords, inner, win, excluir_escenas_invalidas=True)
    por_vb, noche_sensor, noche_volcan, _ = bp.indexar_referencia(filas, coords, win)
    bp.etiquetar(recs, por_vb, noche_sensor, noche_volcan)
    for r in recs:
        r["lab_original"] = r["lab"]
    por_vb, noche_sensor, noche_volcan, _ = bp.indexar_referencia(filas, coords, win,
                                                                  regla_minimas=REGLA_MINIMAS)
    bp.etiquetar(recs, por_vb, noche_sensor, noche_volcan)
    etiquetas_variantes_d9(recs, filas, coords, win)
    return recs, filas


def etiquetas_variantes_d9(recs, filas, coords, win):
    """S198 (F7-V501): agrega a cada pasada `lab_d9` = {variante: etiqueta del banco} con las cinco lecturas de D-9.

    POR QUÉ. D-9 (docs/MISSION.md, regla 5) decide SN y exige que cada evaluación informe además SE, la original y las
    dos con umbral 0,04. Se etiquetan COPIAS: `lab` (la decidida) y los demás campos que deja `bp.etiquetar` quedan
    como estaban, así que nada de lo que ya calculaba el audit cambia. Las variantes son las de
    `banco_paridad_variantes_d9.VARIANTES_D9` (una sola definición, #1115)."""
    import banco_paridad as bp  # noqa: E402
    from banco_paridad_variantes_d9 import VARIANTES_D9  # noqa: E402
    for nombre, modo, umbral in VARIANTES_D9:
        por_vb, noche_sensor, noche_volcan, _ = bp.indexar_referencia(filas, coords, win, regla_minimas=modo,
                                                                      umbral_minima_mw=umbral)
        copias = [dict(r) for r in recs]
        bp.etiquetar(copias, por_vb, noche_sensor, noche_volcan)
        for r, c in zip(recs, copias):
            r.setdefault("lab_d9", {})[nombre] = c["lab"]
    return recs


def falsas_variantes_d9(recs):
    """S198 (F7-V501): publicación en negativos limpios por variante de D-9 y por sensor, con el estrato «minima» de SE.
    `recs` ya filtrados (detector vigente, ventana de falsas). None si alguna pasada no trae `lab_d9`: sin etiquetas no
    hay cifra que informar."""
    from banco_paridad_variantes_d9 import VARIANTES_D9  # noqa: E402
    if any("lab_d9" not in r for r in recs):
        return None
    out = {}
    for nombre, _, _ in VARIANTES_D9:
        out[nombre] = {}
        for s in SENSORS:
            sel = [{"lab": r["lab_d9"][nombre], "pub": r["pub"]} for r in recs if r["b"] == s]
            out[nombre][s] = dict(_pct_falsas(sel), n_minima=sum(r["lab"] == "minima" for r in sel))
    return out


def recall_variantes_d9(alertas, filas_ref, coords, win, desde_plat, frontera, vigente, via_modis, vistos, ours):
    """S198 (F7-V501): recall por noche de cada variante de D-9, con el mismo camino que `recall_regla_original` (noches
    de MIROVA, recorte por plataforma, detector vigente de cada sensor). Para el recall SN y SE dan lo mismo (la noche
    mínima no es alerta, aplicar_d9); las dos con 0,04 dejan como alerta las de 0,05."""
    from banco_paridad_variantes_d9 import VARIANTES_D9  # noqa: E402
    out = {}
    for nombre, modo, umbral in VARIANTES_D9:
        mir_v, _ = noches_mirova(aplicar_d9(alertas, modo, filas_ref, umbral), coords, win)
        mir_v, _ = partir_por_plataformas(mir_v, desde_plat)
        out[nombre] = recall_por_sensor(
            {k: v for k, v in mir_v.items()
             if detector_de_noche(k[2], frontera, k[1], via_modis) == detector_vigente_de(k[1], vigente, via_modis)},
            vistos, ours, SENSORS, set(VOLS))
    return out


def variantes_d9_audit(alertas, filas_ref, coords, win, desde_plat, frontera, vigente, via_modis, vistos, ours,
                       recs_falsas, recall, recall_original, falsas):
    """S198 (F7-V501): la sección `variantes_d9` de latest.json. Informa; no levanta flag ni cambia el veredicto.

    Controles (P1 del instrumento: si el camino de las variantes estuviera roto, se vería): la decidida tiene que dar el
    recall y las falsas que el audit ya publica, y la original, `recall_regla_original` y `por_sensor_regla_original`."""
    from banco_paridad_variantes_d9 import VARIANTE_DECIDIDA, VARIANTES_D9  # noqa: E402
    rv = recall_variantes_d9(alertas, filas_ref, coords, win, desde_plat, frontera, vigente, via_modis, vistos, ours)
    fv = falsas_variantes_d9(recs_falsas) if recs_falsas is not None else None

    def _tres(d):
        return {s: {k: (d.get(s) or {}).get(k) for k in ("n_neg_limpio", "n_publica", "falsas_pub_pct")}
                for s in SENSORS}

    def _igual_falsas(nombre, publicado):
        if fv is None or not isinstance(publicado, dict):
            return None
        return _tres(fv[nombre]) == _tres(publicado)

    falsas = falsas if isinstance(falsas, dict) else {}
    # S238: el control compara las cifras de siempre; las claves del descuento de aceptadas no son parte de D-9.
    recall = {s: {k: v for k, v in r.items() if k in rv[VARIANTE_DECIDIDA][s]} for s, r in recall.items()}
    return {
        "variante_decidida": VARIANTE_DECIDIDA,
        "nota": ("D-9 (docs/MISSION.md, regla 5): las cinco lecturas, sin flag ni cambio del veredicto; recall por noche "
                 "del detector vigente y publicación en negativos limpios de la ventana de falsas"),
        "variantes": {nombre: {"modo": modo, "umbral_minima_mw": umbral, "recall": rv[nombre],
                               "falsas_por_sensor": fv[nombre] if fv else None}
                      for nombre, modo, umbral in VARIANTES_D9},
        "control": {"decidida_reproduce_recall": rv[VARIANTE_DECIDIDA] == recall,
                    "original_reproduce_recall_regla_original": rv["original"] == recall_original,
                    "decidida_reproduce_falsas": _igual_falsas(VARIANTE_DECIDIDA, falsas.get("por_sensor")),
                    "original_reproduce_falsas_regla_original": _igual_falsas("original",
                                                                              falsas.get("por_sensor_regla_original"))},
    }


def medir_falsas_ventana(win_falsas, banco=None):
    """Recs del banco dentro de la ventana de falsas (recortados del banco de la ventana larga si viene)."""
    recs = banco[0] if banco is not None else banco_ventana(win_falsas)[0]
    return [r for r in recs if win_falsas[0] <= r["noche"] <= win_falsas[1]]


def resumir_falsas_por_detector(recs, frontera, vigente, via_modis=None, via=None):
    """Falsas del detector vigente (con las claves de siempre) y las de cada detector por separado.

    POR QUÉ (F3-02 de AUDIT_S155): en la ventana del 2026-10-19 VIIRS 375 publicaba en negativos
    limpios 86,5 % con C0 y 2,0 % con K, y el audit escribía 33,3 %, un número que no es de ningún
    detector y que la sombra de K iba a comparar contra la cota del A/B (0,0166 a 0,0383).
    S172: en MODIS el vigente es VIA_MODIS desde que hay records de la vía (detector_vigente_de).
    """
    import banco_paridad as bp  # noqa: E402
    for r in recs:
        r["det"] = _detector_banco(r, frontera, via)
    vig = [r for r in recs if r["det"] == detector_vigente_de(r["b"], vigente, via_modis)]
    out = resumir_falsas(vig, None)
    out["detector"] = etiqueta_vigente(vigente, via_modis)
    out["regla_minimas"] = REGLA_MINIMAS
    out["por_sensor_regla_original"] = {s: _pct_falsas([r for r in vig if r["b"] == s], "lab_original")
                                        for s in SENSORS}
    out["por_detector"] = {d: {s: _pct_falsas([r for r in recs if r["det"] == d and r["b"] == s])
                               for s in SENSORS}
                           for d in DETECTORES if any(r["det"] == d for r in recs)}
    # Estrato 3 de F3: la publicación de V375 cae con el cenit (F2-02); sin el estrato una semana con
    # más pasadas de borde se lee como regresión.
    zb = defaultdict(list)
    for r in vig:
        if r["b"] == "VIIRS375":
            zb[bp.zbin(r["z"]) if r.get("z") is not None else "sin_cenit"].append(r)
    out["cenital_VIIRS375"] = {k: _pct_falsas(v) for k, v in sorted(zb.items())}
    return out


# --- S124: no evaluarnos con pasadas DIURNAS de MIROVA ---
# De día el Sol reflejado en nube o nieve entra en la banda MIR de 3,7-4 µm con
# intensidad comparable a la de un foco incandescente: el sensor no distingue
# "caliente" de "brillante". MIROVA publica de vez en cuando alertas diurnas que
# son reflexión (A76); nuestro pipeline las descarta por diseño. Sin este filtro
# esas pasadas entraban al DENOMINADOR del recall y nos penalizaban por no ver
# lo que decidimos no mirar (82 de 1338 alertas = 6,1 % en la ventana S124; en
# Nevados de Chillán la alerta MÁS GRANDE del período era diurna).
#
# Se reusa `_reject_daytime` de store.py A PROPÓSITO en vez de un umbral propio:
# la auditoría debe excluir EXACTAMENTE lo que el pipeline excluye. Si algún día
# se activa MODIS diurno (ENABLE_DAYTIME_MODIS), la auditoría lo sigue sola.
# S151 D-10: lo mismo para VIIRS diurno (ENABLE_DAYTIME_VIIRS, leído vivo por
# pipeline/diurno.py, el mismo valor que ven fetch, run_pipeline y los procesadores).
# S216: encendido en producción; cuenta desde la frontera de los datos (`inicio_dia_viirs`, abajo).
_BUCKET_SENSOR = {"MODIS": "MODIS_TERRA",
                  "VIIRS375": "VIIRS_SNPP",       # sin sufijo = I-band 375 m (A48)
                  "VIIRS750": "VIIRS_SNPP_750"}


def bucket_representative_sensor(bucket: str) -> str:
    """Nombre de sensor representativo del bucket, en la convención del proyecto."""
    return _BUCKET_SENSOR.get(bucket, bucket)


# S193 (issue #813; decisión de Nicolás del 2026-11-21): producción procesa MODIS de día desde que se encendió
# `enable_daytime_modis`, pero la historia anterior NO se reprocesó de día (sólo el NRT rellena sus 7 días hacia
# atrás). Con el flag encendido y sin frontera, cada pasada diurna de MIROVA anterior al encendido contaba como una
# pasada que miramos y no vimos: corrida el 2026-11-21 con el flag encendido sobre los datos de ese día, la ventana de
# 60 días bajaba el recall MODIS de 94,3 a 91,7 %, sumaba 16 pasadas sin record (Chillán) y un aviso de protegida sin
# record de día (2026-10-14 13:05), y el veredicto cambiaba; nada de eso es del detector. La frontera sale de los DATOS
# y no del merge (S155: la marca de régimen va en la fecha de los datos): el primer record MODIS diurno de la serie del
# perfil activo (data/<DATA_SUBDIR>/, los volcanes de VOLS), con la misma regla de día que store. Antes de ella la
# pasada MODIS diurna se descarta como siempre; sin ningún record diurno, todas. El flag de MODIS se lee vivo, como el de
# VIIRS (A89). Prueba: tests/test_auditoria_frontera_dia_modis_s193.py.
_INICIO_DIA_MODIS = {}


def inicio_dia_modis(directorio=None):
    """Instante UTC (con zona) del primer record MODIS diurno de la serie de `directorio`, o None si no tiene.

    Por defecto, la serie del perfil activo (`data/<DATA_SUBDIR>/`). Se calcula una vez por directorio y proceso;
    `fijar_inicio_dia_modis` lo fija a mano (pruebas, o un evaluador que mide otra carpeta)."""
    from pipeline import profile as _perfil
    d = os.path.normpath(directorio or os.path.join(ROOT, "data", _perfil.DATA_SUBDIR))
    if d not in _INICIO_DIA_MODIS:
        _INICIO_DIA_MODIS[d] = _primer_record_diurno(d, "MODIS")   # S216: el mismo recorrido que la frontera de VIIRS
    return _INICIO_DIA_MODIS[d]


def fijar_inicio_dia_modis(valor, directorio=None):
    """Fija la frontera del día de MODIS para `directorio` (None: la serie del perfil activo)."""
    from pipeline import profile as _perfil
    d = os.path.normpath(directorio or os.path.join(ROOT, "data", _perfil.DATA_SUBDIR))
    _INICIO_DIA_MODIS[d] = valor


# S216 (D-10, #813; decisión de Nicolás del 2026-12-09): lo mismo para VIIRS. Producción procesa VIIRS 375 y 750 de día
# desde que se encendió `enable_daytime_viirs`, y la historia anterior NO se reprocesa de día. POR QUÉ: sin frontera, cada
# alerta VIIRS diurna de MIROVA anterior al encendido (Chillán en erupción, octubre de 2026: 27 en VIIRS 375 y 18 en 750
# en las ventanas del A/B #1084) contaría como una pasada que miramos y no vimos, y el recall caería sin que el detector
# cambie. La frontera es el primer record VIIRS diurno (375 o 750: el mismo flag y la misma corrida del NRT los abren a
# la vez) de la serie del perfil activo, con la regla de día de store. Antes de ella la pasada VIIRS diurna se descarta
# como siempre; sin ningún record diurno, todas. Prueba: tests/test_perfil_dia_viirs_s216.py.
_INICIO_DIA_VIIRS = {}

# S216 (R13FAA-102 de la ronda 13 de Codex; decisión 4 del acta aprobada por Nicolás el 2026-12-09). POR QUÉ: la frontera
# es el mínimo GLOBAL de la serie, así que un solo record diurno antiguo de cualquier volcán (un reproceso de una ventana
# vieja con el día ya encendido) la adelantaba para todos, y las alertas diurnas de MIROVA anteriores al encendido
# contaban como pérdidas (falsas alarmas de recall). Se ignoran los records anteriores a la fecha de encendido registrada
# (scripts/corte_dia_barrido.py, DIA_DESDE) menos los días que rellena el NRT (scripts/run_pipeline.py,
# default_date_window). Sólo VIIRS: en MODIS la frontera real (2026-10-31) cae antes de su piso y el piso cambiaría la
# semanal; eso lo decide Nicolás. Prueba: tests/test_frontera_dia_viirs_piso_r13faa102_s216.py.
RELLENO_NRT_DIAS = 7

# S231 (aprobado por Nicolás el 2026-12-21): piso propio de la auditoría para el día de VIIRS, separado de `DIA_DESDE`.
# POR QUÉ: `DIA_DESDE` decide qué pasadas diurnas baja el barrido (2026-12-09) y no se toca; pero la historia diurna de
# VIIRS ya está reprocesada y pareja en los 11 volcanes desde el 2026-09-01 (#1378 del 1-sep al 25-nov y el reproceso
# s217dia del 26-nov en adelante): del 1-sep al 19-dic, 4 a 12 records diurnos por volcán y día y ningún día sin record.
# Con el piso derivado (2026-12-02) las alertas VIIRS diurnas de MIROVA del 1-sep al 2-dic quedaban fuera de la paridad
# aunque tenemos sus pasadas. Fecha fija y no derivada de la cobertura: lo que protege R13FAA-102 es justamente que un
# record suelto no mueva la frontera. Cuando se reprocese el día anterior al 1-sep (sesión diahist-antes-sep), esta fecha
# se corre hacia atrás en el mismo cambio. Prueba: tests/test_piso_dia_viirs_auditoria_s231.py.
PISO_DIA_AUDITORIA = {("mirova_equivalent", "VIIRS"): datetime(2026, 9, 1, tzinfo=timezone.utc)}


def _piso_dia(sensor):
    """Instante UTC desde el que un record diurno de `sensor` puede marcar la frontera, o None sin fecha registrada.
    Si el perfil tiene piso propio de la auditoría (`PISO_DIA_AUDITORIA`), manda ese; si no, el de R13FAA-102."""
    import corte_dia_barrido as _corte
    from pipeline import profile as _perfil
    fijo = PISO_DIA_AUDITORIA.get((_perfil.PROFILE_NAME, sensor))
    if fijo is not None:
        return fijo
    desde = _corte.DIA_DESDE.get((_perfil.PROFILE_NAME, sensor))
    return None if desde is None else datetime(desde.year, desde.month, desde.day, tzinfo=timezone.utc) - timedelta(
        days=RELLENO_NRT_DIAS)


def _primer_record_diurno(d, prefijo, piso=None):
    """Instante UTC (con zona) del primer record diurno de la serie `d` cuyo sensor empieza con `prefijo`, o None.
    Con `piso`, los records anteriores a él no cuentan (R13FAA-102)."""
    coords = _coords_por_volcan()
    primero = None
    for vol in VOLS:
        ruta = os.path.join(d, vol + ".json")
        if vol not in coords or not os.path.exists(ruta):
            continue
        with open(ruta, encoding="utf-8") as fh:
            recs = json.load(fh).get("records") or []
        lat, lon = coords[vol]
        for r in recs:
            if not str(r.get("sensor") or "").startswith(prefijo):
                continue
            try:
                dt = datetime.strptime(r.get("datetime_utc") or "", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if piso is not None and dt < piso:
                continue
            if (primero is None or dt < primero) and _solar_elevation(lat, lon, dt) > 0:
                primero = dt
    return primero


def inicio_dia_viirs(directorio=None):
    """Instante UTC (con zona) del primer record VIIRS diurno de la serie de `directorio`, o None si no tiene (S216)."""
    from pipeline import profile as _perfil
    d = os.path.normpath(directorio or os.path.join(ROOT, "data", _perfil.DATA_SUBDIR))
    if d not in _INICIO_DIA_VIIRS:
        _INICIO_DIA_VIIRS[d] = _primer_record_diurno(d, "VIIRS", piso=_piso_dia("VIIRS"))
    return _INICIO_DIA_VIIRS[d]


def fijar_inicio_dia_viirs(valor, directorio=None):
    """Fija la frontera del día de VIIRS para `directorio` (None: la serie del perfil activo)."""
    from pipeline import profile as _perfil
    d = os.path.normpath(directorio or os.path.join(ROOT, "data", _perfil.DATA_SUBDIR))
    _INICIO_DIA_VIIRS[d] = valor


def es_pasada_diurna_descartada(bucket, lat, lon, dt_utc) -> bool:
    """¿El pipeline habría descartado esta pasada por diurna? S193: con la regla que regía en el instante de la pasada
    (el día de MODIS cuenta desde `inicio_dia_modis`). S216: el de VIIRS, desde `inicio_dia_viirs`."""
    from pipeline import profile as _perfil
    elev = _solar_elevation(lat, lon, dt_utc)
    sensor = bucket_representative_sensor(bucket)
    instante = dt_utc if dt_utc.tzinfo else dt_utc.replace(tzinfo=timezone.utc)
    dia_modis = bool(_perfil.ENABLE_DAYTIME_MODIS)
    if dia_modis and elev > 0 and str(sensor).startswith("MODIS"):
        inicio = inicio_dia_modis()
        dia_modis = inicio is not None and instante >= inicio
    dia_viirs = flag_viirs_diurno()
    if dia_viirs and elev > 0 and str(sensor).startswith("VIIRS"):
        inicio = inicio_dia_viirs()
        dia_viirs = inicio is not None and instante >= inicio
    return _reject_daytime(sensor, elev, dia_modis, enable_daytime_viirs=dia_viirs)


# S216 (verificador de #1254, D2; zombi A87). POR QUÉ: con la frontera de arriba, si el día de VIIRS está encendido pero
# el NRT no guarda ningún record VIIRS diurno (un filtro que se cierra, una compuerta que vuelve a rechazar), la frontera
# queda en None y todo el VIIRS diurno de MIROVA se descarta sin evaluar: el audit saldría en verde mirando sólo la noche
# y nadie se enteraría. Con el flag encendido, cada sensor VIIRS (375 y 750, aparte: comparten flag y frontera, y uno
# mudo se taparía con el otro) tiene que tener al menos un record diurno en la ventana. Los primeros días desde la fecha
# de encendido (scripts/corte_dia_barrido.py, DIA_DESDE) son de gracia: el NRT todavía no corrió. Sin fecha registrada
# no hay gracia. Va como aviso de cobertura (degrada el veredicto, como la cola sin datos): no miramos lo que decimos
# mirar. Prueba: tests/test_perfil_dia_viirs_s216.py.
GRACIA_DIA_VIIRS_DIAS = 2


def avisos_dia_viirs_sin_records(records_por_volcan, win, hoy, coords=None, flag=None, desde=None):
    """Avisos (lista de textos) por cada sensor VIIRS sin ningún record diurno en la ventana `win` con el día encendido.

    `flag` y `desde` por defecto salen del perfil activo y de scripts/corte_dia_barrido.py; `hoy` es una fecha."""
    from pipeline import profile as _perfil
    flag = flag_viirs_diurno() if flag is None else bool(flag)
    if not flag:
        return []
    if desde is None:
        import corte_dia_barrido as _corte
        desde = _corte.DIA_DESDE.get((_perfil.PROFILE_NAME, "VIIRS"))
    if desde is not None and hoy < desde + timedelta(days=GRACIA_DIA_VIIRS_DIAS):
        return []
    coords = coords if coords is not None else _coords_por_volcan()
    n = {"VIIRS375": 0, "VIIRS750": 0}
    for vol, recs in (records_por_volcan or {}).items():
        if vol not in coords:
            continue
        lat, lon = coords[vol]
        for r in recs or []:
            sensor = str(r.get("sensor") or "")
            fecha = str(r.get("datetime_utc") or "")
            if not sensor.startswith("VIIRS") or not (win[0] <= fecha[:10] <= win[1]):
                continue
            try:
                dt = datetime.strptime(fecha, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if _solar_elevation(lat, lon, dt) > 0:
                n["VIIRS750" if sensor.endswith("_750") else "VIIRS375"] += 1
    return [f"día de VIIRS encendido (desde {desde}) y {b} sin ningún record diurno en la ventana {win[0]} a {win[1]}: "
            "el VIIRS diurno de MIROVA se descarta sin evaluar; revisar que el NRT procese y guarde las pasadas diurnas"
            for b, k in sorted(n.items()) if k == 0]


def avisos_dia_modis_sin_records(records_por_volcan, win, hoy, coords, flag=None, desde=None):
    """Lo mismo para MODIS (S238): con el día encendido y ningún record MODIS diurno en la ventana, el límite del día no mira
    nada. Es una ceguera y degrada; no es «sin juzgar» por pocas alertas. Misma fecha de encendido y gracia que en VIIRS."""
    from pipeline import profile as _perfil
    if not (bool(_perfil.ENABLE_DAYTIME_MODIS) if flag is None else flag):
        return []
    if desde is None:
        import corte_dia_barrido as _corte
        desde = _corte.DIA_DESDE.get((_perfil.PROFILE_NAME, "MODIS"))
    if desde is not None and hoy < desde + timedelta(days=GRACIA_DIA_VIIRS_DIAS):
        return []
    hay = any(str(r.get("sensor") or "").startswith("MODIS") and win[0] <= str(r.get("datetime_utc") or "")[:10] <= win[1]
              and _luz(coords.get(v), r.get("datetime_utc")) == "dia" for v, rs in (records_por_volcan or {}).items() for r in rs or [])
    return [] if hay else [f"día de MODIS encendido y ningún record diurno en la ventana {win[0]} a {win[1]}: el recall de día "
                           "no mira nada; revisar que el NRT procese y guarde las pasadas diurnas"]


def _coords_por_volcan():
    with open(VOLCANOES_YAML, encoding="utf-8") as fh:
        return {v["name"]: (v["lat"], v["lon"])
                for v in yaml.safe_load(fh)["volcanoes"] if "lat" in v}


def our_bucket(sensor):
    if sensor.startswith("MODIS"):
        return "MODIS"
    if sensor.endswith("_750"):
        return "VIIRS750"
    if sensor.startswith("VIIRS"):
        return "VIIRS375"
    return None


def _csv_ultima_fecha(path):
    """Fecha más reciente registrada en el CSV MIROVA (cualquier Tipo_Registro).

    Devuelve 'YYYY-MM-DD' o None si no se puede leer. Incluye RUTINA a
    propósito: es lo que distingue "el scraper murió" de "no hubo actividad".
    """
    try:
        import csv as _csv
        with open(path, encoding="utf-8", errors="replace") as fh:
            fechas = [r.get("Fecha_Satelite_UTC") or "" for r in _csv.DictReader(fh)]
        fechas = [f[:10] for f in fechas if f[:4].isdigit()]
        return max(fechas) if fechas else None
    except (OSError, KeyError):
        return None


def _csv_ultimas_por_par(path):
    """S211 (R10FX-108): fecha más reciente del CSV MIROVA por (volcán, sensor), cualquier Tipo_Registro.

    Nombres y sensores normalizados con el mismo lector de la referencia unificada. Devuelve `(por_par, cruda)`:
    `por_par` = {(vol, bucket): 'YYYY-MM-DD'} de las filas reconocidas y `cruda` = la fecha más nueva de TODAS las
    filas del mismo archivo, reconocidas o no; o None si no se puede leer. La cruda se lee aquí y no con
    `_csv_ultima_fecha` para que el rezago de cada par se mida contra el mismo archivo aunque una prueba fije la fecha
    global (verificador S211, D1: si MIROVA renombra los volcanes, las filas siguen llegando pero ninguna se reconoce,
    y medir contra la reconocida más nueva escondía el atraso).
    """
    try:
        import csv as _csv
        from pathlib import Path as _Path
        from referencia_mirova_unificada import leer_pasadas  # noqa: E402
        with open(path, encoding="utf-8", errors="replace") as fh:
            crudas = [(r.get("Fecha_Satelite_UTC") or "")[:10] for r in _csv.DictReader(fh)]
        crudas = [d for d in crudas if d[:4].isdigit()]
        ultima = {}
        for f in leer_pasadas(_Path(path), "CONS", "principal"):
            k = (f["volcano"], f["sensor_bucket"])
            ultima[k] = max(ultima.get(k, ""), f["fecha_utc"][:10])
        return ultima, (max(crudas) if crudas else None)
    except (OSError, KeyError, ValueError):
        return None


def avisos_referencia_por_par(por_par, gt_stale_dias, mas_nueva=None, vols=None, sensores=None):
    """S211 (R10FX-108, acta r10 decisión 2). POR QUÉ: la frescura global del CSV no ve a un volcán que el scraper
    dejó de leer mientras los otros siguen llegando (Codex quitó todas las filas de Láscar y el semanal salió sin
    aviso). Se aplica la misma regla (`MAX_GT_STALE_DAYS`) a cada par.

    Edad del par = `gt_stale_dias` (hoy menos la fila más nueva del CSV) + rezago del par tras `mas_nueva` (la fila
    más nueva del MISMO archivo, reconocida o no; sin ella, la reconocida más nueva). En producción es exactamente hoy
    menos la última fila del par; medirla así deja que las pruebas que fijan la fecha global (`_csv_ultima_fecha`) no
    dependan del CSV real del checkout. Si todos los volcanes de un sensor están atrasados, un solo aviso de sensor
    (verificador S211, D5). Medido en la referencia viva (2026-12-03): desde enero de 2026 ningún par pasó más de 2
    días sin fila. Guard: tests/test_r10fx108_referencia_por_volcan_s211.py
    """
    if por_par is None:
        return ["no se pudo leer el CSV MIROVA por volcán y sensor: un volcán sin referencia no se vería"]
    vols = VOLS if vols is None else vols
    sensores = SENSORS if sensores is None else sensores
    fechas = [d for d in por_par.values() if d] + ([mas_nueva] if mas_nueva else [])
    if not fechas:
        return []  # CSV vacío: lo dice el aviso global (fecha ilegible)
    ref = datetime.fromisoformat(mas_nueva or max(fechas)).date()
    av = []
    for s in sensores:
        del_sensor = []
        for v in vols:
            u = por_par.get((v, s))
            if not u:
                del_sensor.append(f"ground truth sin filas de {v} en {s}: ese volcán y sensor no tienen referencia "
                                  "(¿el scraper de Mirova-v1 dejó de leerlo?)")
                continue
            edad = (gt_stale_dias or 0) + (ref - datetime.fromisoformat(u).date()).days
            if edad > MAX_GT_STALE_DAYS:
                del_sensor.append(f"ground truth stale en {v} {s}: sin filas hace {edad} días (> {MAX_GT_STALE_DAYS}, "
                                  f"última {u}) aunque el resto del CSV sigue llegando: es el scraper, no el volcán")
        if vols and len(del_sensor) == len(vols):
            av.append(f"ground truth stale en {s}: ningún volcán con filas recientes (> {MAX_GT_STALE_DAYS} días) "
                      "aunque el CSV sigue llegando: el scraper o la tabla de MIROVA dejaron de dar ese sensor")
        else:
            av.extend(del_sensor)
    return av


# --- S150 (auditoria S150, D-02): apagon no es falla de deteccion ---
# El 2026-10-05 este audit abrio #757 ("recall VIIRS 375 bajo la banda") cuando 11 de sus 14 fallos eran
# noches del apagon del NRT (token vencido) sin NINGUN record nuestro. Dos defectos: el denominador del
# recall contaba esas noches, y la guarda de cobertura contaba dias con DETECCION en el crater (no dias con
# DATOS) y no miraba la cola de la ventana, que es justo donde vive un apagon en curso: diez dias sin
# datos al final dejan 83,6 %, sobre el umbral de 80 %. Test: tests/test_auto_audit_cobertura_s150.py.
MAX_COLA_SIN_DATOS_DIAS = 1   # hoy puede no tener records todavia (el NRT procesa con retraso)


def cobertura_de_ventana(dias_con_datos, win, hoy):
    """Dias con CUALQUIER record nuestro (no solo con deteccion) y la cola sin datos al final."""
    d0 = datetime.fromisoformat(win[0]).date()
    dias_ventana = (hoy - d0).days + 1
    dentro = {d for d in dias_con_datos if win[0] <= d <= win[1]}
    pct = round(100.0 * len(dentro) / dias_ventana, 1)
    ultimo = max(dentro) if dentro else None
    cola = (hoy - datetime.fromisoformat(ultimo).date()).days if ultimo else dias_ventana
    avisos = []
    if pct < MIN_COVERAGE_PCT:
        avisos.append(f"cobertura propia {pct}% < {MIN_COVERAGE_PCT}% ({len(dentro)}/{dias_ventana} días con datos)")
    if cola > MAX_COLA_SIN_DATOS_DIAS:
        avisos.append(f"{cola} días sin datos nuestros al final de la ventana (último dato {ultimo}): "
                      "probable apagón del NRT en curso, revisar nrt-healthcheck y el token")
    return {"cobertura_propia_pct": pct, "dias_con_datos": len(dentro), "dias_ventana": dias_ventana,
            "ultimo_dia_con_datos": ultimo, "cola_sin_datos_dias": cola, "avisos": avisos}


def recall_por_pasada(mir, pasadas_mir, pasadas_nuestras, vistos, sensores, vols):
    """S175 (hallazgos 304, 308 y V2-02 de docs/AUDIT_S175.md, decisión de Nicolás del 2026-11-07): el recall
    por PASADA, al lado del de noche, por sensor y por volcán con su n.

    POR QUÉ: el recall por noche pregunta si esa noche vimos algo dentro del círculo, no si vimos lo que MIROVA
    vio. En PCC VIIRS 750 el 2026-10-10 la noche salía vista por una pasada de las 04:54 a 18,5 km del centro de
    MIROVA, mientras su alerta de las 05:54 está en PERDIDAS_ACEPTADAS. Con misma pasada el recall bajaba de
    97,0 a 95,0 % en VIIRS 375 y de 79,2 a 77,4 % en VIIRS 750 (experiments/_s175_audit/f5/, clave I1).
    Una pasada de MIROVA cuenta si su noche está en `mir` (las noches que este detector juzga) y tenemos un
    record del mismo sensor a ±TOL_PASADA_S; la acierta si alguno de esos records publica (criterio dash). Las
    pasadas sin record se informan aparte, como en el recall por noche. `noches_misma_pasada` usa el mismo
    denominador que el recall por noche (noches con algún record nuestro) y cuenta las que aciertan en alguna
    pasada de MIROVA: es lo que `n_misma_pasada` de estratificar_magnitud NO mide (hallazgo 312).
    `pasadas_mir`: {(volcán, sensor): ['YYYY-MM-DD HH:MM:SS', ...]} (pasadas_mirova); `pasadas_nuestras`:
    {(volcán, sensor): [('YYYY-MM-DD HH:MM', dash), ...]} (nuestros_por_noche).
    S238 (B-03 de la ronda 17 de Codex, aprobado por Nicolás el 2026-12-25): cada record se usa una vez. POR QUÉ: un record es
    una foto; no puede dar por vistas dos pasadas de MIROVA. Entre dos records de la pasada manda el que publica."""
    nuestras = {k: sorted((datetime.fromisoformat(t[:16]), d) for t, d in v) for k, v in pasadas_nuestras.items()}
    cont = defaultdict(lambda: defaultdict(int))
    for (vol, b), instantes in pasadas_mir.items():
        if b not in sensores or vol not in vols:
            continue
        lista = nuestras.get((vol, b), [])
        par = dict(parear_uno_a_uno([_seg(datetime.fromisoformat(t[:19])) for t in instantes], [_seg(t) for t, _ in lista],
                                    TOL_PASADA_S, preferir=[d for _, d in lista]))
        acierto_noche = {}
        for i, t_txt in enumerate(instantes):
            fecha = t_txt[:10]
            if (vol, b, fecha) not in mir:
                continue
            cand = i in par
            acierto = cand and bool(lista[par[i]][1])
            for k in (b, f"{vol}|{b}"):
                if cand:
                    cont[k]["n_pasadas"] += 1
                    cont[k]["aciertos"] += acierto
                else:
                    cont[k]["pasadas_sin_record"] += 1
            acierto_noche[fecha] = acierto_noche.get(fecha, False) or acierto
        for fecha, acierto in acierto_noche.items():
            if (vol, b, fecha) in vistos:
                for k in (b, f"{vol}|{b}"):
                    cont[k]["n_noches"] += 1
                    cont[k]["noches_misma_pasada"] += acierto

    def _bloque(c):
        n, nn = c["n_pasadas"], c["n_noches"]
        return {"n_pasadas": n, "pasadas_sin_record": c["pasadas_sin_record"],
                "recall_pasada_pct": round(c["aciertos"] / n * 100, 1) if n else None,
                "n_noches": nn, "noches_misma_pasada": c["noches_misma_pasada"],
                "recall_noche_misma_pasada_pct": round(c["noches_misma_pasada"] / nn * 100, 1) if nn else None}
    return {"por_sensor": {s: _bloque(cont[s]) for s in sensores},
            "por_volcan_sensor": {k: _bloque(c) for k, c in sorted(cont.items()) if "|" in k}}


def pasadas_mirova(alertas, coords, win):
    """Pasadas de alerta nocturnas de MIROVA por (volcán, sensor): la hora de la primera fila de cada grupo a
    ±TOL_PASADA_S (la tabla y el OCR de una misma pasada caen a segundos), con el mismo filtro diurno que
    noches_mirova_con_instante."""
    por_vb = defaultdict(list)
    for a in alertas:
        dt = a["fecha_utc"] or ""
        if not (dt and win[0] <= dt[:10] <= win[1]) or a["sensor_bucket"] not in SENSORS:
            continue
        latlon = coords.get(a["volcano"])
        try:
            t = datetime.fromisoformat(dt[:19])
        except ValueError:
            continue
        if latlon and es_pasada_diurna_descartada(a["sensor_bucket"], latlon[0], latlon[1],
                                                  t.replace(tzinfo=timezone.utc)):
            continue
        por_vb[(a["volcano"], a["sensor_bucket"])].append(t)
    out = {}
    for k, ts in por_vb.items():
        ts.sort()
        grupos = []
        for t in ts:
            if not grupos or (t - grupos[-1]).total_seconds() > TOL_PASADA_S:
                grupos.append(t)
        out[k] = [t.strftime("%Y-%m-%d %H:%M:%S") for t in grupos]
    return out


# --- S235 (B-01, B-03 y B-05 del acta de la ronda 17 de Codex): paridad por pasada pareada, SIN decidir nada ---
# POR QUÉ: MIROVA y nosotros miramos la misma escena cada vez que pasa un satélite. La vara vigente es esa pasada, del
# mismo sensor, de día y de noche. Lo que decide la banda cuenta por fecha UTC: con cuatro a seis pasadas por fecha, un
# acierto a otra hora tapa la pérdida de una pasada (B-01) y la razón de máximos cancela dos errores opuestos (B-05). El
# recall por pasada de S175 no gasta los records (uno puede cubrir dos pasadas de MIROVA, B-03) y junta día y noche, que
# son problemas físicos distintos: de día el Sol reflejado obliga a un umbral mucho más alto. Aquí cada pasada de MIROVA
# se compara con un solo record nuestro y cada record se usa una vez. Se calcula después del veredicto: qué decide la
# banda y cuándo se avisa no cambian hasta que el dueño lo apruebe, con umbrales medidos para esta vara (A115).
# S237: aprobado por Nicolás el 2026-12-24 sólo para la tabla sola y de noche (aviso_tabla_noche); esta cuenta, con OCR y día,
# sigue informando.
LUCES = ("noche", "dia")


def _seg(t):
    return (t - datetime(2000, 1, 1)).total_seconds()


def parear_uno_a_uno(a, b, tol_s, preferir=None):
    """Pares (i, j) de dos listas de instantes en segundos a `tol_s` o menos, cada elemento en un solo par: el mayor
    número de pares y, entre esos, el de menor diferencia total. Tomar primero el más cercano puede perder un par.
    `preferir` (S238, una marca por elemento de `b`): antes de la diferencia de tiempo gana el pareo con más marcados."""
    puntos = sorted([(t, 0, i) for i, t in enumerate(a)] + [(t, 1, j) for j, t in enumerate(b)])
    grupos, pares = [], []
    for k, p in enumerate(puntos):
        if not k or p[0] - puntos[k - 1][0] > tol_s:
            grupos.append(([], []))
        grupos[-1][p[1]].append((p[0], p[2]))
    for ga, gb in grupos:   # grupos chicos: las pasadas de un sensor están a decenas de minutos
        mejor = [[(0, 0, 0.0, ())] * (len(gb) + 1) for _ in range(len(ga) + 1)]
        for i in range(1, len(ga) + 1):
            for j in range(1, len(gb) + 1):
                opciones = [mejor[i - 1][j], mejor[i][j - 1]]
                d = abs(ga[i - 1][0] - gb[j - 1][0])
                if d <= tol_s:
                    n, marcados, costo, previos = mejor[i - 1][j - 1]
                    marcados += bool(preferir and preferir[gb[j - 1][1]])
                    opciones.append((n + 1, marcados, costo - d, previos + ((ga[i - 1][1], gb[j - 1][1]),)))
                mejor[i][j] = max(opciones, key=lambda o: o[:3])
        pares.extend(mejor[-1][-1][3])
    return pares


def pasadas_mirova_con_vrp(alertas, coords, win):
    """Las pasadas de pasadas_mirova con su VRP: {(volcán, sensor): [(datetime, vrp, techo), ...]}. El VRP es el mayor de
    las filas de la pasada y `techo` la cota de clase_mirova.techo_vrp (mayor que el VRP si éste es sólo un piso)."""
    por_vb = defaultdict(list)
    for a in alertas:
        if a["sensor_bucket"] in SENSORS and a["fecha_utc"]:
            por_vb[(a["volcano"], a["sensor_bucket"])].append(a)
    out = {}
    for k, instantes in pasadas_mirova(alertas, coords, win).items():
        out[k] = []
        for t_txt in instantes:
            t = datetime.fromisoformat(t_txt)
            filas = [a for a in por_vb[k]
                     if 0 <= (datetime.fromisoformat(a["fecha_utc"][:19]) - t).total_seconds() <= TOL_PASADA_S]
            out[k].append((t, max(a["vrp_mw"] or 0.0 for a in filas), max(cm.techo_vrp(a) or 0.0 for a in filas)))
    return out


def paridad_por_pasada(pasadas_mir, pasadas_pub, coords, incluir=None, preferir_publicada=False):
    """Recall y razón de potencia por pasada pareada, por sensor y por volcán, con día y noche aparte.

    `pasadas_mir`: pasadas_mirova_con_vrp; `pasadas_pub`: {(volcán, sensor): [('YYYY-MM-DD HH:MM', publica, MW), ...]}
    (nuestros_por_noche). `incluir(volcán, sensor, fecha)` recorta las pasadas de MIROVA que se cuentan, después de parear.
    Sin record nuestro a ±TOL_PASADA_S la pasada va aparte: es «no miramos», no «no vimos» (S150). La razón usa sólo
    pasadas que publicamos, con VRP de MIROVA conocido (el piso del OCR se cuenta aparte, decisión 9 de S175).
    `preferir_publicada` (S238): entre dos records de la pasada, el que publica. Sólo en la cuenta que informa: el aviso de
    aviso_tabla_noche decide con el pareo que se aprobó."""
    def nuevo():
        return {"n_pasadas": 0, "pasadas_sin_record": 0, "publicadas": 0, "razones_vrp_piso": 0, "razones": []}
    cont = defaultdict(nuevo)
    perdidas = []
    for (vol, b), pas in sorted(pasadas_mir.items()):
        if b not in SENSORS or vol not in VOLS or vol not in coords:
            continue
        nuestras = pasadas_pub.get((vol, b), [])
        par = dict(parear_uno_a_uno([_seg(p[0]) for p in pas], [_seg(datetime.fromisoformat(x[0][:16])) for x in nuestras],
                                    TOL_PASADA_S, preferir=[x[1] for x in nuestras] if preferir_publicada else None))
        for i, (t, vrp, techo) in enumerate(pas):
            if incluir and not incluir(vol, b, t.strftime("%Y-%m-%d")):
                continue
            luz = "dia" if _solar_elevation(*coords[vol], t.replace(tzinfo=timezone.utc)) > 0 else "noche"
            celdas = [cont[(b, luz)], cont[(f"{vol}|{b}", luz)]]
            if i not in par:
                for c in celdas:
                    c["pasadas_sin_record"] += 1
                continue
            _, publica, mw = nuestras[par[i]]
            piso = techo > vrp + 1e-9   # OCR truncado: el VRP real está entre `vrp` y `techo`
            for c in celdas:
                c["n_pasadas"] += 1
                c["publicadas"] += bool(publica)
                if publica and piso:
                    c["razones_vrp_piso"] += 1
                elif publica and vrp > 0 and mw:
                    c["razones"].append(mw / vrp)
            if not publica:
                perdidas.append({"volcano": vol, "sensor": b, "luz": luz, "fecha_utc": t.strftime("%Y-%m-%d %H:%M"),
                                 "vrp_mirova_mw": round(vrp, 3), "vrp_es_piso": piso})

    def bloque(c):
        n, rs = c["n_pasadas"], c["razones"]
        dentro = sum(RATIO_BAND_MEDIAN[0] <= r <= RATIO_BAND_MEDIAN[1] for r in rs)
        return {"n_pasadas": n, "pasadas_sin_record": c["pasadas_sin_record"], "publicadas": c["publicadas"],
                "perdidas": n - c["publicadas"], "recall_pct": round(c["publicadas"] / n * 100, 1) if n else None,
                "n_razones": len(rs), "razones_vrp_piso": c["razones_vrp_piso"],
                "razon_mediana": _mediana(rs) if rs else None,
                "razon_min": round(min(rs), 3) if rs else None, "razon_max": round(max(rs), 3) if rs else None,
                # Reparto de pasadas sueltas entre 0,7 y 1,4: describe la dispersión. NO es la banda de la mediana (S124): que
                # una pasada caiga fuera es normal.
                "entre_07_y_14_pct": round(dentro / len(rs) * 100, 1) if rs else None,
                "fuera_banda_individual": (sum(not RATIO_BAND_INDIVIDUAL[0] <= r <= RATIO_BAND_INDIVIDUAL[1] for r in rs)
                                           if rs else None)}
    volsens = sorted({k for k, _ in cont if "|" in k})
    return {"por_sensor": {s: {z: bloque(cont[(s, z)]) for z in LUCES} for s in SENSORS},
            "por_volcan_sensor": {k: {z: bloque(cont[(k, z)]) for z in LUCES if (k, z) in cont} for k in volsens},
            "perdidas": sorted(perdidas, key=lambda p: (-p["vrp_mirova_mw"], p["fecha_utc"]))}


def lineas_paridad_por_pasada(p):
    """Líneas de la salida del workflow. Una celda sin pasadas dice «sin dato»."""
    out = []
    for s in SENSORS:
        for z in LUCES:
            c = p["por_sensor"][s][z]
            if not c["n_pasadas"]:
                out.append(f"  {s} {z}: sin dato (0 pasadas con record, {c['pasadas_sin_record']} sin record)")
                continue
            razon = ("sin dato" if c["razon_mediana"] is None else
                     f"mediana {c['razon_mediana']}x, {c['entre_07_y_14_pct']}% de las pasadas entre "
                     f"{RATIO_BAND_MEDIAN[0]} y {RATIO_BAND_MEDIAN[1]}, {c['fuera_banda_individual']} fuera de {RATIO_BAND_INDIVIDUAL[0]} a "
                     f"{RATIO_BAND_INDIVIDUAL[1]} (n={c['n_razones']})")
            out.append(f"  {s} {z}: publicamos {c['publicadas']} de {c['n_pasadas']} ({c['recall_pct']}%), "
                       f"{c['pasadas_sin_record']} sin record; razón nuestro/MIROVA {razon}")
    return out


def _pasada_aceptada(vol, b, t, vrp):
    """¿La pasada de MIROVA (`t` a ±TOL_PASADA_S) es una pérdida aceptada que sigue vigente con su VRP de hoy?"""
    return any(k[:2] == (vol, b) and abs((datetime.fromisoformat(k[2]) - t.replace(second=0)).total_seconds()) <= TOL_PASADA_S
               and perdida_aceptada_vigente(k, vrp) for k in PERDIDAS_ACEPTADAS)


def noches_aceptadas(alertas, coords, win):
    """{(volcán, sensor, fecha)} de la ventana en que TODAS las pasadas de alerta de MIROVA son pérdidas aceptadas.

    La tabla y el OCR de una misma pasada son una sola alerta (pasadas_mirova_con_vrp, ±TOL_PASADA_S). Si MIROVA la relee
    con más potencia que la aceptada, deja de valer (perdida_aceptada_vigente)."""
    por_noche = defaultdict(list)
    for (vol, b), pasadas in pasadas_mirova_con_vrp(alertas, coords, win).items():
        for t, vrp, _ in pasadas:
            por_noche[(vol, b, t.strftime("%Y-%m-%d"))].append(_pasada_aceptada(vol, b, t, vrp))
    return {k for k, v in por_noche.items() if all(v)}


def recall_por_sensor(mir, vistos, ours, sensores, vols, aceptadas=frozenset()):
    """Recall sobre noches con alerta de MIROVA EN QUE TENEMOS ALGUN RECORD. Las noches sin ningun record
    nuestro del mismo sensor (apagon, gránulo no bajado) se informan aparte: no miramos != no vimos.

    S238 (aprobado por Nicolás el 2026-12-25): `aceptadas` = noches_aceptadas. POR QUÉ: con 15 noches, una sola perdida saca de
    banda a MODIS, y si ya se juzgó y aceptó el aviso vuelve cada semana sin decir nada nuevo. Se descuentan sólo las que
    CUENTAN COMO PERDIDAS: quitar una noche acertada en otra pasada bajaría el recall solo (medido en S237: VIIRS 750 del
    2026-11-02, un aviso falso). Las cifras de siempre no cambian; el descuento va en claves aparte, que existen sólo si
    hay algo que descontar. Prueba: tests/test_auto_audit_banda_sin_aceptadas_s238.py"""
    out = {}
    for s in sensores:
        n = c = d = sin_datos = descontadas = 0
        for (vol, b, fecha) in mir:
            if b != s or vol not in vols:
                continue
            if (vol, b, fecha) not in vistos:
                sin_datos += 1
                continue
            n += 1
            o = ours.get((vol, b, fecha))
            c += bool(o and o["crater"]); d += bool(o and o["dash"])
            descontadas += (vol, b, fecha) in aceptadas and not (o and o["crater"])
        out[s] = {"n_noches": n, "noches_sin_datos": sin_datos,
                  "recall_crater_pct": round(c / n * 100, 1) if n else None,
                  "recall_dash_pct": round(d / n * 100, 1) if n else None}
        if descontadas:
            out[s]["noches_descontadas"] = descontadas
            out[s]["recall_crater_sin_aceptadas_pct"] = round(c / (n - descontadas) * 100, 1) if n > descontadas else None
    return out


def texto_descontadas(k):
    return f"{k} noche{'s' if k > 1 else ''} descontada{'s' if k > 1 else ''} por pérdida ya aceptada"


# --- S156 (arreglos 2 y 3 de docs/AUDIT_S155.md §5): un detector a la vez ---
# POR QUÉ: desde la fecha de OBSERVACIÓN 2026-09-18 los records de data/mirova_equivalent/ son del
# detector K (sin el Test 1 integrado, conectiva max, banda 22 primaria en MODIS) y antes, de C0. La
# ventana rodante de 60 días juntaba las dos mitades y las promediaba como una sola serie: el recall
# de K en VIIRS 375 (91,5 %, bajo la banda) quedaba tapado por el de C0 (99,1 %) y las magnitudes de
# Chillán y Tupungatito salían fuera de banda por la mezcla (F3-01, F3-02, F3-06). Ahora cada noche
# se evalúa sólo con records de su detector, cada detector se informa entero, y SÓLO el vigente decide
# los flags. Se dice «detector» y no «régimen» porque REGIMEN ya nombra focal y nevado en este script.
#
# La frontera se lee de frontend/cambio_detector.js (DATOS_K_DESDE_UTC), la misma que dibuja el tablero
# y que tests/test_cambio_detector_frontera_s155.py vigila contra los JSON: cuando el histórico con K
# la mueva, esa prueba se pone roja y al moverla este audit la sigue sin tocarlo.
CAMBIO_DETECTOR_JS = os.path.join(ROOT, "frontend", "cambio_detector.js")
# S172 (encendido de la vía «código MIROVA» en MODIS, diseño docs/superpowers/specs/2026-11-01-encendido-modd-design.md,
# decisión 4): VIA_MODIS es el detector de los records MODIS con `via_codigo_mirova: true`. POR QUÉ: también traen
# `codigo_sha` y sin esto se contarían como K, y la ventana de 60 días mezclaría dos detectores de MODIS (el defecto
# que S156 arregló para C0 y K). Su frontera sale de los DATOS (la primera pasada MODIS de la vía, frontera_via_modis),
# no de una constante. Sin records de la vía todo lo de abajo da lo mismo que antes (latest.json idéntico salvo la
# hora de generación; tests/test_auto_audit_via_modis_s172.py). Las bandas NO se recalibran antes de ver datos (A115).
# S176 (diseño docs/superpowers/specs/2026-11-08-encendido-v375e-design.md, decisiones 4 y 7): un detector de la vía por
# sensor, porque cada VIIRS se enciende y se revierte por separado. POR QUÉ: mismo defecto que en MODIS (S156), y las
# bandas tampoco se recalibran (A115). `via_modis`, en todas las firmas de abajo, es un diccionario {sensor: fecha} con
# las fronteras de la vía; una fecha en texto sigue significando MODIS (llamadores de S172 e instrumentos sellados).
# S193 (auditoría Codex ronda 2, F11-V301): el INICIO sigue saliendo de los datos; la VIGENCIA la dice el flag de
# producción (encendidos_de_produccion). Una vía apagada aparece como tramo cerrado [desde, hasta] y no es vigente.
VIA_POR_SENSOR = {"MODIS": "VIA_MODIS", "VIIRS375": "VIA_V375", "VIIRS750": "VIA_V750"}
DETECTORES = ("C0", "K", "VIA_MODIS", "VIA_V375", "VIA_V750", "sin_marca")
# D-9 (Nicolás, 2026-10-15, issue #811): las alertas de VIIRS 375 de 0,05 MW o menos, que el banner de
# MIROVA llama NONE, cuentan como «MIROVA no vio nada». La original se informa al lado.
REGLA_MINIMAS = cm.MODO_MINIMAS
TOL_PASADA_S = cm.VENTANA_S   # el pareo del etiquetador (banco_paridad.TOL_S)


def leer_frontera_k(path=CAMBIO_DETECTOR_JS):
    """Fecha 'YYYY-MM-DD' desde la que los datos son de K, o None si el tablero no declara ninguna."""
    import re
    try:
        with open(path, encoding="utf-8") as fh:
            txt = fh.read()
    except OSError:
        return None
    m = re.search(r'DATOS_K_DESDE_UTC\s*=\s*"(\d{4}-\d{2}-\d{2})T', txt)
    return m.group(1) if m else None


def detector_vigente(frontera):
    return "K" if frontera else "C0"


def etiqueta_detector(por_sensor):
    """S185: el nombre del detector que decide, para mostrarlo. `por_sensor` = {sensor: detector}. Un solo detector
    para todos, su nombre; varios, los nombres en el orden de SENSORS unidos con «+» (p. ej. VIA_MODIS+VIA_V375+VIA_V750).
    POR QUÉ: con la vía en los tres sensores el «vigente» global ya no es «K» (K quedó de guardia), y el texto «K» en
    latest.json, la consola y el issue se leía como que K juzga. Sólo es etiqueta: no decide ningún flag."""
    return "+".join(dict.fromkeys(por_sensor[s] for s in SENSORS if s in por_sensor))


def etiqueta_vigente(vigente, via_modis=None):
    """S185: `etiqueta_detector` del detector vigente de cada sensor (detector_vigente_de). Sin vía, el vigente tal cual."""
    return etiqueta_detector({s: detector_vigente_de(s, vigente, via_modis) for s in SENSORS})


def _fronteras(via_modis):
    """S176: {sensor: 'YYYY-MM-DD'} de las vías VIGENTES. None o vacío, ninguna; una fecha en texto, la de MODIS (S172).
    S193 (F11-V301): un tramo cerrado [desde, hasta] (vía apagada en producción, fronteras_via) no es vigente y no está."""
    if not via_modis:
        return {}
    if isinstance(via_modis, str):
        return {"MODIS": via_modis}
    return {s: f for s, f in via_modis.items() if isinstance(f, str)}


def _tramos_via(via_modis):
    """S193 (F11-V301): {sensor: (desde, hasta)} de todas las vías, vigentes (hasta None) o cerradas."""
    if not via_modis:
        return {}
    if isinstance(via_modis, str):
        return {"MODIS": (via_modis, None)}
    return {s: (f, None) if isinstance(f, str) else (f[0], f[1]) for s, f in via_modis.items()}


def detector_vigente_de(sensor, vigente, via_modis=None):
    """S172: el detector que decide en `sensor`: su vía desde que hay records de la vía; si no, el vigente.
    S193: sólo si la vía sigue encendida en producción; tras un revert decide el vigente (K)."""
    return VIA_POR_SENSOR[sensor] if sensor in _fronteras(via_modis) else vigente


def detector_de_noche(fecha, frontera, sensor=None, via_modis=None):
    """S172: con `sensor` y la frontera de su vía (`via_modis`), las noches desde esa fecha son de la vía. Sin esos dos
    argumentos, lo de S156. S193 (F11-V301): si la vía de ese sensor está cerrada, sólo las noches de su tramo."""
    t = _tramos_via(via_modis).get(sensor)
    if t and fecha[:10] >= t[0] and (t[1] is None or fecha[:10] <= t[1]):
        return VIA_POR_SENSOR[sensor]
    return "K" if frontera and fecha[:10] >= frontera else "C0"


def _detector(tiene_marca, fecha, frontera, via=False):
    """K si el record trae codigo_sha (la marca nació con K, S151 loop 0.6: ningún record C0 la lleva,
    AUDIT_S155 frente 3 §0); sin marca, C0 antes de la frontera y `sin_marca` después (los MODIS Terra
    que el reproceso no pudo reescribir, F2-08). Si algún día se revierte K, la reversión también trae
    marca: habrá que comparar el sha contra el commit de la reversión, y ese día cambia esta función.
    S172: `via` (record de la vía «código MIROVA»: el nombre de su detector, o True para MODIS) gana. La caída a K de la vía
    (`via_codigo_mirova` "sin_mxd03" y compañía) es K. Si se revierte el encendido, los records MODIS nuevos vuelven
    a ser K en noches que esta función llama VIA_MODIS y quedan en `fuera_de_detector`: ese día cambia también.
    ⚠️ S193 (F11-V301): ya no; con el flag de la vía apagado, fronteras_via cierra el tramo de la vía en su último record
    y las noches posteriores son K (detector_de_noche). Texto anterior conservado arriba."""
    if via:
        return via if isinstance(via, str) else "VIA_MODIS"
    if tiene_marca:
        return "K"
    return "C0" if detector_de_noche(fecha, frontera) == "C0" else "sin_marca"


def es_record_via_modis(rec):
    return rec.get("via_codigo_mirova") is True and str(rec.get("sensor") or "").startswith("MODIS")


def sensor_via(rec):
    """S176: el sensor (MODIS, VIIRS375 o VIIRS750) de un record de la vía, o None si no es de la vía. La caída a K trae
    texto en la marca y no cuenta."""
    return our_bucket(str(rec.get("sensor") or "")) if rec.get("via_codigo_mirova") is True else None


def detector_de_record(rec, frontera):
    return _detector(bool((rec.get("regimen") or {}).get("codigo_sha")),
                     rec.get("datetime_utc") or "", frontera, via=VIA_POR_SENSOR.get(sensor_via(rec)))


def _detector_banco(r, frontera, via=None):
    """`via`: claves (volcán, sensor, 'YYYY-MM-DD HH:MM') de los records MODIS de la vía (claves_via_modis). Los dicts
    que devuelve el banco de paridad no traen `via_codigo_mirova` y no se tocan aquí (los leen instrumentos sellados):
    se cruza por clave. S173 S1 (VPR944-01): la marca sí viaja a node para el predicado del tablero (CAMPOS_JS), así
    que `pub` ya ve la exención de la vía en los filtros de artefacto térmico; los dicts siguen sin la clave."""
    es_via = bool(via) and (r["vol"], r.get("sensor"), r["dt"].strftime("%Y-%m-%d %H:%M")) in via
    return _detector(bool(r.get("sha")), r["noche"], frontera,
                     via=VIA_POR_SENSOR.get(our_bucket(str(r.get("sensor") or ""))) if es_via else None)


def frontera_via_modis(records_por_volcan):
    """S172: fecha 'YYYY-MM-DD' de la primera pasada MODIS con `via_codigo_mirova: true`, o None (hoy, antes del
    encendido). Es la misma regla que la marca de MODIS del tablero (frontend/cambio_detector.js)."""
    fechas = [str(r.get("datetime_utc") or "")[:10] for recs in records_por_volcan.values() for r in recs
              if es_record_via_modis(r)]
    return min(fechas) if fechas else None


def claves_via_modis(records_por_volcan):
    return {(vol, r.get("sensor"), str(r.get("datetime_utc") or "")[:16].replace("T", " "))
            for vol, recs in records_por_volcan.items() for r in recs if es_record_via_modis(r)}


def fronteras_via(records_por_volcan, encendidos=None):
    """S176: {sensor: 'YYYY-MM-DD'} de la primera pasada de la vía de cada sensor. Vacío si ningún sensor tiene records de
    la vía. La misma regla que las marcas del tablero (frontend/cambio_detector.js).

    S193 (auditoría Codex ronda 2, F11-V301). POR QUÉ: el inicio sale de los datos, pero el fin no puede salir de ahí:
    con la historia toda de la vía desde el 2025-02-15, tras revertir un sensor cada record K nuevo caía en «K en noche
    VIA_MODIS» y el detector que volvió a producción quedaba sin medir (lo contrario de lo que promete la regla MODIS
    §4.7 punto 2). Qué detector está en producción lo dice el flag del perfil de producción (`encendidos`, {sensor:
    bool}, de encendidos_de_produccion()). Con el flag encendido, o sin `encendidos` (instrumentos sellados), la vía va
    del inicio en adelante, como siempre. Apagado, la vía queda en el tramo [primer, último] día con records de la vía
    (lista de dos fechas) y lo posterior es K; un día con records de los dos detectores queda de la vía (su K va a
    `fuera_de_detector`). Cuando los records de la vía se aparten (§4.7 punto 1), el tramo desaparece solo."""
    desde, hasta = {}, {}
    for recs in records_por_volcan.values():
        for r in recs:
            s = sensor_via(r)
            if s:
                d = str(r.get("datetime_utc") or "")[:10]
                desde[s] = min(desde.get(s, d), d)
                hasta[s] = max(hasta.get(s, d), d)
    return {s: d if encendidos is None or encendidos.get(s, True) else [d, hasta[s]] for s, d in desde.items()}


def encendidos_de_produccion():
    """S193 (F11-V301): {sensor: bool} con el flag de la vía de cada sensor en el perfil de producción, leído de
    pipeline.profile en un proceso aparte con VRP_PROFILE=mirova_equivalent (A89; el proceso del audit puede tener otro
    perfil cargado), o None si no se pudo leer (entonces fronteras_via hace lo de siempre)."""
    import subprocess
    flags = {"MODIS": "ENABLE_MODIS_CODIGO_MIROVA", "VIIRS375": "ENABLE_V375_CODIGO_MIROVA",
             "VIIRS750": "ENABLE_V750_CODIGO_MIROVA"}
    codigo = "import pipeline.profile as p; print(" + ", ".join(f"p.{f}" for f in flags.values()) + ")"
    env = dict(os.environ, VRP_PROFILE="mirova_equivalent", PYTHONIOENCODING="utf-8")
    try:
        r = subprocess.run([sys.executable, "-c", codigo], cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    valores = ((r.stdout.strip().splitlines() or [""])[-1]).split()
    if r.returncode != 0 or len(valores) != len(flags) or not set(valores) <= {"True", "False"}:
        return None
    return {s: v == "True" for s, v in zip(flags, valores)}


def claves_via(records_por_volcan):
    """S176: claves (volcán, sensor, 'YYYY-MM-DD HH:MM') de los records de la vía de cualquier sensor."""
    return {(vol, r.get("sensor"), str(r.get("datetime_utc") or "")[:16].replace("T", " "))
            for vol, recs in records_por_volcan.items() for r in recs if sensor_via(r)}


# --- S161 (recomendación 5 del frente S159 sobre el cese, experiments/_s159/cese_snpp/INFORME.md §3 H3) ---
# POR QUÉ: desde el 2026-11-02 13:00 UTC Suomi NPP deja de entregar y VIIRS sigue sólo con NOAA-20 y
# NOAA-21: una pasada menos por noche sobre cada volcán. El recall por noche se salva con menos pasadas y el
# máximo de la noche sale de menos candidatos, así que recall y magnitud cambian por el muestreo, no por el
# detector, y la ventana de 60 días mezclaría las dos mitades hasta enero (A104 por otra puerta). Igual que
# con la frontera de K, cada sensor que perdió una plataforma se juzga sólo desde el primer día UTC
# completo sin ella, y lo de antes se informa en `plataformas.aparte`. MODIS no pierde nada y no se recorta.
# No se puede, en cambio, sacar a Suomi NPP de los dos lados: la referencia de MIROVA no dice de qué
# plataforma es cada alerta (columna Sensor = VIIRS375 o VIIRS750). Las alertas protegidas no se recortan:
# son pasadas, no tasas. La fecha sale de la misma lista que lee el NRT (#897) y la vigilancia (#892), y el
# día con la misma regla que pipeline/fetch.py::cese_cumplido (no se importa: el workflow del audit no
# instala earthaccess). Test: tests/test_auto_audit_cese_plataforma_s161.py.
CESES_JSON = os.path.join(HERE, "ceses_esperados.json")


def leer_ceses(path=None):
    """(ceses, error): cada cese con su plataforma, los sensores del audit que pierde y el primer día UTC sin
    ella. El día del cese todavía trae las pasadas nocturnas (Suomi NPP pasa de 04:54 a 07:06 UTC y cesa a
    las 13:00), así que el primero sin ella es el siguiente, salvo un cese a medianoche exacta."""
    path = path or CESES_JSON
    try:
        with open(path, encoding="utf-8") as fh:
            datos = json.load(fh)
        ceses = []
        for c in datos["ceses"]:
            # S162 (PR162-04 de la revisión de #900): un sensor null tumbaba el audit (AttributeError, sin
            # latest.json ni issue) y `sensores` como cadena o un sensor de ningún bucket dejaban la lista sin
            # recortar nada y sin decirlo. Se tratan igual que una lista ilegible: error, aviso y DEGRADADO.
            sensores = c["sensores"]
            if not isinstance(sensores, list) or not sensores or not all(isinstance(x, str) for x in sensores):
                raise ValueError(f"cese de {c.get('plataforma')}: 'sensores' tiene que ser una lista no vacía "
                                 f"de nombres de sensor y viene {sensores!r}")
            desconocidos = [x for x in sensores if our_bucket(x) is None]
            if desconocidos:
                raise ValueError(f"cese de {c.get('plataforma')}: sensores que no son de ningún bucket del "
                                 f"audit: {desconocidos}")
            desde = datetime.strptime(c["desde_utc"], "%Y-%m-%dT%H:%M:%SZ")
            dia = desde.date() + timedelta(days=0 if (desde.hour, desde.minute, desde.second) == (0, 0, 0)
                                           else 1)
            ceses.append({"plataforma": c["plataforma"], "desde_utc": c["desde_utc"],
                          "sensores": sorted({our_bucket(x) for x in sensores}),
                          "primer_dia_sin": dia.isoformat()})
        return ceses, None
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [], f"{type(e).__name__}: {e}"


def juzga_desde(ceses, hoy):
    """{sensor: primer día que se juzga, o None si no perdió plataforma}: el último cese ya cumplido hoy."""
    return {s: max((c["primer_dia_sin"] for c in ceses
                    if s in c["sensores"] and c["primer_dia_sin"] <= hoy.isoformat()), default=None)
            for s in SENSORS}


def es_aparte(sensor, fecha, desde):
    """¿La noche (o pasada) es de antes del último cese de su sensor? Esas no se juzgan, se informan."""
    d = desde.get(sensor)
    return bool(d) and fecha[:10] < d


def partir_por_plataformas(mir, desde):
    """(juzgadas, aparte) de las noches de MIROVA {(volcán, sensor, fecha): vrp}."""
    juzgadas, aparte = {}, {}
    for k, v in mir.items():
        (aparte if es_aparte(k[1], k[2], desde) else juzgadas)[k] = v
    return juzgadas, aparte


def sensores_sin_juzgar(recall, desde, ceses, mir_aparte, via_modis=None, de_noche=False):
    """{sensor: estado} de los sensores que perdieron una plataforma y, desde el cese, no juntan MIN_N_RECALL
    noches con alerta. S173: también MODIS desde el cambio de detector a la vía «código MIROVA» (`via_modis`).

    POR QUÉ (S162, PR162-01 de la revisión de #900, experiments/_s161_audit_cese/REVISION_S162.md): con la
    ventana partida en el cese, VIIRS arranca de cero y tarda de una a tres semanas en juntar el mínimo.
    Mientras tanto sus flags de recall no pueden dispararse y, sin aviso, los flags vigentes desaparecen del
    informe (11 a 6 en la simulación del 2026-11-09): se leería «se arregló» cuando es «no se midió» (A87).
    Un sensor sin juzgar no es un sensor en banda. No degrada el veredicto: se informa en latest.json, en la
    consola y en el cuerpo del issue. `de_noche` (S238): `recall` cuenta sólo pasadas nocturnas, y el aviso lo dice."""
    estado, que = {}, "alerta nocturna" if de_noche else "alerta"
    for s in SENSORS:
        d = desde.get(s)
        n = (recall.get(s) or {}).get("n_noches", 0)
        if not d or n >= MIN_N_RECALL:
            continue
        plats = sorted({c["plataforma"] for c in ceses if s in c["sensores"] and c["primer_dia_sin"] == d})
        n_aparte = sum(1 for k in mir_aparte if k[1] == s)
        aviso = (f"{s} sin juzgar: {n} noches con {que} de MIROVA desde el cese de {', '.join(plats)} (se juzga "
                 f"desde {d}), bajo el mínimo de {MIN_N_RECALL}; su recall no puede dar flag y eso no es estar en "
                 f"banda. Lo anterior al cese ({n_aparte} noches) está en plataformas.aparte y no decide")
        estado[s] = {"juzga_desde": d, "plataformas": plats, "n_noches": n, "minimo": MIN_N_RECALL,
                     "n_noches_aparte": n_aparte, "aviso": aviso}
    # S173 (hallazgo 206, experiments/_s173_aud/f2/INFORME.md): con la vía, el recall del sensor es el de su detector
    # (evaluacion_vigente), que arranca de cero en la primera pasada de la vía. Hasta juntar el mínimo su flag no puede
    # dispararse y el de K ya no decide: es el mismo «no se midió» del cese, por otra causa. Tampoco degrada.
    for s_via, f in _fronteras(via_modis).items():
        n_via = (recall.get(s_via) or {}).get("n_noches", 0)
        if n_via >= MIN_N_RECALL:
            continue
        if s_via in estado and desde[s_via] > f:
            continue   # S238: la vía ya corría cuando cesó la plataforma; la causa es el cese, y ya quedó dicha arriba
        det = VIA_POR_SENSOR[s_via]
        d = max(f, desde.get(s_via) or "")
        aviso = (f"{s_via} sin juzgar: {n_via} noches con {que} de MIROVA desde el cambio de detector a la vía "
                 f"«código MIROVA» ({det}, se juzga desde {d}), bajo el mínimo de {MIN_N_RECALL}; su recall no "
                 f"puede dar flag y eso no es estar en banda. Las noches anteriores son de otro detector, están en "
                 f"por_detector y no deciden")
        estado[s_via] = {"juzga_desde": d, "plataformas": (estado.get(s_via) or {}).get("plataformas", []),
                         "detector": det, "motivo": "cambio_de_detector", "n_noches": n_via,
                         "minimo": MIN_N_RECALL,
                         "n_noches_aparte": (estado.get(s_via) or {}).get("n_noches_aparte", 0),
                         "aviso": aviso}
    return estado


def aplicar_d9(alertas, modo=REGLA_MINIMAS, filas_ref=None, umbral_mw=cm.UMBRAL_MINIMA_MW):
    """Quita las pasadas mínimas (D-9) de las alertas del cargador canónico. 'original' no toca nada.

    La regla es la de `clase_mirova.aplicar_regla_minimas` (una sola implementación): una pasada es
    mínima sólo si TODAS sus filas de alerta tienen 0,05 MW o menos y ninguna alerta más alta del mismo
    volcán y sensor cae a 120 s. Para el recall, SN y SE dan lo mismo: la noche mínima no es alerta.
    Las mínimas se calculan sobre `filas_ref`, las filas de la referencia unificada (consolidado y OCR
    por separado, VRP vacío como vacío), que es sobre lo que la regla está definida. Sin ellas se
    calculan sobre las alertas del cargador, que ya vienen deduplicadas (el consolidado le gana al OCR)
    y con el VRP vacío en 0: el verificador de S156 mostró dos casos sintéticos donde eso diverge.
    S198 (F7-V501): `umbral_mw` para informar la variante de 0,04 (recall_variantes_d9); por defecto el decidido.
    """
    if modo == "original":
        return alertas
    if filas_ref is None:
        filas_ref = [{"volcano": a["volcano"], "sensor_bucket": a["sensor_bucket"],
                      "fecha_utc": a["fecha_utc"] or "", "vrp_mw": a.get("vrp_mw"), "tipo": "ALERTA_TERMICA"}
                     for a in alertas if a.get("fecha_utc")]
    minimas = cm.aplicar_regla_minimas(filas_ref, "SN", umbral_mw).minimas
    return [a for a in alertas
            if (a["volcano"], a["sensor_bucket"], (a["fecha_utc"] or "")[:16]) not in minimas]


def noches_mirova(alertas, coords, win):
    """Noches con ALERTA nocturna de MIROVA por (volcán, sensor, fecha) con su VRP máximo."""
    mir, _, n_diurnas = noches_mirova_con_instante(alertas, coords, win)
    return mir, n_diurnas


def noches_mirova_con_instante(alertas, coords, win, techo=None):
    """Lo mismo que noches_mirova y además la hora UTC de la alerta que da el máximo de cada noche (S157:
    para contar en qué noches nuestra pasada máxima y la de MIROVA son la misma).

    S175 (decisión 9): si se pasa `techo` (un dict), se llena con la cota de arriba del VRP de MIROVA de cada
    noche (`clase_mirova.techo_vrp`: v + 1 en las filas del OCR de MODIS y VIIRS 750, truncadas a entero). Una
    noche con techo mayor que su máximo tiene la magnitud sólo acotada (noches_vrp_piso)."""
    mir = defaultdict(float)
    inst = {}
    n_diurnas = 0
    for a in alertas:
        dt = a["fecha_utc"] or ""
        if not (dt and win[0] <= dt[:10] <= win[1]) or a["sensor_bucket"] not in SENSORS:
            continue
        # S124: las pasadas diurnas no nos evalúan — el pipeline no las mira.
        latlon = coords.get(a["volcano"])
        if latlon:
            try:
                dt_obj = datetime.fromisoformat(dt).replace(tzinfo=timezone.utc)
            except ValueError:
                dt_obj = None
            if dt_obj and es_pasada_diurna_descartada(a["sensor_bucket"], latlon[0], latlon[1], dt_obj):
                n_diurnas += 1
                continue
        key = (a["volcano"], a["sensor_bucket"], dt[:10])
        if key not in inst or (a["vrp_mw"] or 0.0) > mir[key]:
            inst[key] = dt
        mir[key] = max(mir[key], a["vrp_mw"] or 0.0)
        if techo is not None:
            techo[key] = max(techo.get(key, 0.0), cm.techo_vrp(a) or 0.0)
    return mir, inst, n_diurnas


def noches_vrp_piso(mir, techo):
    """S175: noches cuyo VRP de MIROVA es sólo un piso (el real puede pasar al máximo que se ve: viene del OCR
    truncado de MODIS o VIIRS 750 y la tabla no tiene esa pasada). Fuera de toda razón de magnitud.

    DECISIÓN PENDIENTE DE NICOLÁS (VPR957-02, PR #957). La exclusión no mira el tamaño del VRP: también salen noches
    donde el intervalo [v, v + 1) casi no mueve la razón (con 25 MW, a lo más un 4 %: sólo importa si la razón queda
    a menos de eso del borde de RATIO_BAND_MEDIAN, 0,7 a 1,4), y mientras la tabla se atrase respecto del OCR el
    volcán pierde n y tarda más en poder dar flag de magnitud.
    Medido con el snapshot (tabla hasta el 2026-11-02, OCR hasta el 2026-11-07), ventana 2026-09-09 a 2026-11-08:
    salen 6 noches, todas de Chillán: 4 de lo que se juzga, posteriores al último día de la tabla (MODIS 25 y 9 MW,
    n 3 a 1; VIIRS 750 38 y 13 MW, n 2 a ninguna), y 2 de VIIRS 750 del tramo aparte por el cese (n 22 a 20).
    Cuánto se atrasa la tabla con los CSV vivos del workflow: SIN DATO. Dos opciones: (a) dejarlo así, que es lo que
    hace este código mientras no se decida (decisión 9: lo que no se puede es usar v como magnitud); (b) excluir sólo
    si v y v + 1 caen a lados distintos de la banda, o usar v + 0,5 y declararlo."""
    return {k for k, v in mir.items() if (techo or {}).get(k, v) > v + 1e-9}


# --- S237 (decisión 3, aprobada por Nicolás el 2026-12-24): esa cuenta avisa, con la tabla sola y de noche ---
# POR QUÉ: de noche no hay Sol reflejado que confunda, y una pasada que MIROVA marca en su tabla es la misma escena que
# medimos. Unas pocas pérdidas son focos chicos en el borde del umbral; muchas a la vez dicen que algo se rompió (el lector,
# un producto de NASA, un cambio nuestro). Se usa la tabla sola porque el OCR anterior al 2026-10-09 leía la distancia en la
# imagen de otra pasada y mete pérdidas que no son. De día no hay banda: son pocas alertas y casi todas de un volcán.
# DE DÓNDE SALEN: medición S235 sobre la ventana de 60 días que termina el 2026-12-21, con 411, 155 y 70 alertas nocturnas de
# la tabla y la tasa histórica de acierto desde el 2026-03-01 (98,0, 95,7 y 97,0 %). 17, 14 y 7 son la primera cuenta que el
# azar da menos de una vez en cien con esos n; lo aprobado es avisar SOBRE ellas, o sea desde 18, 15 y 8. LÍMITE: son cuentas fijas, no una tasa. Si las alertas de MIROVA bajan mucho,
# el aviso pierde fuerza (con 7 alertas MODIS no puede darse nunca) y ese caso se informa «sin juzgar», no «en banda».
# UN CERO NO ES UN VERDE: una tabla vacía, cortada o con NaN, o una caída nuestra, también dan pocas pérdidas. Las pasadas sin
# record y las filas ilegibles se suman como si fueran pérdidas: si así se pasa el umbral, el audit queda DEGRADADO. También
# si la tabla no trae ninguna alerta de VIIRS 375 en 60 días: es el sensor que más ve y, medido por semanas desde marzo de
# 2026, nunca bajó de 175, así que un cero es una tabla mal escrita y no once volcanes en calma. Que la
# tabla esté atrasada lo dicen el aviso global y avisos_referencia_por_par. Prueba: tests/test_auto_audit_aviso_tabla_noche_s237.py
PERDIDAS_MAX_TABLA_NOCHE = {"VIIRS375": 17, "VIIRS750": 14, "MODIS": 7}   # avisa con MÁS de esto
TIPOS_TABLA = ("RUTINA", "ALERTA_TERMICA", "FALSO_POSITIVO")


def lectura_tabla(win, path=None):
    """Cuánto de la tabla de MIROVA (consolidado crudo) se puede leer en la ventana, por sensor, o None si no hay nada.

    `ilegibles`: filas donde falta algo sin lo cual no se sabe si esconden una alerta (tipo, volcán, sensor, VRP o fecha). Si
    lo que falta es el sensor o la fecha, la fila cuenta donde podría estar. Un volcán con otro nombre no es ilegible: si es
    uno nuevo no es de los 11, y si es uno de los 11 renombrado lo ve avisos_referencia_por_par. `dias_con_filas` se mide hasta la fila más nueva
    del archivo, no hasta hoy: el atraso ya tiene su aviso y así la medida no depende de la edad del checkout."""
    from pipeline.mirova_csv_loader import normalize_sensor  # noqa: E402
    try:
        with open(path or CONS, encoding="utf-8", errors="replace") as fh:
            filas = list(csv.DictReader(fh))
    except OSError:
        return None
    por = {s: {"dias": set(), "ilegibles": 0} for s in SENSORS}
    dias_todos = []
    for f in filas:
        try:
            dia = datetime.fromisoformat((f.get("Fecha_Satelite_UTC") or "")[:19]).strftime("%Y-%m-%d")
        except ValueError:
            dia = None
        if dia:
            dias_todos.append(dia)
            if not win[0] <= dia <= win[1]:
                continue
        s = normalize_sensor(f.get("Sensor"))
        tipo = (f.get("Tipo_Registro") or "").strip()
        try:
            vrp = float(f.get("VRP_MW") or "nan")
        except ValueError:
            vrp = math.nan
        # Una alerta de 0 MW no existe (0 de 2.572 en la tabla): D-9 la tomaría por mínima y la sacaría de la cuenta.
        vrp_ok = math.isfinite(vrp) and (vrp > 0 or tipo != "ALERTA_TERMICA")
        legible = (dia and s in SENSORS and vrp_ok and (f.get("Volcan") or "").strip().lower() not in ("", "nan", "none")
                   and tipo in TIPOS_TABLA)
        for k in ([s] if s in SENSORS else SENSORS):
            if legible:
                por[k]["dias"].add(dia)
            else:
                por[k]["ilegibles"] += 1
    if not dias_todos:
        return None
    fin = min(win[1], max(dias_todos))
    dias = max((datetime.fromisoformat(fin) - datetime.fromisoformat(win[0])).days + 1, 1)
    return {"dias": dias, "por_sensor": {s: {"dias_con_filas": len(c["dias"]), "ilegibles": c["ilegibles"]}
                                         for s, c in por.items()}}


def aviso_tabla_noche(alertas, pasadas_pub, coords, win, tabla, incluir=None):
    """(bloque para latest.json, flags, avisos de cobertura) de la paridad por pasada con la tabla sola, de noche.

    `alertas`: las de MIROVA con D-9 aplicada; las del OCR se quitan aquí. La cuenta es la de paridad_por_pasada (S235)."""
    pas = pasadas_mirova_con_vrp([a for a in alertas if a.get("source") != "OCR"], coords, win)
    par = paridad_por_pasada(pas, pasadas_pub, coords, incluir=incluir)
    hay_375 = any(v for (_, b), v in pas.items() if b == "VIIRS375")   # sin `incluir`: un cambio de detector no vacía la tabla
    perdidas = [p for p in par["perdidas"] if p["luz"] == "noche"]
    por, flags, avisos = {}, [], []
    for s in SENSORS:
        c, lim = par["por_sensor"][s]["noche"], PERDIDAS_MAX_TABLA_NOCHE[s]
        n, mal, sin = c["n_pasadas"], c["perdidas"], c["pasadas_sin_record"]
        t = tabla["por_sensor"][s] if tabla else None
        problema = None
        if t is None:
            problema = "no se pudo leer la tabla de MIROVA"
        elif s == "VIIRS375" and not hay_375:
            problema = "la tabla de MIROVA no trae ninguna alerta en toda la ventana"
        elif 100.0 * t["dias_con_filas"] / tabla["dias"] < MIN_COVERAGE_PCT:
            problema = f"la tabla de MIROVA sólo tiene filas legibles en {t['dias_con_filas']} de {tabla['dias']} días"
        elif mal + sin + t["ilegibles"] > lim:
            problema = f"{mal} pérdidas, {sin} sin record nuestro y {t['ilegibles']} filas ilegibles de la tabla suman más de {lim}"
        if mal > lim:
            estado = "avisa"
            cuenta = Counter(p["volcano"] for p in perdidas if p["sensor"] == s).most_common()
            flags.append(f"paridad pasada a pasada {s}, tabla sola, de noche: {mal} pérdidas de {n} pasadas con alerta de MIROVA "
                         f"(avisa sobre {lim}); " + ", ".join(f"{v} {k}" for v, k in cuenta))
        elif problema:
            estado = "no_interpretable"
        else:
            estado = "en_banda" if n > lim else "sin_juzgar"
        if problema and estado != "avisa":   # con un flag puesto, el problema no tapa el aviso
            avisos.append(f"paridad pasada a pasada {s} de noche sin interpretar: {problema}")
        por[s] = {"n_pasadas": n, "perdidas": mal, "pasadas_sin_record": sin, "recall_pct": c["recall_pct"], "estado": estado,
                  "filas_ilegibles": t["ilegibles"] if t else None, "dias_con_filas": t["dias_con_filas"] if t else None}
    return ({"nota": "tabla de MIROVA sin OCR, sólo pasadas nocturnas; decide: sobre umbral_perdidas hay flag",
             "umbral_perdidas": dict(PERDIDAS_MAX_TABLA_NOCHE), "ventana": list(win), "dias_tabla": tabla["dias"] if tabla else None,
             "por_sensor": por, "perdidas": perdidas}, flags, avisos)


def lineas_aviso_tabla_noche(b):
    """Líneas de la salida del workflow."""
    if "error" in b:
        return [f"  no se calculó: {b['error']}"]
    txt = {"avisa": "AVISA", "en_banda": "en banda", "sin_juzgar": "sin juzgar (muy pocas alertas para pasar el umbral)",
           "no_interpretable": "SIN INTERPRETAR"}
    return [f"  {s}: {c['perdidas']} pérdidas de {c['n_pasadas']} (avisa sobre {b['umbral_perdidas'][s]}), "
            f"{c['pasadas_sin_record']} sin record, {c['filas_ilegibles']} filas ilegibles: {txt[c['estado']]}"
            for s, c in b["por_sensor"].items()]


# --- S238 (aprobado por Nicolás el 2026-12-25): el día decide con su propio límite ---
# POR QUÉ: de día el Sol reflejado obliga a un umbral más alto y se pierden más focos chicos; la vara de la noche no le sirve,
# pero sin vara una falla del día no avisaría nunca. Se cuenta por pasada porque por fecha otra pasada del mismo día tapa la
# pérdida (5 de las 12 del 1-sep al 25-dic). DE DÓNDE SALEN: 21 de 25 pasadas publicadas en MODIS, 70 de 75 en VIIRS 375 y 54
# de 57 en VIIRS 750 en ese tramo. Con estos límites y 15 pasadas el azar avisaría 7,8, 1,5 y 0,7 % de las veces, y una caída a
# la mitad se vería en más de 9 de 10; ninguna de las 16 semanas habría avisado. LÍMITE: son pocas alertas y casi todas de
# Chillán en erupción. Bajo 15 pasadas no se juzga, y se dice. El mínimo se mira antes de descontar las aceptadas, como de noche.
# Único lugar de estos números: la salida, latest.json y el issue los toman de aquí.
RECALL_DIA_MIN = {"MODIS": 70.0, "VIIRS375": 80.0, "VIIRS750": 80.0}
MIN_N_DIA = 15


def _txt_descuento(k):
    return f"{k or 'ninguna'} descontada{'s' if k > 1 else ''} por pérdida ya aceptada"


def aviso_recall_dia(alertas, pasadas_pub, coords, win, incluir=None):
    """(bloque para latest.json, flags, avisos de cobertura) del recall de día por pasada pareada (paridad_por_pasada).

    Una pasada sin record nuestro no es pérdida, pero tampoco puede dar un verde: si contarlas como perdidas cruzaría el límite,
    o si faltan más de las que miramos, el audit queda DEGRADADO (el criterio de aviso_tabla_noche)."""
    par = paridad_por_pasada(pasadas_mirova_con_vrp(alertas, coords, win), pasadas_pub, coords, incluir=incluir,
                             preferir_publicada=True)
    por, flags, avisos = {}, [], []
    for s in SENSORS:
        c, lim = par["por_sensor"][s]["dia"], RECALL_DIA_MIN[s]
        n, ok, sin = c["n_pasadas"], c["publicadas"], c["pasadas_sin_record"]
        k = sum(_pasada_aceptada(p["volcano"], s, datetime.fromisoformat(p["fecha_utc"]), p["vrp_mirova_mw"])
                for p in par["perdidas"] if p["sensor"] == s and p["luz"] == "dia")
        m = n - k
        pct, motivo = (100.0 * ok / m if m else None), None
        if n >= MIN_N_DIA and m and pct < lim:
            estado = "avisa"
            flags.append(f"recall {s} {pct:.1f}% < banda {lim}% (de día, {ok} de {m} pasadas; {_txt_descuento(k)})")
        elif sin and (sin > n or (n + sin >= MIN_N_DIA and 100.0 * ok / (m + sin) < lim)):
            estado, motivo = "no_interpretable", f"{sin} pasadas de día con alerta de MIROVA sin record nuestro, contra {n} con record"
            avisos.append(f"recall de día {s} sin interpretar: {motivo}")
        elif n < MIN_N_DIA:
            estado, motivo = "sin_juzgar", f"publicamos {ok} de {n} pasadas de día con alerta de MIROVA, bajo el mínimo de {MIN_N_DIA}"
            motivo += f" ({sin} más sin record nuestro)" if sin else ""
        elif not m:
            estado, motivo = "sin_juzgar", f"las {n} pasadas de día con alerta de MIROVA son pérdidas ya aceptadas"
        else:
            estado = "en_banda"
        por[s] = {"n_pasadas": n, "publicadas": ok, "descontadas": k, "pasadas_sin_record": sin,
                  "recall_pct": None if pct is None else round(pct, 1), "limite_pct": lim, "minimo": MIN_N_DIA,
                  "estado": estado, "motivo": motivo}
    return ({"nota": "pasadas de día, desde el último cese de cada sensor; decide: bajo limite_pct hay flag",
             "por_sensor": por}, flags, avisos)


def lineas_recall_dia(b):
    """Líneas de la salida del workflow."""
    if "error" in b:
        return [f"  no se calculó: {b['error']}"]
    txt = {"avisa": "AVISA", "en_banda": "en banda", "sin_juzgar": "SIN JUZGAR", "no_interpretable": "SIN INTERPRETAR"}
    return [f"  {s}: publicamos {c['publicadas']} de {c['n_pasadas']}, "
            + (f"{_txt_descuento(c['descontadas'])}, " if c["descontadas"] else "") + f"{c['pasadas_sin_record']} sin record; límite {c['limite_pct']}%: {txt[c['estado']]}" + (f" ({c['motivo']})" if c["motivo"] else "")
            for s, c in b["por_sensor"].items()]


def lista_sin_juzgar(recall, por_plataforma, dia):
    """Todo lo que esta corrida NO juzgó, con su cuenta y su motivo (S238).

    POR QUÉ: un sensor con pocas alertas no levanta flags, y un VERDE se leería como «en banda» cuando es «no se midió» (A87).
    `por_plataforma` = sensores_sin_juzgar, que ya trae el motivo cuando es un cese o un cambio de detector."""
    out = []
    for s in SENSORS:
        n = recall[s]["n_noches"]
        if n < MIN_N_RECALL:
            aviso = (por_plataforma.get(s) or {}).get("aviso") or (
                f"{s} sin juzgar de noche: {n} noches con alerta de MIROVA, bajo el mínimo de {MIN_N_RECALL}; eso no es estar en banda")
            out.append({"luz": "noche", "sensor": s, "n": n, "minimo": MIN_N_RECALL, "aviso": aviso})
    for s, c in (dia.get("por_sensor") or {}).items():
        if c["estado"] == "sin_juzgar":
            out.append({"luz": "dia", "sensor": s, "n": c["n_pasadas"], "minimo": c["minimo"],
                        "aviso": f"{s} sin juzgar de día: {c['motivo']}; eso no es estar en banda"})
    return out


def _corto_sin_juzgar(x):
    return f"{x['sensor']} de {'día' if x['luz'] == 'dia' else 'noche'} ({x['n']} de {x['minimo']})"


def linea_recall_por_pasada(det, s, rp):
    """Línea de la salida del workflow con el recall por pasada. Un sensor sin pasadas dice «sin dato», no «None%»."""
    pct = lambda v: "sin dato" if v is None else f"{v}%"  # noqa: E731
    return (f"  [{det}] {s:<9} por pasada {pct(rp['recall_pasada_pct'])} (n={rp['n_pasadas']}, "
            f"{rp['pasadas_sin_record']} sin record) · noches con acierto en la misma pasada "
            f"{pct(rp['recall_noche_misma_pasada_pct'])} (n={rp['n_noches']})")


def _pasada_propia_descartada(b, latlon, fecha):
    """¿Nuestra pasada es diurna y anterior a la frontera del día de su sensor? Fecha ilegible o volcán sin coordenadas:
    no se descarta (S228)."""
    if not latlon:
        return False
    try:
        dt = datetime.strptime(fecha[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    return es_pasada_diurna_descartada(b, latlon[0], latlon[1], dt)


def _bajo_tope_o_marcado(vrp, rec):
    """¿El tablero publica esta potencia? Sobre CAP sólo con `vrp_exceeds_sanity_cap` (mirovaEqVrp, S214).

    POR QUÉ (S238, B-06 de la ronda 17 de Codex, aprobado por Nicolás el 2026-12-25): una erupción grande puede pasar de
    50.000 MW; store.py la conserva con la marca y el tablero la publica. La auditoría la botaba siempre: salía de la
    magnitud y contaba como pérdida justo la noche más importante. Sin la marca sigue siendo un número imposible."""
    return 0 < vrp and (vrp <= CAP or rec.get("vrp_exceeds_sanity_cap") is True)


def nuestros_por_noche(records_por_volcan, win, frontera, via_modis=None):
    """Records por noche con los criterios cráter/dash del eje 2 de S119, cada noche SÓLO con los de su
    detector. Los demás se cuentan en `fuera_de_detector` (p. ej. «sin_marca en noche K»; S172: «K en noche
    VIA_MODIS» son los records MODIS de K en noches de la vía, entre ellos la caída a K de la vía).

    `pub` es la magnitud que el tablero publica: el núcleo F5 en VIIRS 375 (`f5_core_vrp_mw`, A10 matiz
    S132) y `pc.vrp_mw` en los otros dos (F3-06: el audit medía un número que no se publica).
    """
    from banco_paridad import es_escena_invalida  # noqa: E402  (S185: la misma regla que el banco; import en runtime)
    ours = defaultdict(lambda: {"crater": [], "dash": [], "pub": [], "npix": [], "z_pub": [], "dt_pub": []})
    coords = _coords_por_volcan()
    vistos, dias = set(), set()
    fuera, n_det = defaultdict(int), defaultdict(int)
    pasadas = defaultdict(list)
    pasadas_pub = defaultdict(list)   # S235: cada pasada con la magnitud que publica, para paridad_por_pasada
    for vol, records in records_por_volcan.items():
        for rec in records:
            dt = rec.get("datetime_utc")
            if not (dt and win[0] <= dt[:10] <= win[1]):
                continue
            b = our_bucket(rec.get("sensor", ""))
            if b is None:
                continue
            dias.add(dt[:10])   # S150: hubo dato, haya o no detección, sea del detector que sea
            # S228: la pasada diurna NUESTRA anterior a la frontera del día de su sensor se salta, igual que la de MIROVA
            # (`es_pasada_diurna_descartada`). POR QUÉ: la «noche» es la fecha UTC, así que un record diurno de antes de
            # la frontera (los reprocesos del día histórico, #1278) entraba en la noche de esa fecha, podía tapar una
            # alerta nocturna perdida y movía la razón de magnitud. Prueba: tests/test_audit_dia_propio_s228.py.
            if _pasada_propia_descartada(b, coords.get(vol), dt):
                fuera["diurna antes de la frontera"] += 1
                continue
            # S185 (b.1): la escena que la vía no pudo medir (banco_paridad.es_escena_invalida) no marca la noche como
            # vista ni entra al recall por pasada: es «no miramos», no «no vimos» (S150). Sí cuenta el día (el
            # pipeline corrió). Se informan en `fuera_de_detector["escena_invalida"]`.
            if es_escena_invalida(rec):
                fuera["escena_invalida"] += 1
                continue
            d_rec, d_noche = detector_de_record(rec, frontera), detector_de_noche(dt, frontera, b, via_modis)
            n_det[d_rec] += 1
            if d_rec != d_noche:
                fuera[f"{d_rec} en noche {d_noche}"] += 1
                continue
            key = (vol, b, dt[:10])
            vistos.add(key)
            pc = rec.get("primary_cluster") or {}
            vrp = pc.get("vrp_mw") or 0.0
            cdist = pc.get("centroid_dist_km")
            dclass = rec.get("distance_class")
            # S175: cada pasada nuestra con su criterio dash, para el recall por pasada (recall_por_pasada).
            pasadas[(vol, b)].append((dt[:16], bool(_bajo_tope_o_marcado(vrp, rec) and cdist is not None
                                                    and cdist <= INNER[vol] and (not dclass or dclass == "summit"))))
            pasadas_pub[(vol, b)].append((*pasadas[(vol, b)][-1], None))
            if _bajo_tope_o_marcado(vrp, rec) and (cdist is not None and cdist <= INNER[vol]):
                ours[key]["crater"].append(vrp)
                if not dclass or dclass == "summit":
                    ours[key]["dash"].append(vrp)
                    core = rec.get("f5_core_vrp_mw")
                    ours[key]["pub"].append(core if (b == "VIIRS375" and isinstance(core, (int, float))
                                                     and core > 0) else vrp)
                    pasadas_pub[(vol, b)][-1] = (dt[:16], True, ours[key]["pub"][-1])
                    # S157: cenit y hora de CADA publicación, en paralelo a `pub` (estratos de agregar_estratos).
                    ours[key]["z_pub"].append(rec.get("sensor_zenith_deg"))
                    ours[key]["dt_pub"].append(dt[:16])
                    # S124: el conteo de pixeles es la variable que estratifica
                    # los DOS modos de falla (ver bloque de estratificación).
                    ours[key]["npix"].append(len(rec.get("anomaly_pixels") or []))
    return {"ours": ours, "vistos": vistos, "dias_con_datos": dias, "fuera_de_detector": dict(fuera),
            "n_records_por_detector": dict(n_det), "pasadas": dict(pasadas),
            "pasadas_pub": dict(pasadas_pub)}


def cargar_records():
    """Records de data/mirova_equivalent/ por volcán, e integridad sobre TODO el archivo."""
    records_por_volcan = {}
    integrity = {"parse_errors": [], "duplicates_total": 0}
    for vol in VOLS:
        path = os.path.join(ROOT, "data", "mirova_equivalent", vol + ".json")
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001 — A47-style corrupción es justo lo vigilado
            integrity["parse_errors"].append(f"{vol}: {e}")
            continue
        seen = set()
        for rec in d["records"]:
            k2 = (rec.get("datetime_utc"), rec.get("sensor"))
            if k2 in seen:
                integrity["duplicates_total"] += 1
            seen.add(k2)
        records_por_volcan[vol] = d["records"]
    return records_por_volcan, integrity


def cargar_filas_referencia():
    """Filas de la referencia unificada (para D-9), o None si no se pueden leer (cae al cargador)."""
    try:
        from referencia_mirova_unificada import cargar_referencia_unificada  # noqa: E402
        return cargar_referencia_unificada(CONS, OCR)
    except Exception:  # noqa: BLE001
        return None


def _mediana(xs):
    return round(statistics.median(xs), 3)


def evaluar_detector(mir, ours, vistos, detector, frontera, via_modis=None, piso=None, pasadas=None, por_sensor=None,
                     aceptadas=frozenset()):
    """Recall y magnitud sobre las noches de MIROVA de UN detector (S172: por sensor, con la frontera de la vía).

    S185: `por_sensor` = {sensor: detector} (el `detector_por_sensor` de evaluacion_vigente) evalúa de una vez las noches
    de cada sensor con SU detector, en vez de las de un solo detector; `detector` queda sólo como etiqueta de salida
    (etiqueta_detector). Sirve para el bloque `plataformas.aparte` y para las magnitudes de la raíz de latest.json.

    S175: `piso` (noches_vrp_piso) saca de la magnitud las noches cuyo VRP de MIROVA es sólo un piso (decisión 9) y
    las cuenta en `magnitud_noches_vrp_piso`; `pasadas` = (pasadas_mirova, pasadas nuestras de nuestros_por_noche)
    agrega `recall_por_pasada`. Sin ellos, lo de siempre."""
    mir_d = {k: v for k, v in mir.items()
             if k[0] in VOLS and detector_de_noche(k[2], frontera, k[1], via_modis)
             == (por_sensor.get(k[1], detector) if por_sensor else detector)}
    recall = recall_por_sensor(mir_d, vistos, ours, SENSORS, set(VOLS), aceptadas)
    por_vol, por_vs, pasadas_vs, por_npix = (defaultdict(list) for _ in range(4))
    n_piso = defaultdict(int)
    for (vol, s, fecha), mvrp in mir_d.items():
        o = ours.get((vol, s, fecha))
        if not (o and o["dash"]) or mvrp <= 0:
            continue
        if piso and (vol, s, fecha) in piso:
            n_piso[f"{vol}|{s}"] += 1
            continue
        r_pc = max(o["dash"]) / mvrp
        por_vol[vol].append(r_pc)
        por_vs[f"{vol}|{s}"].append(max(o["pub"]) / mvrp)
        pasadas_vs[f"{vol}|{s}"].append(len(o["pub"]))
        # S124 — estratificación por conteo de píxeles. La mediana sola
        # promedia dos modos de falla OPUESTOS y los vuelve invisibles:
        # en régimen débil (1-2 px) sub-integramos y en campo difuso
        # (6+ px) sobre-integramos. Publicar los bins es lo que impide
        # que se vuelva a esconder. Agrupa los 11 volcanes: es señal de
        # deriva semana a semana, no medición del gap (para eso, el
        # script per-volcán de docs/S124_LA_PARIDAD_ESCONDE_UN_PROBLEMA.md).
        n = max(o["npix"]) if o["npix"] else 0
        por_npix["1px" if n == 1 else "2px" if n == 2 else "3-5px" if n <= 5 else "6+px"].append(r_pc)
    return {
        "detector": etiqueta_detector(por_sensor) if por_sensor else detector,
        "recall": recall,
        "magnitud_ratio_by_vol": {v: {"n_noches": len(r), "ratio_mediano": _mediana(r)}
                                  for v, r in sorted(por_vol.items())},
        # F3-06: la magnitud que el operador ve, por volcán Y sensor (calibraciones distintas), y cuántas
        # pasadas publican por noche, para separar «cuánto» de «cuántas» (el máximo de la noche sale de
        # menos candidatos cuando se publica en menos pasadas).
        "magnitud_publicada_by_vol_sensor": {
            k: {"n_noches": len(r), "ratio_mediano": _mediana(r),
                "pasadas_publicadas_por_noche": statistics.median(pasadas_vs[k])}
            for k, r in sorted(por_vs.items())},
        "magnitud_ratio_by_npix": {b: {"n_noches": len(r), "ratio_mediano": _mediana(r)}
                                   for b, r in sorted(por_npix.items()) if r},
        **({"magnitud_noches_vrp_piso": dict(sorted(n_piso.items()))} if piso is not None else {}),
        **({"recall_por_pasada": recall_por_pasada(mir_d, pasadas[0], pasadas[1], vistos, SENSORS, set(VOLS))}
           if pasadas is not None else {}),
    }


# --- S157 (tarea 1.35 del loop): estratos por cenit del sensor y por régimen, SIN veredicto ---
# POR QUÉ: en Nevados de Chillán la razón contra MIROVA cae con el cenit del sensor (VIIRS 0,64 a 0,72 a
# 20-22°, 0,41 a 0,46 a 49°, 0,12 a 0,35 a 67,6°, experiments/_s154_chillan/razon_por_cenit.py; atribución
# SIN ATRIBUIR). Un píxel oblicuo es más grande y más deformado, y el agregado por volcán y sensor promedia
# la curva: una semana con más pasadas de borde se lee como deriva del volcán (A90, A114). Y una ventana
# que cruza #535 (2026-08-28 23:00 UTC, A104) o la frontera de K mezcla tres regímenes. Todo esto son
# claves NUEVAS de latest.json, calculadas DESPUÉS del veredicto: no tocan flags, avisos ni claves de
# siempre (tests/test_auto_audit_cenit_s157.py lo fija contra el código previo).
CORTE_535 = "2026-08-28 23:00"   # A104: #535 apagó la máscara de nube de 260 K
# S173 (hallazgo 205, experiments/_s173_aud/f2/INFORME.md): "VIA_MODIS" va en la tupla porque regimen_de_pasada lo
# devuelve para una pasada MODIS de la vía; sin él, estratificar_magnitud caía con ValueError la primera noche en que
# la vía publicara MODIS con alerta de MIROVA, antes de escribir latest.json. Todo régimen nuevo de regimen_de_pasada
# entra aquí (lo fija tests/test_auto_audit_via_modis_s172.py).
REGIMENES = ("antes_535", "535_a_571", "571_a_K", "K", "VIA_MODIS", "VIA_V375", "VIA_V750")   # #571 = INICIO_REGIMEN_FALSAS (quitó el piso VRP)
TRAMOS_CENIT = ("z<30", "z30-50", "z50-60", "z>=60", "sin_cenit")   # orden de lectura, de nadir a borde


def tramo_cenit(z):
    """Tramo de cenit del banco de paridad (una sola implementación, A102); sin cenit, estrato aparte."""
    if z is None:
        return "sin_cenit"
    import banco_paridad as bp  # noqa: E402  (importa este módulo: se carga en runtime)
    return bp.zbin(z)


def regimen_de_pasada(dt, frontera, sensor=None, via_modis=None):
    """'antes_535', '535_a_571', '571_a_K' o 'K' según la hora UTC 'YYYY-MM-DD HH:MM' de la pasada.
    El corte de #571 es INICIO_REGIMEN_FALSAS, el mismo que recorta la ventana de falsas.
    S172: el detector de la vía para una pasada del sensor desde la frontera de su vía."""
    d = detector_de_noche(dt, frontera, sensor, via_modis)
    if d in VIA_POR_SENSOR.values():
        return d
    if detector_de_noche(dt, frontera) == "K":
        return "K"
    if dt[:16] < CORTE_535:
        return "antes_535"
    return "535_a_571" if dt[:10] < INICIO_REGIMEN_FALSAS else "571_a_K"


def _por_tramo(d):
    return sorted(d.items(), key=lambda kv: TRAMOS_CENIT.index(kv[0]))


def _resumen_razones(rs):
    """rs: pares (razón, misma pasada que MIROVA: True / False / None si no se conoce la hora de MIROVA)."""
    misma = [m for _, m in rs]
    return {"n_noches": len(rs), "ratio_mediano": _mediana([x for x, _ in rs]),
            "n_misma_pasada": None if any(m is None for m in misma) else sum(misma)}


def _misma_pasada(dt_nuestra, dt_mirova):
    """¿Nuestra pasada máxima y la de MIROVA son la misma, a ±TOL_PASADA_S (el pareo del banco)?
    Nuestra hora tiene resolución de minuto ('YYYY-MM-DD HH:MM'). None si no se conoce la de MIROVA."""
    if not dt_mirova:
        return None
    try:
        a = datetime.fromisoformat(dt_nuestra[:16])
        b = datetime.fromisoformat(dt_mirova[:19])
    except ValueError:
        return None
    return abs((a - b).total_seconds()) <= TOL_PASADA_S


def estratificar_magnitud(mir, ours, frontera, vigente, instantes_mirova=None, via_modis=None):
    """Magnitud publicada por volcán y sensor, por tramo de cenit (detector vigente, la misma población
    que `magnitud_publicada_by_vol_sensor`) y por régimen (todas las noches de la ventana, cada una con
    los records de su detector), con el cenit dentro de cada régimen.

    La razón de una noche es max(pub) / MIROVA, así que su cenit y su régimen son los de la pasada que
    publica ese máximo: la de otra pasada no entra al número.

    OJO, A116: el tramo NO es «la razón a ese cenit» pareada por pasada como la curva de S154
    (experiments/_s154_chillan/razon_por_cenit.py). Divide NUESTRO máximo de la noche por el máximo de
    MIROVA de la noche, y el cenit es sólo el de nuestra pasada: la de MIROVA puede ser otra, con otro
    cenit (verificador de S157: en las noches K pasa en 35 de 98 noches VIIRS 375 y 4 de 22 VIIRS 750).
    Por eso cada celda lleva `n_misma_pasada`, las noches en que las dos pasadas coinciden a ±120 s
    (`instantes_mirova`: hora de la alerta máxima de MIROVA por noche; sin ella el conteo queda None).
    """
    cen = defaultdict(lambda: defaultdict(list))
    reg = defaultdict(lambda: defaultdict(list))
    reg_cen = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for (vol, s, fecha), mvrp in mir.items():
        if vol not in VOLS:
            continue
        o = ours.get((vol, s, fecha))
        if not (o and o["dash"]) or mvrp <= 0:
            continue
        i = max(range(len(o["pub"])), key=lambda j: o["pub"][j])
        tramo = tramo_cenit(o["z_pub"][i])
        razon = (o["pub"][i] / mvrp,
                 _misma_pasada(o["dt_pub"][i], (instantes_mirova or {}).get((vol, s, fecha))))
        k, rg = f"{vol}|{s}", regimen_de_pasada(o["dt_pub"][i], frontera, s, via_modis)
        if detector_de_noche(fecha, frontera, s, via_modis) == detector_vigente_de(s, vigente, via_modis):
            cen[k][tramo].append(razon)
        reg[k][rg].append(razon)
        reg_cen[k][rg][tramo].append(razon)
    por_cenit = {k: {t: _resumen_razones(r) for t, r in _por_tramo(d)} for k, d in sorted(cen.items())}
    por_regimen = {k: {rg: {**_resumen_razones(r),
                            "por_cenit": {t: _resumen_razones(x) for t, x in _por_tramo(reg_cen[k][rg])}}
                       for rg, r in sorted(d.items(), key=lambda kv: REGIMENES.index(kv[0]))}
                   for k, d in sorted(reg.items())}
    return {"por_cenit": por_cenit, "por_regimen": por_regimen}


def falsas_por_cenit(recs, frontera, vigente, via_modis=None, via=None):
    """Falsas publicaciones en negativos limpios del detector vigente, por sensor y tramo de cenit."""
    out = {}
    for s in SENSORS:
        zb = defaultdict(list)
        for r in recs:
            if r["b"] == s and _detector_banco(r, frontera, via) == detector_vigente_de(s, vigente, via_modis):
                zb[tramo_cenit(r.get("z"))].append(r)
        out[s] = {t: _pct_falsas(v) for t, v in _por_tramo(zb) if any(x["lab"] == "neg_limpio" for x in v)}
    return out


def agregar_estratos(out, mir, ours, frontera, vigente, recs_falsas, instantes_mirova=None, via_modis=None,
                     via=None):
    """Agrega a `out` las claves de S157. Sólo agrega: no reemplaza ni borra ninguna clave existente."""
    est = estratificar_magnitud(mir, ours, frontera, vigente, instantes_mirova, via_modis=via_modis)
    out["magnitud_publicada_by_vol_sensor_cenit"] = est["por_cenit"]
    out["magnitud_publicada_by_vol_sensor_regimen"] = est["por_regimen"]
    falsas = out.get("falsas_publicaciones")
    if isinstance(falsas, dict) and "error" not in falsas and recs_falsas is not None:
        falsas["por_cenit"] = falsas_por_cenit(recs_falsas, frontera, vigente, via_modis=via_modis, via=via)


def _luz(latlon, fecha):
    """'dia' si el Sol está sobre el horizonte del volcán. Sin coordenadas o con fecha ilegible, 'noche' (donde se contaba)."""
    try:
        dt = datetime.fromisoformat((fecha or "")[:19].strip()).replace(tzinfo=timezone.utc)
    except ValueError:
        return "noche"
    return "dia" if latlon and _solar_elevation(latlon[0], latlon[1], dt) > 0 else "noche"


def recall_por_luz(alertas, records_por_volcan, coords, win, frontera, via_modis, desde_plat, vigente):
    """{'noche': recall_por_sensor, 'dia': recall_por_sensor}: la cuenta de siempre, hecha aparte con las alertas y los
    records de cada luz, del detector vigente de cada sensor y con sus propias pérdidas aceptadas.

    POR QUÉ (S238, R16FAD-104 de la ronda 16 de Codex, aprobado por Nicolás el 2026-12-25): de día el Sol reflejado obliga a un
    umbral mucho más alto que de noche; son dos problemas físicos. Por fecha UTC un acierto de noche tapaba la alerta diurna
    perdida, y las pérdidas de día podían sacar de banda a la noche. RECALL_MIN es de la noche (se calibró en S119, cuando
    no se procesaba el día) y juzga la noche; el día por fecha sólo informa, y lo juzga aviso_recall_dia por pasada."""
    out = {}
    for z in LUCES:
        al = [a for a in alertas if _luz(coords.get(a["volcano"]), a["fecha_utc"]) == z]
        recs = {v: [r for r in rs if _luz(coords.get(v), r.get("datetime_utc")) == z] for v, rs in records_por_volcan.items()}
        mir, _ = partir_por_plataformas(noches_mirova(al, coords, win)[0], desde_plat)
        mir = {k: v for k, v in mir.items()
               if detector_de_noche(k[2], frontera, k[1], via_modis) == detector_vigente_de(k[1], vigente, via_modis)}
        n = nuestros_por_noche(recs, win, frontera, via_modis=via_modis)
        try:
            aceptadas = noches_aceptadas(al, coords, win)
        except Exception as e:  # noqa: BLE001  (igual que en main: sin descuento sale un aviso de más, no una semana sin auditar)
            aceptadas = frozenset()
            print(f"::warning::no se pudieron descontar las pérdidas aceptadas de {z}: {type(e).__name__}: {str(e)[:200]}")
        out[z] = recall_por_sensor(mir, n["vistos"], n["ours"], SENSORS, set(VOLS), aceptadas)
    return out


def recall_que_decide(ev):
    """El recall que juzga la banda: el de noche (S238) o, si no se pudo calcular por luz, el de siempre."""
    return (ev.get("recall_por_luz") or {}).get("noche") or ev["recall"]


def evaluacion_vigente(por_detector, vigente, via_modis=None):
    """S172: la evaluación que decide los flags. Sin la vía, la del vigente tal cual (lo de S156). Con la vía, cada sensor
    toma la de su detector (recall y magnitud publicada; `detector_por_sensor` dice de quién es cada uno). Las magnitudes
    por volcán y por conteo de píxeles quedan del vigente: informan, no deciden (S185: main() las rehace con
    `magnitud_ratio_vigente`, cada sensor con su detector; acá siguen siendo las del bloque del vigente).
    S185: si la vía cubre los tres sensores no hay bloque `por_detector[vigente]` (K sin noches, lo omite main()): la base
    de la copia es la de cualquier detector de la vía y `detector` lleva la etiqueta de todos."""
    fr = _fronteras(via_modis)
    if not fr:
        return por_detector[vigente]
    ev_k = por_detector[vigente] if vigente in por_detector else por_detector[VIA_POR_SENSOR[next(iter(fr))]]

    def de(s):
        return por_detector[VIA_POR_SENSOR[s]] if s in fr else ev_k

    def por_clave(campo, ev_de):
        """Las entradas 'volcán|sensor' de `campo`, cada una tomada de la evaluación de su sensor."""
        return dict(sorted((k, v) for s in SENSORS for k, v in ev_de(s)[campo].items() if k.endswith("|" + s)))
    ev = dict(ev_k)
    ev["detector_por_sensor"] = {s: detector_vigente_de(s, vigente, via_modis) for s in SENSORS}
    ev["detector"] = etiqueta_detector(ev["detector_por_sensor"])
    ev["recall"] = {s: de(s)["recall"][s] for s in SENSORS}
    ev["magnitud_publicada_by_vol_sensor"] = por_clave("magnitud_publicada_by_vol_sensor", de)
    if all("magnitud_noches_vrp_piso" in de(s) for s in SENSORS):
        ev["magnitud_noches_vrp_piso"] = por_clave("magnitud_noches_vrp_piso", de)
    if all("recall_por_pasada" in de(s) for s in SENSORS):
        # S175: el recall por pasada sigue al por noche: cada sensor con su detector.
        ev["recall_por_pasada"] = {
            "por_sensor": {s: de(s)["recall_por_pasada"]["por_sensor"][s] for s in SENSORS},
            "por_volcan_sensor": por_clave("por_volcan_sensor", lambda s: de(s)["recall_por_pasada"])}
    return ev


def magnitud_ratio_vigente(mir, ours, vistos, vigente, frontera, via_modis, piso, ev):
    """S185: `magnitud_ratio_by_vol` y `magnitud_ratio_by_npix` del detector vigente de cada sensor.

    POR QUÉ: evaluacion_vigente las copiaba del bloque del vigente global (K). Con la vía en los tres sensores ese
    bloque no tiene noches y la raíz de latest.json las publicaba vacías ({}), que se lee como «sin dato» aunque
    por_detector.VIA_* las tengan. Informan, no deciden flags (flags_de_evaluacion no las lee)."""
    e = evaluar_detector(mir, ours, vistos, vigente, frontera, via_modis=via_modis, piso=piso,
                         por_sensor=ev["detector_por_sensor"])
    return e["magnitud_ratio_by_vol"], e["magnitud_ratio_by_npix"]


def flags_de_evaluacion(ev):
    """Flags de recall (cráter, bandas de S119) y de magnitud PUBLICADA por volcán y sensor.

    El recall sigue juzgando «cráter» porque RECALL_MIN se calibró sobre cráter (S119) y no hay bandas
    para publicación (A115: no inventar un umbral). La publicación la protege la lista nominal de
    alertas protegidas (flags_protegidas)."""
    flags = []
    recall, de_noche = recall_que_decide(ev), bool(ev.get("recall_por_luz"))
    for s in SENSORS:
        r = recall[s]
        # S238: la banda juzga sin las pérdidas aceptadas. El mínimo se mira ANTES de descontar: si no, aceptar una noche
        # dejaría 14 y callaría una pérdida nueva.
        k = r.get("noches_descontadas", 0)
        pct = r["recall_crater_sin_aceptadas_pct"] if k else r["recall_crater_pct"]
        if r["n_noches"] >= MIN_N_RECALL and pct is not None and pct < RECALL_MIN[s]:
            det = (ev.get("detector_por_sensor") or {}).get(s, ev["detector"])
            m = r["n_noches"] - k
            cuenta = f"de noche, {round(pct * m / 100)} de {m} noches" if de_noche else f"n={m}"
            flags.append(f"recall {s} {pct}% < banda {RECALL_MIN[s]}% ({cuenta}, detector {det}"
                         + (f"; {_txt_descuento(k)}" if de_noche else f"; {texto_descontadas(k)}" if k else "") + ")")
    for k, m in ev["magnitud_publicada_by_vol_sensor"].items():
        vol, s = k.split("|")
        v = evaluar_ratio_mediano(vol, m["ratio_mediano"], m["n_noches"], sensor=s)
        if v:
            flags.append(v)
    return flags


def alertas_protegidas(filas, recs_banco, win, frontera, diurna=None, via_modis=None, via=None):
    """Cada pasada nocturna de la ventana con una alerta protegida de MIROVA (lectura A: alerta del
    scraper de 1 MW o más, `clase_mirova.alerta_protegida`) y qué hizo el tablero con ella.

    POR QUÉ (F3-04 de AUDIT_S155): el criterio de victoria de la réplica no acepta perder ninguna, y el
    audit no lo miraba: dos protegidas MODIS de Chillán (2026-10-12 07:20, 2,18 MW; 2026-10-15 01:05,
    1,72 MW) se perdieron sin aviso, y la banda de recall MODIS no puede dispararse desde el 2026-08-03
    porque ninguna ventana junta 15 noches. Con n chico una sola pérdida es el dato: lista, no tasa.

    estado: `publicada` (algún record nuestro a ±120 s la publica, predicado del tablero con node),
    `sin_publicar` (hay record y no publica) o `sin_record` (no miramos: no es «no vimos», S150).

    S175 (decisión 9 de docs/AUDIT_S175.md): en MODIS y VIIRS 750 la fila del OCR no cuenta si la tabla tiene la
    pasada (`clase_mirova.tabla_sobre_ocr`), y si sólo hay OCR su VRP es un piso: la protegida lleva
    `vrp_mirova_hasta_mw` (v + 1, exclusivo). Como el corte es 1 MW, el piso no cambia qué es protegida. La regla
    de la tabla sí puede cambiarlo (una tabla sin alerta le quita la protección al OCR): decidido en
    `clase_mirova.tabla_sobre_ocr` (VPR957-01) y contado en `ocr_descartadas_por_tabla` de latest.json.
    """
    filas = cm.tabla_sobre_ocr(filas)
    if diurna is None:
        coords = _coords_por_volcan()

        def diurna(b, vol, dt):
            ll = coords.get(vol)
            return bool(ll) and es_pasada_diurna_descartada(b, ll[0], ll[1], dt)
    prot, techo, instante, fuentes = {}, {}, {}, defaultdict(set)
    for f in filas:
        if not cm.alerta_protegida(f) or not (win[0] <= f["fecha_utc"][:10] <= win[1]):
            continue
        try:
            dt = datetime.fromisoformat(f["fecha_utc"][:19]).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if diurna(f["sensor_bucket"], f["volcano"], dt):
            continue
        k = cm.clave_pasada(f)
        prot[k] = max(prot.get(k, 0.0), f["vrp_mw"])
        techo[k] = max(techo.get(k, 0.0), cm.techo_vrp(f))
        instante.setdefault(k, dt)
        fuentes[k].add(f.get("source"))
    por_vb = defaultdict(list)
    for r in recs_banco:
        por_vb[(r["vol"], r["b"])].append(r)
    lista = []
    for k in sorted(prot, key=lambda x: (x[2], x[0], x[1])):
        vol, b, minuto = k
        dt = instante[k]
        cand = [r for r in por_vb.get((vol, b), []) if abs((r["dt"] - dt).total_seconds()) <= TOL_PASADA_S]
        estado = ("sin_record" if not cand else "publicada" if any(r["pub"] for r in cand) else "sin_publicar")
        otras = [r for b2 in SENSORS for r in por_vb.get((vol, b2), [])
                 if r["noche"] == minuto[:10] and not any(r is c for c in cand)]
        lista.append({"volcano": vol, "sensor": b, "fecha_utc": minuto, "vrp_mirova_mw": round(prot[k], 3),
                      "detector": detector_de_noche(minuto, frontera, b, via_modis), "estado": estado,
                      "detector_records": sorted({_detector_banco(r, frontera, via) for r in cand}),
                      "noche_publicada_otra_pasada": any(r["pub"] for r in otras),
                      "referencia_sospechosa": (fuentes[k] == {"OCR"} and minuto[:10] < HITO_OCR_SUOMI_NPP
                                                and any("VIIRS" in (r.get("sensor") or "") for r in cand)),
                      "perdida_aceptada": perdida_aceptada_vigente(k, prot[k]),
                      **({"vrp_mirova_hasta_mw": round(techo[k], 3)} if techo[k] > prot[k] + 1e-9 else {})})
    return lista


# A119: antes de este hito, en las filas SÓLO OCR de VIIRS la distancia y la clase pueden ser de OTRA
# pasada (el VRP sí es de la suya). Una protegida que descansa sólo en una de esas filas sigue siendo
# protegida por su VRP, pero el flag lo dice: dos de las cinco del 2026-10-19 (Tupungatito 28 y 29 de
# septiembre) eran así, con nuestros cúmulos a 21,6 y 9,4 km (verificador de S156). El hito vive en
# scripts/calidad_referencia_mirova.py, no copiado acá.
# S185: el defecto es del OCR de Mirova-v1 (la imagen de otra pasada, la «Last Update» no coincide), no de una
# plataforma: el guard mira que nuestro record de la pasada sea de cualquier VIIRS (el OCR no trae satélite), no sólo
# Suomi NPP. Láscar VIIRS 375 2026-10-01 05:18 era NOAA-21 (cenit del OCR 32,0 contra 32,36 del record nuestro) y mostraba
# el mismo patrón (fila sólo OCR, procesada 8 h 43 min después, misma Y que la fila de otra pasada). La fecha de corte es
# la de la pasada y sigue siendo la del hito de Suomi NPP (único canal OCR medido); el nombre HITO_OCR_SUOMI_NPP se conserva.
def _hito_ocr_suomi_npp():
    try:
        from calidad_referencia_mirova import HITOS  # noqa: E402
    except ImportError:
        from scripts.calidad_referencia_mirova import HITOS  # noqa: E402
    return next(f for f, canal, quien, _ in HITOS if canal == "ocr" and "Suomi" in quien)


HITO_OCR_SUOMI_NPP = _hito_ocr_suomi_npp()

# S166 (issue #915): pérdidas de alerta protegida ya decididas, que no vuelven a levantar flag cada semana.
# POR QUÉ: una alerta protegida de MIROVA que no publicamos y que Nicolás ya decidió no perseguir (por ejemplo, PCC
# VIIRS 750 2026-10-10 05:54, el lacolito de Cordón Caulle, FN de VIIRS 750 publicado en VIIRS 375 en la misma pasada,
# #865 y PR #881) reaparecía en cada audit (#915). La clave es exacta (volcán, sensor, minuto de clave_pasada): ninguna
# otra pasada, ni otro sensor, ni otro día, queda aceptada. Se sigue informando, como aceptada, en `informado_aparte`.
# Agregar una pasada es una decisión de Nicolás con su issue, no un ajuste del audit.
# S217: el registro ya no se escribe aquí. Es la unión de las pasadas juzgadas de las vigilancias (un JSON por
# vigilancia, scripts/perdidas_aceptadas.py), donde cada decisión lleva quién, cuándo, evidencia y `motivo_audit`. Hasta
# S216 eran dos listas (aquí y en los JSON) y Chillán hubo que escribirlo dos veces (#1216, #1232); en S207 una anotación
# llegó a la guardia y no aquí (#1162). Al unir, las dos daban las mismas 6 pasadas con el mismo VRP. Las pasadas que
# antes vivían aquí, con su historia (S166 PCC, S197 Chaitén #1106, S207 Chillán #1162, S208 Chillán #1166, S216
# Chillán #1216 y #1232): `git log -S PERDIDAS_ACEPTADAS -- scripts/auto_audit_weekly.py`.
# Tests: tests/test_auto_audit_referencia_s166.py, tests/test_perdidas_aceptadas_fuente_unica_s217.py.
# S210 (auditoría de Codex, R8FU-106 y R10FX-105; acta de la ronda 10, decisión 1). POR QUÉ el VRP aceptado: MIROVA
# relee sus pasadas, y una pérdida aceptada con 1 MW que vuelve con 50 MW ya no es lo que se aceptó; con la clave sola
# seguía «aparte» para siempre. Cada pérdida aceptada guarda el VRP de MIROVA que se aceptó (`vrp_mirova_mw` de su
# juzgada, el de su decisión, que cubre el máximo de sus filas) y deja de ser aparte si hoy supera ese valor. Prueba:
# tests/test_r8fu106_juzgadas_caducan_s210.py.
# S217 (verificador de #1269): esta línea corre al importar el módulo, y lo importan las tres vigilancias; por eso la
# lectura nunca lanza. Lo que no puede aceptar (archivo ausente o ilegible, entrada mal escrita) no lo acepta, y una
# pasada en dos archivos que discrepan se acepta con el VRP menor; cada caso deja un aviso que main() imprime.
PERDIDAS_ACEPTADAS, PERDIDAS_ACEPTADAS_VRP, AVISOS_PERDIDAS_ACEPTADAS = pa.aceptadas_con_avisos()


def perdida_aceptada_vigente(k, vrp_hoy) -> bool:
    """¿La pasada `k` (volcán, sensor, minuto) sigue siendo una pérdida aceptada con el VRP de MIROVA de hoy?"""
    if k not in PERDIDAS_ACEPTADAS:
        return False
    aceptado = PERDIDAS_ACEPTADAS_VRP.get(k)
    return aceptado is None or vrp_hoy is None or vrp_hoy <= aceptado + 1e-6


def _de_vigente(p, vigente, via_modis=None):
    """S172: la protegida es del detector que decide en su sensor (VIA_MODIS en MODIS desde la vía)."""
    return p["detector"] == detector_vigente_de(p["sensor"], vigente, via_modis)


def avisos_protegidas_sin_record(lista, vigente, via_modis=None):
    """S160 (V3-01 de docs/AUDIT_S160.md): protegidas de MIROVA en pasadas de las que no tenemos record.

    POR QUÉ: cuando una plataforma se calla (Suomi NPP cesa el 2026-11-02) las otras siguen dando datos ese
    día, así que la guarda de cobertura por días no se entera. S150 separó `sin_record` de `sin_publicar`
    porque «no miramos» no es «no vimos»: por eso va como aviso de cobertura (veredicto DEGRADADO), no como
    flag de pérdida de detección. Test: tests/test_auto_audit_protegida_sin_record_s160.py."""
    return [f"alerta protegida sin record nuestro: {p['volcano']} {p['sensor']} {p['fecha_utc']} UTC, "
            f"MIROVA {_vrp_txt(p)} (no miramos esa pasada: plataforma callada o gránulo perdido)"
            for p in lista if _de_vigente(p, vigente, via_modis) and p["estado"] == "sin_record"]


def _vrp_txt(p):
    """S175: el VRP de MIROVA de una protegida; si es el truncado del OCR, el intervalo donde está el real."""
    if p.get("vrp_mirova_hasta_mw") is None:
        return f"{p['vrp_mirova_mw']} MW"
    return (f"{p['vrp_mirova_mw']} a {p['vrp_mirova_hasta_mw']} MW (sólo OCR, truncado a entero por MIROVA en "
            f"{p['sensor']}; la tabla no tiene la pasada)")


def _noche_txt(p):
    return ("la noche sí se publicó en otra pasada" if p["noche_publicada_otra_pasada"]
            else "ninguna otra pasada de esa noche se publicó")


def _es_aparte(p):
    """S166: protegida que no decide el veredicto (referencia sospechosa A119 o pérdida aceptada)."""
    return bool(p.get("referencia_sospechosa") or p.get("perdida_aceptada"))


def flags_protegidas(lista, vigente, via_modis=None):
    """Una línea por protegida sin publicar del detector vigente. S166: las de `_es_aparte` no son flag,
    van a `protegidas_aparte` (tests/test_auto_audit_referencia_s166.py)."""
    out = []
    for p in lista:
        if not _de_vigente(p, vigente, via_modis) or p["estado"] != "sin_publicar" or _es_aparte(p):
            continue
        out.append(f"alerta protegida sin publicar: {p['volcano']} {p['sensor']} {p['fecha_utc']} UTC, "
                   f"MIROVA {_vrp_txt(p)} (detector {p['detector']}; {_noche_txt(p)})")
    return out


def protegidas_aparte(lista, vigente, via_modis=None):
    """S166 (issue #915): protegidas sin publicar del detector vigente que se informan SIN flag.

    POR QUÉ: (1) con `referencia_sospechosa` la fila es sólo OCR de VIIRS anterior al hito A119 y su
    distancia y clase pueden ser de otra pasada: en #915 las dos de Tupungatito (28 y 29 de septiembre) eran
    objetos lejanos que nosotros vemos y clasificamos `far`, no el cráter. La protegida sigue protegida por su
    VRP, pero no hay cómo saber si es una alerta de cráter. (2) La pérdida aceptada ya está decidida
    (PERDIDAS_ACEPTADAS). Las dos quedan a la vista en latest.json y en el cuerpo del issue, sin cambiar el
    veredicto. Nada se borra de la referencia."""
    out = []
    for p in lista:
        if not _de_vigente(p, vigente, via_modis) or p["estado"] != "sin_publicar" or not _es_aparte(p):
            continue
        k = (p["volcano"], p["sensor"], p["fecha_utc"])
        motivo = (f"pérdida aceptada: {PERDIDAS_ACEPTADAS[k]}" if p.get("perdida_aceptada") else
                  f"referencia sospechosa: sólo OCR de VIIRS antes del {HITO_OCR_SUOMI_NPP}, la distancia "
                  "y la clase pueden ser de otra pasada (A119)")
        out.append(f"protegida sin publicar, sin flag: {p['volcano']} {p['sensor']} {p['fecha_utc']} UTC, "
                   f"MIROVA {_vrp_txt(p)} (detector {p['detector']}; {_noche_txt(p)}; {motivo})")
    return out


def linea_historial(out, cobertura_pct, gt_stale_dias):
    """Linea de `history.jsonl`: lo unico que se conserva semana a semana (latest.json se sobrescribe).

    POR QUE lleva la publicacion en negativos limpios (S153, adopcion de K, REGLA_ADOPCION.md §4.8):
    con K la de VIIRS 375 cae de 85 a 88 % a 2,5 a 3,7 % (experiments/_s153_fk_v2/, seccion 9 de los
    logs), y la sombra del §4.9 investiga si sube por sobre lo medido en el A/B. Sin la serie no hay
    contra que comparar. Sin alarma (decision S140): no agrega flags ni toca el veredicto. Si el banco
    no corrio, el valor queda en None y `falsas_error` lo dice, en vez de un cero que se leeria como
    "no publica en ningun negativo".
    """
    # S156: desde esta línea, recall y falsas son SÓLO del detector vigente y la clave `detector` dice
    # cuál, con su frontera de datos y la regla D-9 usada. Las líneas anteriores no la traen: eran la
    # mezcla de C0 y K (F3-02), y no se comparan con las nuevas.
    falsas = out.get("falsas_publicaciones") or {}
    por_sensor = falsas.get("por_sensor") or {}
    # S238: sólo en las semanas con descuento, para que un recall bajo la banda sin aviso se explique solo.
    decide = recall_que_decide(out)   # las que descontó la banda, que juzga la noche
    descontadas = {s: decide[s]["noches_descontadas"] for s in SENSORS if decide[s].get("noches_descontadas")}
    return {**({"noches_descontadas": descontadas} if descontadas else {}), "date": out["generated_utc"][:10], "verdict": out["verdict"],
            "detector": out.get("detector"),
            # S161: una línea con VIIRS juzgado desde un cese no se compara con una sin ese recorte.
            "plataformas_juzga_desde": (out.get("plataformas") or {}).get("juzga_desde"),
            "cobertura_pct": cobertura_pct, "gt_stale_dias": gt_stale_dias,
            "recall": {s: out["recall"][s]["recall_crater_pct"] for s in SENSORS},
            "recall_por_luz": {z: {s: r[s]["recall_crater_pct"] for s in SENSORS}   # S238
                               for z, r in (out.get("recall_por_luz") or {}).items()},
            "sin_juzgar": [_corto_sin_juzgar(x) for x in out.get("sin_juzgar") or []],   # S238
            "recall_dia": {s: ((out.get("recall_dia") or {}).get("por_sensor") or {}).get(s, {}).get("recall_pct") for s in SENSORS},
            # S175: el recall por pasada, al lado (None en las líneas de un audit que no lo calculaba).
            "recall_por_pasada": {s: ((out.get("recall_por_pasada") or {}).get("por_sensor") or {}).get(s, {})
                                  .get("recall_pasada_pct") for s in SENSORS},
            # S237: pérdidas nocturnas contra la tabla sola, lo que decide el aviso por pasada (None si no se calculó).
            "perdidas_tabla_noche": {s: (((out.get("paridad_tabla_noche") or {}).get("por_sensor") or {}).get(s) or {})
                                     .get("perdidas") for s in SENSORS},
            "n_flags": len(out["flags"]),
            "falsas_pub_pct": {s: (por_sensor.get(s) or {}).get("falsas_pub_pct") for s in SENSORS},
            "n_neg_limpio": {s: (por_sensor.get(s) or {}).get("n_neg_limpio") for s in SENSORS},
            "falsas_error": "error" in falsas}


def main():
    # S217: avisos del registro de pérdidas aceptadas (scripts/perdidas_aceptadas.py), visibles en el resumen de Actions.
    for aviso in AVISOS_PERDIDAS_ACEPTADAS:
        print(f"::warning::registro de pérdidas aceptadas: {aviso}", flush=True)
    today = datetime.now(timezone.utc).date()
    win = ((today - timedelta(days=WINDOW_DAYS)).isoformat(), today.isoformat())
    frontera = leer_frontera_k()
    vigente = detector_vigente(frontera)

    # 1. MIROVA (loader canónico, CONS ∪ OCR ∪ filas perdidas): noches ALERTA por (vol, bucket, fecha).
    #    S156: con la regla D-9 decidida (SN) y, aparte, con la original, que sólo se informa.
    alertas = alertas_mirova()
    coords = _coords_por_volcan()
    filas_ref = cargar_filas_referencia()
    # S175 (decisión 9): en MODIS y VIIRS 750, si la tabla tiene la pasada, la fila del OCR (VRP truncado) no se usa.
    # S177 (decision 1 de #957): cuantas filas descarta esa regla en la ventana, para que el caso «tabla sin alerta» no
    # pase en silencio. Se cuenta antes de filtrar y no entra a flags: informa.
    ocr_descartadas = cm.contar_ocr_descartadas([f for f in alertas if win[0] <= (f.get("fecha_utc") or "")[:10] <= win[1]],
                                                tabla=(filas_ref or []) + alertas)
    alertas = cm.tabla_sobre_ocr(alertas, tabla=(filas_ref or []) + alertas)
    alertas_d9 = aplicar_d9(alertas, REGLA_MINIMAS, filas_ref)
    techo_mir = {}
    mir, inst_mir, n_diurnas_excluidas = noches_mirova_con_instante(alertas_d9, coords, win, techo=techo_mir)
    piso = noches_vrp_piso(mir, techo_mir)
    pas_mir = pasadas_mirova(alertas_d9, coords, win)   # S175: recall por pasada
    # S175 (VPR957-03): `recall_regla_original` quiere decir «sin D-9», no «como antes de S175»: estas `alertas` ya
    # pasaron por tabla_sobre_ocr, así que el control lleva la regla de la tabla (hoy no mueve ninguna noche).
    mir_original, _ = noches_mirova(alertas, coords, win)
    # S161: cada sensor se juzga desde el último cese de plataforma ya cumplido; lo anterior va aparte.
    ceses, error_ceses = leer_ceses()
    desde_plat = juzga_desde(ceses, today)
    mir, mir_aparte = partir_por_plataformas(mir, desde_plat)
    mir_original, _ = partir_por_plataformas(mir_original, desde_plat)

    # 2. Nuestros records + integridad (la integridad mira TODO el archivo, no sólo la ventana)
    records_por_volcan, integrity = cargar_records()
    # S172: las fronteras de la vía salen de los datos (S176: una por sensor); sin records de la vía, vacío y nada cambia.
    # S193 (F11-V301): si la vía de un sensor está apagada en producción, queda en su tramo y ese sensor vuelve al vigente.
    via_modis = fronteras_via(records_por_volcan, encendidos_de_produccion())
    abiertas = _fronteras(via_modis)
    via = claves_via(records_por_volcan) if via_modis else None
    nuestros = nuestros_por_noche(records_por_volcan, win, frontera, via_modis=via_modis)
    ours, vistos = nuestros["ours"], nuestros["vistos"]
    pasadas = (pas_mir, nuestros["pasadas"])

    # 3. Recall y magnitud, un detector a la vez. Sólo el vigente decide flags (S172: en MODIS, la vía).
    dets_via = tuple(d for s, d in VIA_POR_SENSOR.items() if s in abiertas)
    dets = ("C0", "K") + dets_via
    # S238: la banda de recall no cuenta lo ya aceptado. Si no se puede calcular (p. ej. una fecha ilegible en la tabla), no se
    # descuenta nada: sale algún aviso de más y la semana no se queda sin auditoría.
    try:
        aceptadas = noches_aceptadas(alertas_d9, coords, win)
    except Exception as e:  # noqa: BLE001
        aceptadas = frozenset()
        print(f"::warning::no se pudieron descontar las pérdidas aceptadas: {type(e).__name__}: {str(e)[:200]}")
    por_detector = {det: evaluar_detector(mir, ours, vistos, det, frontera, via_modis=via_modis, piso=piso, aceptadas=aceptadas,
                                          pasadas=pasadas) for det in dets
                    if (det == vigente and any(s not in abiertas for s in SENSORS)) or det in dets_via
                    or any(detector_de_noche(k[2], frontera, k[1], via_modis) == det for k in mir)}
    ev = evaluacion_vigente(por_detector, vigente, via_modis)
    if abiertas:
        ev["magnitud_ratio_by_vol"], ev["magnitud_ratio_by_npix"] = magnitud_ratio_vigente(
            mir, ours, vistos, vigente, frontera, via_modis, piso, ev)
    recall_original = recall_por_sensor(
        {k: v for k, v in mir_original.items()
         if detector_de_noche(k[2], frontera, k[1], via_modis) == detector_vigente_de(k[1], vigente, via_modis)},
        vistos, ours, SENSORS, set(VOLS))

    # S238: noche y día aparte. Si la cuenta se cae, decide la de siempre y el veredicto queda DEGRADADO.
    # `ev` puede ser el mismo objeto de por_detector (sin la vía): se copia para no colarle la clave.
    ev, error_luz = dict(ev), None
    try:
        ev["recall_por_luz"] = recall_por_luz(alertas_d9, records_por_volcan, coords, win, frontera, via_modis, desde_plat, vigente)
    except Exception as e:  # noqa: BLE001
        ev["recall_por_luz"], error_luz = None, f"{type(e).__name__}: {str(e)[:200]}"

    # 4. Flags contra bandas
    flags = flags_de_evaluacion(ev)
    sin_juzgar = sensores_sin_juzgar(recall_que_decide(ev), desde_plat, ceses, mir_aparte, via_modis=via_modis,
                                     de_noche=bool(ev["recall_por_luz"]))
    if integrity["parse_errors"]:
        flags.append(f"integridad: {len(integrity['parse_errors'])} JSON con parse error")
    if integrity["duplicates_total"]:
        flags.append(f"integridad: {integrity['duplicates_total']} records duplicados (datetime,sensor)")

    avisos_detector = []
    n_k_en_c0 = nuestros["fuera_de_detector"].get("K en noche C0")
    if n_k_en_c0 and frontera is None:
        avisos_detector.append(
            f"no se leyó DATOS_K_DESDE_UTC de frontend/cambio_detector.js y hay {n_k_en_c0} records de K: "
            "todas las noches se están evaluando como C0 y K queda fuera del veredicto")
    elif n_k_en_c0:
        avisos_detector.append(
            f"{n_k_en_c0} records de K con fecha anterior a la frontera {frontera}: si el histórico con K ya "
            "se aplicó, mover DATOS_K_DESDE_UTC en frontend/cambio_detector.js (esas noches se están "
            "evaluando con C0)")

    # 5. Banco de paridad (predicado del tablero con node): alertas protegidas y falsas publicaciones.
    #    Si no corre, las protegidas quedan sin evaluar y eso SÍ degrada el veredicto: el criterio de
    #    victoria de la réplica no puede darse por cumplido sin mirarlo.
    banco, protegidas, error_banco = None, None, None
    try:
        banco = banco_ventana(win)
        protegidas = alertas_protegidas(banco[1], banco[0], win, frontera, via_modis=via_modis, via=via)
        flags.extend(flags_protegidas(protegidas, vigente, via_modis))
    except Exception as e:  # noqa: BLE001
        error_banco = f"{type(e).__name__}: {str(e)[:300]}"
    # S156 (verificador, mutación «sin sha en el banco»): si el banco perdiera la marca de detector, las
    # falsas de K quedarían con n 0 y valor None sin que nada lo dijera.
    n_k_nuestros = nuestros["n_records_por_detector"].get("K", 0)
    if banco is not None and n_k_nuestros and not any(r.get("sha") for r in banco[0]):
        avisos_detector.append(f"el banco de paridad no trae la marca de detector (sha) y hay {n_k_nuestros} "
                               "records de K en la ventana: las falsas por detector no se pueden separar")

    # S237: aviso por pérdidas pasada a pasada, tabla sola, de noche. Si la cuenta se cae, el veredicto no puede ser verde.
    def _del_vigente(vol, b, fecha):
        return detector_de_noche(fecha, frontera, b, via_modis) == detector_vigente_de(b, vigente, via_modis)
    try:
        tabla_noche, flags_tabla, avisos_tabla = aviso_tabla_noche(alertas_d9, nuestros["pasadas_pub"], coords, win,
                                                                   lectura_tabla(win), incluir=_del_vigente)
        flags.extend(flags_tabla)
    except Exception as e:  # noqa: BLE001
        tabla_noche = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
        avisos_tabla = [f"no se pudo calcular la paridad pasada a pasada contra la tabla: {tabla_noche['error']}"]

    # S238: el día decide con su límite, desde el último cese de cada sensor. Si la cuenta se cae, no puede salir verde.
    try:
        recall_dia, flags_dia, avisos_dia = aviso_recall_dia(
            alertas_d9, nuestros["pasadas_pub"], coords, win,
            incluir=lambda v, b, f: _del_vigente(v, b, f) and not es_aparte(b, f, desde_plat))
        flags.extend(flags_dia)
    except Exception as e:  # noqa: BLE001
        recall_dia = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
        avisos_dia = [f"no se pudo calcular el recall de día: {recall_dia['error']}"]
    no_juzgado = lista_sin_juzgar(recall_que_decide(ev), sin_juzgar, recall_dia)

    # --- S124: cobertura de la ventana, ANTES de interpretar los flags ---
    # S150 (D-02): dias con DATOS (no con deteccion) y la cola sin datos al final de la ventana.
    cob = cobertura_de_ventana(nuestros["dias_con_datos"], win, today)
    dias_ventana, cobertura_pct = cob["dias_ventana"], cob["cobertura_propia_pct"]

    # Frescura del ground truth: se mide sobre TODO el CSV, no sobre las ALERTAS.
    # Un período sin alertas es información legítima (los volcanes pueden estar
    # tranquilos); lo que delata a un scraper muerto es que el archivo entero
    # deje de crecer, y el CSV trae también los registros de RUTINA (los "miré y
    # no había nada"), que se generan todos los días haya o no actividad.
    gt_ultima, gt_stale_dias = _csv_ultima_fecha(CONS), None
    if gt_ultima:
        gt_stale_dias = (today - datetime.fromisoformat(gt_ultima).date()).days

    # S156: un aviso de detector también degrada. Si la frontera no se lee o quedó atrás de los datos,
    # las noches de K se evalúan como C0 y K desaparece del veredicto sin que nada lo diga (verificador).
    cobertura_avisos = list(cob["avisos"]) + [f"detector: {a}" for a in avisos_detector]
    if gt_stale_dias is None:
        cobertura_avisos.append("no se pudo leer la fecha del ground truth: referencia sospechosa")
    elif gt_stale_dias > MAX_GT_STALE_DAYS:
        cobertura_avisos.append(
            f"ground truth stale: el CSV MIROVA no registra nada hace "
            f"{gt_stale_dias} días (> {MAX_GT_STALE_DAYS}) — es el scraper, no los volcanes")
    else:
        # S211 (R10FX-108): con el CSV fresco, un volcán que el scraper dejó de leer no se veía en la fecha global.
        lectura = _csv_ultimas_por_par(CONS)
        cobertura_avisos.extend(avisos_referencia_por_par(lectura[0] if lectura else None, gt_stale_dias,
                                                          lectura[1] if lectura else None))
    if error_banco:
        cobertura_avisos.append(f"no se pudieron evaluar las alertas protegidas (banco de paridad): {error_banco}")
    if error_ceses:
        cobertura_avisos.append(f"no se pudo leer scripts/ceses_esperados.json ({error_ceses}): la ventana de "
                                "VIIRS puede estar mezclando noches con y sin una plataforma retirada")
    if protegidas:
        cobertura_avisos.extend(avisos_protegidas_sin_record(protegidas, vigente, via_modis))
    # S216 (verificador de #1254, D2): el día de VIIRS encendido sin records diurnos es una ceguera, no un verde.
    cobertura_avisos.extend(avisos_dia_viirs_sin_records(records_por_volcan, win, today, coords))
    cobertura_avisos.extend(avisos_dia_modis_sin_records(records_por_volcan, win, today, coords))   # S238
    cobertura_avisos.extend(avisos_tabla)   # S237
    cobertura_avisos.extend(avisos_dia)   # S238
    if error_luz:
        cobertura_avisos.append(f"no se pudo separar el recall por luz (noche y día); juzgó la cuenta junta: {error_luz}")

    cobertura = {
        "cobertura_propia_pct": cobertura_pct,
        "dias_con_datos": cob["dias_con_datos"],
        "dias_ventana": dias_ventana,
        "ultimo_dia_con_datos": cob["ultimo_dia_con_datos"],
        "cola_sin_datos_dias": cob["cola_sin_datos_dias"],
        "gt_ultima_fecha_csv": gt_ultima,
        "gt_stale_dias": gt_stale_dias,
        # Transparencia: un filtro que descarta en silencio es tan malo como no
        # tenerlo. Si este número se dispara, es señal de otra cosa (A76).
        "alertas_diurnas_excluidas": n_diurnas_excluidas,
        # S177: lo mismo para la regla «la tabla decide» (decisión 1 de #957); `sin_alerta_en_tabla` es el caso a vigilar.
        "ocr_descartadas_por_tabla": ocr_descartadas,
        "avisos": cobertura_avisos,
    }

    # DEGRADADO gana sobre todo: si no sabemos si la ventana es interpretable,
    # decirlo es más honesto que un VERDE o un FUERA_DE_BANDA que no se sostiene.
    if cobertura_avisos:
        verdict = "DEGRADADO"
    elif flags:
        verdict = "FUERA_DE_BANDA"
    else:
        verdict = "VERDE"

    # S140 (Fase 0, tarea 6): falsas publicaciones, medidas sin alarma (decisión Nicolás).
    # Si el banco no puede correr (sin node, CSV ilegible), el error queda escrito en el
    # bloque en vez de tumbar el audit: recall y magnitud siguen valiendo por sí solos.
    # S156: por detector; las claves de siempre son las del vigente.
    win_falsas = ventana_falsas(today)
    recs_falsas = None
    if banco is None:
        falsas = {"error": error_banco, "alarma": False}
    else:
        recs_falsas = [r for r in medir_falsas_ventana(win_falsas, banco)
                       if not es_aparte(r["b"], r["noche"], desde_plat)]
        falsas = resumir_falsas_por_detector(recs_falsas, frontera, vigente, via_modis=via_modis, via=via)

    detector_out = {"vigente": etiqueta_vigente(vigente, via_modis), "frontera_datos": frontera, "regla_minimas": REGLA_MINIMAS}
    if via_modis:
        # S172: sólo con records de la vía, para que sin ellos latest.json sea el de siempre.
        detector_out["vigente_por_sensor"] = {s: detector_vigente_de(s, vigente, via_modis) for s in SENSORS}
        if "MODIS" in via_modis:
            detector_out["frontera_via_modis"] = via_modis["MODIS"]
        if set(via_modis) != {"MODIS"}:
            detector_out["fronteras_via"] = via_modis   # S176: sin vía de VIIRS, latest.json es el de siempre
    out = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window": list(win),
        "ventana_falsas": list(win_falsas),
        "detector": detector_out,
        "cobertura": cobertura,
        "criteria": ("eje2 S119 (crater A10 + dash), loader canónico CONS∪OCR, referencia filtrada a pasadas "
                     "nocturnas con la misma regla del pipeline (_reject_daytime, S124); S156: cada noche con "
                     "records de su detector, flags sólo del vigente, D-9 SN, magnitud publicada por volcán "
                     "y sensor, alertas protegidas (lectura A) nominales"),
        "recall": ev["recall"],
        "recall_por_luz": ev["recall_por_luz"],   # S238: la noche decide la banda; el día, recall_dia
        "recall_dia": recall_dia,   # S238: decide flags (RECALL_DIA_MIN)
        "sin_juzgar": no_juzgado,   # S238: lo que no se midió, con su cuenta y su motivo; no está en banda
        # S175 (hallazgos 304, 308, V2-02): al lado del recall por noche; informa, no decide flags.
        "recall_por_pasada": ev["recall_por_pasada"],
        "paridad_tabla_noche": tabla_noche,   # S237: decide flags (PERDIDAS_MAX_TABLA_NOCHE)
        "recall_regla_original": recall_original,
        "magnitud_ratio_by_vol": ev["magnitud_ratio_by_vol"],
        "magnitud_publicada_by_vol_sensor": ev["magnitud_publicada_by_vol_sensor"],
        "magnitud_ratio_by_npix": ev["magnitud_ratio_by_npix"],
        # S175 (decisión 9): noches fuera de la magnitud porque el VRP de MIROVA es sólo el piso del OCR.
        "magnitud_noches_vrp_piso": ev["magnitud_noches_vrp_piso"],
        "por_detector": por_detector,
        "fuera_de_detector": nuestros["fuera_de_detector"],
        "avisos_detector": avisos_detector,
        # S161: desde qué día se juzga cada sensor y lo de antes del cese (detector vigente), sin flags.
        "plataformas": {"ceses": ceses, "juzga_desde": desde_plat, "error": error_ceses,
                        # S162: sensores sin juzgar por n bajo el mínimo desde el cese (no están en banda).
                        "sin_juzgar": sin_juzgar, "avisos": [v["aviso"] for v in sin_juzgar.values()],
                        "aparte": (evaluar_detector(mir_aparte, ours, vistos, vigente, frontera, via_modis=via_modis,
                                                    piso=piso, pasadas=pasadas, por_sensor=ev.get("detector_por_sensor"))
                                   if mir_aparte else None)},
        "alertas_protegidas": {"lectura": "A", "umbral_mw": cm.UMBRAL_PROTEGIDA_MW, "lista": protegidas,
                               "error": error_banco},
        # S166 (issue #915): lo que se informa SIN decidir el veredicto. El workflow lo copia al issue.
        "informado_aparte": {
            "protegidas": protegidas_aparte(protegidas or [], vigente, via_modis),
            "nota": ("no levanta flag ni cambia el veredicto: protegidas sin publicar con referencia "
                     "sospechosa (A119) o pérdida aceptada (PERDIDAS_ACEPTADAS)"),
        },
        "falsas_publicaciones": falsas,
        "integrity": integrity,
        "flags": flags,
        "verdict": verdict,
    }
    # S157: estratos por cenit y régimen, después del veredicto y sin tocarlo.
    mir_mag = {k: v for k, v in mir.items() if k not in piso}   # S175: sin las noches de VRP piso
    if via_modis:
        agregar_estratos(out, mir_mag, ours, frontera, vigente, recs_falsas, inst_mir, via_modis=via_modis, via=via)
    else:
        agregar_estratos(out, mir_mag, ours, frontera, vigente, recs_falsas, inst_mir)
    # S198 (F7-V501): las cinco lecturas de D-9, después del veredicto y sin tocarlo. Si fallan, el error queda escrito
    # en la sección y el resto de latest.json sale igual (tests/test_variantes_d9_instrumentos_s198.py).
    recs_vig = None
    if recs_falsas is not None:
        recs_vig = [r for r in recs_falsas if r.get("det") == detector_vigente_de(r["b"], vigente, via_modis)]
    try:
        out["variantes_d9"] = variantes_d9_audit(alertas, filas_ref, coords, win, desde_plat, frontera, vigente,
                                                 via_modis, vistos, ours, recs_vig, out["recall"], recall_original,
                                                 falsas)
    except Exception as e:  # noqa: BLE001
        out["variantes_d9"] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
    # S235: paridad por pasada pareada, después del veredicto y sin tocarlo (mismo trato que variantes_d9). `ventana` son
    # los 60 días completos: una plataforma retirada no baja un recall por pasada, porque sólo se cuentan pasadas que
    # miramos. `desde_cese` es la población que hoy decide la banda, para comparar las dos varas.
    try:
        pas_vrp = pasadas_mirova_con_vrp(alertas_d9, coords, win)
        out["paridad_por_pasada"] = {
            "nota": ("cada pasada de alerta de MIROVA contra un solo record nuestro del mismo sensor a "
                     f"{TOL_PASADA_S} s o menos, cada record una vez, D-9 {REGLA_MINIMAS}; razón = MW nuestros / MW de MIROVA; "
                     "informa, no decide; lo que decide es paridad_tabla_noche (tabla sola, de noche, S237)"),
            "decide": {"recall": False, "magnitud": False},
            "ventana": paridad_por_pasada(pas_vrp, nuestros["pasadas_pub"], coords, incluir=_del_vigente, preferir_publicada=True),
            "desde_cese": paridad_por_pasada(
                pas_vrp, nuestros["pasadas_pub"], coords, preferir_publicada=True,
                incluir=lambda v, b, f: _del_vigente(v, b, f) and not es_aparte(b, f, desde_plat))}
        lineas_pasada = lineas_paridad_por_pasada(out["paridad_por_pasada"]["ventana"])
    except Exception as e:  # noqa: BLE001
        out["paridad_por_pasada"] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
        lineas_pasada = [f"  no se calculó: {out['paridad_por_pasada']['error']}"]
    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    hist_line = linea_historial(out, cobertura_pct=cobertura_pct, gt_stale_dias=gt_stale_dias)
    with open(os.path.join(OUTDIR, "history.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(hist_line, ensure_ascii=False) + "\n")

    print(f"Auto-audit semanal: ventana {win[0]} → {win[1]} · detector vigente {etiqueta_vigente(vigente, via_modis)} "
          f"(datos desde {frontera}) · D-9 {REGLA_MINIMAS}")
    for s_via, f in via_modis.items():
        print(f"  {s_via}: decide la vía «código MIROVA» ({VIA_POR_SENSOR[s_via]}) desde {f}, primera pasada {s_via} de la vía")
    for s, d in desde_plat.items():
        if d:
            print(f"  {s} se juzga desde {d} (cese de plataforma, scripts/ceses_esperados.json); "
                  f"{sum(1 for k in mir_aparte if k[1] == s)} noches de MIROVA anteriores van aparte")
    for det, e in por_detector.items():
        for s in SENSORS:
            r = e["recall"][s]
            print(f"  [{det}] {s:<9} recall crater {r['recall_crater_pct']}% "
                  f"publicación {r['recall_dash_pct']}% (n={r['n_noches']})")
            print(linea_recall_por_pasada(det, s, e["recall_por_pasada"]["por_sensor"][s]))
    for z, por_s in (ev["recall_por_luz"] or {"noche y día juntos": ev["recall"]}).items():
        for s in SENSORS:
            r = por_s[s]
            k = r.get("noches_descontadas")
            uso = "no decide; el día se juzga por pasada" if z == "dia" else f"decide, banda {RECALL_MIN[s]}%"
            print(f"RECALL POR FECHA, {z.replace('dia', 'día')} ({uso}) {s}: {r['recall_crater_pct']}% (n={r['n_noches']})"
                  + (f"; {'' if z == 'dia' else f'BANDA DE RECALL {s}: '}{texto_descontadas(k)}; sin ellas, {r['recall_crater_sin_aceptadas_pct']}% "
                     f"(con ellas, {r['recall_crater_pct']}%)" if k else ""))
    print(f"RECALL DE DÍA, POR PASADA (decide, al menos {MIN_N_DIA} pasadas):")
    for linea in lineas_recall_dia(recall_dia):
        print(linea)
    print("PÉRDIDAS PASADA A PASADA, TABLA SOLA, DE NOCHE (decide, S237):")
    for linea in lineas_aviso_tabla_noche(tabla_noche):
        print(linea)
    print(f"PARIDAD POR PASADA (informa, no decide; ventana completa {win[0]} a {win[1]}, incluye lo anterior a un cese de "
          "plataforma, así que sus n no son los de las líneas de arriba):")
    if "error" in out["paridad_por_pasada"]:
        print(f"::warning::paridad por pasada: {out['paridad_por_pasada']['error']}")
    for linea in lineas_pasada:
        print(linea)
    for k, m in ev["magnitud_publicada_by_vol_sensor"].items():
        print(f"  [{detector_vigente_de(k.split('|')[-1], vigente, via_modis)}] magnitud publicada {k:<30} "
              f"{m['ratio_mediano']}x (n={m['n_noches']})")
        tramos = (out.get("magnitud_publicada_by_vol_sensor_cenit") or {}).get(k) or {}
        if tramos:
            print("      por cenit: " + " · ".join(f"{t} {v['ratio_mediano']}x (n={v['n_noches']})"
                                               for t, v in tramos.items()))
    if "error" in falsas:
        print(f"FALSAS PUBLICACIONES: no se pudo medir: {falsas['error']}")
    else:
        for det, ps in falsas["por_detector"].items():
            for s in SENSORS:
                p = ps[s]
                print(f"  [{det}] falsas {s:<9} {p['falsas_pub_pct']}% de {p['n_neg_limpio']} pasadas "
                      f"negativas limpias (sin alarma)")
    for p in (protegidas or []):
        if p["estado"] != "publicada":
            print(f"  protegida {p['estado']:<12} [{p['detector']}] {p['volcano']} {p['sensor']} "
                  f"{p['fecha_utc']} MIROVA {_vrp_txt(p)}")
    for a in out["informado_aparte"]["protegidas"]:
        print(f"APARTE: {a}")
    for a in avisos_detector:
        print(f"DETECTOR: {a}")
    for av in cobertura_avisos:
        print(f"COBERTURA: {av}")
    for x in no_juzgado:
        print(f"SIN JUZGAR: {x['aviso']}")
    # S177 (VPR970-02): lo que la regla «la tabla decide» le quitó a una alerta sólo OCR se ve en el log del run.
    for s_ocr, c_ocr in ocr_descartadas.items():
        if c_ocr["sin_alerta_en_tabla"]:
            print(f"OCR DESCARTADO CON TABLA SIN ALERTA: {s_ocr} {c_ocr['sin_alerta_en_tabla']} filas, "
                  f"{c_ocr['protegidas_sin_alerta_en_tabla']} protegidas")
    print(f"VEREDICTO: {out['verdict']}" + (f", {len(flags)} flags" if flags else "")
          + (f"; sin juzgar: {', '.join(map(_corto_sin_juzgar, no_juzgado))}" if no_juzgado else ""))
    for fl in flags:
        print("  ⚠", fl)
    vd9 = out["variantes_d9"]
    if "error" in vd9:
        print(f"D-9, cinco lecturas (sin flag): no se calcularon: {vd9['error']}")
    else:
        print(f"D-9, cinco lecturas (sin flag, VIIRS375) · controles {vd9['control']}")
        for nombre, v in vd9["variantes"].items():
            rc, fa = v["recall"]["VIIRS375"], (v["falsas_por_sensor"] or {}).get("VIIRS375") or {}
            print(f"  [{nombre}] recall {rc['recall_crater_pct']}% (n={rc['n_noches']}) · negativos limpios publicados "
                  f"{fa.get('n_publica')}/{fa.get('n_neg_limpio')} ({fa.get('falsas_pub_pct')}%) · minima {fa.get('n_minima')}")


if __name__ == "__main__":
    main()
