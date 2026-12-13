# ════════════════════════════════════════════════════════════════════
# FICHA SDA · process_viirs.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Detectar y cuantificar anomalias termicas en granulos VIIRS I-band 375m
#                 (VNP02IMG/VJ102IMG): el sensor de mayor resolucion espacial, clave para focos sub-pixel
#                 debiles.
# Lógica        : [⚠️ S157, detector K desde #850 (2026-10-18; en los datos desde la observacion del 2026-09-18): sin el Test 1 integrado en el ROI (D30) y con conectiva max en los Tests 2 y 3 (D26); el 'ROI' que sigue es del estado previo, y el 'anillo de fondo intermedio' de abajo alimenta el VRP del Test 1, asi que probablemente no actua con K (SOSPECHA, cadena no trazada entera).] Misma cascada MIROVA-style que MODIS adaptada a 375m: deteccion contextual/ROI sobre I04,
#                 fondo local por anillo, VRP por Wooster. En regimen de muy baja energia recupera focos
#                 sub-pixel con anillo de fondo intermedio condicionado.
# Modelo/método : Reglas fisicas deterministicas (Wooster MIR; adaptacion TIRVolcH Aveni 2024 / Campus
#                 2022). NO es caja negra (punto 5.5 Res.372).
# Datos entrada : Radiancia/BT VIIRS I04 (3.74um) e I05 (11.45um) via LUT del producto L1B. SIN datos
#                 personales.
# Variables     : NTI/dNTI, T de fondo (anillo/intermedio), umbrales N·sigma, area de pixel (nadir-fijo),
#                 distancia al crater.
# Limitaciones  : Artefacto solar diurno (mitigado: solo noche en produccion; la rama diurna D-10 esta
#                 apagada por flag, ver diurno.py), contaminacion por nieve/nube, falsos positivos sub-umbral.
# Refs/datos    : Coppola 2016a, Aveni et al. 2024 (RSE), Campus et al. 2022 (Sensors). Entrenamiento: No
#                 aplica (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md. Vía «código MIROVA» ENCENDIDA desde B1 (#974, S179; antes APAGADA, S165), enable_v375_codigo_mirova: pipeline/mirova_v750_codigo.py
# ════════════════════════════════════════════════════════════════════
"""
process_viirs.py: Calculate VRP from VIIRS VNP02IMG / VJ102IMG L1B granules.

Algorithm: adapted from TIRVolcH (Aveni et al. 2024, RSE) and
           MODIS-to-VIIRS transition (Campus et al. 2022, Sensors).

Bands used:
  - I04 (3.74 um, 375m): primary MIR channel for volcanic hotspots
  - I05 (11.45 um, 375m): TIR channel for low-temperature anomalies (TIRVolcH)

Calibration: VIIRS files include a pre-computed brightness temperature LUT
  (65536 values indexed by raw DN). This is used directly instead of
  manual Planck inversion, per the VIIRS L1B User Guide (Aug 2021).

References:
  - VIIRS L1B User Guide Aug 2021 (VIIRS_L1B_UserGuide_Aug2021.pdf)
  - Aveni et al. 2024, Remote Sensing of Environment (TIRVolcH)
  - Campus et al. 2022, Sensors 22(5):1713
"""

import numpy as np
from pathlib import Path

try:
    import h5py
    H5_AVAILABLE = True
except ImportError:
    H5_AVAILABLE = False
    print("WARNING: h5py not found. Install: pip install h5py")

from .scan_geometry import (viirs_pixel_areas, resolve_viirs_pixel_areas,
                            roi_mask_bbox, observation_geometry, attr_scale_factor)
from .exclusion_zones import filter_hot_mask, guard_exclude_zones
from .clustering import cluster_hotspots, cluster_pixels_geographic
from .anomaly_pixels import build_anomaly_pixels, orden_vrp_descendente
from .vrp_regimes import compute_local_background
from .path_d_cap import apply_d9_scene_cap  # F50/S77
from .product_version import product_version_from_granule  # S140 8b
from .diag_fondo import radiancia_planck, redondear_diag  # S140 T7


# S23 T17: constantes físicas centralizadas en pipeline/constants.py
from pipeline.constants import SIGMA  # Stefan-Boltzmann (TIR only)

# VIIRS I-band nadir pixel area (375 m resolution).
# IMPORTANT: actual pixel area is corrected per-pixel using sensor_zenith
# from the geolocation file. See pipeline/scan_geometry.py.
NADIR_PIXEL_AREA_M2 = 375.0 ** 2   # 140,625 m^2

# Planck constants for spectral radiance (W/m²/sr/µm)
from pipeline.constants import C1, C2  # 2hc², hc/k Planck radiation

# Wooster MIR radiance coefficient.
# For VIIRS I4 (3.74 µm, 375 m) use 18.0 per Laiolo et al. 2024
# (s00445-024-01721-z, Vulcano VIIRS 375m), not 18.9 which is calibrated for
# MODIS B21 at 3.959 µm / 1 km. Difference comes from band center and pixel
# footprint in the Planck→Stefan-Boltzmann approximation over 600-1500 K.
WOOSTER_COEFF = 18.0   # W/m² per (W/m²/sr/µm), VIIRS I4 375m

# Band wavelengths (µm)
I04_LAMBDA = 3.740

# Flag DN values (from file attributes)
FLAG_DNS = {65532, 65533, 65534, 65535}  # Missing_EV, Bowtie_Deleted, Cal_Fail, Fill

# --- All detection thresholds and path toggles come from the active profile ---
# Profile is selected via $VRP_PROFILE (set by run_pipeline.py --profile).
# Values documented in pipeline/profiles/*.yaml.
from pipeline.regrid import regrid_to_utm  # F70.2 grilla UTM
from pipeline.profile import (
    ENABLE_UTM_REGRID,  # F70.2
    ENABLE_V375_CODIGO_MIROVA,  # S165 V375-E
    ANOMALY_THRESHOLD_K,
    TIR_THRESHOLD_K,
    N_SIGMA_MIR,
    N_SIGMA_TIR,
    VENT_THRESHOLD_K,
    N_SIGMA_VENT,
    MAX_VENT_SIGMA_CONTRIB_K,
    MIN_VENT_PIXELS,
    BG_INNER_KM,
    BG_OUTER_KM,
    CLOUD_MASK_BT_K,
    ENABLE_LOCAL_CLUSTER_MAGNITUDE_VIIRS375,   # S126 corona Eq.6
    LOCAL_CLUSTER_MAG_MODE,
    LOCAL_CLUSTER_MAG_RING_PX,
    LOCAL_CLUSTER_MAG_MIN_CORONA,
    NTI_K1_NIGHT,
    NTI_BT_SANITY_K,
    ENABLE_VENT_PATH,
    ENABLE_ERUPTION_PATH,
    ENABLE_NTI_RELATIVE_PATH,
    NTI_REL_N_SIGMA,
    NTI_REL_MIN_FLOOR,
    MAX_SIGMA_COMPONENT_K,
    DNTI_CONTEXTUAL_C1,
    DNTI_CONTEXTUAL_C1_SUMMIT,
    DNTI_CONTEXTUAL_C1_SCENE,
    ENABLE_DNTI_CONTEXTUAL_PATH,
    ENABLE_DNTI_DUAL_ROI,
    ENABLE_DUAL_ROI_BT,
    N_SIGMA_MIR_SUMMIT,
    N_SIGMA_MIR_SCENE,
    ENABLE_TEST1_PIXEL_FILTER,
    ENABLE_FINAL_PIXEL_FILTER,
    ENABLE_TEST1_LBG_GLOBAL,
    ENABLE_TEST1_PRIORITY_WEAK_CLUSTER,
    TEST1_WEAK_CLUSTER_EPS_MW,
    ENABLE_TEST1_INTERMEDIATE_BG,
    TEST1_INTERMEDIATE_BG_RING_KM,
    TEST1_INTERMEDIATE_BG_MIN_PIXELS,
    ENABLE_TEST1_PATH,
    TEST1_K_SIGMA,
    TEST1_MIR_RELATIVE,
    TEST1_ROI_KM,
    TEST1_INNER_RING_KM,
    ENABLE_EXCLUDE_ZONES,
    ENABLE_ETI_QUADRATIC_SCENE,
    ENABLE_SECOND_PASS_ADJACENT,
    ENABLE_SECOND_PASS_CONDITIONED,
    ENABLE_SECOND_PASS_INTRA_RADIO_GATE,
    C1_SUMMIT_OVERRIDE,
    C2_SUMMIT_OVERRIDE,
    C2_DNTI_SUMMIT_NIGHT,
    C2_DNTI_SCENE_NIGHT,
    C2_DETI_SUMMIT_NIGHT,
    C2_DETI_SCENE_NIGHT,
    ENABLE_VENT_ANCHORED_CLUSTERING,
    ENABLE_LOCAL_KERNEL_BG,
    ENABLE_BT_PATH_HOT,
    ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK,
    ENABLE_ROI1_BOX_PAPER,
    ROI1_BOX_HALF_KM,
    ENABLE_UNSUITABLE_FILTERS_267_273,
    ENABLE_TESTS_23_PROSE_BRANCH,
    ENABLE_TEST1_K1_BG_EXCLUDE,
    ENABLE_NADIR_FIXED_PIXEL_AREA_VIIRS,
    ENABLE_GEOLOCATED_PIXEL_AREA,
    ENABLE_FIRST_PASS_TESTS_2_AND_3,
    ENABLE_DUAL_ROI_FIRST_PASS,
    ENABLE_DUAL_ROI_SECOND_PASS,
    VIIRS_C2_OVERRIDE_NIGHT,
    PATH_D_ATM_GATE_TBG_MIN_K,
    PATH_D_REQUIRES_COVALIDATION,
    PATH_D_ONLY_CAP_MW,
    PATH_D_ONLY_CAP_TBG_MAX_K,
    ENABLE_VRPTIR_AVENI,
    ENABLE_VRP_TIR_CONSISTENCY_GATE,
    ENABLE_VRP_TIR_OUTPUT,
    VRP_TIR_FLOOR_K,
    VRP_TIR_N_SIGMA,
    ENABLE_SINGLE_PIXEL_SUB_MW_MODE,
    SUB_MW_REGIME_THRESHOLD_MW,
    SINGLE_PIXEL_MAX_CLUSTER_PIXELS,
    ENABLE_TEST1_SPATIAL_CORE,
    TEST1_CORE_R_KM,
    TEST1_CORE_BT_EXT_K,
    ENABLE_TEST1_LAVA_LAKE_EQ16,
    TEST1_LAVA_LAKE_TE_K,
    TEST1_LAVA_LAKE_EPS,
    ENABLE_TEST1_CONTEXTUAL_FILTER,
    ENABLE_TEST1_CONTEXTUAL_KEEP_PEAK,
    ENABLE_TEST1_NTI_COVALIDATION,
    ENABLE_TEST1_NTI_INTEGRAL,
    ENABLE_TEST1_LOCAL_BG_NTI,
    TEST1_LOCAL_BG_RING_IN_KM,
    TEST1_LOCAL_BG_RING_OUT_KM,
    TEST1_MIN_LOCAL_BG_PIXELS,
    ENABLE_HONEST_ANCHOR,
    HONEST_ANCHOR_TEST1_MODE,
)
from .anchor import resolve_honest_anchor  # S106 ancla espacial honesta
from .single_pixel_mode import apply_single_pixel_mode
from .test1_spatial_core import spatial_core_filter  # S99 Candidato B
from .test1_contextual_filter import apply_contextual_test1_filter  # S99 Candidato C
from .vrp_regimes import compute_vrp_lava_lake_eq16  # S99 DF-1 (Candidato Eq.16)
from .vrp_regimes import (  # S126 corona Eq.6 (Coppola 2016a)
    cluster_corona_background,
    cluster_vrp_per_pixel_with_bg,
    sum_cluster_vrp,
)
from .second_pass_intra_radio import apply_second_pass_intra_radio_gate  # S85 F-S81-B'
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
from .test1_integrated import (compute_test1_mir, compute_test1_nti,
                               resolve_test1_source_priority,
                               intermediate_ring_bg_bt,
                               select_test1_effective_lbg)
# S142 D22/D25: bloque aparte, DESPUÉS de la l. 212, para no correr las citas file:line que
# vigila el contrato G8 (tests/test_guard_declarado_vs_efectivo_s131.py: l. 83 y 212).
from pipeline.profile import (
    ENABLE_TESTS_23_NO_BT_GATE_VIIRS375,
    ENABLE_VRP_BG_NEIGHBOR_MEAN_VIIRS375,
    VRP_BG_NEIGHBOR_MAX_HALF_PX,
)
from .vrp_regimes import neighbor_mean_radiance_background  # S142 D25


def _sensor_label_from_filename(filename: str) -> str:
    """Map VIIRS I-band L1B filename → sensor label used in records/CSV.

    VNP02IMG / VNP03IMG  → VIIRS_SNPP     (Suomi-NPP, 2011)
    VJ102IMG / VJ103IMG  → VIIRS_NOAA20   (JPSS-1, 2017)
    VJ202IMG / VJ203IMG  → VIIRS_NOAA21   (JPSS-2, 2022, S18)

    El sufijo _NRT (LANCE) no altera el sensor. Antes de S18 todo VJ*IMG se
    colapsaba a VIIRS_NOAA20, confundiendo NOAA-21 con NOAA-20 en el CSV.
    """
    if filename.startswith("VNP"):
        return "VIIRS_SNPP"
    if filename.startswith("VJ2"):
        return "VIIRS_NOAA21"
    return "VIIRS_NOAA20"


def bt_to_spectral_radiance(bt: np.ndarray, wavelength_um: float) -> np.ndarray:
    """Convert brightness temperature (K) to spectral radiance (W/m²/sr/µm) via Planck."""
    with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
        return C1 / (wavelength_um ** 5 * (np.exp(C2 / (wavelength_um * bt)) - 1))


def _binary_dilate_3(mask: np.ndarray, iterations: int = 3) -> np.ndarray:
    """Dilatación binaria 4-conectividad N iteraciones, sin dependencia de scipy.

    Equivalente a `scipy.ndimage.binary_dilation(mask, iterations=N)` con el
    structuring element por defecto (cross 3x3). Implementación numpy con
    desplazamientos vecinos N veces. Para N=3 vecindad efectiva = radio 3.
    """
    if mask is None or not mask.any():
        return np.zeros_like(mask, dtype=bool) if mask is not None else mask
    cur = mask.astype(bool, copy=True)
    for _ in range(int(iterations)):
        # Cruz 3x3: pixel hot si self o vecino (up/down/left/right) hot.
        nxt = cur.copy()
        nxt[1:, :]  |= cur[:-1, :]
        nxt[:-1, :] |= cur[1:, :]
        nxt[:, 1:]  |= cur[:, :-1]
        nxt[:, :-1] |= cur[:, 1:]
        cur = nxt
    return cur


def _compute_vrp_tir_with_gate(
    bt5: np.ndarray,
    roi_mask: np.ndarray,
    pixel_areas: np.ndarray,
    t_bg_i05: float,
    std_bg5: float,
    hot_mask_mir: np.ndarray,
    *,
    tir_floor_k: float = 3.0,
    n_sigma_tir: float = 6.0,
    enable_gate: bool = True,
    legacy_floor_k: float = 0.5,
    legacy_n_sigma: float = 4.0,
    enable_output: bool = True,
) -> float:
    """F46 (S77, A45), Computa vrp_tir_mw con gate de consistencia MIR/NTI.

    **F46 provisional S81**: si `enable_output=False`, retorna 0.0 inmediato
    (silencia el campo hasta que el fix Coppola 2024 Eq.16 con background
    subtraction esté implementado, auditoría S81 detectó 726 records >1000×
    vs vrp_mir_mw post-S77 gate, evidenciando que el gate Opción A+B
    actual no es suficiente). Ver docs/F46_VRP_TIR_GATE_S81.md.

    Opción A+B combinada del docs/F46_VRP_TIR_BUG_S76.md §5.3:

    - **A (gate consistencia)**: si `hot_mask_mir.sum()==0` o el solapamiento
      espacial entre hot5_mask y dilate(hot_mask_mir, k=3) es vacío,
      `vrp_tir_mw=0`. Razón física: TIR aislado sin MIR/NTI coincidente es
      ruido de gradiente espacial (cirrus, nieve parcial, lago caliente
      post-atardecer), no anomalía volcánica.
    - **B (threshold subido)**: `threshold = max(tir_floor_k=3K, n_sigma_tir=6σ)`
      en lugar del legacy `max(0.5K, 4σ)`. Protege contra el caso "MIR detecta
      cluster pequeño pero TIR alrededor está inflado por σ_bg de heterogeneidad".

    Cuando `enable_gate=False`: comportamiento legacy `max(0.5, 4σ)` sin gate.

    Returns:
        float: vrp_tir en MW (Stefan-Boltzmann sobre máscara efectiva).
    """
    if not enable_output:
        return 0.0

    if not enable_gate:
        # Legacy: solo threshold, sin gate de consistencia.
        threshold = max(legacy_floor_k, legacy_n_sigma * std_bg5)
        hot5 = roi_mask & ~np.isnan(bt5) & (bt5 > (t_bg_i05 + threshold))
        if not hot5.any():
            return 0.0
        rows, cols = np.where(hot5)
        hotpix = bt5[rows, cols]
        hot_area = pixel_areas[rows, cols]
        vrp_w = float(np.sum(hot_area * SIGMA * (hotpix ** 4 - t_bg_i05 ** 4)))
        return vrp_w / 1e6

    # Opción A: si MIR/NTI no detectó nada en la escena → vrp_tir=0.
    if hot_mask_mir is None or not np.asarray(hot_mask_mir).any():
        return 0.0

    # Opción B: threshold subido.
    threshold = max(tir_floor_k, n_sigma_tir * std_bg5)
    hot5_mask = roi_mask & ~np.isnan(bt5) & (bt5 > (t_bg_i05 + threshold))
    if not hot5_mask.any():
        return 0.0

    # Gate consistencia espacial: dilatar hot_mask_mir 3 pixeles (tolerar
    # desalineamiento inter-band) e intersectar con hot5_mask.
    dilated_mir = _binary_dilate_3(hot_mask_mir, iterations=3)
    effective_mask = hot5_mask & dilated_mir
    if not effective_mask.any():
        return 0.0

    rows, cols = np.where(effective_mask)
    hotpix = bt5[rows, cols]
    hot_area = pixel_areas[rows, cols]
    vrp_w = float(np.sum(hot_area * SIGMA * (hotpix ** 4 - t_bg_i05 ** 4)))
    return vrp_w / 1e6


def read_viirs_l1b(l1b_path: Path) -> dict:
    """
    Read VIIRS VNP02IMG HDF5/NetCDF4 file.

    Returns:
        {
          "I04": ndarray float32, brightness temperature (K) for band I04
          "I05": ndarray float32, brightness temperature (K) for band I05
        }

    Calibration uses the built-in BT LUT (I04_brightness_temperature_lut).
    Flag values (65532-65535) are replaced with NaN.
    """
    if not H5_AVAILABLE:
        raise ImportError("h5py required. Install: pip install h5py")

    # F2.8 fix (S73 Task 2 H2+H10): VIIRS L1B UserGuide Aug 2021 Tabla C.1.
    # Saturated pixels NO usan sentinel uint16 (distinto a MODIS); el L1B clampea
    # la radiancia al "Reported Range" y setea bit-2 (=4) del SDS de quality flags.
    # Pre-fix solo filtrábamos FLAG_DNS {65532-65535}; sat pixels pasaban con BT
    # clampeado al LUT max (I04=361.77K, I05=423.33K). Esto explica los outliers
    # vrp_tir_mw 1000-4000 MW (4-16 pixels I5 @ Stefan-Boltzmann × 423K). Ver
    # docs/F28_SATURATION_INVESTIGATION.md sec 1.3, 3.2.
    SAT_BIT_MASK = 0b100   # bit-2 = Saturation per Tabla C.1
    BT_LUT_MAX = {"I04": 361.77, "I05": 423.33}  # UserGuide verbatim LUT max

    result = {}
    with h5py.File(l1b_path, "r") as f:
        obs = f["observation_data"]
        for band in ("I04", "I05"):
            if band not in obs:
                continue
            dn = obs[band][:]                                   # uint16, shape (lines, pixels)
            # F2.8 H2: leer quality_flags SDS si está disponible
            qf_key = f"{band}_quality_flags"
            qf = obs[qf_key][:] if qf_key in obs else None
            lut_key = f"{band}_brightness_temperature_lut"
            if lut_key in obs:
                # Direct LUT lookup: bt[i,j] = lut[dn[i,j]]
                lut = obs[lut_key][:]                           # float32, 65536 values
                bt = lut[dn].astype(np.float32)
                # Mask flag values (sentinels DN)
                flag_mask = np.isin(dn, list(FLAG_DNS))
                bt[flag_mask] = np.nan
                # LUT fill value is -999.9
                bt[bt < 0] = np.nan
                # F2.8 H2 Opción A: enmascarar bit-2 Saturation del quality_flags SDS
                if qf is not None:
                    sat_mask = (qf & SAT_BIT_MASK) != 0
                    bt[sat_mask] = np.nan
                # F2.8 H10 Opción B (defensa secundaria): bt clampeado al LUT max
                lut_max = BT_LUT_MAX.get(band)
                if lut_max is not None:
                    bt[bt >= lut_max - 0.5] = np.nan
            else:
                # Fallback: manual radiance conversion
                ds = obs[band]
                scale = float(ds.attrs.get("scale_factor", 1.0))
                offset = float(ds.attrs.get("add_offset", 0.0))
                rad = dn.astype(np.float32) * scale + offset
                flag_mask = np.isin(dn, list(FLAG_DNS))
                rad[flag_mask] = np.nan
                # F2.8 H2: aplicar quality_flag bit-2 también en path fallback
                if qf is not None:
                    rad[(qf & SAT_BIT_MASK) != 0] = np.nan
                bt = _radiance_to_bt_viirs(rad, band)
            result[band] = bt
    return result


def _radiance_to_bt_viirs(L: np.ndarray, band: str) -> np.ndarray:
    """Planck inversion fallback (used only if LUT is absent)."""
    C1 = 1.191042e8
    C2 = 14388.0
    wavelengths = {"I04": 3.740, "I05": 11.450}
    lam = wavelengths.get(band, 3.740)
    with np.errstate(invalid="ignore", divide="ignore"):
        return C2 / (lam * np.log(C1 / (L * lam ** 5) + 1))


def read_viirs_geo(geo_path: Path) -> dict:
    """
    Read VIIRS VNP03IMG / VJ103IMG geolocation HDF5/NetCDF4 file.

    Returns dict with:
        'lat', 'lon': float32 arrays (degrees)
        'sensor_zenith': float32 array of per-pixel satellite zenith angles
            (degrees from local vertical at the surface). Used for the
            scan-angle pixel area correction in scan_geometry.viirs_pixel_areas.
    """
    if not H5_AVAILABLE:
        raise ImportError("h5py required.")

    with h5py.File(geo_path, "r") as f:
        geo = f["geolocation_data"]
        lat = geo["latitude"][:].astype(np.float32)
        lon = geo["longitude"][:].astype(np.float32)
        # Fill value is -999.9
        lat[lat < -90] = np.nan
        lon[lon < -180] = np.nan

        # Per-pixel sensor zenith (degrees). Required for pixel-area correction.
        if "sensor_zenith" in geo:
            sz = geo["sensor_zenith"][:].astype(np.float32)
        elif "satellite_zenith" in geo:
            sz = geo["satellite_zenith"][:].astype(np.float32)
        else:
            # Fallback: assume nadir (no correction). Should not happen for
            # standard VNP03/VJ103 products.
            sz = np.zeros_like(lat)
        sz[np.isnan(lat)] = np.nan

        # S122: resto de la geometría de observación (mismo archivo ya abierto).
        # Solo para estudio posterior; no entra en detección ni magnitud.
        # VNP03/VJ103 guarda los angulos como enteros escalados (scale_factor
        # 0.01): sin aplicarlo, 63.32 grados se leeria como 6332 (bug detectado
        # por el piloto real S122; los tests unitarios no ejercitan el L1B).
        def _scaled(name):
            try:
                ds = geo[name]
                a = ds[:].astype(np.float32) * attr_scale_factor(ds.attrs)
                a[np.isnan(lat)] = np.nan
                return a
            except Exception:
                return None

        angles = {"sensor_zenith_deg": _scaled("sensor_zenith")
                  if "sensor_zenith" in geo else None}
        for key, cands in (("sensor_azimuth_deg", ("sensor_azimuth", "satellite_azimuth")),
                           ("solar_zenith_deg", ("solar_zenith",)),
                           ("solar_azimuth_deg", ("solar_azimuth",))):
            arr = None
            for name in cands:
                if name in geo:
                    arr = _scaled(name)
                    break
            angles[key] = arr
    return {"lat": lat, "lon": lon, "sensor_zenith": sz, "angles": angles}


def _regrid_viirs_granule(bands: dict, geo: dict, center_lat: float,
                          center_lon: float, cell_km: float = 0.375,
                          half_km: float = 25.125):
    """Devuelve (bands, geo) resampleados a la grilla UTM regular.

    POR QUÉ (fenómeno): un píxel VIIRS lejos del nadir se estira varias veces su
    tamaño nominal. Cuando el algoritmo pregunta "¿este píxel está más caliente
    que sus ocho vecinos?", la respuesta depende de la geometría de esos vecinos
    tanto como de su temperatura: sobre un volcán nevado, un vecino elongado
    promedia nieve, roca y valle en proporciones distintas en cada pasada, y el
    fondo que se le resta al foco es un objeto diferente cada noche. MIROVA lo
    elimina ANTES de detectar: Campus 2024 (L102-104): *"after an initial
    resampling of the original granule in a regular 50x50 km UTM grid"*.

    El schema de salida es el mismo que el de los lectores, así que todo el
    código aguas abajo (máscaras, kernel 8-vecinos, second-pass, clustering)
    corre sin cambios: lo único que cambia es el sustrato geométrico.

    Celda de 375 m = resolución NATIVA de la banda I. Llevarla a 1 km para
    igualar a MODIS tiraría resolución real, que es justamente la ventaja del
    sensor (Campus 2024 L105-107: *"the finer spatial resolution of VIIRS
    I-bands allows the recognition of anomalies otherwise undetectable"*).

    Todas las bandas son requeridas: a diferencia de MODIS, VIIRS no usa un
    centinela NaN para saturación, clampea la radiancia y marca un bit de
    calidad aparte (A37). Un NaN acá es dato ausente de verdad, y sin TIR no
    hay NTI.
    """
    lat2d, lon2d = geo["lat"], geo["lon"]
    juntas = dict(bands)
    juntas["__sz__"] = geo["sensor_zenith"]

    angulos = geo.get("angles") or {}
    presentes = [k for k, v in angulos.items() if v is not None]
    for k in presentes:
        juntas[f"__ang__{k}"] = angulos[k]

    # las bandas de radiancia mandan: un ángulo faltante no debe descalificar
    # una muestra con MIR y TIR buenos.
    g = regrid_to_utm(lat2d, lon2d, juntas, center_lat, center_lon,
                      cell_km=cell_km, half_km=half_km,
                      required=tuple(bands))

    n = g["n"]
    # lat/lon = centros de celda exactos: las distancias al cráter y el ROI se
    # miden contra la grilla, no contra la geolocalización resampleada.
    ejes = (np.arange(n) + 0.5) * cell_km - half_km
    dlat = ejes / 111.32
    dlon = ejes / (111.32 * max(np.cos(np.radians(center_lat)), 1e-6))
    out_geo = {
        "lat": center_lat + dlat[::-1][:, None] * np.ones((1, n)),
        "lon": center_lon + dlon[None, :] * np.ones((n, 1)),
        "sensor_zenith": g["__sz__"],
        "angles": {k: (g[f"__ang__{k}"] if k in presentes else None)
                   for k in angulos},
    }
    return {k: g[k] for k in bands}, out_geo


# S23 Task 2: haversine_km centralizado en pipeline/scan_geometry.py
from pipeline.scan_geometry import haversine_km


def _compute_vrptir_aveni_diagnostic(bt5_2d, hot5_mask_2d, t_bg_i05):
    """F31 Task A2: VRPTIR Aveni 2025 GRL diagnostic-only.

    Calcula VRP_TIR per Aveni 2025 GRL Eq.9 sobre los pixels ya detectados
    como hot por nuestro pipeline TIR (subset de `hot5_mask_2d`). Es un
    proxy de TIRVolcH real (Aveni 2024 RSE requeriría baseline 10yr
    cloud-free pre-computed: pendiente plan F31 Task A1+ futuro).

    Solo cuenta pixels dentro del rango validez Aveni 300-600 K (features
    moderate-to-low-temperature: crater lakes, fumarole fields, hydrotermal).
    Pixels >600 K son responsabilidad de Wooster MIR. Pixels <300 K se
    descartan (sin señal volcánica detectable en este método).

    Args:
        bt5_2d: array 2D BT VIIRS I5 (K)
        hot5_mask_2d: máscara bool 2D, pixels detectados como hot
                      por nuestro pipeline TIR (proxy TIRVolcH).
        t_bg_i05: BT background I5 (K), median del ring de fondo.

    Returns:
        None si ENABLE_VRPTIR_AVENI=False (default operacional). Dict con
        {vrptir_aveni_mw, vrptir_aveni_n_pixels, vrptir_aveni_caveat} si
        flag ON (incluso con n=0 / mw=0 cuando no hay pixels in-range).

    Refs:
        - pipeline/vrptir.py (Eq.8/9 verbatim Aveni 2025 GRL PR #156)
        - docs/F31_AVENI_GRL_2025_EXTRACT.md
    """
    if not ENABLE_VRPTIR_AVENI:
        return None

    # Import lazy: solo carga la dependencia si el flag está activo.
    from pipeline.vrptir import (
        vrp_tir_mw as _aveni_vrp_tir_mw,
        filter_t_range as _aveni_filter_t_range,
        LAMBDA_VIIRS_I5,
        A_PIX_VIIRS_I,
    )

    caveat = "Aveni 2025 GRL piloto S76, +/-35%, no operacional"

    if bt5_2d is None or hot5_mask_2d is None:
        return {
            "vrptir_aveni_mw": 0.0,
            "vrptir_aveni_n_pixels": 0,
            "vrptir_aveni_caveat": caveat,
        }

    bt_hot = bt5_2d[hot5_mask_2d]
    bt_hot = bt_hot[~np.isnan(bt_hot)]
    if bt_hot.size == 0:
        return {
            "vrptir_aveni_mw": 0.0,
            "vrptir_aveni_n_pixels": 0,
            "vrptir_aveni_caveat": caveat,
        }

    in_range = _aveni_filter_t_range(bt_hot)
    bt_hot_inrange = bt_hot[in_range]
    if bt_hot_inrange.size == 0 or np.isnan(t_bg_i05):
        return {
            "vrptir_aveni_mw": 0.0,
            "vrptir_aveni_n_pixels": 0,
            "vrptir_aveni_caveat": caveat,
        }

    mw = _aveni_vrp_tir_mw(
        bt_hot_inrange, float(t_bg_i05), LAMBDA_VIIRS_I5, A_PIX_VIIRS_I
    )
    return {
        "vrptir_aveni_mw": round(float(mw), 4),
        "vrptir_aveni_n_pixels": int(bt_hot_inrange.size),
        "vrptir_aveni_caveat": caveat,
    }


def apply_corona_magnitude_v375(
    vrp_mw: float,
    bt_grid: np.ndarray,
    pixel_areas: np.ndarray,
    cluster_indices,
    scene_hot_mask,
    *,
    enabled: bool,
    mode: str = "footprint",
    ring_px: int = 1,
    min_corona: int = 4,
) -> tuple:
    """Recomputa el VRP del clúster con la corona Eq.6 (Coppola 2016a).

    POR QUÉ: el fondo del Test 1 en VIIRS 375 sale hoy del anillo [1,5-3] km al
    cráter, que es el 75 % del área del propio ROI de 3 km, cada píxel se compara
    contra la media de sus propios tres cuartos exteriores, y el clip a cero se
    queda con la mitad de arriba. Es un fondo autorreferente: la suma crece con la
    cantidad de píxeles, no con la energía del volcán.

    La Eq.6 usa en cambio la corona INMEDIATA al clúster, que por construcción no
    contiene a los píxeles medidos. Eso la vuelve un discriminante espacial: una
    fluctuación de fondo tiene vecinos a su misma temperatura (ΔL≈0, se desploma) y
    un foco sub-píxel real los tiene fríos (ΔL grande, sobrevive).

    Si la corona degrada (menos de `min_corona` píxeles válidos) NO se pisa el
    valor: vuelve el VRP regional tal cual con `degraded=True`, para que el fallback
    quede explícito en el record y se pueda contar después.

    S127: devuelve TAMBIÉN los VRP por píxel bajo el fondo de la corona. Sin eso el
    call site no tiene con qué alimentar a `apply_single_pixel_mode`, que corre después
    y reemplaza el total por `max(per_pixel)`: con los valores del fondo regional ese
    máximo revierte el recompute. Pasó en el A/B de S126, la corona corrió en 1.179
    records y sólo cambió el número publicado en 15; los 1.164 restantes tenían
    `single_pixel_mode=True`. `None` significa "la corona no aplicó, seguí con los VRP
    que ya tenías" y obliga al call site a ser explícito.

    Returns:
        (vrp_mw, corona_degraded, per_pixel_vrp_mw). `corona_degraded` es None con el
        flag OFF; `per_pixel_vrp_mw` es None salvo que la corona haya aplicado.
    """
    if not enabled:
        return vrp_mw, None, None
    t_bk, degraded = cluster_corona_background(
        bt_grid, cluster_indices, scene_hot_mask,
        mode=mode, ring_px=ring_px, min_corona=min_corona,
    )
    if degraded:
        return vrp_mw, True, None
    per_pixel = cluster_vrp_per_pixel_with_bg(
        bt_grid, pixel_areas, cluster_indices, t_bk, WOOSTER_COEFF, I04_LAMBDA
    )
    return sum_cluster_vrp(per_pixel), False, per_pixel


def vrp_bg_neighbor_mean_v375(bt_grid, alert_mask, hot_rows, hot_cols, legacy_l_bg, *, max_half_px):
    """Fondo MIR por píxel para el VRP de VIIRS 375 con el flag D25 encendido (S142).

    POR QUÉ UN ENVOLTORIO. El helper de vrp_regimes devuelve NaN para el píxel sin vecinos no
    alertados dentro de `max_half_px`. Acá se decide el respaldo: el fondo que el bloque usaría HOY
    (`legacy_l_bg`: mediana del anillo, kernel opt-in o el L_bg efectivo del Test 1). Así el flag
    nunca deja a un píxel sin fondo y el respaldo queda contado en el record.

    Returns:
        (l_bg, n_sin_vecinos): radiancia de fondo por píxel (float64) y cuántos usaron el respaldo.
    """
    l_bk, _half = neighbor_mean_radiance_background(
        bt_grid, alert_mask, hot_rows, hot_cols, I04_LAMBDA, max_half_px=max_half_px)
    respaldo = np.broadcast_to(np.asarray(legacy_l_bg, dtype=np.float64), l_bk.shape)
    sin_vecinos = ~np.isfinite(l_bk)
    return np.where(sin_vecinos, respaldo, l_bk), int(np.count_nonzero(sin_vecinos))


def calculate_vrp(l1b_path: Path, geo_path: Path,
                  volcano_lat: float, volcano_lon: float,
                  radius_km: float = 30.0,
                  vent_lat: float = None, vent_lon: float = None,
                  vent_radius_km: float = 4.0,
                  inner_radius_km: float | None = None,
                  exclude_zones: list = None,
                  active_water_bodies: list = None,
                  lbg_global_compatible: bool = False,
                  local_kernel_bg_compatible: bool = False,
                  lava_lake_magmatic: bool = False) -> dict | None:
    """
    Calculate VRP from a single VIIRS L1B granule.

    Args:
        l1b_path: Path to VNP02IMG or VJ102IMG file (.nc)
        geo_path: Path to VNP03IMG or VJ103IMG geolocation file (.nc)
        volcano_lat: Volcano reference latitude (degrees)
        volcano_lon: Volcano reference longitude (degrees)
        radius_km: Search radius for eruption-scale detection
        vent_lat: Latitude of active vent/fumarolic source (optional)
        vent_lon: Longitude of active vent/fumarolic source (optional)
        vent_radius_km: Tight search radius for weak fumarolic detection
        inner_radius_km: MIROVA-style visual classification radius. Detections
            with final_hotspot_dist_km <= inner_radius_km are tagged as "summit"
            (real anomaly, red); beyond → "far" (possible distant, gray). If
            None, distance_class is None.

    Returns dict with VRP values, or None if granule does not cover volcano.
    """
    # S151 D-10 (issue #813): RAMA DIURNA VIIRS, apagada por flag (ENABLE_DAYTIME_VIIRS).
    # POR QUÉ: MIROVA procesa VIIRS también de día (Campus et al. 2022, Sensors 22:1713, p. 16 §5
    # y p. 17 Tabla 4) con la columna diurna de la Tabla 1 de Coppola 2016a (p. 7): K1 = -0,6,
    # C1 = 0,02 y C2 = 15 en las dos ROI. De día el MIR suma luz solar reflejada y el NTI y el ETI
    # de toda la escena se vuelven más variables; el paper responde subiendo la vara, no corrigiendo
    # el Sol. Mecanismo: el mismo REBINDING LOCAL que process_modis.py usa desde S90: los nombres
    # de umbral se re-asignan como locales y cada call-site de abajo (bg_stats, caminos B y D,
    # primer y segundo pase, dual-ROI) toma el valor de la pasada sin editarlo uno por uno (A49).
    # Con el flag apagado `_umbrales_de_la_pasada` devuelve los mismos objetos globales del módulo,
    # de día y de noche: el procesador es bit a bit el anterior
    # (tests/test_rama_diurna_viirs_s151.py y el golden de tests/test_apagado_no_cambia_nada_s142.py).
    # Lo que de día queda como de noche porque el paper no da número: pipeline/diurno.py, PREGUNTAS.
    _TH = _umbrales_de_la_pasada(l1b_path.name, volcano_lat, volcano_lon)
    NTI_K1_NIGHT = _TH["nti_k1"]                      # noche -0,8 / día -0,6
    N_SIGMA_MIR_SUMMIT = _TH["n_sigma_summit"]        # noche 5 / día 15 (camino de BT, apagado)
    N_SIGMA_MIR_SCENE = _TH["n_sigma_scene"]          # noche 10 / día 15 (camino de BT, apagado)
    DNTI_CONTEXTUAL_C1 = _TH["c1"]                    # noche 0,003 / día 0,02
    DNTI_CONTEXTUAL_C1_SUMMIT = _TH["c1_summit"]      # noche 0,003 / día 0,02
    DNTI_CONTEXTUAL_C1_SCENE = _TH["c1_scene"]        # noche 0,010 / día 0,02
    C2_DNTI_SUMMIT_NIGHT = _TH["c2_dnti_summit"]      # noche 5 / día 15
    C2_DNTI_SCENE_NIGHT = _TH["c2_dnti_scene"]        # noche 10 / día 15
    C2_DETI_SUMMIT_NIGHT = _TH["c2_deti_summit"]      # noche 5 / día 15
    C2_DETI_SCENE_NIGHT = _TH["c2_deti_scene"]        # noche 10 / día 15
    VIIRS_C2_OVERRIDE_NIGHT = _TH["viirs_c2_override"]  # override nocturno; de día None
    _umbrales_diurnos = bool(_TH.get("dia", False))

    # S165 V375-E: vía «código MIROVA» para VIIRS 375 (pipeline/mirova_v750_codigo.py, FAMILIAS["VIIRS375"]). POR QUÉ:
    # V375-C midió que ver el volcán como lo ve MIROVA (el gránulo interpolado a su grilla de 375 m, su detector con la
    # caja C13 en el cráter, su fondo rellenado como fillmissing2 de MATLAB y la suma de todos los alertados) da la
    # magnitud de MIROVA al milésimo, donde K la da a dos tercios. Encendido en producción desde B1 (#974, S179); con el
    # flag apagado (guardia K, perfiles que lo declaran) no corre. Con el flag encendido y un volcán sin grilla, sigue K y el record lo dice
    # (`via_codigo_mirova: "sin_grilla"`), para que nadie lea K creyendo que es la vía (A118). El volcán se reconoce por
    # sus coordenadas de volcanoes.yaml, que run_pipeline ya pasa, como en VIIRS 750 y MODIS (la firma no cambia, GR1).
    _via_sin_grilla = False
    if ENABLE_V375_CODIGO_MIROVA:
        from . import mirova_v750_codigo as _MV
        _fam = _MV.FAMILIAS["VIIRS375"]
        volcan_nombre = _MV.volcan_por_coordenadas(volcano_lat, volcano_lon)
        if volcan_nombre is not None and _MV.grilla_del_volcan(volcan_nombre, paso_m=_fam["paso_m"],
                                                              clave_roi=_fam["clave_roi"]) is not None:
            _rad = _MV.leer_radiancia_l1b(l1b_path, bandas=_fam["bandas"])
            if _rad is None:
                # S190 (H03): sin una de las dos bandas la pasada no se pudo medir; no es una noche sin calor. El error
                # llega a run_pipeline como `error_procesamiento` y al revisor de errores del NRT, que lo pone rojo.
                raise ValueError(f"{l1b_path.name}: L1B sin la banda requerida por la vía código MIROVA: "
                                 f"{', '.join(_MV.bandas_ausentes_l1b(l1b_path, _fam['bandas']))}")
            _lat, _lon, _ang = _MV.leer_geo_l1b(geo_path)
            _rec = _MV.calcular_vrp_granulo(
                _rad, _lat, _lon, _ang, volcan_nombre,
                vent_lat if vent_lat is not None else volcano_lat,
                vent_lon if vent_lon is not None else volcano_lon,
                inner_radius_km, _sensor_label_from_filename(l1b_path.name), familia="VIIRS375")
            if _rec is None:
                return None
            _rec.update({"granule": l1b_path.name,
                         "product_version": product_version_from_granule(l1b_path.name),
                         "datetime_utc": _parse_datetime(l1b_path.name)})
            return _rec
        _via_sin_grilla = True

    bands = read_viirs_l1b(l1b_path)
    geo = read_viirs_geo(geo_path)

    # F70.2: sustrato geométrico. Con el flag apagado (operacional hoy) esta
    # rama no se ejecuta y el procesador es idéntico al anterior.
    if ENABLE_UTM_REGRID:
        bands, geo = _regrid_viirs_granule(bands, geo, volcano_lat, volcano_lon)

    lat = geo["lat"]
    lon = geo["lon"]
    # Área del píxel en el terreno (m²). POR QUÉ importa: el VRP es una radiancia por
    # unidad de área multiplicada por el área, así que este número escala la magnitud
    # directamente. Los tres modos y su precedencia viven en resolve_viirs_pixel_areas;
    # el operacional de hoy es nadir-fijo (A66/A67, clon literal MIROVA).
    pixel_areas = resolve_viirs_pixel_areas(
        geo["sensor_zenith"],
        NADIR_PIXEL_AREA_M2,
        lat,
        lon,
        geolocated=ENABLE_GEOLOCATED_PIXEL_AREA,
        nadir_fixed=ENABLE_NADIR_FIXED_PIXEL_AREA_VIIRS,
    )

    dist = haversine_km(volcano_lat, volcano_lon, lat, lon)

    # P3.1 S15 / S98: per-pixel distance from the detection anchor (the crater
    # vent_lat/lon; see geo_utils.get_detection_anchor). Used for dual-ROI
    # summit/scene. The grid/ROI extent below uses volcano_lat/lon, not this.
    if vent_lat is not None and vent_lon is not None:
        vent_dist_per_pixel = haversine_km(vent_lat, vent_lon, lat, lon)
    else:
        vent_dist_per_pixel = dist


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

    # S15 Tema E: bbox cuadrado (paridad MIROVA) en vez de circulo inscrito.
    # Recupera las esquinas del bbox 50x50 km (hasta ~35 km diagonal) donde
    # MIROVA publica detecciones que circulo radio 25 km perdia (Llaima
    # Conguillio a 28 km, Copahue lejanas, etc.).
    roi_mask = roi_mask_bbox(lat, lon, volcano_lat, volcano_lon, radius_km)
    bg_mask = (dist >= BG_INNER_KM) & (dist <= BG_OUTER_KM)

    if not np.any(roi_mask):
        return None

    # --- Cloud mask: exclude cold pixels using TIR band (I05) ---
    # Cloud tops are typically <260K. Excluding them prevents:
    #  (a) artificially low T_bg from cloudy background pixels
    #  (b) false negatives from cloudy ROI pixels hiding real anomalies
    # This is a simple threshold approach, no extra download needed.
    #
    # S125: el umbral sale del PERFIL, no de un literal. Antes era
    # `CLOUD_BT_THRESHOLD = 260.0` escrito a mano, así que este sensor ignoraba
    # `cloud_mask_bt_k` mientras MODIS sí la leía (process_modis.py:505,715).
    # Consecuencia: `MISSION.md` declara la máscara removida desde S27 (Laiolo
    # 2026: MIROVA no aplica "cloud-contamination automatic filtering") y seguía
    # viva en VIIRS 375 solamente.
    #
    # Medido en NdC jun-ago 2026: 15 de 88 noches quedaron CIEGAS, el filtro
    # descartó 13.200-17.300 píxeles del ROI contra ~1.100 en una noche normal,
    # dejando CERO fondo. En esas pasadas no queda registrado NI SIQUIERA el
    # t_max del cráter: se aplica a `roi_mask` además de `bg_mask`. A 3.200 m en
    # invierno austral la nieve irradia en el mismo rango que el tope de una nube
    # baja, así que el criterio no los distingue.
    #
    # ⚠️ S126, CORRECCIÓN. La versión anterior de este comentario decía que el
    # cambio era "NO-OP en producción a propósito" porque `mirova_equivalent.yaml`
    # fijaría `cloud_mask_bt_k: 260.0`. Es FALSO: ese YAML declara `0.0` desde S29
    # (`git log -S cloud_mask_bt_k`) y el PR #535 no lo tocó. O sea que al mergear
    # #535 la máscara de VIIRS 375 quedó APAGADA EN PRODUCCIÓN, no preservada.
    #
    # Medido sobre la data operacional a las ~15 h del merge (2 ciclos NRT), los
    # píxeles de fondo por pasada subieron y desaparecieron las noches ciegas:
    #   NdC 8.204 → 13.388 (mín 0 → 1.259) · Villarrica 7.473 → 14.038 (mín 0 →
    #   6.388) · Láscar 5.219 → 13.178 (mín 0 → 8.931).
    #
    # El destino es probablemente el correcto , `MISSION.md` y Laiolo 2026 dicen que
    # MIROVA NRT no filtra nubes, y el perfil lo declara así desde S29,  pero se
    # llegó sin la compuerta: el A/B que debía decidirlo corre recién en S126
    # (perfiles `_s125_cloudmask_{on,off}`), y ahora valida algo YA VIVO.
    # Detalle: docs/S126_CLOUDMASK_YA_ESTA_VIVA.md
    # Guards: tests/test_cloud_mask_from_profile_s125.py +
    #         tests/test_cloud_mask_operacional_s126.py
    CLOUD_BT_THRESHOLD = CLOUD_MASK_BT_K
    n_cloud_masked = 0
    cloud_free = None  # S112 default fuera del bloque I05 (lo consume el anillo Q3)
    if "I05" in bands:
        cloud_free = bands["I05"] >= CLOUD_BT_THRESHOLD
        cloud_free = cloud_free | np.isnan(bands["I05"])  # keep pixels without I05
        n_cloud_masked = int(np.sum(roi_mask & ~cloud_free & ~np.isnan(bands["I05"])))
        roi_mask = roi_mask & cloud_free
        bg_mask = bg_mask & cloud_free

    # --- NTI: Normalized Thermal Index (Coppola 2015) ---
    # NTI = (L_MIR - L_TIR) / (L_MIR + L_TIR) per-pixel
    # Anomaly when NTI_pixel > NTI_bg_median + NTI_threshold
    # This is MIROVA's primary detection method, filters solar contamination
    # and works contextually against local background.
    nti_max = float("nan")
    nti_bg = float("nan")
    nti_std = float("nan")
    n_nti_anomalous = 0
    # S46 drift #1b: inicializar nti=None aquí (antes del bloque I04+I05) para
    # que compute_bg_stats reciba un argumento válido aunque I05 no esté.
    # Cuando nti es None y enable_test1_k1_bg_exclude=False (default OFF),
    # compute_bg_stats opera como legacy. Cuando flag ON sin I05, levanta error
    # (configuración inválida, drift #1b requiere NTI para detectar K1 active).
    nti = None
    # S22.1 paridad MODIS schema (H_S21_11): diagnósticos siempre presentes
    # aunque no haya bandas válidas. Reseteados a valores reales en el path BT.
    roi_p95_diag = float("nan")
    t_max_dist_km_diag = float("nan")
    effective_threshold_diag = float("nan")

    if "I04" in bands and "I05" in bands:
        bt4 = bands["I04"]
        bt5 = bands["I05"]
        # Compute spectral radiance for NTI
        L_mir = bt_to_spectral_radiance(bt4, I04_LAMBDA)
        L_tir = bt_to_spectral_radiance(bt5, 11.450)
        valid_both = ~np.isnan(L_mir) & ~np.isnan(L_tir) & (L_mir + L_tir > 0)
        nti = np.full_like(L_mir, np.nan)
        nti[valid_both] = (L_mir[valid_both] - L_tir[valid_both]) / (L_mir[valid_both] + L_tir[valid_both])

        # Background NTI statistics
        bg_nti = nti[bg_mask & ~np.isnan(nti)]
        if len(bg_nti) >= 10:
            nti_bg = float(np.median(bg_nti))
            nti_std = float(np.std(bg_nti))
            nti_threshold = nti_bg + max(0.005, 3.0 * nti_std)

            # ROI NTI anomalies
            roi_nti = nti[roi_mask]
            roi_nti_valid = roi_nti[~np.isnan(roi_nti)]
            if len(roi_nti_valid) > 0:
                nti_max = float(np.max(roi_nti_valid))
                n_nti_anomalous = int(np.sum(roi_nti_valid > nti_threshold))

    # --- MIR channel I04 (3.74 um), high-temperature features ---
    # F1 (S9): Dual-PATH detection (logical OR), mirroring process_modis.py.
    # A pixel is hot if EITHER:
    #   (A) BT path: bt > t_bg + max(ANOMALY_THRESHOLD_K, N_SIGMA*std_bg)
    #   (B) NTI path: nti > NTI_K1_NIGHT  AND  bt > t_bg + NTI_BT_SANITY_K
    # The previous code AND-ed BT and NTI, which killed any pixel where
    # std_bg was inflated by clouds/orography even when NTI was clearly
    # anomalous (RF4 Villarrica, RF6 Tupungatito; see L7.2 / ROOT_CAUSE_S9).
    vrp_mir_mw = 0.0
    t_bg_i04 = float("nan")
    t_max_i04 = float("nan")
    std_bg_i04 = float("nan")  # S12: needed for vent-path sigma gating
    n_anomalous = 0
    n_bt_path = 0
    n_nti_path = 0
    n_nti_rel_path = 0
    # S16 fix: inicializar n_dnti_ctx_path aqui en vez de dentro del bloque
    # condicional, para evitar UnboundLocalError cuando "I04" no esta en bands
    # o len(bg_vals) < 10 (granules con poco data utilizable).
    n_dnti_ctx_path = 0
    n_eti_path = 0  # S37 H_D8_5, mismo motivo (paridad MODIS pattern).
    # S27: cluster aggregation defaults (mismo motivo: evitar UnboundLocalError
    # si rama "I04" no se ejecuta).
    n_hotspots_clustered = 0
    primary_cluster = None
    ctx_cluster_anchor = None  # S106 ancla honesta (snapshot cluster contextual)
    # S25 Path Test 1: defaults antes del bloque I04 (mismo patrón S16)
    test1_triggered = False
    test1_n_contrib = 0
    test1_k_obs = 0.0
    test1_centroid_lat = None
    test1_centroid_lon = None
    test1_L_bg_local = None  # S26 default outside I04 block
    # F53/S78 fix: test1_hot también necesita default. Sin esto, alguna rama
    # interna del bloque I04 puede llegar al hot_paths combiner kwarg test1_hot
    # antes de la asignación dentro del bloque, produciendo UnboundLocalError.
    # Detectado en sanity test S77 (1/14 granules VNP02IMG.A2026143.0648).
    # Inicialización efectiva (np.zeros_like) se hace defensivamente más abajo.
    test1_hot = None
    dnti_ctx_hot = None  # S99 default fuera del bloque I04 (Candidato C contextual)
    n_excluded_water = 0
    hotspot_lat = None
    hotspot_lon = None
    hotspot_dist_km = None
    anomaly_pixels = []   # All anomalous pixels with location + per-pixel VRP
    diag_L_bg_local = None  # S140 T7: sólo si actúa el kernel local
    # S142 D25: sólo se escriben al record con el flag ON (record idéntico con OFF).
    diag_L_bg_vecinos = None
    _bg_vecinos_n_sin_vecinos = 0
    # S46 drift23: first_pass_tests_2_and_3 diag (default outside I04 block).
    fp_diag = None
    # S46 Task 5 Drift #4, second_pass_adjacent recapture counter (default 0).
    n_second_pass_recapture = 0
    # S46 hotfix bug Task 2: n_bg_i04 pre-Task2 era len(bg_vals); ahora
    # compute_bg_stats retorna n_bg directamente. Default 0 evita
    # UnboundLocalError en return dict línea 1125 cuando I04 ausente.
    n_bg_i04 = 0
    # S71 D9 Opción C, default OFF cuando I04 no está presente (sin t_bg_i04
    # válido no se puede gatear). Mismo patrón que n_bt_path / n_nti_path.
    _path_d_cap_active = False

    if "I04" in bands:
        bt = bands["I04"]
        # S46 drift #1b: cuando ENABLE_TEST1_K1_BG_EXCLUDE, excluir pixels
        # Test 1 K1 active (NTI > -0.8 noche) del bg per Coppola 2016a:352-356.
        # Requiere nti (computed arriba si I05 disponible). Si nti is None y
        # flag OFF, compute_bg_stats opera como legacy.
        _t_bg_tmp, _std_bg_tmp, _n_bg_tmp = compute_bg_stats(
            bt=bt,
            bg_mask=bg_mask,
            nti=nti,
            nti_k1_threshold=NTI_K1_NIGHT,
            enable_test1_k1_bg_exclude=ENABLE_TEST1_K1_BG_EXCLUDE,
            min_bg_pixels=10,
        )
        n_bg_i04 = _n_bg_tmp  # S46 hotfix: save for return dict
        if _t_bg_tmp is not None:
            t_bg_i04 = _t_bg_tmp
            std_bg = _std_bg_tmp
            std_bg_i04 = std_bg  # S12: save for vent-path sigma gating
            # S15 Tema F: sigma-cap en eruption-path (paridad con MODIS,
            # cura Tupungatito recall 0.04). Sin cap, sigma_bg inflado por
            # glaciar/orografia (Tupungatito 5682m, Villarrica cono glaciar)
            # empujaba el threshold a 9-12 K, rechazando pixels reales
            # MIROVA a DeltaT=8-9 K. Cap a 7 K (default MIROVA) coincide
            # con el gate MODIS (process_modis.py linea 253).
            sigma_component = min(N_SIGMA_MIR * std_bg, MAX_SIGMA_COMPONENT_K)
            threshold_mir = max(ANOMALY_THRESHOLD_K, sigma_component)
            # S22.1 paridad MODIS: threshold efectivo es BT absoluto (t_bg + delta),
            # no el delta solo. process_modis.py:289 hace lo mismo.
            effective_threshold_diag = t_bg_i04 + threshold_mir

            roi_bt_full = np.where(roi_mask & ~np.isnan(bt), bt, np.nan)
            # S22.1 paridad MODIS: percentile 95 ROI + distancia al pixel más
            # caliente. Útiles para diagnosticar T4 (cráter sub-detección).
            roi_bt_valid_flat = roi_bt_full[~np.isnan(roi_bt_full)]
            if roi_bt_valid_flat.size >= 10:
                roi_p95_diag = float(np.percentile(roi_bt_valid_flat, 95))
            if np.any(~np.isnan(roi_bt_full)):
                flat_idx_max = np.nanargmax(roi_bt_full)
                r_max, c_max = np.unravel_index(flat_idx_max, roi_bt_full.shape)
                t_max_dist_km_diag = float(dist[r_max, c_max])

            # Path A: BT path (existing classic threshold)
            # S26: si ENABLE_DUAL_ROI_BT, usar threshold dual summit/scene
            # (Coppola 2016a Tabla 1) en lugar del N_SIGMA_MIR uniforme.
            if (ENABLE_DUAL_ROI_BT and inner_radius_km is not None
                    and vent_lat is not None and vent_lon is not None):
                bt_path_hot = dual_roi_bt_threshold(
                    bt=bt, roi_mask=roi_mask, dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
                    t_bg=t_bg_i04, std_bg=std_bg, inner_km=inner_radius_km,
                    n_sigma_summit=N_SIGMA_MIR_SUMMIT,
                    n_sigma_scene=N_SIGMA_MIR_SCENE,
                    anomaly_floor_k=ANOMALY_THRESHOLD_K,
                    max_sigma_cap_k=MAX_SIGMA_COMPONENT_K,
                )
            else:
                bt_path_hot = roi_mask & ~np.isnan(bt) & (bt > (t_bg_i04 + threshold_mir))
            # S40 cleanup paths viejos: desactivar bt_path_hot si flag OFF.
            if not ENABLE_BT_PATH_HOT:
                bt_path_hot = np.zeros_like(bt_path_hot, dtype=bool)

            # Path B: NTI path (Coppola 2015 Test 1, night).
            # Only valid if NTI was successfully computed (needs both I04+I05).
            if "I05" in bands and not np.isnan(nti_bg):
                nti_path_hot = (
                    roi_mask
                    & ~np.isnan(nti)
                    & ~np.isnan(bt)
                    & (nti > NTI_K1_NIGHT)
                    & (bt > (t_bg_i04 + NTI_BT_SANITY_K))
                )
            else:
                nti_path_hot = np.zeros_like(bt_path_hot)

            # Path C: NTI relative path (Session 11).
            # Uses the contextual NTI threshold (nti_bg + max(0.005, 3*sigma))
            # instead of the absolute NTI_K1_NIGHT floor. This detects weak
            # fumarolic signals (0.05-0.3 MW) where the NTI shifts by ~0.01
            # above background: too small for the -0.8 absolute floor but
            # clearly anomalous against the local sigma (~0.002-0.004).
            # Gated by enable_nti_relative_path (experimental only).
            if (ENABLE_NTI_RELATIVE_PATH
                    and "I05" in bands
                    and not np.isnan(nti_bg)
                    and len(bg_nti) >= 10):
                nti_rel_threshold = nti_bg + max(NTI_REL_MIN_FLOOR, NTI_REL_N_SIGMA * nti_std)
                nti_rel_hot = (
                    roi_mask
                    & ~np.isnan(nti)
                    & ~np.isnan(bt)
                    & (nti > nti_rel_threshold)
                    & (bt > (t_bg_i04 + NTI_BT_SANITY_K))
                )
                n_nti_rel_path = int(np.sum(nti_rel_hot))
            else:
                nti_rel_hot = np.zeros_like(bt_path_hot)

            # S71 D9 Opción A, gate atmosférico path D contextual.
            # Cirrus alto enfría t_bg_i04 → infla dNTI/dETI artificialmente.
            # Omitir el firing contextual (legacy path D + first-pass Tests 2&3)
            # cuando t_bg_i04 < min_k. Ver experiments/127_path_d_tbg_calibration/.
            _path_d_atm_gate_skip = (
                PATH_D_ATM_GATE_TBG_MIN_K is not None
                and not np.isnan(t_bg_i04)
                and t_bg_i04 < PATH_D_ATM_GATE_TBG_MIN_K
            )

            # Path D: dNTI contextual 8-vecinos (P3.2 + P3.1 S15, Coppola 2016a).
            # P3.2: anomaly requires the pixel to stand out from its immediate
            # neighbors, not from the ring average -- immune to uniformly warm
            # terrain (Lastarria hidrotermal, ratio 19.87 pre-P3.2).
            # P3.1: when enabled + inner_radius_km set, use dual-ROI thresholds:
            # summit (dist<=inner) C1=0.003 sensible; scene C1=0.010 strict.
            # Necesario para Lastarria: Path D solo capturaba 55% pixels en
            # 15-25 km (Lazufre, termico real pero MIROVA descarta).
            # n_dnti_ctx_path ya inicializado a 0 antes del bloque (S16 fix).
            if (ENABLE_DNTI_CONTEXTUAL_PATH
                    and "I05" in bands
                    and not np.isnan(nti_bg)
                    and not _path_d_atm_gate_skip):
                # S72 F2.3: Coppola 2016a SP 426.5 §267-273 también aplican a
                # path D contextual cuando el flag está ON. Default mantiene
                # comportamiento post-F1.2.a operacional.
                if ENABLE_DNTI_DUAL_ROI and inner_radius_km is not None:
                    dnti_ctx_hot = dual_roi_contextual_dnti_hot_mask(
                        nti=nti, bt=bt, roi_mask=roi_mask,
                        dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
                        t_bg=t_bg_i04,
                        c1_summit=DNTI_CONTEXTUAL_C1_SUMMIT,
                        c1_scene=DNTI_CONTEXTUAL_C1_SCENE,
                        inner_km=inner_radius_km,
                        bt_sanity_k=NTI_BT_SANITY_K,
                        apply_unsuitable_filters=ENABLE_UNSUITABLE_FILTERS_267_273,
                    )
                else:
                    dnti_ctx_hot = contextual_dnti_hot_mask(
                        nti=nti, bt=bt, roi_mask=roi_mask,
                        t_bg=t_bg_i04,
                        c1=DNTI_CONTEXTUAL_C1,
                        bt_sanity_k=NTI_BT_SANITY_K,
                        apply_unsuitable_filters=ENABLE_UNSUITABLE_FILTERS_267_273,
                    )
                n_dnti_ctx_path = int(np.sum(dnti_ctx_hot))
            else:
                dnti_ctx_hot = np.zeros_like(bt_path_hot)

            # Path Test 1: integrated-ROI MIR (Coppola 2015 §2.2 Eq.1).
            # Suma el exceso de radiancia MIR sobre la ROI vent y compara
            # contra σ_bg propagado (cae como √N). Detecta señales sub-pixel
            # espacialmente extendidas (lava lake Villarrica 0.05-0.21 MW)
            # que los paths per-pixel pierden porque ningún pixel rompe
            # threshold absoluto pero su suma integrada sí. POC S25 (6/6
            # refs Villarrica disparan vs 0/6 con paths actuales).
            test1_hot = np.zeros_like(bt_path_hot)
            test1_triggered = False
            test1_n_contrib = 0
            test1_k_obs = 0.0
            test1_centroid_lat = None
            test1_centroid_lon = None
            test1_L_bg_local = None  # S26 para recompute VRP test1-only
            if (ENABLE_TEST1_PATH
                    and vent_lat is not None and vent_lon is not None):
                if ENABLE_TEST1_NTI_INTEGRAL:
                    # S104 V2: Test1 integra exceso de NTI (MIR−TIR), no MIR absoluto.
                    # Cancela el gradiente topográfico de los nevados (valle tibio = NTI
                    # plano → no dispara; lava débil = NTI elevado en cráter → dispara
                    # ahí). El VRP usa L_bg_mir sobre los píxeles NTI-elegidos.
                    # docs/AUDIT_S104_VIIRS_POSITION_OFFSET.md.
                    # S105: fondo LOCAL sobre NTI (realineamiento MIROVA Eq.13) cuando
                    # el flag está ON; si no, fondo del anillo entero (V2). A49.
                    _local_bg = ((TEST1_LOCAL_BG_RING_IN_KM, TEST1_LOCAL_BG_RING_OUT_KM)
                                 if ENABLE_TEST1_LOCAL_BG_NTI else None)
                    test1_res = compute_test1_nti(
                        bt_mir=bt, bt_tir=bt5, lat=lat, lon=lon,
                        vent_lat=vent_lat, vent_lon=vent_lon,
                        lambda_mir_um=I04_LAMBDA, lambda_tir_um=11.450,
                        roi_km=TEST1_ROI_KM,
                        inner_ring_km=TEST1_INNER_RING_KM,
                        k_sigma=TEST1_K_SIGMA,
                        local_bg_ring_km=_local_bg,
                        min_local_bg_pixels=TEST1_MIN_LOCAL_BG_PIXELS,
                    )
                else:
                    # S104 V1 (REFUTADO por A/B, flag default OFF), co-validación NTI
                    # per-píxel: apaga el Test1 (señal difusa sin firma per-píxel).
                    test1_nti_mask = None
                    if ENABLE_TEST1_NTI_COVALIDATION:
                        test1_nti_mask = np.asarray(nti_rel_hot, dtype=bool) | np.asarray(
                            dnti_ctx_hot, dtype=bool)
                    test1_res = compute_test1_mir(
                        bt=bt, lat=lat, lon=lon,
                        vent_lat=vent_lat, vent_lon=vent_lon,
                        lambda_um=I04_LAMBDA,
                        roi_km=TEST1_ROI_KM,
                        inner_ring_km=TEST1_INNER_RING_KM,
                        k_sigma=TEST1_K_SIGMA,
                        mir_relative=TEST1_MIR_RELATIVE,
                        nti_hot_mask=test1_nti_mask,
                    )
                test1_triggered = test1_res["triggered"]
                test1_k_obs = test1_res["k_sigma_observed"]
                if test1_triggered:
                    test1_hot = test1_res["mask_contributing"]
                    test1_n_contrib = test1_res["n_contributing"]
                    test1_centroid_lat = test1_res.get("centroid_lat")
                    test1_centroid_lon = test1_res.get("centroid_lon")
                    # L_bg local del ring 1-3km para recompute del VRP Wooster. En modo
                    # NTI (V2) el VRP usa L_bg_mir (radiancia MIR del anillo) sobre los
                    # píxeles NTI-elegidos; en modo MIR usa L_bg.
                    test1_L_bg_local = (test1_res.get("L_bg_mir")
                                        if ENABLE_TEST1_NTI_INTEGRAL
                                        else test1_res.get("L_bg"))

            # S37 H_D8_5: path ETI cuadrático scene-wide VIIRS I04/I05.
            # I04 (3.74 μm MIR) + I05 (11.45 μm TIR) entran al cómputo de
            # NTI / NTI_app. Tests 2 ∧ 3 sobre dNTI/dETI (8-vecinos).
            # Opcional second-pass que recapture marginales contaminados.
            eti_path_hot = np.zeros_like(bt_path_hot, dtype=bool)
            n_eti_path = 0
            if (ENABLE_ETI_QUADRATIC_SCENE
                    and inner_radius_km is not None
                    and vent_lat is not None and vent_lon is not None
                    and not np.isnan(nti_bg)):
                _, nti_app_viirs = compute_nti_and_nti_app(
                    rad_mir=L_mir,
                    bt_tir=bt5,
                    lambda_mir_um=I04_LAMBDA,
                    lambda_tir_um=11.450,
                )
                mask_valid_eti = (
                    roi_mask
                    & ~np.isnan(nti) & ~np.isnan(nti_app_viirs)
                    & ~np.isnan(bt)
                )
                eti_2d = compute_eti_scene_quadratic(
                    nti, nti_app_viirs, mask_valid_eti,
                )
                # A118 (S149): la geometria del ROI1 sale de un solo lugar. Con el flag de la caja
                # apagado `_roi1_mask` es None y esto ES el circulo de siempre; encendido, la caja
                # llega tambien a este pase y no solo al primero (antes el segundo pase la deshacia).
                is_summit = roi1_summit_mask(vent_dist_per_pixel, inner_radius_km, _roi1_mask)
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
                # D22 (S142): este camino son los Tests 2 y 3 del paper (vía second_pass_adjacent
                # con el conjunto vacío); con el flag ON pierde la compuerta igual que el primer
                # pase. Inerte en producción: ENABLE_ETI_QUADRATIC_SCENE = False.
                _eti_gate_bt = (np.ones_like(bt, dtype=bool) if ENABLE_TESTS_23_NO_BT_GATE_VIIRS375
                                else (bt > (t_bg_i04 + NTI_BT_SANITY_K)))
                eti_path_hot = (eti_path_hot & roi_mask & ~np.isnan(bt)
                                & _eti_gate_bt)
                n_eti_path = int(np.sum(eti_path_hot))

            # F53/S78 guard: si alguna rama interna saltó la asignación de
            # test1_hot dentro del bloque I04, reinicializar a zeros con la
            # shape de bt_path_hot (garantizado initialized aquí por flow).
            # Sin esto: UnboundLocalError o pasar None a combine_hot_paths
            # (cuya firma exige np.ndarray).
            if test1_hot is None:
                test1_hot = np.zeros_like(bt_path_hot)
            hot_mask_2d = combine_hot_paths(
                bt_path_hot=bt_path_hot,
                nti_path_hot=nti_path_hot,
                dnti_ctx_hot=dnti_ctx_hot,
                test1_hot=test1_hot,
                nti_rel_hot=nti_rel_hot,
                eti_path_hot=eti_path_hot,
                enable_test1_k1_retire_from_hot_mask=ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK,
            )

            # S46 Drift #2+#3, first-pass Tests 2 ∧ 3 (Coppola 2016a SP426.5:316-325).
            # Reemplaza hot_mask_2d con la conjunción Test 2 ∧ Test 3 + dual-ROI Tabla 2.
            # Paths legacy se calcularon arriba (diag) pero no contribuyen cuando ON.
            n_first_pass = 0
            # S120 (cacería): L_mir/bt5 solo existen si el granule trae I04 e I05
            # (bloque línea ~613); este gate estaba dentro de `if "I04" in bands`
            # solo → NameError con granule I04-sin-I05.
            if (ENABLE_FIRST_PASS_TESTS_2_AND_3
                    and "I05" in bands
                    and inner_radius_km is not None
                    and not np.isnan(t_bg_i04)
                    and not _path_d_atm_gate_skip):
                _, nti_app_fp = compute_nti_and_nti_app(
                    rad_mir=L_mir,
                    bt_tir=bt5,
                    lambda_mir_um=I04_LAMBDA,
                    lambda_tir_um=11.450,
                )
                # S46 Task 6 Variante 13, override C2 con Di Bella n=12 (solo VIIRS).
                # S46 Ronda 2: C1/C2 summit override (los 3 sensores).
                # Precedencia: VIIRS_C2_OVERRIDE_NIGHT > C2_SUMMIT_OVERRIDE > defaults Tabla 1.
                _c1_sum = C1_SUMMIT_OVERRIDE if C1_SUMMIT_OVERRIDE is not None else DNTI_CONTEXTUAL_C1_SUMMIT
                if VIIRS_C2_OVERRIDE_NIGHT is not None:
                    _c2_summit_v13 = VIIRS_C2_OVERRIDE_NIGHT
                    _c2_scene_v13 = VIIRS_C2_OVERRIDE_NIGHT
                elif C2_SUMMIT_OVERRIDE is not None:
                    _c2_summit_v13 = C2_SUMMIT_OVERRIDE
                    _c2_scene_v13 = C2_DNTI_SCENE_NIGHT
                else:
                    _c2_summit_v13 = C2_DNTI_SUMMIT_NIGHT
                    _c2_scene_v13 = C2_DNTI_SCENE_NIGHT
                # S72 F1.2: pasar Test 1 K1 mask como unsuitable bg si flag
                # retire ON (Coppola 2016a SP 426.5 §298-300).
                _test1_mask_for_fp = (
                    nti_path_hot if ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK else None
                )
                # S72 F2.3: floors §267-273 controlables vía flag.
                _unsuit_dnti = -0.1 if ENABLE_UNSUITABLE_FILTERS_267_273 else -np.inf
                _unsuit_deti = -0.1 if ENABLE_UNSUITABLE_FILTERS_267_273 else -np.inf
                fp_hot, fp_diag = first_pass_tests_2_and_3(
                    nti=nti, nti_app=nti_app_fp, bt=bt,
                    roi_mask=roi_mask, dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
                    t_bg=t_bg_i04, bt_sanity_k=NTI_BT_SANITY_K,
                    c1_dnti_summit=_c1_sum,
                    c1_deti_summit=_c1_sum,
                    c2_dnti_summit=_c2_summit_v13,
                    c2_deti_summit=_c2_summit_v13,
                    inner_km=inner_radius_km,
                    c1_dnti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                                   if ENABLE_DUAL_ROI_FIRST_PASS else None),
                    c1_deti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                                   if ENABLE_DUAL_ROI_FIRST_PASS else None),
                    c2_dnti_scene=(_c2_scene_v13
                                   if ENABLE_DUAL_ROI_FIRST_PASS else None),
                    c2_deti_scene=(_c2_scene_v13
                                   if ENABLE_DUAL_ROI_FIRST_PASS else None),
                    test1_mask=_test1_mask_for_fp,
                    unsuitable_dnti_floor=_unsuit_dnti,
                    unsuitable_deti_floor=_unsuit_deti,
                    use_prose_branch=ENABLE_TESTS_23_PROSE_BRANCH,
                    # D22 (S142): la fórmula de los Tests 2 y 3 (Coppola 2016a p. 7) no tiene
                    # compuerta de temperatura. El segundo pase nunca la tuvo (S138).
                    apply_bt_gate=not ENABLE_TESTS_23_NO_BT_GATE_VIIRS375,
                )
                hot_mask_2d = fp_hot
                n_first_pass = fp_diag["n_first_pass_pixels"]

            # S46 Task 5 Drift #4, second_pass_adjacent recapture
            # (paper SP426.5:347-356). Tras el first-pass, recompute dNTI/dETI
            # excluyendo active pixels del 8-vecino mean → recaptura pixels
            # marginales adyacentes que el first-pass perdió por contaminación.
            if (ENABLE_SECOND_PASS_ADJACENT
                    and ENABLE_FIRST_PASS_TESTS_2_AND_3
                    and fp_diag is not None
                    and inner_radius_km is not None
                    and not np.isnan(t_bg_i04)):
                eti_for_second_pass = fp_diag.get("eti")
                if eti_for_second_pass is not None:
                    # A118 (S149): la geometria del ROI1 sale de un solo lugar. Con el flag de la caja
                    # apagado `_roi1_mask` es None y esto ES el circulo de siempre; encendido, la caja
                    # llega tambien a este pase y no solo al primero (antes el segundo pase la deshacia).
                    is_summit_mask = roi1_summit_mask(vent_dist_per_pixel, inner_radius_km, _roi1_mask)
                    # S46 Task 6 + Ronda 2, override C1/C2 también en second-pass.
                    if VIIRS_C2_OVERRIDE_NIGHT is not None:
                        _c2_summit_sp = VIIRS_C2_OVERRIDE_NIGHT
                        _c2_scene_sp = VIIRS_C2_OVERRIDE_NIGHT
                    elif C2_SUMMIT_OVERRIDE is not None:
                        _c2_summit_sp = C2_SUMMIT_OVERRIDE
                        _c2_scene_sp = C2_DNTI_SCENE_NIGHT
                    else:
                        _c2_summit_sp = C2_DNTI_SUMMIT_NIGHT
                        _c2_scene_sp = C2_DNTI_SCENE_NIGHT
                    final_active_mask = second_pass_adjacent(
                        nti=nti, eti=eti_for_second_pass,
                        active_mask=hot_mask_2d,
                        c1_dnti=_c1_sum,
                        c1_deti=_c1_sum,
                        c2_dnti=_c2_summit_sp,
                        c2_deti=_c2_summit_sp,
                        is_summit=(is_summit_mask
                                   if ENABLE_DUAL_ROI_SECOND_PASS else None),
                        c1_dnti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                                       if ENABLE_DUAL_ROI_SECOND_PASS else None),
                        c1_deti_scene=(DNTI_CONTEXTUAL_C1_SCENE
                                       if ENABLE_DUAL_ROI_SECOND_PASS else None),
                        c2_dnti_scene=(_c2_scene_sp
                                       if ENABLE_DUAL_ROI_SECOND_PASS else None),
                        c2_deti_scene=(_c2_scene_sp
                                       if ENABLE_DUAL_ROI_SECOND_PASS else None),
                        conditioned=ENABLE_SECOND_PASS_CONDITIONED,
                        use_prose_branch=ENABLE_TESTS_23_PROSE_BRANCH,
                    )
                    # S85 F-S81-B': gate intra-radio sobre pixels NUEVOS del
                    # second pass. Default OFF; ON via profile A/B. Ver
                    # docs/F_S81_B_PRIME_SECOND_PASS_GATE.md.
                    if ENABLE_SECOND_PASS_INTRA_RADIO_GATE:
                        final_active_mask = apply_second_pass_intra_radio_gate(
                            first_pass_mask=hot_mask_2d,
                            final_active_mask=final_active_mask,
                            vent_dist_per_pixel=vent_dist_per_pixel,
                            inner_radius_km=inner_radius_km,
                            enabled=True,
                        )
                    n_second_pass_recapture = int(
                        np.sum(final_active_mask & ~hot_mask_2d))
                    hot_mask_2d = final_active_mask

            # S33 Driver B Phase 2, filtro dual-ROI 5σ summit / 10σ scene a
            # la mask final combinada (Coppola 2016a Tabla 1). Pixels que
            # entraron via dNTI/NTI/Test1 pero no superan BT > t_bg + 5σ summit
            # (o 10σ scene) son removidos del cluster reportado. Garantiza que
            # cualquier pixel sumado al VRP supere el gate de magnitud absoluta.
            if (ENABLE_FINAL_PIXEL_FILTER and inner_radius_km is not None
                    and not np.isnan(t_bg_i04) and not np.isnan(std_bg_i04)):
                final_thr_mask = dual_roi_bt_threshold(
                    bt=bt,
                    roi_mask=np.ones_like(bt, dtype=bool),
                    dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
                    t_bg=t_bg_i04, std_bg=std_bg_i04,
                    inner_km=inner_radius_km,
                    n_sigma_summit=N_SIGMA_MIR_SUMMIT,
                    n_sigma_scene=N_SIGMA_MIR_SCENE,
                    anomaly_floor_k=ANOMALY_THRESHOLD_K,
                    max_sigma_cap_k=MAX_SIGMA_COMPONENT_K,
                )
                hot_mask_2d = hot_mask_2d & final_thr_mask

            # S71 D9 Opción B, co-validación path D contextual. Cuando ON, el
            # firing contextual (first_pass / dnti_ctx / Test 1) solo cuenta si
            # BT path O NTI path también dispararon. Si los paths "duros" no
            # vieron nada → descartar la contribución contextual (probable cirrus FP).
            if PATH_D_REQUIRES_COVALIDATION:
                _ctx_only = (not np.any(bt_path_hot)) and (not np.any(nti_path_hot))
                if _ctx_only:
                    hot_mask_2d = np.zeros_like(hot_mask_2d)

            # S16 P3.6: filtrar pixels en exclude_zones (cuerpos de agua/salares
            # irradiando calor nocturno que bbox 50x50 km incluye -> FPs masivos).
            # Whitelist active_water_bodies preserva (lagos crateres activos).
            # S27 T3: guard ENABLE_EXCLUDE_ZONES, en _mirova_literal queda en
            # False (parche no documentado en papers MIROVA).
            exclude_zones, active_water_bodies = guard_exclude_zones(
                exclude_zones, active_water_bodies, enabled=ENABLE_EXCLUDE_ZONES)
            n_excluded_water = 0
            if exclude_zones:
                hot_mask_2d, n_excluded_water = filter_hot_mask(
                    hot_mask_2d, lat, lon, exclude_zones, active_water_bodies)

            n_bt_path = int(np.sum(bt_path_hot))
            n_nti_path = int(np.sum(nti_path_hot))

            # S71 D9 Opción C, predicado para cap magnitud path D contextual-only.
            # Activo cuando firing solo contextual (BT/NTI duros = 0) AND t_bg
            # bajo umbral cirrus. Se aplica en cada sitio donde primary_cluster
            # se asigna (eruption inicial + Test 1 recompute).
            _path_d_cap_active = (
                PATH_D_ONLY_CAP_MW is not None
                and PATH_D_ONLY_CAP_TBG_MAX_K is not None
                and not np.isnan(t_bg_i04)
                and n_bt_path == 0
                and n_nti_path == 0
                and t_bg_i04 < PATH_D_ONLY_CAP_TBG_MAX_K
            )

            hot_rows, hot_cols = np.where(hot_mask_2d)
            n_anomalous = len(hot_rows)

            # S27: cluster aggregation alineado con MIROVA n_hotspots
            # (Coppola 2016a connectivity ~1km). Cierre divergencia D1.
            # S27: cluster aggregation se mueve abajo (post per_pixel_vrp_mw)
            # para incluir vrp_mw del cluster contiguo principal.

            if n_anomalous > 0:
                hotpix_bt = bt[hot_rows, hot_cols]
                L_hot = bt_to_spectral_radiance(hotpix_bt, I04_LAMBDA)

                # S58 H_S57_LOCAL_KERNEL: cuando flag ON, usar background local
                # kernel 3x3 alrededor de cada hot pixel (Coppola 2024 L1129
                # literal). Caso contrario fallback al t_bg_i04 global del ring
                # 5-25km (comportamiento legacy).
                # S59 H_S58_PER_VOL: combinar profile flag con field per-vol
                # local_kernel_bg_compatible. Solo aplica si AMBOS true. Evita
                # regresion Tupungatito (ring frio por glaciar, kernel local
                # empeoraria, gradiente p10 < BT_hot). Vols candidatos opt-in:
                # Villarrica (lago N), Copahue (El Agrio activo), Planchon
                # (laguna crater), Llaima (lago Conguillio).
                if ENABLE_LOCAL_KERNEL_BG and local_kernel_bg_compatible:
                    # Lista de t_bk per hot pixel (NaN si todos vecinos invalidos)
                    t_bk_local = compute_local_background(
                        bt, list(hot_rows), list(hot_cols), kernel_size=3
                    )
                    t_bk_arr = np.array(t_bk_local, dtype=np.float64)
                    # Fallback a t_bg_i04 global cuando local es NaN
                    if not np.isnan(t_bg_i04):
                        t_bk_arr = np.where(np.isnan(t_bk_arr), t_bg_i04, t_bk_arr)
                    L_bg = bt_to_spectral_radiance(t_bk_arr, I04_LAMBDA)
                    diag_L_bg_local = redondear_diag(float(np.nanmedian(L_bg)))  # S140 T7: fondo local que se resta
                else:
                    L_bg = bt_to_spectral_radiance(np.float64(t_bg_i04), I04_LAMBDA)

                # D25 (S142): fondo = media de la radiancia de los vecinos NO alertados de cada
                # píxel alertado (Coppola 2016a ec. 6; Fernandina 2025 p. 9; Campus 2024 p. 3).
                # POR QUÉ: en la cumbre nevada, de noche, la mediana del anillo 5-25 km es valle
                # tibio y deja al cráter con exceso negativo, recortado a 0,0 MW. Va DESPUÉS del
                # bloque de arriba a propósito: su resultado es el respaldo del píxel sin vecinos
                # no alertados, y así no se mueven las líneas que vigila
                # tests/test_fondo_persistido_s140.py. Los alertados son hot_mask_2d entero.
                if ENABLE_VRP_BG_NEIGHBOR_MEAN_VIIRS375:
                    L_bg, _n_sin = vrp_bg_neighbor_mean_v375(
                        bt, hot_mask_2d, hot_rows, hot_cols, L_bg,
                        max_half_px=VRP_BG_NEIGHBOR_MAX_HALF_PX)
                    _bg_vecinos_n_sin_vecinos += _n_sin
                    diag_L_bg_vecinos = redondear_diag(float(np.nanmedian(L_bg)))

                # S26: clip a 0, Wooster requiere ΔL ≥ 0 por física.
                # Bug detectado cuando Test 1 (path D nuevo) o NTI agregaba
                # pixels hot vs L_bg LOCAL (3km) pero más fríos que t_bg_i04
                # GLOBAL (anillo 5-25km). VRP_MIR salía negativo (-26 MW).
                # Fix: pixel "hot" pero L_hot < L_bg no contribuye.
                delta_L = np.maximum(L_hot - L_bg, 0.0)
                # Per-pixel area accounts for scan-angle elongation.
                hotpix_area = pixel_areas[hot_rows, hot_cols]
                per_pixel_vrp_mw = hotpix_area * WOOSTER_COEFF * delta_L / 1e6
                vrp_mir_mw = float(np.sum(per_pixel_vrp_mw))
                # F50/S77 fix Opción A: aplicar cap D9 también a vrp_mir_mw
                # scene-wide (no solo al cluster summit). 94 records VIIRS
                # afectados pre-fix por bug arquitectural. Ver doc F50.
                vrp_mir_mw = apply_d9_scene_cap(
                    vrp_mir_mw, _path_d_cap_active, PATH_D_ONLY_CAP_MW)

                # Build list of TOP-100 anomalous pixels sorted by VRP (descending).
                # S26: cap a 100 para evitar bloat JSON (>100MB GitHub limit).
                # Records eruptivos típicamente tienen 1000-4000 pixels; los top
                # 100 capturan >95% de la señal VRP y bastan para visualización.
                # n_anomalous_pixels conserva el count total.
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
                        "dist_km": round(float(dist[r, c]), 2),
                        "bt_k": round(float(hotpix_bt[idx]), 2),
                        "vrp_mw": round(float(per_pixel_vrp_mw[idx]), 4),
                    })

                # Primary hotspot = highest VRP pixel
                hotspot_lat = anomaly_pixels[0]["lat"]
                hotspot_lon = anomaly_pixels[0]["lon"]
                hotspot_dist_km = anomaly_pixels[0]["dist_km"]

                # S27: cluster aggregation con vrp_mw del cluster principal
                # (Coppola 2016a). Cierre D1. Construimos mapa 2D de VRPs y
                # agrupamos componentes conexos 8-vec.
                vrp_per_pixel_2d = np.zeros_like(hot_mask_2d, dtype=float)
                vrp_per_pixel_2d[hot_rows, hot_cols] = per_pixel_vrp_mw
                _vlat = vent_lat if vent_lat is not None else volcano_lat
                _vlon = vent_lon if vent_lon is not None else volcano_lon
                # S38 D8 fix: cluster selection vent-anchored.
                _cluster_strategy = ("vent_anchored"
                                      if (ENABLE_VENT_ANCHORED_CLUSTERING
                                          and inner_radius_km is not None)
                                      else "vrp_max")
                _cluster_inner = (inner_radius_km
                                   if _cluster_strategy == "vent_anchored"
                                   else None)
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
                    # S126: corona Eq.6 (Coppola 2016a) en el path CONTEXTUAL.
                    # POR QUÉ ACÁ Y NO SÓLO EN TEST 1: el primer cableado (#539) puso
                    # la corona sólo en el bloque Test 1, y el A/B salió idéntico al
                    # control en los 5 volcanes. El diagnóstico: de las 80 noches que
                    # se comparan contra MIROVA, 77 vienen de ESTE path y sólo 3 del
                    # Test 1, así que la corona no llegaba adonde se mide. Es el mismo
                    # modo de falla que el brazo A de S125. MODIS la tiene justamente
                    # acá (process_modis.py:1049), no en su bloque Test 1, se había
                    # replicado el bloque equivocado.
                    # Acá el fondo es `t_bg_i04`, el anillo GLOBAL 5-25 km, que en los
                    # nevados cae sobre el valle tibio de baja altitud y no representa
                    # el entorno del cluster (A69). La Eq.6 usa la corona inmediata.
                    # Flag-OFF default (A45), mismo flag que el bloque Test 1.
                    _corona_degraded = None
                    _vrp_c, _corona_degraded, _corona_pix = apply_corona_magnitude_v375(
                        _vrp_c, bt, pixel_areas, _c["pixel_indices"], hot_mask_2d,
                        enabled=ENABLE_LOCAL_CLUSTER_MAGNITUDE_VIIRS375,
                        mode=LOCAL_CLUSTER_MAG_MODE,
                        ring_px=LOCAL_CLUSTER_MAG_RING_PX,
                        min_corona=LOCAL_CLUSTER_MAG_MIN_CORONA,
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
                    # F52-B S77 (A45): single-pixel mode régimen sub-MW.
                    # S127: los VRP por píxel tienen que salir del MISMO fondo que
                    # produjo `pc.vrp_mw`. Si la corona aplicó, el array regional
                    # `vrp_per_pixel_2d` quedó obsoleto y alimentar al modo con él
                    # revierte el recompute (1.164 de 1.179 records en el A/B S126).
                    _pix_vrps = (_corona_pix if _corona_pix is not None else
                                 [float(vrp_per_pixel_2d[_i, _j])
                                  for (_i, _j) in _c["pixel_indices"]])
                    primary_cluster = apply_single_pixel_mode(
                        primary_cluster, _pix_vrps,
                        enabled=ENABLE_SINGLE_PIXEL_SUB_MW_MODE,
                        threshold_mw=SUB_MW_REGIME_THRESHOLD_MW,
                        max_pixels=SINGLE_PIXEL_MAX_CLUSTER_PIXELS,
                    )
                    # S106 ancla honesta: snapshot del cluster CONTEXTUAL.
                    # Con first-pass ON, hot_mask_2d = Tests 2∧3 (+second pass)
                    # SIN píxeles Test1 → este cluster es la posición MIROVA-real.
                    # El recompute S31+ (src=test1) pisa primary_cluster más
                    # abajo; preservamos la copia para la cascada del ancla.
                    if ENABLE_HONEST_ANCHOR and primary_cluster is not None:
                        ctx_cluster_anchor = dict(primary_cluster)

            valid_roi = roi_bt_full[~np.isnan(roi_bt_full)]
            t_max_i04 = float(np.max(valid_roi)) if len(valid_roi) else float("nan")

    # --- TIR channel I05 (11.45 um), TIRVolcH, low-temperature features ---
    vrp_tir_mw = 0.0
    t_max_i05 = float("nan")
    vrptir_aveni_diag = None  # F31 A2, populated solo si ENABLE_VRPTIR_AVENI

    if "I05" in bands:
        bt5 = bands["I05"]
        bg_vals5 = bt5[bg_mask & ~np.isnan(bt5)]
        if len(bg_vals5) >= 10:
            t_bg_i05 = float(np.median(bg_vals5))
            std_bg5 = float(np.std(bg_vals5))
            # F46 (S77, A45), Opción A+B: gate consistencia MIR/NTI sobre
            # hot_mask_2d (MIR/NTI final post-paths) + threshold subido a
            # max(3K, 6σ). Cuando flag OFF, comportamiento legacy max(0.5, 4σ)
            # sin gate. Ver docs/F46_VRP_TIR_BUG_S76.md §5.3.
            threshold_tir = max(VRP_TIR_FLOOR_K, VRP_TIR_N_SIGMA * std_bg5) \
                if ENABLE_VRP_TIR_CONSISTENCY_GATE \
                else max(TIR_THRESHOLD_K, N_SIGMA_TIR * std_bg5)
            # Use 2D mask so we can pull per-pixel areas (scan-angle corrected)
            hot5_mask_2d = roi_mask & ~np.isnan(bt5) & (bt5 > (t_bg_i05 + threshold_tir))
            # hot_mask_mir = hot_mask_2d post-paths MIR/NTI (post exclusion_zones,
            # before clustering). Si el bloque eruption-path no se ejecutó (no
            # I04 / no eruption_path) usar máscara vacía → triggera gate A.
            hot_mask_mir_ref = locals().get(
                "hot_mask_2d", np.zeros_like(hot5_mask_2d, dtype=bool)
            )
            vrp_tir_mw = _compute_vrp_tir_with_gate(
                bt5=bt5,
                roi_mask=roi_mask,
                pixel_areas=pixel_areas,
                t_bg_i05=t_bg_i05,
                std_bg5=std_bg5,
                hot_mask_mir=hot_mask_mir_ref,
                tir_floor_k=VRP_TIR_FLOOR_K,
                n_sigma_tir=VRP_TIR_N_SIGMA,
                enable_gate=ENABLE_VRP_TIR_CONSISTENCY_GATE,
                legacy_floor_k=TIR_THRESHOLD_K,
                legacy_n_sigma=N_SIGMA_TIR,
                enable_output=ENABLE_VRP_TIR_OUTPUT,
            )
            roi_bt5 = bt5[roi_mask]
            valid_roi5 = roi_bt5[~np.isnan(roi_bt5)]
            t_max_i05 = float(np.max(valid_roi5)) if len(valid_roi5) else float("nan")

            # F31 A2: VRPTIR Aveni 2025 GRL diagnostic-only (opt-in).
            # Devuelve None salvo que ENABLE_VRPTIR_AVENI=True. NO entra a
            # clasificación summit/far ni a final_hotspot_*. Pixels usados =
            # subset del hot_mask TIR existente ∩ rango 300-600 K. Proxy
            # TIRVolcH para piloto S76 (Lastarria/Copahue/PP, A5).
            vrptir_aveni_diag = _compute_vrptir_aveni_diagnostic(
                bt5, hot5_mask_2d, t_bg_i05)

    # --- Vent-scale detection (weak fumarolic signals, VIIRS only) ---
    # Designed to match MIROVA VIIRS375 sensitivity for point-source fumarolic
    # anomalies (~0.1-2 MW). Uses the single hottest pixel in a tight ROI
    # around the known vent, evaluated against the SAME regional background
    # (t_bg_i04) already computed from the volcano reference annulus.
    # Using a shared background avoids biases from separate vent-centered rings
    # and is consistent with the eruption-scale VRP calculation.
    vrp_vent_mw = 0.0
    n_vent_pixels = 0
    vent_hotspot_lat = None
    vent_hotspot_lon = None
    vent_hotspot_dist_km = None
    if (ENABLE_VENT_PATH
            and vent_lat is not None and vent_lon is not None
            and "I04" in bands and not np.isnan(t_bg_i04)):
        vent_dist = haversine_km(vent_lat, vent_lon, lat, lon)
        vent_roi_mask = vent_dist <= vent_radius_km
        if np.any(vent_roi_mask):
            bt = bands["I04"]
            vent_bt_2d = np.where(vent_roi_mask & ~np.isnan(bt), bt, np.nan)
            if np.any(~np.isnan(vent_bt_2d)):
                # Locate the hottest vent pixel (need indices for per-pixel area)
                flat_idx = np.nanargmax(vent_bt_2d)
                r_vent, c_vent = np.unravel_index(flat_idx, vent_bt_2d.shape)
                t_max_vent = float(vent_bt_2d[r_vent, c_vent])
                # S12 2026-04-15: capturar la posición REAL del pixel detectado.
                # Antes no la guardábamos y el frontend dibujaba todos los
                # vent-only en un spiral sintético alrededor del vent. Con
                # las coords reales el mapa refleja dónde físicamente está
                # la anomalía (igual que MIROVA muestra los pixeles dispersos
                # sobre el domo/crater).
                vent_hotspot_lat_candidate = float(lat[r_vent, c_vent])
                vent_hotspot_lon_candidate = float(lon[r_vent, c_vent])
                vent_hotspot_dist_km_candidate = float(
                    haversine_km(vent_lat, vent_lon,
                                 vent_hotspot_lat_candidate,
                                 vent_hotspot_lon_candidate)
                )
                # S12 fix F1: apply sigma gating (N_SIGMA_VENT was imported
                # but never used: the fixed 1K threshold fired on every
                # overpass where the crater was slightly warmer than background,
                # producing ~85% of all FPs system-wide).
                # S12 fix F1b: CAP sigma contribution (MAX_VENT_SIGMA_CONTRIB_K).
                # Without the cap, orographically-complex backgrounds produced
                # thresholds of 6-10 K that killed real 1-2 K sub-pixel signals
                # at Tupungatito and Lastarria (recall drops 54%->10% and 76%->34%).
                if not np.isnan(std_bg_i04):
                    sigma_contrib = min(N_SIGMA_VENT * std_bg_i04, MAX_VENT_SIGMA_CONTRIB_K)
                    vent_thresh = max(VENT_THRESHOLD_K, sigma_contrib)
                else:
                    vent_thresh = VENT_THRESHOLD_K
                if t_max_vent > (t_bg_i04 + vent_thresh):
                    # S12 E4: count how many pixels in vent radius exceed threshold
                    vent_hot_mask = vent_bt_2d > (t_bg_i04 + vent_thresh)
                    n_hot_in_vent = int(np.sum(vent_hot_mask))
                    if n_hot_in_vent >= MIN_VENT_PIXELS:
                        # Wooster MIR radiance with scan-angle corrected pixel area
                        L_vent = bt_to_spectral_radiance(np.float64(t_max_vent), I04_LAMBDA)
                        L_bg_vent = bt_to_spectral_radiance(np.float64(t_bg_i04), I04_LAMBDA)
                        vent_area = float(pixel_areas[r_vent, c_vent])
                        vrp_vent_mw = float(
                            vent_area * WOOSTER_COEFF * (L_vent - L_bg_vent)
                        ) / 1e6
                        n_vent_pixels = n_hot_in_vent
                        vent_hotspot_lat = vent_hotspot_lat_candidate
                        vent_hotspot_lon = vent_hotspot_lon_candidate
                        vent_hotspot_dist_km = vent_hotspot_dist_km_candidate

    name = l1b_path.name
    sensor = _sensor_label_from_filename(name)

    # --- Schema unification (S14 D6) + Regla D Test 1-priority (S26 D) ---
    # S26 D: cuando Test 1 dispara con centroide dentro de inner_radius_km,
    # priorizar ese centroide sobre eruption hotspot far. Análogo a Regla D
    # vent-priority S20 pero para Test 1. Razón: lava lake sub-pixel
    # (Villarrica) genera pixels Test 1 summit pero otros paths detectan
    # pixels far en lago/fjord con VRP individual mayor → primary hotspot
    # cae far → distance_class=far → no matchea ref MIROVA summit.
    # Compute Test 1 hotspot candidate (centroide + dist al vent).
    test1_hotspot_dist_km = None
    if (test1_triggered and test1_centroid_lat is not None
            and vent_lat is not None and vent_lon is not None):
        from .scan_geometry import haversine_km as _hav
        # haversine devuelve array; convertir a float si entradas escalares
        _d = _hav(vent_lat, vent_lon, np.array([test1_centroid_lat]),
                  np.array([test1_centroid_lon]))
        test1_hotspot_dist_km = float(_d[0]) if hasattr(_d, '__len__') else float(_d)

    # Cascada con Regla D Test 1-priority:
    # 1) Si eruption hotspot está far Y Test 1 detectó summit → priorizar Test 1.
    # 2) Sino, eruption normal.
    # 3) Sino, vent-priority (Regla D S20).
    # 4) Sino, None.
    test1_summit_hit = (test1_triggered and inner_radius_km is not None
                        and test1_hotspot_dist_km is not None
                        and test1_hotspot_dist_km <= inner_radius_km)
    eruption_far = (hotspot_dist_km is not None and inner_radius_km is not None
                    and hotspot_dist_km > inner_radius_km)

    # S44 fix: si Test 1 disparó y NINGÚN otro path contribuyó pixels al
    # hot_mask (bt/nti/dnti_ctx/eti todos 0), entonces TODO el hotspot real
    # viene de Test 1, independiente de si está "summit" o "far" relative al
    # inner_radius. Sin este fix, Tupungatito FN persistente: Test 1 dispara
    # con 100 pixels @ 1.05km (summit) pero source="eruption" porque
    # eruption_far=False (1.81km < 7km inner), bloqueando el D4 VRP recompute.
    only_test1_source = (
        test1_triggered and test1_centroid_lat is not None
        and (n_bt_path or 0) == 0
        and (n_nti_path or 0) == 0
        and (n_dnti_ctx_path or 0) == 0
        and (n_eti_path or 0) == 0
    )

    # S111 Parte A (design 2026-06-16-test1-lowmag), ¿el Test1 gana la fuente (y con
    # ella el recompute de magnitud del Test1 integrado, gateado por source=='test1')?
    # Unifica Regla D (S30) + only_test1 (S44) + cluster-rival-débil (S111). Con el flag
    # ENABLE_TEST1_PRIORITY_WEAK_CLUSTER OFF, el helper devuelve True solo para las dos
    # primeras → comportamiento legacy IDÉNTICO. El guard test1_centroid_lat is not None
    # ya estaba implícito (test1_summit_hit/only_test1_source lo garantizan).
    _cluster_vrp_legacy = (primary_cluster.get("vrp_mw")
                           if primary_cluster is not None else None)
    _test1_wins = (test1_centroid_lat is not None and resolve_test1_source_priority(
        test1_summit_hit=test1_summit_hit, eruption_far=eruption_far,
        only_test1_source=only_test1_source, cluster_vrp_mw=_cluster_vrp_legacy,
        weak_cluster_enabled=ENABLE_TEST1_PRIORITY_WEAK_CLUSTER,
        weak_cluster_eps=TEST1_WEAK_CLUSTER_EPS_MW))

    if hotspot_lat is not None and hotspot_lon is not None:
        if _test1_wins:
            # Test 1 es la señal real (Regla D / única fuente / cluster rival débil).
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
        # No hay eruption hotspot pero Test 1 detectó summit.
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

    # MIROVA-style visual classification (S14 D1): summit=red, far=gray.
    distance_class = None
    if final_hotspot_dist_km is not None and inner_radius_km is not None:
        distance_class = "summit" if final_hotspot_dist_km <= inner_radius_km else "far"

    # S26 D fix magnitud: cuando final_hotspot_source='test1', recomputar VRP_MIR
    # usando SOLO los pixels Test 1 mask Y con L_bg LOCAL (ring 1-3km del Test 1).
    # Sin esto:
    #   (a) si usamos t_bg_i04 GLOBAL (anillo 5-25km), Villarrica sale 0 porque
    #       el lago lateral calienta el global por encima del cráter glaciar.
    #   (b) si sumamos todos los hot pixels (no solo Test 1), VRP infla por
    #       contribuciones far (562 MW vs MIROVA 0.05 MW).
    # MIROVA reporta solo cráter usando bg local, replicamos exactamente.
    vrp_mir_mw_test1_only = None  # diag
    # S32 P2 Driver B: Test 1 pixel-level filter (Coppola 2016a Tabla 1).
    # Cuando Test 1 dispara, MIROVA reporta sum solo de pixels que también
    # superan threshold dual-ROI 5σ summit / 10σ scene. Sin este filtro
    # nuestra mask test1_hot suma 14-49 pixels marginales → factor 8-30× MIROVA.
    # Default OFF (backward compat). Activar via enable_test1_pixel_filter.
    test1_hot_filtered = test1_hot
    if (ENABLE_TEST1_PIXEL_FILTER and final_hotspot_source == "test1"
            and inner_radius_km is not None
            and not np.isnan(t_bg_i04) and not np.isnan(std_bg_i04)):
        pixel_thr_mask = dual_roi_bt_threshold(
            bt=bt,
            roi_mask=np.ones_like(bt, dtype=bool),
            dist_km=vent_dist_per_pixel, roi1_mask=_roi1_mask,
            t_bg=t_bg_i04, std_bg=std_bg_i04,
            inner_km=inner_radius_km,
            n_sigma_summit=N_SIGMA_MIR_SUMMIT,
            n_sigma_scene=N_SIGMA_MIR_SCENE,
            anomaly_floor_k=ANOMALY_THRESHOLD_K,
            max_sigma_cap_k=MAX_SIGMA_COMPONENT_K,
        )
        test1_hot_filtered = test1_hot & pixel_thr_mask

    # S99 Candidato C: filtro CONTEXTUAL (la vía más fiel a MIROVA). Intersecta los
    # píxeles del Test 1 con la máscara contextual dNTI (anómalos vs sus 8 vecinos,
    # Tests 2/3 SP426.5). Corta el halo nival (roca-tibia-entre-roca-tibia, no anómala
    # vs vecinos) conservando el cráter (anómalo vs vecinos). Flag OFF default. Riesgo
    # FN del cráter embebido, medido en A/B con canario. NO usa keep-peak (forma pura).
    if (ENABLE_TEST1_CONTEXTUAL_FILTER and final_hotspot_source == "test1"
            and "I04" in bands and dnti_ctx_hot is not None
            and test1_hot_filtered is not None and bool(test1_hot_filtered.any())):
        _ctx_peak_rc = None
        if ENABLE_TEST1_CONTEXTUAL_KEEP_PEAK:
            # máximo = píxel más caliente (cráter) entre los Test 1; se conserva siempre
            # (guard anti-FN del cráter embebido que veta al contextual puro).
            _cp_rows, _cp_cols = np.where(test1_hot_filtered)
            _cp_k = int(np.argmax(bt[_cp_rows, _cp_cols]))
            _ctx_peak_rc = (int(_cp_rows[_cp_k]), int(_cp_cols[_cp_k]))
        test1_hot_filtered = apply_contextual_test1_filter(
            test1_hot_filtered, dnti_ctx_hot, keep_peak_rc=_ctx_peak_rc)

    # S33 D4 fix: effective L_bg para Test 1 VRP recompute. En volcanes con
    # geotermal crónico ring 1-3km cráter (Lascar cráter permanente, Lastarria
    # fumarolas), test1_L_bg_local está contaminado → ΔL clip 0 → vrp=0
    # falsos negativos. Cuando flag ON, usar L_bg(t_bg_i04) global del anillo
    # background 5-25km.
    # S39 D4 per-volcano: combinar profile flag con field lbg_global_compatible
    # de volcanoes.yaml: solo aplica si AMBOS son true. Evita regresión
    # Tupungatito glaciar (combo C.1 S38 mostró -1 TP con D4 universal).
    # S112 Q3: anillo INTERMEDIO con PRECEDENCIA sobre el global (design
    # 2026-06-16-test1-lowmag). El global 5-25km sobre-estima la magnitud Muy Bajo
    # (~4.4× MIROVA en NdC); un anillo [r_in,r_out] fuera del halo crónico pero a
    # altitud similar es el fondo "Goldilocks". NaN-safe (cae al global/local).
    # select_test1_effective_lbg centraliza la cascada (unit-testeada, byte-idéntica
    # al legacy con los flags S112 OFF).
    _t1_intermediate_lbg = None
    if ENABLE_TEST1_INTERMEDIATE_BG and "I04" in bands:
        # valid_mask = cloud_free (S112 review MEDIUM): mantiene el mismo criterio que
        # el fondo global. S131: desde S126 (#535) la máscara de nube está apagada
        # (`cloud_mask_bt_k: 0.0`), así que cloud_free es todo-True y NO excluye nada;
        # el comentario original decía «excluye nubes I05<260K» y ya no aplica.
        _t1_int_bt = intermediate_ring_bg_bt(
            bt, vent_dist_per_pixel,
            float(TEST1_INTERMEDIATE_BG_RING_KM[0]),
            float(TEST1_INTERMEDIATE_BG_RING_KM[1]),
            min_pixels=TEST1_INTERMEDIATE_BG_MIN_PIXELS,
            valid_mask=cloud_free)
        if not np.isnan(_t1_int_bt):
            _t1_intermediate_lbg = float(
                bt_to_spectral_radiance(np.float64(_t1_int_bt), I04_LAMBDA))
    _t1_global_lbg = (float(bt_to_spectral_radiance(np.float64(t_bg_i04), I04_LAMBDA))
                      if not np.isnan(t_bg_i04) else None)
    effective_L_bg = select_test1_effective_lbg(
        intermediate_enabled=ENABLE_TEST1_INTERMEDIATE_BG,
        intermediate_lbg=_t1_intermediate_lbg,
        global_enabled=ENABLE_TEST1_LBG_GLOBAL,
        lbg_global_compatible=lbg_global_compatible,
        global_lbg=_t1_global_lbg,
        local_lbg=test1_L_bg_local)

    # S99 Candidato B: recorte de compacidad ESPACIAL del path Test 1 (flag OFF
    # default). El Test 1 integrado marca el anillo nival difuso entero sobre el
    # glaciar; el VRP suma ese halo → factor ~8-30× MIROVA. Recortar al foco
    # compacto alrededor del píxel de máxima energía (conservando SIEMPRE el máximo
    # → anti-FN sub-píxel) replica lo que MIROVA reporta. Discriminante espacial,
    # no térmico (t_bg refutado A54/S86). Reasigna test1_hot_filtered para que los
    # dos bloques downstream (vrp_mir_mw + primary_cluster) usen el foco recortado.
    if (ENABLE_TEST1_SPATIAL_CORE and final_hotspot_source == "test1"
            and "I04" in bands and effective_L_bg is not None
            and not np.isnan(effective_L_bg) and bool(test1_hot_filtered.any())):
        _sc_rows, _sc_cols = np.where(test1_hot_filtered)
        _sc_L = bt_to_spectral_radiance(bt[_sc_rows, _sc_cols], I04_LAMBDA)
        _sc_dL = np.maximum(_sc_L - effective_L_bg, 0.0)
        _sc_vrp2d = np.zeros_like(bt, dtype=np.float64)
        _sc_vrp2d[_sc_rows, _sc_cols] = (
            pixel_areas[_sc_rows, _sc_cols] * WOOSTER_COEFF * _sc_dL / 1e6)
        _sc_res = spatial_core_filter(
            test1_hot_filtered, _sc_vrp2d, lat, lon, bt,
            r_core_km=TEST1_CORE_R_KM, bt_ext_k=TEST1_CORE_BT_EXT_K)
        test1_hot_filtered = _sc_res["mask"]

    if (final_hotspot_source == "test1" and "I04" in bands
            and test1_n_contrib > 0 and effective_L_bg is not None
            and not np.isnan(effective_L_bg)):
        t1_rows, t1_cols = np.where(test1_hot_filtered)
        if len(t1_rows) > 0:
            t1_bt = bt[t1_rows, t1_cols]
            t1_L = bt_to_spectral_radiance(t1_bt, I04_LAMBDA)
            # S33 D4: usar effective_L_bg (local default, global con flag ON).
            _t1_Lbg = effective_L_bg
            if ENABLE_VRP_BG_NEIGHBOR_MEAN_VIIRS375:
                # D25 (S142): mismo fondo por vecinos que el bloque contextual. Alertados = cúmulo
                # final más los píxeles del Test 1 que se suman. Respaldo = effective_L_bg.
                _t1_Lbg, _n_sin = vrp_bg_neighbor_mean_v375(
                    bt, np.asarray(hot_mask_2d, dtype=bool) | np.asarray(test1_hot_filtered, dtype=bool),
                    t1_rows, t1_cols, effective_L_bg, max_half_px=VRP_BG_NEIGHBOR_MAX_HALF_PX)
            t1_delta_L = np.maximum(t1_L - _t1_Lbg, 0.0)
            t1_area = pixel_areas[t1_rows, t1_cols]
            t1_vrp = t1_area * WOOSTER_COEFF * t1_delta_L / 1e6
            vrp_mir_mw_test1_only = float(np.sum(t1_vrp))
            vrp_mir_mw = vrp_mir_mw_test1_only

    # S31+ fix magnitud: cuando final_hotspot_source='test1', primary_cluster
    # debe ser el cluster contiguo PIXEL-VECINDAD principal (8-conn scipy.label
    # sobre grid 2D), NO un cluster geográfico haversine (que con max_dist
    # 1.5km uniría todos los 62 pixels Test 1 en 1 solo cluster falso).
    # Coppola 2016a SP 426.5 §2.2: "neighbor pixels" = pixels que comparten
    # borde, no "pixels a <Xkm". cluster_hotspots con vrp_per_pixel hace eso.
    if (final_hotspot_source == "test1" and test1_n_contrib > 0
            and effective_L_bg is not None
            and not np.isnan(effective_L_bg)):
        # Construir array 2D de VRP por pixel (solo los pixels Test 1 tienen
        # valor; resto en 0 para que no entren al sum del cluster).
        # S32 P2 Driver B: usar test1_hot_filtered (con N·σ pixel-level si flag ON)
        # S33 D4: usar effective_L_bg (global con flag ON).
        t1_vrp_2d = np.zeros_like(bt, dtype=np.float64)
        t1_rows, t1_cols = np.where(test1_hot_filtered)
        if len(t1_rows) > 0:
            t1_bt = bt[t1_rows, t1_cols]
            t1_L = bt_to_spectral_radiance(t1_bt, I04_LAMBDA)
            _t1_Lbg = effective_L_bg
            if ENABLE_VRP_BG_NEIGHBOR_MEAN_VIIRS375:
                # D25 (S142): ídem bloque anterior. Este es el que reconstruye anomaly_pixels
                # (lo que suma F5 en store.py), así que el contador y la mediana del fondo se
                # REINICIAN acá: tienen que describir la población publicada y no la suma de dos
                # bloques con píxeles distintos (hallazgo H8 del verificador del plan).
                _t1_Lbg, _n_sin = vrp_bg_neighbor_mean_v375(
                    bt, np.asarray(hot_mask_2d, dtype=bool) | np.asarray(test1_hot_filtered, dtype=bool),
                    t1_rows, t1_cols, effective_L_bg, max_half_px=VRP_BG_NEIGHBOR_MAX_HALF_PX)
                _bg_vecinos_n_sin_vecinos = _n_sin
                diag_L_bg_vecinos = redondear_diag(float(np.nanmedian(_t1_Lbg)))
            t1_delta_L = np.maximum(t1_L - _t1_Lbg, 0.0)
            t1_area = pixel_areas[t1_rows, t1_cols]
            t1_vrp_arr = t1_area * WOOSTER_COEFF * t1_delta_L / 1e6
            t1_vrp_2d[t1_rows, t1_cols] = t1_vrp_arr
            # S94 (A45): gap A07: el path Test1 calculaba la magnitud pero dejaba
            # anomaly_pixels=[] vacío (Tupungatito/Villarrica) → bloqueaba F5' display
            # y rompía el mapa de píxeles del dashboard. Poblar desde t1_vrp_2d (los
            # mismos píxeles que ya alimentan pc.vrp_mw). NO cambia detección ni
            # magnitud: solo serializa píxeles ya calculados.
            anomaly_pixels = build_anomaly_pixels(t1_vrp_2d, lat, lon, dist, bt)
            # S38: aplicar strategy vent-anchored al cluster Test 1.
            _t1_strategy = ("vent_anchored"
                             if (ENABLE_VENT_ANCHORED_CLUSTERING
                                 and inner_radius_km is not None)
                             else "vrp_max")
            _t1_inner = (inner_radius_km
                          if _t1_strategy == "vent_anchored" else None)
            t1_clusters = cluster_hotspots(
                test1_hot_filtered, lat, lon, vent_lat, vent_lon,
                connectivity=8, vrp_per_pixel=t1_vrp_2d,
                strategy=_t1_strategy, inner_radius_km=_t1_inner,
            )
            if t1_clusters:
                top = t1_clusters[0]  # mayor VRP (helper ordena desc cuando vrp dado)
                _vrp_t = float(top["vrp_mw"])
                # S126: fondo de CORONA (Coppola 2016a Eq.6) en vez del anillo fijo
                # [1,5-3] km al cráter, que solapa el 75 % del ROI de 3 km que mide
                # (fondo autorreferente; ver docs/S126_COSTO_FILTRO_CONTEXTUAL.md).
                # Sólo magnitud y post-selección: la detección y la posición ya
                # quedaron fijadas arriba, así que el trigger de los eventos débiles
                # que dependen del anillo (A79, NdC 06-16) NO se toca. Espejo de
                # process_modis.py:1049. Flag-OFF default (A45).
                _corona_degraded_t = None
                _vrp_t, _corona_degraded_t, _corona_pix_t = apply_corona_magnitude_v375(
                    _vrp_t, bt, pixel_areas, top["pixel_indices"],
                    test1_hot_filtered,
                    enabled=ENABLE_LOCAL_CLUSTER_MAGNITUDE_VIIRS375,
                    mode=LOCAL_CLUSTER_MAG_MODE,
                    ring_px=LOCAL_CLUSTER_MAG_RING_PX,
                    min_corona=LOCAL_CLUSTER_MAG_MIN_CORONA,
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
                if _corona_degraded_t is not None:
                    primary_cluster["corona_degraded"] = bool(_corona_degraded_t)
                # F52-B S77 (A45): single-pixel mode régimen sub-MW.
                # S127: mismo fondo que produjo el total (ver bloque contextual).
                _pix_vrps_t = (_corona_pix_t if _corona_pix_t is not None else
                               [float(t1_vrp_2d[_i, _j])
                                for (_i, _j) in top["pixel_indices"]])
                primary_cluster = apply_single_pixel_mode(
                    primary_cluster, _pix_vrps_t,
                    enabled=ENABLE_SINGLE_PIXEL_SUB_MW_MODE,
                    threshold_mw=SUB_MW_REGIME_THRESHOLD_MW,
                    max_pixels=SINGLE_PIXEL_MAX_CLUSTER_PIXELS,
                )
                n_hotspots_clustered = len(t1_clusters)

    # S99 DF-1: Eq.16 lava lake sub-píxel (Coppola 2024). Para volcanes lava lake
    # magmático (Villarrica), la fuente Test 1 trae señal sub-píxel cuyo VRP Wooster/
    # suma está fuera de rango. Recomputar pc.vrp_mw desde el píxel más caliente vía Eq.15+16
    # (despeja A_hot asumiendo T_e, Stefan-Boltzmann) = magnitud estilo MIROVA. Flag
    # OFF default + gate per-vol lava_lake_magmatic. NO aplica a Tupungatito (cráter
    # fumarólico, no lava lake) → ese se cura por compacidad espacial (Candidato B).
    if (ENABLE_TEST1_LAVA_LAKE_EQ16 and lava_lake_magmatic
            and final_hotspot_source == "test1" and "I04" in bands
            and primary_cluster is not None and not np.isnan(t_bg_i04)
            and bool(test1_hot_filtered.any())):
        _ll_rows, _ll_cols = np.where(test1_hot_filtered)
        _ll_k = int(np.argmax(bt[_ll_rows, _ll_cols]))
        _ll_pr, _ll_pc = int(_ll_rows[_ll_k]), int(_ll_cols[_ll_k])
        _ll = compute_vrp_lava_lake_eq16(
            bt_hot_k=float(bt[_ll_pr, _ll_pc]),
            bt_bg_k=float(t_bg_i04),
            t_bk_k=float(t_bg_i04),
            t_e_k=TEST1_LAVA_LAKE_TE_K,
            epsilon=TEST1_LAVA_LAKE_EPS,
            a_pix_m2=float(pixel_areas[_ll_pr, _ll_pc]),
            lambda_mir_um=I04_LAMBDA,
        )
        primary_cluster["vrp_mw"] = round(_ll["vrp_mw"], 3)
        primary_cluster["vrp_method"] = "lava_lake_eq16"
        vrp_mir_mw = _ll["vrp_mw"]

    # S106: ancla espacial honesta (design 2026-06-11 §3.1). SOLO posición:
    # todos los bloques de magnitud de arriba ya corrieron con la semántica
    # legacy (final_hotspot_source interno). Acá se pisa la POSICIÓN del
    # record con la cascada honesta y se recalcula distance_class.
    _ha_nti_peak = None
    if ENABLE_HONEST_ANCHOR:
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
        distance_class = None
        if final_hotspot_dist_km is not None and inner_radius_km is not None:
            distance_class = ("summit" if final_hotspot_dist_km <= inner_radius_km
                              else "far")

    record = {
        "vrp_mir_mw": round(vrp_mir_mw, 3),
        "vrp_tir_mw": round(vrp_tir_mw, 3),
        "vrp_vent_mw": round(vrp_vent_mw, 3),
        "n_anomalous_pixels": n_anomalous,
        "n_hotspots_clustered": n_hotspots_clustered,
        "primary_cluster": primary_cluster,
        "n_excluded_water": n_excluded_water if "I04" in bands and n_bg_i04 >= 10 else 0,
        "n_bt_path": n_bt_path,
        "n_nti_path": n_nti_path,
        "n_nti_rel_path": n_nti_rel_path,
        "n_dnti_ctx_path": n_dnti_ctx_path,
        "n_vent_pixels": n_vent_pixels,
        "vent_hotspot_lat": vent_hotspot_lat,
        "vent_hotspot_lon": vent_hotspot_lon,
        "vent_hotspot_dist_km": round(vent_hotspot_dist_km, 3) if vent_hotspot_dist_km is not None else None,
        "n_cloud_masked": n_cloud_masked,
        "nti_max": round(nti_max, 6) if not np.isnan(nti_max) else None,
        "nti_bg": round(nti_bg, 6) if not np.isnan(nti_bg) else None,
        "n_nti_anomalous": n_nti_anomalous,
        # S22.1 paridad schema MODIS (H_S21_11). Los `diag_*` permiten
        # diagnosticar T4 sin descargar granules raw cada vez. Algunos son
        # alias de campos existentes (nti_bg, nti_max, n_*_path) preservados
        # por compat frontend; otros son nuevos (sigma_bg, eff_threshold,
        # nti_std, t_max_dist_km, roi_p95).
        "diag_sigma_bg_k": round(std_bg_i04, 3) if not np.isnan(std_bg_i04) else None,
        "diag_eff_threshold_k": round(effective_threshold_diag, 2) if not np.isnan(effective_threshold_diag) else None,
        "diag_t_max_dist_km": round(t_max_dist_km_diag, 2) if not np.isnan(t_max_dist_km_diag) else None,
        "diag_roi_p95_k": round(roi_p95_diag, 2) if not np.isnan(roi_p95_diag) else None,
        "diag_nti_bg": round(nti_bg, 4) if not np.isnan(nti_bg) else None,
        "diag_nti_std": round(nti_std, 4) if not np.isnan(nti_std) else None,
        "diag_nti_max": round(nti_max, 4) if not np.isnan(nti_max) else None,
        "diag_n_bt_path": n_bt_path,
        "diag_n_nti_path": n_nti_path,
        "diag_n_dnti_ctx_path": n_dnti_ctx_path,
        "diag_n_eti_path": n_eti_path,  # S37 H_D8_5
        # S46 drift23: first_pass_tests_2_and_3 diag fields (Task 4 wiring).
        # Persistir n_first_pass_pixels + estadísticos μ/σ del background usados
        # en la regla μ+C2σ. Ausentes (0/None) si flag OFF, I04 no presente, o
        # sin background válido.
        "diag_n_first_pass_pixels": (
            fp_diag["n_first_pass_pixels"] if fp_diag is not None else 0),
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
        # S25 Path Test 1 (Coppola 2015 Eq.1) integrated-ROI MIR
        "triggered_test1": test1_triggered,
        "n_test1_pixels": test1_n_contrib,
        "test1_k_observed": round(float(test1_k_obs), 2) if test1_k_obs else 0.0,
        "hotspot_lat": hotspot_lat,
        "hotspot_lon": hotspot_lon,
        "hotspot_dist_km": hotspot_dist_km,
        # --- unified fields (S14) ---
        "final_hotspot_lat": final_hotspot_lat,
        "final_hotspot_lon": final_hotspot_lon,
        "final_hotspot_dist_km": round(final_hotspot_dist_km, 3) if final_hotspot_dist_km is not None else None,
        "final_hotspot_source": final_hotspot_source,
        "distance_class": distance_class,
        "anomaly_pixels": anomaly_pixels,
        "t_bg_k": round(t_bg_i04, 2) if not np.isnan(t_bg_i04) else None,
        # S140 T7: fondo en radiancia, en la banda del delta_L, para comparar con Tot_Lmir_bk de MIROVA.
        "diag_L_bg_w_m2_sr_um": redondear_diag(radiancia_planck(t_bg_i04, I04_LAMBDA)),
        "diag_n_bg_anillo": int(n_bg_i04),  # píxeles del anillo en la mediana de t_bg (no los "suitable" del paper)
        "diag_L_bg_local_w_m2_sr_um": diag_L_bg_local,
        "t_max_i04_k": round(t_max_i04, 2) if not np.isnan(t_max_i04) else None,
        "t_max_i05_k": round(t_max_i05, 2) if not np.isnan(t_max_i05) else None,
        "sensor": sensor,
        "granule": name,
        "product_version": product_version_from_granule(name),  # S140 (8b): detector único
        "datetime_utc": _parse_datetime(name),
        # S122: geometría de observación en el punto reportado (research).
        **observation_geometry(
            geo["lat"], geo["lon"], geo.get("angles"),
            final_hotspot_lat if final_hotspot_lat is not None else vent_lat,
            final_hotspot_lon if final_hotspot_lon is not None else vent_lon,
        ),
    }

    # F31 A2: merge diagnostic VRPTIR Aveni si flag ON. Con flag OFF
    # (default operacional mirova_equivalent) los 3 campos NO aparecen en el
    # record y el frontend / store / audit no los ve. Backward-compat estricto.
    if vrptir_aveni_diag is not None:
        record.update(vrptir_aveni_diag)

    # S106 ancla honesta: diag del NTI-peak (solo modo nti_peak con peak hallado;
    # backward-compat: con flag OFF los campos no aparecen).
    if ENABLE_HONEST_ANCHOR and _ha_nti_peak is not None:
        record["nti_peak_lat"] = _ha_nti_peak["lat"]
        record["nti_peak_lon"] = _ha_nti_peak["lon"]
        record["nti_peak_dist_km"] = _ha_nti_peak["dist_km"]

    # S142 D25: diagnóstico del fondo por vecinos. Con el flag OFF los campos NO aparecen y el
    # record queda idéntico al de hoy (tests/test_apagado_no_cambia_nada_s142.py).
    # diag_bg_vecinos_n_sin_vecinos cuenta los píxeles que cayeron al respaldo en el bloque que
    # publica: el contextual, o el del Test 1 cuando ese camino es el que reconstruye
    # anomaly_pixels (ahí se reinicia, para no mezclar dos poblaciones).
    if ENABLE_VRP_BG_NEIGHBOR_MEAN_VIIRS375:
        record["diag_L_bg_vecinos_w_m2_sr_um"] = diag_L_bg_vecinos
        record["diag_bg_vecinos_n_sin_vecinos"] = int(_bg_vecinos_n_sin_vecinos)

    # S151 D-10: marca de que esta pasada se evaluó con la Tabla 1 diurna. Sólo aparece cuando la
    # rama diurna actuó (flag ON y Sol sobre el horizonte); con el flag OFF el record es el de hoy.
    if _umbrales_diurnos:
        record["diag_umbrales_diurnos"] = True

    # S165 V375-E: con la vía encendida y un volcán sin grilla de MIROVA, el record es de K y lo dice.
    if _via_sin_grilla:
        record["via_codigo_mirova"] = "sin_grilla"

    return record


def _umbrales_de_la_pasada(nombre_granulo: str, volcano_lat: float, volcano_lon: float) -> dict:
    """S151 D-10: umbrales de detección de esta pasada (noche, o Tabla 1 diurna con el flag ON).

    La noche se arma con los GLOBALES de este módulo (los mismos nombres que usaba
    `calculate_vrp` antes del rebinding), así que un parche sobre el módulo sigue actuando y con el
    flag apagado se devuelven esos mismos objetos sin copiarlos. La decisión día/noche usa la fecha
    que se escribe en el record y la regla de store.py (pipeline/diurno.py), así que el procesador y
    store no pueden discrepar sobre la misma pasada.
    """
    from .diurno import flag_viirs_diurno, pasada_es_diurna, umbrales_viirs
    noche = {
        "nti_k1": NTI_K1_NIGHT,
        "n_sigma_summit": N_SIGMA_MIR_SUMMIT,
        "n_sigma_scene": N_SIGMA_MIR_SCENE,
        "c1": DNTI_CONTEXTUAL_C1,
        "c1_summit": DNTI_CONTEXTUAL_C1_SUMMIT,
        "c1_scene": DNTI_CONTEXTUAL_C1_SCENE,
        "c2_dnti_summit": C2_DNTI_SUMMIT_NIGHT,
        "c2_dnti_scene": C2_DNTI_SCENE_NIGHT,
        "c2_deti_summit": C2_DETI_SUMMIT_NIGHT,
        "c2_deti_scene": C2_DETI_SCENE_NIGHT,
        "viirs_c2_override": VIIRS_C2_OVERRIDE_NIGHT,
    }
    habilitado = flag_viirs_diurno()
    # Con el flag apagado ni siquiera se calcula el Sol: el camino apagado no ejecuta nada nuevo.
    es_dia = habilitado and pasada_es_diurna(_parse_datetime(nombre_granulo),
                                            volcano_lat, volcano_lon)
    return umbrales_viirs(es_dia=es_dia, habilitado=habilitado, noche=noche)


def _parse_datetime(filename: str) -> str:
    """
    Extract UTC datetime from VIIRS filename.
    Example: VNP02IMG.A2024074.0506.002.nc → 2024-03-14 05:06
    """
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
