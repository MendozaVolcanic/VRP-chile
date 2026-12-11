# -*- coding: utf-8 -*-
"""Evaluador del segundo intento de la zona A del laboratorio (MEJ-5) contra la capa SWIR propia (S220).

ESCRITO ANTES DE CORRER EL LABORATORIO EN LA VENTANA DEL SEGUNDO INTENTO. El criterio está sellado en
`experiments/_s220_lab_swir/PREREGISTRO.md`; la prueba `tests/test_lab_swir_segundo_intento_s220.py` compara el
sha256 de este archivo (fin de línea normalizado) con el que declara el preregistro.

POR QUÉ existe. El primer intento (S194 a S204) juzgó la zona A contra NHI-v1 (índice SWIR por escena, sin posición) y
dio NO CUMPLE con poco poder. Desde el 2026-11-10 hay una capa SWIR propia (`data/swir/<Volcán>/escenas.json`,
Sentinel 2 y Landsat 8/9, piso A = réplica de Massimetti et al. 2020) que guarda la POSICIÓN de cada píxel caliente.
Con eso la pregunta física se contesta en el lugar: ¿hay una fuente de alta temperatura donde el laboratorio vio calor
en una noche en que producción (y MIROVA) no publicó nada? Y se compara con lo que daría el azar: la misma vara
aplicada a posiciones sorteadas en la región donde la zona A puede alertar.

QUÉ HACE, en piezas puras que prueba el archivo de pruebas con datos sintéticos:
  1. `leer_pasadas` + `publicar`: el cargador de la vara. Arregla el defecto R6FN-102 / R6FN-V201 del primer intento:
     el cargador sellado de S194 descartaba las pasadas diurnas con la regla del PERFIL ACTIVO (producción, que abrió
     el día de MODIS en noviembre y el de VIIRS el 2026-12-09), así que las pasadas diurnas de producción quedaban sin
     par en el laboratorio (sólo de noche) y la cobertura desigual invalidaba la vara sola. Aquí las dos series pasan
     por la MISMA regla, la del laboratorio: sólo pasadas con elevación solar <= 0 en el centro del volcán
     (`pipeline/store.py::_solar_elevation`, el mismo punto y la misma fórmula con que el almacén rechaza el día).
  2. `clasificar_noches` (la del evaluador sellado S194, sin cambios): S, N, A, P y cobertura igual por noche.
  3. `unidades`: una unidad por noche de la clase pedida, en la posición de la pasada publicada de mayor VRP.
  4. `parear_escenas` y `juzgar`: cada unidad toma las escenas SWIR de una fecha (la de la noche, si no la anterior,
     si no la siguiente; cada fecha una sola vez) y recibe CONFIRMADA, FALSA o SIN DATO en un disco de radio
     `radio_juicio_km` en torno a su posición.
  5. `q_nulo` y `p_poisson_binomial`: para cada unidad juzgada, la probabilidad de CONFIRMADA de un disco igual en una
     posición sorteada en la región nula (zona A dentro de la caja sensible), con las mismas escenas; el número de
     CONFIRMADAS observadas se compara con esa suma de Bernoulli (prueba exacta de una cola).
  6. `veredicto`: controles (cobertura, producción sin cambio, nulo, sensibilidad), poder y reglas, en ese orden.

Uso:
  python experiments/_s220_lab_swir/evaluar_swir.py contar  --lab <p250> --prod <sinzona> --swir-commit SHA \
      --fin F --out c.json
  python experiments/_s220_lab_swir/evaluar_swir.py evaluar --lab <p250> --prod <sinzona> --publicado <mirova_eq> \
      --swir-commit SHA --fin F --out r.json
`evaluar` se niega a correr si no se cumple la regla de parada (S220 g4). La vía rápida (anexo A) usa `via_rapida.py`.
`contar` es ciego: dice cuántas unidades son elegibles (hay una escena limpia que contiene el disco) sin mirar ningún
píxel caliente. Es lo único que se mira entre tandas (regla de parada del preregistro §6).
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import math
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def _cargar_modulo(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# El evaluador sellado del primer intento: se reusan sus piezas puras (clasificar_noches, _hav_km) sin tocarlas.
E = _cargar_modulo(ROOT / "experiments" / "_s194_lab_zona_a" / "evaluar.py", "evaluar_s194_para_s220")

# ------------------------------------------------------------------------------------------------ valores sellados
VENTANA_INICIO = "2026-11-27"     # primera noche que ninguna vara miró (el primer intento terminó el 2026-11-26)
FECHA_LIMITE = "2027-04-30"       # última noche posible del análisis (regla de parada, preregistro §6)
VOLCANES_ZONA_A = tuple(E.VOLCANES_ZONA_A)          # los 10 de la zona A (Cordón Caulle fuera, D6)
VOLCAN_APARTE = "PlanchonPeteroa"                   # hipótesis secundaria pre-especificada (preregistro §8)
VOLCANES_PRIMARIOS = tuple(v for v in VOLCANES_ZONA_A if v != VOLCAN_APARTE)
ALFA = 0.05
PROP_MIN_CONFIRMADAS = 0.5        # CUMPLE exige que al menos la mitad de las unidades juzgadas se confirme
J_OBJETIVO = 10                   # unidades S elegibles en los volcanes con fuente para analizar (poder, §5)
J_MIN = 8                         # unidades S juzgadas mínimas en el conjunto que vota; bajo esto: SIN PODER
J_MIN_APARTE = 4                  # Planchón-Peteroa vota sola con al menos 4 unidades juzgadas
SENS_MIN = 0.5                    # sensibilidad mínima de la vara sobre lo que publica producción (control C2)
N_MIN_SENS = 5                    # unidades A juzgadas mínimas por volcán para medir su sensibilidad
MIN_ESCENAS_CON_FUENTE = 2        # volcán «con fuente»: escenas con píxel caliente del piso A en la región nula
MAX_FRAC_COBERTURA_DESIGUAL = 0.05
MIN_FRAC_PAR_PUBLICADO = 0.95     # control C3: producción del brazo sin zona contra lo publicado
MIN_FRAC_MISMO_ESTADO = 0.95
MAX_FRAC_NULO_SIGNIFICATIVO = 2 * ALFA   # control C1: réplicas del nulo con p < ALFA
N_REPLICAS_NULO = 200
N_SORTEOS = 2000
SEMILLA = 220
ORDEN_FECHAS = (0, -1, 1)         # fecha de la escena respecto de la noche: la misma, la tarde anterior, la siguiente
MIN_FRAC_VALIDO = 0.95            # escena limpia: >= 95 % de la caja con dato y <= 10 % de nube en la caja
MAX_FRAC_NUBE = 0.10
L_NADIR_KM = {"VIIRS375": 0.375, "VIIRS750": 0.75, "MODIS": 1.0}   # lado del píxel en el nadir
MARGEN_KM = 0.5                   # margen de posición del disco (parámetro de diseño, no un valor instrumental)
LADO_CAJA_SENSIBLE_KM = 5.0       # región nula: zona A dentro de un cuadrado de 5 km centrado en el cráter

CUMPLE, SENAL_PARCIAL, NO_CUMPLE = "CUMPLE", "SEÑAL PARCIAL", "NO CUMPLE"
SIN_PODER, INVALIDO, VARA_INSENSIBLE = "SIN PODER", "INVALIDO POR INSTRUMENTO", "SIN DATO: VARA INSENSIBLE"
CONFIRMADA, FALSA, SIN_DATO = "CONFIRMADA", "FALSA", "SIN DATO"


# ------------------------------------------------------------------------------------------------ 1. cargador
def _solar_elevation(lat, lon, dt):
    sys.path.insert(0, str(ROOT))
    from pipeline.store import _solar_elevation as f
    return f(lat, lon, dt.replace(tzinfo=None))


def es_nocturna(lat, lon, dt):
    """La regla del laboratorio (sólo noche, `enable_daytime_*: false`): el almacén rechaza el record si la elevación
    solar en el centro del volcán es mayor que 0 (`pipeline/store.py::_reject_daytime`). La misma regla para las dos
    series, independiente del perfil activo: ése es el arreglo."""
    return _solar_elevation(lat, lon, dt) <= 0


def _bucket(sensor):
    s = sensor or ""
    if s.startswith("MODIS"):
        return "MODIS"
    if s.endswith("_750"):
        return "VIIRS750"
    if s.startswith("VIIRS"):
        return "VIIRS375"
    return None


def _invalida(r):
    return bool((r.get("diag_codigo_mirova") or {}).get("motivo_vacio"))


def leer_pasadas(directorio, inicio, fin, volcanes, coords):
    """Pasadas nocturnas de los JSON por volcán: (recs, records). `coords`: {vol: (lat, lon)} de volcanoes.yaml.
    Cada rec: {vol, sensor, b, dt, invalida, lat, lon, vrp, zen}; `records[i]` es el record crudo de recs[i] (para el
    predicado del tablero). Falta un JSON: error (sin datos no hay medición)."""
    recs, crudos = [], []
    for vol in volcanes:
        ruta = Path(directorio) / ("%s.json" % vol)
        if not ruta.exists():
            raise FileNotFoundError("falta %s" % ruta)
        d = json.loads(ruta.read_text(encoding="utf-8"))
        for r in (d["records"] if isinstance(d, dict) else d):
            b = _bucket(r.get("sensor"))
            t = r.get("datetime_utc") or ""
            if b is None or not (inicio <= t[:10] <= fin):
                continue
            try:
                dt = datetime.strptime(t, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if not es_nocturna(coords[vol][0], coords[vol][1], dt):
                continue
            recs.append({"vol": vol, "sensor": r.get("sensor"), "b": b, "dt": dt, "invalida": _invalida(r),
                         "lat": r.get("final_hotspot_lat"), "lon": r.get("final_hotspot_lon"),
                         "vrp": float(r.get("vrp_mw") or 0.0), "zen": r.get("sensor_zenith_deg")})
            crudos.append((vol, r))
    return recs, crudos


def publicar(recs, crudos, correr=None):
    """Marca `pub` con el predicado del tablero ejecutado con node (`banco_paridad.correr_node`, nunca portado)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import banco_paridad as bp
    correr = correr or bp.correr_node
    inner = bp.inner_desde_html()
    casos = []
    for vol, r in crudos:
        slim = {k: r.get(k) for k in bp.CAMPOS_JS if k != "anomaly_pixels"}
        if r.get("f5_core_vrp_mw") is None:
            slim["anomaly_pixels"] = [{k: p.get(k) for k in ("lat", "lon", "vrp_mw", "bt_k")}
                                      for p in (r.get("anomaly_pixels") or [])]
        casos.append([slim, inner[vol]])
    pred = correr(casos) if casos else []
    for rec, p in zip(recs, pred):
        rec["pub"] = bool(p[4])
    return recs


def coords_volcanes():
    import yaml
    with open(ROOT / "volcanoes.yaml", encoding="utf-8") as fh:
        return {v["name"]: (float(v["lat"]), float(v["lon"])) for v in yaml.safe_load(fh)["volcanoes"] if "lat" in v}


def anclas():
    """{vol: (lat, lon, inner_km)}: el centro de la zona A (get_detection_anchor, el cráter) y su radio."""
    return E.anclas_reales()


# ------------------------------------------------------------------------------------------------ 2 y 3. unidades
def unidades(noches, clases, volcanes):
    """Una unidad por (vol, noche) de clase en `clases`, en la posición de la pasada publicada de mayor VRP (empate: la
    más temprana) del perfil que publica: el laboratorio en S, producción (brazo sin zona) en A. Sin posición: fuera."""
    out = []
    for (vol, n), info in sorted(noches.items()):
        if vol not in volcanes or info["clase"] not in clases:
            continue
        lado = 1 if info["clase"] in ("A", "P") else 0
        pubs = [par[lado] for par in info["pares"] if par[lado].get("pub") and par[lado].get("lat") is not None]
        if not pubs:
            continue
        p = sorted(pubs, key=lambda x: (-x["vrp"], x["dt"]))[0]
        out.append({"vol": vol, "noche": n, "clase": info["clase"], "lat": float(p["lat"]), "lon": float(p["lon"]),
                    "b": p["b"], "zen": p.get("zen"), "dt": p["dt"]})
    return out


def radio_juicio_km(b, zen):
    """Media diagonal del píxel en el terreno (lado en el nadir por la raíz del factor de área 1/cos^3 del cenit,
    `pipeline/scan_geometry.area_factor_from_zenith`) más el margen de posición. Sin cenit: el del nadir."""
    z = 0.0 if zen is None else min(abs(float(zen)), 70.0)
    lado = L_NADIR_KM[b] * math.sqrt(1.0 / math.cos(math.radians(z)) ** 3)
    return MARGEN_KM + lado * math.sqrt(2.0) / 2.0


# ------------------------------------------------------------------------------------------------ 4. vara SWIR
def cargar_escenas(directorio, volcanes):
    """{vol: [escena]} desde <dir>/<Volcán>/escenas.json (esquema de la capa S216). Cada escena: {fecha (date), dt,
    error, limpia, centro (lat, lon), semilado_km, calientes: array (n, 2) de lat, lon del piso A}."""
    out = {}
    for vol in volcanes:
        ruta = Path(directorio) / vol / "escenas.json"
        if not ruta.exists():
            raise FileNotFoundError("falta la capa SWIR de %s (%s)" % (vol, ruta))
        lista = []
        for e in json.loads(ruta.read_text(encoding="utf-8")).get("escenas", []):
            cal, caja = e.get("calidad") or {}, e.get("caja") or {}
            tot, val = cal.get("pix_total") or 0, cal.get("pix_validos") or 0
            nube = cal.get("frac_nube_caja")
            limpia = (e.get("error") is None and tot > 0 and val / tot >= MIN_FRAC_VALIDO
                      and nube is not None and nube <= MAX_FRAC_NUBE)
            px = [(p[0], p[1]) for p in ((e.get("piso_a") or {}).get("pixeles") or [])]
            lista.append({"fecha": date.fromisoformat(e["fecha_utc"][:10]), "id": e.get("id_escena"),
                          "error": e.get("error"), "limpia": bool(limpia),
                          "centro": (caja.get("centro_lat"), caja.get("centro_lon")),
                          "semilado_km": caja.get("semilado_km"),
                          "calientes": np.array(px, dtype=float).reshape(-1, 2)})
        out[vol] = lista
    return out


def _km_xy(lat, lon, lat0, lon0):
    return (np.asarray(lon) - lon0) * 111.32 * math.cos(math.radians(lat0)), (np.asarray(lat) - lat0) * 111.32


def disco_en_caja(lat, lon, r_km, esc):
    """¿El disco entero cae dentro de la caja de la escena? (aproximación plana, error < 0,1 % a 10 km)."""
    lat0, lon0 = esc["centro"]
    if lat0 is None or esc["semilado_km"] is None:
        return np.zeros(np.shape(lat), dtype=bool)
    x, y = _km_xy(lat, lon, lat0, lon0)
    s = float(esc["semilado_km"])
    return (np.abs(x) + r_km <= s) & (np.abs(y) + r_km <= s)


def caliente_en_disco(lat, lon, r_km, esc):
    """¿Algún píxel caliente del piso A a <= r_km de (lat, lon)? Vectorizado en lat, lon."""
    la, lo = np.atleast_1d(np.asarray(lat, dtype=float)), np.atleast_1d(np.asarray(lon, dtype=float))
    if not len(esc["calientes"]):
        return np.zeros(la.shape, dtype=bool)
    d = E._hav_km(la[:, None], lo[:, None], esc["calientes"][None, :, 0], esc["calientes"][None, :, 1])
    return (d <= r_km).any(axis=1)


def juzgar(lat, lon, r_km, escenas):
    """Juzgada sólo si es elegible: alguna escena limpia de la fecha contiene el disco entero (lo mismo que cuenta
    `elegible`, ciego al resultado). Entre las juzgadas: CONFIRMADA si alguna escena legible de la fecha tiene un píxel
    caliente del piso A dentro del disco; si no, FALSA. Lo demás, SIN DATO, aunque una escena nublada muestre calor.
    S220 g1 (verificador de #1304): antes una escena sucia con calor contaba como CONFIRMADA; como FALSA exige escena
    limpia, esa unidad tenía q = 1 (neutra en p) pero inflaba J, la proporción confirmada y la sensibilidad, y el
    conteo de la parada (sólo limpias) no medía lo mismo que el evaluador. Vectorizado: devuelve etiquetas."""
    la, lo = np.atleast_1d(np.asarray(lat, dtype=float)), np.atleast_1d(np.asarray(lon, dtype=float))
    conf = np.zeros(la.shape, dtype=bool)
    eleg = np.zeros(la.shape, dtype=bool)
    for esc in escenas:
        if esc["error"] is not None:
            continue
        conf |= caliente_en_disco(la, lo, r_km, esc)
        if esc["limpia"]:
            eleg |= disco_en_caja(la, lo, r_km, esc)
    return np.where(eleg & conf, CONFIRMADA, np.where(eleg, FALSA, SIN_DATO))


def elegible(lat, lon, r_km, escenas):
    """Ciego al resultado: ¿hay una escena limpia que contiene el disco entero? (no lee píxeles calientes)."""
    return bool(any(esc["error"] is None and esc["limpia"] and bool(disco_en_caja(lat, lon, r_km, esc))
                    for esc in escenas))


def parear_escenas(unis, escenas_por_vol):
    """A cada unidad, en orden de fecha, las escenas legibles de la primera fecha de ORDEN_FECHAS que tenga alguna y que
    ninguna unidad anterior del mismo volcán haya tomado (cada fecha de escenas se usa una sola vez: dos noches
    vecinas no se juzgan con la misma imagen). Devuelve {índice de unidad: [escenas]}."""
    usadas, out = collections.defaultdict(set), {}
    for i in sorted(range(len(unis)), key=lambda k: (unis[k]["noche"], unis[k]["vol"])):
        u = unis[i]
        d = date.fromisoformat(u["noche"])
        por_fecha = collections.defaultdict(list)
        for esc in escenas_por_vol.get(u["vol"], []):
            if esc["error"] is None:
                por_fecha[esc["fecha"]].append(esc)
        for k in ORDEN_FECHAS:
            f = d + timedelta(days=k)
            if por_fecha.get(f) and f not in usadas[u["vol"]]:
                usadas[u["vol"]].add(f)
                out[i] = por_fecha[f]
                break
    return out


# ------------------------------------------------------------------------------------------------ 5. nulo y prueba
def sorteo_region_nula(rng, ancla, n):
    """n posiciones uniformes (por área) en la región nula: el disco de la zona A (centro el cráter, radio inner) dentro
    del cuadrado sensible de LADO_CAJA_SENSIBLE_KM centrado en el cráter. Por rechazo."""
    lat0, lon0, rk = ancla
    h = LADO_CAJA_SENSIBLE_KM / 2.0
    xs, ys = [], []
    while len(xs) < n:
        x, y = rng.uniform(-h, h, 4 * n), rng.uniform(-h, h, 4 * n)
        ok = x ** 2 + y ** 2 <= rk ** 2
        xs.extend(x[ok].tolist())
        ys.extend(y[ok].tolist())
    x, y = np.array(xs[:n]), np.array(ys[:n])
    return lat0 + y / 111.32, lon0 + x / (111.32 * math.cos(math.radians(lat0)))


def q_nulo(u, r_km, escenas, ancla, rng, n=N_SORTEOS):
    """P(CONFIRMADA | juzgada) de un disco de radio r_km en una posición sorteada en la región nula, con las mismas
    escenas de la unidad. None si ningún sorteo queda juzgado."""
    la, lo = sorteo_region_nula(rng, ancla, n)
    et = juzgar(la, lo, r_km, escenas)
    jz = int(np.sum(et != SIN_DATO))
    return None if jz == 0 else float(np.sum(et == CONFIRMADA)) / jz


def p_poisson_binomial(k, qs):
    """P(T >= k) con T suma de Bernoulli independientes de probabilidades qs (programación dinámica exacta)."""
    dist = np.zeros(len(qs) + 1)
    dist[0] = 1.0
    for q in qs:
        dist[1:] = dist[1:] * (1 - q) + dist[:-1] * q
        dist[0] *= (1 - q)
    return float(dist[k:].sum())


def juzgar_unidades(unis, escenas_por_vol, anclas_, semilla=SEMILLA, con_nulo=True):
    """Etiqueta, radio y q de cada unidad. q sólo para las juzgadas (CONFIRMADA o FALSA)."""
    rng = np.random.default_rng(semilla)
    pares = parear_escenas(unis, escenas_por_vol)
    out = []
    for i, u in enumerate(unis):
        r = radio_juicio_km(u["b"], u["zen"])
        esc = pares.get(i, [])
        et = str(juzgar(u["lat"], u["lon"], r, esc)[0]) if esc else SIN_DATO
        q = q_nulo(u, r, esc, anclas_[u["vol"]], rng) if (con_nulo and et != SIN_DATO) else None
        out.append(dict(u, radio_km=round(r, 4), etiqueta=et, q=q, escenas=[e["id"] for e in esc],
                        elegible=elegible(u["lat"], u["lon"], r, esc) if esc else False))
    return out


def prueba(juzgadas):
    """Sobre las unidades juzgadas con q: C, J, proporción, q medio y p de la cola superior."""
    jj = [x for x in juzgadas if x["etiqueta"] != SIN_DATO and x["q"] is not None]
    c = sum(x["etiqueta"] == CONFIRMADA for x in jj)
    qs = [x["q"] for x in jj]
    inf = [x for x in jj if x["q"] > 0]       # S220, segunda verificación: unidades informativas (q > 0)
    c_inf = sum(x["etiqueta"] == CONFIRMADA for x in inf)
    return {"J": len(jj), "C": c, "F": len(jj) - c, "prop": round(c / len(jj), 6) if jj else None,
            "q_medio": round(float(np.mean(qs)), 6) if qs else None,
            "p": p_poisson_binomial(c, qs) if jj else None,
            "sin_q": sum(1 for x in juzgadas if x["etiqueta"] != SIN_DATO and x["q"] is None),
            "J_inf": len(inf), "C_inf": c_inf, "prop_inf": round(c_inf / len(inf), 6) if inf else None}


def decidir(r):
    """Regla del preregistro §7 sobre el resultado de `prueba` del conjunto que vota (ya pasados los controles).
    S220, segunda verificación de #1304 (cambio previo a la prospectiva): J_MIN y la mitad confirmada se cuentan sólo
    sobre unidades INFORMATIVAS (q > 0). Con q = 0 el SWIR no ve ninguna fuente en la región ese día: una FALSA ahí dice
    que la vara estaba ciega, no que el laboratorio vio algo falso (en la vía rápida, 0 de 13 unidades de producción
    con q = 0 se confirmaron). La p no cambia: una unidad con q = 0 no aporta a la cola."""
    if r["J_inf"] < J_MIN:
        return SIN_PODER
    if r["p"] < ALFA and r["prop_inf"] >= PROP_MIN_CONFIRMADAS:
        return CUMPLE
    if r["p"] < ALFA:
        return SENAL_PARCIAL
    return NO_CUMPLE


# ------------------------------------------------------------------------------------------------ 6. controles
def control_nulo(noches, escenas_por_vol, anclas_, volcanes, replicas=N_REPLICAS_NULO, semilla=SEMILLA):
    """C1 (A110): unidades falsas en las noches N (nadie publica), en posiciones sorteadas en la región nula, juzgadas
    con la misma vara y la misma prueba. Pasa si a lo más MAX_FRAC_NULO_SIGNIFICATIVO de las réplicas da p < ALFA.
    S220 g4: es un control del CÓDIGO (el q, el pareo y la prueba están calibrados contra su propio supuesto); por
    construcción no puede detectar que las detecciones reales no sean uniformes en la región nula. Eso lo informa
    `nulo_temporal`, que no vota."""
    base = [{"vol": v, "noche": n, "clase": "N", "b": "VIIRS375", "zen": 0.0}
            for (v, n), info in sorted(noches.items()) if v in volcanes and info["clase"] == "N"]
    pares = parear_escenas(base, escenas_por_vol)
    rng = np.random.default_rng(semilla + 1)
    sig, js = 0, []
    for _ in range(replicas):
        jj = []
        for i, u in enumerate(base):
            esc = pares.get(i)
            if not esc:
                continue
            la, lo = sorteo_region_nula(rng, anclas_[u["vol"]], 1)
            r = radio_juicio_km(u["b"], u["zen"])
            et = str(juzgar(la[0], lo[0], r, esc)[0])
            if et == SIN_DATO:
                continue
            q = q_nulo(u, r, esc, anclas_[u["vol"]], rng, n=200)
            if q is not None:
                jj.append({"etiqueta": et, "q": q})
        r = prueba(jj)
        js.append(r["J"])
        sig += bool(r["J"] and r["p"] < ALFA)
    frac = sig / replicas if replicas else None
    return {"replicas": replicas, "frac_p_menor_alfa": frac, "J_mediana": float(np.median(js)) if js else 0,
            "pasa": frac is not None and frac <= MAX_FRAC_NULO_SIGNIFICATIVO}


def nulo_temporal(noches, escenas_por_vol, anclas_, volcanes, semilla=SEMILLA):
    """INFORMATIVO, no vota (S220 g4). En las noches N, unidades falsas en las posiciones de las unidades A (lo que
    publicó producción) de otras noches del mismo volcán (a más de 6 días), juzgadas con la vara. Una proporción alta
    dice que el lugar de las detecciones es una fuente fija que el SWIR ve casi siempre: entonces la prueba de las S es
    sobre todo espacial (cercanía a esa fuente) y no dice que esa noche en particular hubo más calor."""
    rng = np.random.default_rng(semilla + 2)
    a_u = unidades(noches, ("A",), volcanes)
    base = []
    for (v, n), info in sorted(noches.items()):
        if v not in volcanes or info["clase"] != "N":
            continue
        d0 = date.fromisoformat(n)
        cand = [u for u in a_u if u["vol"] == v and abs((date.fromisoformat(u["noche"]) - d0).days) > 6]
        if cand:
            u = cand[int(rng.integers(len(cand)))]
            base.append(dict(u, noche=n, clase="N"))
    out = juzgar_unidades(base, escenas_por_vol, anclas_, con_nulo=False)
    jz = [x for x in out if x["etiqueta"] != SIN_DATO]
    c = sum(x["etiqueta"] == CONFIRMADA for x in jz)
    return {"J": len(jz), "C": c, "prop": round(c / len(jz), 6) if jz else None}


def control_publicado(prod, publicado, tol_s=E.TOL_PAREO_S):
    """C3: el brazo sin zona (la producción de noche del reproceso) contra lo publicado en data/mirova_equivalent, por
    volcán: fracción de pasadas nocturnas publicadas con par y, en los pares válidos en los dos, con el mismo estado de
    publicación. Diferencias esperadas que caben en la tolerancia: I04 saturadas al techo (sólo producción, S217),
    producto NRT en lo publicado y Standard en el reproceso."""
    out, pasa = {}, True
    for vol in sorted({p["vol"] for p in publicado}):
        pv = [p for p in publicado if p["vol"] == vol]
        rv = [p for p in prod if p["vol"] == vol]
        pares, _, _ = E._parear_pasadas(rv, pv, tol_s=tol_s)
        val = [(a, b) for a, b in pares if not a["invalida"] and not b["invalida"]]
        f_par = len(pares) / len(pv) if pv else None
        f_est = sum(a["pub"] == b["pub"] for a, b in val) / len(val) if val else None
        ok = (f_par is None or f_par >= MIN_FRAC_PAR_PUBLICADO) and (f_est is None or f_est >= MIN_FRAC_MISMO_ESTADO)
        pasa &= ok
        out[vol] = {"publicadas": len(pv), "con_par": len(pares), "frac_par": f_par, "pares_validos": len(val),
                    "frac_mismo_estado": f_est, "pasa": ok}
    return {"por_volcan": out, "pasa": pasa}


def cobertura(noches, volcanes):
    cob, pasa = {}, True
    for vol in volcanes:
        ks = [i for (v, _), i in noches.items() if v == vol]
        des = sum(not i["cobertura_igual"] for i in ks)
        f = des / len(ks) if ks else None
        cob[vol] = {"noches": len(ks), "desiguales": des, "frac": f}
        pasa &= f is None or f <= MAX_FRAC_COBERTURA_DESIGUAL
    return {"por_volcan": cob, "pasa": pasa}


def volcanes_con_fuente(escenas_por_vol, anclas_, inicio, fin):
    """Ciego al laboratorio: volcanes cuya capa SWIR tiene, entre `inicio` y el día siguiente a `fin`, al menos
    MIN_ESCENAS_CON_FUENTE escenas con un píxel caliente del piso A dentro de la región nula (la zona A dentro de la caja
    sensible). Donde el SWIR nunca ve una fuente de alta temperatura, una FALSA no distingue un artefacto de un calor de
    baja temperatura: ese volcán no vota (preregistro §4.3)."""
    f0 = date.fromisoformat(inicio)
    f1 = date.fromisoformat(fin) + timedelta(days=1)
    out = {}
    for vol, lst in escenas_por_vol.items():
        lat0, lon0, rk = anclas_[vol]
        h = LADO_CAJA_SENSIBLE_KM / 2.0
        n = 0
        for e in lst:
            if e["error"] is not None or not (f0 <= e["fecha"] <= f1) or not len(e["calientes"]):
                continue
            x, y = _km_xy(e["calientes"][:, 0], e["calientes"][:, 1], lat0, lon0)
            n += bool(np.any((np.abs(x) <= h) & (np.abs(y) <= h) & (x ** 2 + y ** 2 <= rk ** 2)))
        out[vol] = n
    return {v: n for v, n in out.items() if n >= MIN_ESCENAS_CON_FUENTE}, out


def veredicto(noches, escenas_por_vol, anclas_, fin, prod=None, publicado=None, replicas_nulo=N_REPLICAS_NULO):
    """Orden (preregistro §7): cobertura y C3 (instrumento); volcanes con fuente (ciego); C1 (nulo); C2 (sensibilidad
    por volcán: el conjunto que vota); poder y regla. Planchón-Peteroa aparte (§8)."""
    cob = cobertura(noches, VOLCANES_ZONA_A)
    c3 = control_publicado(prod, publicado) if (prod is not None and publicado is not None) else None
    fuente, n_fuente = volcanes_con_fuente(escenas_por_vol, anclas_, VENTANA_INICIO, fin)
    candidatos = [v for v in VOLCANES_PRIMARIOS if v in fuente]
    c1 = control_nulo(noches, escenas_por_vol, anclas_, candidatos, replicas=replicas_nulo)
    sens_u = juzgar_unidades(unidades(noches, ("A",), VOLCANES_ZONA_A), escenas_por_vol, anclas_)
    c2 = {}
    for v in VOLCANES_ZONA_A:
        r = prueba([x for x in sens_u if x["vol"] == v])
        r["pasa"] = bool(r["J"] >= N_MIN_SENS and r["prop"] is not None and r["prop"] >= SENS_MIN)
        r["estado"] = "pasa" if r["pasa"] else ("sin poder" if r["J"] < N_MIN_SENS else "insensible")
        c2[v] = r
    votan = [v for v in candidatos if c2[v]["pasa"]]
    sens_sin_poder = [v for v in candidatos if c2[v]["estado"] == "sin poder"]
    positivo = prueba([x for x in sens_u if x["vol"] in votan])     # control positivo: la vara puede dar != 0 (A116)
    s_u = juzgar_unidades(unidades(noches, ("S",), VOLCANES_ZONA_A), escenas_por_vol, anclas_)
    prim = prueba([x for x in s_u if x["vol"] in votan])
    por_vol = {v: prueba([x for x in s_u if x["vol"] == v]) for v in VOLCANES_ZONA_A}
    motivos = []
    if not cob["pasa"]:
        v = INVALIDO
        motivos.append("cobertura desigual entre los brazos sobre %.0f %% de las noches en algún volcán"
                       % (100 * MAX_FRAC_COBERTURA_DESIGUAL))
    elif c3 is not None and not c3["pasa"]:
        v = INVALIDO
        motivos.append("el brazo sin zona no reproduce lo publicado por producción (C3)")
    elif not c1["pasa"]:
        v = INVALIDO
        motivos.append("el nulo con posiciones sorteadas en noches N da p < %.2f en más de %.0f %% de las réplicas (C1)"
                       % (ALFA, 100 * MAX_FRAC_NULO_SIGNIFICATIVO))
    elif not candidatos:
        # Regla 2 (S220 g2): sin ningún volcán con fuente SWIR la vara no tiene qué mirar.
        v = VARA_INSENSIBLE
        motivos.append("ningún volcán primario con fuente SWIR en la ventana (§4.3)")
    elif not votan and sens_sin_poder:
        # Regla 3: ninguno pasa la sensibilidad y al menos uno no tiene 5 unidades A juzgadas (incluido el caso mixto
        # con otro insensible): todavía podría pasar, así que es falta de datos, no una vara ciega.
        v = SIN_PODER
        motivos.append("menos de %d unidades A juzgadas para medir la sensibilidad de la vara en %s"
                       % (N_MIN_SENS, sens_sin_poder))
    elif not votan or positivo["p"] is None or positivo["p"] >= ALFA:
        # Regla 4: todos los volcanes con fuente midieron su sensibilidad y ninguno pasa, o el control positivo no se
        # separa del nulo.
        v = VARA_INSENSIBLE
        motivos.append("ningún volcán con fuente SWIR en el que la vara confirme lo que publica producción, o el control "
                       "positivo no se separa del nulo (C2)")
    else:
        v = decidir(prim)
        if v == SIN_PODER:
            motivos.append("%d unidades S informativas (q > 0) en %s; hacen falta %d" % (prim["J_inf"], votan, J_MIN))
    aparte = por_vol[VOLCAN_APARTE]
    if v in (INVALIDO, VARA_INSENSIBLE):
        pp = "no se juzga (instrumento)"
    elif not (n_fuente.get(VOLCAN_APARTE, 0) >= MIN_ESCENAS_CON_FUENTE and c2[VOLCAN_APARTE]["pasa"]):
        pp = "SIN DATO: el SWIR no ve en Planchón-Peteroa una fuente de alta temperatura que la vara pueda usar"
    elif aparte["J"] < J_MIN_APARTE:
        pp = SIN_PODER
    else:
        pp = "confirma" if (aparte["p"] < ALFA and aparte["prop"] >= PROP_MIN_CONFIRMADAS) else "no confirma"
    excluir = sorted(vv for vv in votan if por_vol[vv]["F"] > por_vol[vv]["C"])
    return {"veredicto": v, "motivos": motivos, "votan": votan, "conjunto": prim,
            "planchon_peteroa": dict(aparte, voto=pp), "por_volcan_descriptivo": por_vol,
            "volcanes_que_votan_con_mas_falsas_que_confirmadas": excluir,
            "escenas_con_fuente": n_fuente,
            "controles": {"cobertura": cob, "C1_nulo": c1, "C2_sensibilidad": c2, "C2_positivo": positivo,
                          "C3_publicado": c3},
            "nulo_temporal_informativo": nulo_temporal(noches, escenas_por_vol, anclas_, votan),
            "unidades_S": s_u, "unidades_A": sens_u}


# ------------------------------------------------------------------------------------------------ CLI
def cargar_escenas_commit(sha, volcanes, repo=ROOT):
    """S220 g4: la capa SWIR fijada a un commit (git show <sha>:data/swir/<Volcán>/escenas.json), no la copia de trabajo."""
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="swir_"))
    for vol in volcanes:
        r = __import__("subprocess").run(["git", "show", "%s:data/swir/%s/escenas.json" % (sha, vol)],
                                         capture_output=True, cwd=str(repo))
        if r.returncode:
            raise FileNotFoundError("data/swir/%s/escenas.json no está en el commit %s" % (vol, sha))
        (tmp / vol).mkdir()
        (tmp / vol / "escenas.json").write_bytes(r.stdout)
    return cargar_escenas(tmp, volcanes)


def conteo_ciego(noches, esc, an, fin):
    """Regla de parada (§6): unidades S elegibles en los volcanes primarios con fuente. No lee ningún píxel caliente
    contra una detección."""
    fuente, n_fuente = volcanes_con_fuente(esc, an, VENTANA_INICIO, fin)
    s_u = unidades(noches, ("S",), VOLCANES_ZONA_A)
    pares = parear_escenas(s_u, esc)
    el = collections.Counter(u["vol"] for i, u in enumerate(s_u)
                             if pares.get(i) and elegible(u["lat"], u["lon"], radio_juicio_km(u["b"], u["zen"]),
                                                          pares[i]))
    res = {"fin": fin, "unidades_S": dict(collections.Counter(u["vol"] for u in s_u)), "elegibles": dict(el),
           "escenas_con_fuente": n_fuente, "con_fuente": sorted(fuente),
           "elegibles_primarios": sum(n for v, n in el.items() if v in VOLCANES_PRIMARIOS and v in fuente),
           "J_OBJETIVO": J_OBJETIVO, "cobertura": cobertura(noches, VOLCANES_ZONA_A)}
    res["analizar"] = puede_analizar(res["elegibles_primarios"], fin)
    return res


def puede_analizar(elegibles_primarios, fin):
    """S220 g4: `evaluar` sólo corre cuando se cumple la regla de parada (o en la fecha límite)."""
    return elegibles_primarios >= J_OBJETIVO or fin >= FECHA_LIMITE


def _cargar_noches(lab, prod, fin, coords, correr=None):
    rl, cl = leer_pasadas(lab, VENTANA_INICIO, fin, VOLCANES_ZONA_A, coords)
    rp, cp = leer_pasadas(prod, VENTANA_INICIO, fin, VOLCANES_ZONA_A, coords)
    return E.clasificar_noches(publicar(rl, cl, correr), publicar(rp, cp, correr)), rp


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nombre in ("contar", "evaluar"):
        s = sub.add_parser(nombre)
        s.add_argument("--lab", required=True, help="carpeta del brazo _s196_lab_p250 (el laboratorio)")
        s.add_argument("--prod", required=True, help="carpeta del brazo _s196_lab_sinzona (producción de noche)")
        s.add_argument("--swir-commit", required=True, help="sha de main del que se toma data/swir (capa fijada)")
        s.add_argument("--fin", required=True)
        s.add_argument("--out", required=True)
        if nombre == "evaluar":
            s.add_argument("--publicado", required=True, help="carpeta data/mirova_equivalent de main")
    a = ap.parse_args(argv)
    if a.fin > FECHA_LIMITE:
        raise SystemExit("fin %s pasa la fecha límite sellada %s" % (a.fin, FECHA_LIMITE))
    coords = coords_volcanes()
    noches, rp = _cargar_noches(a.lab, a.prod, a.fin, coords)
    esc = cargar_escenas_commit(a.swir_commit, VOLCANES_ZONA_A)
    an = anclas()
    res = conteo_ciego(noches, esc, an, a.fin)
    if a.cmd == "evaluar":
        if not res["analizar"]:
            raise SystemExit("la regla de parada no se cumple (%d elegibles de %d, fin %s): no se evalúa"
                             % (res["elegibles_primarios"], J_OBJETIVO, a.fin))
        pub_r, pub_c = leer_pasadas(a.publicado, VENTANA_INICIO, a.fin, VOLCANES_ZONA_A, coords)
        res = veredicto(noches, esc, an, a.fin, prod=rp, publicado=publicar(pub_r, pub_c))
        res["meta"] = {"lab": a.lab, "prod": a.prod, "swir_commit": a.swir_commit, "ventana": [VENTANA_INICIO, a.fin],
                       "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: res[k] for k in res if k in ("veredicto", "motivos", "elegibles_primarios", "analizar")},
                     ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
