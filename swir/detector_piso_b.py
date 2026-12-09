# ════════════════════════════════════════════════════════════════════
# FICHA SDA · detector_piso_b.py · SDA: VRP Chile, capa SWIR, piso B (EXPERIMENTAL, no es MIROVA) · ID: VRP-CL
# Objetivo      : Medir, en una escena diurna Sentinel-2 MSI o Landsat 8/9 OLI/TIRS recortada sobre un volcán, la
#                 radiancia térmica que sale de los píxeles calientes en SWIR1, SWIR2 y (sólo Landsat) TIR, con el
#                 método de VOLCANOMS (Layana et al. 2020) aplicado sin persona. Es valor agregado experimental al
#                 lado de la réplica de MIROVA: NO es lo que MIROVA publica y no entra a ninguna alerta.
# Lógica        : Parte de los píxeles que ya marcó el piso A (Massimetti 2020) como candidatos; usa la banda NIR,
#                 que casi no ve calor, para predecir cuánto del SWIR es reflejo del sol (método píxel a píxel,
#                 Ec. 8 y 9); lo que sobra es calor si supera la media más 3 desvíos del fondo no térmico (Ec. 10).
#                 En el TIR, radiancia corregida por atmósfera y emisividad (Ec. 32), umbral media más 2 desvíos
#                 (Ec. 33), temperatura de brillo (Ec. 35) y flujo radiativo (Ec. 36 con T^4).
# Modelo/método : Reglas físicas y estadísticas determinísticas, sin ML (punto 5.5 Res. 372).
# Datos entrada : Radiancia espectral TOA de NIR, SWIR1, SWIR2 y TIR (B10) de la escena recortada, máscaras de
#                 saturación, nube y dato válido, y la máscara de candidatos del piso A. Satelital, SIN datos
#                 personales.
# Variables     : K_SWIR = 3 y K_TIR = 2 (Ec. 10 y 33); emisividad 0,82, transmisividad 0,97 y radiancia
#                 atmosférica ascendente 0,19 (valores por defecto de VIPS, suplementario S1 de Layana 2020);
#                 0,29 W m-2 sr-1 um-1 restado a la banda 10 de Landsat 8 (Layana 2020 §2.5, citando a Blackett).
# Limitaciones  : (1) Reemplaza el ojo humano de VOLCANOMS (selección y «VERIFY ANOMALY») por la máscara del piso A:
#                 divergencia propia, sin validar. (2) Roca alterada o azufre con cociente SWIR/NIR mayor que el del
#                 fondo pasa el umbral (sintético: la mitad de los píxeles marcados); sólo se avisa («solo_swir1»,
#                 «reflejo_posible»), no se descarta: el filtro real es que el piso A no los marque.
#                 (3) La suma de radiancias depende del tamaño de píxel: 20 m (S2) y 30 m (Landsat) no se comparan
#                 directo. (4) El TIR se evalúa sólo en los candidatos SWIR: subestima el área tibia. (5) Píxel
#                 saturado: radiancia como cota inferior. (6) Sin persona no hay desmarcado de falsos positivos.
# Refs/datos    : Layana S. et al. 2020, Remote Sensing 12:1589, DOI 10.3390/rs12101589 (Ec. 7 a 10, 31 a 33, 35,
#                 36) y su suplementario S1 (informe VIPS, Láscar 1989). Validación pendiente: Láscar
#                 2013-04-28 (sensor sin verificar) (SWIR1 372 W m-2 sr-1 um-1, p. 24 del paper). Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""Piso B de la capa SWIR: radiancia térmica SWIR y TIR con el método de Layana et al. 2020, adaptado.

EXPERIMENTAL. «No es MIROVA». El código del grupo de VOLCANOMS (repo godiecl/varis) no tiene licencia y no se
miró: todo sale de las ecuaciones del paper (DOI 10.3390/rs12101589) y del informe de ejemplo del suplementario S1.

Adaptaciones declaradas (divergencias propias respecto del paper):

1. Magnitud. El paper escribe las Ec. 8 a 10 en DN de Landsat, pero su salida es radiancia (W m-2 sr-1 um-1) y la
   Ec. 7 está en radiancia. Aquí todo se aplica sobre la radiancia espectral TOA del lector. Por qué: (a) el
   cociente SWIR/NIR de la Ec. 8 no es invariante al offset de calibración (en OLI, RADIANCE_ADD de la banda 6 vale
   unos -7,5 W m-2 sr-1 um-1, MTL LC08_L1GT_119158_20260909_20260915_02_T2), así que en DN y en radiancia no da lo
   mismo, y la radiancia es la magnitud física que el paper reporta; (b) Sentinel-2 L1C no trae DN calibrados a
   radiancia como Landsat: el lector entrega radiancia derivada de la reflectancia TOA. En el TIR la elección no
   mueve la detección: la Ec. 32 es afín en la radiancia y la radiancia es afín en el DN, y el umbral media + k
   desvíos es invariante ante transformaciones afines crecientes.
2. Candidatos. El paper los elige una persona; aquí son la máscara del piso A (Massimetti 2020). Sin candidatos,
   0 píxeles: el piso B nunca corre libre sobre la caja, porque nieve, nube, salar y laderas al sol tienen SWIR alto
   sin calor.
3. Conjunto no térmico (de donde salen el cociente medio de la Ec. 8 y la media y el desvío de las Ec. 10 y 33): la
   caja recortada menos los candidatos, menos los píxeles inválidos o no finitos, menos los saturados en NIR, SWIR1
   o SWIR2, menos los marcados como nube. En el TIR: inválidos, no finitos, candidatos y nube.
4. Desvío poblacional (ddof = 0): el paper no dice cuál; con miles de píxeles de fondo la diferencia es nula.
5. Además de pasar el umbral, el exceso tiene que ser positivo (R_térmica > 0): un píxel sin exceso sobre el reflejo
   predicho no es térmico aunque el fondo tenga desvío cero.
6. Ec. 36 está impresa como Q = sigma eps T^2 A: es una errata. Stefan-Boltzmann es T^4, y el informe del
   suplementario S1 (12 MW con Tb de 334 a 357 K y 300 W m-2 sr-1 um-1 en el TIR) sólo cuadra con T^4 y área de
   píxel de 30 m (unos 20 píxeles; con T^2 harían falta millones). Chequeo en
   D:/vrp-trabajo/temporales/s216-swir/pisob/chequeo_ec36.py.
7. Emisividad, transmisividad y radiancia ascendente: valores por defecto de VIPS (suplementario S1, Láscar TM 1989,
   columna «Default»), iguales para todos los volcanes y escenas. El paper recomienda ASTER GED y la calculadora de
   corrección atmosférica de NASA por volcán y fecha: no se hace (sin persona).
8. El 0,29 W m-2 sr-1 um-1 de la banda 10 (Layana §2.5, Blackett) se resta sólo en Landsat 8, que es el sensor para
   el que se propuso; en Landsat 9 no hay base en el paper (es posterior) y no se resta. Puede ser una doble
   corrección en Colección 2 (que ya corrige la luz parásita de TIRS): sin verificar, pendiente de decisión.
9. La corrección de ruido de TM/ETM+ (restar 3 y 5 DN a las bandas 5 y 7, §2.2) no aplica: el paper la declara
   innecesaria en OLI, y MSI de Sentinel-2 no es TM/ETM+.
10. Sentinel-2: NIR = B8A (865 nm), SWIR1 = B11 (1610 nm), SWIR2 = B12 (2190 nm), todas nativas de 20 m, contra
   Landsat OLI B5, B6 y B7 a 30 m. Los anchos y las respuestas espectrales de MSI y OLI no son iguales (no se
   cuantifica aquí): el cociente de fondo de la Ec. 8 se calcula en cada escena, así que la diferencia entra en el
   fondo, pero las radiancias de un mismo foco no tienen por qué coincidir entre sensores. Sin TIR: `tir` es None.
11. La radiancia de cada banda que se publica es la suma de la radiancia térmica de los píxeles térmicos, como el
   «Thermal Radiance» del informe VIPS (S1) y como lo exige que Láscar llegue a 372 W m-2 sr-1 um-1 en SWIR1 con
   una banda que satura cerca de 91 (RADIANCE_MAXIMUM_BAND_6 del MTL citado arriba). Esa suma depende del tamaño
   de píxel: S2 y Landsat no se comparan directo.
12. Si el exceso también aparece en el NIR, el paper pide usar la banda roja en vez del NIR (§2.2); el contrato de
   la escena no trae la roja, así que sólo se avisa («reflejo_posible»: un píxel térmico con NIR sobre la media más
   3 desvíos del NIR de fondo; puede ser reflejo especular o un foco de más de unos 500 °C).

13. Aviso «solo_swir1»: un píxel térmico en SWIR1 que no es térmico ni está saturado en SWIR2. Por la ley de Planck
   un cuerpo por debajo de unos 1300 K (pico de Wien en 2,2 um: 2898 / 2,2) emite más a 2,2 um que a 1,6 um, así
   que un exceso sólo en SWIR1 calza mejor con un material de cociente SWIR1/NIR alto (roca alterada, azufre) que
   con calor. Es aviso, no filtro: en la medición sintética del PR, roca con +0,05 de reflectancia en SWIR1 pasó
   el umbral en la mitad de los píxeles marcados y el aviso «reflejo_posible» no la vio.

Lo que NO se implementa: el TBTCM (§2.3 y 2.4; pide flujo de gas, temperatura del magma y otros parámetros que no
existen por escena) ni la integración de la Ec. 22 (sólo sirve al TBTCM).
"""

from __future__ import annotations

import numpy as np

METODO = "layana2020_adaptado"
VERSION = 1
ROTULO = "No es MIROVA"

# Ec. 10 (SWIR, Wooster y Rothery, citado por Layana 2020 p. 5) y Ec. 33 (TIR, Blackett, Layana 2020 p. 9).
K_SWIR = 3
K_TIR = 2

# Valores por defecto de VIPS (suplementario S1 de Layana 2020, p. 1, tabla «Parameters», columna «Default»).
EMISIVIDAD_DEF = 0.82
TRANSMISIVIDAD_DEF = 0.97
UPWELLING_DEF = 0.19

# Layana 2020 §2.5 (p. 8): restar 0,29 W m-2 sr-1 um-1 a la radiancia de la banda 10 de OLI/TIRS (Blackett).
OFFSET_B10_L8 = 0.29

# Constante de Stefan-Boltzmann (CODATA 2018), W m-2 K-4.
SIGMA_SB = 5.670374419e-8


# ---------------------------------------------------------------------------------------------------------------
# Ecuaciones
# ---------------------------------------------------------------------------------------------------------------

def cociente_medio_no_anomalo(swir: np.ndarray, nir: np.ndarray, no_termico: np.ndarray) -> float:
    """(SWIR/NIR) promedio de los píxeles no anómalos, el factor de las Ec. 8 y 9 (Layana 2020 p. 5).

    POR QUÉ: el promedio es de los cocientes píxel a píxel (así se lee el subíndice «average nonanomalous»); los
    píxeles con NIR no positivo no entran porque el cociente no está definido. Si no queda ninguno, NaN.
    """
    swir = np.asarray(swir, dtype=np.float64)
    nir = np.asarray(nir, dtype=np.float64)
    sel = np.asarray(no_termico, dtype=bool) & (nir > 0) & np.isfinite(swir) & np.isfinite(nir)
    if not sel.any():
        return float("nan")
    return float(np.mean(swir[sel] / nir[sel]))


def pixel_a_pixel(swir: np.ndarray, nir: np.ndarray, cociente: float) -> np.ndarray:
    """Ec. 8 y 9 (Oppenheimer, en Layana 2020 p. 5): SWIR_térmica = SWIR - NIR x cociente_medio_no_anómalo.

    POR QUÉ: el NIR casi no recibe emisión de un foco de cientos de grados, pero sí el mismo reflejo del sol que el
    SWIR; escalado por el cociente del fondo, predice el reflejo del píxel, y lo que sobra es calor (Ec. 7).
    """
    return np.asarray(swir, dtype=np.float64) - np.asarray(nir, dtype=np.float64) * cociente


def umbral_wooster_rothery(valores: np.ndarray, no_termico: np.ndarray, k: float) -> tuple[float, float, float]:
    """Ec. 10 (k = 3, SWIR) y Ec. 33 (k = 2, TIR): umbral = mu_no_térmico + k sigma_no_térmico.

    Devuelve (umbral, mu, sigma); NaN en los tres si el fondo tiene menos de 2 píxeles.
    POR QUÉ: el umbral sale del propio fondo de la escena, no de un número fijo: se adapta a la iluminación y al
    terreno de cada caja. Desvío poblacional (ddof = 0), decisión propia.
    """
    v = np.asarray(valores, dtype=np.float64)
    sel = np.asarray(no_termico, dtype=bool) & np.isfinite(v)
    if sel.sum() < 2:
        nan = float("nan")
        return nan, nan, nan
    mu = float(np.mean(v[sel]))
    sigma = float(np.std(v[sel]))
    return mu + k * sigma, mu, sigma


def radiancia_tir_termica(rad: np.ndarray, *, upwelling: float = UPWELLING_DEF, emisividad: float = EMISIVIDAD_DEF,
                          transmisividad: float = TRANSMISIVIDAD_DEF, offset_b10: float = 0.0) -> np.ndarray:
    """Ec. 32 (Layana 2020 p. 8): R_TIR,térmica = (R_TIR - R_TIR,U) / (eps x tau), con R_TIR ya menos offset_b10.

    POR QUÉ: quita lo que la atmósfera agrega en el camino (radiancia ascendente) y deshace lo que se pierde por
    atmósfera y emisividad, para que la Ec. 35 dé una temperatura de la superficie y no del techo de la atmósfera.
    """
    r = np.asarray(rad, dtype=np.float64) - offset_b10
    return (r - upwelling) / (emisividad * transmisividad)


def temperatura_brillo(rad: np.ndarray, k1: float, k2: float) -> np.ndarray:
    """Ec. 35 (Layana 2020 p. 9): T = K2 / ln(K1 / L + 1), con K1 y K2 del MTL de la escena.

    POR QUÉ: los K1 = 607,76 y K2 = 1260,56 impresos en el paper son los de TM; para OLI/TIRS hay que usar los del
    MTL de cada escena (Landsat 8 banda 10: 774,8853 y 1321,0789). Radiancia no positiva da NaN.
    """
    l = np.asarray(rad, dtype=np.float64)
    out = np.full(l.shape, np.nan)
    pos = l > 0
    out[pos] = k2 / np.log(k1 / l[pos] + 1.0)
    return out


def flujo_radiativo_w(t_k: np.ndarray, *, emisividad: float = EMISIVIDAD_DEF, area_m2: float) -> np.ndarray:
    """Ec. 36 corregida (Layana 2020 p. 9): Q = sigma eps T^4 A, en W por píxel.

    POR QUÉ T^4: el paper imprime T^2, pero la ley de Stefan-Boltzmann es T^4 y el informe del suplementario S1 sólo
    cuadra con T^4 (ver docstring del módulo, punto 6).
    """
    t = np.asarray(t_k, dtype=np.float64)
    return SIGMA_SB * emisividad * t ** 4 * area_m2


# ---------------------------------------------------------------------------------------------------------------
# Armado del bloque
# ---------------------------------------------------------------------------------------------------------------

def _sig6(x):
    """A lo más 6 cifras significativas (regla del esquema swir-escenas-v1); None y NaN pasan a None."""
    if x is None:
        return None
    x = float(x)
    if not np.isfinite(x):
        return None
    if x == 0.0:
        return 0.0
    return float(f"{x:.6g}")


def _bool(m, forma):
    if m is None:
        return np.zeros(forma, dtype=bool)
    m = np.asarray(m, dtype=bool)
    if m.shape != forma:
        raise ValueError(f"máscara de forma {m.shape}, se esperaba {forma}")
    return m


def _medir_swir(rad_banda, rad_nir, cand, no_termico, saturado_banda):
    """Ec. 8 o 9 y Ec. 10 sobre una banda SWIR. Devuelve (bloque, máscara térmica)."""
    cociente = cociente_medio_no_anomalo(rad_banda, rad_nir, no_termico)
    r_term = pixel_a_pixel(rad_banda, rad_nir, cociente)
    umbral, mu, sigma = umbral_wooster_rothery(r_term, no_termico, K_SWIR)
    if not np.isfinite(umbral):
        termico = np.zeros(cand.shape, dtype=bool)
    else:
        # POR QUÉ: sólo dentro de los candidatos (punto 2), sobre el umbral de la Ec. 10 (≥, como el paper) y con
        # exceso positivo (punto 5).
        termico = cand & np.isfinite(r_term) & (r_term >= umbral) & (r_term > 0)
    bloque = {
        "n_pix": int(termico.sum()),
        "radiancia_w_m2_sr_um": _sig6(float(r_term[termico].sum())) if termico.any() else 0.0,
        "mu": _sig6(mu),
        "sigma": _sig6(sigma),
        "k": K_SWIR,
    }
    return bloque, termico, bool((termico & saturado_banda).any())


def _medir_tir(esc, cand, valido, nube, *, emisividad, transmisividad, upwelling, advertencias):
    tir = getattr(esc, "tir_rad", None)
    if tir is None:
        return None
    tir = np.asarray(tir, dtype=np.float64)
    if tir.shape != cand.shape:
        raise ValueError(f"tir_rad de forma {tir.shape}, se esperaba {cand.shape}")
    offset = OFFSET_B10_L8 if getattr(esc, "plataforma", "") == "Landsat-8" else 0.0
    r_term = radiancia_tir_termica(tir, upwelling=upwelling, emisividad=emisividad, transmisividad=transmisividad,
                                   offset_b10=offset)
    fin = np.isfinite(r_term)
    # POR QUÉ: mismo criterio de fondo que en el SWIR (punto 3); el TIR no trae máscara de saturación en el contrato.
    no_termico = valido & fin & ~cand & ~nube
    umbral, mu, sigma = umbral_wooster_rothery(r_term, no_termico, K_TIR)
    if not np.isfinite(umbral):
        termico = np.zeros(cand.shape, dtype=bool)
        if cand.any():
            advertencias.add("sin_fondo")
    else:
        termico = cand & valido & fin & (r_term >= umbral) & (r_term > 0)

    meta = getattr(esc, "meta", None) or {}
    k1 = meta.get("K1", meta.get("K1_CONSTANT_BAND_10"))
    k2 = meta.get("K2", meta.get("K2_CONSTANT_BAND_10"))
    tb_max = None
    flujo_mw = 0.0
    if termico.any():
        if k1 is None or k2 is None:
            # POR QUÉ: los K1 y K2 impresos en el paper son de TM; sin los del MTL no se inventa una temperatura.
            advertencias.add("tir_sin_k1_k2")
            flujo_mw = None
        else:
            tb = temperatura_brillo(r_term[termico], float(k1), float(k2))
            tb_max = _sig6(np.nanmax(tb))
            area = float(esc.pixel_m) ** 2
            flujo_mw = _sig6(np.nansum(flujo_radiativo_w(tb, emisividad=emisividad, area_m2=area)) / 1e6)
    elif k1 is None or k2 is None:
        advertencias.add("tir_sin_k1_k2")
        flujo_mw = None
    return {
        "n_pix": int(termico.sum()),
        "radiancia_w_m2_sr_um": _sig6(float(r_term[termico].sum())) if termico.any() else 0.0,
        "tb_max_k": tb_max,
        "flujo_radiativo_mw": flujo_mw,
        "mu": _sig6(mu),
        "sigma": _sig6(sigma),
        "k": K_TIR,
    }


def medir(esc, mascara_partida, *, origen_mascara: str = "piso_a", emisividad: float = EMISIVIDAD_DEF,
          transmisividad: float = TRANSMISIVIDAD_DEF, upwelling: float = UPWELLING_DEF) -> dict:
    """Arma el bloque `piso_b` del esquema swir-escenas-v1 para una escena recortada.

    `esc` es una EscenaRecortada (swir/escena.py; aquí sólo se leen sus atributos, sin importar el lector) y
    `mascara_partida` la máscara booleana de candidatos del piso A, en la misma grilla que la escena.
    """
    forma = np.asarray(esc.valido).shape
    cand = _bool(mascara_partida, forma)
    valido = _bool(esc.valido, forma)
    nube_m = getattr(esc, "nube", None)
    nube = _bool(nube_m, forma)
    sat_nir = _bool(getattr(esc, "saturado_nir", None), forma)
    sat_s1 = _bool(getattr(esc, "saturado_swir1", None), forma)
    sat_s2 = _bool(getattr(esc, "saturado_swir2", None), forma)
    advertencias: set[str] = set()

    # POR QUÉ: un candidato fuera del dato válido no se puede medir.
    cand = cand & valido
    if not cand.any():
        # POR QUÉ (punto 2): sin candidatos del piso A el piso B no busca calor por su cuenta en la caja.
        advertencias.add("sin_candidatos_piso_a")
    if nube_m is None:
        advertencias.add("sin_mascara_nube")
    elif (nube & valido).any():
        advertencias.add("nube")

    rad = {b: getattr(esc, f"rad_{b}", None) for b in ("nir", "swir1", "swir2")}
    bloque = {
        "metodo": METODO, "version": VERSION, "experimental": True, "rotulo": ROTULO,
        "mascara_partida": origen_mascara,
        "swir1": None, "swir2": None, "tir": None,
        "advertencias": [],
    }
    if any(v is None for v in rad.values()):
        advertencias.add("sin_radiancia")
    else:
        r = {b: np.asarray(v, dtype=np.float64) for b, v in rad.items()}
        for b, v in r.items():
            if v.shape != forma:
                raise ValueError(f"rad_{b} de forma {v.shape}, se esperaba {forma}")
        finitos = np.isfinite(r["nir"]) & np.isfinite(r["swir1"]) & np.isfinite(r["swir2"])
        # POR QUÉ (punto 3): el fondo es lo que seguro no es calor ni dato dudoso: fuera de los candidatos, válido,
        # finito, sin saturación en ninguna de las tres bandas y sin nube.
        no_termico = valido & finitos & ~cand & ~sat_nir & ~sat_s1 & ~sat_s2 & ~nube
        termico_total = np.zeros(forma, dtype=bool)
        termico_banda = {}
        for b, sat_b in (("swir1", sat_s1), ("swir2", sat_s2)):
            res, termico, saturado = _medir_swir(r[b], r["nir"], cand & finitos, no_termico, sat_b)
            bloque[b] = res
            termico_banda[b] = termico
            termico_total |= termico
            if saturado:
                advertencias.add("saturado")
            if cand.any() and res["mu"] is None:
                advertencias.add("sin_fondo")
        if termico_total.any():
            # POR QUÉ (punto 12): si el NIR del píxel térmico también sale del fondo, el reflejo predicho por la
            # Ec. 8 deja de ser confiable (reflejo especular, azufre, roca alterada, o un foco muy caliente).
            umbral_nir, _, _ = umbral_wooster_rothery(r["nir"], no_termico, K_SWIR)
            if np.isfinite(umbral_nir) and (r["nir"][termico_total] > umbral_nir).any():
                advertencias.add("reflejo_posible")
            if (termico_total & sat_nir).any():
                advertencias.add("saturado")
        # POR QUÉ (punto 13): por la ley de Planck, un cuerpo bajo unos 1300 K emite más a 2,2 um que a 1,6 um; un
        # exceso en SWIR1 sin exceso (ni saturación) en SWIR2 calza mejor con roca alterada o azufre que con calor.
        if (termico_banda["swir1"] & ~termico_banda["swir2"] & ~sat_s2).any():
            advertencias.add("solo_swir1")

    bloque["tir"] = _medir_tir(esc, cand, valido, nube, emisividad=emisividad, transmisividad=transmisividad,
                               upwelling=upwelling, advertencias=advertencias)
    bloque["advertencias"] = sorted(advertencias)
    return bloque
