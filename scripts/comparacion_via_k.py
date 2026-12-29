#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ════════════════════════════════════════════════════════════════════
# FICHA SDA · comparacion_via_k.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Mostrar, por sensor, volcán y noche, cuánto se parecen a MIROVA el detector de producción (la vía
#                 «código MIROVA») y el anterior (K, hoy de guardia). Alimenta la pestaña «Vía, K y MIROVA» de
#                 frontend/comparacion.html. No decide nada: informa.
# Lógica        : Evalúa cada pasada con el predicado del tablero (node sobre frontend/index.html, vía
#                 scripts/banco_paridad.py), la etiqueta contra MIROVA (alerta, negativo limpio, fuera de límite, sin
#                 información) y cuenta aciertos, silencios y falsas alarmas por noche-satélite, sólo en pasadas que los
#                 dos detectores procesaron.
# Modelo/método : Conteo determinista. NO es caja negra (punto 5.5 Res.372).
# Datos entrada : Records JSON de data/mirova_equivalent y de las guardias K; caché de la historia de K (tag
#                 pre-s180-reemplazo-historia); registros públicos de MIROVA (Mirova-v1). SIN datos personales.
# Variables     : Alerta protegida (1 MW o más, lectura A), D-9 modo SN (VIIRS 375 hasta 0,05 MW no es alerta), pareo
#                 de 120 s, franja (noche o día por la elevación solar sobre el volcán, pipeline/store.py::_solar_elevation).
# Limitaciones  : Sólo juzga noches que MIROVA miró. La historia de la vía es un reproceso (S181); la de K se evaluó una
#                 vez y avisa si el predicado del tablero cambió después. El día (sólo MODIS, desde #1090) no tiene K: la
#                 guardia procesa sólo de noche, así que la franja diurna compara la vía con MIROVA y nada más (S196).
# Refs/datos    : experiments/_s183_comparacion/PROPUESTA.md; plan docs/superpowers/plans/2026-11-14-comparacion-via-k-mirova.md.
#                 Entrenamiento: No aplica (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Comparación diaria vía «código MIROVA» contra K contra MIROVA (S183).

POR QUÉ. Objetivo: comprobar que la vía nueva es la más fiable. Las vigilancias de las guardias sólo buscan una
cosa (alertas protegidas que la vía calla y K publica); esto mide el parecido completo con la misma vara para los dos
detectores. Se compara noche-satélite por noche-satélite y sólo donde los dos tienen record: una diferencia de cobertura no
es una diferencia de detección (se informa aparte, como «sin par»).

S241 (aprobado por Nicolás el 2026-12-26). La guardia K se apagó: la comparación de los dos detectores queda cerrada en su
última noche y la ventana «hoy» sigue cada día con producción contra MIROVA, sin K.

FUENTES DE K. Antes de la adopción de cada sensor (MODIS 2026-11-02, VIIRS 2026-11-11), la historia de K del tag
pre-s180-reemplazo-historia, evaluada una vez con `--construir-cache-k` (el tag pesa 176 MB y no se baja cada día en
Actions). Desde la adopción, la guardia (data/guardia_k_modis, data/guardia_k_viirs).

NOCHE Y DÍA (S196, paso 2 de docs/CAMINO_INDEPENDENCIA_MIROVA.md, E3). Desde #1090 (ficha v1.71) producción procesa MODIS
también de día, y desde S193 `auto_audit_weekly.es_pasada_diurna_descartada` deja pasar las pasadas MODIS diurnas posteriores
al primer record diurno, en nuestros records y en las filas de MIROVA. Sin separar, el día se colaba en la cuenta nocturna
por dos lados: una fila diurna de MIROVA con alerta o con calor lejos del volcán marcaba la fecha y quitaba el negativo
limpio a las pasadas nocturnas de esa fecha (8 noches MODIS del 2026-11-15 al 2026-11-23), y una pasada diurna nuestra
entraba a la fila de esa noche-satélite. Ahora cada pasada, nuestra o de
MIROVA, lleva su franja (elevación solar sobre el volcán > 0 es día, la regla de `pipeline/store.py::_solar_elevation` que el
tablero porta en `frontend/diurno.js`) y cada franja se cuenta aparte: la nocturna con la vía, K y MIROVA como antes; la
diurna de MODIS con la vía y MIROVA (`resultados["<ref>|dia|MODIS"]` y `dias`). Antes del primer record diurno no hay nada
que separar, así que los números nocturnos de esos días quedan idénticos (experiments/_s196_e3/IDENTIDAD.md).

Uso diario: python scripts/comparacion_via_k.py --cons C.csv --ocr O.csv
Caché:      python scripts/comparacion_via_k.py --construir-cache-k <carpeta con los 11 JSON del tag>
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import shutil
import statistics
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import banco_paridad as bp  # noqa: E402
from auto_audit_weekly import inicio_dia_modis  # noqa: E402
from clase_mirova import MODO_MINIMAS, alerta_protegida  # noqa: E402
from pipeline.store import _solar_elevation  # noqa: E402  (sólo se lee; A45)
from referencia_mirova_unificada import SNAP_CONS, SNAP_OCR, bajar_remoto, cargar_referencia_unificada  # noqa: E402

SENSORES = ("MODIS", "VIIRS375", "VIIRS750")
# Encendido de la vía en producción (PR #934 MODIS; #974 y #983 VIIRS). Desde ese día K es la guardia.
ADOPCION = {"MODIS": "2026-11-02", "VIIRS375": "2026-11-11", "VIIRS750": "2026-11-11"}
INICIO = "2026-03-01"           # tabla de MIROVA sana desde marzo (A119)
PROD = ROOT / "data" / "mirova_equivalent"
GUARDIA_MODIS = ROOT / "data" / "guardia_k_modis"
GUARDIA_VIIRS = ROOT / "data" / "guardia_k_viirs"
CACHE_K = ROOT / "data" / "audit_continuous" / "comparacion_k_historia_cache.json"
SALIDA = ROOT / "data" / "audit_continuous" / "comparacion_via_k.json"
TAG_K = "pre-s180-reemplazo-historia"
CAMPOS_CACHE = ["vol", "b", "sensor", "dt", "disp", "pub", "dc", "d_mc"]
CAMPOS_NOCHE = ["vol", "sat", "b", "noche", "lab_tabla", "lab_comb", "prot_tabla", "prot_comb", "vrp_mirova",
                "via_pub", "via_vrp", "via_dc", "via_dmc", "k_pub", "k_vrp", "k_dc", "k_dmc", "k_fuente"]
# Los que lee frontend/comparacion.html (guard: tests/test_comparacion_via_k_s183.py).
CAMPOS_USADOS_POR_LA_PAGINA = ["vol", "sat", "b", "noche", "lab_tabla", "lab_comb", "prot_tabla", "prot_comb",
                               "vrp_mirova", "via_pub", "via_vrp", "via_dc", "via_dmc", "k_pub", "k_vrp", "k_dc",
                               "k_dmc", "k_fuente"]
# S196: una fila por día-satélite MODIS diurno con algo que mirar. Sin K (la guardia no procesa de día). `horas`: las
# horas UTC de las pasadas diurnas de ese satélite ese día, para buscarlas en el tablero.
CAMPOS_DIA = ["vol", "sat", "b", "dia", "horas", "lab_tabla", "lab_comb", "prot_tabla", "prot_comb", "vrp_mirova",
              "via_pub", "via_vrp", "via_dc", "via_dmc"]
SENSORES_DIA = ("MODIS",)   # #1090: sólo MODIS de día; VIIRS sigue de noche (decisión de Nicolás, issue #813)
# ⚠️ S216 (A113): producción procesa también VIIRS de día (D-10, decisión de Nicolás del 2026-12-09). Sus pasadas
# diurnas ya quedan fuera de la cuenta nocturna (la franja se decide por la elevación solar, sin mirar el sensor); la
# fila diurna de la comparación sigue siendo sólo de MODIS hasta que se agregue VIIRS aquí (seguimiento, no cambia
# ninguna cifra nocturna).


def _dia_antes(fecha):
    return (datetime.strptime(fecha, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")


def ventanas(hoy, fin_k=None):
    """Las ventanas de la página, por sensor: (inicio, fin) en fecha UTC. V183-03: la historia llega hasta el día antes
    de la adopción de cada sensor y la adopción parte ese día, así cada día cae en una ventana y con una sola fuente de K
    (historia del tag antes, guardia desde), la misma que usa la franja.
    S241 (aprobado por Nicolás el 2026-12-26): la guardia K se apagó. `fin_k` = {sensor: última noche con K}; ahí termina la
    comparación de los dos detectores. POR QUÉ: con el final en «hoy» la página diría que compara hasta hoy algo que ya no
    se mide. Lo de hoy lo cuenta la ventana «hoy» (`ventana_hoy`), sólo con la vía."""
    fin = {b: min(hoy, (fin_k or {}).get(b) or hoy) for b in SENSORES}
    return {"historia": {b: (INICIO, _dia_antes(ADOPCION[b])) for b in SENSORES},
            "adopcion": {b: (ADOPCION[b], fin[b]) for b in SENSORES}}


def ventana_hoy(hoy):
    """S241: producción contra MIROVA, de noche, desde que rige la vía en cada sensor hasta hoy. Sin K."""
    return {b: (ADOPCION[b], hoy) for b in SENSORES}


def _sin_comentarios_js(src):
    """Texto JS sin comentarios (// y /* */) ni líneas en blanco ni espacios al final de línea; respeta los textos entre
    comillas simples, dobles e invertidas. F5-V302: la firma hasheaba los comentarios, así que un comentario nuevo dentro
    de mirovaEqVrp encendía el aviso de «criterio cambió» sin que cambiara nada de lo que se publica. No reconoce
    expresiones regulares literales: ninguna de las funciones firmadas tiene una con // o /* adentro (lo vigila
    tests/test_comparacion_via_k_s183.py, que compila con node lo que queda)."""
    out, i, n, cita = [], 0, len(src), None
    while i < n:
        c = src[i]
        if cita:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if c == cita:
                cita = None
            i += 1
            continue
        if c in "'\"`":
            cita = c
            out.append(c)
            i += 1
        elif src.startswith("//", i):
            while i < n and src[i] != "\n":
                i += 1
        elif src.startswith("/*", i):
            k = src.find("*/", i + 2)
            i = n if k < 0 else k + 2
            out.append(" ")
        else:
            out.append(c)
            i += 1
    lineas = (l.rstrip() for l in "".join(out).replace("\r\n", "\n").split("\n"))
    return "\n".join(l for l in lineas if l.strip())


def sha_predicado(html, cambio_detector_js, runner=None, volcanes_js=None):
    """sha256 de lo que decide si una pasada se publica en la comparación, que es lo que banco_paridad ejecuta en node:
    las constantes y funciones que extrae de frontend/index.html (USE_F5_CORE incluida, F5-112), frontend/cambio_detector.js
    que ese código carga, el propio runner de node (la regla `summit && valid && !art && disp > 0`) y el radio del cráter
    de cada volcán que lee de la lista VOLCANOES (F5-V302; desde S221 en frontend/volcanes.js, `volcanes_js`, que por
    omisión se lee del árbol: los valores no cambiaron, así que la firma tampoco). Todo sin comentarios: un comentario no cambia lo que se
    publica y no debe avisar (F5-V302). V183-01: el sha de todo index.html cambiaba con un texto de la página (un modal)
    y el aviso de «predicado cambió» quedaba encendido sin motivo. La lista de nombres se lee de banco_paridad._JS para
    no tener dos listas.

    Lo que NO entra, a propósito: las funciones de la tarjeta (latestDetection y su ventana de 48 h). La comparación no
    ejecuta la tarjeta; que la tarjeta publique con la misma regla que el runner lo vigila
    tests/test_comparacion_via_k_s183.py::test_tarjeta_publica_con_la_regla_del_banco, con datos reales."""
    runner = bp._JS if runner is None else runner
    consts = re.findall(r"constante\('(\w+)'\)", runner)
    funcs = re.findall(r"'(\w+)'", runner[runner.index("concat(") : runner.index("].map(extraer)")])
    partes = []
    for c in consts:
        m = re.search(r"const " + c + r"\s*=\s*([^;]+);", html)
        partes.append(m.group(0) if m else "SIN " + c)
    for f in funcs:
        i = html.find("function " + f + "(")
        if i < 0:
            partes.append("SIN " + f)
            continue
        j, d = html.index("{", i), 0
        for k in range(j, len(html)):
            d += {"{": 1, "}": -1}.get(html[k], 0)
            if d == 0:
                partes.append(html[i:k + 1])
                break
    partes.append(cambio_detector_js)
    partes.append(runner)
    texto = "\n".join(_sin_comentarios_js(x) for x in partes)
    radios = json.dumps(sorted(bp.inner_desde_html(volcanes_js).items()))
    return hashlib.sha256((texto + "\n" + radios).encode("utf-8")).hexdigest()


def sha_predicado_actual():
    cd = bp.HTML.parent / "cambio_detector.js"
    return sha_predicado(bp.HTML.read_text(encoding="utf-8"), cd.read_text(encoding="utf-8") if cd.exists() else "",
                         volcanes_js=bp.VOLCANES_JS.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ cuentas
def agregar_noches(pasadas):
    """Pasadas -> noche-satélite (volcán, satélite, fecha UTC). pos si alguna pasada tiene alerta de MIROVA; neg si hay un
    negativo limpio y ninguna pos ni far_ref; el resto no se juzga. Publica si alguna pasada publica."""
    g = collections.defaultdict(list)
    for r in pasadas:
        g[(r["vol"], r["sensor"], r["noche"])].append(r)
    out = {}
    for k, lst in g.items():
        labs = {r["lab"] for r in lst}
        if "pos" in labs:
            lab = "pos"
        elif "neg_limpio" in labs and "far_ref" not in labs:
            lab = "neg"
        else:
            continue
        rep = max(lst, key=lambda r: (r["pub"], r["disp"] or 0))
        out[k] = {"lab": lab, "pub": max(r["pub"] for r in lst), "prot": any(r["protegida"] for r in lst),
                  "vrp_mirova": max((r["vrp_mirova"] for r in lst if r["vrp_mirova"] is not None), default=None),
                  "vrp_nuestro": max((r["disp"] for r in lst if r["pub"]), default=None),
                  "dc": rep["dc"], "d_mc": rep["d_mc"]}
    return out


def _tasa(a, n):
    return round(a / n, 4) if n else None


def metricas(noches, pasadas):
    """TP, FN, FP, TN por noche-satélite; protegidas; cociente nuestro/MIROVA por pasada pos publicada."""
    c = collections.Counter()
    for e in noches.values():
        if e["lab"] == "pos":
            c["TP" if e["pub"] else "FN"] += 1
            if e["prot"]:
                c["prot_TP" if e["pub"] else "prot_FN"] += 1
        else:
            c["FP" if e["pub"] else "TN"] += 1
    ratios = [r["disp"] / r["vrp_mirova"] for r in pasadas
              if r["lab"] == "pos" and r["pub"] and r["vrp_mirova"] and r["disp"] is not None]
    tp, fn, fp, tn = c["TP"], c["FN"], c["FP"], c["TN"]
    return {"TP": tp, "FN": fn, "FP": fp, "TN": tn, "recall": _tasa(tp, tp + fn), "precision": _tasa(tp, tp + fp),
            "protegidas": c["prot_TP"] + c["prot_FN"], "protegidas_perdidas": c["prot_FN"],
            "mediana_cociente": round(statistics.median(ratios), 3) if ratios else None, "n_cociente": len(ratios),
            "cuartiles_cociente": ([round(q, 3) for q in statistics.quantiles(ratios, n=4)]
                                   if len(ratios) > 1 else None)}


def _sin_par(a, otro, b):
    xs = [a[x] for x in a if a[x]["b"] == b and x not in otro]
    return {"n": len(xs), "pos": sum(r["lab"] == "pos" for r in xs),
            "pos_publica": sum(r["pub"] for r in xs if r["lab"] == "pos"),
            "protegidas": sum(bool(r["protegida"]) for r in xs),
            "protegidas_publica": sum(r["pub"] for r in xs if r["protegida"])}


def comparar(via, k, b, por_volcan=True):
    """`via` y `k`: {(volcán, satélite, instante): pasada etiquetada}. Sólo cuentan las claves comunes del sensor `b`."""
    claves = sorted(x for x in via.keys() & k.keys() if via[x]["b"] == b)
    pv, pk = [via[x] for x in claves], [k[x] for x in claves]
    res = {"n_pasadas_pareadas": len(claves), "via": metricas(agregar_noches(pv), pv),
           "k": metricas(agregar_noches(pk), pk), "sin_par_via": _sin_par(via, k, b), "sin_par_k": _sin_par(k, via, b)}
    disc = []
    for x in claves:
        a, z = via[x], k[x]
        if a["lab"] == "pos" and a["protegida"] and a["pub"] != z["pub"]:
            disc.append({"vol": x[0], "sat": x[1], "dt": x[2].strftime("%Y-%m-%d %H:%M"), "vrp_mirova": a["vrp_mirova"],
                         "via_pub": a["pub"], "via_vrp": a["disp"], "via_dc": a["dc"], "via_dmc": a["d_mc"],
                         "k_pub": z["pub"], "k_vrp": z["disp"], "k_dc": z["dc"], "k_dmc": z["d_mc"]})
    res["protegidas_discordantes"] = disc
    if por_volcan:
        res["por_volcan"] = {}
        for vol in bp.VOLS:
            cv_ = [x for x in claves if x[0] == vol]
            if cv_:
                a_, z_ = [via[x] for x in cv_], [k[x] for x in cv_]
                res["por_volcan"][vol] = {"via": metricas(agregar_noches(a_), a_),
                                          "k": metricas(agregar_noches(z_), z_)}
    return res


# ------------------------------------------------------------------ evaluación y etiquetado
def filtrar_records_k(records):
    """K puro (sin la clave `via_codigo_mirova`) desde INICIO y anterior al día de la adopción de su sensor."""
    out = []
    for r in records:
        b = bp.bucket(r.get("sensor"))
        d = (r.get("datetime_utc") or "")[:10]
        if b is None or "via_codigo_mirova" in r or not (INICIO <= d < ADOPCION[b]):
            continue
        out.append(r)
    return out


def evaluar(data_dir, coords, inner, ventana):
    """Pasadas nocturnas de una carpeta con los 11 JSON, con lo que el tablero muestra (disp) y si publica (pub)."""
    return bp.cargar_nuestros(coords, inner, ventana, data=data_dir)


def escenas_sin_medir(data_dir):
    """{(volcán, satélite, "AAAA-MM-DD HH:MM")} de las escenas que la vía dejó sin medir
    (`diag_codigo_mirova.motivo_vacio`, PR #1005). El tablero ya no las cuenta como pasadas sin anomalía; aquí salen del
    pareo y quedan como pasada sin par: no es un silencio ni una noche tranquila bien callada, es una escena sin dato."""
    out = set()
    for vol in bp.VOLS:
        d = json.loads((Path(data_dir) / f"{vol}.json").read_text(encoding="utf-8"))
        for r in d.get("records", []):
            if bp.es_escena_invalida(r):      # S251: la regla del banco, que suma la media escena de MODIS sin el cráter a la vista
                out.add((vol, r.get("sensor"), r.get("datetime_utc")))
    return out


def quitar_escenas_sin_medir(pasadas, sin_medir):
    return [p for p in pasadas if (p["vol"], p["sensor"], p["dt"].strftime("%Y-%m-%d %H:%M")) not in sin_medir]


def construir_cache_k(carpeta_tag, out, hoy):
    coords, inner = bp._coords_por_volcan(), bp.inner_desde_html()
    tmp = Path(tempfile.mkdtemp(prefix="s183_cache_"))
    try:
        for vol in bp.VOLS:
            d = json.loads((Path(carpeta_tag) / f"{vol}.json").read_text(encoding="utf-8"))
            (tmp / f"{vol}.json").write_text(json.dumps({"records": filtrar_records_k(d.get("records", []))}),
                                             encoding="utf-8")
        pas = evaluar(tmp, coords, inner, (INICIO, hoy))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    filas = [[p["vol"], p["b"], p["sensor"], p["dt"].strftime("%Y-%m-%d %H:%M"), p["disp"], p["pub"], p["dc"], p["d_mc"]]
             for p in pas]
    meta = {"generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tag": TAG_K,
            "sha_index_html": bp.sha_git(bp.HTML), "sha_predicado": sha_predicado_actual(), "n": len(filas), "inicio": INICIO, "adopcion": ADOPCION,
            "nota": "K puro del tag, evaluado con el predicado del tablero de ese sha; sólo pasadas nocturnas"}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps({"meta": meta, "campos": CAMPOS_CACHE, "filas": filas}, separators=(",", ":")),
                         encoding="utf-8")
    return meta


def cargar_cache_k(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    campos = d.get("campos", CAMPOS_CACHE)
    out = []
    for f in d.get("filas", d.get("pasadas", [])):
        r = dict(zip(campos, f))
        r["dt"] = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        r["noche"] = r["dt"].strftime("%Y-%m-%d")
        r["vol"], r["b"] = r["vol"], r["b"]
        out.append(r)
    return out, d.get("meta", {})


def avisos_cache(meta_cache, sha_actual):
    s = meta_cache.get("sha_predicado")
    if s == sha_actual:
        return []
    # S243: lo lee cualquiera en comparacion.html, así que va sin códigos (están en meta.cache_k y meta.sha_predicado). Arreglo:
    # --construir-cache-k con los JSON del tag. El criterio puede cambiar sin mover la columna (el 2026-12-27, 0 de 29.063).
    fecha = str(meta_cache.get("generado_utc") or "")[:10]
    cuando = "el " + fecha if fecha else "hace un tiempo"
    return [f"La historia del detector anterior se calculó {cuando}. Después cambió el código que decide qué se publica y falta "
            f"repetir ese cálculo: la columna «anterior» podría variar. La de hoy no se ve afectada."]


def etiquetar(pasadas, ref):
    """Copia etiquetada de las pasadas contra una referencia indexada (banco_paridad.indexar_referencia)."""
    por_vb, ns, nv, _ = ref
    out = [dict(p) for p in pasadas]
    bp.etiquetar(out, por_vb, ns, nv)
    for r in out:
        al = [f for f in bp.parear(por_vb.get((r["vol"], r["b"]), []), r["dt"]) if bp.es_alerta(f["tipo"])]
        tab = [f["vrp_mw"] for f in al if f["source"] == "CONS" and f["vrp_mw"] is not None]
        todos = [f["vrp_mw"] for f in al if f["vrp_mw"] is not None]
        r["vrp_mirova"] = max(tab) if tab else (max(todos) if todos else None)
        r["protegida"] = r["lab"] == "pos" and any(alerta_protegida(f) for f in al)
    return out


def _indice(pasadas, b, ini, fin):
    return {(p["vol"], p["sensor"], p["dt"]): p for p in pasadas if p["b"] == b and ini <= p["noche"] <= fin}


def serie_k(historia, guardia):
    """K continuo para la franja: la historia antes del día de la adopción de cada sensor, la guardia desde ese día. Sin
    este corte, una noche entre el inicio de la guardia y la adopción tendría dos K y se contaría dos veces."""
    return ([p for p in historia if p["noche"] < ADOPCION[p["b"]]]
            + [p for p in guardia if p["noche"] >= ADOPCION[p["b"]]])


# ------------------------------------------------------------------ franja: noche o día (S196)
def es_dia(lat, lon, dt):
    """POR QUÉ: de día el infrarrojo medio suma luz solar reflejada y MIROVA usa otros umbrales; una alerta diurna no es
    la misma pregunta que una nocturna. Día = Sol sobre el horizonte del volcán (elevación > 0), la misma regla y la misma
    fórmula que la compuerta de `pipeline/store.py::_reject_daytime` y que `frontend/diurno.js`."""
    return _solar_elevation(lat, lon, dt) > 0


def pasadas_de_franja(pasadas, coords, dia):
    """Pasadas nuestras de una franja. De día sólo los sensores con rama diurna en producción (SENSORES_DIA)."""
    out = []
    for p in pasadas:
        d = es_dia(*coords[p["vol"]], p["dt"])
        if d == dia and (not dia or p["b"] in SENSORES_DIA):
            out.append(p)
    return out


def filas_ref_de_franja(filas, coords, dia):
    """Filas de MIROVA de una franja, ANTES de indexarlas. POR QUÉ antes: `indexar_referencia` resume la referencia por
    fecha (¿hubo alerta ese día en ese sensor?) y ese resumen decide el negativo limpio; si entra una alerta diurna, las
    pasadas nocturnas de la misma fecha dejan de ser negativos limpios. Filtrar después no lo arregla."""
    out = []
    for f in filas:
        if f["volcano"] not in coords:
            continue
        dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        d = es_dia(*coords[f["volcano"]], dt)
        if d == dia and (not dia or f["sensor_bucket"] in SENSORES_DIA):
            out.append(f)
    return out


def comparar_dia(via, b):
    """Sólo la vía contra MIROVA: la franja diurna (no hay K de día) y, S241, la ventana nocturna «hoy». `via`: {(volcán, satélite, instante): pasada}."""
    pv = [via[x] for x in sorted(via) if via[x]["b"] == b]
    res = {"n_pasadas": len(pv), "via": metricas(agregar_noches(pv), pv),
           "etiquetas": dict(collections.Counter(p["lab"] for p in pv)), "por_volcan": {}}
    for vol in bp.VOLS:
        a_ = [p for p in pv if p["vol"] == vol]
        if a_:
            res["por_volcan"][vol] = {"via": metricas(agregar_noches(a_), a_), "n_pasadas": len(a_)}
    return res


def filas_dias(series, ini, hoy):
    """Una fila por día-satélite diurno con algo que mirar (alerta de MIROVA en alguna referencia o la vía publica).
    `series[ref]` = pasadas diurnas de la vía etiquetadas contra esa referencia."""
    n = {ref: agregar_noches(v) for ref, v in series.items()}
    horas = collections.defaultdict(set)
    for v in series.values():
        for p in v:
            horas[(p["vol"], p["sensor"], p["noche"])].add(p["dt"].strftime("%H:%M"))
    filas = []
    for key in sorted(set().union(*[x.keys() for x in n.values()]) if n else (), key=lambda x: (x[2], x[0], x[1])):
        vol, sat, dia = key
        if not (ini <= dia <= hoy):
            continue
        lab = {ref: (n[ref].get(key) or {}).get("lab") for ref in series}
        prot = {ref: int(bool((n[ref].get(key) or {}).get("prot"))) for ref in series}
        v = n["combinado"].get(key) or n["tabla"].get(key)
        if not ("pos" in lab.values() or (v and v["pub"])):
            continue
        vm = [(n[r].get(key) or {}).get("vrp_mirova") for r in ("tabla", "combinado")]
        filas.append([vol, sat, bp.bucket(sat), dia, sorted(horas[key]), lab.get("tabla"), lab.get("combinado"),
                      prot.get("tabla"), prot.get("combinado"), next((x for x in vm if x is not None), None),
                      v["pub"] if v else None, v["vrp_nuestro"] if v else None, v["dc"] if v else None,
                      v["d_mc"] if v else None])
    return {"campos": CAMPOS_DIA, "filas": filas}


def filas_noches(series, hoy):
    """Una fila por noche-satélite con algo que mirar: alerta de MIROVA en alguna referencia o algún detector publica.
    `series[ref] = (via_etiquetadas, k_etiquetadas)`, con K ya armado (historia antes de la adopción, guardia desde)."""
    nv = {ref: agregar_noches(v) for ref, (v, _) in series.items()}
    nk = {ref: agregar_noches(k) for ref, (_, k) in series.items()}
    claves = set()
    for ref in series:
        claves |= nv[ref].keys() | nk[ref].keys()
    filas = []
    for key in sorted(claves, key=lambda x: (x[2], x[0], x[1])):
        vol, sat, noche = key
        if not (INICIO <= noche <= hoy):
            continue
        b = bp.bucket(sat)
        lab = {ref: (nv[ref].get(key) or nk[ref].get(key) or {}).get("lab") for ref in series}
        prot = {ref: int(bool((nv[ref].get(key) or nk[ref].get(key) or {}).get("prot"))) for ref in series}
        v, k = nv["combinado"].get(key) or nv["tabla"].get(key), nk["combinado"].get(key) or nk["tabla"].get(key)
        if not ("pos" in lab.values() or (v and v["pub"]) or (k and k["pub"])):
            continue
        vm = [(nv[r].get(key) or nk[r].get(key) or {}).get("vrp_mirova") for r in ("tabla", "combinado")]
        filas.append([vol, sat, b, noche, lab.get("tabla"), lab.get("combinado"), prot.get("tabla"),
                      prot.get("combinado"), next((x for x in vm if x is not None), None),
                      v["pub"] if v else None, v["vrp_nuestro"] if v else None, v["dc"] if v else None,
                      v["d_mc"] if v else None, k["pub"] if k else None, k["vrp_nuestro"] if k else None,
                      k["dc"] if k else None, k["d_mc"] if k else None,
                      ("historia" if noche < ADOPCION[b] else "guardia") if k else None])
    return {"campos": CAMPOS_NOCHE, "filas": filas}


# ------------------------------------------------------------------ D-9: las cinco lecturas (S198, F7-V501)
def variantes_d9(refs, coords, total, vents, via_noche, guardia_noche, hist_noche, resultados):
    """La franja nocturna de cada referencia contada con cada lectura de D-9 (docs/MISSION.md, regla 5): SN decidida, SE,
    original y las dos con umbral 0,04 (`banco_paridad_variantes_d9.VARIANTES_D9`, una sola definición, #1115).

    POR QUÉ. D-9 exige que cada evaluación informe las cinco y diga si algo cambia; esta comparación sólo contaba SN. Sólo
    los sensores que la regla toca (`clase_mirova.SENSORES_MINIMA`, VIIRS 375): en MODIS y VIIRS 750 las cinco dan lo
    mismo por construcción, y la etiqueta de una pasada depende sólo de las filas de su volcán y sensor, así que
    etiquetar sólo esas pasadas da las mismas etiquetas. La franja diurna es sólo MODIS: no entra. Sin `por_volcan`,
    para no inflar el JSON que baja la página. Control: la decidida tiene que reproducir `resultados` (sin `por_volcan`)."""
    from banco_paridad_variantes_d9 import VARIANTE_DECIDIDA, VARIANTES_D9
    from clase_mirova import SENSORES_MINIMA

    def sel(ps):
        return [p for p in ps if p["b"] in SENSORES_MINIMA]

    vn, gn, hn = sel(via_noche), sel(guardia_noche), sel(hist_noche)
    out = {}
    for nombre, modo, umbral in VARIANTES_D9:
        res = {}
        for ref, fil in refs.items():
            idx = bp.indexar_referencia(filas_ref_de_franja(fil, coords, False), coords, total, regla_minimas=modo,
                                        umbral_minima_mw=umbral)
            v_l, g_l, h_l = etiquetar(vn, idx), etiquetar(gn, idx), etiquetar(hn, idx)
            for vent, por_b in vents.items():
                for b in SENSORES_MINIMA:
                    if b not in por_b:
                        continue
                    ini, fin = por_b[b]
                    k_l = h_l if vent == "historia" else g_l
                    res[f"{ref}|{vent}|{b}"] = comparar(_indice(v_l, b, ini, fin), _indice(k_l, b, ini, fin), b,
                                                        por_volcan=False)
        out[nombre] = {"modo": modo, "umbral_minima_mw": umbral, "resultados": res}
    dec = out[VARIANTE_DECIDIDA]["resultados"]
    coincide = all(k in resultados and dec[k] == {c: v for c, v in resultados[k].items() if c != "por_volcan"}
                   for k in dec)
    return {"variante_decidida": VARIANTE_DECIDIDA, "sensores": list(SENSORES_MINIMA),
            "nota": ("informa, no decide: la franja nocturna con las cinco lecturas de D-9; MODIS y VIIRS 750 no "
                     "cambian (la regla sólo toca VIIRS 375)"),
            "variantes": out, "decidida_coincide_con_resultados": coincide}


# ------------------------------------------------------------------ principal
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prod", default=str(PROD))
    ap.add_argument("--guardia-modis", default=str(GUARDIA_MODIS))
    ap.add_argument("--guardia-viirs", default=str(GUARDIA_VIIRS))
    ap.add_argument("--cache-k", default=str(CACHE_K))
    ap.add_argument("--construir-cache-k", metavar="CARPETA_TAG")
    ap.add_argument("--cons", help="consolidado de Mirova-v1 (por defecto el snapshot del repo)")
    ap.add_argument("--ocr")
    ap.add_argument("--remoto", metavar="CARPETA", help="bajar consolidado y OCR del remoto de Mirova-v1")
    ap.add_argument("--sin-capas-historicas", action="store_true", help="sin respaldo ni filas recuperadas (pruebas)")
    ap.add_argument("--hoy", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    ap.add_argument("--out", default=str(SALIDA))
    a = ap.parse_args(argv)

    if a.construir_cache_k:
        meta = construir_cache_k(a.construir_cache_k, a.cache_k, a.hoy)
        print("caché de K:", meta)
        return 0

    coords, inner = bp._coords_por_volcan(), bp.inner_desde_html()
    sha = bp.sha_git(bp.HTML)
    sha_pred = sha_predicado_actual()
    cons, ocr, proc = Path(a.cons or SNAP_CONS), Path(a.ocr or SNAP_OCR), {"fuente": "archivo"}
    if a.remoto:
        info = bajar_remoto(Path(a.remoto))
        cons, ocr = Path(info["registro_vrp_consolidado.csv"]["path"]), Path(info["registro_vrp_ocr.csv"]["path"])
        proc = {"fuente": "remoto", "commit_cons": info["registro_vrp_consolidado.csv"]["sha"],
                "commit_ocr": info["registro_vrp_ocr.csv"]["sha"]}
    elif a.cons is None:
        proc = {"fuente": "snapshot"}
    capas = {"respaldo_path": None, "historico_path": None} if a.sin_capas_historicas else {}
    filas_ref = cargar_referencia_unificada(cons, ocr, **capas)
    refs = {"tabla": [f for f in filas_ref if f["source"] == "CONS"], "combinado": filas_ref}
    total = (INICIO, a.hoy)

    sin_medir = escenas_sin_medir(a.prod)
    via_todas = evaluar(a.prod, coords, inner, total)
    via = quitar_escenas_sin_medir(via_todas, sin_medir)
    guardia = ([p for p in evaluar(a.guardia_modis, coords, inner, total) if p["b"] == "MODIS"]
               + [p for p in evaluar(a.guardia_viirs, coords, inner, total) if p["b"] != "MODIS"])
    hist, meta_cache = cargar_cache_k(a.cache_k)
    fin_k = {b: max((p["noche"] for p in guardia if p["b"] == b), default=None) for b in SENSORES}
    vents, vent_hoy = ventanas(a.hoy, fin_k), ventana_hoy(a.hoy)

    # S196: cada franja se cuenta aparte (docstring, «NOCHE Y DÍA»). La guardia y el caché de K son sólo nocturnos (la
    # guardia no procesa de día; el caché se construyó con el filtro nocturno), pero se filtran igual: si un día la
    # guardia procesara de día, sus pasadas diurnas no deben colarse en la cuenta nocturna.
    via_noche, via_dia = pasadas_de_franja(via, coords, False), pasadas_de_franja(via, coords, True)
    guardia_noche, hist_noche = pasadas_de_franja(guardia, coords, False), pasadas_de_franja(hist, coords, False)
    inicio_dia = inicio_dia_modis(a.prod)
    dia_desde = inicio_dia.strftime("%Y-%m-%d") if inicio_dia else None

    resultados, series, series_dia = {}, {}, {}
    for nombre, fil in refs.items():
        idx = bp.indexar_referencia(filas_ref_de_franja(fil, coords, False), coords, total, regla_minimas=MODO_MINIMAS)
        v_l, g_l, h_l = etiquetar(via_noche, idx), etiquetar(guardia_noche, idx), etiquetar(hist_noche, idx)
        for vent, por_b in vents.items():
            for b, (ini, fin) in por_b.items():
                k_l = h_l if vent == "historia" else g_l
                resultados[f"{nombre}|{vent}|{b}"] = comparar(_indice(v_l, b, ini, fin), _indice(k_l, b, ini, fin), b)
        for b, (ini, fin) in vent_hoy.items():
            resultados[f"{nombre}|hoy|{b}"] = comparar_dia(_indice(v_l, b, ini, fin), b)
        series[nombre] = (v_l, serie_k(h_l, g_l))
        if dia_desde:
            idx_d = bp.indexar_referencia(filas_ref_de_franja(fil, coords, True), coords, (dia_desde, a.hoy),
                                          regla_minimas=MODO_MINIMAS)
            vd_l = etiquetar([p for p in via_dia if dia_desde <= p["noche"] <= a.hoy], idx_d)
            for b in SENSORES_DIA:
                resultados[f"{nombre}|dia|{b}"] = comparar_dia(_indice(vd_l, b, dia_desde, a.hoy), b)
            series_dia[nombre] = vd_l

    ult_tabla = max((f["fecha_utc"] for f in refs["tabla"]), default=None)
    guardia_hasta = max((p["noche"] for p in guardia), default=None)
    salida = {"meta": {"generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "hoy": a.hoy,
                       "sha_index_html": sha, "sha_predicado": sha_pred, "referencia": proc, "regla_minimas": MODO_MINIMAS, "adopcion": ADOPCION,
                       "ventanas": {"hoy": vent_hoy, **vents}, "ultima_fila_tabla_mirova": ult_tabla, "guardia_hasta": guardia_hasta,
                       "via_escenas_sin_medir_fuera": len(via_todas) - len(via),
                       "franjas": {"regla": "día si la elevación solar sobre el volcán es mayor que 0 "
                                            "(pipeline/store.py::_solar_elevation); de día sólo " + ", ".join(SENSORES_DIA),
                                   "dia_desde": dia_desde,
                                   "dia_desde_utc": inicio_dia.isoformat() if inicio_dia else None,
                                   "via_pasadas_noche": len(via_noche), "via_pasadas_dia": len(via_dia)},
                       "cache_k": {k: meta_cache.get(k) for k in ("tag", "sha_predicado", "generado_utc", "n")},
                       "avisos": avisos_cache(meta_cache, sha_pred)},
              "resultados": resultados, "noches": filas_noches(series, a.hoy),
              "dias": filas_dias(series_dia, dia_desde, a.hoy) if dia_desde else {"campos": CAMPOS_DIA, "filas": []}}
    # S198 (F7-V501): al final, para que lo de la lectura decidida quede escrito igual que antes.
    salida["variantes_d9"] = variantes_d9(refs, coords, total, vents, via_noche, guardia_noche, hist_noche, resultados)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for clave in sorted(resultados):
        if clave.startswith(("tabla|dia|", "tabla|hoy|")):
            r = resultados[clave]
            print(f"{clave:28s} pasadas {r['n_pasadas']:5d} | vía rec {r['via']['recall']} prec {r['via']['precision']} "
                  f"prot -{r['via']['protegidas_perdidas']} de {r['via']['protegidas']} | etiquetas {r['etiquetas']}")
        elif clave.startswith("tabla|"):
            r = resultados[clave]
            print(f"{clave:28s} pares {r['n_pasadas_pareadas']:6d} | vía rec {r['via']['recall']} prec "
                  f"{r['via']['precision']} prot -{r['via']['protegidas_perdidas']} | K rec {r['k']['recall']} prec "
                  f"{r['k']['precision']} prot -{r['k']['protegidas_perdidas']}")
    vd9 = salida["variantes_d9"]
    print(f"D-9, cinco lecturas (informa) | la decidida reproduce resultados: {vd9['decidida_coincide_con_resultados']}")
    for nombre, v in vd9["variantes"].items():
        for clave in sorted(v["resultados"]):
            if clave.startswith("tabla|"):
                r = v["resultados"][clave]
                print(f"  [{nombre}] {clave:24s} vía TP {r['via']['TP']} FN {r['via']['FN']} FP {r['via']['FP']} TN "
                      f"{r['via']['TN']} prot -{r['via']['protegidas_perdidas']} de {r['via']['protegidas']} | K TP "
                      f"{r['k']['TP']} FN {r['k']['FN']} FP {r['k']['FP']} TN {r['k']['TN']}")
    print(f"noches {len(salida['noches']['filas'])} | avisos {salida['meta']['avisos']} -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
