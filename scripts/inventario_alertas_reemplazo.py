# -*- coding: utf-8 -*-
# FICHA SDA (Resolución CPLT N°372). Nombre: inventario de alertas perdidas en un reemplazo de historia.
# Propósito      : que ningún reemplazo de la historia publicada borre una alerta sin que quede escrito por qué.
# Lógica         : compara los records publicados antes del reemplazo (una referencia de git o una carpeta) con los
#                  que deja el reemplazo en el árbol de trabajo. Una alerta es un record que el tablero publica: el
#                  predicado del tablero (isValidDetection, isSummitDetection, filtros de artefacto y magnitud mostrada)
#                  ejecutado con node desde frontend/index.html, el mismo que usa scripts/banco_paridad.py. Si un
#                  record publicado antes queda sin publicar o desaparece, y no está en la lista de explicaciones,
#                  el reemplazo se bloquea (salida 1) y se lista la pérdida al operador. Si no puede leer el antes o
#                  el después (carpeta del antes inexistente, JSON ilegible o sin una lista `records` de records), sale
#                  con 2 y no da «0 pérdidas»: no pudo mirar (S216, R12FZ-101 y 112 de la ronda 12 de Codex).
# Datos entrada  : los JSON de data/mirova_equivalent/, data/historia_34/ y data/sombra_34/ (o las carpetas pedidas),
#                  antes y después; docs/alertas_perdidas_explicadas.json.
# Salida         : inventario en pantalla, en el resumen del job de GitHub y, si se pide, en un JSON. No escribe datos.
# Responsable    : Nicolás Mendoza (SERNAGEOMIN). Decisión 5 del acta de la auditoría S213 (D-601), 2026-12-07.
"""Inventario de alertas perdidas antes de un reemplazo de historia (S214, decisión 5 del acta S213, D-601).

POR QUÉ. El 2026-11-12 a las 21:37 UTC el reemplazo de la serie de los 11 volcanes con la vía «código MIROVA» borró
la alerta de Cordón Caulle de VIIRS 375 NOAA-20 del 2026-11-07 06:30 (0,339 MW, cráter, 4 píxeles), que MIROVA
también publicó (0,36 MW). No la borró el paso de NRT a Standard (ese conservó los 0,339 MW), sino el reemplazo:
la vía, sobre el mismo gránulo, no alertó la celda decisiva por 4 % (experiments/_s213_audit/vd/VEREDICTO.md, 601).
El camino de reemplazo de historia no pasa por las protecciones de store.py (R8FU-103), así que nada avisó.

QUÉ HACE. Para cada JSON de las carpetas pedidas que el reemplazo cambió, toma los records (clave: datetime_utc y
sensor) que el tablero publicaba antes. Los que siguen iguales no se recalculan. Los que cambiaron o desaparecieron se
pasan otra vez por el predicado del tablero; si ya no se publican, son alertas perdidas. Cada pérdida necesita una
entrada en docs/alertas_perdidas_explicadas.json (volcán, sensor, datetime_utc y una explicación no vacía); si falta
alguna, sale con 1 y el workflow no empuja. Una alerta nueva (antes no y ahora sí) se lista, pero no bloquea.

PREFILTRO. El tablero no publica un record sin magnitud: sólo pasan por node los records con algún VRP positivo
(vrp_mw, vrp_mir_mw, primary_cluster.vrp_mw, f5_core_vrp_mw o la suma de anomaly_pixels). Un record sin magnitud
cuenta como no publicado sin llamar a node.

NO PUDE MIRAR NO ES VERDE (S216, acta de la ronda 12 de Codex, decisión 1: R12FZ-101 y 112). Con --antes-dir, cada
carpeta pedida tiene que existir en la copia del antes; un archivo listado en el antes (carpeta o referencia de git)
tiene que poder leerse; y todo JSON, antes o después, tiene que ser un objeto con una lista `records` de objetos. Si no,
sale con 2. Con --antes, una carpeta que no está ni en la referencia ni en el después (mal escrita) también sale con 2.
Un archivo que sólo está en el después (volcán sin historia previa) es nuevo y sigue pasando, igual que una carpeta que
sólo está en el después.

Uso:
  python scripts/inventario_alertas_reemplazo.py --antes origin/main [--carpeta data/mirova_equivalent ...]
  python scripts/inventario_alertas_reemplazo.py --antes-dir RUTA_DE_UNA_COPIA [--carpeta ...]
Salida: 0 sin pérdidas sin explicar; 1 con pérdidas sin explicar; 2 error de uso o de lectura.
Prueba: tests/test_inventario_alertas_reemplazo_s214.py (caso real de Cordón Caulle del 2026-11-07 06:30).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

CARPETAS_DEFECTO = ["data/mirova_equivalent", "data/historia_34", "data/sombra_34"]
EXPLICACIONES_DEFECTO = ROOT / "docs" / "alertas_perdidas_explicadas.json"
INNER_DEFECTO = 5.0
# S215: carpetas cuyos records traen distance_class vacío y a las que el tablero se la calcula antes de decidir
# (derivarClaseSombra de frontend/index.html, para los 34 y su historia). En data/mirova_equivalent no la calcula.
CARPETAS_CLASE_DERIVADA = {"data/historia_34", "data/sombra_34"}


def normalizar_carpeta(c):
    """«./data/sombra_34/», «data\\sombra_34» y «data/sombra_34» son la misma carpeta: si no, la de los 34 escrita de
    otra forma no derivaría la clase y el inventario daría 0 pérdidas sin mirar (verificador limpio S215)."""
    import posixpath
    return posixpath.normpath(str(c).replace("\\", "/"))

# POR QUÉ se ejecuta la función del tablero y no una copia (A102): la clase que decide si una alerta de los 34 se
# publica es la que calcula derivarClaseSombra en el navegador; una copia en Python se separaría de ella sin aviso.
_JS_CLASE = r"""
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
const m = src.match(/const RADIO_CUMBRE_SOMBRA_KM\s*=\s*([^;]+);/);
if (!m) throw new Error('no encontre const RADIO_CUMBRE_SOMBRA_KM');
const recs = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
eval([m[0], extraer('derivarClaseSombra'), 'derivarClaseSombra(recs);'].join(';'));
console.log(JSON.stringify(recs.map(r => r.distance_class === undefined ? null : r.distance_class)));
"""


def clases_derivadas(records):
    """distance_class de cada record después de derivarClaseSombra del tablero (ejecutada con node)."""
    import tempfile
    from banco_paridad import HTML
    minimos = [{"distance_class": r.get("distance_class"),
                "primary_cluster": {"centroid_dist_km": (r.get("primary_cluster") or {}).get("centroid_dist_km")}
                if r.get("primary_cluster") else None} for r in records]
    with tempfile.TemporaryDirectory() as tmp:
        runner, datos = Path(tmp) / "c.js", Path(tmp) / "c.json"
        runner.write_text(_JS_CLASE, encoding="utf-8")
        datos.write_text(json.dumps(minimos), encoding="utf-8")
        o = subprocess.run(["node", str(runner), str(HTML), str(datos)], capture_output=True, text=True, timeout=600)
    if o.returncode != 0:
        raise RuntimeError("node fallo al derivar la clase: " + o.stderr[-1500:])
    return json.loads(o.stdout)


def _clave(r):
    return (r.get("datetime_utc"), r.get("sensor"))


def _tiene_magnitud(r):
    # POR QUÉ vrp_mir_mw (S216, R12FZ-109): en un record sin cúmulo el tablero muestra `r.vrp_mw ?? r.vrp_mir_mw`
    # (mirovaEqVrp de frontend/index.html); sin esa clave el prefiltro descartaba un record que el tablero publica.
    # El prefiltro sólo puede descartar lo que el tablero no publica; la decisión la toma node.
    # Prueba: test_r12fz109_el_inventario_publica_lo_mismo_que_el_tablero_con_cada_magnitud.
    pc = r.get("primary_cluster") or {}
    vals = [r.get("vrp_mw"), r.get("vrp_mir_mw"), pc.get("vrp_mw"), r.get("f5_core_vrp_mw")]
    vals.append(sum((p.get("vrp_mw") or 0) for p in (r.get("anomaly_pixels") or []) if isinstance(p, dict)))
    return any(isinstance(v, (int, float)) and v > 0 for v in vals)


def radios_inner():
    """inner_radius_km por volcán: el del tablero (frontend/volcanes.js desde S221) para los 11 y el de volcanoes.yaml para el
    resto, que es de donde lo toma el tablero de los preliminares."""
    import yaml
    out = {}
    with open(ROOT / "volcanoes.yaml", encoding="utf-8") as fh:
        y = yaml.safe_load(fh)
    for v in (y.get("volcanoes") if isinstance(y, dict) else y) or []:
        if isinstance(v, dict) and v.get("name") and v.get("inner_radius_km") is not None:
            out[v["name"]] = float(v["inner_radius_km"])
    from banco_paridad import inner_desde_html
    out.update(inner_desde_html())
    return out


def publicados(records, inner, correr=None, derivar_clase=False):
    """Lista de 0/1 (publica el tablero) para cada record, en orden. `correr` permite sustituir node en pruebas.
    Con `derivar_clase` (los 34), la clase vacía se completa antes como lo hace el tablero."""
    from banco_paridad import CAMPOS_JS, correr_node
    correr = correr or correr_node
    clases = clases_derivadas(records) if derivar_clase and records else None
    idx, casos = [], []
    for i, r in enumerate(records):
        if not _tiene_magnitud(r):
            continue
        slim = {k: r.get(k) for k in CAMPOS_JS if k != "anomaly_pixels"}
        if clases is not None:
            slim["distance_class"] = clases[i]
        if r.get("f5_core_vrp_mw") is None:
            slim["anomaly_pixels"] = [{k: p.get(k) for k in ("lat", "lon", "vrp_mw", "bt_k")}
                                      for p in (r.get("anomaly_pixels") or []) if isinstance(p, dict)]
        idx.append(i)
        casos.append([slim, inner])
    out = [0] * len(records)
    if casos:
        for i, p in zip(idx, correr(casos)):
            out[i] = int(p[4])
    return out


def comparar_archivo(volcan, antes, despues, inner, correr=None, derivar_clase=False):
    """(perdidas, nuevas): listas de dicts con volcán, sensor, datetime_utc y la magnitud antes y después."""
    a = {_clave(r): r for r in (antes or {}).get("records", [])}
    d = {_clave(r): r for r in (despues or {}).get("records", [])}
    # Sólo importa lo que el reemplazo tocó: un record idéntico publica igual antes y después.
    cambiados = [k for k in a if d.get(k) != a[k]]
    pub_a = publicados([a[k] for k in cambiados], inner, correr, derivar_clase)
    antes_pub = [k for k, p in zip(cambiados, pub_a) if p]
    seguidos = [k for k in antes_pub if k in d]
    pub_d = dict(zip(seguidos, publicados([d[k] for k in seguidos], inner, correr, derivar_clase)))
    perdidas = []
    for k in antes_pub:
        if pub_d.get(k, 0):
            continue
        ra, rd = a[k], d.get(k)
        perdidas.append({"volcan": volcan, "datetime_utc": k[0], "sensor": k[1],
                         "vrp_antes": ra.get("vrp_mw"), "vrp_despues": None if rd is None else rd.get("vrp_mw"),
                         "despues": "ausente" if rd is None else "sin publicar"})
    nuevos = [k for k in d if a.get(k) != d[k]]
    pub_n = publicados([d[k] for k in nuevos], inner, correr, derivar_clase)
    pub_previo = set(antes_pub)
    nuevas = [{"volcan": volcan, "datetime_utc": k[0], "sensor": k[1], "vrp_despues": d[k].get("vrp_mw")}
              for k, p in zip(nuevos, pub_n) if p and k not in pub_previo]
    return perdidas, nuevas


MAX_DIAS_TRAMO = 731   # dos años: la historia publicada de un volcán; un tramo más largo no es «acotado»
_FMT = "%Y-%m-%d %H:%M"


def cargar_explicaciones(ruta):
    """Lista de reglas (volcán, sensor, desde, hasta, explicación). Cada entrada nombra un volcán y un sensor concretos
    (sin comodines), trae explicación, `aprobado_por` y `fecha` no vacíos, y o bien una pasada (`datetime_utc`), o bien
    un tramo (`desde` y `hasta`, inclusive, AAAA-MM-DD HH:MM, de a lo más MAX_DIAS_TRAMO días).

    POR QUÉ el tramo: un cambio de detector aprobado borra muchas alertas a la vez (el reemplazo de Cordón Caulle del
    2026-11-12 habría listado 699 contra su padre directo); la explicación se registra una vez por tramo y sensor, pero el
    inventario las lista todas. POR QUÉ tan estricto (verificador de #1218): con un comodín o un tramo sin tope, una sola
    entrada podía explicar cualquier pérdida. Una entrada inválida es un error (ValueError, salida 2), no se ignora."""
    from datetime import datetime
    ruta = Path(ruta)
    if not ruta.exists():
        return []
    data = json.loads(ruta.read_text(encoding="utf-8"))
    out, malas = [], []
    for n, e in enumerate(data.get("alertas", [])):
        faltan = [k for k in ("volcan", "sensor", "explicacion", "aprobado_por", "fecha") if not str(e.get(k) or "").strip()]
        if faltan:
            malas.append(f"entrada {n}: falta {', '.join(faltan)}")
            continue
        if "*" in str(e["volcan"]) or "*" in str(e["sensor"]):
            malas.append(f"entrada {n}: sin comodines en volcán ni sensor")
            continue
        if e.get("datetime_utc"):
            desde = hasta = str(e["datetime_utc"])
        else:
            desde, hasta = str(e.get("desde") or ""), str(e.get("hasta") or "")
        try:
            d0, d1 = datetime.strptime(desde, _FMT), datetime.strptime(hasta, _FMT)
        except ValueError:
            malas.append(f"entrada {n}: fechas fuera de formato AAAA-MM-DD HH:MM ({desde!r}, {hasta!r})")
            continue
        if d1 < d0 or (d1 - d0).days > MAX_DIAS_TRAMO:
            malas.append(f"entrada {n}: tramo {desde} a {hasta} al revés o de más de {MAX_DIAS_TRAMO} días")
            continue
        out.append((e["volcan"], e["sensor"], desde, hasta, str(e["explicacion"]).strip()))
    if malas:
        raise ValueError("registro de explicaciones inválido: " + "; ".join(malas))
    return out


def explicacion_de(perdida, reglas):
    """La explicación registrada para una alerta perdida, o None."""
    for volcan, sensor, desde, hasta, texto in reglas:
        if volcan == perdida["volcan"] and sensor == perdida["sensor"] and desde <= str(perdida["datetime_utc"]) <= hasta:
            return texto
    return None


def _git_show(repo, ref, ruta):
    o = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{ruta}"], capture_output=True)
    return o.stdout if o.returncode == 0 else None


def _git_ls(repo, ref, carpeta):
    o = subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", f"{ref}:{carpeta}"],
                       capture_output=True, text=True)
    if o.returncode != 0:
        # Una carpeta que no existía antes es válida (todo es nuevo); una referencia que no existe, no. None: la carpeta
        # no está en la referencia (quien llama decide si eso es una carpeta nueva o una mal escrita).
        v = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
                           capture_output=True)
        if v.returncode != 0:
            raise ValueError(f"la referencia de git {ref!r} no existe en {repo}")
        return None
    return [n for n in o.stdout.split() if n.endswith(".json")]


def _leer(b, donde):
    """El JSON de records, o None si el archivo no está. POR QUÉ (S216, R12FZ-112): antes, un JSON con otro esquema
    volvía como None, igual que un archivo ausente, y el antes roto se contaba como archivo nuevo (0 pérdidas). Ahora
    un archivo que está y no se puede leer como records es un error (ValueError, salida 2)."""
    if b is None:
        return None
    try:
        d = json.loads(b if isinstance(b, str) else b.decode("utf-8"))
    except ValueError as e:
        raise ValueError(f"no pude leer {donde}: JSON ilegible ({e})") from None
    if not (isinstance(d, dict) and isinstance(d.get("records"), list)
            and all(isinstance(r, dict) for r in d["records"])):
        raise ValueError(f"no pude leer {donde}: no es un objeto con una lista «records» de records")
    return d


def pares(carpetas, antes_ref=None, antes_dir=None, despues_dir=ROOT, repo=ROOT):
    """(carpeta, volcán, antes, después) de cada JSON de records que cambió en las carpetas. Antes: la referencia de git
    `antes_ref` del repositorio `repo`, o la carpeta `antes_dir`. Después: el árbol `despues_dir`."""
    for carpeta in carpetas:
        actual = Path(despues_dir) / carpeta
        if antes_ref:
            listado = _git_ls(repo, antes_ref, carpeta)
            # POR QUÉ (S216, verificador limpio de #1244): una --carpeta mal escrita no está ni en la referencia ni en
            # el después, y daba 0 con «0 archivos cambiados» sin mirar nada (la variante git de R12FZ-101). Ausente
            # en la referencia y presente en el después es una carpeta nueva de verdad: todo es nuevo y pasa.
            if listado is None and not actual.is_dir():
                raise ValueError(f"no pude mirar: la carpeta {carpeta} no está en {antes_ref} ni en el después "
                                 f"({actual}); ¿está bien escrita?")
            nombres_antes = set(listado or [])
        else:
            # POR QUÉ (S216, R12FZ-101): una carpeta del antes que no existe (ruta mal escrita, copia a otro nivel) se
            # leía como «nada publicado antes» y el inventario daba 0 pérdidas sin haber mirado. Con una referencia de
            # git la carpeta ausente sí vale (la referencia existe y la carpeta es nueva); en una copia en disco no hay
            # cómo distinguirlo, así que una carpeta nueva de verdad se crea vacía en la copia.
            base = Path(antes_dir) / carpeta
            if not base.is_dir():
                raise ValueError(f"no pude mirar el antes: la carpeta {base} no existe. Si es nueva de verdad, créala "
                                 "vacía en la copia del antes o usa --antes con una referencia de git")
            nombres_antes = {p.name for p in base.glob("*.json")}
        nombres = nombres_antes | ({p.name for p in actual.glob("*.json")} if actual.is_dir() else set())
        for n in sorted(nombres):
            if n.endswith("_recent.json"):
                continue
            ruta = f"{carpeta}/{n}"
            if n not in nombres_antes:
                b_antes = None                       # sólo está en el después: archivo nuevo
            elif antes_ref:
                b_antes = _git_show(repo, antes_ref, ruta)
                if b_antes is None:
                    raise ValueError(f"no pude leer {ruta} en {antes_ref}, aunque git lo lista")
            else:
                b_antes = (Path(antes_dir) / ruta).read_bytes()
            p_desp = Path(despues_dir) / ruta
            b_desp = p_desp.read_bytes() if p_desp.exists() else None
            if b_antes == b_desp:
                # POR QUÉ (S216, R13FAA-107; decisión 2 del acta de la ronda 13): idénticos no pierden alertas, pero
                # dos copias iguales e inválidas daban «0 pérdidas» sin haber mirado. Se valida igual (salida 2).
                _leer(b_desp, f"{ruta} (igual en el antes y el después)")
                continue
            antes = _leer(b_antes, f"{ruta} del antes")
            despues = _leer(b_desp, f"{ruta} del después")
            yield carpeta, n[:-5], antes, despues


def inventario(carpetas, explicaciones, antes_ref=None, antes_dir=None, despues_dir=ROOT, repo=ROOT, correr=None):
    inner = radios_inner()
    carpetas = [normalizar_carpeta(c) for c in carpetas]
    perdidas, nuevas, archivos = [], [], 0
    for carpeta, volcan, antes, despues in pares(carpetas, antes_ref, antes_dir, despues_dir, repo):
        archivos += 1
        p, n = comparar_archivo(volcan, antes, despues, inner.get(volcan, INNER_DEFECTO), correr,
                                carpeta in CARPETAS_CLASE_DERIVADA)
        perdidas += p
        nuevas += n
    for p in perdidas:
        p["explicacion"] = explicacion_de(p, explicaciones)
    sin_explicar = [p for p in perdidas if not p["explicacion"]]
    return {"archivos_cambiados": archivos, "perdidas": perdidas, "sin_explicar": sin_explicar, "nuevas": nuevas}


def _texto(inv):
    lin = [f"Inventario de alertas del reemplazo: {inv['archivos_cambiados']} archivos cambiados, "
           f"{len(inv['perdidas'])} alertas perdidas ({len(inv['sin_explicar'])} sin explicar), "
           f"{len(inv['nuevas'])} alertas nuevas."]
    for p in inv["perdidas"]:
        estado = "EXPLICADA: " + p["explicacion"] if p["explicacion"] else "SIN EXPLICAR"
        lin.append(f"- perdida {p['volcan']} {p['sensor']} {p['datetime_utc']}: {p['vrp_antes']} MW, después "
                   f"{p['despues']} ({estado})")
    for n in inv["nuevas"][:50]:
        lin.append(f"- nueva {n['volcan']} {n['sensor']} {n['datetime_utc']}: {n['vrp_despues']} MW")
    if len(inv["nuevas"]) > 50:
        lin.append(f"- ... y {len(inv['nuevas']) - 50} nuevas más (en el JSON de salida)")
    return "\n".join(lin)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--antes", help="referencia de git con la historia antes del reemplazo (p. ej. origin/main)")
    g.add_argument("--antes-dir", help="carpeta raíz con una copia de la historia antes del reemplazo")
    ap.add_argument("--carpeta", action="append", help="carpeta de JSON a comparar (repetible); "
                    f"por defecto {', '.join(CARPETAS_DEFECTO)}")
    ap.add_argument("--despues-dir", default=str(ROOT), help="árbol con la historia después del reemplazo "
                    "(por defecto, el árbol de trabajo del repositorio)")
    ap.add_argument("--repo", default=str(ROOT), help="repositorio de git donde se lee --antes")
    ap.add_argument("--explicaciones", default=str(EXPLICACIONES_DEFECTO))
    ap.add_argument("--salida", help="escribe el inventario completo en este JSON")
    a = ap.parse_args(argv)
    try:
        inv = inventario(a.carpeta or CARPETAS_DEFECTO, cargar_explicaciones(a.explicaciones),
                         antes_ref=a.antes, antes_dir=a.antes_dir, despues_dir=a.despues_dir, repo=a.repo)
    except (OSError, ValueError, RuntimeError) as e:
        print(f"::error::el inventario de alertas no se pudo hacer: {e}. "
              "Esto no es «0 pérdidas»: el reemplazo no sigue hasta que el inventario pueda leer el antes y el después.")
        return 2
    texto = _texto(inv)
    print(texto)
    if a.salida:
        Path(a.salida).write_text(json.dumps(inv, ensure_ascii=False, indent=1), encoding="utf-8")
    resumen = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumen:
        with open(resumen, "a", encoding="utf-8") as fh:
            fh.write("## Inventario de alertas del reemplazo\n\n" + texto + "\n")
    if inv["sin_explicar"]:
        print("::error::el reemplazo borra alertas publicadas sin explicación registrada en "
              f"{a.explicaciones}. Explícalas ahí (con el sí de Nicolás) o corrige el reemplazo.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
