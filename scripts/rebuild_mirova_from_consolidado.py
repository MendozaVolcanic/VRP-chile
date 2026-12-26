"""
rebuild_mirova_from_consolidado.py — Regenerate any data/mirova/<Volcano>.json
from the authoritative text-scraped CSV (registro_vrp_consolidado.csv).

Generalisation of rebuild_mirova_lascar.py (retirado en S241; en la historia de git). Use this for
any new volcano before trusting it as a validation reference.

Usage:
    python scripts/rebuild_mirova_from_consolidado.py <JsonName> <CsvName> [--source PATH]
    python scripts/rebuild_mirova_from_consolidado.py PuyehueCordonCaulle "Puyehue-Cordon Caulle"
    python scripts/rebuild_mirova_from_consolidado.py Tupungatito Tupungatito
    python scripts/rebuild_mirova_from_consolidado.py Llaima Llaima --source data/mirova_reference/mirova_v1_snapshot/registro_vrp_consolidado.csv

S77 (2026-05-24): hardcoded 14042026 CSV no longer exists. Default source is now
the canonical 'latest_consolidado.csv' at repo root (refreshed by Mirova-v1
scraper). For historical rescue use --source pointing at
mirova_v1_snapshot/registro_vrp_consolidado.csv (longer history, 17,966 rows).

The first arg is the JSON stem used by data/mirova/<stem>.json (matching
volcanoes.yaml 'name' field). The second is the 'Volcan' value as it appears
in the CSV (which may differ: hyphens, spaces, accents).

If the destination JSON exists it is backed up to
  data/mirova/<stem>_OLD_pre_consolidado.json
before overwriting.
"""
import argparse
import csv
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).parent.parent
# Session 12 2026-04-14: swap from '10.04.2026' (11668 rows) to '14042026'
# (12437 rows, +769 rows, +4 days of coverage through Apr 14 including 37
# new refs in the Apr 10-14 window previously missing from our NRT gap).
# Older CSVs preserved on disk for historical reproducibility.
DEFAULT_SOURCE = REPO / "latest_consolidado.csv"


# S150 (auditoria S150, B-H4/B-H5; decision de Nicolas 2026-10-09, opcion a): la linea de MIROVA del tablero
# leia solo la tabla y solo "Muy Bajo"/"Bajo", y en la erupcion de Nevados de Chillan perdia las dos pasadas
# mas fuertes del 2026-10-01 (9,0 MW y 10,0 MW "Moderado", llegadas solo por OCR). La escala de MIROVA
# tiene cinco niveles de actividad; "Moderado" ya aparecio en el OCR, que era la condicion que la regla de
# abajo exigia para ampliar el conjunto. NULO y FALSO POSITIVO siguen fuera. "Medio" es la etiqueta que usaba
# la version 21 del OCR (hasta el 2026-06-10, 196 alertas, mediana 1,9 MW) para el nivel que despues se llama
# "Moderado".
CLASES_ALERTA = {"Muy Bajo", "Bajo", "Medio", "Moderado", "Alto", "Muy Alto"}
RAIZ_REAL = Path(__file__).resolve().parent.parent   # REPO puede apuntar a otro lado en los tests

# V31.1 de Mirova-v1 (2026-10-15): MIROVA tiene una sola imagen de distancia por volcan y sensor. Si el OCR
# corre cuando MIROVA ya proceso la pasada siguiente, esa imagen es de la otra pasada; desde V31.1 el scraper
# guarda igual el VRP de la pasada (sale de su propia celda en Latest10NTI) con tipo propio
# ALERTA_SIN_GEOMETRIA_OCR, la distancia VACIA y la clase SIN_GEOMETRIA. Caso: Nevados de Chillan 2026-10-15
# 05:00 UTC, 22,13 MW en VIIRS 375, que la tabla nunca trajo. Entran a la serie de MIROVA del tablero (lo que
# aprobo Nicolas) con `sin_geometria: true` y `distancia_km: null` (desconocida, nunca 0), y el tablero las
# dibuja con su propia marca. No son alerta del criterio de victoria (ver clase_mirova).
TIPO_SIN_GEOMETRIA = "ALERTA_SIN_GEOMETRIA_OCR"
CLASE_SIN_GEOMETRIA = "SIN_GEOMETRIA"
METODO_SIN_GEOMETRIA = "vrp_sin_geometria_propia"


# Auditoria Codex ronda 2, F7-304. POR QUE: antes del 2026-06-13 el OCR no media la distancia y escribia 0 fijo
# (hito de scripts/calidad_referencia_mirova.py), y este script lo guardaba como 0,00 km: el tablero decia
# «MIROVA @ 0.00 km», que se lee como «en el crater», en 316 alertas OCR (78 de 1 MW o mas). Una distancia no
# medida o vacia queda `null` (desconocida, como en las SIN_GEOMETRIA). Un 0 del OCR desde esa fecha si es
# medicion (estrella en el crater, «geometria medida» en la nota) y queda en 0, igual que un 0 de la tabla.
OCR_DISTANCIA_MEDIDA_DESDE = "2026-06-13"


def _distancia(r, dt):
    try:
        dist = float((r.get("Distancia_km") or "").strip())
    except ValueError:
        return None
    if r.get("_fuente") == "ocr" and dist == 0 and dt.strftime("%Y-%m-%d") < OCR_DISTANCIA_MEDIDA_DESDE:
        return None
    return round(dist, 2)


# Auditoria Codex ronda 2, F7-301 y F7-V401. POR QUE: el JSON solo traia alertas, y el panel de metricas del
# tablero llamaba falso positivo a toda deteccion nuestra sin alerta cercana, aunque MIROVA no tuviera ninguna fila
# de esa pasada (sin dato) o la tuviera como FALSO_POSITIVO (calor fuera de su radio, que el banco separa como
# far_ref). Para distinguirlas, el tablero necesita saber que pasadas listo la tabla sin alerta. Mismas reglas que
# scripts/banco_paridad.py::etiquetar: RUTINA con VRP 0 es «miro y no vio nada»; FALSO_POSITIVO (y la clase
# "FALSO POSITIVO" de los tipos viejos) es «fuera del radio». Solo la tabla: el OCR guarda solo alertas.
def _pasadas_tabla(filas):
    out = {"rutina": {}, "fuera_radio": {}}
    for r in filas:
        tipo = (r.get("Tipo_Registro") or "").strip()
        clase = (r.get("Clasificacion Mirova") or "").strip()
        try:
            vrp = float(r.get("VRP_MW") or 0)
            dt = datetime.strptime((r.get("Fecha_Satelite_UTC") or "").strip()[:16], "%Y-%m-%d %H:%M")
        except ValueError:
            continue
        if tipo == "FALSO_POSITIVO" or clase == "FALSO POSITIVO":
            grupo = "fuera_radio"
        elif tipo == "RUTINA" and vrp == 0:
            grupo = "rutina"
        else:
            continue
        sensor = (r.get("Sensor") or "").strip()
        out[grupo].setdefault(sensor, set()).add(dt.strftime("%Y-%m-%d %H:%M"))
    return {g: {s: sorted(v) for s, v in sorted(d.items())} for g, d in out.items()}


def _es_sin_geometria(r):
    if r.get("_fuente") != "ocr":
        return False
    tipo = (r.get("Tipo_Registro") or "").strip()
    return tipo == TIPO_SIN_GEOMETRIA or (
        tipo == "ALERTA_TERMICA_OCR"
        and ((r.get("Clasificacion Mirova") or "").strip() == CLASE_SIN_GEOMETRIA
             or (r.get("Metodo_Validacion") or "").strip() == METODO_SIN_GEOMETRIA))


def _coords(json_stem):
    import yaml
    with open(RAIZ_REAL / "volcanoes.yaml", encoding="utf-8") as fh:
        return {v["name"]: (v["lat"], v["lon"]) for v in yaml.safe_load(fh)["volcanoes"] if "lat" in v}.get(json_stem)


def _es_noche(latlon, fecha):
    """Elevacion solar <= 0 en el volcan, con la misma funcion que usa el pipeline (store._solar_elevation)."""
    import sys
    if str(RAIZ_REAL) not in sys.path:
        sys.path.insert(0, str(RAIZ_REAL))
    from pipeline.store import _solar_elevation
    dt = datetime.strptime(fecha[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    return _solar_elevation(latlon[0], latlon[1], dt) <= 0


def _es_dia(latlon, dt):
    """Pasada diurna: Sol sobre el horizonte del volcan (elevacion > 0), la misma regla de _es_noche y del
    pipeline (store._solar_elevation + _reject_daytime). Sin coordenadas no se decide: se trata como noche,
    que es lo que hacia el script antes (sin coordenadas no filtraba nada)."""
    if latlon is None:
        return False
    return not _es_noche(latlon, dt.strftime("%Y-%m-%d %H:%M"))


def _filas_ocr(path, names):
    """Alertas del OCR (valores leidos de las imagenes de MIROVA). FALSO_POSITIVO_OCR queda fuera: es la
    etiqueta del scraper para lo que no pudo confirmar. Ojo (docs/S150_IMAGENES_SNPP.md): una fila del OCR
    puede traer la imagen de otra pasada; por eso salen marcadas `source: ocr` y el tablero las dibuja
    distinto.

    S151 (aprobado por Nicolas el 2026-10-15): hasta aca este filtro dejaba fuera las pasadas DIURNAS del OCR.
    Ahora entran todas, y rebuild() las separa: las diurnas del OCR van a `records_dia_ocr` con `dia: true`,
    nunca a `records`. Por que aparte: de dia el infrarrojo medio suma luz solar reflejada, y parte de esas
    alertas son reflejo en nubes y no calor (A76: Lascar 2026-06-15 17:24, 760 MW "Alto";
    experiments/_s151_alertas_diurnas/README.md: 40 de 94 pasadas protegidas diurnas con magnitud
    desproporcionada). El tablero las dibuja como referencia marcada "dia"; ningun consumidor de `records`
    las ve, asi que ningun numero publicado cambia."""
    with open(path, encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f)
                if (r.get("Volcan") or "").strip() in names
                and (r.get("Tipo_Registro") or "").strip() in ("ALERTA_TERMICA_OCR", TIPO_SIN_GEOMETRIA)]


def rebuild(json_stem: str, csv_volcano: str, source: Path = None, ocr: Path = None) -> None:
    SOURCE = Path(source) if source else DEFAULT_SOURCE
    if not SOURCE.exists():
        raise FileNotFoundError(f"Source CSV not found: {SOURCE}")
    print(f"Source: {SOURCE}")

    dest = REPO / "data" / "mirova" / f"{json_stem}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)

    with open(SOURCE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["_fuente"] = "consolidado"

    # S12 2026-04-14: allow multiple CSV names per volcano (comma-separated).
    # MIROVA renamed some volcanoes mid-year (e.g., 'Peteroa' -> 'PlanchonPeteroa'
    # on 2026-01-16). The scraper preserves both names exactly as found, so
    # the rebuild must merge them. Pass as e.g. "Peteroa,PlanchonPeteroa".
    names = [n.strip() for n in csv_volcano.split(",") if n.strip()]
    matched = [r for r in rows if (r.get("Volcan") or "").strip() in names]
    print(f"Total CSV rows: {len(rows)}")
    print(f"Matching {names}: {len(matched)}")
    latlon = _coords(json_stem)
    pasadas_tabla = _pasadas_tabla(matched)
    if ocr:
        filas_ocr = _filas_ocr(Path(ocr), names)
        for r in filas_ocr:
            r["_fuente"] = "ocr"
        print(f"OCR alerts for {names}: {len(filas_ocr)} (from {ocr})")
        matched = matched + filas_ocr

    # CRITICAL — see lessons L7.10 (post-mortem of session 8 contamination):
    # Filter by 'Clasificacion Mirova'. The CSV's universe of values is exactly
    # 4 categories (verified 2026-04-08 on registro_vrp_consolidado.csv):
    #     NULO            9324  — MIROVA-rejected, NOT a thermal detection
    #     Muy Bajo         263  — real detection (low activity)
    #     Bajo             118  — real detection
    #     FALSO POSITIVO    12  — MIROVA-confirmed false positive
    # Only 'Muy Bajo' and 'Bajo' are ground truth. The first version of this
    # script filtered only by VRP_MW>0, which imported all 9324 NULOs and
    # contaminated the entire Session 8 audit. This must never happen again.
    # The set is CLOSED at {'Muy Bajo', 'Bajo'} until a new category actually
    # appears in the CSV — do NOT speculatively add 'Moderado'/'Alto'/etc.,
    # silent additions hide regressions.
    # S150: ampliado a la escala completa de MIROVA (ver CLASES_ALERTA arriba); el texto de arriba se
    # conserva por historia.
    VALID_CLASSES = CLASES_ALERTA
    rejected_clases = Counter()
    kept = []
    for r in matched:
        try:
            vrp = float(r.get("VRP_MW") or 0)
        except ValueError:
            continue
        if vrp <= 0:
            continue
        clas = (r.get("Clasificacion Mirova") or "").strip()
        sin_geo = _es_sin_geometria(r)
        if clas not in VALID_CLASSES and not sin_geo:
            rejected_clases[clas] += 1
            continue
        dt_raw = (r.get("Fecha_Satelite_UTC") or "").strip()
        if not dt_raw:
            continue
        try:
            dt = datetime.strptime(dt_raw[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                dt = datetime.strptime(dt_raw[:16], "%Y-%m-%d %H:%M")
            except ValueError:
                continue
        dt_str = dt.strftime("%Y-%m-%d %H:%M")
        sensor = (r.get("Sensor") or "").strip()
        rec = {
            "datetime_utc": dt_str,
            "sensor": sensor,
            "VRP_MW": round(vrp, 3),
            "distancia_km": _distancia(r, dt),   # F7-304: None si no se midio, nunca 0 inventado
            "clasificacion": (r.get("Clasificacion Mirova") or "").strip(),
            "source": r.get("_fuente", "consolidado"),
        }
        if sin_geo:
            # Clave solo en estas filas: los JSON de hoy (sin ellas) quedan byte a byte iguales.
            rec["distancia_km"] = None
            rec["clasificacion"] = CLASE_SIN_GEOMETRIA
            rec["sin_geometria"] = True
        if _es_dia(latlon, dt):
            # S151: clave solo en las pasadas diurnas (las nocturnas quedan byte a byte iguales). La tabla de
            # MIROVA siempre entro a `records` a cualquier hora; desde aca esas filas diurnas llevan la marca
            # para que el tablero las distinga. Las diurnas del OCR son nuevas y van aparte (ver abajo).
            rec["dia"] = True
        kept.append(rec)

    print(f"  rejected by clasificacion: {dict(rejected_clases)}")
    print(f"  with VRP > 0 AND clasificacion in {sorted(VALID_CLASSES)}: {len(kept)}")

    # Defense in depth: hard-fail if any NULO snuck through. Impossible with
    # the filter above, but if a future edit weakens VALID_CLASSES this check
    # will catch it before it contaminates a ref file. See L7.10.
    leaked = [r for r in kept if (r.get("clasificacion") or "").strip() not in VALID_CLASSES
              and not r.get("sin_geometria")]
    assert not leaked, f"FATAL: {len(leaked)} records leaked past clasificacion filter"

    # Dedupe (datetime, sensor). S150: si la tabla y el OCR traen la misma pasada, manda la tabla (texto con
    # decimales exactos); entre filas de la misma fuente, la de mayor VRP, como antes.
    by_key = {}
    for rec in kept:
        key = (rec["datetime_utc"], rec["sensor"])
        prev = by_key.get(key)
        if prev is None:
            by_key[key] = rec
        elif prev["source"] != rec["source"]:
            if rec["source"] == "consolidado":
                by_key[key] = rec
        elif rec["VRP_MW"] > prev["VRP_MW"]:
            by_key[key] = rec
    todas = sorted(by_key.values(), key=lambda r: (r["datetime_utc"], r["sensor"]))
    # S151: las diurnas del OCR se separan DESPUES del dedupe, asi una diurna del OCR que repite una pasada de
    # la tabla sigue perdiendo contra la tabla, igual que antes. `records` queda con lo mismo de siempre (la
    # tabla a cualquier hora y el OCR nocturno), y ningun consumidor que lea `records` ve un numero distinto.
    deduped = [r for r in todas if not (r.get("dia") and r["source"] == "ocr")]
    dia_ocr = [r for r in todas if r.get("dia") and r["source"] == "ocr"]
    print(f"  after dedupe: {len(deduped)} (+ {len(dia_ocr)} diurnas del OCR en records_dia_ocr; "
          f"{sum(1 for r in deduped if r.get('dia'))} diurnas de la tabla marcadas dia en records)")

    sensors = Counter(r["sensor"] for r in deduped)
    print(f"  sensors: {dict(sensors)}")
    if deduped:
        print(f"  range: {deduped[0]['datetime_utc']} -> {deduped[-1]['datetime_utc']}")

    # Backup old OCR file if present
    if dest.exists():
        backup = dest.with_name(f"{json_stem}_OLD_pre_consolidado.json")
        shutil.copy(dest, backup)
        print(f"  backed up existing to: {backup.name}")

    output = {
        "volcano": json_stem,
        "source": "registro_vrp_consolidado.csv (text-scraped from mirovaweb.it)" + (" + registro_vrp_ocr.csv (OCR de las imagenes)" if ocr else ""),
        "note": ("S150: incluye alertas del OCR marcadas source='ocr' (valores leidos de la imagen de MIROVA; pueden "
                 "traer la imagen de otra pasada, docs/S150_IMAGENES_SNPP.md). Para calibrar magnitud usar solo "
                 "source='consolidado'.") if ocr else "OCR-derived records intentionally excluded (decimals truncated by OCR). Only text-scraped values used for quantitative calibration.",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "records": deduped,
    }
    if ocr:
        output["nota_dia"] = (
            "S151: 'dia': true marca una pasada con el Sol sobre el horizonte del volcan (pipeline.store."
            "_solar_elevation > 0). De dia el infrarrojo medio suma luz solar reflejada y parte de estas alertas "
            "son reflejo en nubes, no calor (A76; experiments/_s151_alertas_diurnas/README.md). La replica es "
            "solo nocturna. 'records' trae lo de siempre (la tabla a cualquier hora, ahora con la marca, y el OCR "
            "nocturno); 'records_dia_ocr' trae las alertas diurnas del OCR, solo para dibujar en el tablero como "
            "referencia. No usarlas en metricas de paridad.")
        output["records_dia_ocr"] = dia_ocr
    output["nota_pasadas_tabla"] = (
        "F7-301: pasadas que la tabla de MIROVA lista SIN alerta, por sensor del CSV y al minuto (UTC). 'rutina': "
        "RUTINA con VRP 0 (miro y no vio nada); 'fuera_radio': FALSO_POSITIVO (calor fuera de su radio). Una "
        "deteccion nuestra sin alerta cercana es FP del panel solo si su pasada esta en 'rutina'; si no hay fila "
        "es sin dato. Mismas reglas que scripts/banco_paridad.py::etiquetar.")
    output["pasadas_tabla"] = pasadas_tabla
    texto = json.dumps(output, indent=2)
    # Las listas de pasadas son miles de horas por volcan: una por linea triplicaria el archivo. Se escriben
    # compactas (una linea por sensor) sin cambiar el JSON que lee el tablero.
    for grupo, por_sensor in pasadas_tabla.items():
        for sensor, horas in por_sensor.items():
            lista = json.dumps(horas, indent=2)
            texto = texto.replace(lista.replace("\n", "\n      "), json.dumps(horas), 1)
    assert json.loads(texto) == output, "FATAL: la compactacion de pasadas_tabla cambio el contenido del JSON"
    dest.write_text(texto, encoding="utf-8")
    print(f"  wrote: {dest}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("json_stem", help="JSON stem (e.g. PuyehueCordonCaulle)")
    p.add_argument("csv_volcano", help="Volcano name as it appears in the CSV")
    p.add_argument("--source", default=None, help="Path to consolidado CSV (default: repo/latest_consolidado.csv)")
    p.add_argument("--ocr", default=None, help="S150: path to registro_vrp_ocr.csv to add OCR alerts (source='ocr')")
    args = p.parse_args()
    rebuild(args.json_stem, args.csv_volcano, source=args.source, ocr=args.ocr)


if __name__ == "__main__":
    main()
