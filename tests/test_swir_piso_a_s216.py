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
from scipy.special import ndtr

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
    x = np.sort(np.asarray(x, float))
    n = x.size
    p = (np.arange(1, n + 1) - 0.5) / n
    teo = ndtr((x - x.mean()) / x.std(ddof=1))
    return x[np.argmax(np.abs(p - teo))]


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


@pytest.mark.parametrize("valores, flex", [
    # Muestras donde otras lecturas de TIflex dan otro valor (D-A3): posiciones i/n daría 1,05; (i-1)/n daría
    # 2,33; desviación poblacional (n) daría 2,35. Muestras halladas por búsqueda al azar en S216.
    ([0.61, 0.73, 1.05, 1.69, 1.76, 1.96, 1.98, 2.26, 2.4, 2.78, 2.9, 2.92], 1.69),
    ([0.37, 0.69, 1.14, 1.4, 1.44, 1.68, 1.75, 1.78, 2.33, 2.53, 2.86, 2.87], 1.78),
    ([0.51, 0.66, 0.87, 1.62, 1.65, 1.91, 2.16, 2.35, 2.39, 2.44, 2.78, 2.92], 2.16),
])
def test_ti_flex_posiciones_de_normplot_y_desviacion_muestral(valores, flex):
    assert da.ti_flex(valores) == pytest.approx(flex)
    assert da.ti_flex(valores) == pytest.approx(ti_flex_referencia(valores))
    assert da.ti_flex(list(reversed(valores))) == pytest.approx(flex)


def test_paso3_ec6_flex_bajo_la_media_corta_el_halo():
    # Núcleo caliente (20 píxeles, TI 2,0 a 2,95) y halo frío (12 píxeles, TI 0,30 a 0,52): la mayor
    # separación entre la distribución observada y la normal cae en el halo, bajo la media (Ec. 6).
    nucleo = list(np.linspace(2.0, 2.95, 20))
    halo = list(np.linspace(0.30, 0.52, 12))
    ti, et = cumulo_en_fila(halo + nucleo)
    caliente, info = da.paso3(ti, et, 1)
    i = info[0]
    assert i["ecuacion"] == "6"
    assert i["ti_flex"] < i["ti_mean"]
    assert i["ti_umbral"] == pytest.approx(i["ti_flex"])
    assert i["ti_flex"] == pytest.approx(ti_flex_referencia(halo + nucleo))
    assert caliente.sum() == int(np.sum(ti[et == 1] > i["ti_flex"]))
    # El núcleo queda entero y el halo sale.
    assert np.all(caliente[ti >= 2.0])
    assert not np.any(caliente[(ti > 0) & (ti < 0.5)])


def test_paso3_ec7_flex_sobre_la_media_usa_el_percentil_30():
    # Cuerpo parejo (26 píxeles, TI 1,0 a 2,0) y una cola alta corta (2,6 a 3,2), como la colada chica del Etna
    # de la Figura 6: la mayor separación cae arriba, sobre la media (Ec. 7), y el umbral pasa al percentil 30.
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


def test_paso3_igualdad_al_umbral_se_descarta():
    # Figura 3: «Pixel Hot > TI_FLEX»: estricto. Nueve valores iguales y uno alto: TIflex cae en el valor
    # repetido (1,0, bajo la media 1,4; Ec. 6) y los nueve iguales al umbral se descartan.
    vals = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 5.0]
    ti, et = cumulo_en_fila(vals)
    caliente, info = da.paso3(ti, et, 1)
    assert info[0]["ecuacion"] == "6"
    assert info[0]["ti_umbral"] == pytest.approx(1.0)
    assert caliente.sum() == 1


def test_paso3_cumulo_sin_dispersion_se_queda():
    ti, et = cumulo_en_fila([1.5] * 12)
    caliente, info = da.paso3(ti, et, 1)
    assert caliente.sum() == 12
    assert info[0]["ecuacion"] == "sin_dispersion"


def test_percentil_matlab():
    assert da.percentil_matlab([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 30) == pytest.approx(3.5)
    assert da.percentil_matlab([3.0], 30) == 3.0


# ---------------------------------------------------------------- Cadena completa (pasos 1 a 3)

def bloque_alfa(b, f0, c0, alto, ancho, ti_por_pixel=None):
    """Pinta un bloque de píxeles alfa. Con ti_por_pixel, escala rho12 para fijar el TI (sigue siendo alfa)."""
    for i in range(alto):
        for j in range(ancho):
            if ti_por_pixel is None:
                poner(b, f0 + i, c0 + j, ALFA)
            else:
                t = ti_por_pixel[i * ancho + j]
                # rho8a : rho11 : rho12 = 1 : 2 : 3 -> TI = 6 * rho8a; alfa siempre (1,5 y 3; rho12 >= 0,15)
                r = t / 6.0
                poner(b, f0 + i, c0 + j, (r, 2 * r, 3 * r))


def test_cadena_diagonal_es_un_solo_cumulo_y_se_recorta():
    b = escena(14, 14)
    tis = list(np.linspace(0.9, 2.7, 10))
    for k in range(10):
        r = tis[k] / 6.0
        poner(b, 2 + k, 2 + k, (r, 2 * r, 3 * r))
    res = da.ejecutar(*b)
    assert res.alerta_paso1.sum() == 10
    assert res.n_cumulos_paso2 == 1
    assert res.caliente.sum() < 10


def test_cadena_halo_recortado_y_cumulo_chico_intacto():
    b = escena(30, 30)
    # Cúmulo grande: 4 x 8 = 32 píxeles, 12 de halo frío y 20 de núcleo
    halo = list(np.linspace(0.90, 1.12, 12))
    nucleo = list(np.linspace(2.0, 2.95, 20))
    bloque_alfa(b, 3, 3, 4, 8, ti_por_pixel=halo + nucleo)
    # Cúmulo chico: 3 x 3 = 9 píxeles con TI muy variado
    bloque_alfa(b, 20, 20, 3, 3, ti_por_pixel=list(np.linspace(0.6, 3.0, 9)))
    res = da.ejecutar(*b)
    assert res.alerta_paso1.sum() == 41
    assert res.n_cumulos_paso2 == 2
    assert res.caliente[20:23, 20:23].sum() == 9
    assert res.caliente[3:7, 3:11].sum() == 20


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
