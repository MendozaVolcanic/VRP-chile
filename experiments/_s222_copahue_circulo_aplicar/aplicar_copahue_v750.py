# -*- coding: utf-8 -*-
# FICHA SDA (Resolución CPLT N°372). Nombre: reemplazo de la serie VIIRS 750 de Copahue con la caja `circulo`.
# Propósito      : que la serie publicada de Copahue VIIRS 750 desde el 2025-02-15 use la misma región sensible que la
#                  detección vigente (PR #1327), para que un cambio en la serie sea del volcán y no del detector.
# Lógica         : compara, pasada por pasada, la serie publicada con el reproceso de la vía «código MIROVA» hecho con
#                  la caja `circulo`. Si la detección es la misma (conteo de píxeles, potencia y celdas), conserva el
#                  record publicado y sólo anota la caja; si cambia, entra el record del reproceso. Todo o nada.
# Datos entrada  : data/mirova_equivalent/Copahue.json; unión del reproceso (historia_circulo/Copahue.json.gz) y su
#                  informe de unión.
# Salida         : data/mirova_equivalent/Copahue.json reescrito (sólo con --aplicar) y un informe JSON.
# Responsable    : Nicolás Mendoza (SERNAGEOMIN). Reproceso aprobado por Nicolás el 2026-12-13.
"""Reemplaza la serie VIIRS 750 de Copahue con el reproceso de la caja `circulo` (S222, PR #1327).

POR QUÉ. En VIIRS 750 la vía «código MIROVA» busca píxeles calientes con un umbral sensible sólo dentro de una región por
volcán. En Copahue esa región era el cuadro `def` de MIROVA; el PR #1327 la cambia por `circulo` (el cuadro `def` más
toda celda a 4 km o menos del centro de la grilla). Desde el merge, el NRT escribe con `circulo`; la serie anterior
quedó con `def`. Una serie con dos cajas muestra un cambio que no es del volcán. Este script pasa a
`data/mirova_equivalent/` el reproceso con `circulo` (run 49108404781, despachado desde main `13437f5ad`, perfil
`_s172_retro_paquete`; su trozo 34 falló sólo porque el 2026-12-13 no había terminado y se repitió para 2026-11-27 a
2026-12-12 en el run 49126127887, desde el tag `s222-copahue-reproc-13437f5` del mismo commit), unido en
`historia_circulo/Copahue.json.gz`. Las pasadas VIIRS 750 del 2026-12-13 ya las escribió el NRT con `circulo`. Precedente: Cordón Caulle con `crater` (S184,
`experiments/_s184_pcc_crater_aplicar/`), del que este script es calco salvo las reglas marcadas «distinto de PCC».

REGLAS, y por qué:
- Sólo VIIRS 750 de Copahue: el cambio de #1327 no toca otro volcán ni otro sensor. MODIS y VIIRS 375 quedan iguales.
- Ventana [DESDE, HASTA] con HASTA = último día del reproceso; lo posterior lo escribe el NRT con `circulo`.
- Una pasada es la misma si coinciden el minuto de `datetime_utc` (con «T» o espacio) y el `sensor`.
- Distinto de PCC, MISMA DETECCIÓN: si el reproceso da el mismo `n_anomalous_pixels`, el mismo `vrp_mw` y el mismo
  conjunto de celdas `(fila, col)` de `anomaly_pixels`, se CONSERVA el record publicado y sólo se pone
  `diag_codigo_mirova.roi = "circulo"`. Así no se aplican de rebote a pasadas cuya detección no cambia otros cambios de
  código posteriores a su publicación (por ejemplo la clase desde el centro de la grilla de S216, que rige sólo hacia
  adelante). Un píxel sin fila o columna no se puede comparar: cuenta como detección distinta.
- Detección distinta: entra el record del reproceso y conserva el `first_processed_utc` del publicado (cuándo se
  publicó por primera vez); si el publicado no lo tenía, el nuevo tampoco. Cada cambio se lista con la potencia de antes
  y de después en el informe.
- Distinto de PCC, YA CON `circulo`: una pasada publicada que ya dice `circulo` la escribió el NRT con el código de
  #1327 o posterior; ya es de la detección vigente y no se toca (también hace idempotente el script, que el workflow
  puede correr hasta 5 veces sobre un main que el NRT sigue escribiendo).
- Distinto de PCC, PASADAS DE DÍA: el perfil del reproceso no procesa VIIRS de día (`enable_daytime_viirs: false`).
  Una pasada publicada de día (`diag_codigo_mirova.dayflag == 1`) sin par no es una descarga fallida: se conserva con
  su caja, se lista aparte y no cuenta en el tope de sin par. No se reprocesan: son 0 MW, el día en la réplica es una
  decisión abierta (#813) y reprocesarlas pediría despachar desde una rama con un perfil que no está en main; desde
  #1327 el NRT ya las escribe con `circulo`. `chequeo_caja_copahue.py` las cuenta aparte.
- Sin par nocturno: el reproceso no tiene esa pasada; con el mismo código de la vía sólo pasa si una descarga falló.
  Se conserva y se lista; sobre el tope se rehúsa. Además se rehúsa todo día con VIIRS 750 nocturno por reemplazar y
  ningún VIIRS 750 en la unión (un trozo que no bajó esa familia). El tope del .sh es 0.
- Pasadas sólo del reproceso: se agregan (la vía las ve con la caja nueva y el NRT no las tenía), pero con tope: el
  ensayo dio 0 y el .sh no tolera ninguna (verificador S222, hallazgo 1: sin tope, un reproceso con pasadas de más
  entraba sin aviso mientras las sin par sí se rehúsan).
- Todo record del reproceso tiene que venir del perfil `_s172_retro_paquete`, con `via_codigo_mirova` verdadero y con
  `regimen.codigo_sha` = `CODIGO_SHA` (el commit con `circulo`; lo vigila la prueba), y cada VIIRS 750 con
  `diag_codigo_mirova.roi` = `circulo`. La unión no puede tener huecos de calendario en la ventana.
- TODO O NADA: si algo se rehúsa, no escribe y sale con 2. Por defecto es ENSAYO; `--aplicar` escribe, a un archivo
  temporal que reemplaza al publicado sólo al terminar (verificador S222, hallazgo 3).
- Los días cubiertos por la unión se leen de su informe; el rehúso por día con VIIRS 750 nocturno publicado y ninguno
  en la unión lo comprueba además desde los records.

Uso:
    python experiments/_s222_copahue_circulo_aplicar/aplicar_copahue_v750.py --max-sin-par 0 --informe <json> [--aplicar]
Lo llama `aplicar_copahue_v750.sh` desde `.github/workflows/aplicar-reemplazo.yml` (A45).
Pruebas: tests/test_aplicar_copahue_circulo_s222.py.
"""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import os
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
VOLCAN = "Copahue"
PERFIL = "_s172_retro_paquete"
CODIGO_SHA = "13437f5ad349f5f6e71a996c8db5ca2379b8e804"
ROI = "circulo"
DESDE = "2025-02-15"
UNION = AQUI / "historia_circulo" / f"{VOLCAN}.json.gz"
INFORME_UNION = AQUI / "historia_circulo" / "informe_union.json"


class Rehusado(Exception):
    pass


# POR QUÉ estas funciones de clave y lectura: una misma pasada puede venir escrita con «T» o con espacio, y la caja,
# la marca de día y las celdas viven en subcampos que pueden faltar; leerlas en un solo lugar evita que dos reglas las
# lean distinto.

def es_v750(sensor) -> bool:
    """Convención A48: VIIRS_*_750 es la banda M (750 m); los demás VIIRS son 375 m."""
    s = str(sensor or "")
    return s.startswith("VIIRS") and s.endswith("_750")


def _minuto(dt) -> str:
    """'2026-11-11T13:09:21Z' y '2026-11-11 13:09' -> '2026-11-11 13:09'."""
    return str(dt or "").replace("T", " ").rstrip("Z")[:16]


def _clave(r: dict) -> tuple:
    return (_minuto(r.get("datetime_utc")), r.get("sensor"))


def _diag(r: dict) -> dict:
    d = r.get("diag_codigo_mirova")
    return d if isinstance(d, dict) else {}


def _roi(r: dict):
    return _diag(r).get("roi")


def _es_dia(r: dict) -> bool:
    return _diag(r).get("dayflag") == 1


def _dia(r: dict) -> str:
    return _minuto(r.get("datetime_utc"))[:10]


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# POR QUÉ la detección se define con estos tres campos: son lo que la vía decide (cuántos píxeles alerta, cuáles y la
# potencia que suma). Si coinciden, la caja nueva no cambió nada que el tablero muestre de esa pasada.

def _celdas(r: dict):
    """Conjunto de celdas alertadas, o None si algún píxel no trae fila o columna (no comparable)."""
    out = set()
    for p in r.get("anomaly_pixels") or []:
        if not isinstance(p, dict) or p.get("fila") is None or p.get("col") is None:
            return None
        out.add((p["fila"], p["col"]))
    return frozenset(out)


def misma_deteccion(a: dict, b: dict) -> bool:
    ca, cb = _celdas(a), _celdas(b)
    if ca is None or cb is None:
        return False
    return (a.get("n_anomalous_pixels") == b.get("n_anomalous_pixels") and a.get("vrp_mw") == b.get("vrp_mw")
            and ca == cb)


# POR QUÉ se valida la unión entera antes de tocar nada: el código, el perfil y la caja anotada en cada record son la
# única evidencia de que el reproceso es el de `circulo`; una unión mal armada no debe escribir ni un record.

def validar_union(union: dict, informe_union: dict, desde: str, hasta: str) -> None:
    if union.get("volcano") != VOLCAN:
        raise Rehusado(f"REHUSADO: la unión es de {union.get('volcano')!r}")
    for r in union.get("records", []):
        reg = r.get("regimen") or {}
        if reg.get("perfil") != PERFIL:
            raise Rehusado(f"REHUSADO: {_clave(r)} viene del perfil {reg.get('perfil')!r}")
        if reg.get("codigo_sha") != CODIGO_SHA:
            raise Rehusado(f"REHUSADO: {_clave(r)} viene del código {reg.get('codigo_sha')!r}, no de {CODIGO_SHA}")
        if r.get("via_codigo_mirova") is not True:
            raise Rehusado(f"REHUSADO: {_clave(r)} no es de la vía ({r.get('via_codigo_mirova')!r})")
        if es_v750(r.get("sensor")) and _roi(r) != ROI:
            raise Rehusado(f"REHUSADO: {_clave(r)} usó la región {_roi(r)!r}, no {ROI!r}")
    iv = (informe_union.get("volcanes") or {}).get(VOLCAN) or {}
    if iv.get("huecos"):
        raise Rehusado(f"REHUSADO: la unión tiene huecos de calendario: {iv['huecos'][:10]}")
    if not iv.get("desde") or iv["desde"] > desde or not iv.get("hasta") or iv["hasta"] < hasta:
        raise Rehusado(f"REHUSADO: la unión cubre {iv.get('desde')}..{iv.get('hasta')}, no {desde}..{hasta}")


def reemplazar(operacional: dict, union: dict, desde: str, hasta: str) -> tuple[dict, dict]:
    """Devuelve (store nuevo, informe). No modifica las entradas."""
    if operacional.get("volcano") != VOLCAN:
        raise Rehusado(f"REHUSADO: el store es de {operacional.get('volcano')!r}")
    # POR QUÉ un índice por pasada con rehúso ante repetidos: dos records de la misma pasada en la unión o en la serie
    # harían ambiguo cuál reemplaza a cuál.
    nuevos = {}
    for r in union.get("records", []):
        if es_v750(r.get("sensor")) and desde <= _dia(r) <= hasta:
            k = _clave(r)
            if k in nuevos:
                raise Rehusado(f"REHUSADO: pasada repetida en la unión: {k}")
            nuevos[k] = r
    salida, sin_par, dia_sin, cambios = [], [], [], []
    mismos = reemplazados = ya_circulo = tras = tras_otra_caja = 0
    vistos = set()
    dias_por_reemplazar = set()
    # POR QUÉ este recorrido conserva el orden publicado y copia todo lo que no es VIIRS 750 de la ventana: el
    # reemplazo no debe mover ni un byte de MODIS, VIIRS 375 ni de lo que está fuera de la ventana.
    for r in operacional.get("records", []):
        if not es_v750(r.get("sensor")):
            salida.append(copy.deepcopy(r))
            continue
        k = _clave(r)
        if k in vistos:
            raise Rehusado(f"REHUSADO: pasada repetida en la serie publicada: {k}")
        vistos.add(k)
        if _dia(r) < desde:
            salida.append(copy.deepcopy(r))
            continue
        if _dia(r) > hasta:
            tras += 1
            tras_otra_caja += _roi(r) != ROI
            salida.append(copy.deepcopy(r))
            continue
        if not isinstance(r.get("diag_codigo_mirova"), dict):
            raise Rehusado(f"REHUSADO: {k} no trae diag_codigo_mirova; no se puede anotar su caja")
        # POR QUÉ no se toca lo que ya dice `circulo`: lo escribió el NRT con la detección vigente.
        if _roi(r) == ROI:
            nuevos.pop(k, None)
            ya_circulo += 1
            salida.append(copy.deepcopy(r))
            continue
        if k in nuevos:
            n = nuevos.pop(k)
            if misma_deteccion(r, n):
                # POR QUÉ se conserva el publicado: la caja no cambió la detección; sólo se anota la caja vigente.
                m = copy.deepcopy(r)
                m["diag_codigo_mirova"]["roi"] = ROI
                salida.append(m)
                mismos += 1
            else:
                # POR QUÉ entra el reproceso: la caja cambió la detección; first_processed_utc sigue diciendo cuándo
                # se publicó por primera vez esa pasada.
                m = copy.deepcopy(n)
                if r.get("first_processed_utc"):
                    m["first_processed_utc"] = r["first_processed_utc"]
                else:
                    m.pop("first_processed_utc", None)
                salida.append(m)
                reemplazados += 1
                cambios.append({
                    "clave": list(k),
                    "vrp_antes": r.get("vrp_mw"), "vrp_despues": n.get("vrp_mw"),
                    "n_antes": r.get("n_anomalous_pixels"), "n_despues": n.get("n_anomalous_pixels"),
                    "clase_antes": r.get("distance_class"), "clase_despues": n.get("distance_class"),
                    "dist_km_antes": r.get("final_hotspot_dist_km"), "dist_km_despues": n.get("final_hotspot_dist_km"),
                })
        elif _es_dia(r):
            # POR QUÉ aparte: el perfil del reproceso no procesa VIIRS de día; su falta no es una descarga fallida.
            dia_sin.append(copy.deepcopy(r))
            salida.append(copy.deepcopy(r))
        else:
            sin_par.append(copy.deepcopy(r))
            salida.append(copy.deepcopy(r))
        if not _es_dia(r):
            dias_por_reemplazar.add(_dia(r))
    agregados = [copy.deepcopy(r) for r in nuevos.values()]
    salida.extend(agregados)
    # Sólo por instante, y sort estable: los empates conservan el orden publicado.
    salida.sort(key=lambda r: _minuto(r.get("datetime_utc")))
    store = {k: v for k, v in operacional.items() if k != "records"}
    store["records"] = salida
    # POR QUÉ el tope se mide sólo sobre las nocturnas que había que reemplazar: las de día y las que ya dicen
    # `circulo` no esperan par.
    por_reemplazar = mismos + reemplazados + len(sin_par)
    dias_union = {_dia(r) for r in union.get("records", []) if es_v750(r.get("sensor")) and desde <= _dia(r) <= hasta}
    en_ventana = [r for r in salida if es_v750(r.get("sensor")) and desde <= _dia(r) <= hasta]
    informe = {
        "volcano": VOLCAN, "familia": "VIIRS750", "roi": ROI, "desde": desde, "hasta": hasta,
        "nocturnas_por_reemplazar": por_reemplazar,
        "misma_deteccion_conservados": mismos, "reemplazados_por_cambio": reemplazados,
        "ya_circulo_sin_tocar": ya_circulo, "agregados": len(agregados),
        "sin_par_conservados": len(sin_par),
        "fraccion_sin_par": round(len(sin_par) / por_reemplazar, 4) if por_reemplazar else 0.0,
        "sin_par_claves": [list(_clave(r)) for r in sin_par],
        "dia_sin_reproceso_conservados": len(dia_sin),
        "dia_sin_reproceso_sin_circulo": sum(1 for r in dia_sin if _roi(r) != ROI),
        "dia_sin_reproceso_claves": [list(_clave(r)) for r in dia_sin],
        "agregados_claves": [[*_clave(r), r.get("vrp_mw")] for r in agregados],
        "cambios": cambios,
        "v750_en_ventana_sin_circulo_tras_reemplazo": sum(1 for r in en_ventana if _roi(r) != ROI),
        "tras_ventana_sin_tocar": tras, "tras_ventana_con_otra_caja": tras_otra_caja,
        "dias_v750_publicados_sin_union": sorted(dias_por_reemplazar - dias_union),
        "records_antes": len(operacional.get("records", [])), "records_despues": len(salida),
        "otros_sensores_intactos": sum(1 for r in salida if not es_v750(r.get("sensor"))),
    }
    return store, informe


# POR QUÉ todo o nada: el informe se arma completo antes de escribir y cualquier rehúso sale con 2 sin tocar el JSON;
# una serie a medio reemplazar tendría dos cajas sin que nada lo diga.

def correr(datos: Path, union_p: Path, informe_union_p: Path, hasta: str | None, max_sin_par: float,
           aplicar: bool, max_agregados: int = 0) -> dict:
    union = json.loads(gzip.decompress(union_p.read_bytes()))
    inf_u = json.loads(informe_union_p.read_text(encoding="utf-8"))
    hasta = hasta or (inf_u.get("volcanes") or {}).get(VOLCAN, {}).get("hasta")
    if not hasta:
        raise Rehusado("REHUSADO: no se sabe hasta qué día cubre la unión")
    date.fromisoformat(hasta)
    validar_union(union, inf_u, DESDE, hasta)
    ruta = datos / f"{VOLCAN}.json"
    sha_antes = _sha(ruta)
    operacional = json.loads(ruta.read_text(encoding="utf-8"))
    store, inf = reemplazar(operacional, union, DESDE, hasta)
    inf.update({"aplicado": False, "max_sin_par": max_sin_par, "max_agregados": max_agregados,
                "sha256_antes": sha_antes,
                "union_sha256": _sha(union_p), "codigo_sha_reproceso": CODIGO_SHA})
    if inf["dias_v750_publicados_sin_union"]:
        raise Rehusado(f"REHUSADO: días con VIIRS 750 nocturno publicado y ninguno en la unión: "
                       f"{inf['dias_v750_publicados_sin_union'][:10]}", inf)
    if inf["fraccion_sin_par"] > max_sin_par:
        raise Rehusado(f"REHUSADO: sin par {inf['fraccion_sin_par']:.2%} sobre el tope {max_sin_par:.2%}", inf)
    if inf["agregados"] > max_agregados:
        raise Rehusado(f"REHUSADO: {inf['agregados']} pasadas sólo del reproceso sobre el tope {max_agregados}", inf)
    if not aplicar:
        return inf
    tmp = ruta.with_name(ruta.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(store, f, indent=2)
    os.replace(tmp, ruta)
    inf["sha256_despues"] = _sha(ruta)
    inf["aplicado"] = True
    return inf


def main(argv=None) -> int:
    # reconfigure y no un TextIOWrapper nuevo: envolver cierra el flujo original (y la captura de pytest).
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datos", default=str(RAIZ / "data" / "mirova_equivalent"))
    ap.add_argument("--union", default=str(UNION))
    ap.add_argument("--informe-union", default=str(INFORME_UNION))
    ap.add_argument("--hasta", default=None, help="último día de la ventana (por defecto, el de la unión)")
    ap.add_argument("--max-sin-par", type=float, required=True)
    ap.add_argument("--max-agregados", type=int, default=0)
    ap.add_argument("--informe", required=True)
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args(argv)
    codigo = 0
    try:
        inf = correr(Path(a.datos), Path(a.union), Path(a.informe_union), a.hasta, a.max_sin_par, a.aplicar,
                     a.max_agregados)
    except Rehusado as e:
        print(e.args[0], file=sys.stderr)
        print("no se escribe nada", file=sys.stderr)
        inf = e.args[1] if len(e.args) > 1 else {"rehusado": e.args[0]}
        inf["rehusado"] = e.args[0]
        codigo = 2
    Path(a.informe).parent.mkdir(parents=True, exist_ok=True)
    Path(a.informe).write_text(json.dumps(inf, indent=1, ensure_ascii=False), encoding="utf-8")
    if codigo == 0:
        print(f"VIIRS750 {VOLCAN} {inf['desde']}..{inf['hasta']}: nocturnas {inf['nocturnas_por_reemplazar']}, "
              f"misma detección {inf['misma_deteccion_conservados']}, cambian {inf['reemplazados_por_cambio']}, "
              f"ya circulo {inf['ya_circulo_sin_tocar']}, agregados {inf['agregados']}, "
              f"sin par {inf['sin_par_conservados']}, de día sin reproceso {inf['dia_sin_reproceso_conservados']}, "
              f"tras la ventana {inf['tras_ventana_sin_tocar']}, aplicado {inf['aplicado']}")
    return codigo


if __name__ == "__main__":
    raise SystemExit(main())
