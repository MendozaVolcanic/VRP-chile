#!/usr/bin/env python3
"""Marcas de las detecciones publicadas en los volcanes preliminares y clase de cada volcán, recalculadas en cada despliegue.

POR QUÉ. El detector de los preliminares es el de MIROVA. En un volcán sin actividad conocida marca también lo que MIROVA
marcaría: el agua de un lago, que de noche queda más tibia que la roca; el píxel del borde del barrido, unas tres veces
más grande y más ruidoso que el del nadir; y detecciones sueltas que no se repiten. La auditoría S230 del 2026-12-20
separó a mano las 629 publicadas de los 42 preliminares con criterios físicos; sólo Irruputuncu y Guallatiri mostraron un
foco fijo en la cumbre que se apaga hacia el borde del barrido, la firma de un foco chico real. Esa evaluación era una
foto. Este guion la deja viva: el tablero puede decir qué es cada detección nueva sin que nadie rehaga la auditoría.

QUÉ HACE Y QUÉ NO. Sólo rotula: no cambia ninguna detección, ningún valor publicado ni el nivel de alerta, y no toca el
detector ni los JSON del repo. Una marca invita a mirar, no descarta: una erupción puede empezar en un lago o en una
sola pasada. Corre en pages-deploy.yml y escribe un archivo del sitio (data/marcas_preliminares.json).

CÓMO. Los criterios y umbrales son los de la auditoría, copiados como código con cita a su origen (fuera del repo, en
C:\\vrp-trabajo\\temporales\\s230\\auditoria_42\\scripts\\):
  publicada    = predicado literal del tablero, vista «Solo cráter» (scripts/marcas_preliminares_predicado.js, copia de
                 a01_predicado_literal.js). Posición = píxel de mayor temperatura de brillo; sin píxeles, final_hotspot.
  agua         = AguaTablero.aguaDePasada literal (el píxel más caliente con la mitad o más de su celda sobre la capa
                 JRC), o fuente fija cuya fracción de agua mediana es 0,5 o más (a03_clasificar.py).
  fuente fija  = agrupación voraz a 1 km, 3 noches o más; significativa si sus noches superan el cuantil 1 - 0,05/N del
                 nulo Monte Carlo (las n publicadas al azar en un disco de 5,5 km, 2000 sorteos), con N = número de
                 preliminares (Bonferroni; 42 en la auditoría) (a03_clasificar.py).
  firma de foco= tasa de detección VIIRS 375 por pasada válida entre 0 y 20° de cenit de 0,02 o más y al menos 3 veces la
                 tasa entre 40 y 75° (a03_clasificar.py).
  borde        = sin fuente significativa ni agua, cenit 55° o más y un solo píxel (a03_clasificar.py).
  sin_replica  = hubo OTRA pasada válida de la misma noche (fecha UTC menos 12 h) y ninguna tiene una detección a 2 km o
                 menos; la otra banda del mismo paso no cuenta como pasada independiente (a04_lo_que_se_ve.py, con la
                 exclusión del mismo paso que el informe aplica en H2). null si no hubo otra pasada válida: ahí nadie
                 más miró y no se puede decir que no se repite; va con sin_otra_pasada = true (S238, R16FAD-102).
  v750_sin_banda_i = VIIRS 750 cuyo registro de la banda I del mismo paso existe y es válido pero no tiene ninguna
                 detección a 2 km o menos (a07_v750_sin_banda_i.py). null si no es V750 o no hay registro I válido.
Clase de la detección: agua, real_volc, fuente_dudosa, borde o aislada (las de a03). Clase del volcán: «volcanico» si
tiene alguna real_volc; si no, «agua» si la mitad o más de sus publicadas es agua; si no, «fuente_dudosa» si tiene
alguna; si no, «aislada»; «sin_publicadas» si no tiene ninguna. Nevado de Longaví queda fijo en «incendio_lejano»: esa
clase salió de imagen óptica (incendios de verano a 18-31 km), que este guion no puede mirar.

Marca de despertar (S238, R16FAD-103), aparte de la clase, que no cambia:
  calor_repetido = con esta pasada hay DESPERTAR["noches"] noches distintas dentro de DESPERTAR["dias"] días con
                 DESPERTAR["mw_repetido"] MW o más a DESPERTAR["radio_km"] km o menos de ella. Mira sólo hacia atrás: lo que se sabía en esa pasada.
  calor_fuerte = la pasada publica DESPERTAR["mw_fuerte"] MW o más.
POR QUÉ: la clase no mira la potencia, así que un volcán que despierta seguía «sin confirmar». Un foco que crece vuelve al
mismo punto; un artefacto dura una pasada. El mínimo sale de los 11 volcanes con MIROVA: 0,5 MW dejaba fuera a los de calor
bajo y constante (Lastarria llega una noche de 514; Copahue, una de 31). Con 0,1 MW en 3 noches de 7 días se marcan 10 de los
11 (falta Llaima: 12 noches sueltas en 22 meses) y 1 noche de los 42 preliminares. No excluye el agua: un lago de cráter también
puede calentarse, y la marca «sobre agua» va al lado. Medición: s238\\desp_medir.py, fuera del repo.

Sólo pasadas nocturnas (S238, R16FAD-105): una pasada de día (diurno.js, la regla del tablero) no recibe marca, no cuenta
como otra pasada de la noche ni entra a las tasas por cenit. POR QUÉ: los criterios de arriba se midieron de noche; de día
el sol reflejado calienta la escena y el tablero muestra esas detecciones aparte, con su propio aviso.

Diferencias con la auditoría, a propósito: el nulo usa random de Python con semilla por tamaño n (230000 + n), no la
secuencia de numpy, para que la clase de un volcán no cambie cuando otro suma una detección; las pasadas se cuentan sobre
la unión deduplicada historia + sombra (la auditoría sumaba ambas). Sobre los datos de la auditoría (commit 67e2a4b)
coinciden 623 de las 629 clases. Las 6 distintas son la fuente de Mocho-Choshuenco: 5 noches en 11 publicadas, contra un
umbral del nulo de 4,62 en la auditoría y de 5 aquí. Con 2000 sorteos, el cuantil 1 - 0,05/42 se apoya en 2 o 3 sorteos
de la cola, y una fuente justo en el umbral cambia de lado con la semilla (el verificador del PR #1380 midió 5, 4, 4, 5,
5 con cinco semillas). Por eso cada volcán publica las noches de su fuente mayor y el umbral: una fuente con noches
iguales o cercanas al umbral está al borde y su clase no es firme.

Uso: python scripts/build_marcas_preliminares.py --data data --frontend frontend --salida _site/data/marcas_preliminares.json
Salida: 0 bien; 2 sin datos o si el predicado del tablero no corrió.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parents[1]
PREDICADO_JS = Path(__file__).resolve().parent / "marcas_preliminares_predicado.js"

# Umbrales de la auditoría S230 (a03, a04, a07). No cambiarlos sin rehacer la auditoría.
RADIO_FUENTE_KM = 1.0
NOCHES_FUENTE = 3
DISCO_NULO_KM = 5.5
SORTEOS_NULO = 2000
ALFA = 0.05
FRANJAS_CENIT = ((0, 20), (20, 40), (40, 75))
TASA_NADIR_MIN = 0.02
RAZON_NADIR_BORDE = 3.0
AGUA_FUENTE_MED = 0.5
CENIT_BORDE = 55.0
RADIO_REPLICA_KM = 2.0
RADIO_BANDA_I_KM = 2.0
# S238: los números de la marca de despertar, sólo aquí; el tablero los lee del JSON (criterio_despertar). El
# umbral (0,1 MW en 3 noches de 7 días a 1 km, o 10 MW en una pasada), aprobado por Nicolás el 2026-12-25. Los 30 días que
# el aviso queda en la tarjeta son PROPUESTOS, por confirmar.
DESPERTAR = {"mw_repetido": 0.1, "noches": 3, "dias": 7, "radio_km": 1.0, "mw_fuerte": 10.0, "vigente_dias": 30}
CLASE_FIJA = {"NevadoDeLongavi": ("incendio_lejano", "imagen óptica de la auditoría S230: incendios de verano a 18-31 km")}


def hav(a1, o1, a2, o2):
    r = math.pi / 180
    x = math.sin((a2 - a1) * r / 2) ** 2 + math.cos(a1 * r) * math.cos(a2 * r) * math.sin((o2 - o1) * r / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(x))


def valida(r: dict) -> bool:
    return not ((r.get("diag_codigo_mirova") or {}).get("motivo_vacio"))


def midio_crater(r: dict) -> bool:
    """POR QUÉ (S245, Codex ronda 19, B-01): con un hueco de radiancia sobre el cráter, o con el cráter sin posición en el
    barrido, no haber visto calor no es una segunda mirada. Mismo criterio que esNoMedido de frontend/crater_no_medido.js.
    No entra en `valida`, que también cuenta las pasadas del denominador de la auditoría S230."""
    d = r.get("diag_codigo_mirova") or {}
    return valida(r) and not (d.get("px_mir_hueco_crater") or 0) > 0 and d.get("crater_sin_posicion") is not True


@lru_cache(maxsize=None)
def noche_de(dt: str) -> str:
    return (datetime.strptime(dt[:16], "%Y-%m-%d %H:%M") - timedelta(hours=12)).date().isoformat()


def franja(c):
    if c is None:
        return None
    for k, (a, b) in enumerate(FRANJAS_CENIT):
        if a <= c < b:
            return k
    return None


# ---------- nulo Monte Carlo (a03) ----------
def _max_vecinos(pts):
    """Máximo de puntos (incluido él mismo) a RADIO_FUENTE_KM o menos de un punto. Grilla de celdas de 1 km."""
    celdas = {}
    for i, (x, y) in enumerate(pts):
        celdas.setdefault((math.floor(x), math.floor(y)), []).append(i)
    mejor = 0
    r2 = RADIO_FUENTE_KM ** 2
    for i, (x, y) in enumerate(pts):
        cx, cy = math.floor(x), math.floor(y)
        n = 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in celdas.get((cx + dx, cy + dy), ()):
                    if (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2 <= r2:
                        n += 1
        mejor = max(mejor, n)
    return mejor


def _cuantil(valores, q):
    s = sorted(valores)
    pos = q * (len(s) - 1)
    lo = math.floor(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


_UMBRALES: dict = {}


def umbral_nulo(n: int, n_volcanes: int) -> float:
    clave = (n, n_volcanes)
    if clave not in _UMBRALES:
        if n <= 1:
            _UMBRALES[clave] = 1.0
        else:
            rnd = random.Random(230000 + n)
            st = []
            for _ in range(SORTEOS_NULO):
                pts = []
                for _ in range(n):
                    rr, th = DISCO_NULO_KM * math.sqrt(rnd.random()), 2 * math.pi * rnd.random()
                    pts.append((rr * math.cos(th), rr * math.sin(th)))
                st.append(_max_vecinos(pts))
            _UMBRALES[clave] = _cuantil(st, 1 - ALFA / n_volcanes)
    return _UMBRALES[clave]


# ---------- fuentes y clases (a03) ----------
def agrupar(filas):
    """Agrupación voraz: semilla = la posición con más noches distintas a 1 km; se repite con las libres."""
    libres = set(range(len(filas)))
    fuentes = []
    while libres:
        best = None
        for i in sorted(libres):
            vec = [j for j in sorted(libres)
                   if hav(filas[i]["lat"], filas[i]["lon"], filas[j]["lat"], filas[j]["lon"]) <= RADIO_FUENTE_KM]
            nn = len({filas[j]["noche"] for j in vec})
            if best is None or nn > best[1]:
                best = (i, nn, vec)
        fuentes.append((best[2], best[1]))
        libres -= set(best[2])
    return fuentes


def _mediana(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def clasificar(filas, pasadas_v375, n_volcanes):
    """filas: publicadas (dicts con volcan, noche, lat, lon, familia, cenit, n_pix, sobre_agua, agua_frac).
    pasadas_v375: {volcan: [pasadas V375 válidas por franja de cenit]}. Devuelve las filas con 'clase' y 'fuente_noches'."""
    out = [dict(f) for f in filas]
    por_v = {}
    for i, f in enumerate(out):
        por_v.setdefault(f["volcan"], []).append(i)
    for v in sorted(por_v):
        idx = por_v[v]
        sub = [out[i] for i in idx]
        pas = pasadas_v375.get(v, [0, 0, 0])
        for vec, nn in agrupar(sub):
            s2 = [sub[j] for j in vec]
            umbral = umbral_nulo(len(sub), n_volcanes) if nn >= NOCHES_FUENTE else None   # el nulo, sólo si hace falta
            sig = umbral is not None and nn > umbral
            tasa = []
            for k in range(3):
                num = sum(1 for f in s2 if f["familia"] == "V375" and franja(f["cenit"]) == k)
                tasa.append(num / pas[k] if pas[k] else None)
            agua_med = _mediana([f.get("agua_frac") for f in s2])
            for f in s2:
                if f.get("sobre_agua") == 1 or (nn >= NOCHES_FUENTE and agua_med is not None and agua_med >= AGUA_FUENTE_MED):
                    c = "agua"
                elif sig:
                    t0, t2 = tasa[0], tasa[2]
                    c = ("real_volc" if t0 is not None and t0 >= TASA_NADIR_MIN and (t2 is None or t0 >= RAZON_NADIR_BORDE * t2)
                         else "fuente_dudosa")
                elif f["cenit"] is not None and f["cenit"] >= CENIT_BORDE and f["n_pix"] == 1:
                    c = "borde"
                else:
                    c = "aislada"
                f["clase"] = c
                f["fuente_noches"] = nn
                f["fuente_significativa"] = bool(sig)
                f["umbral_nulo"] = umbral
    return out


def clase_volcan(clases, nombre):
    if nombre in CLASE_FIJA:
        return CLASE_FIJA[nombre][0]
    if not clases:
        return "sin_publicadas"
    if "real_volc" in clases:
        return "volcanico"
    if sum(c == "agua" for c in clases) >= 0.5 * len(clases):
        return "agua"
    if "fuente_dudosa" in clases:
        return "fuente_dudosa"
    return "aislada"


# ---------- marca de despertar (S238) ----------
def despertar(filas):
    """Por cada publicada de UN volcán, en el orden recibido: {calor_repetido, calor_fuerte} (ver la cabecera)."""
    dia = [datetime.strptime(f["noche"], "%Y-%m-%d").toordinal() for f in filas]
    out = []
    for i, f in enumerate(filas):
        junto = []
        if f["pub_crater"] >= DESPERTAR["mw_repetido"]:
            junto = [j for j, g in enumerate(filas) if g["pub_crater"] >= DESPERTAR["mw_repetido"]
                     and 0 <= dia[i] - dia[j] < DESPERTAR["dias"] and g["datetime_utc"] <= f["datetime_utc"]
                     and hav(f["lat"], f["lon"], g["lat"], g["lon"]) <= DESPERTAR["radio_km"]]
        noches = len({dia[j] for j in junto})
        out.append({"calor_repetido": {"noches": noches, "desde": min(filas[j]["datetime_utc"] for j in junto),
                                       "vrp_max": round(max(filas[j]["pub_crater"] for j in junto), 4)}
                    if noches >= DESPERTAR["noches"] else None,
                    "calor_fuerte": f["pub_crater"] >= DESPERTAR["mw_fuerte"]})
    return out


def resumen_despertar(filas, marcas, ahora):
    """Por volcán: el último calor que se repite, y el calor fuerte más intenso de los vigentes (si no hay vigentes, el
    último): con dos pasadas fuertes en el mes, la menor no puede tapar a la mayor. «vigente» si pasó hace DESPERTAR["vigente_dias"] días o menos: la tarjeta habla
    de ahora, y una marca de hace meses se leería como un despertar en curso. En el globo y en el JSON queda siempre."""
    limite = (ahora - timedelta(days=DESPERTAR["vigente_dias"])).strftime("%Y-%m-%d %H:%M")
    r = max(((f, m) for f, m in zip(filas, marcas) if m["calor_repetido"]), key=lambda x: x[0]["datetime_utc"], default=None)
    u = max(((f, m) for f, m in zip(filas, marcas) if m["calor_fuerte"]), default=None, key=lambda x: (
        x[0]["datetime_utc"] >= limite, x[0]["pub_crater"] if x[0]["datetime_utc"] >= limite else 0, x[0]["datetime_utc"]))
    return {"repetido": r and dict(r[1]["calor_repetido"], hasta=r[0]["datetime_utc"], vigente=r[0]["datetime_utc"] >= limite),
            "fuerte": u and {"datetime_utc": u[0]["datetime_utc"], "sensor": u[0]["sensor"],
                             "vrp_mw": round(u[0]["pub_crater"], 4), "vigente": u[0]["datetime_utc"] >= limite}}


# ---------- réplica (a04) y banda I (a07) ----------
def _detecta_cerca(r, lat, lon, radio):
    return any(p.get("lat") is not None and p.get("lon") is not None and hav(lat, lon, p["lat"], p["lon"]) <= radio
               for p in (r.get("anomaly_pixels") or []))


def sin_replica(lat, lon, rec, recs_volcan):
    """True: otra pasada válida de la noche miró y no ve calor ahí. False: otra lo ve. None: no hubo otra pasada válida.

    POR QUÉ tres valores (S238, R16FAD-102): un foco real dura horas, así que no verlo en otra pasada hace pensar en un
    artefacto; pero si ningún otro satélite miró esa noche no se sabe nada, y decir «sin réplica» le restaría crédito a
    una detección que nadie pudo confirmar ni descartar."""
    noche = noche_de(rec["datetime_utc"])
    otra = False
    for r in recs_volcan:
        if r["datetime_utc"] == rec["datetime_utc"]:      # el mismo paso (también la otra banda) no es independiente
            continue
        if noche_de(r["datetime_utc"]) != noche or not valida(r):
            continue
        otra = otra or midio_crater(r)
        if not (((r.get("primary_cluster") or {}).get("vrp_mw") or 0) > 0):
            continue
        if _detecta_cerca(r, lat, lon, RADIO_REPLICA_KM):
            return False
    return True if otra else None


def v750_sin_banda_i(lat, lon, dt, sensor, indice):
    if not sensor.endswith("_750"):
        return None
    ri = indice.get((dt, sensor[:-4]))
    if ri is None or not valida(ri):
        return None
    if not midio_crater(ri) and not _detecta_cerca(ri, lat, lon, RADIO_BANDA_I_KM):
        return None
    return not _detecta_cerca(ri, lat, lon, RADIO_BANDA_I_KM)


def contar_pasadas_v375(recs: dict):
    """Pasadas VIIRS 375 válidas por franja de cenit (denominador de la firma de foco, a03)."""
    cnt = [0, 0, 0]
    for r in recs.values():
        s = r.get("sensor") or ""
        if s.startswith("VIIRS") and not s.endswith("_750") and valida(r):
            k = franja(r.get("sensor_zenith_deg"))
            if k is not None:
                cnt[k] += 1
    return cnt


# ---------- armado ----------
def _cargar(data: Path, nombre: str):
    recs = {}
    for dn in ("historia_34", "sombra_34"):       # la sombra gana, como Historia34.unir
        p = data / dn / f"{nombre}.json"
        if p.exists():
            for r in json.loads(p.read_text(encoding="utf-8")).get("records") or []:
                recs[(r["datetime_utc"], r["sensor"])] = r
    return recs


def correr_predicado(data: Path, frontend: Path):
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("no hay node")
    with tempfile.TemporaryDirectory() as td:
        sal = Path(td) / "pred.json"
        cp = subprocess.run([node, str(PREDICADO_JS), str(data), str(frontend), str(sal)], capture_output=True, text=True,
                            encoding="utf-8")
        if cp.returncode != 0:
            raise RuntimeError("el predicado del tablero falló: " + (cp.stderr or "")[-800:])
        return json.loads(sal.read_text(encoding="utf-8"))


def armar(data: Path, frontend: Path):
    pred = correr_predicado(data, frontend)
    prel = pred["preliminares"]
    filas = [f for f in pred["filas"] if f.get("lat") is not None and f.get("lon") is not None]
    todos = {v["name"]: _cargar(data, v["name"]) for v in prel}
    dia = set(pred["diurnas"])   # las marca diurno.js, la regla del tablero
    recs = {v: {k: r for k, r in rr.items() if f"{v}|{k[0]}|{k[1]}" not in dia} for v, rr in todos.items()}
    pas = {v: contar_pasadas_v375(rr) for v, rr in recs.items()}
    clas = clasificar(filas, pas, n_volcanes=len(prel))
    por_noche = {}
    for v, rr in recs.items():
        g = por_noche[v] = {}
        for r in rr.values():
            g.setdefault(noche_de(r["datetime_utc"]), []).append(r)
    det = {}
    por_v = {}
    for f in clas:
        v = f["volcan"]
        rr = recs[v]
        rec = rr.get((f["datetime_utc"], f["sensor"]), {"datetime_utc": f["datetime_utc"], "sensor": f["sensor"]})
        sr = sin_replica(f["lat"], f["lon"], rec, por_noche[v].get(f["noche"], []))
        det[f"{v}|{f['datetime_utc']}|{f['sensor']}"] = {
            "clase": f["clase"],
            "agua": f["clase"] == "agua",
            "borde": f["clase"] == "borde",
            "sin_replica": sr,
            "sin_otra_pasada": sr is None,
            "v750_sin_banda_i": v750_sin_banda_i(f["lat"], f["lon"], f["datetime_utc"], f["sensor"], rr),
            "fuente_noches": f["fuente_noches"],
            "vrp_mw": round(f["pub_crater"], 4),
        }
        por_v.setdefault(v, []).append(f)
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    vol = {}
    for v in prel:
        fs = por_v.get(v["name"], [])
        desp = despertar(fs)
        for f, m in zip(fs, desp):
            det[f"{v['name']}|{f['datetime_utc']}|{f['sensor']}"].update(m)
        clases = [f["clase"] for f in fs]
        conteo = {c: clases.count(c) for c in sorted(set(clases))}
        e = {"clase": clase_volcan(clases, v["name"]), "n_publicadas": len(fs), "por_clase": conteo,
             "ultima_publicada": max((f["datetime_utc"] for f in fs), default=None),
             "primer_record": min((k[0] for k in todos[v["name"]]), default=None),
             "fuente_max_noches": max((f["fuente_noches"] for f in fs), default=None),
             "umbral_nulo": (round(umbral_nulo(len(fs), len(prel)), 3) if fs else None),
             "despertar": resumen_despertar(fs, desp, ahora)}
        if v["name"] in CLASE_FIJA:
            e["clase_calculada"] = clase_volcan(clases, "")
            e["clase_fija_por"] = CLASE_FIJA[v["name"]][1]
        vol[v["name"]] = e
    return {"calculado_utc": ahora.strftime("%Y-%m-%d %H:%M"), "criterio_despertar": DESPERTAR,
            "origen": "auditoría S230 (2026-12-20), scripts/build_marcas_preliminares.py",
            "n_preliminares": len(prel), "volcanes": vol, "detecciones": det}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default="data")
    ap.add_argument("--frontend", default=str(RAIZ / "frontend"))
    ap.add_argument("--salida", required=True)
    a = ap.parse_args(argv)
    data = Path(a.data)
    if not (data / "sombra_34").is_dir() and not (data / "historia_34").is_dir():
        print(f"sin datos de preliminares en {data}", file=sys.stderr)
        return 2
    t0 = time.time()
    try:
        J = armar(data, Path(a.frontend))
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 2
    sal = Path(a.salida)
    sal.parent.mkdir(parents=True, exist_ok=True)
    sal.write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    cl = {}
    for e in J["volcanes"].values():
        cl[e["clase"]] = cl.get(e["clase"], 0) + 1
    print(f"marcas_preliminares: {len(J['detecciones'])} publicadas en {J['n_preliminares']} preliminares; "
          f"clases {cl}; {time.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
