# ════════════════════════════════════════════════════════════════════
# FICHA SDA · process_modis.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Detectar y cuantificar anomalias termicas en granulos MODIS L1B (Terra/Aqua) para apoyar
#                 la vigilancia de actividad volcanica (alerta tecnica OVDAS).
# Lógica        : [⚠️ S157, detector K desde #850 (2026-10-18; en los datos desde la observacion del 2026-09-18): en produccion el Test 1 integrado en el ROI esta APAGADO (D30, detector propio, no de Coppola 2016a), los Tests 2 y 3 usan la conectiva max (D26) y la banda 22 es la MIR primaria (D21). Lo que sigue describe el estado previo.] En cada escena nocturna se buscan pixeles 'calientes' (Tests contextuales y de ROI
#                 integrado de Coppola 2016a), se estima la temperatura de fondo local por anillo, y se
#                 calcula la potencia radiada (VRP) con la ecuacion de Wooster/Planck.
# Modelo/método : Reglas fisicas deterministicas (Planck/Wooster; Coppola 2015/2016a/2024). NO es caja negra
#                 logica auditable (punto 5.5 Res.372).
# Datos entrada : Radiancia/temperatura de brillo MODIS MOD021KM/MYD021KM (bandas 21/22 MIR, 31 TIR). SIN
#                 datos personales.
# Variables     : BT del pixel, T de fondo (anillo/contextual), umbrales N·sigma dual-ROI (5 summit / 10
#                 scene), area de pixel (nadir-fijo), distancia al crater.
# Limitaciones  : [⚠️ S157: con K (banda 22 y max) MODIS fuera de Lascar publica en 18 de 2.173 negativos limpios contra 242 antes (experiments/_s153_fk_v2/v2.log:233); el 'irreducible a 1 km' que sigue es previo a K (D11).] Sesgo topografico en cumbres nevadas (MIR absoluto), sobre-deteccion difusa irreducible a
#                 1 km, saturacion de pixel, contaminacion por lago/nieve, falsos positivos por incendios.
# Refs/datos    : Coppola 2016a (GS SP426.5), Coppola 2024 (Springer). La cita "Coppola et al.
#                 2015 (BV 77:55)" se RETIRO en S147: no corresponde a ningun articulo
#                 localizable (ese numero es Heap et al., mecanica de rocas). Ver D30 y la nota
#                 bibliografica de pipeline/test1_integrated.py.
#                 Entrenamiento: No aplica (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md (v1.18). Vía «código MIROVA» ENCENDIDA en producción desde S172 (enable_modis_codigo_mirova; era APAGADA desde S164; K sigue como guardia en guardia_k_modis): pipeline/mirova_v750_codigo.py
#                 Posición por píxel del MxD03, pasada sin cráter = sin dato y etiqueta desde el cráter: APAGADAS
#                 (S165, enable_modis_geo_mxd03 / enable_modis_crater_sin_dato / enable_modis_dist_desde_crater).
# ════════════════════════════════════════════════════════════════════
"""
process_modis.py: Calculate VRP from MODIS MOD021KM / MYD021KM L1B granules.

Algorithm: MIROVA (Coppola et al. 2015, sp426.5)
  VRP = A_pixel * sigma * (T_pix^4 - T_bg^4)
  threshold = max(5K, 3 * std_background)

Bands:  [⚠️ S157: con K (#850) la banda 22 es la primaria y la 21 entra donde la 22 satura (D21); las dos lineas que siguen describen el estado previo.]
  EV_1KM_Emissive contains all 16 emissive bands [20-25, 27-36]
  - Band 21 (3.929 um): index 1 in EV_1KM_Emissive, primary MIR hotspot channel
  - Band 22 (3.959 um): index 2, used where Band 21 is saturated

Geolocation: MOD021KM includes coarse lat/lon (every 5 pixels),
  interpolated to 1km for pixel-level matching.

References:
  - MODIS L1B User Guide C7 (MODIS_L1B_UserGuide_C7.pdf)
  - Coppola et al. 2015, Geological Society Special Publication 426
"""

import numpy as np
from pathlib import Path

try:
    from pyhdf.SD import SD, SDC
    HDF4_AVAILABLE = True
except ImportError:
    HDF4_AVAILABLE = False
    print("WARNING: pyhdf not found. Install: conda install -c conda-forge pyhdf")

from .scan_geometry import modis_pixel_areas, roi_mask_bbox, observation_geometry
from .exclusion_zones import filter_hot_mask, guard_exclude_zones
from .clustering import cluster_hotspots, cluster_pixels_geographic
from .vrp_regimes import (
    compute_local_background,
    cluster_corona_background,
    cluster_vrp_per_pixel_with_bg,
    cluster_focal_vrp_mw,
    sum_cluster_vrp,
)
from .test1_integrated import compute_test1_mir
from .anomaly_pixels import build_anomaly_pixels, orden_vrp_descendente
from .path_d_cap import apply_d9_scene_cap  # F50/S77
from .product_version import product_version_from_granule  # S140 8b
from .diag_fondo import radiancia_planck, redondear_diag  # S140 T7
from .path_d_intra_radio import apply_intra_radio_gate  # S83 F-S81-A Fase 2
from .second_pass_intra_radio import apply_second_pass_intra_radio_gate  # S85 F-S81-B'
from .regrid import regrid_to_utm  # F70.2 grilla UTM


# S23 T17: constantes físicas centralizadas en pipeline/constants.py
from pipeline.constants import SIGMA, C1, C2

BAND21_LAMBDA = 3.929
BAND22_LAMBDA = 3.959
# Band 31 (TIR 11 um), used for NTI dual criteria (E3).
# EV_1KM_Emissive band order [20,21,22,23,24,25,27,28,29,30,31,32,33,34,35,36]
# so Band 31 is index 10.
BAND31_IDX = 10
BAND31_LAMBDA = 11.03
# Nadir pixel area; actual area is computed per-pixel from scan column index
# in scan_geometry.modis_pixel_areas (sec^3(theta_z) correction).
NADIR_PIXEL_AREA_M2 = 1e6  # 1 km^2 at nadir

# Wooster MIR radiance coefficient (Coppola 2015, Eq.7)
WOOSTER_COEFF = 18.9

# --- All detection thresholds come from the active profile ---
# See pipeline/profiles/*.yaml for the documented values. Profile is
# selected via $VRP_PROFILE (set by run_pipeline.py --profile).
#
# E3: NTI (Normalized Thermal Index, Coppola 2015) for MODIS.
# Analogous to the dual criteria already used in process_viirs.py on I04/I05.
# NTI = (L_MIR - L_TIR) / (L_MIR + L_TIR), computed per-pixel from Band 21
# (MIR ~3.93 um) and Band 31 (TIR ~11 um). A pixel is flagged hot if EITHER
# the BT-branch passes OR the NTI-branch passes (Coppola 2015 Test 1).
# See ROOT_CAUSE_S9.md RF4/RF6 and experiments/F1_validation.md.
#
# E2a: Cloud mask for the background annulus (CLOUD_MASK_BT_K).
# E2b': Sigma cap for detection threshold (MAX_SIGMA_COMPONENT_K).
from pipeline.profile import (
    ENABLE_UTM_REGRID,  # F70.2
    ENABLE_MODIS_CODIGO_MIROVA,  # S164 MOD-D fase 3
    ENABLE_MODIS_GEO_MXD03,  # S165, posición por píxel del MxD03
    ENABLE_MODIS_CRATER_SIN_DATO,  # S165, cráter sin posición -> sin record
    ENABLE_MODIS_DIST_DESDE_CRATER,  # S165, distancia de la etiqueta desde el cráter
    ANOMALY_THRESHOLD_K,
    N_SIGMA,
    BG_INNER_KM,
    BG_OUTER_KM,
    NTI_K1_NIGHT,
    NTI_BT_SANITY_K,
    CLOUD_MASK_BT_K,
    MAX_SIGMA_COMPONENT_K,
    ENABLE_ERUPTION_PATH,
    ENABLE_VENT_PATH_MODIS,
    VENT_THRESHOLD_K,
    MODIS_VENT_THRESHOLD_K,
    MODIS_VENT_VRP_FLOOR_MW,
    N_SIGMA_VENT,
    MAX_VENT_SIGMA_CONTRIB_K,
    MIN_VENT_PIXELS,
    DNTI_CONTEXTUAL_C1,
    DNTI_CONTEXTUAL_C1_SUMMIT,
    DNTI_CONTEXTUAL_C1_SCENE,
    ENABLE_DNTI_CONTEXTUAL_PATH,
    ENABLE_DNTI_DUAL_ROI,
    ENABLE_PATH_D_INTRA_RADIO_GATE,
    ENABLE_SECOND_PASS_INTRA_RADIO_GATE,
    ENABLE_DUAL_ROI_BT,
    ENABLE_TEST1_PIXEL_FILTER,
    ENABLE_FINAL_PIXEL_FILTER,
    ENABLE_TEST1_LBG_GLOBAL,
    N_SIGMA_MIR_SUMMIT,
    N_SIGMA_MIR_SCENE,
    NTI_K1_DAY,
    N_SIGMA_MIR_DAY,
    DNTI_CONTEXTUAL_C1_DAY,
    ENABLE_DAYTIME_MODIS,
    ENABLE_EXCLUDE_ZONES,
    ENABLE_TEST1_PATH,
    TEST1_K_SIGMA,
    TEST1_MIR_RELATIVE,
    TEST1_ROI_KM,
    TEST1_INNER_RING_KM,
    P95_VENT_EXCLUSION_MODIS_KM,
    ENABLE_ETI_QUADRATIC_SCENE,
    ENABLE_SECOND_PASS_ADJACENT,
    ENABLE_SECOND_PASS_CONDITIONED,
    C1_SUMMIT_OVERRIDE,
    C2_SUMMIT_OVERRIDE,
    C2_DNTI_SUMMIT_NIGHT,
    C2_DNTI_SCENE_NIGHT,
    C2_DETI_SUMMIT_NIGHT,
    C2_DETI_SCENE_NIGHT,
    ENABLE_VENT_ANCHORED_CLUSTERING,
    ENABLE_BT_PATH_HOT,
    ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK,
    ENABLE_ROI1_BOX_PAPER,
    ROI1_BOX_HALF_KM,
    ENABLE_UNSUITABLE_FILTERS_267_273,
    ENABLE_TESTS_23_PROSE_BRANCH,
    ENABLE_TEST1_K1_BG_EXCLUDE,
    ENABLE_NADIR_FIXED_PIXEL_AREA_MODIS,
    ENABLE_FIRST_PASS_TESTS_2_AND_3,
    ENABLE_DUAL_ROI_FIRST_PASS,
    ENABLE_DUAL_ROI_SECOND_PASS,
    ENABLE_LOCAL_KERNEL_BG,
    PATH_D_ATM_GATE_TBG_MIN_K,
    PATH_D_REQUIRES_COVALIDATION,
    PATH_D_ONLY_CAP_MW,
    PATH_D_ONLY_CAP_TBG_MAX_K,
    ENABLE_BT_SAT_SECONDARY_GUARD,
    ENABLE_MODIS_B22_PRIMARY,
    ENABLE_MODIS_MIR_LAMBDA_POR_BANDA,
    ENABLE_MODIS_DISTANCE_CLASS_FROM_CLUSTER,
    ENABLE_SINGLE_PIXEL_SUB_MW_MODE,
    SUB_MW_REGIME_THRESHOLD_MW,
    SINGLE_PIXEL_MAX_CLUSTER_PIXELS,
    ENABLE_HONEST_ANCHOR_MODIS,
    ENABLE_HONEST_ANCHOR_MODIS_FIRST_PASS_GATE,
    HONEST_ANCHOR_TEST1_MODE,
    ENABLE_LOCAL_CLUSTER_MAGNITUDE,
    LOCAL_CLUSTER_MAG_MODE,
    LOCAL_CLUSTER_MAG_RING_PX,
    LOCAL_CLUSTER_MAG_MIN_CORONA,
    ENABLE_FOCAL_CLUSTER_MAGNITUDE,
    FOCAL_CLUSTER_KEEP_PEAK,
)
from pipeline.anchor import resolve_honest_anchor, honest_anchor_applies  # S106/S111
from pipeline.single_pixel_mode import apply_single_pixel_mode
from .detection_context import (
    contextual_dnti_hot_mask,
    dual_roi_contextual_dnti_hot_mask,
    dual_roi_bt_threshold,
    compute_eti_scene_quadratic,
    compute_nti_and_nti_app,
    roi1_summit_mask,
    second_pass_adjacent,
    combine_hot_paths,
    compute_bg_stats,
    first_pass_tests_2_and_3,
)

# Indices of bands 21 and 22 within EV_1KM_Emissive
# Band_1KM_Emissive order: [20,21,22,23,24,25,27,28,29,30,31,32,33,34,35,36]
BAND21_IDX = 1
BAND22_IDX = 2


def radiance_to_bt(L: np.ndarray, wavelength_um: float) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return C2 / (wavelength_um * np.log(C1 / (L * wavelength_um ** 5) + 1))


def bt_to_radiance(bt, wavelength_um: float):
    """Planck spectral radiance (W/m^2/sr/um) for a given BT (K) and wavelength."""
    with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
        return C1 / (wavelength_um ** 5 * (np.exp(C2 / (wavelength_um * bt)) - 1))


def read_modis_l1b(hdf_path: Path) -> dict:
    """
    Read MODIS MOD021KM L1B HDF4 file.

    Returns:
        {
          "band21": ndarray float32, calibrated radiance (W/m^2/sr/um)
          "band22": ndarray float32
          "lat":    ndarray float32, latitude at 1km resolution (interpolated)
          "lon":    ndarray float32, longitude at 1km resolution
        }
    """
    if not HDF4_AVAILABLE:
        raise ImportError("pyhdf required: conda install -c conda-forge pyhdf")

    sd = SD(str(hdf_path), SDC.READ)

    # --- Read emissive bands ---
    emissive_sds = sd.select("EV_1KM_Emissive")
    emissive_data = emissive_sds.get()              # shape: (16, n_lines, n_samples)
    attrs = emissive_sds.attributes()
    scales = np.array(attrs["radiance_scales"])     # (16,), one per band
    offsets = np.array(attrs["radiance_offsets"])   # (16,)
    # F2.8 fix (S73): MODIS L1B C7 UserGuide Sec 5.6 (Toller & Isaacman 2025,
    # MCST PUB-01-U-0202-REV E): "valid science data lie only in the range
    # [0, 32767]. Specific values greater than 32767 are reserved to indicate
    # why data cannot be calibrated" (Table 5.6.1). Los 14 sentinels documentados
    # son 65500-65535, incluyendo 65533 = "Detector is saturated".
    # Pre-fix: solo enmascarábamos `dn >= 65535` (1 sentinel). Causó el record
    # PP 2026-03-18 pc.vrp_mw=695,431 MW (45 pixels SI=65533 → BT=575K, sec³(50°)
    # scan-angle elongation, Wooster k=18.9). Ver docs/F28_SATURATION_INVESTIGATION.md
    INVALID_SI_THRESHOLD = 32767
    emissive_sds.endaccess()

    def calibrate(band_idx, wavelength):
        dn = emissive_data[band_idx].astype(np.float32)
        rad = (dn - offsets[band_idx]) * scales[band_idx]
        rad[dn > INVALID_SI_THRESHOLD] = np.nan
        return rad

    band21 = calibrate(BAND21_IDX, BAND21_LAMBDA)
    band22 = calibrate(BAND22_IDX, BAND22_LAMBDA)
    band31 = calibrate(BAND31_IDX, BAND31_LAMBDA)  # E3: TIR for NTI
    # S219 (F1-306, auditoría de lectura S218): el techo válido de cada banda MIR es la radiancia del último SI válido
    # (32767) con la escala de ESTE archivo, con la misma cuenta que calibrate(). POR QUÉ: el tope de K salía de un
    # número fijo (500 K) y borraba la banda 21 válida entre unos 499 y 514,5 K, justo el píxel más caliente de una
    # erupción grande. Sólo lo lee el tope de K en calculate_vrp; las bandas no cambian (la vía las lee de aquí).
    _si_max = np.array([INVALID_SI_THRESHOLD], dtype=np.float32)
    rad_techo = {"band21": float(((_si_max - offsets[BAND21_IDX]) * scales[BAND21_IDX])[0]),
                 "band22": float(((_si_max - offsets[BAND22_IDX]) * scales[BAND22_IDX])[0])}

    # --- Read coarse geolocation (5km grid embedded in MOD021KM) ---
    lat_coarse = sd.select("Latitude").get().astype(np.float32)   # (406, 271) for 2030x1354
    lon_coarse = sd.select("Longitude").get().astype(np.float32)

    # S122: ángulos de observación (misma grilla 5km, ya abierta).
    # POR QUÉ: el ángulo de visión condiciona lo que el sensor ve del cráter
    # (píxel oblicuo = más grande, promedia más terreno frío, más atmósfera).
    # NO entran en detección ni magnitud (A_pix es nadir-fijo, A66); se
    # persisten para estudiarlos. Defensivo: si un SDS falta, queda None.
    angles_coarse = {}
    for key, sds_name in (("sensor_zenith_deg", "SensorZenith"),
                          ("sensor_azimuth_deg", "SensorAzimuth"),
                          ("solar_zenith_deg", "SolarZenith"),
                          ("solar_azimuth_deg", "SolarAzimuth")):
        try:
            sds = sd.select(sds_name)
            raw = sds.get().astype(np.float32)
            # MODIS almacena los ángulos como enteros escalados (scale 0.01).
            scale = sds.attributes().get("scale_factor", 1.0)
            sds.endaccess()
            angles_coarse[key] = raw * float(scale)
        except Exception:
            angles_coarse[key] = None

    sd.end()

    # Interpolate coarse lat/lon to full 1km resolution
    n_lines, n_samples = band21.shape
    lat = _interp_geo(lat_coarse, n_lines, n_samples)
    lon = _interp_geo(lon_coarse, n_lines, n_samples)
    angles = {k: (_interp_geo(v, n_lines, n_samples) if v is not None else None)
              for k, v in angles_coarse.items()}

    return {"band21": band21, "band22": band22, "band31": band31,
            "lat": lat, "lon": lon, "angles": angles, "rad_techo": rad_techo}


def derivar_distance_class(final_dist_km, pc_dist_km, inner_km, desde_cluster):
    """Etiqueta visual summit/far de una deteccion.

    `desde_cluster=False` es el comportamiento historico: la etiqueta sale del
    `final_hotspot`, que en MODIS es el maximo de MIR absoluta de la escena.

    `desde_cluster=True` la saca del centroide del `primary_cluster`, que es el punto del
    que el dashboard ya reporta la magnitud (A10). Si no hay centroide se cae al
    comportamiento historico, para no inventar una etiqueta donde no hay cumulo.

    Es SOLO una etiqueta: no entra en deteccion, ni en seleccion de cumulo, ni en magnitud
    (verificado mecanicamente por
    tests/test_distance_class_modis_s132.py::test_distance_class_no_se_lee_aguas_arriba_en_modis).
    """
    # El flag REETIQUETA; nunca crea una etiqueta donde antes no habia ninguna. Por eso la
    # condicion de existencia sigue siendo la historica (hay hotspot final y hay inner):
    # asi el A/B mide relabels y no puede confundirse con detecciones nuevas.
    if inner_km is None or final_dist_km is None:
        return None
    d = pc_dist_km if (desde_cluster and pc_dist_km is not None) else final_dist_km
    return "summit" if d <= inner_km else "far"


def merge_mir_bands(rad21, rad22, b22_primary):
    """Combina las dos bandas MIR de MODIS en la banda corregida L21ok.

    B21 y B22 miran la misma ventana (3,929-3,989 µm) y sólo difieren en ganancia: B21
    llega a ~500 K con NEdT 0,183 K; B22 satura a ~331 K con NEdT 0,017 K. La banda que
    manda decide el ruido del fondo, y el ruido del fondo decide dónde caen los umbrales
    contextuales N·σ.

    `b22_primary=True` sigue a Coppola 2016a SP426.5 l.141-144 (B22 manda, B21 entra
    donde B22 saturó). La saturación de B22 llega como NaN desde `calibrate()`, que
    descarta todo DN > 32767 e incluye el sentinel 65533 "Detector is saturated".

    `b22_primary=False` conserva el comportamiento histórico del repo (B21 primaria).
    """
    if b22_primary:
        return np.where(np.isnan(rad22), rad21, rad22)
    return np.where(np.isnan(rad21), rad22, rad21)


def fuera_del_rango_valido(rad21, rad22, rad_techo, b22_primary):
    """True donde la radiancia MIR con que K arma `bt_mir` supera el techo válido de SU banda en el archivo.

    POR QUÉ (S219, F1-306): el tope de K era un número fijo, 500 K, y la banda 21 llega válida hasta el máximo de la
    escala del archivo (SI 32767, unos 514,5 K en Aqua): borraba datos que el archivo declara válidos. El techo sale
    ahora del propio gránulo (`rad_techo` de read_modis_l1b) y se compara en radiancia, con la banda de origen de cada
    píxel por la misma regla de merge_mir_bands, sin pasar por Planck (sin redondeo en el borde). Un valor sobre la
    escala (un sentinela que escapara de calibrate, el caso de F2.8) sigue fuera.
    `rad_techo` None (un lector sintético que no lo trae): no hay techo del archivo y no se borra nada."""
    if rad_techo is None:
        return np.zeros(np.shape(rad21), dtype=bool)
    t21 = np.where(np.isnan(rad21), np.nan, rad_techo["band21"])
    t22 = np.where(np.isnan(rad22), np.nan, rad_techo["band22"])
    with np.errstate(invalid="ignore"):
        return merge_mir_bands(rad21, rad22, b22_primary) > merge_mir_bands(t21, t22, b22_primary)


def lambda_mir_por_pixel(m21, m22, b22_primary, por_banda):
    """Longitud de onda con que cada temperatura MIR de `bt_mir` vuelve a radiancia.

    POR QUÉ (S157). La magnitud de Coppola 2016a (p. 8, Ec. 6 y 7) es un exceso en radiancia de la banda
    corregida L21ok, armada con la radiancia de B22 o la de B21 donde B22 satura (p. 3). El pipeline invierte
    Planck para trabajar umbrales en temperatura y vuelve a radiancia para la Ec. 7; esa vuelta devuelve la
    radiancia MEDIDA sólo si usa la misma λ con que se invirtió, que es la de la banda de origen del píxel
    (`bt21` con BAND21_LAMBDA, `bt22` con BAND22_LAMBDA, más arriba en `calculate_vrp`).

    `por_banda=False` conserva el comportamiento histórico (BAND21_LAMBDA en todos los píxeles), que con B22
    primaria baja la magnitud ~5 % (experiments/_s157_lambda_b22/). La regla de origen es la de
    `merge_mir_bands`: el llamador pasa `bt21` y `bt22`, los MISMOS arreglos con que se arma `bt_mir`, para que
    la decisión por NaN sea idéntica (con las radiancias diferiría donde la radiancia es negativa, que da NaN
    en temperatura y no en radiancia; verificador S157 H11). Donde las dos son NaN la temperatura también lo es
    y la λ no importa.

    Con `por_banda=False` devuelve el ESCALAR BAND21_LAMBDA, no un arreglo: el código histórico hacía la
    cuenta de Planck con un escalar de Python sobre temperaturas float32 y un arreglo float64 la haría en
    float64. Con el escalar el procesador apagado queda bit a bit igual (A45). Para indexar, `lambda_en`.
    """
    if not por_banda:
        return BAND21_LAMBDA
    lam21 = np.full(np.shape(m21), BAND21_LAMBDA, dtype=np.float64)
    lam22 = np.full(np.shape(m22), BAND22_LAMBDA, dtype=np.float64)
    if b22_primary:
        return np.where(np.isnan(m22), lam21, lam22)
    return np.where(np.isnan(m21), lam22, lam21)


def lambda_en(lam, rows, cols):
    """`lam` en los píxeles (rows, cols): el escalar tal cual, o el arreglo indexado."""
    return lam[rows, cols] if np.ndim(lam) else lam


def lambda_mir_fondo(b22_primary, por_banda):
    """λ con que la temperatura del FONDO vuelve a radiancia: la de la banda primaria, porque el fondo nunca
    satura B22 (~331 K) y su temperatura sale de esa banda. `por_banda=False`: histórico, BAND21_LAMBDA."""
    if por_banda and b22_primary:
        return BAND22_LAMBDA
    return BAND21_LAMBDA


def _interp_geo(coarse: np.ndarray, target_lines: int, target_samples: int) -> np.ndarray:
    """Bilinear interpolation of coarse (5km) geolocation to 1km resolution."""
    from scipy.ndimage import zoom
    scale_y = target_lines / coarse.shape[0]
    scale_x = target_samples / coarse.shape[1]
    try:
        from scipy.ndimage import zoom as _zoom
        return _zoom(coarse, (scale_y, scale_x), order=1)
    except ImportError:
        # Fallback: repeat each value (less accurate but functional)
        return np.repeat(np.repeat(coarse, int(round(scale_y)), axis=0),
                         int(round(scale_x)), axis=1)[:target_lines, :target_samples]


# S23 Task 2: haversine_km centralizado en pipeline/scan_geometry.py
# (era duplicado en 3 archivos process_*.py).
from pipeline.scan_geometry import haversine_km


def _select_thresholds(is_day: bool, enable_day: bool) -> dict:
    """S90: set de thresholds día/noche para MODIS (Coppola 2016a Tabla 1).

    Día (SOLO si enable_day y is_day): K1=-0.6, C1=0.02 ambos ROIs, N·σ=15 ambos.
    Noche (cualquier otro caso): K1=-0.8, C1=0.003/0.010 summit/scene,
    N·σ=5/10 summit/scene. Con enable_day=False el comportamiento es idéntico
    al histórico (siempre noche) → no toca operacional.
    """
    if enable_day and is_day:
        return {
            "nti_k1": NTI_K1_DAY,
            "n_sigma_summit": N_SIGMA_MIR_DAY,
            "n_sigma_scene": N_SIGMA_MIR_DAY,
            "c1_summit": DNTI_CONTEXTUAL_C1_DAY,
            "c1_scene": DNTI_CONTEXTUAL_C1_DAY,
        }
    return {
        "nti_k1": NTI_K1_NIGHT,
        "n_sigma_summit": N_SIGMA_MIR_SUMMIT,
        "n_sigma_scene": N_SIGMA_MIR_SCENE,
        "c1_summit": DNTI_CONTEXTUAL_C1_SUMMIT,
        "c1_scene": DNTI_CONTEXTUAL_C1_SCENE,
    }


def _scene_is_day(filename: str, lat: float, lon: float) -> bool:
    """S90: True si la pasada MODIS es diurna (elevación solar > 0) sobre el
    volcán. Parsea la fecha del nombre del granule (formato MODIS) y reusa
    `_solar_elevation` de store.py (DRY, sin ciclo: store no importa process_*).
    Nombre no parseable → False (noche conservadora: no procesar diurno dudoso)."""
    from datetime import datetime as _dt
    from pipeline.store import _solar_elevation
    iso = _parse_datetime(filename)
    if iso == "unknown":
        return False
    try:
        dt = _dt.strptime(iso, "%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return False
    return _solar_elevation(lat, lon, dt) > 0


def _regrid_modis_granule(data: dict, center_lat: float, center_lon: float,
                          cell_km: float = 1.0, half_km: float = 25.5) -> dict:
    """Devuelve el granule MODIS resampleado a la grilla UTM regular de 1 km.

    POR QUÉ (fenómeno): un píxel MODIS lejos del nadir se estira hasta ~10 km².
    Cuando el algoritmo pregunta "¿este píxel está más caliente que sus ocho
    vecinos?", la respuesta depende de la geometría de esos vecinos tanto como
    de su temperatura: sobre un volcán con glaciar, un vecino elongado promedia
    hielo, roca y valle en proporciones distintas en cada pasada. MIROVA elimina
    eso ANTES de detectar, resampleando a una grilla regular de 1 km centrada en
    la cumbre (Coppola 2016a ~L162: "cropped and resampled (into an equally
    spaced 1 km grid)"; la razón, ~L150-160: "requires homogenous pixel scale").

    POR QUÉ un wrapper y no una llamada directa: la banda 21 satura, y su NaN de
    saturación es información, marca el píxel MÁS caliente del granule, con la
    banda 22 como respaldo (A37/F28). Por eso solo se exigen `band22` y `band31`
    para que una muestra represente a su celda: sin TIR no hay NTI, pero sin
    banda 21 sí hay VRP.

    El schema de salida es el mismo que `read_modis_l1b`, así que TODO el código
    aguas abajo (máscaras, kernel 8-vecinos, second-pass, clustering) corre sin
    cambios: lo único que cambia es el sustrato geométrico.
    """
    lat2d, lon2d = data["lat"], data["lon"]
    bandas = {k: data[k] for k in ("band21", "band22", "band31")}

    angles = data.get("angles") or {}
    # los SDS de ángulos pueden faltar en un granule; los ausentes siguen
    # ausentes (el schema los declara opcionales) y no entran al regrillado.
    nombres_ang = [k for k, v in angles.items() if v is not None]
    for k in nombres_ang:
        bandas[f"__ang__{k}"] = angles[k]

    g = regrid_to_utm(lat2d, lon2d, bandas, center_lat, center_lon,
                      cell_km=cell_km, half_km=half_km,
                      required=("band22", "band31"))

    n = g["n"]
    # lat/lon de salida = centros de celda exactos, no la geolocalización
    # resampleada: las distancias al cráter y el ROI se miden contra la grilla.
    ejes_km = (np.arange(n) + 0.5) * cell_km - half_km
    dlat = ejes_km / 111.32
    dlon = ejes_km / (111.32 * max(np.cos(np.radians(center_lat)), 1e-6))
    out_lat = center_lat + dlat[::-1][:, None] * np.ones((1, n))   # Norte arriba
    out_lon = center_lon + dlon[None, :] * np.ones((n, 1))

    out = {k: g[k] for k in ("band21", "band22", "band31")}
    out["lat"] = out_lat
    out["lon"] = out_lon
    out["angles"] = {k: (g[f"__ang__{k}"] if k in nombres_ang else None)
                     for k in angles}
    # S219: el techo válido es del archivo, no de la grilla; la interpolación lineal no lo supera.
    out["rad_techo"] = data.get("rad_techo")
    return out


# S165, geolocalización MxD03 (plan 2026-10-25-flag-mxd03-modis). Tres piezas, cada una con su flag APAGADO.
def leer_mxd03(geo_path):
    """Latitude y Longitude por píxel del MxD03 (1 km), sin interpolar.

    POR QUÉ un solo lector: el de la vía «código MIROVA» (S164) ya lee el MxD03 como el probe del censo MOD-D, con el
    relleno (-999, escaneos sin efemérides) y todo valor fuera de rango a NaN. Un segundo lector sería una copia de esa
    lógica que puede divergir (A102)."""
    from . import mirova_v750_codigo as _MV
    lat, lon, _ang = _MV.leer_geo_mxd03(geo_path)
    return lat, lon


def posicion_de_calculo(data, geo_path):
    """(lat, lon, fuente) con que calculate_vrp ubica cada píxel.

    POR QUÉ: `_interp_geo` le da a cada píxel la posición de su vecino (A61 H2); el MxD03 trae la de cada uno. Con
    ENABLE_MODIS_GEO_MXD03 apagado, la de siempre y no se toca el MxD03. Si el MxD03 falta, no se puede leer o no
    calza con el L1B, se usa la interpolada y el record lo declara en `geo_fuente`: la pasada no se pierde y nadie lee
    la interpolada creyendo que es el MxD03 (A118)."""
    if not ENABLE_MODIS_GEO_MXD03:
        return data["lat"], data["lon"], "interp_5km"
    try:
        if geo_path is None:
            raise FileNotFoundError("sin MxD03")
        lat_m, lon_m = leer_mxd03(geo_path)
    except Exception:
        return data["lat"], data["lon"], "interp_5km_mxd03_ilegible"
    if np.shape(lat_m) != np.shape(data["lat"]) or np.shape(lon_m) != np.shape(data["lon"]):
        return data["lat"], data["lon"], "interp_5km_mxd03_no_calza"
    # float32, como el brazo X de MOD-B (experiments/_s151_mxd03_etiquetas/probe_etiquetas.py::procesar_brazo): el
    # MxD03 guarda float32 y el lector lo sube a float64; volver a float32 es exacto y deja las distancias como se midieron.
    return np.asarray(lat_m, np.float32), np.asarray(lon_m, np.float32), "mxd03"


def crater_cubierto(lat, lon, vent_lat, vent_lon):
    """¿Está el cráter en la imagen?

    POR QUÉ: si el píxel con posición más cercano al cráter está en la primera o última línea o frame del gránulo, o a
    alguno de sus 8 vecinos le falta posición, el cráter puede no estar en la imagen (A61 H1, VA61-01). Una pasada así
    no es una noche observada sin anomalía: es una noche sin dato. Medido en el censo MOD-D (5.465 pasadas, MxD03
    real; experiments/_s165_mxd03_flag/paso0_regla_sin_dato_salida.txt): deja fuera 223 (221 de borde, 2 de relleno),
    ninguna que K publicara; las cubiertas tienen el píxel a 2,6 km o menos del cráter."""
    d = haversine_km(vent_lat, vent_lon, lat, lon)
    if not np.isfinite(d).any():
        return False
    i, j = np.unravel_index(np.nanargmin(d), d.shape)
    n_l, n_f = d.shape
    if i in (0, n_l - 1) or j in (0, n_f - 1):
        return False
    return bool(np.isfinite(lat[i - 1:i + 2, j - 1:j + 2]).all() and np.isfinite(lon[i - 1:i + 2, j - 1:j + 2]).all())


def sin_dato_de_geolocalizacion(lat, lon, vent_lat, vent_lon, geo_fuente):
    """Sólo con la posición del MxD03 (donde el relleno ya es NaN) y con ENABLE_MODIS_CRATER_SIN_DATO encendido. Con la
    interpolada el relleno no es NaN y la regla no puede decir nada."""
    if not (ENABLE_MODIS_CRATER_SIN_DATO and geo_fuente == "mxd03"):
        return False
    return not crater_cubierto(lat, lon, vent_lat, vent_lon)


def dist_de_etiqueta(dist, vent_dist_per_pixel):
    """Distancia de cada píxel con que se escribe su `dist_km` y, por ahí, la etiqueta summit/far.

    POR QUÉ: el cúmulo ya se mide desde el cráter y la etiqueta desde el centro del volcán; en Láscar los dos puntos
    están a 0,68 km y una alerta real queda `far` por eso (A61 H5, A46). Con ENABLE_MODIS_DIST_DESDE_CRATER apagado,
    la de siempre. El anillo de fondo NO cambia: sigue usando `dist` (geometría del ROI, D17)."""
    return vent_dist_per_pixel if ENABLE_MODIS_DIST_DESDE_CRATER else dist


def calculate_vrp(hdf_path: Path, geo_path: Path,
                  volcano_lat: float, volcano_lon: float,
                  radius_km: float = 15.0,
                  vent_lat: float = None, vent_lon: float = None,
                  vent_radius_km: float = 4.0,
                  inner_radius_km: float | None = None,
                  exclude_zones: list = None,
                  active_water_bodies: list = None,
                  lbg_global_compatible: bool = False,
                  local_kernel_bg_compatible: bool = False,
                  al_sin_dato=None) -> dict | None:
    """
    Calculate VRP from MODIS L1B granule.

    geo_path (MxD03): sólo se lee con la vía «código MIROVA» (S164) o con
    ENABLE_MODIS_GEO_MXD03 (S165), los dos apagados; si no, la geolocalización
    es la grilla de 5 km del MOD021KM interpolada (`_interp_geo`).

    Args:
        vent_lat/vent_lon: Optional vent coordinates for weak-signal detection.
            Uses a low threshold (1K) in a tight ROI without ROI p95 filter.
        vent_radius_km: Radius for vent-scale search.
        inner_radius_km: MIROVA-style visual classification radius (S14 D1).
            If None, distance_class is None.
        al_sin_dato: S165 (V165-03). Se llama con un texto cuando la pasada se descarta
            porque el cráter no tiene posición (ENABLE_MODIS_CRATER_SIN_DATO, apagado);
            run_pipeline lo anota como incidencia de cobertura. None: sólo el print.

    Returns dict or None if granule does not cover volcano.
    """
    # S90: set de thresholds día/noche MODIS según elevación solar de la pasada
    # (Coppola 2016a Tabla 1). Con ENABLE_DAYTIME_MODIS=False (operacional) SIEMPRE
    # devuelve noche → idéntico al baseline (y el gate de store.py rechaza el
    # diurno igual). Con el flag ON, las pasadas diurnas usan K1=-0.6/C1=0.02/15σ.
    #
    # Implementación por REBINDING LOCAL (scoping Python): re-asignamos los mismos
    # nombres de las constantes globales a variables locales con el valor día/noche.
    # Así los ~20 call-sites de detección dentro de calculate_vrp (first-pass,
    # second-pass, dual-ROI, vent, Test1) toman el valor correcto SIN editarlos
    # uno por uno (minimiza riesgo de regresión A49). Estas locales NO afectan a
    # _select_thresholds ni a otras funciones (cada una tiene su propio scope).
    _TH = _select_thresholds(
        is_day=_scene_is_day(hdf_path.name, volcano_lat, volcano_lon),
        enable_day=ENABLE_DAYTIME_MODIS,
    )
    NTI_K1_NIGHT = _TH["nti_k1"]                  # noche -0.8 / día -0.6
    N_SIGMA_MIR_SUMMIT = _TH["n_sigma_summit"]    # noche 5 / día 15
    N_SIGMA_MIR_SCENE = _TH["n_sigma_scene"]      # noche 10 / día 15
    DNTI_CONTEXTUAL_C1_SUMMIT = _TH["c1_summit"]  # noche 0.003 / día 0.02
    DNTI_CONTEXTUAL_C1_SCENE = _TH["c1_scene"]    # noche 0.010 / día 0.02
    DNTI_CONTEXTUAL_C1 = _TH["c1_summit"]         # single-ROI: noche 0.003 / día 0.02

    # S164 MOD-D fase 3: vía «código MIROVA» para MODIS (pipeline/mirova_v750_codigo.py, FAMILIAS["MODIS"]). POR QUÉ:
    # el censo MOD-D midió que ver el volcán como lo ve MIROVA (el gránulo interpolado a su grilla de 1 km, su
    # detector, su fondo rellenado con la regla de fillmissing2 de MATLAB y la suma de todos los alertados) se equivoca
    # menos que K contra MIROVA (8 errores contra 49) y acerca la magnitud. Es ese paquete entero, con la
    # geolocalización de 1 km del MxD03 y la banda 22 primaria, no piezas sueltas sobre K. Con el flag APAGADO (guardia K,
    # laboratorio; producción hasta S172) este bloque no corre y el procesador es K. Con el flag encendido, cuando la vía no puede correr
    # (volcán sin grilla de MIROVA, sin MxD03 o con un MxD03 de otra forma) sigue K y el record lo dice en
    # `via_codigo_mirova`, para que nadie lea K creyendo que es la vía (A118). El volcán se reconoce por sus
    # coordenadas de volcanoes.yaml, que run_pipeline ya pasa, como en VIIRS 750 (la firma de calculate_vrp no cambia).
    _via_marca = None
    if ENABLE_MODIS_CODIGO_MIROVA:
        from . import mirova_v750_codigo as _MV
        _fam = _MV.FAMILIAS["MODIS"]
        volcan_nombre = _MV.volcan_por_coordenadas(volcano_lat, volcano_lon)
        if volcan_nombre is None or _MV.grilla_del_volcan(volcan_nombre, paso_m=_fam["paso_m"],
                                                          clave_roi=_fam["clave_roi"]) is None:
            _via_marca = "sin_grilla"
        elif geo_path is None:
            _via_marca = "sin_mxd03"
        else:
            _rad = _MV.leer_radiancia_modis(hdf_path)
            _lat, _lon, _ang = _MV.leer_geo_mxd03(geo_path)
            if np.shape(_lat) != np.shape(_rad["MIR"]):
                _via_marca = "geo_distinta"
            else:
                _rec = _MV.calcular_vrp_granulo(
                    _rad, _lat, _lon, _ang, volcan_nombre,
                    vent_lat if vent_lat is not None else volcano_lat,
                    vent_lon if vent_lon is not None else volcano_lon,
                    inner_radius_km, _sensor_modis(hdf_path.name), familia="MODIS")
                if _rec is None:
                    return None
                _rec.update({"granule": hdf_path.name,
                             "product_version": product_version_from_granule(hdf_path.name),
                             "datetime_utc": _parse_datetime(hdf_path.name)})
                return _rec

    data = read_modis_l1b(hdf_path)

    # F70.2: sustrato geométrico. Con el flag apagado (operacional hoy) esta
    # rama no se ejecuta y el procesador es idéntico al anterior.
    if ENABLE_UTM_REGRID:
        data = _regrid_modis_granule(data, volcano_lat, volcano_lon)

    # S165: con ENABLE_MODIS_GEO_MXD03 apagado devuelve data["lat"], data["lon"] y el procesador es el de siempre. Con
    # ENABLE_UTM_REGRID encendido la grilla remuestreada no calza con el MxD03 y la fuente lo declara.
    lat, lon, geo_fuente = posicion_de_calculo(data, geo_path)
    # S165: una pasada en que el cráter no tiene posición no se escribe (sin dato, no negativo). Mismo `None` que
    # cuando el volcán no está en el gránulo (más abajo): un record con estado obligaría a cambiar las tres vistas.
    _ancla_lat, _ancla_lon = (vent_lat, vent_lon) if vent_lat is not None and vent_lon is not None \
        else (volcano_lat, volcano_lon)
    if sin_dato_de_geolocalizacion(lat, lon, _ancla_lat, _ancla_lon, geo_fuente):
        print(f"  MODIS {hdf_path.name}: crater sin posicion en el granulo (sin dato, no se escribe record)")
        if al_sin_dato is not None:
            al_sin_dato(f"cráter sin posición en el gránulo (borde o relleno del MxD03): {hdf_path.name}")
        return None
    # Per-pixel ground area corrected for off-nadir scan geometry
    pixel_areas = modis_pixel_areas(
        lat.shape, nadir_fixed=ENABLE_NADIR_FIXED_PIXEL_AREA_MODIS
    )
    dist = haversine_km(volcano_lat, volcano_lon, lat, lon)

    # P3.1 S15: per-pixel distance from effective vent for dual-ROI.
    if vent_lat is not None and vent_lon is not None:
        vent_dist_per_pixel = haversine_km(vent_lat, vent_lon, lat, lon)
    else:
        vent_dist_per_pixel = dist
    # S165: distancia con que se escribe el `dist_km` de cada píxel anómalo (y de ahí `hotspot_dist_km`,
    # `final_hotspot_dist_km` y la etiqueta). Apagado, es `dist`. Los otros usos de `dist` se quedan desde el centro
    # a propósito: el anillo de fondo (`bg_mask`, geometría del ROI, D17) y el diagnóstico `diag_t_max_dist_km`, que
    # no decide nada y es comparable con todo el histórico sólo si no cambia de origen. Aguas abajo, store.py también
    # lee esta distancia: el filtro de píxeles (`_filter_pixels_by_distance`) y la geocerca de `hotspot_dist_km`
    # contra radius_km pasan a medir desde el cráter con el flag (verificador S165, V165-01: sobre data/ de marzo a
    # octubre de 2026, 0 píxeles MODIS salen de la cerca y 1 descartado vuelve a entrar, PCC 2026-05-03 07:50).
    dist_etiqueta = dist_de_etiqueta(dist, vent_dist_per_pixel)


    # D18 (S130): la geometria del ROI1. El paper dice CAJA de 5x5 km igual para
    # todos (SP426.5: "the inner region (ROI1) consists of a box (5 x 5 km) centred
    # on the volcano's summit"); nosotros usamos un circulo de radio inner_radius_km
    # que va de 3 a 20 km segun el volcan. Con el flag OFF , el default y lo
    # operacional,  `_roi1_mask` queda en None y rige el circulo de siempre.
    # Se centra en el MISMO punto que la distancia per-pixel de arriba (el vent
    # efectivo), para que la caja y el circulo sean comparables en el A/B.
    _roi1_mask = None
    if ENABLE_ROI1_BOX_PAPER and vent_lat is not None and vent_lon is not None:
        _roi1_mask = roi_mask_bbox(lat, lon, vent_lat, vent_lon, ROI1_BOX_HALF_KM)

    # S15 Tema E: bbox cuadrado (paridad MIROVA KMZ 50x50 km).
    roi_mask = roi_mask_bbox(lat, lon, volcano_lat, volcano_lon, radius_km)
    bg_mask = (dist >= BG_INNER_KM) & (dist <= BG_OUTER_KM)

    if not np.any(roi_mask):
        return None

    # Banda MIR corregida (L21ok de Coppola 2016a). Cuál de las dos manda lo decide
    # ENABLE_MODIS_B22_PRIMARY: OFF = histórico del repo (B21 primaria), ON = el paper
    # (B22 primaria, B21 sólo donde B22 saturó). Ver merge_mir_bands().
    # Trabajamos radiancia (para VRP) y BT (para umbrales/reporte) con la misma regla.
    rad21 = data["band21"]
    rad22 = data["band22"]
    rad_mir = merge_mir_bands(rad21, rad22, ENABLE_MODIS_B22_PRIMARY)

    bt21 = radiance_to_bt(rad21, BAND21_LAMBDA)
    bt22 = radiance_to_bt(rad22, BAND22_LAMBDA)
    bt_mir = merge_mir_bands(bt21, bt22, ENABLE_MODIS_B22_PRIMARY)
    # S157: la λ de la vuelta a radiancia sale de la MISMA regla de origen (ver lambda_mir_por_pixel). Con el
    # flag apagado las dos son BAND21_LAMBDA y todo lo de abajo queda bit a bit como antes.
    _lam_pix = lambda_mir_por_pixel(bt21, bt22, ENABLE_MODIS_B22_PRIMARY, ENABLE_MODIS_MIR_LAMBDA_POR_BANDA)
    _lam_bg = lambda_mir_fondo(ENABLE_MODIS_B22_PRIMARY, ENABLE_MODIS_MIR_LAMBDA_POR_BANDA)

    # F2.8 S73 H3: defensa secundaria. Si por alguna razón un pixel saturado escapó al fix L1B (calibrate() filter
    # dn > 32767), queda sin dato. ⚠️ S219 (F1-306, A113): el tope sale del rango válido del archivo
    # (fuera_del_rango_valido); antes era `bt_mir > BT_SAT_MIR_K_MODIS` (500 K fijo, «Coppola 2025 Cap.11 Table 1»)
    # y borraba la banda 21 válida entre unos 499 y 514,5 K.
    if ENABLE_BT_SAT_SECONDARY_GUARD:
        bt_mir = np.where(fuera_del_rango_valido(rad21, rad22, data.get("rad_techo"), ENABLE_MODIS_B22_PRIMARY),
                          np.nan, bt_mir)

    # E3: TIR Band 31 for NTI. Keep the MIR radiance we'll use for NTI aligned
    # with whichever band provided bt_mir (21 primary, 22 fallback).
    rad31 = data["band31"]
    bt31 = radiance_to_bt(rad31, BAND31_LAMBDA)
    rad_mir_for_nti = merge_mir_bands(rad21, rad22, ENABLE_MODIS_B22_PRIMARY)
    with np.errstate(invalid="ignore", divide="ignore"):
        nti = (rad_mir_for_nti - rad31) / (rad_mir_for_nti + rad31)

    # E2a: exclude cold-cloud contaminated pixels from the background annulus.
    # S46 drift #1b: cuando ENABLE_TEST1_K1_BG_EXCLUDE, además excluir pixels
    # Test 1 K1 active (NTI > -0.8 noche) del bg per Coppola 2016a:352-356.
    bg_cloud_free = bg_mask & ~np.isnan(bt_mir) & (bt_mir > CLOUD_MASK_BT_K)
    t_bg, std_bg, _n_bg = compute_bg_stats(
        bt=bt_mir,
        bg_mask=bg_cloud_free,
        nti=nti,
        nti_k1_threshold=NTI_K1_NIGHT,
        enable_test1_k1_bg_exclude=ENABLE_TEST1_K1_BG_EXCLUDE,
        min_bg_pixels=10,
    )
    if t_bg is None:
        return None
    # E2b': cap the sigma component so orographic heterogeneity in the
    # annulus can't blow up the threshold and mask real vent anomalies.
    sigma_component = min(N_SIGMA * std_bg, MAX_SIGMA_COMPONENT_K)
    threshold = max(ANOMALY_THRESHOLD_K, sigma_component)

    # Additional local-ROI filter: use the ROI's own statistics to avoid
    # topographic false positives (e.g., high-altitude volcanoes with warmer
    # low-altitude terrain in the background annulus).
    # A pixel must exceed BOTH the background threshold AND the ROI p95 threshold.
    #
    # IMPORTANT (session 6, E1 fix): when a vent is known, exclude a safety
    # zone around it from the p95 calculation. Otherwise the vent pixel itself
    # elevates the p95 and the filter "eats its own tail": the vent ends up
    # needing to be ~3 K hotter than itself to clear the local threshold.
    # Empirically (Lascar, 16 MODIS pairs in the 2-10 MW bucket), this caused
    # the pipeline to report n_anomalous_pixels=0 on every single ref, with
    # dT_bg as high as 11.7 K but blocked by `p95 + 3K`. The vent exclusion
    # uses a slightly larger margin than vent_radius_km because the 1 km MODIS
    # pixel footprint can overlap the vent even when its center is outside the
    # vent ROI (an Aqua pass with vent_radius_km=3 may still have the hottest
    # pixel at ~4 km from the vent center due to pixel centering).
    # S23 T18: configurable via profile (era hardcoded 5.0 km).
    P95_VENT_EXCLUSION_KM = P95_VENT_EXCLUSION_MODIS_KM
    roi_bt_full = np.where(roi_mask & ~np.isnan(bt_mir), bt_mir, np.nan)
    if vent_lat is not None and vent_lon is not None:
        vent_dist_for_p95 = haversine_km(vent_lat, vent_lon, lat, lon)
        p95_mask = (roi_mask
                    & ~np.isnan(bt_mir)
                    & (vent_dist_for_p95 > max(vent_radius_km, P95_VENT_EXCLUSION_KM)))
        roi_valid = bt_mir[p95_mask]
    else:
        roi_valid = roi_bt_full[~np.isnan(roi_bt_full)]
    if len(roi_valid) >= 10:
        roi_p95 = float(np.percentile(roi_valid, 95))
        roi_std = float(np.std(roi_valid))
        local_threshold = roi_p95 + max(3.0, 2.0 * roi_std)
        effective_threshold = max(t_bg + threshold, local_threshold)
    else:
        roi_p95 = float("nan")
        local_threshold = float("nan")
        effective_threshold = t_bg + threshold

    # E3: NTI background statistics on the same cloud-masked annulus.
    # We also require band 31 to be valid on those pixels.
    nti_bg_vals = nti[bg_cloud_free & ~np.isnan(nti)]
    if len(nti_bg_vals) >= 10:
        nti_bg = float(np.median(nti_bg_vals))
        nti_std = float(np.std(nti_bg_vals))
    else:
        nti_bg = float("nan")
        nti_std = float("nan")

    # Find all anomalous pixels with their 2D indices.
    # Dual path (Coppola 2015 / MIROVA Test 1, analogous to process_viirs.py NTI):
    #   A) BT path: existing E2-capped local+bg threshold (conservative).
    #   B) NTI path: MIROVA fixed floor K1_NIGHT=-0.8 with a BT sanity margin
    #      so we never trigger on pure noise. This rescues subpixel hotspots
    #      at andean volcanoes where sigma_bg inflates the BT threshold beyond
    #      reach but NTI still responds cleanly to even a 1-2% hot fraction.
    # S26 dual-ROI N·sigma BT (Coppola 2016a Tabla 1): summit 5sigma, scene 10sigma.
    # Cuando flag activo y hay vent + inner_radius, sustituimos el bt_path_hot
    # uniforme por dos thresholds diferenciados. local_threshold sigue aplicando
    # encima como filtro p95 (preserva fix histórico).
    if (ENABLE_DUAL_ROI_BT and inner_radius_km is not None
            and vent_lat is not None and vent_lon is not None):
        bt_path_hot = dual_roi_bt_threshold(
            bt=bt_mir, roi_mask=roi_mask, dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
            t_bg=t_bg, std_bg=std_bg, inner_km=inner_radius_km,
            n_sigma_summit=N_SIGMA_MIR_SUMMIT,
            n_sigma_scene=N_SIGMA_MIR_SCENE,
            anomaly_floor_k=ANOMALY_THRESHOLD_K,
            max_sigma_cap_k=MAX_SIGMA_COMPONENT_K,
        )
        # Aplicar local_threshold p95 si existe (filtro complementario).
        if not np.isnan(local_threshold):
            bt_path_hot = bt_path_hot & (bt_mir > local_threshold)
    else:
        bt_path_hot = roi_mask & ~np.isnan(bt_mir) & (bt_mir > effective_threshold)
    # S40 cleanup paths viejos: desactivar bt_path_hot si flag OFF.
    if not ENABLE_BT_PATH_HOT:
        bt_path_hot = np.zeros_like(bt_path_hot, dtype=bool)
    nti_path_hot = (
        roi_mask
        & ~np.isnan(nti)
        & ~np.isnan(bt_mir)
        & (nti > NTI_K1_NIGHT)
        & (bt_mir > (t_bg + NTI_BT_SANITY_K))
    )

    # S71 D9 Opción A, gate atmosférico path D contextual.
    # Cirrus alto enfría t_bg → infla dNTI/dETI artificialmente. Omitir el
    # firing contextual (legacy path D + first-pass Tests 2&3) cuando
    # t_bg < min_k. Ver experiments/127_path_d_tbg_calibration/.
    _path_d_atm_gate_skip = (
        PATH_D_ATM_GATE_TBG_MIN_K is not None
        and not np.isnan(t_bg)
        and t_bg < PATH_D_ATM_GATE_TBG_MIN_K
    )

    # Path D: dNTI contextual 8-vecinos (P3.2 + P3.1 S15, Coppola 2016a).
    # P3.1 dual-ROI: summit C1=0.003 sensible, scene C1=0.010 estricto.
    n_dnti_ctx_path = 0
    if ENABLE_DNTI_CONTEXTUAL_PATH and not np.isnan(nti_bg) and not _path_d_atm_gate_skip:
        # S72 F2.3: Coppola 2016a SP 426.5 §267-273: path D contextual también
        # debe descartar pixels unsuitable (edge + dETI<-0.1) cuando el flag está
        # ON. Default mantiene comportamiento post-F1.2.a operacional.
        if ENABLE_DNTI_DUAL_ROI and inner_radius_km is not None:
            dnti_ctx_hot = dual_roi_contextual_dnti_hot_mask(
                nti=nti, bt=bt_mir, roi_mask=roi_mask,
                dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
                t_bg=t_bg,
                c1_summit=DNTI_CONTEXTUAL_C1_SUMMIT,
                c1_scene=DNTI_CONTEXTUAL_C1_SCENE,
                inner_km=inner_radius_km,
                bt_sanity_k=NTI_BT_SANITY_K,
                apply_unsuitable_filters=ENABLE_UNSUITABLE_FILTERS_267_273,
            )
        else:
            dnti_ctx_hot = contextual_dnti_hot_mask(
                nti=nti, bt=bt_mir, roi_mask=roi_mask,
                t_bg=t_bg,
                c1=DNTI_CONTEXTUAL_C1,
                bt_sanity_k=NTI_BT_SANITY_K,
                apply_unsuitable_filters=ENABLE_UNSUITABLE_FILTERS_267_273,
            )
        n_dnti_ctx_path = int(np.sum(dnti_ctx_hot))
        # S83 F-S81-A Fase 2 (A-simplificada): gate Path D MODIS intra-radio.
        # Mascarea pixels dnti_ctx fuera del inner_radius_km del KMZ MIROVA.
        # Motivación: 99.5% FPs MODIS Tier A audit S81/S82 son Path D puro lejos
        # del cráter; MIROVA tagged RUTINA 98% → gate intra-ROI no replicado.
        # Default OFF en operacional; ON solo via profile A/B. Ver docs/F_S81_A_*.
        if ENABLE_PATH_D_INTRA_RADIO_GATE:
            dnti_ctx_hot = apply_intra_radio_gate(
                dnti_ctx_hot=dnti_ctx_hot,
                vent_dist_per_pixel=vent_dist_per_pixel,
                inner_radius_km=inner_radius_km,
                enabled=True,
            )
            n_dnti_ctx_path = int(np.sum(dnti_ctx_hot))
    else:
        dnti_ctx_hot = np.zeros_like(bt_path_hot)

    # S29: Path Test 1 integrated-ROI MIR (Coppola 2015 §2.2 Eq.1) en MODIS
    # Banda 21 (3.929 µm). Coppola 2015 fue diseñado ORIGINALMENTE para MODIS
    # L1B. Tras S27 (VIIRS 375m) y S28 (VIIRS 750m M13) confirmaron H_S27_1 con
    # +30pp y +2pp recall, S29 lo extiende a MODIS para rescatar Lascar 77 FNs
    # MODIS donde el primary_cluster cae en Salar de Atacama (~25 km del vent)
    # mientras MIROVA detecta el cráter a 1-2 km. Test 1 con ROI=3km centrado
    # en vent ignora el Salar y rescata el cráter sub-pixel.
    test1_hot = np.zeros_like(bt_path_hot)
    test1_triggered = False
    test1_n_contrib = 0
    test1_k_obs = 0.0
    test1_centroid_lat = None
    test1_centroid_lon = None
    test1_L_bg_local = None
    if (ENABLE_TEST1_PATH
            and vent_lat is not None and vent_lon is not None):
        test1_res = compute_test1_mir(
            bt=bt_mir, lat=lat, lon=lon,
            vent_lat=vent_lat, vent_lon=vent_lon,
            lambda_um=_lam_pix,  # S157: λ por píxel; con el flag apagado es el escalar BAND21_LAMBDA
            roi_km=TEST1_ROI_KM,
            inner_ring_km=TEST1_INNER_RING_KM,
            k_sigma=TEST1_K_SIGMA,
            mir_relative=TEST1_MIR_RELATIVE,
        )
        test1_triggered = test1_res["triggered"]
        test1_k_obs = test1_res["k_sigma_observed"]
        if test1_triggered:
            test1_hot = test1_res["mask_contributing"]
            test1_n_contrib = test1_res["n_contributing"]
            test1_centroid_lat = test1_res.get("centroid_lat")
            test1_centroid_lon = test1_res.get("centroid_lon")
            test1_L_bg_local = test1_res.get("L_bg")

    # S37 H_D8_5: path ETI cuadrático scene-wide (Coppola 2016a SP 426.5).
    # ETI = NTI - NTI_bk donde NTI_bk = a·NTI²_app + b·NTI_app + c es la
    # regresión cuadrática de la escena. Pixels que desvían de la regresión
    # son anómalos. Aplica Tests 2 y 3 (paper líneas 311-315) sobre dNTI y
    # dETI contextuales 8-vecinos. Opcional second-pass que recapture
    # marginales (líneas 347-356).
    eti_path_hot = np.zeros_like(bt_path_hot, dtype=bool)
    n_eti_path = 0
    if (ENABLE_ETI_QUADRATIC_SCENE
            and inner_radius_km is not None
            and vent_lat is not None and vent_lon is not None):
        # NTI_app sintético desde BT_TIR (B31) + λ_MIR (B21 primary, B22 fallback)
        lambda_mir_for_nti_app = BAND21_LAMBDA
        _, nti_app = compute_nti_and_nti_app(
            rad_mir=rad_mir_for_nti,
            bt_tir=bt31,
            lambda_mir_um=lambda_mir_for_nti_app,
            lambda_tir_um=BAND31_LAMBDA,
        )
        # Mask scene-wide válida (ROI completo, cloud-free, finite)
        mask_valid_eti = (
            roi_mask
            & ~np.isnan(nti) & ~np.isnan(nti_app)
            & ~np.isnan(bt_mir) & (bt_mir > CLOUD_MASK_BT_K)
        )
        eti_2d = compute_eti_scene_quadratic(nti, nti_app, mask_valid_eti)

        # A118 (S149): la geometria del ROI1 sale de un solo lugar. Con el flag de la caja
        # apagado `_roi1_mask` es None y esto ES el circulo de siempre; encendido, la caja
        # llega tambien a este pase y no solo al primero (antes el segundo pase la deshacia).
        is_summit = roi1_summit_mask(vent_dist_per_pixel, inner_radius_km, _roi1_mask)
        # First pass: Tests 2 ∧ 3 sin exclusión (active_mask vacío).
        empty_active = np.zeros_like(mask_valid_eti, dtype=bool)
        first_pass_active = second_pass_adjacent(
            nti, eti_2d, empty_active,
            c1_dnti=DNTI_CONTEXTUAL_C1_SUMMIT,
            c1_deti=DNTI_CONTEXTUAL_C1_SUMMIT,
            c2_dnti=C2_DNTI_SUMMIT_NIGHT,
            c2_deti=C2_DETI_SUMMIT_NIGHT,
            is_summit=is_summit,
            c1_dnti_scene=DNTI_CONTEXTUAL_C1_SCENE,
            c1_deti_scene=DNTI_CONTEXTUAL_C1_SCENE,
            c2_dnti_scene=C2_DNTI_SCENE_NIGHT,
            c2_deti_scene=C2_DETI_SCENE_NIGHT,
            conditioned=ENABLE_SECOND_PASS_CONDITIONED,
            use_prose_branch=ENABLE_TESTS_23_PROSE_BRANCH,
        )

        # Second pass: recapture marginales contaminados (opcional).
        if ENABLE_SECOND_PASS_ADJACENT:
            eti_path_hot = second_pass_adjacent(
                nti, eti_2d, first_pass_active,
                c1_dnti=DNTI_CONTEXTUAL_C1_SUMMIT,
                c1_deti=DNTI_CONTEXTUAL_C1_SUMMIT,
                c2_dnti=C2_DNTI_SUMMIT_NIGHT,
                c2_deti=C2_DETI_SUMMIT_NIGHT,
                is_summit=is_summit,
                c1_dnti_scene=DNTI_CONTEXTUAL_C1_SCENE,
                c1_deti_scene=DNTI_CONTEXTUAL_C1_SCENE,
                c2_dnti_scene=C2_DNTI_SCENE_NIGHT,
                c2_deti_scene=C2_DETI_SCENE_NIGHT,
                conditioned=ENABLE_SECOND_PASS_CONDITIONED,
                use_prose_branch=ENABLE_TESTS_23_PROSE_BRANCH,
            )
        else:
            eti_path_hot = first_pass_active

        # Restringir a ROI + sanity BT (no marcar pixels con BT bajo)
        eti_path_hot = (eti_path_hot & roi_mask & ~np.isnan(bt_mir)
                        & (bt_mir > (t_bg + NTI_BT_SANITY_K)))
        n_eti_path = int(np.sum(eti_path_hot))

    hot_mask_2d = combine_hot_paths(
        bt_path_hot=bt_path_hot,
        nti_path_hot=nti_path_hot,
        dnti_ctx_hot=dnti_ctx_hot,
        test1_hot=test1_hot,
        eti_path_hot=eti_path_hot,
        enable_test1_k1_retire_from_hot_mask=ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK,
    )

    # S46 Drift #2+#3, first-pass Tests 2 ∧ 3 (Coppola 2016a SP426.5:316-325).
    # Reemplaza hot_mask_2d con la conjunción AND de Test 2 (dNTI) y Test 3 (dETI),
    # rama OR estadística μ+C2σ + dual-ROI Tabla 2 (summit/scene).
    # Paths legacy se calcularon arriba pero no contribuyen al hot_mask cuando ON.
    n_first_pass = 0
    n_first_pass_summit = 0  # S111 D11, seeds first-pass dentro del inner (gate ancla)
    fp_diag = None
    if (ENABLE_FIRST_PASS_TESTS_2_AND_3
            and inner_radius_km is not None
            and not np.isnan(t_bg)
            and not _path_d_atm_gate_skip):
        # NTI_app necesario; lo computamos si no se generó antes (ETI quadratic OFF)
        _, nti_app_fp = compute_nti_and_nti_app(
            rad_mir=rad_mir_for_nti,
            bt_tir=bt31,
            lambda_mir_um=BAND21_LAMBDA,
            lambda_tir_um=BAND31_LAMBDA,
        )
        # S46 Ronda 2: C1/C2 summit override si profile lo provee (default Tabla 1).
        _c1_sum = C1_SUMMIT_OVERRIDE if C1_SUMMIT_OVERRIDE is not None else DNTI_CONTEXTUAL_C1_SUMMIT
        _c2_sum = C2_SUMMIT_OVERRIDE if C2_SUMMIT_OVERRIDE is not None else C2_DNTI_SUMMIT_NIGHT
        _c2_det_sum = C2_SUMMIT_OVERRIDE if C2_SUMMIT_OVERRIDE is not None else C2_DETI_SUMMIT_NIGHT
        # S72 F1.2: pasar Test 1 K1 mask como unsuitable bg si flag retire ON
        # (Coppola 2016a SP 426.5 §298-300). Si flag OFF mantiene legacy bg.
        _test1_mask_for_fp = (
            nti_path_hot if ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK else None
        )
        # S72 F2.3: floors §267-273 controlables vía flag. ON (default post-
        # F1.2.a): -0.1. OFF: -inf (sin filtrado dNTI/dETI). Edge filter
        # siempre activo dentro de build_unsuitable_mask, pero §267-273
        # off-able vía floors para A/B test1_retire_only.
        _unsuit_dnti = -0.1 if ENABLE_UNSUITABLE_FILTERS_267_273 else -np.inf
        _unsuit_deti = -0.1 if ENABLE_UNSUITABLE_FILTERS_267_273 else -np.inf
        fp_hot, fp_diag = first_pass_tests_2_and_3(
            nti=nti, nti_app=nti_app_fp, bt=bt_mir,
            roi_mask=roi_mask, dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
            t_bg=t_bg, bt_sanity_k=NTI_BT_SANITY_K,
            c1_dnti_summit=_c1_sum,
            c1_deti_summit=_c1_sum,
            c2_dnti_summit=_c2_sum,
            c2_deti_summit=_c2_det_sum,
            inner_km=inner_radius_km,
            c1_dnti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                           if ENABLE_DUAL_ROI_FIRST_PASS else None),
            c1_deti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                           if ENABLE_DUAL_ROI_FIRST_PASS else None),
            c2_dnti_scene=(C2_DNTI_SCENE_NIGHT
                           if ENABLE_DUAL_ROI_FIRST_PASS else None),
            c2_deti_scene=(C2_DETI_SCENE_NIGHT
                           if ENABLE_DUAL_ROI_FIRST_PASS else None),
            test1_mask=_test1_mask_for_fp,
            unsuitable_dnti_floor=_unsuit_dnti,
            unsuitable_deti_floor=_unsuit_deti,
            use_prose_branch=ENABLE_TESTS_23_PROSE_BRANCH,
        )
        hot_mask_2d = fp_hot
        n_first_pass = fp_diag["n_first_pass_pixels"]
        # S111 D11: señal-summit propia: píxeles del FIRST-PASS (Tests 2&3) dentro
        # del inner_radius, ANTES del second_pass_adjacent. Excluye la recaptura que
        # el gate S85 preserva (A55): ese cluster near-crater es artefacto topográfico
        # (valle NdC). El ancla honesta MODIS solo promueve a summit si esto es >0.
        # Deliberado (A73): se mide sobre fp_hot CRUDO (pre dual_roi_final_filter y
        # pre co-validación path-D) = la señal de DETECCIÓN genuina del first-pass, no
        # el hot_mask contaminado por la recaptura. Efecto: el gate puede ser
        # ligeramente MÁS permisivo (un fp_hot summit que un filtro posterior elimine
        # igual abre el ancla), nunca menos, borde inocuo (señal real débil), jamás
        # apaga una cura. CAVEAT: n_first_pass_summit también queda 0 si el first-pass
        # NO corrió (ENABLE_FIRST_PASS_TESTS_2_AND_3 OFF o _path_d_atm_gate_skip). NO
        # combinar el gate del ancla con path_d_atm_gate sin re-validar el régimen
        # cirrus (D9/A23): ahí el gate bloquearía el ancla aunque hubiera señal real.
        n_first_pass_summit = int(np.sum(fp_hot & (vent_dist_per_pixel <= inner_radius_km)))

    # S46 Task 5 Drift #4, second_pass_adjacent recapture (paper SP426.5:347-356).
    # Tras el first-pass, recompute dNTI/dETI excluyendo active pixels del 8-vecino
    # mean → recaptura pixels marginales adyacentes que el first-pass perdió por
    # contaminación de vecinos. Sólo opera cuando first-pass Tests 2 ∧ 3 ya corrió
    # (necesitamos hot_mask_2d = fp_hot del bloque anterior y eti reusable del diag).
    n_second_pass_recapture = 0
    if (ENABLE_SECOND_PASS_ADJACENT
            and ENABLE_FIRST_PASS_TESTS_2_AND_3
            and fp_diag is not None
            and inner_radius_km is not None
            and not np.isnan(t_bg)):
        eti_for_second_pass = fp_diag.get("eti")
        if eti_for_second_pass is not None:
            # A118 (S149): la geometria del ROI1 sale de un solo lugar. Con el flag de la caja
            # apagado `_roi1_mask` es None y esto ES el circulo de siempre; encendido, la caja
            # llega tambien a este pase y no solo al primero (antes el segundo pase la deshacia).
            is_summit_mask = roi1_summit_mask(vent_dist_per_pixel, inner_radius_km, _roi1_mask)
            final_active_mask = second_pass_adjacent(
                nti=nti, eti=eti_for_second_pass,
                active_mask=hot_mask_2d,
                c1_dnti=_c1_sum,
                c1_deti=_c1_sum,
                c2_dnti=_c2_sum,
                c2_deti=_c2_det_sum,
                is_summit=(is_summit_mask if ENABLE_DUAL_ROI_SECOND_PASS
                           else None),
                c1_dnti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                               if ENABLE_DUAL_ROI_SECOND_PASS else None),
                c1_deti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                               if ENABLE_DUAL_ROI_SECOND_PASS else None),
                c2_dnti_scene=(C2_DNTI_SCENE_NIGHT
                               if ENABLE_DUAL_ROI_SECOND_PASS else None),
                c2_deti_scene=(C2_DETI_SCENE_NIGHT
                               if ENABLE_DUAL_ROI_SECOND_PASS else None),
                conditioned=ENABLE_SECOND_PASS_CONDITIONED,
                use_prose_branch=ENABLE_TESTS_23_PROSE_BRANCH,
            )
            # S85 F-S81-B': gate intra-radio sobre pixels NUEVOS del second
            # pass. Default OFF; ON via profile A/B. Solo afecta pixels nuevos
            # recapturados; first pass intacto. Ver docs/F_S81_B_PRIME_SECOND_PASS_GATE.md.
            if ENABLE_SECOND_PASS_INTRA_RADIO_GATE:
                final_active_mask = apply_second_pass_intra_radio_gate(
                    first_pass_mask=hot_mask_2d,
                    final_active_mask=final_active_mask,
                    vent_dist_per_pixel=vent_dist_per_pixel,
                    inner_radius_km=inner_radius_km,
                    enabled=True,
                )
            n_second_pass_recapture = int(np.sum(final_active_mask & ~hot_mask_2d))
            hot_mask_2d = final_active_mask

    # S33 Driver B Phase 2, filtro dual-ROI 5σ summit / 10σ scene a la mask
    # final combinada (Coppola 2016a Tabla 1). Ver explicación en process_viirs.py.
    if (ENABLE_FINAL_PIXEL_FILTER and inner_radius_km is not None
            and not np.isnan(t_bg) and not np.isnan(std_bg)):
        final_thr_mask = dual_roi_bt_threshold(
            bt=bt_mir,
            roi_mask=np.ones_like(bt_mir, dtype=bool),
            dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
            t_bg=t_bg, std_bg=std_bg,
            inner_km=inner_radius_km,
            n_sigma_summit=N_SIGMA_MIR_SUMMIT,
            n_sigma_scene=N_SIGMA_MIR_SCENE,
            anomaly_floor_k=ANOMALY_THRESHOLD_K,
            max_sigma_cap_k=MAX_SIGMA_COMPONENT_K,
        )
        hot_mask_2d = hot_mask_2d & final_thr_mask

    # S71 D9 Opción B, co-validación path D contextual. Cuando ON, el firing
    # contextual (first_pass / dnti_ctx / Test 1) solo cuenta si BT path O NTI
    # path también dispararon. Si los paths "duros" no vieron nada, descartar
    # la contribución contextual (probable cirrus FP).
    if PATH_D_REQUIRES_COVALIDATION:
        _ctx_only = (not np.any(bt_path_hot)) and (not np.any(nti_path_hot))
        if _ctx_only:
            hot_mask_2d = np.zeros_like(hot_mask_2d)

    # S16 P3.6: filtrar exclude_zones.
    # S27 T3: guard ENABLE_EXCLUDE_ZONES, en _mirova_literal queda en False
    # (parche no documentado en papers MIROVA).
    exclude_zones, active_water_bodies = guard_exclude_zones(
        exclude_zones, active_water_bodies, enabled=ENABLE_EXCLUDE_ZONES)
    n_excluded_water = 0
    if exclude_zones:
        hot_mask_2d, n_excluded_water = filter_hot_mask(
            hot_mask_2d, lat, lon, exclude_zones, active_water_bodies)
    hot_rows, hot_cols = np.where(hot_mask_2d)
    n_anomalous = len(hot_rows)
    n_bt_path = int(np.sum(bt_path_hot))
    n_nti_path = int(np.sum(nti_path_hot))

    # S71 D9 Opción C, predicado para cap magnitud path D contextual-only.
    # Activo cuando el firing es solo contextual (BT/NTI duros = 0) AND t_bg
    # por debajo del umbral cirrus. Se aplica en cada sitio donde
    # primary_cluster se asigna (eruption inicial + Test 1 recompute).
    _path_d_cap_active = (
        PATH_D_ONLY_CAP_MW is not None
        and PATH_D_ONLY_CAP_TBG_MAX_K is not None
        and not np.isnan(t_bg)
        and n_bt_path == 0
        and n_nti_path == 0
        and t_bg < PATH_D_ONLY_CAP_TBG_MAX_K
    )

    # S27 cluster aggregation se mueve abajo (post per_pixel_vrp_mw)
    # para incluir vrp_mw del cluster contiguo principal.
    n_hotspots_clustered = 0
    primary_cluster = None
    ctx_cluster_anchor = None  # S106 ancla honesta (snapshot cluster contextual)

    vrp_mw = 0.0
    hotspot_lat = None
    hotspot_lon = None
    hotspot_dist_km = None
    anomaly_pixels = []
    diag_L_bg_local = None  # S140 T7: sólo si actúa el kernel local

    if n_anomalous > 0:
        # Wooster MIR radiance method (Coppola 2015, Eq.7)
        # Use L_bg derived from BT median (not direct radiance median) to avoid
        # inconsistency when background annulus has heterogeneous terrain/clouds.
        # Planck is nonlinear: median(radiance) != radiance(median(BT)).
        L_bg_global = float(C1 / (_lam_bg ** 5 * (np.exp(C2 / (_lam_bg * t_bg)) - 1)))

        hotpix_bt = bt_mir[hot_rows, hot_cols]
        # Convert hot pixel BT to radiance for consistent VRP calculation
        hotpix_lam = lambda_en(_lam_pix, hot_rows, hot_cols)  # S157: λ de la banda de origen de cada píxel
        hotpix_rad = C1 / (hotpix_lam ** 5 * (np.exp(C2 / (hotpix_lam * hotpix_bt)) - 1))
        # Per-pixel area accounts for scan-angle elongation
        hotpix_area = pixel_areas[hot_rows, hot_cols]

        # S58: Coppola 2024 L1129 literal: "T_bk is retrieved from the pixels
        # adjacent to the hot one". Cuando ENABLE_LOCAL_KERNEL_BG ON, calcular
        # L_bg per-pixel desde kernel 3x3 alrededor de cada hot pixel (excluye
        # otros hot + NaNs). Fallback al L_bg_global derivado del ring 5-25km
        # cuando todos los vecinos son NaN. Paridad con VIIRS (process_viirs.py
        # ~791-802).
        # S59 H_S58_PER_VOL: combinar con field local_kernel_bg_compatible per-vol.
        # Solo aplica si AMBOS true. Audit S58 mostro que Tupungatito tiene ring
        # FRIO (glaciar) y kernel local empeoraria. Candidatos opt-in: Villarrica,
        # Copahue, Planchon, Llaima.
        if ENABLE_LOCAL_KERNEL_BG and local_kernel_bg_compatible:
            t_bk_local = compute_local_background(
                bt_mir, list(hot_rows), list(hot_cols), kernel_size=3
            )
            t_bk_arr = np.array(t_bk_local, dtype=np.float64)
            # Fallback a t_bg global cuando local es NaN
            if t_bg is not None and not np.isnan(t_bg):
                t_bk_arr = np.where(np.isnan(t_bk_arr), t_bg, t_bk_arr)
            L_bg = C1 / (_lam_bg ** 5 * (np.exp(C2 / (_lam_bg * t_bk_arr)) - 1))
            diag_L_bg_local = redondear_diag(float(np.nanmedian(L_bg)))  # S140 T7: fondo local que se resta
        else:
            L_bg = L_bg_global

        # S26: clip ΔL ≥ 0, Wooster requiere excess radiancia positivo.
        # Pixels marcados hot por Path D dNTI o Test 1 pueden tener BT < t_bg
        # global (vs L_bg local). Sin clip, VRP_MIR sale negativo y rompe sumas.
        delta_L = np.maximum(hotpix_rad - L_bg, 0.0)
        per_pixel_vrp_mw = hotpix_area * WOOSTER_COEFF * delta_L / 1e6
        vrp_mw = float(np.nansum(per_pixel_vrp_mw))
        # F50/S77 fix Opción A: aplicar cap D9 también a vrp_mw scene-wide.
        # Antes solo se aplicaba al primary_cluster (líneas 802 + 1017). En
        # cirrus extendido la suma scene-wide alcanzaba 80-510 MW mientras
        # el cluster era 0.6-5 MW. 715 records afectados pre-fix. Ver doc
        # F50_MODIS_07_25_AUDIT_S77.md. Helper compartida con VIIRS.
        vrp_mw = apply_d9_scene_cap(vrp_mw, _path_d_cap_active, PATH_D_ONLY_CAP_MW)

        # Build list of TOP-100 anomalous pixels sorted by VRP (descending).
        # S26: cap a 100 para evitar bloat JSON (>100MB GitHub limit). Records
        # eruptivos típicamente tienen 1000-4000 pixels detectados; los top 100
        # capturan >95% de la señal VRP y son suficientes para visualización
        # frontend. n_anomalous_pixels conserva el count total.
        # S151 1.22: desempate explícito por (fila, columna). Con BT cuantizada, área fija y
        # fondo escalar hay empates EXACTOS de VRP, y el argsort por defecto los ordenaba
        # distinto según la CPU del runner: otro hotspot (primer elemento) y otro top-100
        # con el mismo commit. Ver pipeline/anomaly_pixels.py::orden_vrp_descendente.
        sorted_indices = orden_vrp_descendente(per_pixel_vrp_mw, hot_rows, hot_cols)[:100]
        for idx in sorted_indices:
            r, c = int(hot_rows[idx]), int(hot_cols[idx])
            anomaly_pixels.append({
                "lat": round(float(lat[r, c]), 5),
                "lon": round(float(lon[r, c]), 5),
                "dist_km": round(float(dist_etiqueta[r, c]), 2),
                "bt_k": round(float(hotpix_bt[idx]), 2),
                "vrp_mw": round(float(per_pixel_vrp_mw[idx]), 4),
            })

        # Primary hotspot = highest VRP pixel
        hotspot_lat = anomaly_pixels[0]["lat"]
        hotspot_lon = anomaly_pixels[0]["lon"]
        hotspot_dist_km = anomaly_pixels[0]["dist_km"]

        # S27: cluster aggregation alineado con MIROVA n_hotspots (Coppola 2016a).
        # MIROVA reporta VRP del cluster contiguo principal (~1km connectivity),
        # NO la suma indistinta de todos los pixels. Construimos un mapa 2D de
        # VRPs por pixel y agrupamos por componentes conexos 8-vecinos.
        # Cierre divergencia D1 (docs/MIROVA_DIVERGENCES.md).
        vrp_per_pixel_2d = np.zeros_like(hot_mask_2d, dtype=float)
        vrp_per_pixel_2d[hot_rows, hot_cols] = per_pixel_vrp_mw
        _vlat = vent_lat if vent_lat is not None else volcano_lat
        _vlon = vent_lon if vent_lon is not None else volcano_lon
        # S38 D8 fix: cluster selection vent-anchored vs vrp_max.
        _cluster_strategy = ("vent_anchored" if (ENABLE_VENT_ANCHORED_CLUSTERING
                                                  and inner_radius_km is not None)
                              else "vrp_max")
        _cluster_inner = inner_radius_km if _cluster_strategy == "vent_anchored" else None
        _clusters = cluster_hotspots(
            hot_mask_2d, lat, lon, _vlat, _vlon,
            vrp_per_pixel=vrp_per_pixel_2d,
            strategy=_cluster_strategy,
            inner_radius_km=_cluster_inner,
        )
        n_hotspots_clustered = len(_clusters)
        if _clusters:
            _c = _clusters[0]
            _vrp_c = float(_c["vrp_mw"])
            # S107 §2 (D12 destape), fondo LOCAL de magnitud Eq.6: recomputar el
            # VRP del cluster PRIMARIO con la corona del cluster CONTIGUO en vez del
            # anillo regional 5-25km. Desinfla los blobs warm-scene (corona tibia →
            # ΔL≈0) y preserva lava real (corona fría → ΔL grande). Flag-OFF default
            # (A45). Si la corona degrada (<min_corona válidos) → conserva el VRP
            # regional (fallback explícito, no silencioso). Va ANTES del cap D9.
            # S127: el fondo es propiedad de la MEDICIÓN, no del total: si la corona
            # aplica, los VRP por píxel del anillo regional quedan obsoletos y todo lo
            # que venga después (focal, single-pixel mode) tiene que leer los nuevos.
            # Sin esto la corona era un no-op silencioso en MODIS: `cluster_focal_vrp_mw`
            # -que acá está ENCENDIDO- recomputa `_vrp_c` desde `vrp_per_pixel_2d` y
            # pisaba el recompute al 100 %, sin dejar rastro en el record. Es la misma
            # falla que en VIIRS375 (allá vía single-pixel mode, 1.164 de 1.179 records),
            # y estaba latente acá sólo porque el flag de la corona está OFF.
            _vrp_pp_eff = vrp_per_pixel_2d
            _corona_degraded = None
            if ENABLE_LOCAL_CLUSTER_MAGNITUDE:
                _t_bk_corona, _corona_degraded = cluster_corona_background(
                    bt_mir, _c["pixel_indices"], hot_mask_2d,
                    mode=LOCAL_CLUSTER_MAG_MODE,
                    ring_px=LOCAL_CLUSTER_MAG_RING_PX,
                    min_corona=LOCAL_CLUSTER_MAG_MIN_CORONA,
                )
                if not _corona_degraded:
                    _corona_pix = cluster_vrp_per_pixel_with_bg(
                        bt_mir, pixel_areas, _c["pixel_indices"],
                        _t_bk_corona, WOOSTER_COEFF, _lam_bg,
                        lambda_grid=_lam_pix if np.ndim(_lam_pix) else None,  # S157: λ por píxel, fondo con la primaria
                    )
                    _vrp_c = sum_cluster_vrp(_corona_pix)
                    _vrp_pp_eff = vrp_per_pixel_2d.copy()
                    for _k, (_i, _j) in enumerate(_c["pixel_indices"]):
                        _vrp_pp_eff[_i, _j] = _corona_pix[_k]
            # S109 §1, magnitud NÚCLEO FOCAL/CONTEXTUAL: recomputar pc.vrp_mw sumando
            # SOLO los píxeles del cluster contextualmente anómalos (dnti_ctx ∪ {máximo}).
            # Corta el campo difuso topográfico (A69/D11, ~10K sobre fondo frío) que
            # MIROVA ignora ("insensitive to diffuse heat") y conserva el foco discreto
            # (cráter activo / lava / incendio). Solo magnitud, posición y detección
            # intactas (recompute post-selección). Flag-OFF default (A45). NO es
            # fondo-local (no toca L_bg). Va ANTES del cap D9.
            _focal_degraded = None
            if ENABLE_FOCAL_CLUSTER_MAGNITUDE:
                _vrp_c, _focal_n, _focal_degraded = cluster_focal_vrp_mw(
                    _c["pixel_indices"], _vrp_pp_eff, dnti_ctx_hot,
                    keep_peak=FOCAL_CLUSTER_KEEP_PEAK,
                )
            # S71 D9 Opción C, cap si firing contextual-only en cirrus.
            _d9_capped = False
            if _path_d_cap_active and _vrp_c > PATH_D_ONLY_CAP_MW:
                _vrp_c = PATH_D_ONLY_CAP_MW
                _d9_capped = True
            primary_cluster = {
                "n_pixels": _c["n_pixels"],
                "vrp_mw": round(_vrp_c, 3),
                "centroid_lat": round(_c["centroid_lat"], 5),
                "centroid_lon": round(_c["centroid_lon"], 5),
                "centroid_dist_km": round(_c["centroid_dist_km"], 3),
            }
            if _d9_capped:
                primary_cluster["d9_capped"] = True
            if _corona_degraded is not None:
                primary_cluster["corona_degraded"] = bool(_corona_degraded)
            if _focal_degraded is not None:
                primary_cluster["focal_magnitude"] = True
                primary_cluster["focal_degraded"] = bool(_focal_degraded)
            # F52-B S77 (A45): single-pixel mode régimen sub-MW.
            # S127: desde el fondo EFECTIVO (corona si aplicó), no el regional.
            _pix_vrps = [float(_vrp_pp_eff[_i, _j])
                         for (_i, _j) in _c["pixel_indices"]]
            primary_cluster = apply_single_pixel_mode(
                primary_cluster, _pix_vrps,
                enabled=ENABLE_SINGLE_PIXEL_SUB_MW_MODE,
                threshold_mw=SUB_MW_REGIME_THRESHOLD_MW,
                max_pixels=SINGLE_PIXEL_MAX_CLUSTER_PIXELS,
            )
            # S106 ancla honesta: snapshot del cluster CONTEXTUAL (con
            # first-pass ON el hot_mask no incluye píxeles Test1; el recompute
            # S30 pisa primary_cluster más abajo para src=test1). Espejo del
            # patrón process_viirs.py.
            if ENABLE_HONEST_ANCHOR_MODIS and primary_cluster is not None:
                ctx_cluster_anchor = dict(primary_cluster)

    valid_roi = roi_bt_full[~np.isnan(roi_bt_full)]
    t_max = float(np.max(valid_roi)) if len(valid_roi) else float("nan")

    # E3 diag: max NTI inside the ROI
    roi_nti = np.where(roi_mask & ~np.isnan(nti), nti, np.nan)
    nti_max = float(np.nanmax(roi_nti)) if np.any(~np.isnan(roi_nti)) else float("nan")

    # Diagnostic (session 6): location of the hottest pixel in the ROI.
    # Useful when n_anomalous_pixels=0 to understand whether the hottest
    # pixel was inside or outside the vent_radius.
    t_max_dist_km_diag = float("nan")
    if len(valid_roi) > 0:
        flat_idx_max = np.nanargmax(roi_bt_full)
        r_max, c_max = np.unravel_index(flat_idx_max, roi_bt_full.shape)
        t_max_dist_km_diag = float(dist[r_max, c_max])

    # --- Vent-scale detection (weak fumarolic signals) ---
    # Same approach as VIIRS 375m: tight ROI around known vent, low threshold,
    # no ROI p95 filter. Uses the regional background (t_bg) already computed.
    # Session 10 (RF1 fix): gated by ENABLE_VENT_PATH_MODIS. In mirova_equivalent
    # this is False: MODIS 1km pixel produces too many vent-only FPs (21% vs 9%
    # in VIIRS). The eruption-path still runs; only the permissive vent-scale is off.
    vrp_vent_mw = 0.0
    n_vent_pixels = 0
    vent_hotspot_lat = None
    vent_hotspot_lon = None
    vent_hotspot_dist_km = None
    if ENABLE_VENT_PATH_MODIS and vent_lat is not None and vent_lon is not None and not np.isnan(t_bg):
        vent_dist = haversine_km(vent_lat, vent_lon, lat, lon)
        vent_roi_mask = vent_dist <= vent_radius_km
        if np.any(vent_roi_mask):
            vent_bt = np.where(vent_roi_mask & ~np.isnan(bt_mir), bt_mir, np.nan)
            if np.any(~np.isnan(vent_bt)):
                flat_idx = np.nanargmax(vent_bt)
                r_vent, c_vent = np.unravel_index(flat_idx, vent_bt.shape)
                t_max_vent = float(vent_bt[r_vent, c_vent])
                # Session 12: MODIS uses its own higher threshold (2.5K in experimental)
                # to compensate for 1km pixel dilution (SNR 2.5× vs VIIRS 4-5×).
                # Fix F1: also apply sigma gating (same as VIIRS).
                # Fix F1b: cap the sigma contribution (MAX_VENT_SIGMA_CONTRIB_K).
                sigma_contrib = min(N_SIGMA_VENT * std_bg, MAX_VENT_SIGMA_CONTRIB_K)
                modis_vent_thresh = max(MODIS_VENT_THRESHOLD_K, sigma_contrib)
                if t_max_vent > (t_bg + modis_vent_thresh):
                    _lv = float(lambda_en(_lam_pix, r_vent, c_vent))  # S157
                    L_vent = float(C1 / (_lv ** 5 * (np.exp(C2 / (_lv * t_max_vent)) - 1)))
                    L_bg_vent = float(C1 / (_lam_bg ** 5 * (np.exp(C2 / (_lam_bg * t_bg)) - 1)))
                    vent_area = float(pixel_areas[r_vent, c_vent])
                    vrp_vent_mw = float(vent_area * WOOSTER_COEFF * (L_vent - L_bg_vent)) / 1e6
                    # S12 E4: count hot pixels + floor check
                    vent_hot_mask = vent_bt > (t_bg + modis_vent_thresh)
                    n_hot_in_vent = int(np.sum(vent_hot_mask))
                    if vrp_vent_mw >= MODIS_VENT_VRP_FLOOR_MW and n_hot_in_vent >= MIN_VENT_PIXELS:
                        n_vent_pixels = n_hot_in_vent
                        vent_hotspot_lat = float(lat[r_vent, c_vent])
                        vent_hotspot_lon = float(lon[r_vent, c_vent])
                        vent_hotspot_dist_km = float(haversine_km(vent_lat, vent_lon, vent_hotspot_lat, vent_hotspot_lon))
                    else:
                        vrp_vent_mw = 0.0

    # --- Schema unification (S14 D6) ---
    # S30: portar Regla D Test 1-priority desde process_viirs.py.
    # Cuando eruption-path detecta lejos (Salar Atacama caso Lascar MODIS) Y
    # Test 1 detecta señal sub-pixel summit (cráter), Test 1 GANA. Sin este
    # fix los 63 FNs MODIS Lascar quedaban "far" porque el primary_cluster
    # caía en el Salar a 19-27km.
    test1_hotspot_dist_km = None
    if (test1_triggered and test1_centroid_lat is not None
            and vent_lat is not None and vent_lon is not None):
        from .scan_geometry import haversine_km as _hav
        _d = _hav(vent_lat, vent_lon, np.array([test1_centroid_lat]),
                  np.array([test1_centroid_lon]))
        test1_hotspot_dist_km = float(_d[0]) if hasattr(_d, '__len__') else float(_d)

    test1_summit_hit = (test1_triggered and inner_radius_km is not None
                        and test1_hotspot_dist_km is not None
                        and test1_hotspot_dist_km <= inner_radius_km)
    eruption_far = (hotspot_dist_km is not None and inner_radius_km is not None
                    and hotspot_dist_km > inner_radius_km)

    # S44 fix: si Test 1 es la única fuente (ver process_viirs.py para detalle).
    only_test1_source = (
        test1_triggered and test1_centroid_lat is not None
        and (n_bt_path or 0) == 0
        and (n_nti_path or 0) == 0
        and (n_dnti_ctx_path or 0) == 0
        and (n_eti_path or 0) == 0
    )

    if hotspot_lat is not None and hotspot_lon is not None:
        if test1_summit_hit and eruption_far:
            # Regla D Test 1-priority: eruption far + Test 1 summit → Test 1 gana.
            final_hotspot_lat = test1_centroid_lat
            final_hotspot_lon = test1_centroid_lon
            final_hotspot_dist_km = test1_hotspot_dist_km
            final_hotspot_source = "test1"
        elif only_test1_source:
            # S44 fix Tupungatito FN: Test 1 única fuente.
            final_hotspot_lat = test1_centroid_lat
            final_hotspot_lon = test1_centroid_lon
            final_hotspot_dist_km = test1_hotspot_dist_km
            final_hotspot_source = "test1"
        else:
            final_hotspot_lat = hotspot_lat
            final_hotspot_lon = hotspot_lon
            final_hotspot_dist_km = hotspot_dist_km
            final_hotspot_source = "eruption"
    elif test1_summit_hit:
        # No hay eruption pero Test 1 detectó summit.
        final_hotspot_lat = test1_centroid_lat
        final_hotspot_lon = test1_centroid_lon
        final_hotspot_dist_km = test1_hotspot_dist_km
        final_hotspot_source = "test1"
    elif vent_hotspot_lat is not None and vent_hotspot_lon is not None:
        final_hotspot_lat = vent_hotspot_lat
        final_hotspot_lon = vent_hotspot_lon
        final_hotspot_dist_km = vent_hotspot_dist_km
        final_hotspot_source = "vent"
    else:
        final_hotspot_lat = None
        final_hotspot_lon = None
        final_hotspot_dist_km = None
        final_hotspot_source = None

    distance_class = derivar_distance_class(
        final_hotspot_dist_km, (primary_cluster or {}).get("centroid_dist_km"),
        inner_radius_km, ENABLE_MODIS_DISTANCE_CLASS_FROM_CLUSTER)

    # S30: VRP recompute cuando final_hotspot_source='test1', replica fix
    # S26 D de process_viirs.py. Sin esto vrp_mw queda como suma del cluster
    # eruption far (Salar) o 0. Recomputamos VRP usando SOLO pixels Test 1
    # con L_bg LOCAL del ring 1-3km del cráter (no global del ROI 25km).
    # S32 P2 Driver B: Test 1 pixel-level filter (Coppola 2016a Tabla 1).
    # Ver explicación en process_viirs.py. Default OFF.
    test1_hot_filtered = test1_hot
    if (ENABLE_TEST1_PIXEL_FILTER and final_hotspot_source == "test1"
            and inner_radius_km is not None
            and not np.isnan(t_bg) and not np.isnan(std_bg)):
        pixel_thr_mask = dual_roi_bt_threshold(
            bt=bt_mir,
            roi_mask=np.ones_like(bt_mir, dtype=bool),
            dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
            t_bg=t_bg, std_bg=std_bg,
            inner_km=inner_radius_km,
            n_sigma_summit=N_SIGMA_MIR_SUMMIT,
            n_sigma_scene=N_SIGMA_MIR_SCENE,
            anomaly_floor_k=ANOMALY_THRESHOLD_K,
            max_sigma_cap_k=MAX_SIGMA_COMPONENT_K,
        )
        test1_hot_filtered = test1_hot & pixel_thr_mask

    # S33 D4 fix: effective L_bg para Test 1 VRP (ver process_viirs.py).
    # S39 D4 per-volcano: combinar profile flag (ENABLE_TEST1_LBG_GLOBAL) con
    # field per-volcán (lbg_global_compatible), solo aplica si AMBOS son true.
    # Esto evita regresión Tupungatito glaciar (donde global > local empeora
    # ΔL) y permite el fix donde ring 1-3km está caliente (Lascar cráter
    # permanente, Lastarria fumarolas).
    if ENABLE_TEST1_LBG_GLOBAL and lbg_global_compatible and not np.isnan(t_bg):
        # MODIS Banda 21: Planck 3.929 µm
        effective_L_bg = float(C1 / (_lam_bg ** 5 * (np.exp(C2 / (_lam_bg * t_bg)) - 1)))
    else:
        effective_L_bg = test1_L_bg_local

    if (final_hotspot_source == "test1" and test1_n_contrib > 0
            and effective_L_bg is not None
            and not np.isnan(effective_L_bg)):
        t1_rows, t1_cols = np.where(test1_hot_filtered)
        if len(t1_rows) > 0:
            t1_bt = bt_mir[t1_rows, t1_cols]
            t1_lam = lambda_en(_lam_pix, t1_rows, t1_cols)  # S157
            t1_rad = C1 / (t1_lam ** 5 * (np.exp(C2 / (t1_lam * t1_bt)) - 1))
            t1_delta_L = np.maximum(t1_rad - effective_L_bg, 0.0)
            t1_area = pixel_areas[t1_rows, t1_cols]
            t1_vrp = t1_area * WOOSTER_COEFF * t1_delta_L / 1e6
            vrp_mw = float(np.sum(t1_vrp))

    # S31+ fix magnitud: cluster_hotspots (8-conn pixel-vecindad scipy.label)
    # ver explicación en process_viirs.py.
    if (final_hotspot_source == "test1" and test1_n_contrib > 0
            and effective_L_bg is not None
            and not np.isnan(effective_L_bg)):
        t1_vrp_2d = np.zeros_like(bt_mir, dtype=np.float64)
        t1_rows, t1_cols = np.where(test1_hot_filtered)
        if len(t1_rows) > 0:
            t1_bt = bt_mir[t1_rows, t1_cols]
            t1_lam = lambda_en(_lam_pix, t1_rows, t1_cols)  # S157
            t1_rad = C1 / (t1_lam ** 5 * (np.exp(C2 / (t1_lam * t1_bt)) - 1))
            t1_delta_L = np.maximum(t1_rad - effective_L_bg, 0.0)
            t1_area = pixel_areas[t1_rows, t1_cols]
            t1_vrp_arr = t1_area * WOOSTER_COEFF * t1_delta_L / 1e6
            t1_vrp_2d[t1_rows, t1_cols] = t1_vrp_arr
            # S95 (A45): gap A07: el path Test1 calculaba la magnitud pero dejaba
            # anomaly_pixels=[] vacío → bloqueaba F5' display y rompía el mapa de
            # píxeles del dashboard para records MODIS pure-Test1. Espejo del fix
            # S94 (PR #294) en process_viirs.py:1489. Poblar desde t1_vrp_2d (los
            # mismos píxeles que ya alimentan pc.vrp_mw). NO cambia detección ni
            # magnitud: solo serializa píxeles ya calculados.
            anomaly_pixels = build_anomaly_pixels(t1_vrp_2d, lat, lon, dist_etiqueta, bt_mir)
            # S38: aplicar también strategy vent-anchored al cluster Test 1.
            _t1_strategy = ("vent_anchored" if (ENABLE_VENT_ANCHORED_CLUSTERING
                                                 and inner_radius_km is not None)
                             else "vrp_max")
            _t1_inner = inner_radius_km if _t1_strategy == "vent_anchored" else None
            t1_clusters = cluster_hotspots(
                test1_hot_filtered, lat, lon, vent_lat, vent_lon,
                connectivity=8, vrp_per_pixel=t1_vrp_2d,
                strategy=_t1_strategy, inner_radius_km=_t1_inner,
            )
            if t1_clusters:
                top = t1_clusters[0]
                _vrp_t = float(top["vrp_mw"])
                # S109 §1, magnitud núcleo focal/contextual (espejo del bloque eruption).
                _focal_degraded_t = None
                if ENABLE_FOCAL_CLUSTER_MAGNITUDE:
                    _vrp_t, _focal_n_t, _focal_degraded_t = cluster_focal_vrp_mw(
                        top["pixel_indices"], t1_vrp_2d, dnti_ctx_hot,
                        keep_peak=FOCAL_CLUSTER_KEEP_PEAK,
                    )
                # S71 D9 Opción C, cap si firing contextual-only en cirrus.
                _d9_capped_t = False
                if _path_d_cap_active and _vrp_t > PATH_D_ONLY_CAP_MW:
                    _vrp_t = PATH_D_ONLY_CAP_MW
                    _d9_capped_t = True
                primary_cluster = {
                    "n_pixels": top["n_pixels"],
                    "vrp_mw": round(_vrp_t, 3),
                    "centroid_lat": round(top["centroid_lat"], 5),
                    "centroid_lon": round(top["centroid_lon"], 5),
                    "centroid_dist_km": round(top["centroid_dist_km"], 3),
                }
                if _d9_capped_t:
                    primary_cluster["d9_capped"] = True
                if _focal_degraded_t is not None:
                    primary_cluster["focal_magnitude"] = True
                    primary_cluster["focal_degraded"] = bool(_focal_degraded_t)
                # F52-B S77 (A45): single-pixel mode régimen sub-MW.
                _pix_vrps_t = [float(t1_vrp_2d[i, j])
                               for (i, j) in top["pixel_indices"]]
                primary_cluster = apply_single_pixel_mode(
                    primary_cluster, _pix_vrps_t,
                    enabled=ENABLE_SINGLE_PIXEL_SUB_MW_MODE,
                    threshold_mw=SUB_MW_REGIME_THRESHOLD_MW,
                    max_pixels=SINGLE_PIXEL_MAX_CLUSTER_PIXELS,
                )
                n_hotspots_clustered = len(t1_clusters)

    # S106: ancla espacial honesta MODIS (design 2026-06-11 §3.1, espejo de
    # process_viirs.py). SOLO posición: los bloques de magnitud de arriba ya
    # corrieron con la semántica legacy. Flag SEPARADO del de VIIRS375
    # (enable_honest_anchor_modis).
    # S111 D11 (M1, design 2026-06-16), el override solo se aplica si el MODIS
    # tiene señal-summit propia (first_pass_summit>0). Sin ella, el cluster
    # near-crater es artefacto topográfico A69 (recaptura second-pass/gate S85,
    # A55) → NO override → queda la clasificación legacy (far, como hoy). Cura el
    # FN D12 Láscar (first-pass genuino) sin promover el artefacto NdC.
    _apply_honest_anchor_modis = honest_anchor_applies(
        enabled=ENABLE_HONEST_ANCHOR_MODIS,
        first_pass_gate_enabled=ENABLE_HONEST_ANCHOR_MODIS_FIRST_PASS_GATE,
        n_first_pass_summit=n_first_pass_summit,
    )
    _ha_nti_peak = None
    if _apply_honest_anchor_modis:
        if (HONEST_ANCHOR_TEST1_MODE == "nti_peak" and nti is not None
                and vent_dist_per_pixel is not None):
            _roi3 = (vent_dist_per_pixel <= TEST1_ROI_KM) & ~np.isnan(nti)
            if bool(_roi3.any()):
                _pk_flat = np.nanargmax(np.where(_roi3, nti, -np.inf))
                _pk_r, _pk_c = np.unravel_index(int(_pk_flat), nti.shape)
                _ha_nti_peak = {
                    "lat": round(float(lat[_pk_r, _pk_c]), 5),
                    "lon": round(float(lon[_pk_r, _pk_c]), 5),
                    "dist_km": round(float(vent_dist_per_pixel[_pk_r, _pk_c]), 3),
                }
        _ha_vent_hs = None
        if vent_hotspot_lat is not None and vent_hotspot_lon is not None:
            _ha_vent_hs = {"lat": vent_hotspot_lat, "lon": vent_hotspot_lon,
                           "dist_km": vent_hotspot_dist_km}
        _ha_loose = None
        if hotspot_lat is not None and hotspot_lon is not None:
            _ha_loose = {"lat": hotspot_lat, "lon": hotspot_lon,
                         "dist_km": hotspot_dist_km}
        (final_hotspot_lat, final_hotspot_lon, final_hotspot_dist_km,
         final_hotspot_source) = resolve_honest_anchor(
            ctx_cluster=ctx_cluster_anchor,
            test1_triggered=bool(test1_triggered),
            test1_summit_hit=bool(test1_summit_hit),
            vent_lat=vent_lat, vent_lon=vent_lon,
            nti_peak=_ha_nti_peak,
            vent_hotspot=_ha_vent_hs,
            loose_pixel=_ha_loose,
            inner_radius_km=inner_radius_km,
            mode=HONEST_ANCHOR_TEST1_MODE,
        )
        distance_class = derivar_distance_class(
            final_hotspot_dist_km, (primary_cluster or {}).get("centroid_dist_km"),
            inner_radius_km, ENABLE_MODIS_DISTANCE_CLASS_FROM_CLUSTER)

    return {
        "vrp_mw": round(vrp_mw, 3),
        "vrp_vent_mw": round(vrp_vent_mw, 3),
        "n_anomalous_pixels": n_anomalous,
        "n_hotspots_clustered": n_hotspots_clustered,
        "primary_cluster": primary_cluster,
        # S29: Test 1 integrated-ROI extendido a MODIS Banda 21.
        "triggered_test1": test1_triggered,
        "n_test1_pixels": test1_n_contrib,
        "test1_k_observed": round(test1_k_obs, 2) if test1_k_obs else 0.0,
        "n_vent_pixels": n_vent_pixels,
        "vent_hotspot_lat": vent_hotspot_lat,
        "vent_hotspot_lon": vent_hotspot_lon,
        "vent_hotspot_dist_km": round(vent_hotspot_dist_km, 3) if vent_hotspot_dist_km is not None else None,
        "hotspot_lat": hotspot_lat,
        "hotspot_lon": hotspot_lon,
        "hotspot_dist_km": hotspot_dist_km,
        "final_hotspot_lat": final_hotspot_lat,
        "final_hotspot_lon": final_hotspot_lon,
        "final_hotspot_dist_km": round(final_hotspot_dist_km, 3) if final_hotspot_dist_km is not None else None,
        "final_hotspot_source": final_hotspot_source,
        "distance_class": distance_class,
        "anomaly_pixels": anomaly_pixels,
        "t_bg_k": round(t_bg, 2),
        # S140 T7: fondo en radiancia, en la banda del delta_L, para comparar con Tot_Lmir_bk de MIROVA.
        "diag_L_bg_w_m2_sr_um": redondear_diag(radiancia_planck(t_bg, _lam_bg)),
        "diag_n_bg_anillo": int(_n_bg),  # píxeles del anillo en la mediana de t_bg (no los "suitable" del paper)
        "diag_L_bg_local_w_m2_sr_um": diag_L_bg_local,
        "t_max_k": round(t_max, 2),
        # Diagnostic fields (session 6): present when MODIS path runs.
        "diag_sigma_bg_k": round(std_bg, 3),
        "diag_t_max_dist_km": round(t_max_dist_km_diag, 2) if not (t_max_dist_km_diag != t_max_dist_km_diag) else None,
        "diag_roi_p95_k": round(roi_p95, 2) if not (roi_p95 != roi_p95) else None,
        "diag_eff_threshold_k": round(effective_threshold, 2),
        # E3 NTI diagnostics
        "diag_nti_bg": round(nti_bg, 4) if not (nti_bg != nti_bg) else None,
        "diag_nti_std": round(nti_std, 4) if not (nti_std != nti_std) else None,
        "diag_nti_max": round(nti_max, 4) if not (nti_max != nti_max) else None,
        "diag_n_bt_path": n_bt_path,
        "diag_n_nti_path": n_nti_path,
        "diag_n_dnti_ctx_path": n_dnti_ctx_path,
        "diag_n_eti_path": n_eti_path,  # S37 H_D8_5
        # S46 drift23: first_pass_tests_2_and_3 diag fields (Task 4 wiring).
        # Persistir n_first_pass_pixels + estadísticos μ/σ del background usados
        # en la regla μ+C2σ. Ausentes (0/None) si flag OFF o sin background válido.
        "diag_n_first_pass_pixels": (
            fp_diag["n_first_pass_pixels"] if fp_diag is not None else 0),
        # S111 D11: seeds del first-pass dentro del inner_radius (señal-summit
        # propia). Gate del ancla honesta MODIS: >0 → ancla al cráter; 0 →
        # artefacto topográfico (recaptura S85, A55) → no se promueve.
        "diag_n_first_pass_summit": n_first_pass_summit,
        "diag_mu_dnti": (
            fp_diag["mu_dnti"] if fp_diag is not None else None),
        "diag_sd_dnti": (
            fp_diag["sd_dnti"] if fp_diag is not None else None),
        "diag_mu_deti": (
            fp_diag["mu_deti"] if fp_diag is not None else None),
        "diag_sd_deti": (
            fp_diag["sd_deti"] if fp_diag is not None else None),
        "diag_n_bg_used_first_pass": (
            fp_diag["n_bg_used"] if fp_diag is not None else 0),
        # S46 Task 5: second_pass_adjacent recapture diag (Drift #4).
        "diag_n_second_pass_recapture": n_second_pass_recapture,
        "sensor": _sensor_modis(hdf_path.name),
        "granule": hdf_path.name,
        # S140 (8b): MODIS marca el NRT con `.NRT.`, no con `_NRT`; el detector reconoce los dos.
        "product_version": product_version_from_granule(hdf_path.name),
        "datetime_utc": _parse_datetime(hdf_path.name),
        # S122: geometría de observación en el punto reportado (research).
        # S165: se busca con `lat, lon` (la posición con que se calculó; con ENABLE_MODIS_GEO_MXD03 apagado es la misma
        # data["lat"]): el punto reportado está en esa grilla, y así se reproduce el brazo X de MOD-B.
        **observation_geometry(
            lat, lon, data.get("angles"),
            final_hotspot_lat if final_hotspot_lat is not None else vent_lat,
            final_hotspot_lon if final_hotspot_lon is not None else vent_lon,
        ),
        # S164: sólo con la vía «código MIROVA» encendida y sin poder correr; con el flag apagado no aparece.
        **({"via_codigo_mirova": _via_marca} if _via_marca is not None else {}),
        # S165: de dónde salió la posición de cada píxel; sólo con ENABLE_MODIS_GEO_MXD03 encendido, para que con el
        # flag apagado el record sea bit a bit el de antes. Los ángulos de arriba siguen saliendo de la grilla de 5 km
        # (no entran en la detección; así se reproduce el brazo X de MOD-B).
        **({"geo_fuente": geo_fuente} if ENABLE_MODIS_GEO_MXD03 else {}),
    }


def _sensor_modis(filename: str) -> str:
    return "MODIS_TERRA" if "MOD0" in filename else "MODIS_AQUA"


def _parse_datetime(filename: str) -> str:
    try:
        parts = filename.split(".")
        year = int(parts[1][1:5])
        doy = int(parts[1][5:8])
        hour = int(parts[2][:2])
        minute = int(parts[2][2:4])
        import datetime
        dt = datetime.datetime(year, 1, 1) + datetime.timedelta(days=doy - 1,
                                                                  hours=hour,
                                                                  minutes=minute)
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return "unknown"


def leer_banda_emisiva(hdf_path, banda: str) -> np.ndarray:
    """Radiancia (W m-2 sr-1 um-1) de una banda emisiva de 1 km del MOD021KM, elegida por su nombre («32»).

    POR QUÉ aparte de read_modis_l1b (S250): sólo la pide la vía con la banda 32 encendida, y así el lector de siempre no cambia.
    La cuenta es la misma, con el mismo corte de valores inválidos (DN > 32767, UserGuide C7 5.6);
    tests/test_reglas_mirova_s250.py exige que den lo mismo en la banda 31. Se busca por nombre porque leer otra fila daría un
    NTI verosímil y falso; si el archivo no la nombra, es error."""
    sd = SD(str(hdf_path), SDC.READ)
    sds = sd.select("EV_1KM_Emissive")
    attrs = sds.attributes()
    nombres = str(attrs.get("band_names", "")).split(",")
    if banda not in nombres:
        raise ValueError(f"{Path(hdf_path).name}: sin la banda {banda} en EV_1KM_Emissive ({nombres})")
    i = nombres.index(banda)
    dn = sds.get()[i].astype(np.float32)
    rad = (dn - np.array(attrs["radiance_offsets"])[i]) * np.array(attrs["radiance_scales"])[i]
    rad[dn > 32767] = np.nan
    sds.endaccess()
    sd.end()
    return rad
