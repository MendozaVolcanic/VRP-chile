"""Pruebas del detector piso A de la capa SWIR (S216): réplica del algoritmo de Massimetti et al. 2020.

FICHA SDA: prueba de guardia del detector `swir/detector_piso_a.py`, que decide qué píxeles de una escena
Sentinel-2 MSI u OLI de Landsat se publican como calientes en la capa SWIR (réplica de la capa OLI/MSI de
MIROVA). No corre la detección operacional; la vigila.

POR QUÉ existen: cada umbral sale del paper publicado (Remote Sensing 12:820, Ec. 1 a 7, p. 7 y 8, y la
Figura 3 de la p. 6). Si alguien cambia un umbral, el corte de 9 píxeles, la regla de las Ec. 6 y 7 o la
conectividad de los cúmulos, alguna prueba de aquí tiene que caer. Por eso hay un píxel justo sobre y otro
justo bajo cada umbral, y el borde exacto donde la aritmética de punto flotante lo permite (para que un
cambio de `>=` a `>` también se note).

Todas las matrices son sintéticas, en float64, sin red y sin rasterio (el CI sólo instala requirements.txt).
"""

import numpy as np
import pytest
from scipy.special import ndtr, ndtri

from swir import detector_piso_a as da

# Fondo: suelo oscuro en que ninguna prueba del paso 1 se cumple (rho12/rho11 = 0,5).
FONDO = (0.2, 0.2, 0.1)  # (nir = rho8a, swir1 = rho11, swir2 = rho12)
# Píxel alfa típico: rho12/rho11 = 1,5; rho12/rho8a = 3; rho12 = 0,3.
ALFA = (0.1, 0.2, 0.3)


def escena(n=15, m=15):
    nir = np.full((n, m), FONDO[0])
    sw1 = np.full((n, m), FONDO[1])
    sw2 = np.full((n, m), FONDO[2])
    return nir, sw1, sw2


def poner(bandas, fila, col, valores):
    for b, v in zip(bandas, valores):
        b[fila, col] = v


def bits_de(valores, **kw):
    """Corre el paso 1 sobre un único píxel aislado en el centro de un fondo frío y devuelve sus bits."""
    b = escena(5, 5)
    poner(b, 2, 2, valores)
    alerta, etiqueta = da.paso1(*b, **kw)
    # El fondo nunca alerta.
    assert alerta.sum() == int(alerta[2, 2])
    return bool(alerta[2, 2]), int(etiqueta[2, 2])


# ---------------------------------------------------------------- Paso 1: Ec. 1 (alfa)

@pytest.mark.parametrize("valores, esperado", [
    # rho12/rho11 >= 1,4 (borde exacto: 0,35/0,25 == 1,4 en float64)
    ((0.1, 0.25, 0.35), True),
    ((0.1, 0.25, 0.35 - 1e-4), False),
    ((0.1, 0.25, 0.35 + 1e-4), True),
    # rho12/rho8a >= 1,2 (borde exacto: 0,3/0,25 == 1,2)
    ((0.25, 0.2, 0.3), True),
    ((0.25 + 1e-4, 0.2, 0.3), False),
    ((0.25 - 1e-4, 0.2, 0.3), True),
    # rho12 >= 0,15 (borde exacto)
    ((0.1, 0.1, 0.15), True),
    ((0.1, 0.1, 0.15 - 1e-4), False),
])
def test_ec1_alfa_umbrales(valores, esperado):
    alerta, bits = bits_de(valores)
    assert alerta is esperado
    assert bool(bits & da.BIT_ALFA) is esperado
    if esperado:
        assert bits == da.BIT_ALFA  # sólo alfa: el caso aísla la Ec. 1


# ---------------------------------------------------------------- Paso 1: Ec. 2 (beta)

@pytest.mark.parametrize("valores, esperado", [
    # rho11/rho8a >= 2, rho11 >= 0,5, rho12 >= 0,5: todo en el borde exacto
    ((0.25, 0.5, 0.5), True),
    ((0.25 + 1e-4, 0.5, 0.5), False),   # razón bajo 2
    ((0.2, 0.5 - 1e-4, 0.5), False),    # rho11 bajo 0,5 (razón 2,4995 sí pasa)
    ((0.2, 0.5, 0.5 - 1e-4), False),    # rho12 bajo 0,5
    ((0.2, 0.6, 0.6), True),
])
def test_ec2_beta_umbrales(valores, esperado):
    alerta, bits = bits_de(valores)
    assert alerta is esperado
    assert bool(bits & da.BIT_BETA) is esperado
    if esperado:
        assert bits == da.BIT_BETA


# ---------------------------------------------------------------- Paso 1: Ec. 3 (S, saturación)

@pytest.mark.parametrize("valores, esperado", [
    # Primera rama: rho12 >= 1,2 y rho8a <= 1
    ((1.0, 1.2, 1.2), True),
    ((1.0, 1.2, 1.2 - 1e-4), False),
    ((1.0 + 1e-4, 1.2, 1.2), False),
    # Segunda rama: rho11 >= 1,5 y rho8a >= 1
    ((1.0, 1.5, 1.0), True),
    ((1.0, 1.5 - 1e-4, 1.0), False),
    ((1.0 - 1e-4, 1.5, 1.0), False),
])
def test_ec3_s_umbrales(valores, esperado):
    alerta, bits = bits_de(valores)
    assert alerta is esperado
    assert bool(bits & da.BIT_S) is esperado
    if esperado:
        assert bits == da.BIT_S


# ---------------------------------------------------------------- Paso 1: Ec. 4 (gamma)

GAMMA = (0.6, 1.0, 1.0)  # rho12 >= 1, rho11 >= 1, rho8a >= 0,5; ni alfa, ni beta, ni S


def anillo_alfa(valores_centro, quitar=None, n=7):
    b = escena(n, n)
    c = n // 2
    for df in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (df, dc) != (0, 0) and (df, dc) != quitar:
                poner(b, c + df, c + dc, ALFA)
    poner(b, c, c, valores_centro)
    return b, c


def test_ec4_gamma_aislado_no_alerta():
    alerta, bits = bits_de(GAMMA)
    assert alerta is False and bits == 0


def test_ec4_gamma_rodeado_alerta():
    b, c = anillo_alfa(GAMMA)
    alerta, etiqueta = da.paso1(*b)
    assert alerta[c, c]
    assert etiqueta[c, c] == da.BIT_GAMMA
    assert alerta.sum() == 9


def test_ec4_gamma_rodeado_por_beta_alerta():
    b = escena(7, 7)
    for df in (-1, 0, 1):
        for dc in (-1, 0, 1):
            poner(b, 3 + df, 3 + dc, (0.25, 0.6, 0.6))  # beta
    poner(b, 3, 3, GAMMA)
    alerta, etiqueta = da.paso1(*b)
    assert etiqueta[3, 3] == da.BIT_GAMMA


def test_ec4_gamma_con_un_vecino_frio_no_alerta():
    # Lectura por defecto: «rodeado» = los 8 vecinos son alfa o beta.
    b, c = anillo_alfa(GAMMA, quitar=(1, 1))
    alerta, etiqueta = da.paso1(*b)
    assert not alerta[c, c]
    assert alerta.sum() == 7


def test_ec4_gamma_lectura_alternativa_alguno():
    # La lectura «adyacente a alfa o beta» existe como parámetro apagado.
    b, c = anillo_alfa(GAMMA, quitar=(1, 1))
    alerta, etiqueta = da.paso1(*b, gamma_rodeo="alguno")
    assert alerta[c, c] and etiqueta[c, c] == da.BIT_GAMMA
    with pytest.raises(ValueError):
        da.paso1(*b, gamma_rodeo="otro")


@pytest.mark.parametrize("centro", [
    (0.6, 1.0, 1.0 - 1e-4),   # rho12 bajo 1
    (0.6, 1.0 - 1e-4, 1.0),   # rho11 bajo 1
])
def test_ec4_gamma_umbrales_espectrales(centro):
    b, c = anillo_alfa(centro)
    alerta, etiqueta = da.paso1(*b)
    assert not alerta[c, c]


def test_ec4_gamma_umbral_rho8a_solo_cambia_la_etiqueta():
    # rho8a justo bajo 0,5 con rho11 >= 1 cumple beta (rho11/rho8a > 2): la alerta no cambia, pero el
    # bit gamma no se enciende. Hallazgo S216: el umbral rho8a >= 0,5 de la Ec. 4 es redundante para la alerta.
    b, c = anillo_alfa((0.5 - 1e-4, 1.0, 1.0))
    alerta, etiqueta = da.paso1(*b)
    assert alerta[c, c]
    assert not (etiqueta[c, c] & da.BIT_GAMMA)
    b, c = anillo_alfa((0.5, 1.0, 1.0))
    alerta, etiqueta = da.paso1(*b)
    assert etiqueta[c, c] & da.BIT_GAMMA


def test_ec4_gamma_en_el_borde_de_la_caja_no_alerta():
    # Un vecino fuera de la caja no es alfa ni beta: un candidato en el borde no está rodeado.
    b = escena(5, 5)
    for f in range(0, 2):
        for c in range(0, 3):
            poner(b, f, c, ALFA)
    poner(b, 0, 1, GAMMA)
    alerta, etiqueta = da.paso1(*b)
    assert not alerta[0, 1]


# ---------------------------------------------------------------- Dato no válido

def test_nan_nunca_alerta():
    # Sin la regla de banda finita, rho11 NaN con rho12 >= 1,2 y rho8a <= 1 cumpliría la rama 1 de S.
    for valores in [(0.5, np.nan, 1.3), (np.nan, 0.2, 0.3), (0.1, 0.2, np.nan), (1.0, 1.5, np.nan)]:
        alerta, bits = bits_de(valores)
        assert alerta is False and bits == 0


def test_fuera_de_valido_nunca_alerta():
    b = escena(5, 5)
    poner(b, 2, 2, ALFA)
    poner(b, 1, 1, (0.25, 0.6, 0.6))
    valido = np.ones((5, 5), bool)
    valido[2, 2] = False
    alerta, etiqueta = da.paso1(*b, valido=valido)
    assert not alerta[2, 2] and etiqueta[2, 2] == 0
    assert alerta[1, 1]


def test_beta_y_gamma_fuera_de_valido_no_alertan():
    # H4: beta y gamma también llevan la máscara de dato válido, no sólo alfa y S.
    b = escena(5, 5)
    poner(b, 2, 2, (0.25, 0.6, 0.6))
    valido = np.ones((5, 5), bool)
    valido[2, 2] = False
    alerta, etiqueta = da.paso1(*b, valido=valido)
    assert not alerta.any() and etiqueta[2, 2] == 0
    b, c = anillo_alfa(GAMMA)
    valido = np.ones(b[0].shape, bool)
    valido[c, c] = False
    alerta, etiqueta = da.paso1(*b, valido=valido)
    assert not alerta[c, c] and etiqueta[c, c] == 0


def test_vecino_invalido_no_cuenta_para_gamma():
    b, c = anillo_alfa(GAMMA)
    valido = np.ones(b[0].shape, bool)
    valido[c - 1, c - 1] = False
    alerta, _ = da.paso1(*b, valido=valido)
    assert not alerta[c, c]


def test_acepta_float32():
    b = [x.astype(np.float32) for x in escena(5, 5)]
    poner(b, 2, 2, ALFA)
    alerta, _ = da.paso1(*b)
    assert alerta[2, 2] and alerta.sum() == 1


# ---------------------------------------------------------------- Ec. 5 (índice térmico)

def test_ec5_indice_termico_es_la_suma():
    ti = da.indice_termico(np.array([0.1, 1.0]), np.array([0.2, 2.0]), np.array([0.3, 3.0]))
    np.testing.assert_allclose(ti, [0.6, 6.0])


# ---------------------------------------------------------------- Paso 2: cúmulos

def test_conectividad_8_une_diagonales():
    alerta = np.zeros((6, 6), bool)
    for i in range(6):
        alerta[i, i] = True
    etiquetas, n = da.cumulos(alerta)
    assert n == 1
    etiquetas4, n4 = da.cumulos(alerta, conectividad=4)
    assert n4 == 6


# ---------------------------------------------------------------- Paso 3

def percentil_30_matlab(x):
    # Definición de prctile de MATLAB (posiciones 100*(i-0,5)/n e interpolación lineal), escrita aparte.
    x = np.sort(np.asarray(x, float))
    n = x.size
    pos = 0.3 * n + 0.5  # índice base 1
    if pos <= 1:
        return x[0]
    if pos >= n:
        return x[-1]
    i = int(np.floor(pos))
    return x[i - 1] + (pos - i) * (x[i] - x[i - 1])


def ti_flex_referencia(x):
    # Lectura D-A3, escrita aparte: recta de normplot por los cuartiles (prctile de MATLAB) y mayor diferencia CON
    # SIGNO entre la probabilidad observada (posiciones (i - 0,5)/n) y la de esa recta.
    x = np.sort(np.asarray(x, float))
    n = x.size
    p = (np.arange(1, n + 1) - 0.5) / n
    q1 = percentil_matlab_ref(x, 25)
    q3 = percentil_matlab_ref(x, 75)
    with np.errstate(divide="ignore", invalid="ignore"):
        teo = ndtr((x - (q1 + q3) / 2) / ((q3 - q1) / (ndtri(0.75) - ndtri(0.25))))
    return x[np.nanargmax(p - teo)]


def percentil_matlab_ref(x, q):
    x = np.sort(np.asarray(x, float))
    n = x.size
    pos = q / 100 * n + 0.5
    if pos <= 1:
        return x[0]
    if pos >= n:
        return x[-1]
    i = int(np.floor(pos))
    return x[i - 1] + (pos - i) * (x[i] - x[i - 1])


# Figura 6a del paper (Etna, 26/03/2017, 59 píxeles; p. 10), digitalizada en S216: cada marcador leído en la imagen
# a 450 dpi y los 59 valores ubicados en las posiciones (i - 0,5)/59 de normplot (error de unos 5 px, unos 0,012 de
# TI). Script: D:/vrp-trabajo/temporales/s216-swir/pisoa/digitaliza_fig6a.py. El paper marca TIflex = 2,0 sobre
# TImean = 1,17 (Ec. 7) y conserva 41 de 59.
FIG6A = [0.287, 0.313, 0.32, 0.343, 0.349, 0.384, 0.399, 0.459, 0.475, 0.536, 0.557, 0.575, 0.588, 0.594, 0.608,
         0.623, 0.636, 0.653, 0.665, 0.678, 0.722, 0.742, 0.765, 0.851, 0.884, 0.903, 0.941, 1.016, 1.079, 1.136,
         1.208, 1.366, 1.408, 1.421, 1.445, 1.463, 1.465, 1.472, 1.525, 1.561, 1.581, 1.591, 1.622, 1.663, 1.678,
         1.743, 1.765, 1.774, 1.793, 1.815, 1.837, 1.862, 1.885, 1.925, 1.933, 2.114, 2.147, 2.458, 2.493]


def fig5a():
    """Figura 5a (Erta Ale, 19/01/2017, 358 píxeles; p. 9), digitalizada en S216 (digitaliza_fig5a.py): curva
    observada leída en 37 puntos e interpolada en las posiciones de normplot. El paper marca TIflex = 0,5 bajo
    TImean = 0,94 (Ec. 6) y conserva 177 de 358."""
    curva = [(505, 996), (505, 951), (506, 928), (507, 912), (508, 885), (510, 860), (512, 830), (515, 790),
             (518, 750), (520, 715), (522, 698), (527, 680), (535, 655), (545, 630), (555, 611), (570, 595),
             (600, 580), (640, 565), (700, 550), (745, 535), (790, 520), (810, 505), (840, 485), (870, 468),
             (900, 460), (930, 455), (970, 448), (1010, 440), (1060, 425), (1100, 412), (1120, 395), (1135, 370),
             (1160, 340), (1170, 315), (1185, 295), (1207, 272), (1222, 228)]
    zm = np.array([(611 - y) / 128.5 for _, y in curva])
    tm = np.maximum.accumulate(np.array([(x - 436) / 241.0 for x, _ in curva]))
    n = 358
    return list(np.round(np.interp(ndtri((np.arange(1, n + 1) - 0.5) / n), zm, tm), 3))


def cumulo_en_fila(valores_ti, alto=3):
    """Arma un cúmulo conexo (etiqueta 1) con el TI pedido por píxel, en una fila."""
    n = len(valores_ti)
    ti = np.zeros((alto, n + 2))
    etiquetas = np.zeros((alto, n + 2), int)
    ti[1, 1:n + 1] = valores_ti
    etiquetas[1, 1:n + 1] = 1
    return ti, etiquetas


def test_paso3_cumulo_de_9_se_queda_entero():
    vals = [0.4, 0.5, 0.6, 0.7, 2.0, 2.2, 2.4, 2.6, 2.8]
    ti, et = cumulo_en_fila(vals)
    caliente, info = da.paso3(ti, et, 1)
    assert caliente.sum() == 9
    assert info[0]["ecuacion"] is None


def test_paso3_cumulo_de_10_se_analiza_y_recorta():
    vals = [0.4, 0.5, 0.6, 0.7, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0]
    ti, et = cumulo_en_fila(vals)
    caliente, info = da.paso3(ti, et, 1)
    assert info[0]["ecuacion"] in ("6", "7")
    assert caliente.sum() < 10


@pytest.mark.parametrize("valores, flex, otra", [
    # Muestras donde otra lectura de TIflex daría otro valor (D-A3), halladas por búsqueda al azar en S216
    # (buscar_muestras_h1b.py): diferencia absoluta (0,38), normal por media y desviación (0,48), cuartiles con
    # percentil lineal de numpy (1,37).
    ([0.38, 0.49, 0.65, 0.65, 0.7, 1.3, 1.65, 1.68, 1.92, 1.98, 2.81, 2.86], 0.7, 0.38),
    ([0.41, 0.48, 0.96, 1.15, 1.39, 1.48, 1.77, 2.09, 2.17, 2.3, 2.32, 2.58], 2.58, 0.48),
    ([0.4, 0.61, 0.61, 0.65, 1.15, 1.18, 1.25, 1.37, 1.8, 2.02, 2.04, 2.76], 2.04, 1.37),
])
def test_ti_flex_lectura_elegida(valores, flex, otra):
    assert da.ti_flex(valores) == pytest.approx(flex)
    assert da.ti_flex(valores) == pytest.approx(ti_flex_referencia(valores))
    assert da.ti_flex(list(reversed(valores))) == pytest.approx(flex)


def test_ti_flex_alternativas_apagadas():
    v1 = [0.38, 0.49, 0.65, 0.65, 0.7, 1.3, 1.65, 1.68, 1.92, 1.98, 2.81, 2.86]
    assert da.ti_flex(v1, medida="absoluta") == pytest.approx(0.38)
    v2 = [0.41, 0.48, 0.96, 1.15, 1.39, 1.48, 1.77, 2.09, 2.17, 2.3, 2.32, 2.58]
    assert da.ti_flex(v2, normal="media_sd") == pytest.approx(0.48)
    with pytest.raises(ValueError):
        da.ti_flex(v1, normal="otra")
    with pytest.raises(ValueError):
        da.ti_flex(v1, medida="otra")


def test_ti_flex_reproduce_la_figura_6a():
    # H1 del verificador (S216): sólo la recta de cuartiles con diferencia con signo da el TIflex del paper (2,0,
    # sobre la media, Ec. 7). Con la diferencia absoluta cae en el mínimo (0,287) y con la normal de media y
    # desviación cae en 0,765; ambas darían Ec. 6, contra lo que dice el paper de esta figura.
    media = np.mean(FIG6A)
    flex = da.ti_flex(FIG6A)
    assert flex == pytest.approx(1.933) and flex > media
    assert da.ti_flex(FIG6A, medida="absoluta") == pytest.approx(0.287)
    assert da.ti_flex(FIG6A, normal="media_sd") == pytest.approx(0.765)
    ti, et = cumulo_en_fila(FIG6A)
    caliente, info = da.paso3(ti, et, 1)
    assert info[0]["ecuacion"] == "7"
    assert caliente.sum() == 41  # el paper: «Numb. Pixel Hot = 41», «Numb. Pixel Total = 59»


def test_recta_normplot_calculada_a_mano():
    # H-R2 de la re-verificación: la recta pasa por los cuartiles 25 y 75 (prctile de MATLAB). Con 1..8:
    # Q1 en la posición 0,25*8+0,5 = 2,5 -> 2,5; Q3 en 6,5 -> 6,5; centro 4,5; desviación 4/(z75 - z25).
    mu, sd = da.recta_normplot([1, 2, 3, 4, 5, 6, 7, 8])
    assert mu == pytest.approx(4.5)
    assert sd == pytest.approx(4.0 / 1.3489795003921634)
    mu, sd = da.recta_normplot([1, 2, 3, 4, 5, 6, 7, 8], normal="media_sd")
    assert mu == pytest.approx(4.5) and sd == pytest.approx(np.std(np.arange(1, 9), ddof=1))


def test_ti_flex_fija_pendiente_y_cuartiles():
    # Muestra de buscar_muestras_hr2.py: con la desviación (q3 - q1)/1,2 o con cuartiles 20 y 80 TIflex sería 1,09.
    v = [0.66, 0.72, 0.75, 0.79, 0.83, 0.98, 1.08, 1.09, 1.27, 1.32, 1.43, 2.1]
    assert da.ti_flex(v) == pytest.approx(0.83)


def test_ti_flex_reproduce_la_figura_5a():
    # Paper: TIflex 0,5 bajo TImean 0,94 (Ec. 6), 177 de 358. La digitalización da TIflex 0,555 y 161 calientes: la
    # forma se reproduce; la cifra no, dentro del error de leer una curva de 358 marcadores superpuestos.
    v = fig5a()
    assert np.mean(v) == pytest.approx(0.938, abs=0.02)
    flex = da.ti_flex(v)
    assert 0.45 <= flex <= 0.6 and flex < np.mean(v)
    ti, et = cumulo_en_fila(v)
    caliente, info = da.paso3(ti, et, 1)
    assert info[0]["ecuacion"] == "6"
    assert info[0]["ti_umbral"] == pytest.approx(flex)
    assert caliente.sum() == int(np.sum(np.array(v) > flex)) == 161  # paper: 177 (D-A3, hipótesis de intervalos)


def test_hipotesis_de_intervalos_apagada():
    # D-A3: los TIflex marcados en el paper (0,5 y 2,0) son múltiplos de 0,5 y el eje dice «in Bins». Con el quiebre
    # llevado al múltiplo de 0,5 más cercano, la 5a da 177 de 358 (como el paper) y la 6a sigue en Ec. 7 con 41 de
    # 59. Sólo dos casos: hipótesis, apagada por defecto (paso_flex=None).
    ti, et = cumulo_en_fila(fig5a())
    caliente, info = da.paso3(ti, et, 1, paso_flex=0.5)
    assert info[0]["ti_flex"] == pytest.approx(0.5) and info[0]["ecuacion"] == "6"
    assert caliente.sum() == 177
    ti, et = cumulo_en_fila(FIG6A)
    caliente, info = da.paso3(ti, et, 1, paso_flex=0.5)
    assert info[0]["ti_flex"] == pytest.approx(2.0) and info[0]["ecuacion"] == "7"
    assert caliente.sum() == 41
    # El parámetro llega desde detectar: fila con el TI de la 5a.
    b = escena(5, 362)
    for k, t in enumerate(fig5a()):
        poner(b, 2, 2 + k, pixel_con_ti(t))
    esc = EscenaDoble(*b)
    assert da.detectar(esc)["n_pix_alerta"] == 161
    assert da.detectar(esc, paso_flex=0.5)["n_pix_alerta"] == 177


def test_paso3_ec7_flex_sobre_la_media_usa_el_percentil_30():
    # Cuerpo parejo (26 píxeles, TI 1,0 a 2,0) y una cola alta corta (2,6 a 3,2): la mayor separación cae arriba,
    # sobre la media (Ec. 7), y el umbral pasa al percentil 30.
    cuerpo = list(np.linspace(1.0, 2.0, 26))
    caliente_ = [2.6, 2.8, 3.0, 3.2]
    vals = cuerpo + caliente_
    ti, et = cumulo_en_fila(vals)
    caliente, info = da.paso3(ti, et, 1)
    i = info[0]
    assert i["ecuacion"] == "7"
    assert i["ti_flex"] > i["ti_mean"]
    assert i["ti_flex"] == pytest.approx(ti_flex_referencia(vals))
    assert i["ti30"] == pytest.approx(percentil_30_matlab(vals))
    assert i["ti_umbral"] == pytest.approx(i["ti30"])
    esperado = int(np.sum(np.array(vals) > percentil_30_matlab(vals)))
    assert caliente.sum() == esperado == 21


def test_paso3_empate_flex_igual_a_la_media_usa_ec7():
    # D-A5: con TIflex == TImean (1,25 exacto en binario) rige la Ec. 7. Muestra de buscar_empate.py.
    vals = [0.5, 1.0, 1.25, 1.25, 1.25, 1.25, 1.25, 1.5, 1.5, 1.75]
    assert np.mean(vals) == 1.25 and da.ti_flex(vals) == 1.25
    ti, et = cumulo_en_fila(vals)
    caliente, info = da.paso3(ti, et, 1)
    assert info[0]["ecuacion"] == "7"
    assert caliente.sum() == 3


def test_paso3_igualdad_al_umbral_se_descarta():
    # Figura 3: «Pixel Hot > 30% of pixel»: estricto. Nueve valores iguales y uno alto: el rango intercuartil es 0, la
    # recta de normplot es un escalón y TIflex cae en el 5,0 (Ec. 7); el percentil 30 es 1,0 y los nueve iguales a
    # él se descartan.
    vals = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 5.0]
    ti, et = cumulo_en_fila(vals)
    caliente, info = da.paso3(ti, et, 1)
    assert info[0]["ecuacion"] == "7"
    assert info[0]["ti_umbral"] == pytest.approx(1.0)
    assert caliente.sum() == 1


def test_paso3_cumulo_sin_dispersion_se_queda():
    ti, et = cumulo_en_fila([1.5] * 12)
    caliente, info = da.paso3(ti, et, 1)
    assert caliente.sum() == 12
    assert info[0]["ecuacion"] == "sin_dispersion"


def test_paso3_sin_dispersion_no_depende_del_redondeo():
    # H2 del verificador (S216): np.full(12, 0.1).std(ddof=1) da 1,4e-17, no 0; la guarda tiene que ser exacta.
    assert np.full(12, 0.1).std(ddof=1) > 0
    ti, et = cumulo_en_fila([0.1] * 12)
    caliente, info = da.paso3(ti, et, 1)
    assert caliente.sum() == 12 and info[0]["ecuacion"] == "sin_dispersion"
    # Foco saturado y parejo (S: rho11 >= 1,5 y rho8a >= 1), TI 4,1 en los 12 píxeles: se queda entero.
    b = escena(5, 16)
    for c in range(2, 14):
        poner(b, 2, c, (1.1, 1.7, 1.3))
    res = da.ejecutar(*b)
    assert res.alerta_paso1.sum() == 12
    assert res.caliente.sum() == 12


def test_percentil_matlab():
    assert da.percentil_matlab([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 30) == pytest.approx(3.5)
    assert da.percentil_matlab([3.0], 30) == 3.0


# ---------------------------------------------------------------- Cadena completa (pasos 1 a 3)

def pixel_con_ti(t):
    """Reflectancias con TI = t en proporción rho8a : rho11 : rho12 = 1 : 2 : 4. Siempre alfa (razones 2 y 4,
    rho12 = 4t/7 >= 0,15 desde t = 0,2625); desde t = 1,75 también beta y desde 2,1 también S."""
    r = t / 7.0
    return (r, 2 * r, 4 * r)


def test_cadena_diagonal_es_un_solo_cumulo_y_se_recorta():
    b = escena(14, 14)
    tis = list(np.linspace(0.9, 2.7, 10))
    for k in range(10):
        poner(b, 2 + k, 2 + k, pixel_con_ti(tis[k]))
    res = da.ejecutar(*b)
    assert res.alerta_paso1.sum() == 10
    assert res.n_cumulos_paso2 == 1
    assert res.caliente.sum() < 10


CHICO = list(np.linspace(0.6, 3.0, 9))


def escena_fig6a():
    """Fila de 59 píxeles con el TI de la Figura 6a (fila 3, columnas 2 a 60, TI creciente) y un cúmulo de 3 x 3
    con TI muy variado (filas 8 a 10, columnas 10 a 12)."""
    b = escena(14, 63)
    for k, t in enumerate(FIG6A):
        poner(b, 3, 2 + k, pixel_con_ti(t))
    for k, t in enumerate(CHICO):
        poner(b, 8 + k // 3, 10 + k % 3, pixel_con_ti(t))
    return b


def test_cadena_halo_recortado_y_cumulo_chico_intacto():
    res = da.ejecutar(*escena_fig6a())
    assert res.alerta_paso1.sum() == 68
    assert res.n_cumulos_paso2 == 2
    assert res.caliente[8:11, 10:13].sum() == 9
    # Ec. 7: quedan los 41 de TI sobre el percentil 30, las columnas 20 a 60.
    assert res.caliente[3].sum() == 41
    assert res.caliente[3, 20:61].all() and not res.caliente[3, :20].any()


# ---------------------------------------------------------------- detectar(): bloque piso_a del esquema

class EscenaDoble:
    """Doble mínimo de EscenaRecortada (DISENO.md §2): sólo lo que el detector lee."""

    def __init__(self, nir, swir1, swir2, valido=None, pixel_m=20.0, lat0=-23.0, lon0=-67.0, paso=0.0002):
        self.nir, self.swir1, self.swir2 = nir, swir1, swir2
        self.valido = np.ones(nir.shape, bool) if valido is None else valido
        self.saturado_nir = np.zeros(nir.shape, bool)
        self.saturado_swir1 = np.zeros(nir.shape, bool)
        self.saturado_swir2 = np.zeros(nir.shape, bool)
        self.pixel_m = pixel_m
        self.crs = "EPSG:32719"
        self.transform = (0.0, pixel_m, 0.0, 0.0, 0.0, -pixel_m)
        self._lat0, self._lon0, self._paso = lat0, lon0, paso

    def pixel_a_latlon(self, fila, col):
        return (self._lat0 - fila * self._paso, self._lon0 + col * self._paso)


def test_detectar_escena_vacia_da_cero_no_none():
    d = da.detectar(EscenaDoble(*escena(20, 20)), lat_crater=-23.0, lon_crater=-67.0)
    assert d is not None
    assert d["n_pix_paso1"] == 0
    assert d["n_pix_alerta"] == 0
    assert d["n_cumulos"] == 0
    assert d["area_caliente_m2"] == 0.0
    assert d["ti_suma"] == 0.0
    assert d["pixeles"] == []
    assert d["centroide_lat"] is None and d["dist_crater_km"] is None
    assert d["metodo"] == "massimetti2020"


def test_detectar_sin_dato_da_none():
    b = escena(10, 10)
    assert da.detectar(EscenaDoble(*b, valido=np.zeros((10, 10), bool))) is None
    nan = [np.full((10, 10), np.nan)] * 3
    assert da.detectar(EscenaDoble(*nan)) is None


def test_detectar_campos_y_distancia():
    b = escena(20, 20)
    poner(b, 10, 10, ALFA)
    poner(b, 10, 11, (0.25, 0.6, 0.6))  # beta, mismo cúmulo
    esc = EscenaDoble(*b, pixel_m=20.0)
    d = da.detectar(esc, lat_crater=-23.002, lon_crater=-66.9979)
    assert d["n_pix_paso1"] == 2
    assert d["n_pix_alerta"] == 2
    assert d["n_cumulos"] == 1
    assert d["area_caliente_m2"] == pytest.approx(800.0)
    assert d["ti_suma"] == pytest.approx(0.6 + 1.45)
    assert d["ti_max"] == pytest.approx(1.45)
    assert d["centroide_lat"] == pytest.approx(-23.002)
    assert d["centroide_lon"] == pytest.approx(-66.9979)
    assert d["dist_crater_km"] == pytest.approx(0.0, abs=1e-6)
    # Ordenados por TI descendente; el beta primero.
    assert d["pixeles"][0][2] == pytest.approx(1.45) and d["pixeles"][0][3] == "beta"
    assert d["pixeles"][1][3] == "alfa"
    d2 = da.detectar(esc)
    assert d2["dist_crater_km"] is None


def test_detectar_distancia_conocida():
    b = escena(20, 20)
    poner(b, 0, 0, ALFA)
    esc = EscenaDoble(*b, lat0=-23.0, lon0=-67.0)
    d = da.detectar(esc, lat_crater=-23.1, lon_crater=-67.0)
    # 0,1 grado de latitud sobre una esfera de radio medio 6371,0088 km
    assert d["dist_crater_km"] == pytest.approx(6371.0088 * np.deg2rad(0.1), rel=1e-5)


def test_detectar_publica_lo_que_deja_el_paso3():
    # H3 del verificador (S216): n_pix_alerta, área, suma de TI y centroide salen de la máscara final, no del paso 1.
    esc = EscenaDoble(*escena_fig6a(), pixel_m=20.0)
    d = da.detectar(esc, lat_crater=-23.0, lon_crater=-67.0)
    assert d["n_pix_paso1"] == 68
    assert d["n_pix_alerta"] == 50
    assert d["n_cumulos"] == 2
    assert d["area_caliente_m2"] == pytest.approx(50 * 400.0)
    assert d["ti_suma"] == pytest.approx(sum(sorted(FIG6A)[18:]) + sum(CHICO), rel=1e-5)
    assert d["ti_max"] == pytest.approx(max(CHICO), rel=1e-5)
    # Centroide de los 50: fila media (41*3 + 3*(8+9+10))/50 = 4,08; columna media (20+...+60 + 3*(10+11+12))/50.
    fila = (41 * 3 + 3 * (8 + 9 + 10)) / 50
    col = (sum(range(20, 61)) + 3 * (10 + 11 + 12)) / 50
    assert d["centroide_lat"] == pytest.approx(-23.0 - fila * 0.0002, abs=6e-5)  # 6 cifras significativas
    assert d["centroide_lon"] == pytest.approx(-67.0 + col * 0.0002, abs=6e-5)
    assert len(d["pixeles"]) == 50
    # Los parámetros apagados llegan desde detectar (H4).
    d_abs = da.detectar(esc, medida_flex="absoluta")
    assert d_abs["n_pix_alerta"] == 9 + 58  # TIflex en el mínimo: Ec. 6 y sólo sale ese píxel
    d_media = da.detectar(esc, normal_flex="media_sd")
    assert d_media["n_pix_alerta"] == 9 + 36  # TIflex 0,765 bajo la media: Ec. 6
    d4 = da.detectar(esc, conectividad=4)
    assert d4["n_cumulos"] == 2 and d4["n_pix_alerta"] == 9 + 41  # la fila y el 3 x 3 siguen conexos con 4


def test_detectar_pasa_conectividad_y_gamma_rodeo():
    b = escena(14, 14)
    for k in range(10):
        poner(b, 2 + k, 2 + k, pixel_con_ti(0.9 + 0.2 * k))
    esc = EscenaDoble(*b)
    assert da.detectar(esc)["n_cumulos"] == 1
    assert da.detectar(esc, conectividad=4)["n_cumulos"] == 10
    b2, c = anillo_alfa(GAMMA, quitar=(1, 1))
    esc2 = EscenaDoble(*b2)
    assert da.detectar(esc2)["n_pix_paso1"] == 7
    assert da.detectar(esc2, gamma_rodeo="alguno")["n_pix_paso1"] == 8


def test_detectar_respeta_valido():
    # H4: un píxel con reflectancias finitas pero marcado no válido por el lector no se publica.
    b = escena(10, 10)
    poner(b, 4, 4, ALFA)
    poner(b, 7, 7, (0.25, 0.6, 0.6))
    valido = np.ones((10, 10), bool)
    valido[4, 4] = False
    d = da.detectar(EscenaDoble(*b, valido=valido))
    assert d["n_pix_paso1"] == 1 and d["n_pix_alerta"] == 1
    assert d["pixeles"][0][3] == "beta"


def test_detectar_sin_dato_si_falta_cualquier_banda():
    nir = np.full((10, 10), 0.2)
    nan = np.full((10, 10), np.nan)
    assert da.detectar(EscenaDoble(nir, nan, nan)) is None
    assert da.detectar(EscenaDoble(nan, nir.copy(), nan)) is None
    assert da.detectar(EscenaDoble(nan, nan, nir.copy())) is None
    assert da.detectar(EscenaDoble(nir.copy(), nir.copy(), nan)) is None
    assert da.detectar(EscenaDoble(nir.copy(), nan, nir.copy())) is None
    assert da.detectar(EscenaDoble(nan, nir.copy(), nir.copy())) is None


def test_detectar_cobertura_parcial_da_cero_no_none():
    # D-A12 (H5): con al menos un píxel con dato, la escena se procesa y un cero es cero sobre esos píxeles; la
    # cobertura la publica el flujo (calidad.pix_validos y pix_total), el detector no inventa un umbral.
    b = escena(100, 100)
    valido = np.zeros((100, 100), bool)
    valido[:10, :10] = True  # 1 %
    d = da.detectar(EscenaDoble(*b, valido=valido))
    assert d is not None and d["n_pix_alerta"] == 0


def test_distancia_este_oeste_en_latitud_de_los_volcanes():
    # H4: a 40 grados sur, 0,1 grado de longitud mide R*acos(sin^2 + cos^2 cos(0,1 grado)), no R*0,1 grado.
    b = escena(5, 5)
    poner(b, 0, 0, ALFA)
    d = da.detectar(EscenaDoble(*b, lat0=-40.0, lon0=-72.0), lat_crater=-40.0, lon_crater=-71.9)
    f = np.deg2rad(-40.0)
    esperado = 6371.0088 * np.arccos(np.sin(f) ** 2 + np.cos(f) ** 2 * np.cos(np.deg2rad(0.1)))
    assert d["dist_crater_km"] == pytest.approx(esperado, rel=1e-4)
    assert d["dist_crater_km"] < 0.8 * 6371.0088 * np.deg2rad(0.1)


def test_detectar_tope_de_200_pixeles():
    b = escena(40, 40)
    k = 0
    for f in range(0, 40, 2):
        for c in range(0, 40, 2):
            r = 0.05 + 0.0005 * k
            poner(b, f, c, (r, 2 * r, 3 * r))
            k += 1
    d = da.detectar(EscenaDoble(*b))
    assert d["n_pix_alerta"] == 400
    assert d["n_cumulos"] == 400
    assert len(d["pixeles"]) == 200
    tis = [p[2] for p in d["pixeles"]]
    assert tis == sorted(tis, reverse=True)
    assert tis[0] == pytest.approx(6 * (0.05 + 0.0005 * 399), rel=1e-5)


def test_etiqueta_de_texto_prefiere_beta():
    # Figuras 4 y 5: un píxel que cumple alfa y beta se pinta como beta.
    alerta, bits = bits_de((0.25, 0.5, 0.75))  # alfa (1,5; 3; 0,75) y beta (2; 0,5; 0,75)
    assert bits == da.BIT_ALFA | da.BIT_BETA
    assert da.etiqueta_texto(bits) == "beta"
    assert da.etiqueta_texto(da.BIT_ALFA | da.BIT_S) == "alfa"
    assert da.etiqueta_texto(da.BIT_S | da.BIT_GAMMA) == "s"
    assert da.etiqueta_texto(da.BIT_GAMMA) == "gamma"
    assert da.etiqueta_texto(0) == ""


def test_ejecutar_expone_la_mascara_para_el_piso_b():
    b = escena(10, 10)
    poner(b, 4, 4, ALFA)
    res = da.ejecutar(*b)
    assert res.caliente.dtype == bool and res.caliente.shape == (10, 10)
    assert res.caliente[4, 4] and res.caliente.sum() == 1
