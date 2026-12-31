# ════════════════════════════════════════════════════════════════════
# FICHA SDA · store.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Persistir los records VRP y producir la CLASIFICACION final por record (etiqueta de
#                 cercania al crater) que apoya la vigilancia volcanica.
# Lógica        : Ensambla el hotspot final (cascada de posicion), deriva distance_class='summit'/'far'
#                 segun inner_radius_km por volcan, y aplica el guard de coherencia (la etiqueta 'summit'
#                 debe ser consistente con la ubicacion del cluster reportado). Escribe un JSON por volcan,
#                 con auto-upgrade NRT->Standard salvo que cambie la alerta o su publicacion (R8FU-103, R11FY-102).
# Modelo/método : Reglas deterministicas geometricas/de coherencia. NO es caja negra (punto 5.5 Res.372).
# Datos entrada : Records de VRP de los process_*.py (radiancia derivada). SIN datos personales.
# Variables     : distance_class, inner_radius_km (dato oficial KML MIROVA por volcan),
#                 final_hotspot_lat/lon/dist_km, guard A46 (summit con cluster lejano -> far).
# Limitaciones  : La etiqueta de cercania depende del ancla; bug schema asimetrico hotspot vs cluster (A46)
#                 mitigado por guard unidireccional.
# Refs/datos    : Coppola 2016a (grilla UTM); volcanoes.yaml (radios KML oficiales MIROVA). Entrenamiento:
#                 No aplica. Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""
store.py — Persist VRP results as JSON time series, one file per volcano.

Format: data/{volcano_name}.json
{
  "volcano": "PuyehueCordonCaulle",
  "updated": "2024-03-15T12:00:00Z",
  "records": [
    {
      "datetime_utc": "2024-03-14 00:00",
      "sensor": "MODIS_TERRA",
      "vrp_mw": 12.5,
      "n_anomalous_pixels": 3,
      "t_bg_k": 285.2,
      "t_max_k": 310.1,
      "granule": "MOD021KM.A2024074.0000.061..."
    },
    ...
  ]
}
"""

import functools
import json
import math
import os
import subprocess
from pathlib import Path
from datetime import datetime, timezone

from pipeline.f5_core import es_viirs_iband, f5_core_vrp_mw
from pipeline.diurno import flag_viirs_diurno  # S151 D-10 rama diurna VIIRS (OFF)
from pipeline.profile import (
    DATA_SUBDIR,
    PROFILE_NAME,
    MIN_VRP_MW_VIIRS375,
    MIN_VRP_MW_VIIRS750,
    MIN_VRP_MW_MODIS,
    ENABLE_DAYTIME_MODIS,
)


# Per-profile data directory: data/mirova_equivalent/ or data/experimental/
DATA_DIR = Path(__file__).parent.parent / "data" / DATA_SUBDIR

# S19 M4 2026-04-24: sanity cap físico para vrp_mw. Calibrado contra el archivo
# OSF v2.5 (615k filas globales 2000-2025): P99.99 = 39.3 GW, max histórico
# = 70 GW. 50 GW = 1.3x P99.99 / 0.71x record. Cualquier vrp_mw arriba es
# inverosímil → bug (típicamente flag DN no enmascarado en granule MODIS).
SANITY_CAP_VRP_MW = 50000.0

# S124 — límite físico de temperatura de brillo. Por encima de esto el dato no
# es "una anomalía muy grande": es imposible. MODIS B21 satura cerca de 500 K
# (Coppola 2025 Cap.11); una BT de 566 K como la del granule de Lastarria del
# 2026-04-23 solo sale de un flag DN no enmascarado.
BT_PHYSICAL_MAX_K = 500.0

# S190 (H04 de la auditoría de Codex): el techo depende de la banda que midió la BT.
# POR QUÉ: el comentario anterior decía «VIIRS clampea antes», y es falso para M13, que mide hasta 634 K: con el
# techo de MODIS, una erupción vista por VIIRS 750 a 550 K y más de 50 GW se guardaba como 0 MW.
# FUENTE del 634: Campus et al. 2022, Sensors 22:1713, Tabla 1, TMAX sobre órbita de M13; es el mismo número que
# `pipeline/process_viirs_mod.py::BT_LUT_MAX_MBAND["M13"]` (tests/test_techo_bt_por_sensor_s190.py lo compara).
# VIIRS 375 queda en 500 K, SIN CAMBIO: la LUT de I04 llega a 361,77 K (UserGuide, process_viirs.py::BT_LUT_MAX),
# pero la vía calcula t_max invirtiendo Planck sobre la radiancia en la longitud de onda central, no con la LUT, y
# cuánto puede pasar de 361,77 K un píxel I04 saturado es SIN DATO; bajar el techo sin medirlo podría anular una
# erupción real. Sensor desconocido: 500 K, como antes.
# ⚠️ S190 (techo M13, experiments/_s190_techo_m13/HALLAZGO.md; A45 aprobado por Nicolás el 2026-11-17): el 634 K de
# arriba es el Tmax de ESPECIFICACIÓN de M13 (ATBD radiométrico JPSS Rev C, Tabla 2), no lo más alto que el L1B
# entrega. POR QUÉ 683: el L1B codifica M13 hasta DN 65527 (escala 0,008088269, offset 0,00108056 → 530,0
# W m-2 sr-1 um-1; VIIRS L1B UserGuide Aug 2021, p. 23), que la vía invierte por Planck a 666,3 K; la LUT oficial de
# M13 llega a 665,9161 K (misma página). Con 634 K, un píxel válido entre 634 y 666 K se anulaba. FUENTE del 683: el
# mismo ATBD, Tabla 17, p. 80, «Highest Detectable EBBT» de M13 (1,5 veces la señal de Tmax, p. 81): sobre eso no hay
# píxel del L1B posible. Prueba: tests/test_techo_bt_por_sensor_s190.py. La guardia K
# (process_viirs_mod.py::BT_LUT_MAX_MBAND) sigue en 634 K. El texto de arriba se conserva (A113).
BT_PHYSICAL_MAX_K_VIIRS750 = 683.0


def techo_bt_k(sensor) -> float:
    """Techo físico de la temperatura de brillo para la etiqueta de sensor del record (S190, H04)."""
    s = str(sensor or "")
    if s.startswith("VIIRS") and s.endswith("_750"):
        return BT_PHYSICAL_MAX_K_VIIRS750
    return BT_PHYSICAL_MAX_K


@functools.lru_cache(maxsize=1)
def _sha_git_local():
    """Sha del checkout cuando no corre en GitHub Actions; None si no hay git."""
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                             cwd=Path(__file__).parent, timeout=10)
        sha = out.stdout.strip()
        return sha if out.returncode == 0 and len(sha) == 40 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _marca_regimen() -> dict:
    """Perfil y version del codigo que producen ESTE record (S151, loop 0.6)."""
    sha_actions = os.environ.get("GITHUB_SHA")
    if sha_actions:
        return {"perfil": PROFILE_NAME, "codigo_sha": sha_actions, "origen": "actions"}
    return {"perfil": PROFILE_NAME, "codigo_sha": _sha_git_local(), "origen": "local"}


def _apply_vrp_floor(record: dict) -> None:
    """Piso VRP por sensor: bajo el mínimo del perfil, el VRP se lleva a cero.

    APAGADO en el perfil operacional desde S130 (los tres pisos valen 0). La
    decisión es de Nicolás y se apoya en el canon, no en conveniencia: Coppola
    2019 no declara ningún piso, y Coppola 2014 evaluó cortar en 2 MW, midió que
    el acierto caía de ~79 % a <59 %, y lo rechazó — prefirió conservar falsas
    alertas antes que perder focos reales, de los que atribuye el 75 % del
    régimen sub-MW a fuentes genuinas. Un campo fumarólico entra a este pipeline
    en el orden de 0,07 MW, o sea por debajo del piso de VIIRS750 que regía.

    Por qué importaba más de lo que parecía: el piso escribe sobre `vrp_mw`, que
    el dashboard no muestra directamente — pero `isValidDetection()`
    (frontend/index.html:1372) arranca con `vrp_mw > 0`, así que un record pisado
    SIN `triggered_test1` desaparecía de todos los paneles. Medido en S130: 582
    de 57.730 records quedaban invisibles por eso.

    El mecanismo se conserva porque sigue siendo configuración legítima. ⚠️ S147: la
    frase original decía "el perfil `experimental` usa pisos más bajos", y quedó falsa
    en el mismo commit de S130 que bajó los del operacional a 0,0: desde entonces y
    hasta S147 el laboratorio tenía pisos MÁS ALTOS (0,005 / 0,05 / 0,02), o sea que
    era más ciego que el instrumento que estudiaba. `experimental_ndc_focus` tenía el
    mismo defecto (0,005 en VIIRS375) y por la misma causa. Hoy los cuatro perfiles
    vivos, el operacional y los tres laboratorios, tienen los tres pisos en 0,0, o sea
    que **ningún perfil usa hoy este mecanismo**; queda disponible para un A/B futuro.
    Guard: `tests/test_guard_laboratorio_no_mas_ciego_s147.py`.
    Muta `record` in-place.
    """
    sensor = record.get("sensor", "")
    if "375" in sensor or sensor in ("VIIRS_SNPP", "VIIRS_NOAA20", "VIIRS_NOAA21"):
        floor = MIN_VRP_MW_VIIRS375
    elif "750" in sensor:
        floor = MIN_VRP_MW_VIIRS750
    elif "MODIS" in sensor:
        floor = MIN_VRP_MW_MODIS
    else:
        floor = 0.0
    if floor > 0 and 0 < (record.get("vrp_mw") or 0) < floor:
        record["diag_vrp_raw_mw"] = record["vrp_mw"]
        record["diag_vrp_floor_mw"] = floor
        record["vrp_mw"] = 0.0


def _apply_sanity_cap(record: dict) -> None:
    """Descarta magnitudes inverosímiles SIN anular erupciones reales.

    El cap nació contra un caso concreto de basura (BT 566 K → 1.5 M MW) y la
    forma de descartarlo era escribir 0.0. El problema es que el umbral (50 GW)
    está DENTRO del rango físicamente posible — el récord documentado por MIROVA
    es ~70 GW — así que el mismo mecanismo que filtra basura publicaba un CERO
    para la erupción más grande imaginable, indistinguible de una noche
    tranquila. En monitoreo volcánico ese es el error más caro que existe.

    La discriminación correcta es por CAUSA, no por magnitud:
      - BT sobre el límite físico del sensor → dato imposible, es saturación.
        Se anula (comportamiento previo), con el crudo preservado en diag.
      - BT plausible con VRP enorme → puede ser real. Se conserva y se marca
        `vrp_exceeds_sanity_cap` para que alguien lo mire.
      - Sin BT no se puede juzgar la causa → se mantiene lo conservador (anular).

    Muta `record` in-place.
    """
    vrp = record.get("vrp_mw") or 0
    pc = record.get("primary_cluster") or {}
    pc_vrp = pc.get("vrp_mw", 0) or 0
    if vrp <= SANITY_CAP_VRP_MW and pc_vrp <= SANITY_CAP_VRP_MW:
        return

    t_max = record.get("t_max_k")
    bt_imposible = t_max is None or t_max > techo_bt_k(record.get("sensor"))  # S190 (H04): techo por sensor

    if not bt_imposible:
        # Magnitud enorme pero físicamente admisible: NO anular.
        record["vrp_exceeds_sanity_cap"] = True
        record["diag_sanity_cap_threshold_mw"] = SANITY_CAP_VRP_MW
        return

    if vrp > SANITY_CAP_VRP_MW:
        record["diag_rejected_sanity_cap_mw"] = vrp
        record["diag_sanity_cap_threshold_mw"] = SANITY_CAP_VRP_MW
        record["vrp_mw"] = 0.0

    # S41: el cap original solo miraba record.vrp_mw, y dejaba pasar el caso
    # Lastarria donde pc.vrp_mw = 1.6 M MW llegaba al dashboard (que lee pc).
    if pc_vrp > SANITY_CAP_VRP_MW:
        record["diag_pc_rejected_sanity_cap_mw"] = pc_vrp
        record["primary_cluster"]["vrp_mw"] = 0.0
        if (record.get("vrp_mw") or 0) == 0 and not record.get("discarded_reason"):
            record["discarded_reason"] = "sanity_cap_pc_garbage"


def _solar_elevation(lat: float, lon: float, dt_utc: datetime) -> float:
    """Quick solar elevation check. Returns degrees (negative = night)."""
    doy = dt_utc.timetuple().tm_yday
    hour_utc = dt_utc.hour + dt_utc.minute / 60.0
    gamma = 2 * math.pi * (doy - 1) / 365.0
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma))
    solar_hour = hour_utc + lon / 15.0
    hour_angle = math.radians(15.0 * (solar_hour - 12.0))
    lat_r = math.radians(lat)
    sin_elev = (math.sin(lat_r) * math.sin(decl)
                + math.cos(lat_r) * math.cos(decl) * math.cos(hour_angle))
    return math.degrees(math.asin(max(-1.0, min(1.0, sin_elev))))


def _reject_daytime(sensor: str, solar_elev_deg: float, enable_daytime_modis: bool,
                    enable_daytime_viirs: bool = False) -> bool:
    """S90/S151: ¿rechazar este record diurno?

    De noche (solar_elev <= 0) NUNCA se rechaza. De día se rechaza salvo que el sensor
    tenga su rama diurna encendida: MODIS con `enable_daytime_modis` (S90) y VIIRS 375 o
    750 con `enable_daytime_viirs` (S151, D-10). Con los dos flags apagados se rechaza
    todo el diurno (comportamiento histórico, bit a bit).

    ⚠️ S151 (D27, segunda marca; PR #812): este docstring decía que MIROVA procesa VIIRS
    «solo de noche (sin fuente MIROVA-core diurna; el n=8 diurno es Di Bella)». Es FALSO:
    MIROVA procesa VIIRS de día (Campus et al. 2022, Sensors 22:1713, p. 16 §5, segundo
    párrafo, y p. 17 Tabla 4, páginas renderizadas), con la Tabla 1 diurna de Coppola 2016a
    (p. 7). Rechazar el VIIRS diurno es una decisión de la réplica, no de MIROVA, y desde
    D-10 se abre con un flag para medirla en un A/B."""
    if solar_elev_deg <= 0:
        return False
    if enable_daytime_modis and str(sensor).startswith("MODIS"):
        return False
    if enable_daytime_viirs and str(sensor).startswith("VIIRS"):
        return False
    return True


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia haversine en km. Usado por geo_class (S88 Frente B)."""
    R = 6371.0
    lat1r, lat2r = math.radians(lat1), math.radians(lat2)
    dlat = lat2r - lat1r
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(lat1r) * math.cos(lat2r) * math.sin(dlon / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(a))


def _load(volcano_name: str) -> dict:
    path = DATA_DIR / f"{volcano_name}.json"
    if path.exists():
        with open(path, "r") as f:
            return json.load(f)
    return {"volcano": volcano_name, "updated": "", "records": []}


def _save(volcano_name: str, store: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    store["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = DATA_DIR / f"{volcano_name}.json"
    # S120 (cacería): escritura atómica tmp+os.replace — _save corre una vez por
    # record y un kill a mitad de escritura truncaba el JSON del volcán (el
    # escenario de corrupción A47 que _load no sabe recuperar).
    tmp = path.with_suffix(".json.tmp")
    with open(tmp, "w") as f:
        json.dump(store, f, indent=2)
    os.replace(tmp, path)


def _filter_pixels_by_distance(record: dict, max_dist_km: float) -> tuple[bool, int, int]:
    """H8 (S35): filtra anomaly_pixels pixel-por-pixel por distance.

    Reemplaza el filtro all-or-nothing antiguo (línea 119 pre-S35) que
    descartaba TODA la lista cuando el pixel más caliente individual estaba
    fuera de max_dist_km.

    Bug que resuelve: caso Puyehue lacolito 2026-05-09 05:42 — VRP-chile
    detectó 35 pixels en zona summit (7-8 km, dentro inner_radius=20) +
    1 pixel a 29 km (fuego). El pixel lejano era el más caliente → todo
    se descartaba → vrp_mw=0 aunque vrp_mir_mw=5.07.

    Returns: (changed, n_kept, n_discarded).
    Modifica record in-place:
      - record.anomaly_pixels = pixels in_range
      - record.discarded_anomaly_pixels = pixels out_of_range
      - record.vrp_mir_mw recalculado = sum(in_range vrp_mw)
      - record.hotspot_* recalculado = max in_range
      - record.discarded_reason = 'partial_eruption_hotspot_too_far' si
        hubo descarte parcial; 'eruption_hotspot_too_far' si todo descartado.
    """
    pixels = record.get("anomaly_pixels") or []
    if not pixels or max_dist_km is None:
        return False, len(pixels), 0

    in_range = [p for p in pixels if (p.get("dist_km") or 0) <= max_dist_km]
    out_range = [p for p in pixels if (p.get("dist_km") or 0) > max_dist_km]

    if not out_range:
        return False, len(in_range), 0

    record["discarded_anomaly_pixels"] = out_range
    record["anomaly_pixels"] = in_range
    record["discarded_n_pixels"] = len(out_range)

    if in_range:
        # Recalcular hotspot desde pixels preservados
        hottest = max(in_range, key=lambda p: p.get("vrp_mw", 0) or 0)
        record["hotspot_lat"] = hottest.get("lat")
        record["hotspot_lon"] = hottest.get("lon")
        record["hotspot_dist_km"] = hottest.get("dist_km")
        # vrp_mir_mw recalculado = suma in_range
        new_vrp = sum((p.get("vrp_mw") or 0) for p in in_range)
        record["vrp_mir_mw"] = round(new_vrp, 4)
        record["discarded_reason"] = "partial_eruption_hotspot_too_far"
    else:
        record["hotspot_lat"] = None
        record["hotspot_lon"] = None
        record["hotspot_dist_km"] = None
        record["vrp_mir_mw"] = 0
        record["discarded_reason"] = "eruption_hotspot_too_far"

    return True, len(in_range), len(out_range)


def append_record(volcano_name: str, record: dict,
                   volcano_lat: float = None, volcano_lon: float = None,
                   overwrite: bool = False,
                   max_hotspot_dist_km: float = None,
                   enable_pixel_level_distance_filter: bool = False,
                   max_cluster_pixels: int = None,
                   inner_radius_km: float = None,
                   volcanic_features: list = None):
    """
    Append a VRP record to the volcano's JSON file.
    Deduplicates by (datetime_utc, sensor) — safe to re-run.
    If volcano_lat/lon provided, rejects daytime records as a safety net.
    If overwrite=True, replace any existing record with the same key
    (used for reprocessing with corrected algorithms, e.g. scan-angle fix).

    S35 H8: enable_pixel_level_distance_filter (default True) usa el nuevo
    filtro pixel-por-pixel. False = comportamiento legacy (all-or-nothing).
    """
    if record is None:
        return

    # Normalize VRP field: ensure every record has a unified 'vrp_mw' field.
    # VIIRS 375m returns vrp_mir_mw/vrp_vent_mw; MODIS/VIIRS750 return vrp_mw/vrp_vent_mw.
    #
    # IMPORTANTE para consumers (S45 nota anti-confusión):
    # - `record["vrp_mw"]` es la SUMA scene-wide de todos los hot pixels in_range
    #   post-piso-sensor. NO es lo que el dashboard muestra. NO usar en audits.
    # - `record["primary_cluster"]["vrp_mw"]` es el cluster principal post
    #   vent_anchored + sanity cap 50,000 MW. ES lo que dashboard usa via
    #   `mirovaEqVrp(r)` (frontend/index.html) — además filtra cdist > inner_radius.
    # - Audits Python: replicar la lógica mirovaEqVrp:
    #     pc = r["primary_cluster"]; cdist = pc["centroid_dist_km"]; v = pc["vrp_mw"]
    #     vrp_eq = 0 if (cdist > inner_radius_km or v > 50_000) else v
    # - Refactor a `vrp_mw_scene_total` + `vrp_mw_primary` queda en backlog S46+
    #   (afecta schema, dashboard, audits, OSF mapping).
    MAX_HOTSPOT_DIST_KM = max_hotspot_dist_km if max_hotspot_dist_km is not None else 5.0

    # S162 V750-A: un record de la vía «código MIROVA» (pipeline/mirova_v750_codigo.py, flag
    # enable_v750_codigo_mirova, APAGADO) no pasa por las tres compuertas de la era K de abajo
    # (filtro de píxeles por distancia, geocerca de hotspot_dist_km y tope de píxeles por cúmulo):
    # el código de MIROVA no las tiene, y si la vía pasara por ellas en el NRT, la sombra mediría
    # otro paquete que el censo, que lee la vía antes del almacén (A118). Con el flag apagado
    # ningún record trae la marca y este archivo se comporta como antes, bit a bit.
    _via_mirova = record.get("via_codigo_mirova") is True

    # S35 H8: filtro pixel-por-pixel ANTES de los normalizaciones de VRP.
    # Esto garantiza que vrp_mir_mw refleje SOLO los pixels in_range, y que
    # los downstream consumers (audit, dashboard) vean datos consistentes.
    if enable_pixel_level_distance_filter and not _via_mirova:
        _filter_pixels_by_distance(record, MAX_HOTSPOT_DIST_KM)

    if "vrp_mir_mw" in record and "vrp_mw" not in record:
        record["vrp_mw"] = record["vrp_mir_mw"]
    vrp_eruption = record.get("vrp_mw", 0) or 0
    hotspot_dist = record.get("hotspot_dist_km")
    vrp_vent = record.get("vrp_vent_mw", 0) or 0

    # F47 H4 rescate (S77, A45 autorizado, tag pre-s77-f47-store-cluster-rescue):
    # Si el primary_cluster vent-anchored está DENTRO de MAX_HOTSPOT_DIST_KM
    # con VRP > 0 (= anomalía real del cráter) pero hotspot_dist apunta a un
    # pixel single far (FP aislado tipo salar térmico, incendio, etc.), el
    # gate legacy de líneas siguientes destruía el rollup. La regla del rescate:
    # cuando cluster_rescues=True, NO disparar el zero-out — usar pc.vrp_mw
    # como vrp_eruption y reescribir hotspot/final_hotspot al centroide cluster.
    #
    # Caso bandera empírico: NdC 2026-02-01 03:35 MODIS_TERRA, pc.vrp_mw=332.756
    # @ 0.536 km del vent (21 px), pero hotspot_dist=26.58 km (salar). Pre-fix
    # vrp_mw=0; post-fix vrp_mw=332.756.
    #
    # Impacto sistémico: ~200-400 records VRP recuperados en los 11 Tier A
    # (PCC 110, Copahue 79, Villarrica 59, Chaitén 49, NdC 33, Llaima 27,
    # Lascar 20...). Verificado experiments/141_f47_h4_rootcause/.
    pc = record.get("primary_cluster") or {}
    pc_cdist = pc.get("centroid_dist_km")
    pc_vrp = pc.get("vrp_mw") or 0
    cluster_rescues = (
        pc_cdist is not None
        and pc_cdist <= MAX_HOTSPOT_DIST_KM
        and pc_vrp > 0
    )

    # Safety net (legacy + H8): si después del pixel-level filter, hotspot_dist
    # sigue indicando un hotspot lejano (caso típico legacy: anomaly_pixels
    # vacío pero record["hotspot_dist_km"] fue seteado por upstream), aplicar
    # el zero-out histórico. Garantiza que vrp_mw=0 cuando solo hay señal far.
    # F47 H4 modificación: si cluster_rescues, en vez de zero-out el rollup
    # gana el cluster vent-anchored y se reescriben los campos hotspot/final.
    if hotspot_dist is not None and hotspot_dist > MAX_HOTSPOT_DIST_KM and not _via_mirova:
        if cluster_rescues:
            # F47 rescate — cluster vent-anchored gana al FP single far.
            vrp_eruption = pc_vrp
            record["hotspot_lat"] = pc.get("centroid_lat")
            record["hotspot_lon"] = pc.get("centroid_lon")
            record["hotspot_dist_km"] = pc_cdist
            # S106 ancla honesta: si el upstream ya fijó un ancla deliberada
            # (ctx_cluster / test1_roi / test1_nti_peak), el rescate conserva
            # el rollup de magnitud pero NO pisa la posición/clase honesta
            # (design 2026-06-11 §6: sin este guard, el rescue re-sesgaría
            # los records test1→vent hacia el cluster test1-derivado).
            _honest_anchor_sources = {"ctx_cluster", "test1_roi", "test1_nti_peak"}
            if record.get("final_hotspot_source") not in _honest_anchor_sources:
                record["final_hotspot_lat"] = pc.get("centroid_lat")
                record["final_hotspot_lon"] = pc.get("centroid_lon")
                record["final_hotspot_dist_km"] = pc_cdist
                record["final_hotspot_source"] = "cluster_rescue"
                # F47 follow-up S77 (audit dashboard CRITICAL): forzar
                # distance_class='summit'. Por construccion del rescate
                # (pc.centroid_dist_km <= MAX_HOTSPOT_DIST_KM Y pc.vrp_mw > 0),
                # el cluster esta cerca del vent — es summit por definicion.
                # Sin este set, el procesador upstream dejo 'far' basado en el
                # pixel single hottest del scene (que apuntaba al FP), y el
                # frontend filtraba el record via mirovaEqVrp:743 -> invisible.
                # Asegura que los ~400 records rescatados sean visibles en UI.
                record["distance_class"] = "summit"
            # Forzar la etiqueta diagnóstica de rescate (puede pisar una previa
            # de H8 — eso es correcto: rescate gana al descarte por hotspot far).
            record["discarded_reason"] = "single_pixel_far_overridden_by_cluster"
        else:
            # Comportamiento legacy: zero-out completo.
            record["discarded_hotspot_lat"] = record.get("hotspot_lat")
            record["discarded_hotspot_lon"] = record.get("hotspot_lon")
            record["discarded_hotspot_dist_km"] = hotspot_dist
            # Solo seteamos discarded_reason si no fue ya seteado por H8
            record.setdefault("discarded_reason", "eruption_hotspot_too_far")
            if record.get("anomaly_pixels"):
                record["discarded_anomaly_pixels"] = record["anomaly_pixels"]
            record["hotspot_lat"] = None
            record["hotspot_lon"] = None
            record["hotspot_dist_km"] = None
            record["anomaly_pixels"] = []
            vrp_eruption = 0

    # F52-A/S77 (A45) — Per-volcano cap sobre n_pixels del cluster.
    # Villarrica tiene clusters glaciares (Pichillancahue NW) de 16-86 pixels
    # con ΔT 5-11K (snow/ice marginal, no lava real). MIROVA los filtra,
    # nosotros los sumábamos → ratio mediano 10.91× vs MIROVA. Otros Tier A
    # con clusters grandes (Lastarria/Llaima/Copahue mediana 35-46 px) están
    # BIEN calibrados porque sus pixels tienen ΔT alto (lava real) — por eso
    # el cap es per-volcano (yaml override `max_cluster_pixels: 12` solo
    # Villarrica). Sin override (None ó 0) → comportamiento legacy.
    # Ver docs/F52_VILLARRICA_OVER_ESTIMATION_S77.md.
    if max_cluster_pixels is not None and max_cluster_pixels > 0 and not _via_mirova:
        pc_for_cap = record.get("primary_cluster") or {}
        pc_n_pixels = pc_for_cap.get("n_pixels") or 0
        if pc_n_pixels > max_cluster_pixels:
            vrp_eruption = 0
            record["discarded_reason"] = "cluster_too_large_for_volcano"
            record["discarded_max_cluster_pixels"] = max_cluster_pixels
            record["discarded_actual_cluster_pixels"] = pc_n_pixels

    record["vrp_mw"] = round(max(vrp_eruption, vrp_vent), 3)

    # S20 Regla D — vent-priority (2026-04-25, espíritu S9 traducido a S14+).
    # Si vrp_vent_mw > 0, el vent-path detectó señal sub-pixel del cráter
    # (por construcción dentro del vent_radius_km). Forzamos distance_class=
    # 'summit' y final_hotspot apunta al vent, independientemente de qué
    # pixel far más caliente exista en el record.
    #
    # Causa del fix: forense H17 S20 mostró que 8/15 FN Tupungatito eran
    # "T3" — vent-path SÍ detectaba el cráter (vrp_vent>0) pero distance_class
    # quedaba 'far' porque un eruption-path far más caliente "robaba" el
    # clasificador. El vent en MIROVA implica anomalía real del cráter.
    #
    # Validación contrafactual (3 volcanes, 30 días): aplicar regla D sobre
    # JSONs ya generados subió recall 0.25 → 0.69 (+0.44). Chaitén alcanzó
    # 1.00 (iguala S9 0.93+).
    # S23 audit fix: usar .get() para evitar KeyError silencioso si la key
    # vent_hotspot_dist_km está AUSENTE del dict (no None — ausente).
    # Mantiene comportamiento legacy S20 deliberado:
    # vrp_vent>0 → distance_class='summit' aunque coords vent estén missing
    # ('podemos etiquetarlo correctamente como summit aunque no tengamos
    # coords' — test_legacy_vent_without_coords_classified_summit).
    # Solo se reescriben final_hotspot_* si los 3 campos están presentes y no-None.
    if vrp_vent > 0:
        record["distance_class"] = "summit"
        vh_lat = record.get("vent_hotspot_lat")
        vh_lon = record.get("vent_hotspot_lon")
        vh_dist = record.get("vent_hotspot_dist_km")
        if vh_lat is not None and vh_lon is not None and vh_dist is not None:
            record["final_hotspot_lat"] = vh_lat
            record["final_hotspot_lon"] = vh_lon
            record["final_hotspot_dist_km"] = vh_dist
            record["final_hotspot_source"] = "vent"

    # S113 #3 — Guard de coherencia A46 (decisión Nicolás, tag pre-s113-a46-coherence-guard).
    #
    # POR QUÉ (fenómeno + mecanismo): en una pasada el sensor puede ver a la vez una
    # señal débil del cráter y un incendio/Salar lejano. La etiqueta visual
    # `distance_class` (summit=rojo / far=gris) se deriva de `final_hotspot_dist_km`,
    # pero el dashboard reporta la MAGNITUD desde `primary_cluster.vrp_mw` y su gate
    # efectivo (`mirovaEqVrp`, frontend) YA exige summit AND pc.centroid<=inner. Dos
    # forzados de arriba pueden setear "summit" sin respetar inner_radius_km:
    #   (a) cluster_rescue (F47): rescata si pc_cdist <= MAX_HOTSPOT_DIST_KM, pero MAX =
    #       geofence radius_km (~25 km) >> inner_radius_km (3-7 km) → la suposición
    #       "cerca por construcción" es falsa cuando MAX >> inner.
    #   (b) Regla D vent (S20): vrp_vent>0 fuerza summit, pero el primary_cluster que
    #       lleva pc.vrp puede ser un cluster regional lejano.
    # Resultado: un punto rojo "summit" cuya magnitud (pc.vrp) viene de 15-34 km
    # (Villarrica regional fires, NTI piso, MIROVA silente). Alineamos el campo con el
    # gate del frontend: si la magnitud reportada (pc.vrp>0) viene de fuera del inner,
    # la detección NO es summit.
    #
    # UNIDIRECCIONAL a propósito: NO re-derivamos far→summit (eso flipearía ~2527 records
    # — clusters crateriana reales tapados por un píxel lejano; 73 noches de NdC = artefacto
    # topográfico A69 sub-píxel que NO hay que destapar; el resto son redundantes. Trap
    # A48/A18, ver reference_s113_a46_bidirectional). Solo corregimos la cara summit→far.
    # NO toca detección, cluster selection (A18), magnitud ni paths — alineación interna
    # del campo de clasificación visual (MISSION Q3).
    if record.get("distance_class") == "summit" and inner_radius_km is not None:
        _pc = record.get("primary_cluster") or {}
        _pc_cdist = _pc.get("centroid_dist_km")
        _pc_vrp = _pc.get("vrp_mw") or 0
        if _pc_vrp > 0 and _pc_cdist is not None and _pc_cdist > inner_radius_km:
            record["distance_class"] = "far"
            record["diag_a46_relabel"] = "summit_to_far_pc_beyond_inner"

    # S132 R17 - sello de tiempo de PROCESO.
    # POR QUE: el record guarda cuando el SATELITE tomo la escena (`datetime_utc`) pero no
    # cuando nosotros la procesamos, asi que la latencia del NRT -el tiempo entre que el
    # dato existe y el operador puede verlo- solo se podia estimar por la fecha de
    # modificacion del archivo, que se pierde en cada clone y en cada deploy. Para un
    # sistema de apoyo a la decision de alerta la latencia es parte del producto: una
    # deteccion que llega doce horas tarde no sirve igual que una que llega en dos.
    # Se reescribe en cada pasada por append_record (incluido un reproceso), porque el
    # sello describe ESTA version del record; conservar el primero daria una latencia
    # falsa de meses despues de cualquier reproceso.
    # Campo descriptivo: no entra en deteccion, magnitud ni en ninguna compuerta.
    record["processed_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # S151 (loop 0.6, A45 con tag pre-s151-marca-regimen): marca de REGIMEN.
    # POR QUE: 0 de 65.206 records decian con que perfil y con que codigo se produjeron
    # (VERIFICADOR_DATOS S150 D7). Un JSON mezcla meses, reprocesos parciales y cambios de flags;
    # sin la marca, comparar antes y despues de un cambio (A104) obliga a adivinar el regimen por
    # fechas de merge, y eso falla en silencio con los reprocesos. Se reescribe en cada version del
    # record, como processed_utc. Campo descriptivo: no entra en deteccion, magnitud ni compuertas.
    record["regimen"] = _marca_regimen()

    # S19 M4 2026-04-24: sanity cap físico antes del piso por sensor.
    # 50,000 MW = 1.3x el P99.99 del archivo OSF v2.5 (615k filas globales
    # 2000-2025) y 0.71x el récord histórico documentado por MIROVA (~70 GW
    # Etna paroxismo). Cualquier vrp por arriba es estadística y físicamente
    # inverosímil — bandera de bug (típicamente flag DN no enmascarado, ej.
    # caso Lastarria 2026-04-23 01:50 con BT=566 K que generó 1.5M MW).
    # Records sobre el cap se clampean a 0 con el valor crudo preservado
    # en diag_rejected_sanity_cap_mw para auditoría posterior.
    _apply_sanity_cap(record)

    _apply_vrp_floor(record)

    # Normalize t_max_k for VIIRS 375m (uses t_max_i04_k internally)
    if "t_max_i04_k" in record and "t_max_k" not in record:
        record["t_max_k"] = record["t_max_i04_k"]

    # S88 Frente B — geo_class: etiqueta GEOMÉTRICA descriptiva del
    # primary_cluster respecto al cono volcánico. NO cambia detección, VRP ni
    # filtra nada — solo describe (diseño:
    # docs/superpowers/specs/2026-05-29-s88-pc-classification-design.md):
    #   "summit"    cluster dentro del inner_radius_km (es el cráter).
    #   "extension" fuera del inner pero <= ext_km de una feature volcánica
    #               catalogada (lacolito PCC, Lazufre, El Agrio... features
    #               reales no publicadas por MIROVA — categoría b del marco S86).
    #   "far"       ni cráter ni feature catalogada cerca.
    # Solo se computa si inner_radius_km provisto (legacy intacto sin él). NO
    # usa el gate t_bg<260K (refutado S86 — perdería Lascar 02-17 eruptivo). El
    # cruce con MIROVA (mirova_confirmed) vive en el frontend, NO acá (no
    # acoplar el NRT a un CSV externo de scraping).
    if inner_radius_km is not None:
        pc_geo = record.get("primary_cluster") or {}
        pcd = pc_geo.get("centroid_dist_km")
        if pcd is not None:
            if pcd <= inner_radius_km:
                pc_geo["geo_class"] = "summit"
            else:
                geo = "far"
                plat = pc_geo.get("centroid_lat")
                plon = pc_geo.get("centroid_lon")
                if volcanic_features and plat is not None and plon is not None:
                    for feat in volcanic_features:
                        d = _haversine_km(plat, plon, feat["lat"], feat["lon"])
                        if d <= feat.get("ext_km", 2.0):
                            geo = "extension"
                            break
                pc_geo["geo_class"] = geo

    # S132 - magnitud "nucleo" F5' (decision #3 de AUDIT_S131 §4).
    # POR QUE: para VIIRS375 el dashboard NO publica `primary_cluster.vrp_mw` - publica
    # esta magnitud, que recorta el cumulo a la vecindad del pixel de maxima energia y
    # descarta el halo glaciar disperso, igual que hace MIROVA al informar el cumulo del
    # crater en vez de toda la escena. Medido S131 sobre 1.609 pares por pasada: F5' da
    # 0,68 contra MIROVA donde pc.vrp_mw da 0,58, y coinciden entre si en el 5,7 %.
    # Hasta S131 el calculo vivia SOLO en JavaScript y no quedaba escrito en ningun JSON:
    # la cifra publicada no era la cifra auditable. Aca se persiste para que lo sea.
    # NO cambia deteccion ni `vrp_mw`: es un campo descriptivo mas, como geo_class.
    # Solo I-band 375 m - en MODIS y VIIRS750 el pixel grueso hace saltar el ancla a
    # fuentes ajenas (caso PCC MODIS 2026-05-30: máximo a 12,82 km, 8 -> 22 MW).
    # S165 V375-E: no para un record de la vía «código MIROVA» (`via_codigo_mirova is True`). La vía informa la suma de
    # TODOS los alertados, que es lo que publica MIROVA (D32), y el núcleo F5 es un recorte de K. Sus píxeles no traen
    # vrp_mw por píxel, así que el núcleo daría 0,0: el tablero no lo usaría (cae a pc.vrp_mw con núcleo <= 0,
    # frontend/index.html:1313), pero quedaría escrito en el JSON y scripts/paper_numbers.py:102 lo lee como magnitud
    # (verificador V165-01; el comentario anterior decía que el tablero publicaría 0 MW, y era falso).
    if inner_radius_km is not None and es_viirs_iband(record.get("sensor")) and not _via_mirova:
        _core = f5_core_vrp_mw(record, inner_radius_km)
        if _core is not None:
            record["f5_core_vrp_mw"] = round(float(_core), 4)

    # S240 (R17-03): aquí hubo una suma opcional de la potencia píxel por píxel (S37, siempre apagada en producción). POR
    # QUÉ se retiró: la vía «código MIROVA» no guarda potencia por píxel, así que encendida habría escrito 0 MW en una
    # pasada con calor. La potencia es una sola, la que suma el detector. Aprobado por Nicolás el 2026-12-26.
    # Prueba: tests/test_store_sin_suma_por_pixel_s240.py

    # Safety net: reject daytime records (solar contamination → false VRP).
    # S90: con ENABLE_DAYTIME_MODIS, MODIS diurno SÍ se acepta (Coppola 2016a
    # params día). S151 D-10: con ENABLE_DAYTIME_VIIRS (leído vivo por
    # pipeline/diurno.py, el mismo que abre fetch, run_pipeline y los procesadores)
    # se acepta VIIRS diurno. Flags OFF = rechazo histórico.
    if volcano_lat is not None and volcano_lon is not None:
        dt_str = record.get("datetime_utc", "")
        try:
            dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
            elev = _solar_elevation(volcano_lat, volcano_lon, dt)
            if _reject_daytime(record.get("sensor", ""), elev, ENABLE_DAYTIME_MODIS,
                               enable_daytime_viirs=flag_viirs_diurno()):
                print(f"  STORE REJECT daytime: {dt_str} {record.get('sensor')} "
                      f"(solar elev={elev:.1f}°)")
                return
        except (ValueError, TypeError):
            pass  # Can't parse — store anyway

    store = _load(volcano_name)
    key = (record.get("datetime_utc"), record.get("sensor"))
    existing_idx = {
        (r.get("datetime_utc"), r.get("sensor")): i
        for i, r in enumerate(store["records"])
    }

    # S150 - sello de PRIMERA aparicion (aprobado por Nicolas 2026-10-09, A45 con tag
    # pre-s150-first-processed-utc).
    # POR QUE: la latencia del NRT (pasada del satelite -> dato visible) es parte del producto y
    # se va a medir antes y despues del disparador externo del cron. `processed_utc` describe ESTA
    # version del record y cambia en el upgrade NRT->estandar y en los reprocesos, asi que no dice
    # cuando la pasada se vio por primera vez. Este campo se escribe una sola vez y se hereda en
    # todo reemplazo. A un record anterior a S150 no se le inventa: queda sin el campo.
    # Campo descriptivo: no entra en deteccion, magnitud ni en ninguna compuerta.
    if key in existing_idx:
        _prev_first = store["records"][existing_idx[key]].get("first_processed_utc")
        if _prev_first:
            record["first_processed_utc"] = _prev_first
        else:
            record.pop("first_processed_utc", None)
    else:
        record["first_processed_utc"] = record["processed_utc"]

    if key in existing_idx:
        existing = store["records"][existing_idx[key]]
        # S12: auto-upgrade NRT -> standard. If the previously stored record
        # came from a LANCE-NRT granule and the new one is a definitive
        # Standard product, replace it even without overwrite=True. This
        # lets the regular 6-hourly NRT cron automatically consolidate the
        # historical archive to Standard once NASA publishes the L1B,
        # typically 3-5 days after the overpass. No separate weekly cron
        # needed, no records lost, no bias accumulated.
        es_nrt_a_standard = (
            existing.get("product_version") == "nrt"
            and record.get("product_version") == "standard"
        )
        # S209 (auditoría Codex ronda 8, R8FU-101 y R8FU-114; A45 aprobado por Nicolás el 2026-12-02).
        # POR QUÉ: el reemplazo automático miraba sólo la etiqueta de versión. Una escena Standard NO MEDIDA
        # (diag_codigo_mirova.motivo_vacio: reflejo solar, sin ángulo, sin radiancia, fondo no estimado, cráter no
        # evaluado) no dice que no haya calor, así que no borra una alerta NRT medida (R8FU-101: 5 MW pasaban a 0).
        # Y un Standard que cayó a K no reemplaza un record de la vía «código MIROVA», que es el detector de
        # producción (R8FU-114). Un Standard medido de la vía sigue reemplazando (corrige o retira la alerta [S210:
        # retirarla o hacerla nacer ya no, ver R8FU-103 abajo]) y
        # overwrite sigue mandando. En las 1.391 transiciones de noviembre (11 Tier A) no habría cambiado ninguna.
        # Costo aceptado (R8C-122): un NRT de la vía sin medir seguido sólo de un Standard K queda como NRT hasta que
        # llegue un Standard de la vía o un overwrite. Igual, una alerta NRT (aunque fuera falsa) seguida sólo de un
        # Standard no medido queda publicada hasta un Standard medido o un overwrite, y el aviso REHUSADO se repite en
        # cada corrida mientras la fecha siga en la ventana: es el lado prudente (callar una alerta es lo más grave).
        # Guard: tests/test_store_reemplazo_r8fu101_s209.py
        _motivo_nuevo = (record.get("diag_codigo_mirova") or {}).get("motivo_vacio")
        _borra_alerta_medida = (bool(existing.get("n_anomalous_pixels")) and (existing.get("vrp_mw") or 0) > 0
                                and bool(_motivo_nuevo))
        _baja_de_via = (existing.get("via_codigo_mirova") is True
                        and record.get("via_codigo_mirova") is not True)
        # S210 (auditoría Codex ronda 8, R8FU-103; decisión de Nicolás del 2026-12-03, opción conservadora; A45 con tag
        # pre-s210-store-r8fu103). POR QUÉ: MIROVA publica cada pasada desde el NRT y no la recalcula con el Standard.
        # Si el Standard medido da vuelta la alerta del NRT medido (aparece o desaparece), publicarlo es mostrar algo que
        # MIROVA no vio: en noviembre, 2 de 1.391 transiciones, las dos alertas nacidas con el Standard donde MIROVA dijo
        # RUTINA (Láscar 0,246 MW; Chillán 16,45 MW de día). Se mantiene el NRT y el Standard queda en
        # `standard_alternativo`. Corregir el valor sin dar vuelta la alerta sigue reemplazando; un NRT sin medir lo
        # sigue reemplazando un Standard medido; overwrite manda. Guard: tests/test_store_r8fu103_standard_no_voltea_s210.py
        # S213 (R11FY-102; A45, tag pre-s212-store-r11fy102). POR QUÉ: «dar vuelta la alerta» miraba si hay alerta, no
        # dónde. El tablero publica sólo la alerta de cráter; si el Standard saca el foco del radio (o lo mete), lo visible
        # cambia igual. Ahora cuenta también si cambia `_publica_en_crater` (el predicado del tablero, abajo). Latente: en
        # S211 0 de 263 pares con alerta en las dos versiones cruzaron el radio. El alternativo guarda además la clase y la
        # distancia, porque si sólo cambió la posición sus otros números salen iguales a los del NRT.
        # Guard: tests/test_store_r11fy102_foco_crater_s213.py
        def _es_alerta(x):
            return bool(x.get("n_anomalous_pixels")) and (x.get("vrp_mw") or 0) > 0
        _nrt_medido = not (existing.get("diag_codigo_mirova") or {}).get("motivo_vacio") and not crater_ciego(existing)
        _voltea_alerta = (_nrt_medido and not _motivo_nuevo
                          and (_es_alerta(existing), _publica_en_crater(existing, inner_radius_km))
                          != (_es_alerta(record), _publica_en_crater(record, inner_radius_km)))
        # S248 (A45 aprobado por Nicolás el 2026-12-28, tag pre-s248-aqua). POR QUÉ: en Aqua la rápida y la definitiva traen la
        # misma radiancia y otra posición del satélite (32 m en la mediana, hasta 248), y eso reparte distinto el calor entre
        # las celdas. MIROVA publica la rápida: de 10 alertas de diciembre da su cifra en 8 y la definitiva en 1
        # (experiments/_s248_aqua_rapida). Se conserva la rápida medida y la definitiva queda en `standard_alternativo`. En
        # Terra y VIIRS las dos versiones dan lo mismo y se sigue pasando a la definitiva. Sólo sirve hacia adelante: NASA borra
        # las rápidas a los pocos días. Guard: tests/test_store_aqua_conserva_rapida_s248.py
        _aqua_rapida = (key[1] == "MODIS_AQUA" and existing.get("via_codigo_mirova") is True and _nrt_medido
                        and not _motivo_nuevo)
        _queda_al_lado = _voltea_alerta or _aqua_rapida
        is_upgrade = es_nrt_a_standard and not _borra_alerta_medida and not _baja_de_via and not _queda_al_lado
        if es_nrt_a_standard and not is_upgrade and not overwrite:
            causa = ("escena no medida (%s) sobre una alerta medida" % _motivo_nuevo if _borra_alerta_medida
                     else "bajaría de la vía a K (via_codigo_mirova=%r)" % record.get("via_codigo_mirova")
                     if _baja_de_via else "Aqua se publica con la versión rápida, como MIROVA; queda en standard_alternativo"
                     if not _voltea_alerta else ("daría vuelta la alerta del NRT o su publicación en el cráter, y el NRT es "
                                           "lo que MIROVA publica; queda en standard_alternativo"))
            print(f"  STORE upgrade NRT->standard REHUSADO, {causa}: {key[0]} {key[1]}")
            if _queda_al_lado and not _borra_alerta_medida and not _baja_de_via:
                # Sin processed_utc: cambia en cada corrida y reescribiría el JSON (un commit de datos) cada 2 h.
                alternativo = {k: record.get(k) for k in ("product_version", "granule", "vrp_mw", "n_anomalous_pixels",
                                                         "via_codigo_mirova", "distance_class",
                                                         "final_hotspot_dist_km")}
                alternativo["vrp_tablero_mw"] = (record.get("primary_cluster") or {}).get("vrp_mw")
                if existing.get("standard_alternativo") != alternativo:
                    existing["standard_alternativo"] = alternativo
                    _save(volcano_name, store)
        if overwrite or is_upgrade:
            store["records"][existing_idx[key]] = record
            store["records"].sort(key=lambda r: r.get("datetime_utc", ""))
            _save(volcano_name, store)
            if is_upgrade and not overwrite:
                print(f"  STORE upgrade NRT->standard: {key[0]} {key[1]}")
    else:
        store["records"].append(record)
        store["records"].sort(key=lambda r: r.get("datetime_utc", ""))
        _save(volcano_name, store)


# S213 (auditoría Codex ronda 11, R11FY-102; decisión 1 del acta docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA11_2026-12-06.md;
# A45 aprobado por Nicolás, tag pre-s212-store-r11fy102).
# POR QUÉ: el tablero, en su vista por defecto («Solo cráter»), publica una alerta sólo si es de cráter. El predicado
# es `mirovaEqVrp` (frontend/index.html): da 0 si `distance_class` existe y no es "summit" (index.html:1368) o si el
# centroide del cúmulo `primary_cluster.centroid_dist_km` pasa el radio del cráter del volcán (index.html:1372); la
# tarjeta suma `isSummitDetection` (index.html:1848). No es sólo la clase: en los volcanes de la sombra (sin
# inner_radius_km en volcanoes.yaml) la clase viene vacía y decide el centroide contra 5 km, el radio que el tablero les
# asigna (mapa VOLCANOES, index.html:906, igual a RADIO_CUMBRE_SOMBRA_KM, index.html:2178). En los 11 principales el
# guard A46 de append_record ya garantiza que "summit" con cúmulo tiene el centroide dentro del radio, así que ahí la clase
# alcanza. Esta función repite ese predicado para que la regla R8FU-103 de append_record compare lo que se ve.
# Si cambia qué publica el tablero, esta función cambia con él (lo dice la tabla de vínculos del acta).
# Guard: tests/test_store_r11fy102_foco_crater_s213.py (también compara este radio con los dos del tablero)
RADIO_CUMBRE_SOMBRA_KM = 5.0


def crater_ciego(r: dict) -> bool:
    """0 MW sin haber visto el cráter entero y sin motivo_vacio: no dice que esté frío. Marcas de frontend/crater_no_medido.js (esNoMedido)."""
    d = r.get("diag_codigo_mirova") or {}
    return (not (bool(r.get("n_anomalous_pixels")) and (r.get("vrp_mw") or 0) > 0) and not d.get("motivo_vacio")
            and (d.get("crater_sin_posicion") is True or (d.get("px_mir_hueco_crater") or 0) > 0))


def _publica_en_crater(x: dict, inner_radius_km) -> bool:
    """¿El tablero publica esta alerta en la vista «Solo cráter»? Alerta (píxeles y vrp_mw, la de R8FU-103), clase
    "summit" o sin clase, y centroide del cúmulo dentro del radio (inner_radius_km, o 5 km en la sombra).
    Diferencias conocidas con el tablero, sin casos hoy (verificador de #1197, 2026-12-06): el tablero publica
    `primary_cluster.vrp_mw` y aquí se juzga la alerta con `vrp_mw` del record (V1197-02, xfail estricta en
    tests/test_store_r11fy102_v1197_s213.py); sin `primary_cluster`, index.html y mosaico.html ignoran la clase y
    diario.html la mira: aquí se sigue a diario.html (V1197-03)."""
    if not (bool(x.get("n_anomalous_pixels")) and (x.get("vrp_mw") or 0) > 0):
        return False
    clase = x.get("distance_class")
    if clase and clase != "summit":
        return False
    radio = inner_radius_km if inner_radius_km is not None else RADIO_CUMBRE_SOMBRA_KM
    cdist = (x.get("primary_cluster") or {}).get("centroid_dist_km")
    return cdist is None or cdist <= radio


def get_records(volcano_name: str, last_n: int = None) -> list:
    store = _load(volcano_name)
    records = store["records"]
    if last_n:
        records = records[-last_n:]
    return records
