# ════════════════════════════════════════════════════════════════════
# FICHA SDA · grillas_pasada.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Dejar en archivos la grilla de cada pasada nueva de los 11 volcanes con MIROVA, para que el
#                 repositorio vrp-chile-geotiff la convierta en un GeoTIFF que se abre en QGIS. NO decide nada: no
#                 cambia la detección, el VRP, la clase ni lo que guarda el store.
# Lógica        : (1) miniatura_nti (pipeline/mirova_v750_codigo.py) deja la grilla MIR y TIR junto a la miniatura
#                 sólo con GUARDAR_GRILLA; (2) al terminar el volcán, exportar() escribe un .npz por cada pasada cuyo
#                 gránulo es el mismo que el store guardó; (3) el NRT los sube como artefacto temporal.
# Modelo/método : Copia de arreglos, sin ML (punto 5.5 Res.372).
# Datos entrada : Grillas de la corrida y records del store. SIN datos personales.
# Salida        : <destino>/<Volcan>_<AAAAMMDD_HHMM>_<SENSOR>.npz (mir, tir, nti, alertado y meta en JSON)
# Limitaciones  : La pasada que el NRT no procesa con la vía (K) no tiene grilla. Con enable_v375_saturadas_al_techo las
#                 muestras I04 saturadas entran a la grilla con el techo del sensor, no con una medición (D38).
# Refs/datos    : Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""Grilla de cada pasada para los GeoTIFF (S227). Ver la cabecera."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import mirova_v750_codigo as MV
from .miniaturas import familia_de_sensor

# Los 11 con MIROVA (mirova_monitored en volcanoes.yaml; la prueba comprueba que coincidan). POR QUÉ sólo éstos: son los
# únicos cuya grilla sale de un TIF de MIROVA; la de los demás es una suposición nuestra.
VOLCANES = frozenset({"Isluga", "Lascar", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue",
                      "Llaima", "Villarrica", "PuyehueCordonCaulle", "Chaiten"})
_BANDAS_L1B = {"VIIRS375": ("I04", "I05"), "VIIRS750": ("M13", "M15"), "MODIS": ("B22 (B21 donde B22 satura)", "B31")}
_BANDA_32 = {"banda_tir": "B32", "lambda_tir_um": MV.LAMBDA_MODIS_B32}   # S250: la que entró al NTI con modis_banda32_*
_CAMPOS_RECORD = ("datetime_utc", "sensor", "granule", "product_version", "vrp_mw", "distance_class",
                  "sensor_zenith_deg", "solar_zenith_deg")
_CAMPOS_DIAG = ("motivo_vacio", "dayflag", "celdas_sin_dato", "px_saturados_al_techo")


def _meta(volcan, familia, rec, mini):
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(volcan, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    diag = rec.get("diag_codigo_mirova") or {}
    m = {"volcan": volcan, "familia": familia, "epsg": g["epsg"], "ul_x": g["ul_x"], "ul_y": g["ul_y"],
         "paso_m": g["paso"], "n": g["n"], "banda_mir": _BANDAS_L1B[familia][0], "banda_tir": _BANDAS_L1B[familia][1],
         "lambda_mir_um": cfg["lam_mir"], "lambda_tir_um": cfg["lam_tir"],
         "codigo_sha": (rec.get("regimen") or {}).get("codigo_sha")}
    if mini.get("banda_tir") == "B32":
        m.update(_BANDA_32)
    m.update({k: rec.get(k) for k in _CAMPOS_RECORD})
    m.update({k: diag.get(k) for k in _CAMPOS_DIAG})
    return m


def exportar(volcan, recolector, records, destino):
    """Escribe un .npz por pasada de la corrida y devuelve sus rutas.

    POR QUÉ exigir el mismo gránulo que el record: si el store ya tenía el producto estándar y descartó éste, el archivo
    mostraría una escena distinta de la que publica el tablero. POR QUÉ fila 0 = norte sin dar vuelta nada:
    remuestrear_grilla ya la entrega así, que es el orden de un GeoTIFF."""
    if volcan not in VOLCANES:
        return []
    por_llave = {(r.get("datetime_utc"), r.get("sensor")): r for r in records}
    rutas = []
    for llave, (granulo, mini) in sorted(recolector.pasadas(volcan).items()):
        rec = por_llave.get(llave)
        if rec is None or rec.get("granule") != granulo or "grilla" not in mini:
            continue
        mir, tir = mini["grilla"]
        with np.errstate(invalid="ignore", divide="ignore"):
            nti = (mir - tir) / (mir + tir)
        alertado = np.zeros(mir.shape, np.uint8)
        for f, c in mini["alertadas"]:
            alertado[f, c] = 1
        sello = str(llave[0]).replace("-", "").replace(":", "").replace(" ", "_").replace("T", "_")
        ruta = Path(destino) / f"{volcan}_{sello}_{llave[1]}.npz"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(ruta, mir=mir.astype(np.float32), tir=tir.astype(np.float32), nti=nti.astype(np.float32),
                            alertado=alertado,
                            meta=json.dumps(_meta(volcan, familia_de_sensor(llave[1]), rec, mini), ensure_ascii=False))
        rutas.append(ruta)
    return rutas
