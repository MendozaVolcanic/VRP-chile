# ════════════════════════════════════════════════════════════════════
# FICHA SDA · detector_piso_b.py · SDA: VRP Chile, capa SWIR, piso B (EXPERIMENTAL, no es MIROVA) · ID: VRP-CL
# Objetivo      : Medir, en una escena diurna Sentinel-2 MSI o Landsat 8/9 OLI/TIRS recortada sobre un volcán, la
#                 radiancia térmica que sale de los píxeles calientes en SWIR1, SWIR2 y (sólo Landsat) TIR, con el
#                 método de VOLCANOMS (Layana et al. 2020) aplicado sin persona. Es valor agregado experimental al
#                 lado de la réplica de MIROVA: NO es lo que MIROVA publica y no entra a ninguna alerta.
# Lógica        : Parte de los píxeles que ya marcó el piso A (Massimetti 2020) como candidatos, sin los que están
#                 bajo nube; usa la banda NIR, que casi no ve calor, para predecir cuánto del SWIR es reflejo del sol
#                 (método píxel a píxel, Ec. 8 y 9); lo que sobra es calor si supera la media más 3 desvíos del
#                 fondo no térmico (Ec. 10). Una regla automática propia (no es lo que hacía la autora a mano) MARCA
#                 como dudoso el píxel que sobra más a 1,6 um que a 2,2 um, al revés de lo que emite todo cuerpo bajo
#                 unos 1550 K (ley de Planck). En el TIR, radiancia corregida por atmósfera y emisividad (Ec. 32),
#                 umbral media más 2 desvíos (Ec. 33), temperatura de brillo (Ec. 35) y flujo (Ec. 36 con T^4).
# Modelo/método : Reglas físicas y estadísticas determinísticas, sin ML (punto 5.5 Res. 372).
# Datos entrada : Radiancia espectral TOA de NIR, SWIR1, SWIR2 y TIR (B10) de la escena recortada, máscaras de
#                 saturación, nube y dato válido, y la máscara de candidatos del piso A. Satelital, SIN datos
#                 personales.
# Variables     : K_SWIR = 3 y K_TIR = 2 (Ec. 10 y 33); cociente SWIR/NIR de fondo por mediana (decisión propia);
#                 emisividad 0,82, transmisividad 0,97 y radiancia atmosférica ascendente 0,19 (valores por defecto
#                 de VIPS, suplementario S1 de Layana 2020). El 0,29 W m-2 sr-1 um-1 que Layana 2020 §2.5 resta a la
#                 banda 10 de Landsat 8 NO se resta: en Colección 2 ya viene corregido (doble corrección; S221).
# Limitaciones  : (1) Sin persona: la selección es la máscara del piso A y nadie desmarca; la marca de Planck es un
#                 sustituto propio, no equivalente, sin validar con escenas reales. (2) Sobre roca con fondo nevado
#                 (volcanes nevados) la marca no separa calor de reflejo: en lo sintético marca el 100 % de los dos;
#                 por eso marca y no descarta (descartando se perdía todo foco débil sobre nieve). (3) Ladera muy
#                 iluminada: algunos píxeles pasan sin marca (sintético, 0,8 a 3,9 de 100). (4) La suma de radiancias
#                 depende del tamaño de píxel: 20 m (S2) y 30 m (Landsat) no se comparan directo. (5) El TIR se
#                 evalúa sólo en los candidatos SWIR: subestima el área tibia. (6) Píxel saturado: cota inferior;
#                 el centro de lava saturado y reseteado (SWIR2 casi cero) no lo marca el piso A ni se mide (S221).
# Refs/datos    : Layana S. et al. 2020, Remote Sensing 12:1589, DOI 10.3390/rs12101589 (Ec. 7 a 10, 31 a 33, 35,
#                 36) y su suplementario S1 (informe VIPS, Láscar 1989). Validación S221 contra lo publicado
#                 (Láscar 2013 a 2016, Villarrica 2016; 11 escenas OLI): experiments/_s221_piso_b/INFORME.md.
#                 Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""Piso B de la capa SWIR: radiancia térmica SWIR y TIR con el método de Layana et al. 2020, adaptado.

EXPERIMENTAL. «No es MIROVA». El código del grupo de VOLCANOMS (repo godiecl/varis) no tiene licencia y no se
miró: todo sale de las ecuaciones del paper (DOI 10.3390/rs12101589) y del informe de ejemplo del suplementario S1.
Las cifras citadas abajo salen de scripts en D:/vrp-trabajo/temporales/s216-swir/pisob/ (salidas `*_salida.txt`).

Adaptaciones declaradas (divergencias propias respecto del paper):

1. Magnitud. El paper escribe las Ec. 8 a 10 en DN de Landsat, pero su salida es radiancia (W m-2 sr-1 um-1) y la
   Ec. 7 está en radiancia. Aquí todo se aplica sobre la radiancia espectral TOA del lector. Por qué: (a) el
   cociente SWIR/NIR de la Ec. 8 no es invariante al offset de calibración (en OLI, RADIANCE_ADD de la banda 6 vale
   unos -7,5 W m-2 sr-1 um-1, MTL LC08_L1GT_119158_20260909_20260915_02_T2), así que en DN y en radiancia no da lo
   mismo, y la radiancia es la magnitud física que el paper reporta; (b) Sentinel-2 L1C no trae DN calibrados a
   radiancia como Landsat: el lector entrega radiancia derivada de la reflectancia TOA. En el TIR la elección no
   mueve la detección: la Ec. 32 es afín en la radiancia y la radiancia es afín en el DN, y el umbral media + k
   desvíos es invariante ante transformaciones afines crecientes.
2. Candidatos. El paper los elige una persona; aquí son la máscara del piso A (Massimetti 2020), menos los que caen
   fuera del dato válido o tienen alguna banda no finita (aviso «candidatos_sin_dato») y los que están bajo nube
   (aviso «candidatos_bajo_nube»: bajo la nube el sensor ve el techo de la nube y no el suelo; VIPS deja reportar
   «excessive clouds over the anomaly», p. 13). En el TIR, además, los candidatos sin TIR finito. Sin candidatos en
   la máscara, 0 píxeles: el piso B nunca corre libre sobre la caja, porque nieve, nube, salar y laderas al sol
   tienen SWIR alto sin calor.
3. Conjunto no térmico (de donde salen el cociente de la Ec. 8 y la media y el desvío de las Ec. 10 y 33): la
   caja recortada menos los candidatos, menos los píxeles inválidos o no finitos, menos los saturados en NIR, SWIR1
   o SWIR2, menos los marcados como nube. En el TIR: inválidos, no finitos, candidatos y nube.
4. Desvío poblacional (ddof = 0): el paper no dice cuál; con miles de píxeles de fondo la diferencia es nula.
5. Además de pasar el umbral, el exceso tiene que ser positivo (R_térmica > 0): un píxel sin exceso sobre el reflejo
   predicho no es térmico aunque el fondo tenga desvío cero.
6. Ec. 36 está impresa como Q = sigma eps T^2 A: es una errata. Stefan-Boltzmann es T^4, y el informe del
   suplementario S1 (19 píxeles térmicos en su mapa, 12 MW con Tb de 334 a 357 K) sólo cuadra con T^4 y píxel de
   30 m (9,9 a 12,9 MW; con T^2, 95 W). Chequeo: chequeo_ec36.py y el informe del verificador del PR.
7. Emisividad, transmisividad y radiancia ascendente: valores por defecto de VIPS (suplementario S1, Láscar TM 1989,
   columna «Default»), iguales para todos los volcanes y escenas. El paper recomienda ASTER GED y la calculadora de
   corrección atmosférica de NASA por volcán y fecha: no se hace (sin persona). S1 da la radiancia ascendente con
   unidad «-»; aquí se usa como W m-2 sr-1 um-1, porque la Ec. 32 la resta de una radiancia.
8. El 0,29 W m-2 sr-1 um-1 de la banda 10 (Layana §2.5, p. 8, citando a Blackett 2014) NO se resta (S221). Es el
   offset medio de luz parásita que USGS empezó a quitar en el procesamiento desde el 3 de febrero de 2014 (Gerace y
   Montanaro 2017, RSE 191:246, p. 247; Barsi et al. 2017, DOI 10.1117/12.2276045); Blackett 2014 (p. 7, Ec. 3) lo
   restaba porque sus productos eran anteriores. En la Colección 1 USGS lo reemplazó por la corrección completa de
   luz parásita (aviso de calibración de Landsat 8 del 2019-12-15) y la Colección 2 la trae (DFCB LSDS-1822 v7.0,
   p. 34 del PDF, campo DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION). El lector sólo lee Colección 2 nivel 1, así que
   restarlo quitaría dos veces el mismo sesgo (0,29 / 0,7954 = 0,36 W m-2 sr-1 um-1 por píxel en la radiancia
   corregida). Hasta S220 se restaba en Landsat 8. Prueba: tests/test_swir_piso_b_banda10_c2_s221.py.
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
   3 desvíos del NIR de fondo, la misma regla de la Ec. 10; puede ser reflejo especular o un foco muy caliente).
13. Cociente de fondo por MEDIANA de los cocientes píxel a píxel. El subíndice «average nonanomalous» de las Ec. 8 y
   9 admite media de cocientes o cociente de medias; el paper no lo precisa y lo resolvía la persona eligiendo el
   fondo. Con la media, un solo píxel de sombra con NIR casi nulo domina (el verificador midió -20 % en la radiancia
   de un foco); la mediana es robusta a esos píxeles y a manchones chicos de otro material. Divergencia propia: el
   paper dice «average».
14. Marca de Planck: regla automática PROPIA, no equivalente al desmarcado de «VERIFY ANOMALY» (p. 12), donde la
   autora mira cada banda y su matriz y quita a mano píxeles de «high reflectivity», azufre o roca alterada; el
   paper no describe ninguna regla espectral. Física: un cuerpo bajo unos 1550 K emite más radiancia por micrón a
   2,19 um que a 1,61 um (cruce_planck.py: 1550 K; a 800 K la razón es 4,1; con transmisión atmosférica menor a
   2,2 um el cruce baja, sin comprobar), y el reflejo mal predicho por el fondo es mayor a 1,6 um, donde el sol
   ilumina más. Un píxel térmico (en cualquiera de las dos bandas) cuyo exceso sobre la media del fondo en SWIR1
   supera al de SWIR2, sin saturación en ninguna, queda MARCADO: se mide igual, se cuenta en
   `n_pix_dudosos_planck` y la escena lleva «reflejo_posible_planck». Por qué marcar y no descartar: descartando, se
   perdía calor real (re-verificación del PR; medir_fp_v3.py): todo foco débil (3 y 10 W en SWIR2, 700 a 1500 K)
   sobre roca con fondo nevado, y sobre fondo de roca, por ruido, hasta 22 de 50 focos de 3 W y hasta 20
   de 50 de 10 W (los peores casos, a 1500 K).
   Un falso negativo pesa más que un falso positivo marcado. El descarte queda como parámetro apagado
   (`descartar_planck`, aviso «descartado_planck»). Lo que marca (sintético, manchón de 100 píxeles marcado entero
   por el piso A, sin calor): roca alterada, roca desnuda sobre nieve y nube sin máscara sobre nieve, todos sus
   térmicos marcados; ladera muy iluminada (1,5 y 2 veces), 0,8 a 3,9 de 100 sin marca. Lo que NO separa: sobre nieve marca también
   el 100 % de los focos reales. Variante medida y NO encendida: marcar sólo si la diferencia supera 3 desvíos
   combinados del fondo; quita la marca a los focos reales sobre roca y conserva la de la roca sobre nieve.
15. Temperatura de brillo y flujo radiativo se calculan con la radiancia corregida por la Ec. 32 (dividida por
   emisividad y transmisividad), no con la del sensor: el paper (p. 9) no dice cuál. Con la corregida, la suma de
   300 W m-2 sr-1 um-1 de S1 en 19 píxeles (15,8 por píxel) da 343 K con los K de TM, dentro de los 334 a 357 K
   que reporta S1.
16. «No se pudo medir» es null, no cero (A7): sin fondo (menos de 2 píxeles, aviso «sin_fondo») o cuando el piso A
   marcó pero ningún candidato quedó medible (avisos «candidatos_sin_dato» o «candidatos_bajo_nube»), `n_pix`,
   `radiancia`, `mu`, `sigma`, `n_pix_dudosos_planck` y, en el TIR, `tb_max_k` y `flujo_radiativo_mw` salen None.
   Sin candidatos en la máscara sí es cero: se midió y no había nada que medir. Si sólo se pierde una parte de los
   candidatos, se mide el resto y se avisa.

Lo que NO se implementa: el TBTCM (§2.3 y 2.4; pide flujo de gas, temperatura del magma y otros parámetros que no
existen por escena) ni la integración de la Ec. 22 (sólo sirve al TBTCM).

Avisos posibles (`advertencias`): sin_candidatos_piso_a, candidatos_sin_dato, candidatos_bajo_nube, sin_fondo,
sin_mascara_nube, nube, saturado, reflejo_posible, reflejo_posible_planck, descartado_planck (sólo con el descarte
encendido), sin_radiancia, tir_sin_k1_k2. Campo extra del bloque: `n_pix_dudosos_planck`.
"""

from __future__ import annotations

import numpy as np

METODO = "layana2020_adaptado"
VERSION = 2  # 2 desde S221: la banda 10 de Landsat 8 ya no se corrige con -0,29 (punto 8); 1 hasta S220
ROTULO = "No es MIROVA"

# Ec. 10 (SWIR, Wooster y Rothery, citado por Layana 2020 p. 5) y Ec. 33 (sólo TIR, Blackett, Layana 2020 p. 9).
K_SWIR = 3
K_TIR = 2

# Valores por defecto de VIPS (suplementario S1 de Layana 2020, p. 1, tabla «Parameters», columna «Default»).
EMISIVIDAD_DEF = 0.82
TRANSMISIVIDAD_DEF = 0.97
UPWELLING_DEF = 0.19

# Constante de Stefan-Boltzmann (CODATA 2018), W m-2 K-4.
SIGMA_SB = 5.670374419e-8


# ---------------------------------------------------------------------------------------------------------------
# Ecuaciones
# ---------------------------------------------------------------------------------------------------------------

def cociente_fondo(swir: np.ndarray, nir: np.ndarray, no_termico: np.ndarray) -> float:
    """(SWIR/NIR) del fondo no anómalo, el factor de las Ec. 8 y 9 (Layana 2020 p. 5), por mediana (punto 13).

    POR QUÉ: la mediana de los cocientes píxel a píxel no se deja arrastrar por un píxel de sombra con NIR casi nulo
    ni por un manchón chico de otro material. Los píxeles con NIR no positivo no entran (cociente indefinido). Si no
    queda ninguno, NaN.
    """
    swir = np.asarray(swir, dtype=np.float64)
    nir = np.asarray(nir, dtype=np.float64)
    sel = np.asarray(no_termico, dtype=bool) & (nir > 0) & np.isfinite(swir) & np.isfinite(nir)
    if not sel.any():
        return float("nan")
    return float(np.median(swir[sel] / nir[sel]))


def pixel_a_pixel(swir: np.ndarray, nir: np.ndarray, cociente: float) -> np.ndarray:
    """Ec. 8 y 9 (Oppenheimer, en Layana 2020 p. 5): SWIR_térmica = SWIR - NIR x cociente de fondo.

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


def nir_sobre_fondo(nir: np.ndarray, termico: np.ndarray, no_termico: np.ndarray) -> bool:
    """¿Algún píxel térmico tiene el NIR sobre la media más 3 desvíos del NIR de fondo (regla de la Ec. 10)?

    POR QUÉ (punto 12): si el NIR del píxel también sale del fondo, el reflejo que predice la Ec. 8 deja de ser
    confiable; el paper pide entonces la banda roja, que la escena no trae. Sólo se avisa.
    """
    umbral, _, _ = umbral_wooster_rothery(nir, no_termico, K_SWIR)
    t = np.asarray(termico, dtype=bool)
    return bool(np.isfinite(umbral) and (np.asarray(nir, dtype=np.float64)[t] > umbral).any())


def marca_planck(e1, e2, mu1, mu2, t1, t2, sat1, sat2) -> np.ndarray:
    """Píxeles térmicos (en SWIR1 o SWIR2) cuyo exceso sobre el fondo en SWIR1 supera al de SWIR2, sin saturación.

    POR QUÉ (punto 14): bajo unos 1550 K todo cuerpo emite más radiancia por micrón a 2,19 um que a 1,61 um, y el
    reflejo del sol mal predicho por el fondo es mayor a 1,6 um. Un exceso mayor en SWIR1 es sospechoso de reflejo.
    El exceso se mide sobre la media del fondo (e - mu) para no arrastrar el sesgo de la mediana del cociente. Con una
    banda saturada su radiancia es cota inferior y la comparación no vale. Es una regla propia, sin tolerancia: con
    calor real de más de unos 1000 K y ruido también puede marcar (ver punto 14).
    """
    e1 = np.asarray(e1, dtype=np.float64)
    e2 = np.asarray(e2, dtype=np.float64)
    t = np.asarray(t1, dtype=bool) | np.asarray(t2, dtype=bool)
    return t & ((e1 - mu1) > (e2 - mu2)) & ~np.asarray(sat1, dtype=bool) & ~np.asarray(sat2, dtype=bool)


def radiancia_tir_termica(rad: np.ndarray, *, upwelling: float = UPWELLING_DEF, emisividad: float = EMISIVIDAD_DEF,
                          transmisividad: float = TRANSMISIVIDAD_DEF, offset_b10: float = 0.0) -> np.ndarray:
    """Ec. 32 (Layana 2020 p. 8): R_TIR,térmica = (R_TIR - R_TIR,U) / (eps x tau), con R_TIR ya menos offset_b10.

    `offset_b10` (0 por defecto) es el 0,29 de Layana §2.5; medir() no lo usa con Colección 2 (punto 8).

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


def _bloque_banda(termico, r_term, mu, sigma, k, medido):
    """Bloque de una banda. Si no se pudo medir (sin fondo), todo null (punto 16)."""
    if not medido:
        return {"n_pix": None, "radiancia_w_m2_sr_um": None, "mu": None, "sigma": None, "k": k}
    return {
        "n_pix": int(termico.sum()),
        "radiancia_w_m2_sr_um": _sig6(float(r_term[termico].sum())) if termico.any() else 0.0,
        "mu": _sig6(mu),
        "sigma": _sig6(sigma),
        "k": k,
    }


def _exceso_swir(rad_banda, rad_nir, cand, no_termico):
    """Ec. 8 o 9 y Ec. 10 sobre una banda SWIR. Devuelve (exceso, umbral, mu, sigma, térmico antes de Planck)."""
    cociente = cociente_fondo(rad_banda, rad_nir, no_termico)
    r_term = pixel_a_pixel(rad_banda, rad_nir, cociente)
    umbral, mu, sigma = umbral_wooster_rothery(r_term, no_termico, K_SWIR)
    if not np.isfinite(umbral):
        return r_term, umbral, mu, sigma, np.zeros(cand.shape, dtype=bool)
    # POR QUÉ: sólo dentro de los candidatos (punto 2), sobre el umbral de la Ec. 10 (≥, como el paper) y con
    # exceso positivo (punto 5).
    termico = cand & np.isfinite(r_term) & (r_term >= umbral) & (r_term > 0)
    return r_term, umbral, mu, sigma, termico


def _bloque_tir_nulo():
    return {"n_pix": None, "radiancia_w_m2_sr_um": None, "tb_max_k": None, "flujo_radiativo_mw": None, "mu": None,
            "sigma": None, "k": K_TIR}


def _medir_tir(esc, cand, hubo_candidatos, valido, nube, *, emisividad, transmisividad, upwelling, advertencias):
    tir = getattr(esc, "tir_rad", None)
    if tir is None:
        return None
    tir = np.asarray(tir, dtype=np.float64)
    if tir.shape != cand.shape:
        raise ValueError(f"tir_rad de forma {tir.shape}, se esperaba {cand.shape}")
    # POR QUÉ sin offset_b10 (punto 8): la Colección 2 ya trae la corrección de luz parásita de TIRS; el 0,29 de
    # Layana 2020 §2.5 era para productos procesados antes del 2014-02-03 y restarlo aquí sería doble corrección.
    r_term = radiancia_tir_termica(tir, upwelling=upwelling, emisividad=emisividad, transmisividad=transmisividad)
    fin = np.isfinite(r_term)
    # POR QUÉ: mismo criterio de fondo que en el SWIR (punto 3); el TIR no trae máscara de saturación en el contrato.
    no_termico = valido & fin & ~cand & ~nube
    umbral, mu, sigma = umbral_wooster_rothery(r_term, no_termico, K_TIR)
    meta = getattr(esc, "meta", None) or {}
    k1 = meta.get("K1", meta.get("K1_CONSTANT_BAND_10"))
    k2 = meta.get("K2", meta.get("K2_CONSTANT_BAND_10"))
    if k1 is None or k2 is None:
        # POR QUÉ: los K1 y K2 impresos en el paper son de TM; sin los del MTL no se inventa una temperatura.
        advertencias.add("tir_sin_k1_k2")

    cand_tir = cand & fin
    if (cand & ~fin).any():
        advertencias.add("candidatos_sin_dato")
    if hubo_candidatos and not cand_tir.any():
        # POR QUÉ (punto 16): el piso A marcó, pero ningún candidato tiene TIR medible: sin dato, no cero.
        return _bloque_tir_nulo()
    if not np.isfinite(umbral):
        if cand_tir.any():
            # POR QUÉ (punto 16): había qué medir y no hubo fondo con qué compararlo: sin dato, no cero.
            advertencias.add("sin_fondo")
            return _bloque_tir_nulo()
        termico = np.zeros(cand.shape, dtype=bool)
    else:
        termico = cand & fin & (r_term >= umbral) & (r_term > 0)

    bloque = _bloque_banda(termico, r_term, mu, sigma, K_TIR, medido=True)
    tb_max = None
    flujo_mw = 0.0
    if termico.any():
        if k1 is None or k2 is None:
            flujo_mw = None
        else:
            # POR QUÉ (punto 15): Tb y flujo de la radiancia corregida por la Ec. 32, no de la del sensor.
            tb = temperatura_brillo(r_term[termico], float(k1), float(k2))
            tb_max = _sig6(np.nanmax(tb))
            area = float(esc.pixel_m) ** 2
            flujo_mw = _sig6(np.nansum(flujo_radiativo_w(tb, emisividad=emisividad, area_m2=area)) / 1e6)
    bloque.update({"tb_max_k": tb_max, "flujo_radiativo_mw": flujo_mw})
    # Orden de claves del contrato §4.
    return {c: bloque[c] for c in ("n_pix", "radiancia_w_m2_sr_um", "tb_max_k", "flujo_radiativo_mw", "mu", "sigma",
                                   "k")}


def medir(esc, mascara_partida, *, origen_mascara: str = "piso_a", emisividad: float = EMISIVIDAD_DEF,
          transmisividad: float = TRANSMISIVIDAD_DEF, upwelling: float = UPWELLING_DEF,
          descartar_planck: bool = False) -> dict:
    """Arma el bloque `piso_b` del esquema swir-escenas-v1 para una escena recortada.

    `esc` es una EscenaRecortada (swir/escena.py; aquí sólo se leen sus atributos, sin importar el lector) y
    `mascara_partida` la máscara booleana de candidatos del piso A, en la misma grilla que la escena.
    `descartar_planck` (apagado por defecto, punto 14): si se enciende, los píxeles que marca la prueba de Planck se
    quitan de las dos bandas en vez de sólo marcarse.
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

    hubo_candidatos = bool(cand.any())
    if not hubo_candidatos:
        # POR QUÉ (punto 2): sin candidatos del piso A el piso B no busca calor por su cuenta en la caja.
        advertencias.add("sin_candidatos_piso_a")
    # POR QUÉ (punto 2): un candidato fuera del dato válido no se puede medir, y bajo la nube el sensor ve el techo
    # de la nube, no el suelo. Los que se pierden se avisan; si se pierden todos, el resultado es null (punto 16).
    if (cand & ~valido).any():
        advertencias.add("candidatos_sin_dato")
    cand = cand & valido
    if (cand & nube).any():
        advertencias.add("candidatos_bajo_nube")
    cand = cand & ~nube
    if nube_m is None:
        advertencias.add("sin_mascara_nube")
    elif (nube & valido).any():
        advertencias.add("nube")

    rad = {b: getattr(esc, f"rad_{b}", None) for b in ("nir", "swir1", "swir2")}
    bloque = {
        "metodo": METODO, "version": VERSION, "experimental": True, "rotulo": ROTULO,
        "mascara_partida": origen_mascara,
        "swir1": None, "swir2": None, "tir": None,
        "n_pix_dudosos_planck": None,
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
        cand_swir = cand & finitos
        if (cand & ~finitos).any():
            advertencias.add("candidatos_sin_dato")
        # POR QUÉ (punto 3): el fondo es lo que seguro no es calor ni dato dudoso: fuera de los candidatos, válido,
        # finito, sin saturación en ninguna de las tres bandas y sin nube.
        no_termico = valido & finitos & ~cand & ~sat_nir & ~sat_s1 & ~sat_s2 & ~nube
        e1, u1, mu1, sg1, t1 = _exceso_swir(r["swir1"], r["nir"], cand_swir, no_termico)
        e2, u2, mu2, sg2, t2 = _exceso_swir(r["swir2"], r["nir"], cand_swir, no_termico)

        # POR QUÉ (punto 14): un exceso mayor en SWIR1 que en SWIR2 es sospechoso de reflejo. Por defecto se MARCA
        # y el píxel se mide igual: descartarlo perdía calor real débil y focos sobre roca con fondo nevado
        # (re-verificación del PR), y un falso negativo pesa más que un falso positivo marcado.
        dudoso = marca_planck(e1, e2, mu1, mu2, t1, t2, sat_s1, sat_s2)
        if dudoso.any():
            advertencias.add("descartado_planck" if descartar_planck else "reflejo_posible_planck")
        if descartar_planck:
            t1 = t1 & ~dudoso
            t2 = t2 & ~dudoso

        medido = np.isfinite(u1) and np.isfinite(u2)
        if not medido and cand_swir.any():
            advertencias.add("sin_fondo")
        if not hubo_candidatos:
            # Sin candidatos no hacía falta fondo: se midió y es cero.
            medido = True
        elif not cand_swir.any():
            # POR QUÉ (punto 16): el piso A marcó, pero ningún candidato se pudo medir: sin dato, no cero.
            medido = False
        bloque["n_pix_dudosos_planck"] = int(dudoso.sum()) if medido else None
        bloque["swir1"] = _bloque_banda(t1, e1, mu1, sg1, K_SWIR, medido)
        bloque["swir2"] = _bloque_banda(t2, e2, mu2, sg2, K_SWIR, medido)

        termico_total = t1 | t2
        if (t1 & sat_s1).any() or (t2 & sat_s2).any() or (termico_total & sat_nir).any():
            # POR QUÉ: un píxel saturado da una radiancia que es sólo cota inferior (Layana 2020 §2.6).
            advertencias.add("saturado")
        if termico_total.any() and nir_sobre_fondo(r["nir"], termico_total, no_termico):
            advertencias.add("reflejo_posible")

    bloque["tir"] = _medir_tir(esc, cand, hubo_candidatos, valido, nube, emisividad=emisividad, transmisividad=transmisividad,
                               upwelling=upwelling, advertencias=advertencias)
    bloque["advertencias"] = sorted(advertencias)
    return bloque
