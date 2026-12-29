"""
profile.py — active VRP-Chile detection profile loader.

Loads one YAML file from pipeline/profiles/ and exposes its values as
module-level constants that the processor modules import. The active
profile is selected via the VRP_PROFILE environment variable, which
run_pipeline.py sets from its --profile command-line flag BEFORE any
pipeline module is imported.

Default profile: mirova_equivalent (operational).

Usage from a processor module:
    from pipeline.profile import ANOMALY_THRESHOLD_K, N_SIGMA_MIR, ...

Usage from run_pipeline.py:
    os.environ["VRP_PROFILE"] = args.profile  # BEFORE importing pipeline
    from pipeline import process_viirs  # now loads with the selected profile
"""

import os
import sys
import yaml
from pathlib import Path


PROFILES_DIR = Path(__file__).parent / "profiles"
DEFAULT_PROFILE = "mirova_equivalent"
# S24: discovery dinámico — un profile válido es cualquier YAML en profiles/.
# Antes era hardcoded duplicado en run_pipeline.py argparse choices, drift
# generaba bug invisible (S24 A/B P3.1 falló 8/8 jobs por profile no en lista).
VALID_PROFILES = {p.stem for p in PROFILES_DIR.glob("*.yaml")}


def _load_profile() -> dict:
    name = os.environ.get("VRP_PROFILE", DEFAULT_PROFILE)
    if name not in VALID_PROFILES:
        raise ValueError(
            f"VRP_PROFILE={name!r} is not a known profile. "
            f"Valid: {sorted(VALID_PROFILES)}"
        )
    path = PROFILES_DIR / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Profile YAML not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # F31 S75 — soporte `extends: <parent_profile>` para herencia simple.
    # Útil para perfiles experimentales que clonan operacional + cambian 1-2
    # flags (ej: experimental_lowT extends mirova_equivalent + activa
    # enable_vrptir_aveni). Merge deep: child overrides parent al mismo key.
    if isinstance(cfg, dict) and "extends" in cfg:
        parent_name = cfg.pop("extends")
        parent_path = PROFILES_DIR / f"{parent_name}.yaml"
        if not parent_path.exists():
            raise FileNotFoundError(
                f"Profile '{name}' extends '{parent_name}' but parent YAML not found: {parent_path}"
            )
        with open(parent_path, "r", encoding="utf-8") as fp:
            parent_cfg = yaml.safe_load(fp)
        def _deep_merge(base, override):
            if isinstance(base, dict) and isinstance(override, dict):
                merged = dict(base)
                for k, v in override.items():
                    merged[k] = _deep_merge(merged.get(k), v) if k in merged else v
                return merged
            return override
        cfg = _deep_merge(parent_cfg, cfg)

    cfg["_name"] = name
    return cfg


_cfg = _load_profile()

# --- Profile identity ---
PROFILE_NAME: str = _cfg["_name"]

# --- Detection thresholds ---
_t = _cfg["thresholds"]
ANOMALY_THRESHOLD_K: float = float(_t["anomaly_threshold_k"])
TIR_THRESHOLD_K: float = float(_t["tir_threshold_k"])
N_SIGMA_MIR: float = float(_t["n_sigma_mir"])
N_SIGMA_TIR: float = float(_t["n_sigma_tir"])
N_SIGMA: float = N_SIGMA_MIR  # alias for process_modis.py compatibility
VENT_THRESHOLD_K: float = float(_t["vent_threshold_k"])
N_SIGMA_VENT: float = float(_t["n_sigma_vent"])
NTI_K1_NIGHT: float = float(_t["nti_k1_night"])
NTI_BT_SANITY_K: float = float(_t["nti_bt_sanity_k"])
CLOUD_MASK_BT_K: float = float(_t.get("cloud_mask_bt_k", 260.0))
MAX_SIGMA_COMPONENT_K: float = float(_t.get("max_sigma_component_k", 7.0))
# S12 F1b: cap on sigma contribution for VENT-path threshold. Prevents
# orographically-noisy backgrounds (Tupungatito, Lastarria) from inflating
# the effective gate beyond real sub-pixel signal magnitude (1–3 K).
MAX_VENT_SIGMA_CONTRIB_K: float = float(_t.get("max_vent_sigma_contrib_k", 3.0))
# Session 12: configurable Path C sigma and MODIS vent threshold
NTI_REL_N_SIGMA: float = float(_t.get("nti_rel_n_sigma", 3.0))
NTI_REL_MIN_FLOOR: float = float(_t.get("nti_rel_min_floor", 0.005))
# S15 P3.2: dNTI contextual 8-vecinos (Coppola 2016a SP 426.5).
# Pixel hot si (NTI_pixel - median(NTI_8_vecinos)) > C1 AND bt > t_bg + sanity.
DNTI_CONTEXTUAL_C1: float = float(_t.get("dnti_contextual_c1", 0.003))
# S15 P3.1: dual-ROI thresholds (Coppola 2016a Table 2).
# summit (dist <= inner_radius_km): C1_SUMMIT sensible.
# scene  (dist >  inner_radius_km): C1_SCENE estricto (3.3x summit).
DNTI_CONTEXTUAL_C1_SUMMIT: float = float(_t.get("dnti_contextual_c1_summit", 0.003))
DNTI_CONTEXTUAL_C1_SCENE: float = float(_t.get("dnti_contextual_c1_scene", 0.010))
MODIS_VENT_THRESHOLD_K: float = float(_t.get("modis_vent_threshold_k", VENT_THRESHOLD_K))
MODIS_VENT_VRP_FLOOR_MW: float = float(_t.get("modis_vent_vrp_floor_mw", 0.0))
# S23 T18: P95_VENT_EXCLUSION_KM antes hardcoded en process_*.py.
# Margen alrededor del vent_radius_km para excluir el cráter del cómputo
# del percentil 95 local (sino contaminaría con detecciones reales).
# Defaults: MODIS 5km (pixels 1km), VIIRS 750m 4km (pixels 750m).
P95_VENT_EXCLUSION_MODIS_KM: float = float(_t.get("p95_vent_exclusion_modis_km", 5.0))
P95_VENT_EXCLUSION_VIIRS750_KM: float = float(_t.get("p95_vent_exclusion_viirs750_km", 4.0))
# S12 2026-04-15: piso VRP por sensor. Aplicado en store.py después de
# unificar vrp_mw = max(eruption, vent). Cualquier VRP por debajo del
# piso se lleva a 0 (no-detección). Piso calibrado al mínimo MIROVA
# observado por sensor (inclusive, operador >=). Default 0.0 = sin piso.
# S12 E4: mínimo de pixeles calientes en el vent radius para declarar
# detección vent-path. Default 1 = comportamiento actual.
MIN_VENT_PIXELS: int = int(_t.get("min_vent_pixels", 1))
MIN_VRP_MW_VIIRS375: float = float(_t.get("min_vrp_mw_viirs375", 0.0))
MIN_VRP_MW_VIIRS750: float = float(_t.get("min_vrp_mw_viirs750", 0.0))
MIN_VRP_MW_MODIS: float = float(_t.get("min_vrp_mw_modis", 0.0))

# --- Background annulus geometry (km) ---
_bg = _cfg["background"]
BG_INNER_KM: float = float(_bg["inner_km"])
BG_OUTER_KM: float = float(_bg["outer_km"])

# --- Detection paths ---
_p = _cfg["paths"]
ENABLE_ERUPTION_PATH: bool = bool(_p["enable_eruption_path"])
ENABLE_VENT_PATH: bool = bool(_p["enable_vent_path"])
# Session 10: sensor-specific vent_path gate for MODIS (RF1 fix).
# Defaults to ENABLE_VENT_PATH for backward compatibility.
ENABLE_VENT_PATH_MODIS: bool = bool(_p.get("enable_vent_path_modis", ENABLE_VENT_PATH))
# Session 11: NTI-relative detection path (Path C) for weak fumarolic signals.
# When True, pixels passing nti > nti_bg + max(0.005, 3*sigma_nti) AND
# bt > t_bg + NTI_BT_SANITY_K are included in hot_mask_2d.
ENABLE_NTI_RELATIVE_PATH: bool = bool(_p.get("enable_nti_relative_path", False))
# S15 P3.2: dNTI contextual 8-vecinos (Path D). On = agregar al OR de
# hot_mask el gate contextual vs vecinos inmediatos. Default false para
# compatibilidad con profiles previos.
ENABLE_DNTI_CONTEXTUAL_PATH: bool = bool(_p.get("enable_dnti_contextual_path", False))
# S15 P3.1: dual-ROI (summit vs scene C1 distintos). On = Path D usa
# C1_SUMMIT cerca del vent y C1_SCENE lejos. Off = usa C1 unico (P3.2 solo).
ENABLE_DNTI_DUAL_ROI: bool = bool(_p.get("enable_dnti_dual_roi", False))
# S83 F-S81-A Fase 2: gate Path D MODIS intra-radio. On = mascarea
# dnti_ctx_hot fuera del inner_radius_km per-volcán (KMZ MIROVA oficial).
# Motivación: 99.5% FPs MODIS Tier A audit S81/S82 son Path D puro lejos
# del cráter; MIROVA tagged RUTINA en 98% de los casos → gate intra-ROI
# no replicado. Ver docs/F_S81_A_FASE1_DIAGNOSIS.md +
# docs/F_S81_A_FASE1B_SANITY_P95.md. Default false hasta validación A/B.
ENABLE_PATH_D_INTRA_RADIO_GATE: bool = bool(_p.get("enable_path_d_intra_radio_gate", False))
# S85 Fase B' (F-S81-B'): gate intra-radio sobre pixels NUEVOS del
# second_pass_recapture (`pipeline/detection_context.py:second_pass_adjacent`).
# Motivación: audit B0 (docs/R3_RESIDUAL_BY_PATH.md) mostró que 87.7% de los
# 106 R3 violators del operacional post-S84 NO tienen ningún path 1er pase
# activo. Volcanes con más R3 (NdC/Llaima/Copahue/PP) son los que más
# recapturan (NdC=1247, PP=776). El second pass no tiene restricción
# espacial (paper Coppola 2016a §347-356 no la exige) — recaptura cualquier
# pixel de la escena. En cirrus uniforme/glaciar parcialmente cálido,
# rescata ruido distribuido lejos del cono → arma cluster fuera del
# inner_radius → R3 violator.
# Sanity: 1332 ALERTAs MIROVA Tier A (CSV+OCR) caen 100% intra-radio
# (docs/F_S81_B_SANITY_VIIRS.md). Pérdida de TPs esperada = 0.
# El gate solo toca pixels NUEVOS del 2nd pass (los del 1er pase, intactos).
# Diseño completo: docs/F_S81_B_PRIME_SECOND_PASS_GATE.md. Default false
# hasta validación A/B (S85).
ENABLE_SECOND_PASS_INTRA_RADIO_GATE: bool = bool(_p.get("enable_second_pass_intra_radio_gate", False))
# S25: Path Test 1 integrated-ROI (Coppola 2015 Eq.1). Suma exceso de radiancia
# MIR sobre toda la ROI vent (default 3 km radio); detecta señales sub-pixel
# espacialmente extendidas que paths per-pixel pierden. POC S25 6/6 refs
# Villarrica disparan vs 0/6 con paths actuales.
ENABLE_TEST1_PATH: bool = bool(_p.get("enable_test1_path", False))
TEST1_K_SIGMA: float = float(_t.get("test1_k_sigma", 3.0))
TEST1_MIR_RELATIVE: float = float(_t.get("test1_mir_relative", 0.02))
TEST1_ROI_KM: float = float(_t.get("test1_roi_km", 3.0))
TEST1_INNER_RING_KM: float = float(_t.get("test1_inner_ring_km", 1.0))
# S105 — Test1 con FONDO LOCAL sobre NTI (realineamiento MIROVA Coppola 2024 Eq.13).
# Reemplaza el fondo del anillo entero por la mediana del NTI en un anillo local por
# píxel (in..out km) → cancela la estructura topográfica residual uniformemente, sin
# per-vol. Solo aplica junto a enable_test1_nti_integral. Ver design doc 2026-06-10.
TEST1_LOCAL_BG_RING_IN_KM: float = float(_t.get("test1_local_bg_ring_in_km", 0.5))
TEST1_LOCAL_BG_RING_OUT_KM: float = float(_t.get("test1_local_bg_ring_out_km", 1.5))
TEST1_MIN_LOCAL_BG_PIXELS: int = int(_t.get("test1_min_local_bg_pixels", 8))
# S26 Dual-ROI N·σ en eruption-path BT (Coppola 2016a Tabla 1).
# Path BT (eruption) usa thresholds N·σ distintos summit vs scene.
# - summit (dist <= inner_radius_km): N·σ_summit = 5 (sensible).
# - scene  (dist >  inner_radius_km): N·σ_scene  = 10 (estricto).
# Análogo a P3.1 P3.2 que ya aplican dual-ROI en Path D dNTI.
# Default OFF mientras se valida con A/B.
ENABLE_DUAL_ROI_BT: bool = bool(_p.get("enable_dual_roi_bt", False))
N_SIGMA_MIR_SUMMIT: float = float(_t.get("n_sigma_mir_summit", 5.0))
N_SIGMA_MIR_SCENE: float = float(_t.get("n_sigma_mir_scene", 10.0))

# S90 — parámetros DÍA MODIS (Coppola 2016a SP426.5 Tabla 1, verbatim; confirmado
# Coppola 2024 cap.11 Tabla 2). MIROVA procesa MODIS de día con umbrales más
# estrictos (no corrección solar): K1=-0.6, C1=0.02 (ambos ROIs), N·σ=15 (ambos).
# Solo se aplican cuando ENABLE_DAYTIME_MODIS=True y la escena es diurna; el
# default deja los valores listos pero el flag OFF los mantiene inertes.
NTI_K1_DAY: float = float(_t.get("nti_k1_day", -0.6))
N_SIGMA_MIR_DAY: float = float(_t.get("n_sigma_mir_day", 15.0))
DNTI_CONTEXTUAL_C1_DAY: float = float(_t.get("dnti_contextual_c1_day", 0.02))
# S90 — detección diurna MODIS (opt-in). OFF (default) = excluir diurno
# (comportamiento histórico "MIR solo nocturno"). ON = procesar MODIS diurno con
# params día + dejar pasar el gate de store.py. NO toca operacional hasta validar A/B.
ENABLE_DAYTIME_MODIS: bool = bool(_p.get("enable_daytime_modis", False))
# S151 D-10 (issue #813): rama diurna VIIRS 375 y 750 (opt-in, OFF).
# POR QUÉ: MIROVA procesa VIIRS también de día (Campus et al. 2022, Sensors 22:1713, p. 16 §5 y
# p. 17 Tabla 4), con la columna diurna de la Tabla 1 de Coppola 2016a (p. 7). La réplica perdía
# por construcción esas alertas (40 pasadas protegidas usables bajo A119,
# experiments/_s151_alertas_diurnas/README.md §5). OFF = comportamiento histórico, bit a bit.
# Se lee SÓLO a través de pipeline/diurno.py (A118: un flag, una lectura, todos los consumidores).
ENABLE_DAYTIME_VIIRS: bool = bool(_p.get("enable_daytime_viirs", False))
# C2 diurno de los Tests 2 y 3 (Coppola 2016a p. 7, Tabla 1, columna Daytime: 15 en ROI1 y ROI2,
# página renderizada S151). MODIS no lo usa: su rama diurna (S90) sólo rebinda el N·σ del camino
# de BT, no el C2 de los Tests 2 y 3 (anotado como pregunta en el PR de D-10).
C2_DNTI_DAY: float = float(_t.get("c2_dnti_day", 15.0))
C2_DETI_DAY: float = float(_t.get("c2_deti_day", 15.0))

# S32 P2 Driver B — Test 1 pixel-level filter (Coppola 2016a Tabla 1 aplicado
# a la mask Test 1 antes de sumar VRP). Cuando Test 1 integrated-ROI dispara,
# nuestra mask test1_hot incluye TODOS los pixels que contribuyeron al
# integrated trigger sin filtro N·σ pixel-level adicional. Resultado:
# clusters de 14-49 pixels suman VRP factor 8-30× MIROVA. Hipótesis (validada
# vía análisis agregación): MIROVA reporta sum solo de los pixels que
# además superan threshold dual-ROI 5σ summit / 10σ scene.
# Default OFF (backward compat). Activar en profile experimental para A/B.
ENABLE_TEST1_PIXEL_FILTER: bool = bool(_p.get("enable_test1_pixel_filter", False))

# S99 Candidato B — recorte de compacidad ESPACIAL del path Test 1.
# El Test 1 integrado-ROI (Coppola 2015) es un test de DETECCIÓN: su
# mask_contributing marca todo píxel del ROI sobre la mediana del fondo. Sobre el
# glaciar nevado de Tupungatito en invierno eso es el mosaico nieve/roca entero
# (anillo difuso 1-3 km) → VRP suma el halo → factor ~8-30× MIROVA (que reporta el
# foco compacto, ~0.2 MW estable). El discriminante correcto es ESPACIAL (foco vs
# halo), NO térmico (gate t_bg refutado A54/S86). spatial_core_filter conserva solo
# el foco compacto alrededor del máximo de energía (TEST1_CORE_R_KM), conservando
# SIEMPRE el máximo (guard anti-FN: un foco sub-píxel genuino como Villarrica lava lake
# nunca queda en VRP=0), + lava extendida real (bt ≥ TEST1_CORE_BT_EXT_K). Análogo en
# pipeline del Núcleo F5' display (S95). Default OFF (backward compat). Activar en
# perfil A/B para validación (A18) antes de adopción operacional (A45).
ENABLE_TEST1_SPATIAL_CORE: bool = bool(_p.get("enable_test1_spatial_core", False))
TEST1_CORE_R_KM: float = float(_t.get("test1_core_r_km", 0.75))
TEST1_CORE_BT_EXT_K: float = float(_t.get("test1_core_bt_ext_k", 295.0))

# S99 DF-1 — Candidato Eq.16 lava lake sub-píxel (Coppola 2024 §Lava lakes,
# Burgi-Coppola). Hallazgo dormido: compute_vrp_lava_lake_eq16 estaba construido +
# testeado (test_vrp_regimes_lava_lake.py) pero nunca conectado. Cuando la fuente es
# Test 1 y el volcán es lava lake magmático (gate per-vol `lava_lake_magmatic` en
# volcanoes.yaml, Villarrica), Wooster/suma está fuera de rango (señal sub-píxel con
# BT mezclado); Eq.15+16 despeja el área caliente asumiendo T_e y aplica
# Stefan-Boltzmann → magnitud estilo MIROVA. Default OFF; A/B S99 (la validación S54
# que el diseño 2026-05-17 dejó pendiente). T_e=1000K es el riesgo a calibrar.
ENABLE_TEST1_LAVA_LAKE_EQ16: bool = bool(_p.get("enable_test1_lava_lake_eq16", False))
TEST1_LAVA_LAKE_TE_K: float = float(_t.get("test1_lava_lake_te_k", 1000.0))
TEST1_LAVA_LAKE_EPS: float = float(_t.get("test1_lava_lake_eps", 0.95))

# S99 Candidato C — filtro CONTEXTUAL del path Test 1 (la vía más fiel a MIROVA).
# El Test 1 integrado marca por exceso vs la mediana del anillo regional (1-3 km), que
# sobre glaciar está sesgada fría → marca el halo nival entero. MIROVA marca por
# criterio contextual (Tests 2/3, SP426.5: anómalo = supera a sus 8 vecinos). Cuando
# ON: el VRP del Test 1 suma solo los píxeles que también están en dnti_ctx_hot
# (intersección) = comportamiento MIROVA. Es el mecanismo de flagging LITERAL (no un
# proxy espacial). Riesgo: cráter embebido en roca tibia puede caer → FN (medir en A/B
# con canario). Default OFF. Alternativas previas: fondo-local refutado S62/A19,
# per-pixel mata recall S99. Ver docs/S99_TEST1_AB_RESULTS.md.
ENABLE_TEST1_CONTEXTUAL_FILTER: bool = bool(_p.get("enable_test1_contextual_filter", False))

# S99 Candidato C+keep-peak (híbrido) — el filtro contextual da el mejor ratio pero
# borra el cráter embebido (31 FN Tupun, A/B S99). Con este flag, tras intersectar con
# dnti_ctx_hot se CONSERVA siempre el píxel más caliente (cráter = más caliente entre los Test1)
# → guard anti-FN. Combina flagging fiel MIROVA (corta halo) + recall garantizado.
# Requiere enable_test1_contextual_filter=True. Default OFF.
ENABLE_TEST1_CONTEXTUAL_KEEP_PEAK: bool = bool(_p.get("enable_test1_contextual_keep_peak", False))

# S104 — co-validación NTI del Test1 integrado (realineamiento MIROVA). El Test1
# integra exceso de radiancia MIR ABSOLUTA → en volcanes nevados el terreno tibio
# de baja altitud (gradiente topográfico, NTI plano) supera la mediana del anillo,
# dispara el Test1 y arrastra el centroide ~9 km al N del cráter (Tupun/Villarrica/
# Llaima). Con este flag, solo los píxeles que también pasaron un path NTI relativo
# (Path C nti_rel ∪ Path D dNTI contextual) cuentan para disparar/integrar/posicionar
# (Coppola 2024 Eq.13). El valle tibio queda fuera; el lava lake real (que pasa dNTI)
# se conserva → recall protegido. Default OFF (A/B pendiente). Ver
# docs/AUDIT_S104_VIIRS_POSITION_OFFSET.md + docs/superpowers/specs/2026-06-09-*.
ENABLE_TEST1_NTI_COVALIDATION: bool = bool(_p.get("enable_test1_nti_covalidation", False))

# S104 V2 — el Test1 integra exceso de NTI (MIR−TIR) en vez de MIR absoluto. Cancela
# el gradiente topográfico de los nevados (V1 per-píxel refutada por A/B porque apaga
# el Test1; V2 valida por ground truth de 2 probes). Captura lava débil (NTI elevado
# en cráter, sin firma per-píxel) y rechaza el valle tibio (NTI plano). El VRP usa
# L_bg_mir sobre los píxeles NTI-elegidos. Default OFF (A/B pendiente, k_sigma a
# calibrar por SNR bajo). Ver docs/superpowers/specs/2026-06-09-*.md §V2.
ENABLE_TEST1_NTI_INTEGRAL: bool = bool(_p.get("enable_test1_nti_integral", False))
# S105 — fondo LOCAL sobre NTI en el Test1 (realineamiento MIROVA uniforme, Coppola
# 2024 Eq.13). Solo surte efecto junto a enable_test1_nti_integral. Cancela el sesgo
# topográfico residual del centroide del Test1 sin per-vol. Default OFF (A/B pendiente).
# Ver docs/superpowers/specs/2026-06-10-test1-local-bg-nti-design.md.
ENABLE_TEST1_LOCAL_BG_NTI: bool = bool(_p.get("enable_test1_local_bg_nti", False))

# S147 — el Test 1 integrado medido contra SU PROPIO nulo (D30). El estadistico suma solo los
# excesos POSITIVOS del disco, que es fisicamente correcto (un volcan agrega calor, no lo quita),
# pero se compara contra sigma*sqrt(N), que es la desviacion de la suma SIN recortar. Con ruido
# puro la suma recortada vale 0,399*N*sigma: sigma se cancela y el criterio pasa a depender del
# TAMANO DEL DISCO, no del calor (se cumple con N > 56,6; el disco tiene ~201 pixeles en VIIRS
# 375, 50 en 750 y 28 en MODIS). Con el flag encendido se resta la media nula y se divide por la
# desviacion del estadistico RECORTADO, asi que el umbral k recupera su significado.
# APAGADO: el cuanto lo decide el A/B, no el escritorio. Cota sobre lo persistido: apagaria el
# 88 % de los disparos en VIIRS 375 sin poner en riesgo ninguna pasada positiva
# (experiments/_s147/). Ver docs/S147_TEST1_ESTADISTICO_CORREGIDO.md y el banco
# tests/test_test1_estadistico_nulo_s147.py.
ENABLE_TEST1_NULL_CORRECTED: bool = bool(_p.get("enable_test1_null_corrected", False))

# S106 — ancla espacial honesta (design 2026-06-11). Solo POSICIÓN del record
# (final_hotspot_*), nunca magnitud/detección. OFF = comportamiento legacy.
ENABLE_HONEST_ANCHOR: bool = bool(_p.get("enable_honest_anchor", False))
# Destino de los records Test1-dominantes: "vent" (cráter, semántica integral)
# o "nti_peak" (píxel de NTI máximo del ROI — conserva fuente real offset).
HONEST_ANCHOR_TEST1_MODE: str = str(_p.get("honest_anchor_test1_mode", "vent"))
# S106 Fase 2 — espejos del ancla por sensor, flags SEPARADOS del de VIIRS375.
# MODIS NO puede activarse hasta resolver el fix de magnitud del destape (131
# records path-D first-pass inflados, design 2026-06-11 §4/§7 pre-comprometido).
ENABLE_HONEST_ANCHOR_MODIS: bool = bool(_p.get("enable_honest_anchor_modis", False))
# S111 D11 — gate del ancla honesta MODIS por señal-summit propia (design
# 2026-06-16). El override del ancla MODIS solo se aplica si hay ≥1 píxel del
# FIRST-PASS Tests 2&3 dentro del inner_radius (excluye la recaptura second-pass
# que el gate S85 preserva, A55). Default True: cuando el maestro se prenda, el
# gate evita promover el artefacto topográfico de NdC (A69). El brazo A/B
# "ancla-sin-gate" lo pone False para reproducir el ancla S106 puro.
ENABLE_HONEST_ANCHOR_MODIS_FIRST_PASS_GATE: bool = bool(
    _p.get("enable_honest_anchor_modis_first_pass_gate", True))
ENABLE_HONEST_ANCHOR_VIIRS750: bool = bool(_p.get("enable_honest_anchor_viirs750", False))

# S33 Driver B Phase 2 — filtro dual-ROI 5σ summit / 10σ scene aplicado a
# la mask final combinada (post-OR de todos los paths) antes de calcular
# n_anomalous_pixels, cluster_hotspots y vrp_mw.
# Phase 1 (test1_pixel_filter) cubre solo path Test 1; Phase 2 cubre TODOS
# los paths incluyendo Path D dNTI contextual (Coppola 2016a SP 426.5)
# que aporta los pixels marginales en Chaiten 14.5x y PCC 11.9x post-Phase 1.
# Default OFF (backward-compat). Activar en profile A/B para validación.
ENABLE_FINAL_PIXEL_FILTER: bool = bool(_p.get("enable_final_pixel_filter", False))

# S35 H8 — Filtro distance pixel-por-pixel en store.append_record.
# Cuando True, filtra anomaly_pixels in/out según volcano.radius_km en lugar
# del filtro all-or-nothing (basado en pixel más caliente individual).
# Bug pre-S35: cuando coexistían cluster summit + pixel lejano (incendio),
# el lejano "robaba" la decisión y se descartaba TODO. Reach 13.7% records
# Tier A en 30d. Fix sin cambio metodológico — alinea con MIROVA per-pixel.
# Default OFF (CLAUDE.md regla: requiere A/B antes de adopción operacional).
ENABLE_PIXEL_LEVEL_DISTANCE_FILTER: bool = bool(_p.get("enable_pixel_level_distance_filter", False))

# S33 D4 fix — Tupungatito 51% FNs sub-pixel: cuando Test 1 dispara, usar
# L_bg del anillo background global (5-25km) en lugar de test1_L_bg_local
# (ring 1-3km del cráter). En volcanes con geotermal crónico (Tupungatito,
# Lastarria fumarolas, Llaima cráter, Copahue lago ácido), el ring 1-3km
# está contaminado por el calor crónico — ΔL pixel-individual clip a 0 →
# suma=0 aunque Test 1 integrated SÍ haya detectado señal.
# Fallback a L_bg global anillo 5-25km (lejos del cráter) recupera la
# señal que el integrated trigger ya detectó.
# Default OFF (backward-compat). Activar via profile A/B.
ENABLE_TEST1_LBG_GLOBAL: bool = bool(_p.get("enable_test1_lbg_global", False))

# S111 Parte A (design 2026-06-16-test1-lowmag) — el Test1 gana final_hotspot_source
# (y con él el recompute de magnitud) cuando detectó summit pero el cluster rival es
# trivialmente débil (vrp < eps). Destapa la magnitud Muy Bajo (FN reactivación NdC
# 0.06 MW) que un cluster de 1 píxel con radiancia nula tapaba. Default OFF.
# SCOPE: solo VIIRS (process_viirs usa el helper resolve_test1_source_priority).
# process_modis NO está cubierto (mantiene su cascada inline) — el caso NdC es VIIRS375.
# INTERACCIÓN (verificación adversarial S111): NdC/Lascar/Lastarria tienen
# lbg_global_compatible=true + enable_test1_lbg_global ON → con este flag ON, su recompute
# usa el fondo GLOBAL (no local), que SOBRE-estima (~0.26 vs MIROVA 0.06) y puede inflar
# noches RUTINA. La calibración (Parte B) debe medir RUTINA inflada estratificada por
# esos 3 volcanes (criterio A66) antes de adoptar.
ENABLE_TEST1_PRIORITY_WEAK_CLUSTER: bool = bool(
    _p.get("enable_test1_priority_weak_cluster", False))
TEST1_WEAK_CLUSTER_EPS_MW: float = float(
    _t.get("test1_weak_cluster_eps_mw", 0.01))

# S112 Parte B Q3 (design 2026-06-16-test1-lowmag) — fondo de ANILLO INTERMEDIO para el
# recompute de magnitud del Test1. PRECEDENCIA sobre el global per-vol (S33 D4). En un
# cráter con calor crónico (NdC Nicanor, domo + lava reciente) el local 1-3 km está
# contaminado (→ exceso 0, FN) y el global 5-25 km es nieve fría de altura (→ exceso
# inflado ~4.4× MIROVA). El anillo intermedio [r_in, r_out] km queda fuera del halo
# crónico pero sobre terreno de altitud similar → fondo "Goldilocks". Default OFF
# (operacional inerte); se prueba en el A/B de calibración Muy Bajo (S112) contra las 6
# ALERTAS VIIRS375 NdC. NaN-safe: si el anillo no tiene min_pixels válidos cae al global/
# local (select_test1_effective_lbg). Helpers puros en pipeline/test1_integrated.py.
ENABLE_TEST1_INTERMEDIATE_BG: bool = bool(
    _p.get("enable_test1_intermediate_bg", False))
# (r_in_km, r_out_km) del anillo intermedio. 2-4 km y 3-5 km son los candidatos del A/B.
# Validación defensiva (S112 review LOW): un perfil mal escrito debe fallar con mensaje
# claro al cargar, no con un IndexError opaco dentro del loop de granules.
_ring_int = list(_t.get("test1_intermediate_bg_ring_km", [2.0, 4.0]))
if len(_ring_int) != 2 or not (float(_ring_int[0]) < float(_ring_int[1])):
    raise ValueError(
        "test1_intermediate_bg_ring_km debe ser [r_in, r_out] con r_in<r_out; "
        f"got {_ring_int}")
TEST1_INTERMEDIATE_BG_RING_KM: tuple[float, float] = (
    float(_ring_int[0]), float(_ring_int[1]))
TEST1_INTERMEDIATE_BG_MIN_PIXELS: int = int(
    _t.get("test1_intermediate_bg_min_pixels", 20))

# S27 MIROVA literal: flag para deshabilitar exclude_zones (parche nuestro).
# MIROVA NO usa máscaras geográficas (verificado vs Coppola 2016a, Coppola 2020,
# Laiolo 2026). Default true (operacional mantiene comportamiento actual);
# false en _mirova_literal para test A/B.
ENABLE_EXCLUDE_ZONES: bool = bool(_p.get("enable_exclude_zones", True))

# S37 H_D8_5 — algoritmo MIROVA literal (Coppola 2016a SP 426.5).
# Dos flags coordinados (eran tres) que activan el clon literal:
#   1. enable_eti_quadratic_scene: regresión cuadrática scene-wide
#      (NTI_bk = a·NTI²_app + b·NTI_app + c, eqs 4-5 paper) +
#      first pass Tests 2 ∧ 3 sobre dNTI/dETI contextuales.
#   2. enable_second_pass_adjacent: tras first pass, re-correr el cómputo
#      excluyendo active pixels (líneas 347-356 paper). Recapture pixels
#      marginales que el first pass perdió por contaminación de vecinos.
#   3. (retirado en S240, R17-03) la suma píxel por píxel de store.py: producción no la usaba y con la vía habría dado 0 MW.
# Default OFF en mirova_equivalent. Activar solo en _h_d8_5_full.yaml para A/B.
ENABLE_ETI_QUADRATIC_SCENE: bool = bool(_p.get("enable_eti_quadratic_scene", False))
ENABLE_SECOND_PASS_ADJACENT: bool = bool(_p.get("enable_second_pass_adjacent", False))
# S135 D2 — el segundo pase de Coppola sólo corre si el primero detectó algo y sólo
# refina los ADYACENTES (sp426_5.txt:329-341). Nuestro paso corría con el conjunto
# activo vacío en 2.295 de 3.164 records summit de VIIRS 375 m y sin restricción de
# vecindad. Flag OFF: el flip se decide por A/B (docs/PREREGISTRO_AB_D1_D2_S135.md).
ENABLE_SECOND_PASS_CONDITIONED: bool = bool(_p.get("enable_second_pass_conditioned", False))

# C2 multiplicadores σ contextual para Tests 2 (dNTI) y 3 (dETI), por ROI.
# Coppola 2016a Tabla 1 noche: 5σ summit (ROI1) / 10σ scene (ROI2).
# Tests 2 y 3 usan los mismos valores pero los expongo separados para
# afinamientos futuros (paper deja libertad ROI-specific).
C2_DNTI_SUMMIT_NIGHT: float = float(_t.get("c2_dnti_summit_night", 5.0))
C2_DNTI_SCENE_NIGHT: float = float(_t.get("c2_dnti_scene_night", 10.0))
C2_DETI_SUMMIT_NIGHT: float = float(_t.get("c2_deti_summit_night", 5.0))
C2_DETI_SCENE_NIGHT: float = float(_t.get("c2_deti_scene_night", 10.0))

# S38 D8 fix verdadero — cluster selection vent-anchored.
# A/B H_D8_5 (S37) refutó "MIROVA suma todo" empíricamente: el path ETI
# cuadrático del paper produce subset redundante con paths existentes,
# NO mejora recall. Re-análisis caso canónico Puyehue lacolito + Lascar
# Salar: el problema no es detección (clusters relevantes sí se detectan)
# sino selection — nuestro pipeline elige el cluster con vrp_mw máximo,
# que típicamente es el más grande, NO el más relevante volcanológicamente.
# Fix S38: cuando ON, cluster_hotspots() ordena por vent-anchored
# (clusters dentro de inner_radius_km ganan sobre lejanos, entre cada
# grupo el más cercano gana). Combinado con enable_pixel_level_distance_filter
# (H8 fix existente OFF default) para filtrar pixels lejanos individuales.
# Default OFF en mirova_equivalent. Activar solo en _d8_vent_anchored.yaml.
ENABLE_VENT_ANCHORED_CLUSTERING: bool = bool(_p.get("enable_vent_anchored_clustering", False))

# S58 H_S57_LOCAL_KERNEL — flag para activar background local kernel 3x3.
#
# Coppola 2024 chapter L1129 literal: "T_bk is retrieved from the pixels
# adjacent to the hot one". MIROVA usa kernel local 3x3 alrededor de cada
# hot pixel, NO median del ring 5-25km como nuestro pipeline actual.
#
# Hipotesis S56-S57: median(ring 5-25km) sesgado hacia caliente en Villarrica
# por incluir lake/valley adyacentes (1.5-3K mas caliente que summit nevado).
# Result: pixels summit reales con vrp_individual=0 por clip ΔL.
#
# Cuando flag ON: per_pixel_vrp_mw usa L_bg_local computed con kernel 3x3
# alrededor de cada hot pixel (excluye otros hot + NaNs).
# Default OFF: comportamiento legacy (L_bg = bt_to_spectral_radiance(t_bg_i04)).
#
# Implementacion en pipeline/vrp_regimes.py:compute_local_background (S57).
# Tests sinteticos en tests/test_local_kernel_background.py (8 PASS).
ENABLE_LOCAL_KERNEL_BG: bool = bool(_p.get("enable_local_kernel_bg", False))

# S107 §2 / D12 destape — fondo LOCAL de magnitud: corona del cluster CONTIGUO
# (Coppola 2016a Eq.6 "around the active cluster"). Recomputa pc.vrp_mw del
# cluster primario con la media BT del anillo que rodea TODO el cluster (NO el
# kernel per-pixel compute_local_background, que re-infla los INTERIORES de un
# blob compacto — gap A48). Cura los ~134 inflados warm-scene sin tocar detección.
# Default OFF (flag-OFF + A/B antes de adoptar, A45). Gatea el destape del ancla
# MODIS. Helpers pipeline/vrp_regimes.py:cluster_corona_background +
# cluster_vrp_mw_with_bg. Tests tests/test_cluster_corona_magnitude.py. Design
# docs/superpowers/specs/2026-06-13-magnitud-modis-fondo-local-design.md.
ENABLE_LOCAL_CLUSTER_MAGNITUDE: bool = bool(_p.get("enable_local_cluster_magnitude", False))
LOCAL_CLUSTER_MAG_MODE: str = str(_p.get("local_cluster_mag_mode", "footprint"))  # "footprint" (V-B) | "ring" (V-A)
LOCAL_CLUSTER_MAG_RING_PX: int = int(_p.get("local_cluster_mag_ring_px", 1))
LOCAL_CLUSTER_MAG_MIN_CORONA: int = int(_p.get("local_cluster_mag_min_corona", 4))

# S126 — corona Eq.6 en VIIRS 375. El path Test 1 de este sensor estima el fondo con
# un anillo fijo [1,5-3] km al cráter (TEST1_INTERMEDIATE_BG_RING_KM) mientras su ROI
# es el disco de 3 km (TEST1_ROI_KM): el anillo es el 75 % del área que mide, así que
# cada píxel se compara contra la media de sus propios tres cuartos exteriores y el
# clip a cero de process_viirs.py:1732 suma la mitad de arriba del ruido de esa misma
# corona. Coppola 2016a Eq.6 dice que L4bk sale de la media de los píxeles que RODEAN
# al clúster activo, que por construcción no contiene a los medidos.
# Flag propio del sensor (alcance acotado a VIIRS375 por decisión de Nicolás, S126),
# OFF default → mirova_equivalent no cambia (A45). Mismos helpers que MODIS
# (cluster_corona_background + cluster_vrp_mw_with_bg) y mismos parámetros
# LOCAL_CLUSTER_MAG_{MODE,RING_PX,MIN_CORONA}.
# Evidencia: docs/S126_COSTO_FILTRO_CONTEXTUAL.md · plan:
# docs/superpowers/plans/2026-08-28-corona-eq6-viirs.md
ENABLE_LOCAL_CLUSTER_MAGNITUDE_VIIRS375: bool = bool(
    _p.get("enable_local_cluster_magnitude_viirs375", False))

# S142 D22: sin la compuerta de temperatura en los Tests 2 y 3 y en el dNTI contextual (VIIRS 375).
# POR QUÉ: la fórmula de los Tests 2 y 3 de Coppola 2016a (p. 7) no tiene condición de temperatura.
# La compuerta `bt > t_bg + NTI_BT_SANITY_K` nació para el camino del NTI absoluto y se heredó a los
# contextuales; en un cono nevado de noche descarta al píxel con lava sub-píxel que está más frío que
# la mediana del anillo. Alcance: sólo process_viirs.py (MODIS y VIIRS 750 no la reciben). NO toca el
# camino B (NTI > K1, D23). Sola no devuelve alertas por el camino contextual (corrección S138: el
# segundo pase ya rescata esos píxeles), pero SÍ puede mover el camino del Test 1, porque la máscara
# contextual alimenta su filtro y su elección de fuente. Se evalúa en el A/B literal completo +
# ablaciones. OFF por A45.
ENABLE_TESTS_23_NO_BT_GATE_VIIRS375: bool = bool(
    _p.get("enable_tests_23_no_bt_gate_viirs375", False))

# S142 D25: fondo del VRP = media de la RADIANCIA de los vecinos NO alertados de cada píxel alertado
# (Coppola 2016a ec. 6; Fernandina 2025 p. 9; Campus 2024 p. 3; docs/MIROVA_DIVERGENCES.md D25).
# POR QUÉ: hoy el fondo es la mediana del anillo regional 5-25 km (o el kernel 3x3 opt-in de 5
# volcanes). En la cumbre helada el cráter queda más frío que esa mediana y el exceso se recorta a
# 0,0 MW aunque la detección lo haya aceptado. Precedencia: cuando está ON pisa al kernel opt-in y al
# anillo; el fondo de hoy queda como respaldo SÓLO para el píxel sin vecinos no alertados dentro de
# VRP_BG_NEIGHBOR_MAX_HALF_PX. El recorte a cero NO cambia (pregunta abierta al autor). VIIRS 375
# sólo. OFF por A45.
ENABLE_VRP_BG_NEIGHBOR_MEAN_VIIRS375: bool = bool(
    _p.get("enable_vrp_bg_neighbor_mean_viirs375", False))

# S145 D25 en M-band: el mismo fondo por vecinos, para VIIRS 750. Flag PROPIO y no el de I-band,
# porque la banda MIR es otra (M13 4,05 µm contra I04 3,74 µm) y porque la decisión de adoptar se
# toma por sensor, con su propio A/B. Comparte VRP_BG_NEIGHBOR_MAX_HALF_PX. OFF por A45: el sustrato
# medido en S145 (experiments/_s145_d25_v750/sustrato.json) dice que en V750 no destapa ninguna
# noche de alerta hoy sin cubrir y expone 1035 pasadas a publicar de más.
ENABLE_VRP_BG_NEIGHBOR_MEAN_VIIRS750: bool = bool(
    _p.get("enable_vrp_bg_neighbor_mean_viirs750", False))


def validar_vrp_bg_neighbor_max_half_px(valor) -> int:
    """Semiancho máximo (en píxeles) de la ventana del fondo por vecinos (S142 D25).

    1 = sólo los 8 vecinos; 3 = la ventana crece hasta 7x7 cuando TODOS los vecinos del píxel
    están alertados (interior de un cúmulo o de una colada). DECISIÓN DEL DUEÑO (S142): 3 por
    defecto, y el A/B barre 1 contra 3; el paper no trata el píxel sin vecinos no alertados.

    Es función y no una expresión suelta para que el test de perfil mal escrito pueda ejercer la
    regla sin crear un YAML dentro de `pipeline/profiles/` (el cargador sólo reconoce perfiles de
    ese directorio, así que un perfil roto de prueba quedaría versionado si el test se corta).
    """
    n = int(valor)
    if n < 1:
        raise ValueError(
            "vrp_bg_neighbor_max_half_px debe ser >= 1 (1 = los 8 vecinos); "
            f"recibido {n}")
    return n


VRP_BG_NEIGHBOR_MAX_HALF_PX: int = validar_vrp_bg_neighbor_max_half_px(
    _t.get("vrp_bg_neighbor_max_half_px", 3))

# S109 §1 — magnitud NÚCLEO FOCAL/CONTEXTUAL del cluster MODIS. Restringe la suma
# de pc.vrp_mw a los píxeles contextualmente anómalos (dnti_ctx ∪ {máximo}) del cluster
# YA seleccionado — el campo difuso topográfico (tibio uniforme, no anómalo vs sus 8
# vecinos = A69/D11) se cae; el foco discreto (cráter activo / lava / incendio) se
# conserva. Generaliza ctxpeak (VIIRS S100) a la magnitud del cluster eruption+test1.
# NO es fondo-local (no toca L_bg ni la radiancia per-pixel — solo SELECCIONA píxeles;
# guard A48). Cura los ~121 inflados MODIS donde MIROVA no publica MODIS (campo difuso,
# Coppola 2023 "insensitive to diffuse heat") y gatea el flip del ancla MODIS. Default
# OFF (flag-OFF + A/B antes de adoptar, A45). Helper vrp_regimes.cluster_focal_vrp_mw.
# Tests tests/test_focal_cluster_magnitude.py. Design
# docs/superpowers/specs/2026-06-14-magnitud-modis-nucleo-focal-design.md.
ENABLE_FOCAL_CLUSTER_MAGNITUDE: bool = bool(_p.get("enable_focal_cluster_magnitude", False))
FOCAL_CLUSTER_KEEP_PEAK: bool = bool(_p.get("focal_cluster_keep_peak", True))
# S112 — magnitud núcleo-focal portada a VIIRS750 (M13), frente A69/D11. process_viirs_mod.py
# era el ÚNICO path Test1 sin la cura (MODIS la tiene S109, VIIRS375 el contextual filter);
# su VRP al cráter está inflado 10-25× sobre MIROVA en los nevados por integrar el gradiente
# topográfico MIR sobre píxeles grandes (562.500 m²), EXCEPTO Lascar (foco real). Flag SEPARADO
# del global (que ya está ON para MODIS, #423) para mantener el port INERTE hasta su propio A/B
# con Lascar de canario (A45). Usa el mismo helper cluster_focal_vrp_mw + FOCAL_CLUSTER_KEEP_PEAK.
ENABLE_FOCAL_CLUSTER_MAGNITUDE_VIIRS750: bool = bool(
    _p.get("enable_focal_cluster_magnitude_viirs750", False))

# S40 cleanup paths viejos — flag para desactivar bt_path_hot path.
# Análisis empírico S39 (records operacional 30d): bt_path_hot solo
# contribuye EXCLUSIVAMENTE en 0-6 records de 1846 TPs totales en 11 vol
# Tier A. Test 1 integrated-ROI (test1_hot) + dNTI contextual (dnti_ctx_hot)
# cubren prácticamente todas las detecciones. bt_path puede ser redundante.
# Default true para backward-compat. A/B desactivar en _no_bt_path.yaml
# y comparar recall delta. Si baja < 1pp → safe retirar del clon literal.
ENABLE_BT_PATH_HOT: bool = bool(_p.get("enable_bt_path_hot", True))

# S46 Drift #1a — Coppola 2016a SP426.5:298-300 dice que Test 1 K1 pixels
# se "discard (unsuitable) for further steps". Nuestro código actual los
# mete al hot_mask reportable vía nti_path_hot — drift respecto al paper.
# Cuando ON: nti_path_hot NO contribuye al hot_mask. Su cálculo se mantiene
# para diagnóstico. Default OFF (backward-compat).
ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK: bool = bool(_p.get("enable_test1_k1_retire_from_hot_mask", False))

# D18 (S130) — la geometria del ROI1. Coppola 2016a SP426.5, verbatim: "the inner
# region (ROI1) consists of a box (5 x 5 km) centred on the volcano's summit".
# Una CAJA de 25 km2 IGUAL para todos; lo nuestro es un circulo de radio
# inner_radius_km que va de 3 km (Lastarria, PP) a 20 km (PCC). El ROI1 decide que
# umbrales rigen (N.sigma 5 / C1 0,003 adentro contra 10 / 0,010 afuera), asi que
# agrandarlo afloja el umbral sobre mas terreno.
#
# Medido: el 68,9 % de los pixeles que hoy reciben trato de summit no lo recibirian
# con la caja del paper, y el 42 % de las detecciones summit tienen su cluster
# fuera de ella — concentradas en los nevados de senal debil (Llaima 71,6 %,
# Copahue 69,5 %, Villarrica 66,4 %), justo donde vive el sesgo topografico A69,
# pero tambien donde vive cat-b real (Lastarria/Lazufre, PCC/lacolito).
#
# DEFAULT OFF y OFF en el operacional: la direccion del cambio es MENOS
# detecciones y mirova_equivalent prioriza recall sobre precision. Adoptarlo es
# decision de mision, no tecnica. Guard: tests/test_d18_roi1_caja_s130.py.
ENABLE_ROI1_BOX_PAPER: bool = bool(_p.get("enable_roi1_box_paper", False))
# Semilado de la caja en km. 2,5 => 5x5 km, la del paper. Parametrizado para que
# el A/B pueda barrer semilados sin tocar codigo.
ROI1_BOX_HALF_KM: float = float(_t.get("roi1_box_half_km", 2.5))

# F2.8 S73 — Defensa secundaria BT-level post Planck-inversion.
# Coppola 2025 Cap.11 Table 1: MODIS B21 fire channel saturation ≈ 500 K (low-gain).
# Cualquier BT > 500K en B21 indica L1B sentinel-extrapolation o anomalía física
# fuera del rango Wooster (que requiere 600-1500 K para error ±30%). Default ON
# como defense in depth complementaria al fix L1B (calibrate() filter dn > 32767).
# Ver docs/F28_SATURATION_INVESTIGATION.md sec 5.3.
# S120 (cacería): estos dos viven TOP-LEVEL en los yaml (mirova_equivalent.yaml
# y derivados) pero se leían solo de _p (sección paths:) → el yaml se ignoraba y
# regían los defaults (hoy coinciden true/500.0 — bomba latente si se editaba el
# yaml). Se leen de ambos niveles, top-level gana.
ENABLE_BT_SAT_SECONDARY_GUARD: bool = bool(_cfg.get("enable_bt_sat_secondary_guard", _p.get("enable_bt_sat_secondary_guard", True)))
# ⚠️ S219 (F1-306, A113): BT_SAT_MIR_K_MODIS (`bt_sat_mir_k_modis`, 500 K fijo) se retiró: el tope de K sale del
# rango válido de cada gránulo (pipeline/process_modis.py, fuera_del_rango_valido). Texto anterior:
# BT_SAT_MIR_K_MODIS: float = float(_cfg.get("bt_sat_mir_k_modis", _p.get("bt_sat_mir_k_modis", 500.0)))

# S132 — B22 como banda MIR primaria en MODIS (decisión #6 de AUDIT_S131 §4).
# POR QUÉ: Coppola 2016a SP426.5 l.141-144 construye L21ok "by using the L21 or L22
# radiance, depending on band 22 saturation (or not), respectively" — B22 manda y B21
# entra sólo cuando B22 saturó. El pipeline hacía lo inverso. B22 tiene NEdT 0,017 K
# contra 0,183 K de B21, así que la banda primaria decide cuánto ruido tiene el fondo y
# por lo tanto dónde caen los umbrales contextuales N·σ: esto mueve DETECCIÓN, no sólo
# magnitud (A67). Arranca OFF; la adopción va por A/B con reproc real y criterio
# pre-registrado, nunca por flip a ciegas.
ENABLE_MODIS_B22_PRIMARY: bool = bool(_cfg.get("enable_modis_b22_primary", _p.get("enable_modis_b22_primary", False)))

# S157 - longitud de onda por banda en la vuelta a radiancia de MODIS (hallazgo lateral de #869).
# POR QUE: la magnitud (Coppola 2016a p. 8, Ec. 6 y 7) es un exceso en RADIANCIA. El pipeline pasa por
# temperatura de brillo y vuelve a radiancia; la vuelta devuelve la radiancia medida solo si usa la misma
# longitud de onda que la ida. Con B22 primaria (K) la ida es con 3,959 um y la vuelta seguia con 3,929 um
# (la de B21): la magnitud MODIS sale 1,053 a 1,075 veces mas baja (experiments/_s157_lambda_b22/).
# ON: cada pixel vuelve con la lambda de su banda de origen y el fondo con la de la banda primaria.
# Arranca OFF: cambia la magnitud publicada; encenderlo es decision de Nicolas (A45).
ENABLE_MODIS_MIR_LAMBDA_POR_BANDA: bool = bool(_cfg.get("enable_modis_mir_lambda_por_banda",
                                                        _p.get("enable_modis_mir_lambda_por_banda", False)))

# S132 - origen de `distance_class` en MODIS (decision #4 de AUDIT_S131 §4).
# POR QUE: la etiqueta se deriva hoy del `final_hotspot`, que en MODIS es el maximo de MIR
# ABSOLUTA de la escena. A 1 km ese maximo esta dominado por el gradiente de altitud (A69)
# y cae a 21 km del crater; S131 midio que el maximo de la propia escena de MIROVA cae a
# 20,8 km, con correlacion 0,023 entre ambos. La etiqueta esta anclada a un punto que mide
# topografia, y como el dashboard la usa de compuerta, 1.073 de 1.233 detecciones MODIS con
# el cumulo a <=2 km del crater no se ven. ON deriva la etiqueta del `primary_cluster`.
# Arranca OFF: S113 cerro a proposito la cara far->summit del bug A46 (A81) midiendola sobre
# VIIRS; la evidencia de S131 es nueva y es de MODIS, asi que el flip necesita el numero de
# MODIS. El flag existe para poder medirlo.
ENABLE_MODIS_DISTANCE_CLASS_FROM_CLUSTER: bool = bool(_cfg.get("enable_modis_distance_class_from_cluster", _p.get("enable_modis_distance_class_from_cluster", False)))

# S132 - area de pixel MEDIDA en la geolocalizacion del granule (decision #5 de AUDIT_S131).
# POR QUE: la energia radiante es radiancia x area, y un pixel oblicuo cubre mucho mas
# terreno que uno nadir; S131 midio que el area explica el gradiente cenital COMPLETO en
# VIIRS (0,77 -> 0,45 sin corregir; 0,79-0,87 plano con la ley del ATBD). Se MIDE en vez de
# modelarse porque el bow-tie de VIIRS da saltos de agregacion que ningun modelo analitico
# reproduce (ver pixel_areas_from_geolocation). Arranca OFF: cambiar el area cambia la
# magnitud de todos los records y, por A67, tambien puede cambiar la DETECCION, porque el
# area multiplica dentro de la integral de energia del Test 1. Adopcion por A/B con reproc
# real y criterio pre-registrado. NO extender a MODIS por extrapolacion (S131 midio 50 pares
# y un solo volcan).
ENABLE_GEOLOCATED_PIXEL_AREA: bool = bool(_cfg.get("enable_geolocated_pixel_area", _p.get("enable_geolocated_pixel_area", False)))

# F31 S75 — VRPTIR Aveni 2025 GRL doi:10.1029/2024GL113324 opt-in feature flag.
# Permite usar el método VRPTIR (TIR single-band 10.5-12 μm) para retrieval de
# RP de features moderate-to-low-temperature (300-600 K): crater lakes,
# fumarole fields, hydrothermal systems. Complementario a Wooster MIR
# (válido 600-1500 K). Coeficientes verificados verbatim contra PDF S74 (A35
# confidence:HIGH, PR #150). Ver docs/F31_AVENI_GRL_2025_EXTRACT.md.
#
# Default: OFF. Habilitar solo en perfil experimental_lowT.yaml para piloto
# en volcanes candidatos (Lastarria, Copahue, Planchón-Peteroa, Villarrica
# lava lake). EXCLUIR PCC (A20 no-focal — invalida single-pixel TIRVolcH).
#
# Pre-requisito operacional: TIRVolcH detector (Aveni 2024 RSE) — Plan F31
# Task A1 (subagente paralelo S75). Sin TIRVolcH activo, flag no tiene efecto
# operacional — la función vrptir.vrp_tir es standalone llamable directo
# en experimentos pero NO se integra a process_viirs por defecto.
#
# NOTA: flags top-level del yaml usan _cfg.get() (no _p.get()). _p=_cfg["paths"]
# solo lee sub-section. Refactor profile loader S75+ recomendado para
# normalizar a una sola fuente top-level. Mismo bug latente en
# enable_bt_sat_secondary_guard pero su default True coincide con yaml.
ENABLE_VRPTIR_AVENI: bool = bool(_cfg.get("enable_vrptir_aveni", False))
VRPTIR_T_MIN_K: float = float(_cfg.get("vrptir_t_min_k", 300.0))    # rango validez inferior
VRPTIR_T_MAX_K: float = float(_cfg.get("vrptir_t_max_k", 600.0))    # rango validez superior
VRPTIR_K_TIR_I5: float = float(_cfg.get("vrptir_k_tir_i5", 60.17))  # μm·sr VIIRS I5 11.45 μm

# S72 F2.3 — Coppola 2016a SP 426.5 §267-273 dice que pixels "unsuitable"
# (edge de matriz + dNTI<-0.1 + dETI<-0.1) NO entran al pool μ/σ de la rama
# estadística de Tests 2/3 ni al hot mask path D contextual. Previo a S72 F1.2
# (PR #115) los floors estaban hardcoded -0.1 dentro de build_unsuitable_mask
# y se aplicaban siempre que first_pass_tests_2_and_3 corría. Ese fix entró
# en mirova_equivalent operacional sin gating explícito.
#
# Cuando ON (default True post-F1.2.a): floors dNTI/dETI = -0.1 y, en los
# procesadores, apply_unsuitable_filters=True en contextual_dnti_hot_mask /
# dual_roi_contextual_dnti_hot_mask. Cuando OFF: floors = -inf (no filtran)
# y path D contextual no aplica filtros — comportamiento pre-F1.2.a.
#
# Independiente de ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK (§298-300 K1 retire)
# para permitir A/B aislados S72 F2.3.
ENABLE_UNSUITABLE_FILTERS_267_273: bool = bool(
    _p.get("enable_unsuitable_filters_267_273", True)
)

# S136, la conectiva de los Tests 2 y 3: la FÓRMULA del paper contra su PROSA.
#
# La fórmula (verificada en el PDF p.7, el `or` está literal en su propia línea) es
#   dNTI > C1  OR  dNTI > μ + C2·σ   →   thr = min(C1, μ + C2·σ)
# y es el comportamiento por defecto (OFF). Pero la prosa del MISMO paper, tres líneas más
# abajo, describe lo contrario: "the parameter C1 implies that a minimum threshold needs to be
# exceeded (...) HOWEVER, when highly variable scenes are analysed, the detection is achieved
# using statistical analysis of the whole scene" → C1 como cota INFERIOR y el contraste mandando
# en escenas variables, o sea thr = max(C1, μ + C2·σ).
#
# Medido S136: con la fórmula el piso C1 gobierna el 100 % de los records de MODIS y el 99,9 %
# de VIIRS, así que el contraste con la escena NUNCA decide; y en los tres casos NEGATIVOS del
# Apéndice A (Dubbi, Tolbachik, Stromboli) detectamos donde el autor publica que su algoritmo no
# detecta. Nota histórica: el proyecto usaba `max` y lo cambió a `min` en S46 Task 5 como "bug
# fix" de fidelidad a la fórmula (ver el comentario en detection_context.py), así que encender
# este flag es volver a ese comportamiento con criterio de decisión externo.
#
# Cuando ON: thr = max(...) en first_pass_tests_2_and_3 Y en second_pass_adjacent (el paper
# reaplica los Tests 2/3 en el second run, §354-356). Adopción sujeta a A/B con criterio
# pre-registrado (A18/A91); el patrón de medida es la batería del Apéndice A.
# Detalle: experiments/_s136/LA_CONECTIVA_DE_LOS_TESTS_23.md
ENABLE_TESTS_23_PROSE_BRANCH: bool = bool(
    _p.get("enable_tests_23_prose_branch", False)
)

# S46 Drift #1b — Coppola 2016a SP426.5:352-356 dice "step 2 is performed a
# second time, being particularly careful to eliminate all of the 'active'
# pixels already detected". Nuestro bg_vals NO excluye pixels Test 1 K1 active,
# contaminando t_bg/std_bg si hay anomalías cerca/dentro del ring.
# Cuando ON: compute_bg_stats excluye pixels NTI > NTI_K1 antes de computar
# t_bg/std_bg. Default OFF (backward-compat).
ENABLE_TEST1_K1_BG_EXCLUDE: bool = bool(_p.get("enable_test1_k1_bg_exclude", False))

# S46 Drift #7 — Coppola 2016a SP426.5 línea 201-202 + Eq.7 dicen:
# "resampled within a 50x50 km grid... spatial resolution of the resampled
# MODIS pixels is 1 km" y "A_PIX is the pixel size (1 km^2 for the resampled
# MODIS pixels)". MIROVA usa A_pix nadir-fijo en los 3 sensores (CLAUDE.md
# regla científica). Flags opt-in por sensor para preservar calibración
# empírica S14 (MODIS sec^3, VIIRS factor lineal 1-2x) como default.
# Cuando ON: A_pix uniforme (1 km^2 MODIS, 0.140625 km^2 VIIRS I, 0.5625 km^2
# VIIRS M) — clon literal MIROVA.
ENABLE_NADIR_FIXED_PIXEL_AREA_MODIS: bool = bool(
    _p.get("enable_nadir_fixed_pixel_area_modis", False)
)
ENABLE_NADIR_FIXED_PIXEL_AREA_VIIRS: bool = bool(
    _p.get("enable_nadir_fixed_pixel_area_viirs", False)
)

# S46 Drift #2+#3 — Coppola 2016a SP426.5 líneas 316-325 dicen literalmente:
#   Test 2: dNTI > C1   OR   dNTI > μ_dNTI + C2·σ_dNTI
#   Test 3: dETI > C1   OR   dETI > μ_dETI + C2·σ_dETI
#   pixel active ⇔ Test 2 ∧ Test 3
# Implementación actual contextual_dnti_hot_mask sólo computa `dnti > c1` (drift):
# falta Test 3 (dETI), falta rama OR estadística, falta dual-ROI Tabla 2.
# Cuando ON: paths legacy (bt_path, nti_path, dnti_ctx, test1) se calculan para
# diag pero NO contribuyen al hot_mask — éste se obtiene de first_pass_tests_2_and_3.
ENABLE_FIRST_PASS_TESTS_2_AND_3: bool = bool(
    _p.get("enable_first_pass_tests_2_and_3", False)
)
# ENABLE_DUAL_ROI_FIRST_PASS activa Tabla 2 noche: C1=0.003/C2=5 summit,
# C1=0.010/C2=10 scene. Off → set uniforme summit. Solo aplica si
# ENABLE_FIRST_PASS_TESTS_2_AND_3 está ON.
ENABLE_DUAL_ROI_FIRST_PASS: bool = bool(
    _p.get("enable_dual_roi_first_pass", False)
)

# S46 Task 6 Variante 13 EXPERIMENTAL — Di Bella 2024 n=12 noche VIIRS.
# NO clon literal MIROVA. Di Bella es INGV Catania (regla S26, NO MIROVA).
# Permite reemplazar Coppola C2=5/10 (Tabla 1 noche) con n=12 (Di Bella 2024
# RSDF Z-score) en first_pass_tests_2_and_3 dentro de los procesadores VIIRS
# (I-band 375m y M-band 750m). MODIS NO recibe override (drift solo VIIRS).
# Comparación empírica vs Coppola C2=5/10 en A/B aislado objetivo (2).
# Default None: preserva legacy (sin override). Cuando float, overrides
# summit y scene C2 (dNTI y dETI) simultáneamente.
VIIRS_C2_OVERRIDE_NIGHT = _p.get("viirs_c2_override_night", None)
if VIIRS_C2_OVERRIDE_NIGHT is not None:
    VIIRS_C2_OVERRIDE_NIGHT = float(VIIRS_C2_OVERRIDE_NIGHT)

# S46 Ronda 2 — overrides param C1/C2 summit para exploración A/B
# (Coppola 2016a Tabla 1 default: C1_summit=0.003, C2_summit=5).
# Aplican a first_pass_tests_2_and_3 + second_pass_adjacent (los 3 sensores).
# Defaults None preservan paper-Tabla 1 literal.
C1_SUMMIT_OVERRIDE = _p.get("c1_summit_override", None)
if C1_SUMMIT_OVERRIDE is not None:
    C1_SUMMIT_OVERRIDE = float(C1_SUMMIT_OVERRIDE)
C2_SUMMIT_OVERRIDE = _p.get("c2_summit_override", None)
if C2_SUMMIT_OVERRIDE is not None:
    C2_SUMMIT_OVERRIDE = float(C2_SUMMIT_OVERRIDE)

# S71 D9 fix — 3 alternativas A/B para mitigar FPs path D contextual en cirrus
# (fondo frío t_bg < ~265K). Ver experiments/127_path_d_tbg_calibration/ y
# docs/MIROVA_DIVERGENCES.md D9. Las 3 son ortogonales — cualquier combinación
# válida; defaults OFF preservan operacional.
#
# Opción A: gate atmosférico. Si t_bg < min_k, omitir el firing contextual
# (first_pass Tests 2&3 + path D legacy dnti_ctx). Default None = OFF.
PATH_D_ATM_GATE_TBG_MIN_K = _p.get("path_d_atm_gate_tbg_min_k", None)
if PATH_D_ATM_GATE_TBG_MIN_K is not None:
    PATH_D_ATM_GATE_TBG_MIN_K = float(PATH_D_ATM_GATE_TBG_MIN_K)

# Opción B: co-validación. Cuando ON, el firing contextual (first_pass o path
# D legacy) solo cuenta si BT path O NTI path también dispararon en la escena.
# Si solo first_pass/dnti_ctx fired aislado → descartar contribución contextual.
PATH_D_REQUIRES_COVALIDATION: bool = bool(
    _p.get("path_d_requires_covalidation", False)
)

# Opción C: cap magnitud. Cuando el firing es solo contextual (BT/NTI = 0) AND
# t_bg < cap_tbg_max_k, capear pc.vrp_mw a cap_mw. Ambos defaults None = OFF.
PATH_D_ONLY_CAP_MW = _p.get("path_d_only_cap_mw", None)
if PATH_D_ONLY_CAP_MW is not None:
    PATH_D_ONLY_CAP_MW = float(PATH_D_ONLY_CAP_MW)
PATH_D_ONLY_CAP_TBG_MAX_K = _p.get("path_d_only_cap_tbg_max_k", None)
if PATH_D_ONLY_CAP_TBG_MAX_K is not None:
    PATH_D_ONLY_CAP_TBG_MAX_K = float(PATH_D_ONLY_CAP_TBG_MAX_K)

# S46 Task 5 Drift #4, Coppola 2016a SP426.5:347-356 dice literalmente:
#   "active pixels may strongly modify the average values of their surroundings,
#    with a consequent decrease in the dNTI and dETI values of adjacent pixels.
#    To avoid this problem, step 2 (spatial analysis) is performed a second time,
#    being particularly careful to eliminate all of the 'active' pixels already
#    detected"
# La flag ENABLE_SECOND_PASS_ADJACENT (definida arriba en bloque H_D8_5 S37)
# controla activación. ENABLE_DUAL_ROI_SECOND_PASS activa Tabla 2 noche thresholds
# summit/scene en el second-pass. Off → set uniforme summit. Solo aplica si
# ENABLE_SECOND_PASS_ADJACENT está ON.
ENABLE_DUAL_ROI_SECOND_PASS: bool = bool(
    _p.get("enable_dual_roi_second_pass", False)
)

# --- F52-B S77 (A45) — Single-pixel mode régimen sub-MW (drift T1.5 S72 fix).
# Cuando un cluster cae en régimen sub-MW (vrp_mw_sum < threshold Y n_pixels
# <= max_pixels), reportar `pc.vrp_mw = max(per_pixel_vrp)` (single pixel
# hottest) en vez de la suma. Alinea con MIROVA NRT single-pixel reporting en
# sub-MW (0.21-0.45 MW canónicos). Volcanes corregidos:
#   - Tupungatito (ratio 30.15× pre-fix), Chaitén (2.53×), PP (2.10×),
#     PCC (0.48× sub-estimación, patrón opuesto misma causa raíz).
# Default ON. Ver pipeline/single_pixel_mode.py + tests/test_single_pixel_mode_f52b.py.
# Tag defensivo: pre-s77-f52b-single-pixel-sub-mw. Refs PRs #191 + #192, A45.
ENABLE_SINGLE_PIXEL_SUB_MW_MODE: bool = bool(
    _cfg.get("enable_single_pixel_sub_mw_mode", False)
)
SUB_MW_REGIME_THRESHOLD_MW: float = float(
    _cfg.get("sub_mw_regime_threshold_mw", 5.0)
)
SINGLE_PIXEL_MAX_CLUSTER_PIXELS: int = int(
    _cfg.get("single_pixel_max_cluster_pixels", 3)
)

# --- F46 S77 (A45) — gate consistencia MIR/NTI + threshold subido sobre vrp_tir_mw.
# Helper `pipeline.process_viirs._compute_vrp_tir_with_gate` (Opción A+B
# combinada). Default ON post-fix. Cuando OFF, comportamiento legacy
# `max(0.5, 4σ)` sin gate. Ver docs/F46_VRP_TIR_BUG_S76.md §5.3 y
# tests/test_vrp_tir_consistency_gate_f46.py.
ENABLE_VRP_TIR_CONSISTENCY_GATE: bool = bool(
    _cfg.get("enable_vrp_tir_consistency_gate", True)
)
VRP_TIR_FLOOR_K: float = float(_cfg.get("vrp_tir_floor_k", 3.0))
VRP_TIR_N_SIGMA: float = float(_cfg.get("vrp_tir_n_sigma", 6.0))

# --- F46 provisional gate S81 (A45) — vrp_tir_mw silenciado hasta fix completo.
# Default True (legacy behavior); profiles operacionales setean False para
# evitar exposición de outliers Stefan-Boltzmann sobre máscara contaminada
# (726 records >1000× vs vrp_mir_mw detectados en auditoría S81 frente #3).
# Cuando False, _compute_vrp_tir_with_gate retorna 0.0 incondicionalmente.
# Ver docs/F46_VRP_TIR_GATE_S81.md (mitigación) y docs/F46_VRP_TIR_BUG_S76.md
# (plan completo Coppola 2024 Eq.16 background subtraction).
ENABLE_VRP_TIR_OUTPUT: bool = bool(_cfg.get("enable_vrp_tir_output", True))

# F70.2 — sustrato geométrico de la detección: swath crudo (False, actual) vs
# grilla UTM regular resampleada (True). POR QUÉ: MIROVA recorta y resamplea a
# 1 km ANTES de detectar porque su esquema "requires homogenous pixel scale"
# (Coppola 2016a ~L162); sobre swath un vecino off-nadir se estira hasta ~10 km²
# y "los 8 vecinos" son objetos distintos en cada pasada. Arranca APAGADO: el
# operacional no cambia hasta el veredicto del A/B F70.3 (A45).
# OJO (S124, trampa A48 por segunda vez en la misma sesión): va en `_t`, no
# en `_cfg`. Todos los `enable_*` viven bajo `thresholds:` en el YAML; leerlo
# del nivel superior hacía que un perfil con el flag prendido igual arrancara
# apagado, y el A/B de F70.3 habría salido nulo sin ningún síntoma.
ENABLE_UTM_REGRID: bool = bool(_t.get("enable_utm_regrid", False))

# S162 V750-A, vía «código MIROVA» para VIIRS 750 (pipeline/mirova_v750_codigo.py). POR QUÉ: medido en S159 y V750-C,
# las piezas del código operacional de MIROVA no se pueden trasplantar sueltas sobre K: el fondo del código enciende
# cumbres tibias que MIROVA calla porque MIROVA las interpola a su grilla antes de detectar. La vía corre el paquete
# entero (grilla de MIROVA, detector del .m, fondo del .m, suma de los alertados). APAGADA: con False no corre ninguna
# línea del módulo y el procesador V750 es el de hoy bit a bit. Encenderla exige el sello de V750-A, su censo y su
# sombra, tag defensivo y el sí explícito de Nicolás (A45). Va en `_t`, como todo `enable_*` (S124, A89).
ENABLE_V750_CODIGO_MIROVA: bool = bool(_t.get("enable_v750_codigo_mirova", False))

# S164 MOD-D fase 3, la misma vía para MODIS (pipeline/mirova_v750_codigo.py con FAMILIAS["MODIS"]). POR QUÉ: el censo
# MOD-D (5.465 pasadas nocturnas, verificado) midió que el código de MIROVA portado a MODIS, con el fondo según la regla
# de fillmissing2 de MATLAB, se equivoca menos que K contra MIROVA (8 errores contra 49) y acerca la magnitud. Nicolás lo
# aprobó como CANDIDATO (2026-10-26) y confirmó que entra APAGADA: con False no corre ninguna línea de la vía y el
# procesador MODIS es el de hoy bit a bit. Encenderla exige reproceso verificado y el sí de Nicolás (A45). En `_t`.
ENABLE_MODIS_CODIGO_MIROVA: bool = bool(_t.get("enable_modis_codigo_mirova", False))

# S165, geolocalización MxD03 de MODIS (plan 2026-10-25-flag-mxd03-modis). POR QUÉ: `_interp_geo` estira la grilla de
# 5 km del MxD021KM como si cada muestra estuviera en el píxel 5i cuando está en el 5i+2, y cada píxel recibe la
# posición de su vecino: el cráter queda corrido 1 a 3 km hacia el nadir y hasta 11,5 km en el borde del barrido (A61
# H2). El A/B MOD-B (5.465 pasadas) dio CUMPLE SIN DAÑO con la posición del MxD03. Tres flags, cada uno se mide aparte:
#   GEO_MXD03: la posición de cada píxel sale del MxD03 (si no se puede leer o no calza, la interpolada, y el record
#              lo declara en `geo_fuente`);
#   CRATER_SIN_DATO: sólo con GEO_MXD03; si el cráter cae en relleno o en el borde del gránulo, no hay record (una
#              pasada que no miró el cráter no es un negativo; A61 H1, VA61-01);
#   DIST_DESDE_CRATER: la distancia del píxel anómalo, y con ella la etiqueta summit/far, se mide desde el cráter y no
#              desde el centro del volcán (A61 H5); el anillo de fondo no cambia (D17).
# APAGADOS: con False el procesador MODIS es bit a bit el del tag pre-s165-mxd03-modis. Encenderlos es decisión de
# Nicolás (A45). En `_t`, como todo `enable_*` (S124, A89).
ENABLE_MODIS_GEO_MXD03: bool = bool(_t.get("enable_modis_geo_mxd03", False))
ENABLE_MODIS_CRATER_SIN_DATO: bool = bool(_t.get("enable_modis_crater_sin_dato", False))
ENABLE_MODIS_DIST_DESDE_CRATER: bool = bool(_t.get("enable_modis_dist_desde_crater", False))

# S165 V375-E (PD3), la misma vía para VIIRS 375 (pipeline/mirova_v750_codigo.py con FAMILIAS["VIIRS375"]: bandas I4 e
# I5, grilla de 134 x 134 de 375 m, caja C13 en el cráter de PD1). POR QUÉ: V375-C midió que el código de MIROVA llevado
# a 375 da la magnitud de MIROVA al milésimo (C13: 0,999) donde K la da a dos tercios; antes de medir el paquete contra K
# (experiments/_s162_v375/PREREGISTRO_E.md) la vía tiene que vivir en pipeline/. Nicolás autorizó cablearla APAGADA
# (A45, 2026-10-27, tag pre-s165-via-375): con False no corre ninguna línea de la vía y el procesador de 375 es el de hoy
# bit a bit. Encenderla exige el sí de Nicolás (A45). En `_t`.
ENABLE_V375_CODIGO_MIROVA: bool = bool(_t.get("enable_v375_codigo_mirova", False))

# S216, decisión 6 del acta de la auditoría S213 (D-603): origen de la distancia que decide cumbre o lejana en la vía.
# POR QUÉ: con el vent publicábamos como cráter calor que la tabla de MIROVA llama lejano, y al revés. Sus .m no
# clasifican cumbre o lejana, así que su origen no está demostrado; contra su tabla, en las pasadas cuya publicación
# cambia, el centro de su grilla (X0, Y0) acierta 8 de 8 y el vent 0 de 8 (experiments/_s214_acta6/INFORME.md).
# Nicolás eligió (X0, Y0), sólo hacia adelante (2026-12-09, A45, tag pre-s216-decision6). Con False la vía mide desde
# el vent, bit a bit como antes. Lo que el tablero rotula «del cráter» sigue midiendo desde el cráter. La lee pipeline/mirova_v750_codigo.py (calcular_vrp_granulo). En `_t`.
ENABLE_VIA_CLASE_DESDE_CENTRO_GRILLA: bool = bool(_t.get("enable_via_clase_desde_centro_grilla", False))

# S217: las muestras I04 saturadas de VIIRS 375 entran a la vía con el techo del sensor (4,65933 W m-2 sr-1 um-1, Tabla
# C.3 del VIIRS L1B UserGuide). POR QUÉ: el L1B de NASA guarda la cuenta saturada calibrada (unos 357 K) y no el techo
# (diagnóstico S217, run 48615999496); con ese valor Chillán 2026-12-03 19:42 dio 43,66 MW contra 113,55 de MIROVA, y con
# el techo 116,74. Nicolás autorizó corregirlo (A45, 2026-12-10, tag pre-s217-saturacion-v375). Con False la vía es bit a
# bit la de antes. La lee pipeline/mirova_v750_codigo.py (calcular_vrp_granulo); sólo VIIRS 375. En `_t`.
ENABLE_V375_SATURADAS_AL_TECHO: bool = bool(_t.get("enable_v375_saturadas_al_techo", False))

# S248: en VIIRS 375 y 750 los triángulos de la interpolación se trazan en grados, como MIROVA, y no en metros UTM. POR
# QUÉ: unen píxeles distintos y en un foco chico cambian el calor de la celda del cráter (remuestrear_grilla). Aprobado
# por Nicolás el 2026-12-28 (A45, tag pre-s248-triangulos). Con False la vía es bit a bit la de antes. MODIS no lo usa.
# La lee pipeline/mirova_v750_codigo.py (calcular_vrp_granulo). En `_t`.
ENABLE_VIIRS_TRIANGULOS_EN_GRADOS: bool = bool(_t.get("enable_viirs_triangulos_en_grados", False))

# S248: MODIS se mide como MIROVA: sin las filas que repiten el barrido anterior, con los triángulos en grados y restando a
# cada celda alertada la media de sus vecinas no alertadas. POR QUÉ: así lo dicen los GeoTIFF y el archivo público de MIROVA
# (D28, D40, D41); van juntas porque por separado casi no mejoran. Aprobado por Nicolás el 2026-12-28 (A45, tag
# pre-s248-modis). Con False la vía de MODIS es bit a bit la de antes. La lee pipeline/mirova_v750_codigo.py. En `_t`.
ENABLE_MODIS_FILAS_GRADOS_FONDO: bool = bool(_t.get("enable_modis_filas_grados_fondo", False))

# S250, reglas de MIROVA que faltaban en la vía, cada una con su interruptor (D42 a D47; tag pre-s250-reglas-mirova). Cuáles
# rigen en producción lo dice pipeline/profiles/mirova_equivalent.yaml: las que cumplieron su prueba.
# POR QUÉ: con ellas la vía da la cifra de MIROVA en 382 de 396 alertas VIIRS 375 de
# NOAA-20 y 21 (hoy 343) y en más pasadas MODIS de noche, pero se hallaron mirando esas mismas pasadas. Las aplica y las
# escribe en el record pipeline/mirova_v750_codigo.py (diag_codigo_mirova.reglas_mirova) según pipeline/reglas_mirova.py.
# Con todas apagadas la vía es bit a bit la de antes. VIIRS 750 sólo usa la del fondo. En `_t`.
#   TECHO_367K        la I04 saturada entra con la radiancia de 367 K y no con 4,65933 (sólo con SATURADAS_AL_TECHO)
#   CAJA_*            caja sensible de grillas_mirova.yaml (cajas_sensibles): CENTRO, 2,5 km alrededor de (X0, Y0) en todos menos
#                     Cordón Caulle y Tupungatito; 7KM, 3,5 km en Chaitén y Copahue; CAULLE, la suya; MODIS_CAJA_PROPIA, 3,5 km
#                     en Chaitén y Copahue
#   DIA_20_15         de día, 20 desviaciones fuera de la caja sensible y 15 dentro
#   PISO_DIA_004      de día, contraste mínimo de 0,04 y no de 0,02, cerca y lejos
#   BANDA32           NTI con la banda 32: apagada, hibrida (temperatura aparente con la 31) o paper (32 en todo)
#   FONDO_DESDE_SUR   VIIRS 375 y 750: el fondo se rellena con la fila 1 al sur, como arma MIROVA su matriz (D47)
#   SIN_CORTE_REFLEJO no anular la pasada por reflejo solar; publicarlo lo decide Nicolás
from .reglas_mirova import variante_b32 as _variante_b32  # noqa: E402

ENABLE_V375_TECHO_367K: bool = bool(_t.get("enable_v375_techo_367k", False))
ENABLE_V375_CAJA_CENTRO: bool = bool(_t.get("enable_v375_caja_centro", False))
ENABLE_V375_CAJA_7KM: bool = bool(_t.get("enable_v375_caja_7km", False))
ENABLE_V375_CAJA_CAULLE: bool = bool(_t.get("enable_v375_caja_caulle", False))
ENABLE_V375_DIA_20_15: bool = bool(_t.get("enable_v375_dia_20_15", False))
ENABLE_V375_PISO_DIA_004: bool = bool(_t.get("enable_v375_piso_dia_004", False))
ENABLE_V375_SIN_CORTE_REFLEJO: bool = bool(_t.get("enable_v375_sin_corte_reflejo", False))
ENABLE_VIIRS_FONDO_DESDE_SUR: bool = bool(_t.get("enable_viirs_fondo_desde_sur", False))
MODIS_BANDA32_NOCHE: str = _variante_b32(_t, "modis_banda32_noche")
MODIS_BANDA32_DIA: str = _variante_b32(_t, "modis_banda32_dia")
ENABLE_MODIS_CAJA_PROPIA: bool = bool(_t.get("enable_modis_caja_propia", False))
ENABLE_MODIS_SIN_CORTE_REFLEJO: bool = bool(_t.get("enable_modis_sin_corte_reflejo", False))

# S251, tres reglas más sobre la orilla de la grilla (D48 y D49), EN PRUEBA y apagadas en producción; sólo las enciende el perfil de
# reproceso _s172_retro_s251. POR QUÉ: MIROVA bota el suelo de afuera de su grilla antes de interpolar; con eso la vía recupera
# 34 alertas y no enciende ninguna pasada quieta de 7.823 (la prueba sellada en pasadas nuevas: D48). Van juntas: el
# recorte solo deja sin medir focos MODIS que MIROVA mide. Con todas apagadas la vía es bit a bit la de antes. En `_t`.
#   *_RECORTE_CUADRO           por sensor: entran sólo los píxeles dentro del cuadro de los centros de celda. Prueba sellada: SIN
#                              DAÑO en MODIS y VIIRS 375, NO CUMPLE en VIIRS 750 (el perfil de reproceso lo deja apagado ahí)
#   SIN_CORTE_MEDIA_ESCENA     MODIS no se descarta por tener la mitad o más de la grilla sin dato
#   FONDO_NULO_POR_VECINAS     MODIS: «fondo no estimado» sólo si ninguna alertada tiene una vecina libre con dato (con
#                              FILAS_GRADOS_FONDO, que es la que toma el fondo de las vecinas)
ENABLE_MODIS_RECORTE_CUADRO: bool = bool(_t.get("enable_modis_recorte_cuadro", False))
ENABLE_V375_RECORTE_CUADRO: bool = bool(_t.get("enable_v375_recorte_cuadro", False))
ENABLE_V750_RECORTE_CUADRO: bool = bool(_t.get("enable_v750_recorte_cuadro", False))
ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA: bool = bool(_t.get("enable_modis_sin_corte_media_escena", False))
ENABLE_MODIS_FONDO_NULO_POR_VECINAS: bool = bool(_t.get("enable_modis_fondo_nulo_por_vecinas", False))

# --- Sensor activation ---
_s = _cfg["sensors"]
SENSOR_MODIS: bool = bool(_s.get("modis", True))
SENSOR_VIIRS_375: bool = bool(_s.get("viirs_375", True))
SENSOR_VIIRS_750: bool = bool(_s.get("viirs_750", True))

# --- Data output subdirectory under data/ ---
DATA_SUBDIR: str = str(_cfg["output"]["data_subdir"])

# --- S124: overrides de configuración de volcán POR PERFIL ---
# La geometría de cada volcán (vent_lat/lon, inner_radius_km, radius_km) vive en
# volcanoes.yaml, que es ÚNICO y compartido por todos los perfiles. Sin esto, un
# experimento que quiera mirar solo 1 km alrededor de un cráter tendría que
# editar el archivo compartido y arrastrar al producto operacional (A45).
#
# Para qué sirve: acotar el radio de detección a un foco conocido permite BAJAR
# umbrales sin inundarse de ruido, porque el área de búsqueda cae con el
# cuadrado del radio (25 km → 1 km es 625× menos superficie donde puede
# aparecer un falso positivo). Es lo que MIROVA no puede hacer —corre el mismo
# algoritmo ciego en todo el planeta— y nosotros sí, porque conocemos el volcán.
#
# Forma: {NombreVolcan: {clave: valor, ...}}. Pisa SOLO las claves nombradas.
# NO tocar `radius_km` a la ligera: define también la escena de la que sale el
# anillo de fondo [inner_km, outer_km]; achicarlo deja el fondo sin píxeles.
# Lo que acota la DETECCIÓN es `inner_radius_km` (+ el ancla vent_lat/lon).
VOLCANO_OVERRIDES: dict = dict(_cfg.get("volcano_overrides") or {})


# --- S193: zona A del perfil `laboratorio` (extensión MEJ-5, plan docs/PLAN_EXPERIMENTAL_S190.md §6) ---
# POR QUÉ existe: un foco chico en el cráter (lago de lava, campo fumarólico) queda al borde del umbral de MIROVA y la
# réplica lo copia a propósito. El laboratorio bajaría el umbral sólo dentro de inner_radius_km del cráter, donde el
# prior volcánico es alto, y mediría lo que aparece contra NHI y persistencia (nunca contra MIROVA, A115).
# S195 (paso 3, A45 de Nicolás del 2026-11-22): la vía ya le da efecto (pipeline/mirova_v750_codigo.py, s_zona_a y
# mascara_zona_a: el círculo de inner_radius_km cortado por la región sensible, decisión (a) del mismo día). Encenderla
# ya no es error; encenderla SIN valor sí, porque el laboratorio correría idéntico a producción creyendo medir la
# extensión: un nulo silencioso (A87). Que el valor no pase del s2 nocturno lo exige la vía (_pasada_contextual), que es
# donde vive s2. Los perfiles que no la declaran resuelven (False, {}), así que producción no cambia.
# ⚠️ S195 (A113): texto anterior, del paso 1: «POR QUÉ apagada y con error al encenderla: el umbral de la zona lo elige
# el paso 3 del plan (barrido sobre negativos limpios) y ningún procesador la lee todavía (tests/test_laboratorio_paso1_s193.py,
# G4). [...] Por eso encenderla es un error al cargar el perfil hasta que la vía la implemente.»
_ZONA_A_RADIOS = ("inner_radius_km",)
_ZONA_A_PARAMETROS = ("sigma_contextual_nocturno",)


def _zona_a_de(t: dict, cfg: dict) -> tuple:
    """(ENABLE_LAB_ZONA_A, LAB_ZONA_A) validados desde la sección thresholds (t) y el perfil resuelto (cfg)."""
    encendida = bool(t.get("enable_lab_zona_a", False))
    zona = dict(cfg.get("laboratorio_zona_a") or {})
    if zona:
        if zona.get("radio") not in _ZONA_A_RADIOS:
            raise ValueError(f"laboratorio_zona_a.radio={zona.get('radio')!r}; válidos {_ZONA_A_RADIOS}")
        if zona.get("parametro") not in _ZONA_A_PARAMETROS:
            raise ValueError(f"laboratorio_zona_a.parametro={zona.get('parametro')!r}; válidos {_ZONA_A_PARAMETROS}")
        v = zona.get("valor")
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not v > 0):
            raise ValueError(f"laboratorio_zona_a.valor={v!r}: null o un número positivo")
        # S196 (palanca del piso, experiments/_s196_lab_piso/PREREGISTRO.md): piso opcional de NTI y ETI en la zona A;
        # null o ausente = el de producción. Que no pase del piso de producción lo exige la vía, que es donde vive n2.
        p = zona.get("piso")
        if p is not None and (isinstance(p, bool) or not isinstance(p, (int, float)) or not p > 0):
            raise ValueError(f"laboratorio_zona_a.piso={p!r}: null o un número positivo")
        fuera = zona.get("volcanes_fuera", [])
        if not isinstance(fuera, list) or not all(isinstance(x, str) for x in fuera):
            raise ValueError(f"laboratorio_zona_a.volcanes_fuera={fuera!r}: una lista de nombres de volcanes.yaml")
    if encendida and zona.get("valor") is None:
        raise ValueError("enable_lab_zona_a: true sin laboratorio_zona_a.valor: la zona A encendida sin multiplicador "
                         "correría idéntica a producción (A87); declarar el valor o apagarla")
    return encendida, zona


ENABLE_LAB_ZONA_A, LAB_ZONA_A = _zona_a_de(_t, _cfg)


def describe() -> str:
    return (
        f"[VRP profile={PROFILE_NAME}] "
        f"anomaly_K={ANOMALY_THRESHOLD_K} "
        f"nsigma_mir={N_SIGMA_MIR} "
        f"vent_K={VENT_THRESHOLD_K} "
        f"nti_k1={NTI_K1_NIGHT} "
        f"nti_rel={'on' if ENABLE_NTI_RELATIVE_PATH else 'off'} "
        f"vent_path={'on' if ENABLE_VENT_PATH else 'off'} "
        f"sensors=MODIS:{SENSOR_MODIS} V375:{SENSOR_VIIRS_375} V750:{SENSOR_VIIRS_750} "
        f"data_subdir={DATA_SUBDIR}"
    )


# Print the active profile once at import time so every run_pipeline.py run
# has an unambiguous header in its stdout log.
print(describe(), file=sys.stderr)
