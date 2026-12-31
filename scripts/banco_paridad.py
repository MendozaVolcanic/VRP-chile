# -*- coding: utf-8 -*-
"""Banco de paridad por pasada con negativos (Fase 0, tarea 3 del plan de paridad S139).

POR QUE. La brecha con MIROVA no es de recall: en 874 de 877 noches de volcan con alerta
publicamos algo. Es de SOBRE-PUBLICACION: en noches que MIROVA miro sin ver nada, VIIRS 375
publicaba en ~2 de cada 3 pasadas (S139, docs/audit_s139/VERIFICADOR.md). Para medir eso hacen
falta negativos, y el negativo mas limpio que existe es POR PASADA: si MIROVA listo ESE granule con
VRP 0, lo proceso y no vio nada; si nosotros publicamos ahi, la divergencia es de ese granule y no
de pasadas que la referencia se salto.

QUE MIDE, por sensor y por volcan, en dos unidades (la pasada y la noche de volcan, que es como el
operador vive una alerta, A94):
  * recall en positivos (pasadas con ALERTA de MIROVA, consolidado u OCR);
  * tasa de publicacion en negativos limpios (spec §3.1: granule MIROVA con VRP 0, nocturno, sin
    ALERTA ni FALSO_POSITIVO esa noche y sensor, con record nuestro a +-2 min). Se informa tambien
    la variante estricta del verificador S139 (sin ALERTA ni FP en la noche del volcan, cualquier
    sensor), para que el 63,5 % de S139 siga siendo comparable;
  * `far_ref` (tarea del 2026-09-14): FALSO_POSITIVO de MIROVA = calor fuera del limite del
    volcan, sin informacion para el crater. Sirve de control positivo de nuestras `far`: si MIROVA
    vio un foco lejano y nosotros no, es una perdida real (incendio o foco excentrico).
"Publica" = predicado del dashboard EJECUTADO con node desde frontend/index.html (nunca portado),
con el sha de ese archivo en la salida. _mirova_confirmed = false siempre: la etiqueta no puede
entrar al predicado.

LAS DOS PREGUNTAS DEL INSTRUMENTO.
  P1 (si lo medido estuviera roto, lo veria): controles todo_publica / nada_publica sobre el mismo
     denominador dan 1 y 0; el oraculo (campo = etiqueta) da AUC 1.
  P2 (instrumento muerto): identidad del predicado contra los casos del guard S139; barajar las
     etiquetas dentro de cada volcan lleva el AUC a 0,5 (media de 50 barajados; el AUC agrupado NO
     sirve de control porque mezcla volcanes con distinta tasa de positivos, Simpson); las pasadas sin
     fila de referencia van a `sin_info` y nunca al denominador.

ORIGEN. Funciones copiadas sin reescribir de experiments/_s139_audit/eje2/banco_noches.py (bucket,
inner_desde_html, _JS, correr_node, control_identidad_predicado, auc) y del verificador
v1_negativo_por_pasada.py (zbin; `parear` cambia: devuelve TODAS las filas de la ventana, no la mas
cercana, porque una misma pasada puede tener fila CONS y fila OCR). Esos scripts no se tocan: son el
registro historico.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

T0 = time.time()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VRP_PROFILE", "mirova_equivalent")

from auto_audit_weekly import _coords_por_volcan, _solar_elevation, es_pasada_diurna_descartada  # noqa: E402
from clase_mirova import (MODO_MINIMAS, TIPO_MINIMA_SE, VENTANA_S,  # noqa: E402
                          aplicar_regla_minimas)
from referencia_mirova_unificada import (HISTORICO_RECUPERADAS,  # noqa: E402
                                         RESPALDO_20260408, SNAP_CONS,
                                         SNAP_OCR, TIPO_SIN_GEOMETRIA,
                                         bajar_remoto,
                                         cargar_referencia_unificada)

DATA = ROOT / "data" / "mirova_equivalent"
HTML = ROOT / "frontend" / "index.html"
# S221: la lista de volcanes (con inner_radius_km) se movió de index.html a frontend/volcanes.js, que comparten index y mosaico.
VOLCANES_JS = ROOT / "frontend" / "volcanes.js"
VOLS = ["Lascar", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan",
        "Llaima", "Villarrica", "Copahue", "PuyehueCordonCaulle", "Chaiten"]
BUCKETS = ["MODIS", "VIIRS375", "VIIRS750"]
INICIO_DEFECTO = "2026-03-01"  # spec §7.5: cobertura CONS >= 99 % y OCR confiable desde marzo
# S159 (I3): la ventana de pareo con MIROVA se define una sola vez, en clase_mirova.VENTANA_S (120 s); antes estaba
# escrita como literal acá y allá (tests/test_pareo_unico_mirova_s159.py).
TOL_S = VENTANA_S
N_BARAJADOS = 50
N_MIN_AUC = 5
LUCES = ("noche", "dia")


def bucket(sensor):
    s = sensor or ""
    if s.startswith("MODIS"):
        return "MODIS"
    if s.endswith("_750"):
        return "VIIRS750"
    if s.startswith("VIIRS"):
        return "VIIRS375"
    return None


def centros_mirova():
    """{volcan: (lat, lon)} del centro de la grilla de MIROVA (`mirova_center_*` de volcanoes.yaml, sacado del KMZ).

    S175 (hallazgo 303 de docs/AUDIT_S175.md): MIROVA mide su `Distancia_km` desde ese centro y nuestro
    `final_hotspot_dist_km` sale del ancla de deteccion (el vent, `get_detection_anchor`, deliberado desde S98). En
    Cordon Caulle los dos puntos estan a 7,58 km y en Tupungatito a unos 5: restar los dos radios crudos marcaba
    432 de 881 aciertos como otro foco cuando con origen comun eran 83. Para comparar posiciones, nuestro punto
    se mide desde este centro (`d_mc`)."""
    import yaml
    with open(ROOT / "volcanoes.yaml", encoding="utf-8") as fh:
        return {v["name"]: (v["mirova_center_lat"], v["mirova_center_lon"]) for v in yaml.safe_load(fh)["volcanoes"]
                if v.get("mirova_center_lat") is not None and v.get("mirova_center_lon") is not None}


def _hav_km(lat1, lon1, lat2, lon2):
    p = math.radians
    a = math.sin(p(lat2 - lat1) / 2) ** 2 + math.cos(p(lat1)) * math.cos(p(lat2)) * math.sin(p(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def inner_desde_html(src=None):
    """inner_radius_km por volcan leido de la lista VOLCANOES del tablero, frontend/volcanes.js desde S221 (antes en
    index.html), o del texto `src`, para que scripts/comparacion_via_k.sha_predicado firme los radios del mismo texto
    que firma (F5-V302)."""
    src = VOLCANES_JS.read_text(encoding="utf-8") if src is None else src
    out = {}
    for m in re.finditer(r'name:\s*"(\w+)".*?inner_radius_km:\s*([\d.]+)', src):
        out.setdefault(m.group(1), float(m.group(2)))
    return {v: out[v] for v in VOLS}


# ---------------------------------------------------------------- predicado del operador (node)
_JS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
function extraer(nombre) {
  const i = src.indexOf('function ' + nombre + '(');
  if (i < 0) throw new Error('no encontre function ' + nombre);
  let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) {
    if (src[k] === '{') d++;
    else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); }
  }
  throw new Error('no cerro ' + nombre);
}
function constante(nombre) {
  const m = src.match(new RegExp('const ' + nombre + '\\s*=\\s*([^;]+);'));
  if (!m) throw new Error('no encontre const ' + nombre);
  return m[0];
}
// F5-112 (auditoria Codex ronda 2, S193): USE_F5_CORE se lee de la pagina con las demas constantes; antes el runner lo
// fijaba en true por su cuenta y un cambio del interruptor en index.html no llegaba ni a lo medido ni a la firma.
// S173 S1: los filtros de artefacto termico leen la marca de la via con el modulo compartido (A102); se carga como
// en el navegador para que el predicado ejecutado sea el mismo.
let CambioDetector;
try { CambioDetector = require(require('path').join(require('path').dirname(process.argv[2]), 'cambio_detector.js')); }
catch (e) { console.error('aviso banco_paridad: no cargo cambio_detector.js; los filtros de artefacto termico '
  + 'aplican la regla anterior a S173 a la via codigo MIROVA (' + e.message + ')'); }
const codigo = [constante('USE_F5_CORE'), constante('F5_R_CORE_KM'), constante('F5_BT_EXT_K')].concat(
  ['_havKm','mirovaEqVrp','f5CoreMagnitude','mirovaEqVrpCore','mirovaEqVrpDisplay',
   'isCirrusArtifact','isDiffuseFieldArtifact','isThermalArtifact','isValidDetection',
   'isSummitDetection'].map(extraer)).join('\n');
eval(codigo);
const casos = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = casos.map(([r, inner]) => {
  const summit = isSummitDetection(r), valid = isValidDetection(r);
  const art = isThermalArtifact(r, inner), disp = mirovaEqVrpDisplay(r, inner, false);
  return [summit ? 1 : 0, valid ? 1 : 0, art ? 1 : 0, disp,
          (summit && valid && !art && disp > 0) ? 1 : 0];
});
console.log(JSON.stringify(out));
"""

CAMPOS_JS = ["primary_cluster", "distance_class", "vrp_mw", "vrp_mir_mw", "discarded_reason",
             "triggered_test1", "vrp_vent_mw", "t_max_k", "sensor", "f5_core_vrp_mw",
             "anomaly_pixels",
             # S173 S1 (VPR944-01): los filtros de artefacto termico del tablero leen la marca de la via «codigo
             # MIROVA» (cambio_detector.esViaCodigoMirova). Sin esta clave, cargar_nuestros la recortaba antes de
             # node y un record de la via frio y sobre 10 MW salia no publicado aca y publicado en el navegador.
             # Solo viaja a node: los dicts que devuelve cargar_nuestros no cambian. Medido sobre main del
             # 2026-11-05: 0 records cambian (experiments/_s173_cirrus_s1/banco_marca_via/).
             # Guard: tests/test_banco_pasa_marca_via_s173.py
             "via_codigo_mirova",
             # S190 (H01): el tope de 50.000 MW del tablero exime al record que store.py conservo y marco (BT
             # creible), para no mostrar en cero una erupcion grande. Sin esta clave el banco recortaba la marca y
             # contaba como no publicada la erupcion que el navegador publica. Hoy ningun record tiene la marca: no
             # cambia ningun numero. Guard: tests/test_banco_pasa_marca_tope_s190.py
             "vrp_exceeds_sanity_cap"]


def correr_node(casos):
    tmp = tempfile.mkdtemp()
    try:
        runner, datos = os.path.join(tmp, "r.js"), os.path.join(tmp, "c.json")
        Path(runner).write_text(_JS, encoding="utf-8")
        Path(datos).write_text(json.dumps(casos), encoding="utf-8")
        o = subprocess.run(["node", "--max-old-space-size=4096", runner, str(HTML), datos],
                           capture_output=True, text=True, timeout=600)
        if o.returncode != 0:
            raise RuntimeError("node fallo: " + o.stderr[-1500:])
        if o.stderr.strip():
            sys.stderr.write(o.stderr)   # S173 S1 (VPR944-02 en el banco): el aviso del modulo no cae en silencio
        return json.loads(o.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def control_identidad_predicado():
    """Los 5 casos del guard S139 con isValidDetection; y dos casos de publicacion."""
    c = [{"vrp_mw": 0.0, "triggered_test1": True, "primary_cluster": {"vrp_mw": 0.0}},
         {"vrp_mw": 0.3, "triggered_test1": False, "primary_cluster": {"vrp_mw": 0.3}},
         {"vrp_mw": 0.0, "triggered_test1": True, "primary_cluster": None},
         {"vrp_mw": 1.2, "triggered_test1": False},
         {"vrp_mw": 0.0, "triggered_test1": False, "primary_cluster": None},
         # publica: summit, cumulo 0,4 MW a 1 km, inner 5
         {"vrp_mw": 0.4, "distance_class": "summit", "t_max_k": 290, "sensor": "MODIS_AQUA",
          "primary_cluster": {"vrp_mw": 0.4, "centroid_dist_km": 1.0, "n_pixels": 2}},
         # no publica: far aunque el cumulo tenga energia a 1 km (el caso Lascar del orquestador)
         {"vrp_mw": 5.0, "distance_class": "far", "t_max_k": 290, "sensor": "MODIS_AQUA",
          "primary_cluster": {"vrp_mw": 0.4, "centroid_dist_km": 1.0, "n_pixels": 2}}]
    res = correr_node([[x, 5.0] for x in c])
    return [r[1] for r in res[:5]], [r[4] for r in res[5:]]


def auc(pos, neg):
    """Mann-Whitney con empates; None si falta una clase."""
    if not pos or not neg:
        return None
    allv = sorted([(v, 1) for v in pos] + [(v, 0) for v in neg])
    rank_sum, i = 0.0, 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        r = (i + j + 1) / 2.0
        rank_sum += r * sum(1 for x in allv[i:j] if x[1] == 1)
        i = j
    return (rank_sum - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def zbin(z):
    if z is None:
        return "z?"
    return "z<30" if z < 30 else ("z30-50" if z < 50 else ("z50-60" if z < 60 else "z>=60"))


# ---------------------------------------------------------------- referencia
def es_alerta(tipo):
    # V31.1: ALERTA_SIN_GEOMETRIA_OCR empieza por ALERTA pero NO es alerta del criterio (no se sabe si
    # cae dentro del radio). Va como estrato aparte (es_sin_geometria): no cambia ninguna noche.
    return tipo.startswith("ALERTA") and not es_sin_geometria(tipo)


def es_sin_geometria(tipo):
    return tipo == TIPO_SIN_GEOMETRIA


def es_fp(tipo):
    return tipo.startswith("FALSO_POSITIVO")


def indexar_referencia(filas, coords, ventana, regla_minimas="original", umbral_minima_mw=None):
    """Filas nocturnas en ventana, indexadas por (volcan, sensor) y resumidas por noche.

    `regla_minimas` (decision D-9, issue #811): "SN", "SE" u "original", aplicada por
    `clase_mirova.aplicar_regla_minimas` antes de indexar (el resumen por noche ya la ve). Aca el valor por
    defecto es "original" A PROPOSITO: este etiquetador lo comparten mas de 70 scripts de resultados ya
    publicados, que tienen que reproducirse tal cual. La regla decidida es SN; un evaluador nuevo pasa el modo
    explicito e informa los tres (`docs/S151_CRITERIO_CLASE_MIROVA.md` §D-9).
    """
    # A119 (S149): la referencia no tiene la misma calidad todo el ano. El aviso lo da el cargador,
    # no la memoria de nadie. Solo imprime a stderr; no cambia ninguna fila ni ninguna etiqueta.
    try:
        from calidad_referencia_mirova import avisar as _avisar_calidad
    except ImportError:
        from scripts.calidad_referencia_mirova import avisar as _avisar_calidad
    _avisar_calidad(ventana[0], ventana[1])
    if regla_minimas != "original":
        kw = {} if umbral_minima_mw is None else {"umbral_mw": umbral_minima_mw}
        filas = aplicar_regla_minimas(filas, regla_minimas, **kw).filas
    por_vb = collections.defaultdict(list)
    noche_sensor = collections.defaultdict(lambda: {"alerta": False, "fp": False})
    noche_volcan = collections.defaultdict(lambda: {"alerta": False, "fp": False})
    n = 0
    for f in filas:
        noche = f["fecha_utc"][:10]
        if not (ventana[0] <= noche <= ventana[1]):
            continue
        dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        lat, lon = coords[f["volcano"]]
        if es_pasada_diurna_descartada(f["sensor_bucket"], lat, lon, dt):
            continue
        n += 1
        por_vb[(f["volcano"], f["sensor_bucket"])].append((dt, f))
        for d in (noche_sensor[(f["volcano"], f["sensor_bucket"], noche)], noche_volcan[(f["volcano"], noche)]):
            d["alerta"] |= es_alerta(f["tipo"])
            d["fp"] |= es_fp(f["tipo"])
    for v in por_vb.values():
        v.sort(key=lambda x: x[0])
    return por_vb, noche_sensor, noche_volcan, n


def parear(lista, t, tol=TOL_S):
    """Todas las filas de referencia a +-tol segundos de t (lista ordenada de (dt, fila))."""
    ts = [x[0] for x in lista]
    i = bisect.bisect_left(ts, t - timedelta(seconds=tol))
    out = []
    while i < len(lista) and lista[i][0] <= t + timedelta(seconds=tol):
        out.append(lista[i][1])
        i += 1
    return out


# ---------------------------------------------------------------- nuestros records
def luz_de(lat, lon, dt):
    """'dia' si el Sol esta sobre el horizonte del volcan en la pasada; si no, 'noche' (el corte de paridad_por_pasada)."""
    return "dia" if _solar_elevation(lat, lon, dt) > 0 else "noche"


def es_escena_invalida(r):
    """S185: la via «codigo MIROVA» no pudo medir la escena (mitad o mas de la grilla sin dato util, o reflejo solar;
    `pipeline/mirova_v750_codigo.py`) y la guarda con 0 MW y sin pixeles, anotada en `diag_codigo_mirova.motivo_vacio`.
    En el codigo de MIROVA esa escena queda NaN; su tabla a veces lista la pasada con VRP 0 (246 de las 768 escenas
    invalidas nocturnas de los 11 Tier A del 2026-03-01 al 2026-11-14), y no se sabe si esa fila es una medicion o el
    NaN escrito como 0 (SIN DATO). Por eso no cuentan como negativo acertado ni como perdida. Misma regla que el
    tablero (#1005) y la comparacion via/K (#1006)."""
    return bool((r.get("diag_codigo_mirova") or {}).get("motivo_vacio"))


MEDIA_GRILLA_MODIS = 51 * 51 // 2      # el corte de media escena del .m (l. 163-167), en celdas


def media_escena_ciega(r):
    """S251 (D49): pasada MODIS con la mitad o mas de la grilla vacia, sin alertados y sin el crater entero a la vista.

    POR QUE. Desde que MODIS se mide aunque falte media imagen, esas pasadas ya no llevan motivo_vacio. Pero la orilla de la franja
    pasa muchas veces justo por el volcan: quedan a la vista unas celdas de al lado y el crater no. Contarla como negativo
    acertado diria que se miro y no habia nada. Por eso NO cuenta como negativo, y nada mas: si MIROVA alerto en esa pasada
    sigue siendo una perdida (Villarrica 2026-09-25 08:05 Aqua, 0,9 MW contra 0). Es distinto de una escena con motivo_vacio,
    que sale entera. En la etapa 1 rehecha (1-sep a 28-dic-2026) son 37: 28 salian como escena invalida y 9 ya se median, porque el
    recorte al cuadro (D48) vacia celdas del marco y las pasa de la mitad. Las marcas son las del tablero (crater_no_medido.js,
    esNoMedido)."""
    d = r.get("diag_codigo_mirova") or {}
    return ("modis_sin_corte_media_escena" in (d.get("reglas_mirova") or []) and not r.get("n_anomalous_pixels")
            and (d.get("celdas_sin_dato") or 0) >= MEDIA_GRILLA_MODIS
            and (d.get("crater_sin_posicion") is True or (d.get("px_mir_hueco_crater") or 0) > 0))


def cargar_nuestros(coords, inner, ventana, data=None, excluir_escenas_invalidas=False, marcar_ciegas=None):
    """`data`: carpeta de los JSON (por defecto la de produccion). S156: la vigilancia de la sombra la usa
    con data/experimental_v2 para aplicar el MISMO predicado del tablero a los records del laboratorio.

    `excluir_escenas_invalidas` (S185, decision b.1 de Nicolas): una escena que la via no pudo medir no es una
    pasada «sin anomalia». Con True no entra: si MIROVA alerto ahi, la pasada cae en `alertas_sin_record` (no
    miramos, S150) y no en el recall; si MIROVA la listo con VRP 0, deja de inflar los negativos limpios. Lo pasan el
    banco (`main`) y el auto-audit. El valor por defecto (False) deja igual a los demas llamadores, en particular a las
    vigilancias de la guardia y de la sombra: su regla sellada pre-autoriza revertir cuando produccion «calla» en una
    protegida, y para el operador una escena vacia es silencio; sacarla la pasaria de «calla» a «sin record» (de
    reversion a investigar). Ese cambio no se hace aqui.

    `marcar_ciegas` (S251): anota `ciega` (media_escena_ciega) para que `etiquetar` no la cuente como negativo. Por defecto, igual
    que `excluir_escenas_invalidas`, por la misma razon: los demas llamadores no cambian."""
    marcar_ciegas = excluir_escenas_invalidas if marcar_ciegas is None else marcar_ciegas
    recs, casos = [], []
    mc = centros_mirova()
    for vol in VOLS:
        with open((DATA if data is None else Path(data)) / f"{vol}.json", encoding="utf-8") as fh:
            d = json.load(fh)
        for r in d["records"]:
            b = bucket(r.get("sensor"))
            if b is None or not (ventana[0] <= r.get("datetime_utc", "")[:10] <= ventana[1]):
                continue
            try:
                dt = datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            except (KeyError, ValueError):
                continue
            lat, lon = coords[vol]
            if es_pasada_diurna_descartada(b, lat, lon, dt):
                continue
            if excluir_escenas_invalidas and es_escena_invalida(r):
                continue
            pc = r.get("primary_cluster") or {}
            recs.append({"vol": vol, "b": b, "dt": dt, "noche": dt.strftime("%Y-%m-%d"), "luz": luz_de(lat, lon, dt),
                         "ciega": bool(marcar_ciegas) and media_escena_ciega(r), "dc": r.get("distance_class"), "pc_vrp": pc.get("vrp_mw"),
                         "pc_dist": pc.get("centroid_dist_km"), "z": r.get("sensor_zenith_deg"),
                         # S156: aditivo. El codigo que escribio el record (marca de S151): el auto-audit
                         # separa con esto los detectores C0 y K (AUDIT_S155 F3-02). Ninguna etiqueta lo usa.
                         "sha": (r.get("regimen") or {}).get("codigo_sha"), "sensor": r.get("sensor"),
                         "perfil": (r.get("regimen") or {}).get("perfil"),
                         # S175 (303): nuestro punto (A3, final_hotspot_*) medido desde el centro de MIROVA, el
                         # mismo origen de su Distancia_km. None si falta el punto o el centro.
                         "d_mc": (round(_hav_km(r["final_hotspot_lat"], r["final_hotspot_lon"], *mc[vol]), 3)
                                  if vol in mc and r.get("final_hotspot_lat") is not None
                                  and r.get("final_hotspot_lon") is not None else None)})
            slim = {k: r.get(k) for k in CAMPOS_JS if k != "anomaly_pixels"}
            if r.get("f5_core_vrp_mw") is None:
                slim["anomaly_pixels"] = [{k: p.get(k) for k in ("lat", "lon", "vrp_mw", "bt_k")}
                                          for p in (r.get("anomaly_pixels") or [])]
            casos.append([slim, inner[vol]])
    pred = correr_node(casos) if casos else []
    for rec, p in zip(recs, pred):
        rec["disp"], rec["pub"] = p[3], p[4]
    return recs


def _dist_tabla(filas):
    """Distancia_km de la primera fila del consolidado que la trae (S175, hallazgo 301); None si solo hay OCR."""
    return next((f["dist_km"] for f in filas if f.get("source") == "CONS" and f.get("dist_km") is not None), None)


def etiquetar(recs, por_vb, noche_sensor, noche_volcan):
    """Etiqueta cada pasada nuestra: pos | far_ref | neg_limpio | sin_info."""
    for r in recs:
        filas = parear(por_vb.get((r["vol"], r["b"]), []), r["dt"])
        ns = noche_sensor.get((r["vol"], r["b"], r["noche"]), {"alerta": False, "fp": False})
        nv = noche_volcan.get((r["vol"], r["noche"]), {"alerta": False, "fp": False})
        r["dist_ref"] = None
        # S175 (301): la distancia de MIROVA de la TABLA (Distancia_km del consolidado) de la fila que define la
        # pasada (alerta en `pos`, fuera de limite en `far_ref`). La del OCR sale de leer la imagen y difiere de
        # la tabla en la misma pasada por mas de 1 km en 40 de 58 pasadas de Cordon Caulle VIIRS 375: no sirve de
        # vara de posicion. `dist_ref` (la primera fila con distancia, OCR incluido) queda tal cual porque la leen
        # evaluadores sellados; lo nuevo mide con esta.
        r["dist_ref_tabla"] = None
        r["neg_estricto"] = False
        # S149: dos campos ADITIVOS, no cambian ninguna etiqueta. `rutina_pasada`: la tabla de MIROVA
        # lista ESTA pasada con VRP 0 (fila RUTINA del consolidado), haya o no alerta en otra pasada
        # de la noche. El negativo limpio exige ademas una noche sin alerta, asi que una RUTINA en
        # noche con alerta cae en sin_info y el evaluador no la veia (docs/S149_COSTO_OCULTO_MAX.md).
        r["rutina_pasada"] = any(f["tipo"] == "RUTINA" and f["source"] == "CONS"
                                 and (f["vrp_mw"] or 0) == 0 for f in filas)
        r["noche_con_alerta_sensor"] = bool(ns["alerta"])
        alertas = [f for f in filas if es_alerta(f["tipo"])]
        if alertas:
            # D-9, modo SE: si todas las alertas de la pasada son minimas, la pasada va a un estrato aparte
            # ("minima"): ni alerta ni negativo. La noche no cambia, porque TIPO_MINIMA_SE empieza por ALERTA.
            r["lab"] = "minima" if all(f["tipo"] == TIPO_MINIMA_SE for f in alertas) else "pos"
            r["dist_ref_tabla"] = _dist_tabla(alertas)
        elif any(es_fp(f["tipo"]) for f in filas):
            r["lab"] = "far_ref"
            r["dist_ref"] = next((f["dist_km"] for f in filas if es_fp(f["tipo"]) and f["dist_km"] is not None), None)
            r["dist_ref_tabla"] = _dist_tabla([f for f in filas if es_fp(f["tipo"])])
        elif (any(f["tipo"] == "RUTINA" and f["source"] == "CONS" and (f["vrp_mw"] or 0) == 0 for f in filas)
              and not ns["alerta"] and not ns["fp"]):
            r["lab"] = "neg_limpio"
            r["neg_estricto"] = not nv["alerta"] and not nv["fp"]
        elif any(es_sin_geometria(f["tipo"]) for f in filas) and not any(f["tipo"] == "RUTINA" for f in filas):
            # V31.1: MIROVA vio calor en ESTA pasada pero no se sabe donde (la imagen de distancia era de
            # otra). Estrato aparte: ni alerta ni negativo. Nunca le gana a una alerta, a un
            # FALSO_POSITIVO ni a una RUTINA de la misma pasada (por eso va despues de las tres).
            r["lab"] = "sin_geometria"
        else:
            r["lab"] = "sin_info"
        if r.get("ciega"):      # S251: no vio el crater; solo deja de ser negativo, una alerta de MIROVA sigue contando
            r["rutina_pasada"] = r["neg_estricto"] = False
            if r["lab"] == "neg_limpio":
                r["lab"] = "sin_info"


def alertas_sin_record(por_vb, recs):
    """Pasadas con ALERTA nocturna de MIROVA sin record nuestro a +-2 min: cobertura, aparte."""
    nuestros = collections.defaultdict(list)
    for r in recs:
        nuestros[(r["vol"], r["b"])].append(r["dt"])
    for v in nuestros.values():
        v.sort()
    out = collections.Counter()
    vistos = set()
    for (vol, b), lista in por_vb.items():
        ts = nuestros.get((vol, b), [])
        for dt, f in lista:
            if not es_alerta(f["tipo"]) or (vol, b, f["fecha_utc"][:16]) in vistos:
                continue
            vistos.add((vol, b, f["fecha_utc"][:16]))
            i = bisect.bisect_left(ts, dt - timedelta(seconds=TOL_S))
            if not (i < len(ts) and ts[i] <= dt + timedelta(seconds=TOL_S)):
                out[(vol, b)] += 1
    return out


# ---------------------------------------------------------------- metricas
def _tasa(a, n):
    return round(a / n, 4) if n else None


def _noches_de_volcan(sel):
    """Recall y publicaciones en negativas contando cada (volcan, fecha UTC) una vez."""
    noches = collections.defaultdict(lambda: {"labs": set(), "pub": 0})
    for r in sel:
        e = noches[(r["vol"], r["noche"])]
        e["labs"].add(r["lab"])
        e["pub"] = max(e["pub"], r["pub"])
    nc = collections.Counter()
    for e in noches.values():
        if "pos" in e["labs"]:
            lab = "pos"
        elif "neg_limpio" in e["labs"] and "far_ref" not in e["labs"]:
            lab = "neg"
        else:
            continue
        nc[lab] += 1
        nc[lab + "_pub"] += e["pub"]
    return {"n_pos": nc["pos"], "recall_pos": _tasa(nc["pos_pub"], nc["pos"]),
            "n_neg": nc["neg"], "tasa_pub_neg": _tasa(nc["neg_pub"], nc["neg"])}


def metricas(recs, sin_record, filtro):
    """Pasada y noche de volcan para el subconjunto `filtro(rec)`."""
    sel = [r for r in recs if filtro(r)]
    c = collections.Counter()
    for r in sel:
        c[r["lab"]] += 1
        c[r["lab"] + "_pub"] += r["pub"]
        if r["neg_estricto"]:
            c["neg_estricto"] += 1
            c["neg_estricto_pub"] += r["pub"]
    pasada = {"n_pos": c["pos"], "recall_pos": _tasa(c["pos_pub"], c["pos"]),
              "n_neg_limpio": c["neg_limpio"], "tasa_pub_neg": _tasa(c["neg_limpio_pub"], c["neg_limpio"]),
              "n_neg_estricto_noche_volcan": c["neg_estricto"],
              "tasa_pub_neg_estricto_noche_volcan": _tasa(c["neg_estricto_pub"], c["neg_estricto"]),
              "n_far_ref": c["far_ref"], "n_sin_info": c["sin_info"],
              "pos_sin_record": sum(v for (vol, b), v in sin_record.items() if filtro({"vol": vol, "b": b}))}
    if c["sin_geometria"]:
        # V31.1: estrato aparte (MIROVA vio calor en la pasada, sin distancia). Fuera del recall y de los
        # negativos; la clave solo aparece si hay alguna, asi la salida sin estas filas queda igual.
        pasada["n_sin_geometria"] = c["sin_geometria"]
        pasada["tasa_pub_sin_geometria"] = _tasa(c["sin_geometria_pub"], c["sin_geometria"])
    noche = _noches_de_volcan(sel)
    # S238 (R16FAD-104, decision 5 del acta 16, aprobado por Nicolas el 2026-12-25). POR QUE: la «noche» es la fecha UTC y
    # junta pasadas de dia y de noche. De dia el Sol reflejado obliga a un umbral mucho mas alto: son dos problemas fisicos, y
    # un acierto nocturno tapaba la alerta diurna perdida de la misma fecha. La cifra de siempre queda igual.
    if sel and all("luz" in r for r in sel):
        noche["por_luz"] = {z: _noches_de_volcan([r for r in sel if r["luz"] == z]) for z in LUCES}
    return pasada, noche


def _filtro(vol=None, b=None):
    def f(r):
        return (vol is None or r["vol"] == vol) and (b is None or r["b"] == b)
    return f


def resumen(recs, sin_record):
    por_sensor = {}
    for b in BUCKETS + [None]:
        p, n = metricas(recs, sin_record, _filtro(b=b))
        por_sensor[b or "CUALQUIERA"] = {"pasada": p, "noche_volcan": n}
    por_volcan = {}
    for vol in VOLS:
        por_volcan[vol] = {}
        for b in BUCKETS + [None]:
            p, n = metricas(recs, sin_record, _filtro(vol=vol, b=b))
            por_volcan[vol][b or "CUALQUIERA"] = {"pasada": p, "noche_volcan": n}
    return por_sensor, por_volcan


def metrica_far_ref(recs, noche_volcan):
    out = {}
    for b in BUCKETS:
        sel = [r for r in recs if r["b"] == b and r["lab"] == "far_ref"]
        # S175 (301 y 303): la distancia de MIROVA de la tabla, y la nuestra desde el centro de MIROVA (origen
        # comun). Antes: `pc_dist` (desde el vent) contra `dist_ref` (OCR incluido), dos origenes y una vara dudosa.
        con_dist = [r for r in sel if r.get("dist_ref_tabla") is not None and r.get("d_mc") is not None]
        out[b] = {"n": len(sel),
                  "frac_far_con_cumulo": _tasa(sum(1 for r in sel if r["dc"] == "far" and (r["pc_vrp"] or 0) > 0), len(sel)),
                  "frac_publica": _tasa(sum(r["pub"] for r in sel), len(sel)),
                  "n_con_distancia": len(con_dist),
                  "n_sin_distancia_tabla": sum(1 for r in sel if r.get("dist_ref_tabla") is None),
                  # diferencia de RADIOS desde el mismo origen, no de posiciones (A93): cota inferior de la separacion
                  "frac_radio_a_2km": _tasa(sum(1 for r in con_dist if abs(r["d_mc"] - r["dist_ref_tabla"]) <= 2),
                                            len(con_dist)),
                  "origen_radios": "centro de MIROVA (volcanoes.yaml mirova_center_*); distancia de MIROVA de la tabla"}
    out["noches_crater_tapado"] = sum(1 for e in noche_volcan.values() if e["alerta"] and e["fp"])
    return out


def controles(recs, sin_record, identidad):
    ctrl = {"identidad_predicado": identidad == ([0, 1, 1, 1, 0], [1, 0]),
            "identidad_valores": identidad}
    for nombre, val in (("todo_publica", 1), ("nada_publica", 0)):
        falsos = [dict(r, pub=val) for r in recs]
        ctrl[nombre] = {b: metricas(falsos, sin_record, _filtro(b=b))[0] for b in BUCKETS}
    # AUC de la magnitud del display en V375, pos contra neg_limpio, por volcan
    rng = random.Random(7)
    real, barajado = {}, {}
    for vol in VOLS:
        sel = [r for r in recs if r["vol"] == vol and r["b"] == "VIIRS375" and r["lab"] in ("pos", "neg_limpio")]
        labs = [r["lab"] for r in sel]
        vals = [r["disp"] for r in sel]
        if labs.count("pos") < N_MIN_AUC or labs.count("neg_limpio") < N_MIN_AUC:
            continue
        real[vol] = round(auc([v for v, l in zip(vals, labs) if l == "pos"],
                              [v for v, l in zip(vals, labs) if l == "neg_limpio"]), 3)
        acc = 0.0
        for _ in range(N_BARAJADOS):
            lb = labs[:]
            rng.shuffle(lb)
            acc += auc([v for v, l in zip(vals, lb) if l == "pos"], [v for v, l in zip(vals, lb) if l == "neg_limpio"])
        barajado[vol] = round(acc / N_BARAJADOS, 3)
    ctrl["auc_real_disp_v375_por_volcan"] = real
    ctrl["auc_barajado_por_volcan"] = barajado
    pos = [1.0 for r in recs if r["lab"] == "pos"]
    neg = [0.0 for r in recs if r["lab"] == "neg_limpio"]
    ctrl["auc_oraculo"] = auc(pos, neg)
    return ctrl


def cenital_neg_v375(recs):
    c = collections.defaultdict(lambda: [0, 0])
    for r in recs:
        if r["b"] == "VIIRS375" and r["lab"] in ("pos", "neg_limpio"):
            c[f'{r["lab"]}|{zbin(r["z"])}'][0] += r["pub"]
            c[f'{r["lab"]}|{zbin(r["z"])}'][1] += 1
    return {k: {"pub": v[0], "n": v[1]} for k, v in sorted(c.items())}


def sha_git(path):
    return subprocess.run(["git", "hash-object", str(path)], capture_output=True, text=True,
                          check=True, cwd=ROOT).stdout.strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", action="store_true", help="referencia desde el snapshot del repo (sin red)")
    ap.add_argument("--inicio", default=INICIO_DEFECTO)
    ap.add_argument("--fin", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    ap.add_argument("--dest", default=str(ROOT / "experiments" / "_s140" / "_dl_referencia"))
    ap.add_argument("--out", default=str(ROOT / "experiments" / "_s140" / "banco_paridad_out.json"))
    a = ap.parse_args(argv)
    ventana = (a.inicio, a.fin)

    if a.snapshot:
        cons, ocr = SNAP_CONS, SNAP_OCR
        procedencia = {"fuente": "snapshot", "sha_cons": sha_git(SNAP_CONS), "sha_ocr": sha_git(SNAP_OCR)}
    else:
        info = bajar_remoto(Path(a.dest))
        cons = Path(info["registro_vrp_consolidado.csv"]["path"])
        ocr = Path(info["registro_vrp_ocr.csv"]["path"])
        procedencia = {"fuente": "remoto", "commit_cons": info["registro_vrp_consolidado.csv"]["sha"],
                       "commit_ocr": info["registro_vrp_ocr.csv"]["sha"]}
    procedencia["sha_respaldo_20260408"] = sha_git(RESPALDO_20260408)
    procedencia["sha_union_historica"] = sha_git(HISTORICO_RECUPERADAS)  # S150 tarea 0.1

    coords = _coords_por_volcan()
    inner = inner_desde_html()
    identidad = control_identidad_predicado()
    filas = cargar_referencia_unificada(cons, ocr)
    # S175 (F2-212 de docs/AUDIT_S175.md): el banco usa la regla D-9 decidida (SN, issue #811), como el auto-audit.
    # El valor por defecto de indexar_referencia sigue en "original" para los scripts que se reproducen tal cual.
    por_vb, noche_sensor, noche_volcan, n_ref = indexar_referencia(filas, coords, ventana, regla_minimas=MODO_MINIMAS)
    recs = cargar_nuestros(coords, inner, ventana, excluir_escenas_invalidas=True)
    etiquetar(recs, por_vb, noche_sensor, noche_volcan)
    sin_record = alertas_sin_record(por_vb, recs)
    por_sensor, por_volcan = resumen(recs, sin_record)

    banco = {
        "meta": {"ventana": list(ventana), "sha_index_html": sha_git(HTML), "referencia": procedencia,
                 "inner_radius_km": inner, "n_filas_ref_nocturnas": n_ref, "n_records_nocturnos": len(recs),
                 "etiquetas": dict(collections.Counter(r["lab"] for r in recs)),
                 "tolerancia_pareo_s": TOL_S, "regla_minimas": MODO_MINIMAS, "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "definiciones": {
                     "pos": "pasada nuestra con fila ALERTA (CONS u OCR) nocturna a +-2 min",
                     "far_ref": "pasada con fila FALSO_POSITIVO y sin ALERTA: sin informacion para el crater",
                     "neg_limpio": "fila CONS RUTINA con VRP 0 a +-2 min, sin ALERTA ni FP esa noche y sensor",
                     "neg_estricto_noche_volcan": "neg_limpio y sin ALERTA ni FP en la noche del volcan (verificador S139)",
                     "sin_info": "resto, fuera de todo denominador",
                     "noche_volcan": "pos si alguna pasada pos; neg si hay neg_limpio y ninguna pos ni far_ref; publica si alguna pasada publica",
                     "por_luz": "lo mismo con cada fecha partida en pasadas de noche y de dia (elevacion solar > 0)",
                     "nocturna": "store._reject_daytime por elevacion solar (auto_audit_weekly.es_pasada_diurna_descartada)"}},
        "por_sensor": por_sensor,
        "por_volcan": por_volcan,
        "far_ref": metrica_far_ref(recs, noche_volcan),
        "cenital_v375": cenital_neg_v375(recs),
        "alertas_sin_record": {f"{v}|{b}": n for (v, b), n in sorted(sin_record.items())},
        "controles": controles(recs, sin_record, identidad),
    }
    banco["meta"]["segundos"] = round(time.time() - T0, 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(banco, indent=1, ensure_ascii=False), encoding="utf-8")

    print(json.dumps(banco["meta"]["referencia"], ensure_ascii=False))
    print(f"ventana {ventana[0]} a {ventana[1]} | records nocturnos {len(recs)} | etiquetas {banco['meta']['etiquetas']}")
    for b in BUCKETS + ["CUALQUIERA"]:
        p, n = por_sensor[b]["pasada"], por_sensor[b]["noche_volcan"]
        print(f"{b:10s} pasada: recall {p['recall_pos']} (n {p['n_pos']}) pub_neg {p['tasa_pub_neg']} (n {p['n_neg_limpio']}) "
              f"estricto {p['tasa_pub_neg_estricto_noche_volcan']} (n {p['n_neg_estricto_noche_volcan']}) | "
              f"noche: recall {n['recall_pos']} (n {n['n_pos']}) pub_neg {n['tasa_pub_neg']} (n {n['n_neg']})"
              + "".join(f" | sólo {z}: recall {x['recall_pos']} (n {x['n_pos']}) pub_neg {x['tasa_pub_neg']} (n {x['n_neg']})"
                        for z, x in n.get("por_luz", {}).items()))
    print("controles:", {k: v for k, v in banco["controles"].items() if k not in ("todo_publica", "nada_publica")})
    print(f"listo en {banco['meta']['segundos']} s -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
