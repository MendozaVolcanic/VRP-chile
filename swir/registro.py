"""Registro por volcán de las escenas SWIR procesadas: `data/swir/<Volcan>/escenas.json` (esquema swir-escenas-v1).

FICHA (transparencia algorítmica, Resolución CPLT N°372; guía en GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md)
- Qué hace: guarda, valida y deduplica el resultado de los detectores SWIR por escena. No detecta ni clasifica: decide
  sólo qué versión de una escena queda publicada cuando el proveedor la reprocesa.
- Entradas: los bloques que arman `swir/detector_piso_a.py` y `swir/detector_piso_b.py` por escena.
- Salida: un JSON por volcán que lee `frontend/swir.html` (y nada de la vista clon de MIROVA).
- Contrato: D:/vrp-trabajo/temporales/s216-swir/DISENO.md §4 (S216, tarea del 2026-12-09).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ESQUEMA = "swir-escenas-v1"
BASE = Path(__file__).resolve().parents[1] / "data" / "swir"
MAX_PIXELES = 200

# POR QUÉ: USGS publica primero la versión RT (tiempo real, geolocalización preliminar) y días después la definitiva
# T1 o T2, con otro identificador (cambia la fecha de procesamiento y el sufijo). Una RT nunca reemplaza a una
# definitiva; una definitiva sí reemplaza a la RT. T1 y T2 son igual de definitivas (difieren en la calidad geométrica
# que USGS logró, no en que una corrija a la otra), así que entre ellas manda la primera registrada.
_RANGO_LANDSAT = {"RT": 0, "T2": 1, "T1": 1}

_LANDSAT = re.compile(r"^(L[COTEM]0\d)_(L1[A-Z]{2})_(\d{6})_(\d{8})_(\d{8})_(\d{2})_(RT|T1|T2)$")
_S2 = re.compile(r"^(S2[A-D])_MSIL1C_(\d{8}T\d{6})_N(\d{4})_R(\d{3})_(T\d{2}[A-Z]{3})_(\d{8}T\d{6})$")
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


def clave_escena(id_escena: str) -> str:
    """Identidad física de la adquisición, sin versión de procesamiento.

    Landsat (LANDSAT_PRODUCT_ID): satélite, path y fecha de adquisición (no la fila WRS, el nivel L1TP/L1GT, la fecha
    de procesamiento ni la categoría). POR QUÉ sin fila: dos filas consecutivas de la misma órbita se solapan y, si la
    caja del volcán cae en el solape, son la misma toma (Villarrica, filas 087 y 088 del path 232, 2026-11-19).
    Sentinel-2 L1C: misión y hora de inicio del datatake (no la tesela, la baseline Nxxxx ni la hora de generación del
    producto). POR QUÉ sin tesela: el registro es por volcán, y la misma toma leída desde otra tesela que también cubre
    la caja es la misma observación (verificador de #1265, H4); gana la que cubre más.
    """
    m = _LANDSAT.match(id_escena)
    if m:
        return f"{m.group(1)}_{m.group(3)[:3]}_{m.group(4)}"
    m = _S2.match(id_escena)
    if m:
        return f"{m.group(1)}_{m.group(2)}"
    raise ValueError(f"identificador de escena no reconocido: {id_escena!r}")


def _rango_version(id_escena: str) -> tuple:
    """Orden de preferencia entre versiones de la misma escena (mayor = mejor)."""
    m = _LANDSAT.match(id_escena)
    if m:
        return (_RANGO_LANDSAT[m.group(7)],)
    m = _S2.match(id_escena)
    if m:
        # POR QUÉ: una baseline más nueva de ESA corrige calibración o geometría de la misma adquisición.
        return (int(m.group(3)),)
    raise ValueError(f"identificador de escena no reconocido: {id_escena!r}")


def vacio(volcan: str) -> dict:
    return {"esquema": ESQUEMA, "volcan": volcan, "generado_utc": None, "escenas": []}


def ruta(volcan: str, base: Path | str = BASE) -> Path:
    return Path(base) / volcan / "escenas.json"


def cargar(volcan: str, base: Path | str = BASE) -> dict:
    p = ruta(volcan, base)
    if not p.exists():
        return vacio(volcan)
    doc = json.loads(p.read_text(encoding="utf-8"))
    validar(doc)
    return doc


def _con_dato(escena: dict) -> bool:
    return escena.get("piso_a") is not None


def _validos(escena: dict) -> int:
    return int((escena.get("calidad") or {}).get("pix_validos") or 0)


def misma_caja(escena: dict, caja: dict) -> bool:
    """¿La caja guardada en la escena es `caja` (centro y semilado)?

    POR QUÉ sin la grilla (crs): la misma toma leída desde otra fila WRS o tesela trae otro CRS con la misma caja.
    """
    c = escena.get("caja") or {}
    return all(c.get(k) == caja.get(k) for k in ("centro_lat", "centro_lon", "semilado_km"))


def guardada(doc: dict, id_escena: str) -> dict | None:
    """La escena registrada con la misma clave (misma toma, cualquier versión), o None."""
    clave = clave_escena(id_escena)
    return next((e for e in doc["escenas"] if clave_escena(e["id_escena"]) == clave), None)


def fraccion_valida(escena: dict) -> float | None:
    """Píxeles con dato sobre el total de la caja, o None si la escena no lo dice."""
    cal = escena.get("calidad") or {}
    total = cal.get("pix_total")
    return _validos(escena) / total if total else None


def ya_registrada(doc: dict, id_escena: str, caja: dict | None = None) -> bool:
    """True si esta versión (o una mejor) de la escena ya está y tiene dato: el workflow puede saltarla.

    POR QUÉ: una escena registrada con error (sin dato) se reintenta en la corrida siguiente; una RT registrada no
    exime de procesar la T1 cuando aparece. `caja` (centro_lat, centro_lon, semilado_km de la caja de hoy): si la
    guardada es otra, la escena se vuelve a procesar (S220: la caja de Cordón Caulle cambió en #1309 y la serie
    mezclaba dos cajas), salvo que la pedida sea una versión más vieja que la guardada (esa se reprocesa por su id).
    """
    clave = clave_escena(id_escena)
    for e in doc["escenas"]:
        if clave_escena(e["id_escena"]) == clave and _con_dato(e):
            guardada, pedida = _rango_version(e["id_escena"]), _rango_version(id_escena)
            if caja is not None and not misma_caja(e, caja):
                return pedida < guardada
            if guardada != pedida or e["id_escena"] == id_escena:
                return guardada > pedida or e["id_escena"] == id_escena
            # POR QUÉ: misma toma y misma versión desde otra fila WRS: sólo vale la pena leerla si la guardada no
            # cubre la caja entera.
            cal = e.get("calidad") or {}
            return _validos(e) >= int(cal.get("pix_total") or 0)
    return False


def agregar(doc: dict, escena: dict) -> bool:
    """Inserta o reemplaza la escena. Devuelve True si el documento cambió."""
    validar_escena(escena)
    clave = clave_escena(escena["id_escena"])
    for i, e in enumerate(doc["escenas"]):
        if clave_escena(e["id_escena"]) != clave:
            continue
        nueva, vieja = _rango_version(escena["id_escena"]), _rango_version(e["id_escena"])
        if _con_dato(e) and not _con_dato(escena):
            return False  # POR QUÉ: una falla de lectura no borra un resultado bueno ya publicado
        if _con_dato(e) and nueva >= vieja and not misma_caja(e, escena.get("caja") or {}):
            # POR QUÉ (S220): la escena se volvió a procesar porque la caja del volcán cambió; la recién procesada
            # trae la caja de hoy y reemplaza a la de la caja anterior.
            doc["escenas"][i] = escena
            return True
        if not _con_dato(e) and _con_dato(escena) and nueva >= vieja:
            doc["escenas"][i] = escena
            return True
        if nueva > vieja:
            doc["escenas"][i] = escena
            return True
        if nueva == vieja and _con_dato(e) and _con_dato(escena) and _validos(escena) > _validos(e):
            # POR QUÉ: la misma toma vista desde la fila WRS que cubre mejor la caja (más píxeles con dato).
            doc["escenas"][i] = escena
            return True
        return False
    doc["escenas"].append(escena)
    return True


def _entero_no_negativo(valor, nombre):
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ValueError(f"{nombre} debe ser entero >= 0, vino {valor!r}")


def validar_escena(e: dict) -> None:
    for campo in ("id_escena", "plataforma", "sensor", "fuente", "nivel", "fecha_utc", "pixel_m", "caja",
                  "calidad", "piso_a", "piso_b", "error"):
        if campo not in e:
            raise ValueError(f"falta el campo {campo!r} en {e.get('id_escena')!r}")
    clave_escena(e["id_escena"])
    if not isinstance(e["fecha_utc"], str) or not _FECHA.match(e["fecha_utc"]):
        raise ValueError(f"fecha_utc debe ser ISO 8601 UTC con Z: {e['fecha_utc']!r}")
    if not isinstance(e["pixel_m"], (int, float)) or e["pixel_m"] <= 0:
        raise ValueError(f"pixel_m inválido: {e['pixel_m']!r}")
    # POR QUÉ (A7): «no se pudo procesar» y «se procesó y no hubo alerta» son cosas distintas y la página las muestra
    # distinto. Sin dato = piso_a null con error que dice por qué; con dato = piso_a con conteo y sin error.
    a = e["piso_a"]
    if a is None:
        if not e["error"]:
            raise ValueError("piso_a null exige un error que explique por qué no hay dato")
    else:
        if e["error"]:
            raise ValueError("una escena con error no puede traer conteo del piso A (sería un cero falso)")
        _entero_no_negativo(a.get("n_pix_alerta"), "piso_a.n_pix_alerta")
        if "n_pix_paso1" in a:
            _entero_no_negativo(a["n_pix_paso1"], "piso_a.n_pix_paso1")
        if len(a.get("pixeles") or []) > MAX_PIXELES:
            raise ValueError(f"piso_a.pixeles tiene más de {MAX_PIXELES} entradas")
    b = e["piso_b"]
    if b is not None:
        # POR QUÉ: el piso B es experimental (Layana et al. 2020 adaptado). Si el registro pierde el rótulo, la página
        # podría mostrarlo como si fuera MIROVA.
        if b.get("experimental") is not True or b.get("rotulo") != "No es MIROVA":
            raise ValueError("piso_b debe ir con experimental: true y rotulo: 'No es MIROVA'")


def validar(doc: dict) -> None:
    if doc.get("esquema") != ESQUEMA:
        raise ValueError(f"esquema desconocido: {doc.get('esquema')!r}")
    vistas = set()
    for e in doc["escenas"]:
        validar_escena(e)
        clave = clave_escena(e["id_escena"])
        if clave in vistas:
            raise ValueError(f"escena repetida: {clave}")
        vistas.add(clave)


def guardar(doc: dict, base: Path | str = BASE, generado_utc: str | None = None) -> Path:
    """Valida, ordena por fecha y escribe con una escena por línea (diff de git legible)."""
    if generado_utc is not None:
        doc["generado_utc"] = generado_utc
    doc["escenas"].sort(key=lambda e: (e["fecha_utc"], e["id_escena"]))
    validar(doc)
    p = ruta(doc["volcan"], base)
    p.parent.mkdir(parents=True, exist_ok=True)
    cabeza = {k: doc[k] for k in ("esquema", "volcan", "generado_utc")}
    partes = [json.dumps(cabeza, ensure_ascii=False)[:-1] + ', "escenas": [']
    filas = [json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in doc["escenas"]]
    texto = partes[0] + ("\n" + ",\n".join(filas) + "\n" if filas else "") + "]}\n"
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(texto, encoding="utf-8")
    tmp.replace(p)
    return p
