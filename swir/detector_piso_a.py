# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/detector_piso_a.py · SDA: VRP Chile (clon MIROVA), capa SWIR · ID: VRP-CL
# Objetivo      : Decidir qué píxeles de 20 m (Sentinel-2 MSI) o 30 m (Landsat OLI) de una escena diurna están
#                 contaminados por una fuente caliente (lava, domo, fumarola muy caliente) en la caja de 10 km
#                 de cada volcán. Es el «piso A» de la capa SWIR: réplica del algoritmo que MIROVA publica como
#                 su capa OLI/MSI, para que el operador lo vea en la misma plataforma que el VRP de MODIS y VIIRS.
#                 No corre solo: lo llama el flujo diario de la capa SWIR (swir-diario.yml).
# Lógica        : (1) cuatro pruebas espectrales sobre la reflectancia de techo de atmósfera de tres bandas
#                 (alfa, beta, S y gamma, Ec. 1 a 4); (2) índice térmico TI = rho8a + rho11 + rho12 (Ec. 5) y
#                 agrupación de los alertados en cúmulos conexos; (3) los cúmulos de hasta 9 píxeles se quedan
#                 enteros; en los mayores se corta la cola fría (halo, difracción, borroneo) con un umbral de TI
#                 propio del cúmulo (Ec. 6 y 7).
# Modelo/método : Reglas físicas determinísticas, sin ML (punto 5.5 Res. 372). Port del texto publicado (no hay
#                 código público del grupo para este algoritmo): Massimetti, Coppola, Laiolo, Valade, Cigolini y
#                 Ripepe 2020, Remote Sensing 12:820, DOI 10.3390/rs12050820, §2.3 (p. 5 a 10, Figura 3 de la p. 6).
# Datos entrada : Reflectancia TOA de S2 B8A, B11 y B12 (o Landsat B5, B6 y B7) ya recortada por el lector
#                 (EscenaRecortada, de los lectores de swir/) y su máscara de dato válido. SIN datos personales.
# Variables     : umbrales de las Ec. 1 a 4 (tabla UMBRALES, tal cual el paper); corte de 9 píxeles; TImean,
#                 TI30% y TIflex de cada cúmulo. Salidas: n_pix_alerta (equivale a NPixHot de MIROVA y a S2Pix
#                 de MOUNTS), área caliente, suma y máximo de TI, centroide y distancia al cráter.
# Limitaciones  : El paper no fija varios detalles (ver DECISIONES_PROPIAS abajo); cada uno está declarado y los
#                 que admiten otra lectura (vecindad de gamma, conectividad, normal y medida de TIflex) quedan
#                 como parámetro apagado.
#                 Umbrales calibrados por los autores en S2; en Landsat se aplican igual (el paper dice que el
#                 algoritmo es exportable a OLI y la tesis de Massimetti, cap. 3, lo aplica a rho5, rho6 y rho7),
#                 sin medición propia aún. Nubes muy reflectantes, salares y nieve pueden alertar (negativos
#                 limpios pendientes en la validación, DISENO.md §7). No es el VRP de MIROVA: no da MW.
# Refs/datos    : Massimetti et al. 2020 (documentacion/remotesensing-12-00820-v4.pdf, local y fuera de git;
#                 ecuaciones leídas en la imagen de la página, regla A95); tesis de Massimetti, cap. 2 y 3.
#                 Validación contra MOUNTS (S2Pix) y MIROVA (NPixHot): pendiente.
# ════════════════════════════════════════════════════════════════════
"""Detector piso A de la capa SWIR: réplica del algoritmo de Massimetti et al. 2020.

Funciones por paso, sin entrada ni salida de archivos:

- ``paso1(nir, swir1, swir2, valido=None)``: Ec. 1 a 4, devuelve ``(alerta, etiqueta)``; ``etiqueta`` lleva un bit
  por prueba cumplida (``BIT_ALFA``, ``BIT_BETA``, ``BIT_S``, ``BIT_GAMMA``).
- ``indice_termico(nir, swir1, swir2)``: Ec. 5.
- ``cumulos(alerta, conectividad=8)``: paso 2.
- ``paso3(ti, etiquetas, n)``: corte de 9 píxeles y Ec. 6 y 7.
- ``ejecutar(nir, swir1, swir2, valido=None)``: los tres pasos; expone la máscara final ``caliente``, que el piso B
  usa como máscara de partida.
- ``detectar(esc, lat_crater=None, lon_crater=None)``: arma el bloque ``piso_a`` del esquema ``swir-escenas-v1``
  (DISENO.md §4). Devuelve ``None`` si la escena no tiene dato y un bloque con ``n_pix_alerta: 0`` si se procesó y
  no hubo alerta (regla A7: «sin dato» no es «cero»).

DECISIONES_PROPIAS (el paper no las fija; las revisa Nicolás):

D-A1. Vecindad de gamma (Ec. 4, «surrounded by alpha or beta»). Por defecto, un candidato gamma alerta sólo si sus
      8 vecinos cumplen alfa o beta (lectura literal de «rodeado», p. 7: «placed into an area surrounded by alpha
      and beta»). Un vecino fuera de la caja o sin dato válido no es alfa ni beta. Lectura alternativa, apagada:
      ``gamma_rodeo="alguno"`` (basta un vecino alfa o beta, la idea de «adyacente» de los detectores de incendios
      de los que desciende Hotmap). Una tercera lectura, un grupo de varios candidatos gamma encerrado por alfa o
      beta, no está implementada.
D-A2. Conectividad de los cúmulos (§2.3.2, «each connected component in the binary image»): 8 vecinos, que es lo que
      hace por defecto bwconncomp de MATLAB en 2D, y lo que muestra la Figura 4d (un núcleo beta con sus 8 alfa,
      esquinas incluidas, en una sola caja). Alternativa apagada: ``conectividad=4``.
D-A3. TIflex («the TI value exhibiting the largest difference between the observed and the theoretical normal
      distribution», p. 8). El texto no dice qué normal ni si la diferencia lleva signo; se decidió con las dos
      figuras del paper, digitalizadas en S216 (D:/vrp-trabajo/temporales/s216-swir/pisoa/digitaliza_fig6a.py y
      digitaliza_fig5a.py; error de lectura de unos 5 px, unas 0,012 de TI y 0,01 de probabilidad cerca de p=0,1):
      - La recta «Normal Prob. Model» de las Figuras 5a y 6a es la recta de referencia de normplot de MATLAB, la que
        pasa por los cuartiles 25 y 75 de los datos, y no la normal de la media y la desviación: en la 6a la recta
        cruza p=0,25 en TI 0,615 y p=0,75 en 1,676, y los cuartiles de los 59 píxeles digitalizados son 0,615 y
        1,671; su desviación implícita es 0,786 y la muestral 0,611. Los marcadores extremos están en (i - 0,5)/59
        (0,0084 y 0,9914 leídos contra 0,0085 y 0,9915): posiciones de normplot.
      - La diferencia se toma CON SIGNO, observada menos teórica, y TIflex es el TI donde es máxima: es donde la
        cola de valores bajos (halo) deja de estar sobrerrepresentada, «where the distribution of hottest pixels in
        the cluster moves from the less hot pixels». En la 6a la mayor diferencia en valor absoluto es la cola baja
        (-0,129 en TI 0,287) y la mayor con signo +0,082 en TI 1,93, que es el TIflex = 2,0 que marca el paper
        (Ec. 7; el paper dice que en esta figura el quiebre queda «too-high»). Con la normal de media y desviación
        TIflex cae en 0,765 con cualquier signo (Ec. 6). Sólo recta de cuartiles con signo reproduce la 6a y da 41
        de 59 calientes, como el paper. La re-verificación ajustó la recta de la 6a de forma automática (centro
        1,144, cruza p=0,25 y 0,75 en 0,616 y 1,671) y cruza el 50 % lejos de TImean (1,174): no es la normal de
        la media.
      - La Figura 5a NO se reproduce en el conteo: da TIflex 0,555 bajo la media (paper 0,5, Ec. 6) y 161
        calientes de 358 contra 177 del paper (la re-verificación, con ruido de lectura, sólo cae entre 170 y 184
        en el 5 % de las corridas).
      - Alternativas apagadas: ``medida_flex="absoluta"`` y ``normal_flex="media_sd"`` (la lectura del primer
        borrador de este PR). Las posiciones (i - 0,5)/n contra i/n no cambian el máximo con signo (es un
        desplazamiento constante).
      - Rango intercuartil 0 (más de la mitad de los TI iguales, todos no): la recta es un escalón en la mediana
        (límite de la normal con desviación 0, como da MATLAB al dividir por 0); en los TI iguales a ella la
        diferencia no está definida y no se consideran. En un empate de la diferencia máxima, el menor TI.
      - Hipótesis de intervalos, apagada (``paso_flex=None``): el eje de las figuras dice «Thermal Index (in
        Bins)» y los dos TIflex marcados son múltiplos de 0,5 (0,5 y 2,0). Llevando el quiebre al múltiplo de 0,5
        más cercano, la 5a da 177 de 358, exacto como el paper, y la 6a queda en 2,0 con Ec. 7 y 41 de 59. Son sólo
        dos casos y el paper no dice cómo agrupa (podría agrupar los TI antes de buscar el quiebre y no redondear
        el quiebre): queda como parámetro ``paso_flex=0.5`` para medirlo contra MOUNTS y MIROVA, no encendido.
D-A4. TI30% con la definición de prctile de MATLAB (posiciones 100(i - 0,5)/n, interpolación lineal, extremos fijos).
D-A5. Comparaciones del paso 3 estrictas, como dice la Figura 3: se quedan los TI > TIthresh. Con TIflex == TImean
      (la Figura 3 sólo trae < y >) se usa la Ec. 7 (TI30%, la salida «conservadora y fija» del texto).
D-A6. Cúmulo de más de 9 píxeles con todos los TI iguales (por ejemplo saturados): no hay distribución que analizar y
      con el corte estricto se perdería entero; se queda entero (``ecuacion`` = «sin_dispersion»). Se comprueba con
      máximo == mínimo, no con la desviación: np.full(12, 0.1).std(ddof=1) da 1,4e-17 (hallazgo H2 del verificador).
D-A7. Dato no válido: un píxel con alguna de las tres bandas no finita, o fuera de ``valido``, nunca alerta. Sin esta
      regla, una banda NaN podía disparar S (la Ec. 3 sólo mira dos bandas por rama).
D-A8. Razones de la Ec. 1 y 2 calculadas tal cual (división en float64, aritmética IEEE como en MATLAB): un
      denominador 0 con numerador positivo da infinito y pasa la razón; un denominador negativo (posible en S2 L1C
      con el desfase de -1000 sobre superficies muy oscuras) da una razón negativa y no pasa.
D-A9. Landsat: mismos umbrales sobre rho5, rho6 y rho7 (tesis de Massimetti, cap. 3, Ec. 3) y sin remuestrear a 20 m;
      el corte de 9 píxeles se aplica en píxeles nativos de 30 m.
D-A10. Salidas: ``n_cumulos`` cuenta los cúmulos del paso 2 que conservan al menos un píxel; ``area_caliente_m2`` =
      n_pix_alerta x pixel_m^2 (la «Hot Area» de la tesis, cap. 3); ``ti_suma`` suma el TI de los píxeles
      calientes; el centroide es la media simple (sin pesos) de los centros de los píxeles calientes; la distancia
      al cráter es la de círculo máximo sobre una esfera de 6371,0088 km. ``ti_max`` y el centroide son ``None``
      cuando no hay píxeles calientes.
D-A11. Las máscaras ``saturado_*`` del lector no entran al detector: el paper trata la saturación por la prueba S
      sobre la reflectancia, no con una máscara.
D-A12. Cobertura parcial: ``detectar`` devuelve None sólo si ningún píxel de la caja tiene las tres bandas finitas y
      es válido. Con al menos uno, la escena se procesa y un 0 es «cero sobre los píxeles con dato»: una escena con
      el 99 % sin dato puede dar 0. El paper no fija un umbral de cobertura y aquí no se inventa: el flujo guarda
      ``calidad.pix_validos`` y ``pix_total`` en cada registro para que la página muestre la cobertura junto al cero.

Hallazgo al portar (S216): para rho8a >= 0, el umbral rho8a >= 0,5 de la Ec. 4 no cambia ninguna alerta. Todo píxel
con rho12 >= 1, rho11 >= 1 y 0 < rho8a < 0,5 ya cumple beta (rho11/rho8a > 2, rho11 >= 0,5, rho12 >= 0,5); el umbral
sólo decide la etiqueta gamma. Con rho8a <= 0 (posible en S2 L1C) beta no se cumple y el umbral sí filtra.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage
from scipy.special import ndtr, ndtri

METODO = "massimetti2020"
VERSION = 1

# POR QUÉ: los umbrales van tal cual el paper (regla A5, valores oficiales). Massimetti et al. 2020, §2.3.1, p. 7:
#   Ec. 1  alfa  = (rho12/rho11 >= 1.4) & (rho12/rho8a >= 1.2) & (rho12 >= 0.15)
#   Ec. 2  beta  = (rho11/rho8a >= 2) & (rho11 >= 0.5) & (rho12 >= 0.5)
#   Ec. 3  S     = [(rho12 >= 1.2) & (rho8a <= 1)] or [(rho11 >= 1.5) & (rho8a >= 1)]
#   Ec. 4  gamma = (rho12 >= 1) & (rho11 >= 1) & (rho8a >= 0.5) & (rodeado por alfa o beta)
# Leídos en la imagen renderizada de la p. 7 (la capa de texto del PDF desarma las fracciones).
UMBRALES = {
    "alfa_r12_11": 1.4, "alfa_r12_8a": 1.2, "alfa_rho12": 0.15,
    "beta_r11_8a": 2.0, "beta_rho11": 0.5, "beta_rho12": 0.5,
    "s1_rho12": 1.2, "s1_rho8a_max": 1.0, "s2_rho11": 1.5, "s2_rho8a": 1.0,
    "gamma_rho12": 1.0, "gamma_rho11": 1.0, "gamma_rho8a": 0.5,
}
# POR QUÉ: §2.3.3, p. 8: los cúmulos de 9 píxeles o menos (una caja de 3 x 3) se quedan enteros, sin mirar su TI:
# así no se pierden las anomalías chicas (grietas desgasificando, el inicio de una fase), como las fumarolas del
# domo del Chaitén de la Figura 4a.
MAX_PIX_SIN_ANALISIS = 9
PERCENTIL_EC7 = 30.0
MAX_PIXELES_SALIDA = 200  # DISENO.md §4
RADIO_TIERRA_KM = 6371.0088

BIT_ALFA, BIT_BETA, BIT_S, BIT_GAMMA = 1, 2, 4, 8
# POR QUÉ este orden: en las Figuras 4 y 5 un píxel beta se pinta como beta aunque también sea alfa; la etiqueta de
# texto de cada píxel publicado sigue la prueba más fuerte.
_ORDEN_TEXTO = ((BIT_BETA, "beta"), (BIT_ALFA, "alfa"), (BIT_S, "s"), (BIT_GAMMA, "gamma"))

_VECINDAD_8 = np.ones((3, 3), bool)
_VECINDAD_4 = ndimage.generate_binary_structure(2, 1)


def etiqueta_texto(bits: int) -> str:
    """Nombre de la prueba más fuerte que cumplió el píxel ('beta', 'alfa', 's', 'gamma'), o '' si ninguna."""
    for bit, nombre in _ORDEN_TEXTO:
        if bits & bit:
            return nombre
    return ""


def _como_float64(*bandas):
    # POR QUÉ: el lector entrega float32; comparar en float64 evita que el redondeo de la conversión mueva un píxel
    # de lado de un umbral distinto según el tipo con que llegó.
    return [np.asarray(b, dtype=np.float64) for b in bandas]


def paso1(nir, swir1, swir2, valido=None, *, gamma_rodeo: str = "todos"):
    """Paso 1 (§2.3.1, Ec. 1 a 4): pruebas espectrales sobre la reflectancia TOA.

    nir = rho8a (S2 B8A; Landsat B5), swir1 = rho11 (B11; B6), swir2 = rho12 (B12; B7).
    Devuelve ``(alerta, etiqueta)``: ``alerta`` es la matriz ALERT del paper (bool) y ``etiqueta`` (uint8) lleva un
    bit por prueba cumplida. ``gamma_rodeo``: "todos" (por defecto, D-A1) o "alguno" (lectura alternativa apagada).
    """
    if gamma_rodeo not in ("todos", "alguno"):
        raise ValueError(f"gamma_rodeo debe ser 'todos' o 'alguno', no {gamma_rodeo!r}")
    r8a, r11, r12 = _como_float64(nir, swir1, swir2)
    if not (r8a.shape == r11.shape == r12.shape):
        raise ValueError("las tres bandas deben tener la misma forma")

    # POR QUÉ (D-A7): un píxel sin las tres bandas finitas, o fuera del dato válido del lector, no puede alertar;
    # si no, una banda NaN deja pasar la prueba S, que mira sólo dos bandas por rama.
    ok = np.isfinite(r8a) & np.isfinite(r11) & np.isfinite(r12)
    if valido is not None:
        ok &= np.asarray(valido, dtype=bool)

    u = UMBRALES
    with np.errstate(divide="ignore", invalid="ignore"):
        # POR QUÉ (D-A8): las razones se calculan como las escribe el paper, sin reordenar la desigualdad.
        r12_11 = r12 / r11
        r12_8a = r12 / r8a
        r11_8a = r11 / r8a
        # Ec. 1: píxel «tibio»: rho12 claramente sobre rho11 y rho8a, con un mínimo en rho12.
        alfa = (r12_11 >= u["alfa_r12_11"]) & (r12_8a >= u["alfa_r12_8a"]) & (r12 >= u["alfa_rho12"]) & ok
        # Ec. 2: píxel «caliente»: rho11 el doble de rho8a, con mínimos en rho11 y rho12.
        beta = (r11_8a >= u["beta_r11_8a"]) & (r11 >= u["beta_rho11"]) & (r12 >= u["beta_rho12"]) & ok
    # Ec. 3: valores de saturación de rho12 y rho11, que dañan las razones de alfa y beta.
    s = (((r12 >= u["s1_rho12"]) & (r8a <= u["s1_rho8a_max"]))
         | ((r11 >= u["s2_rho11"]) & (r8a >= u["s2_rho8a"]))) & ok
    # Ec. 4: píxel muy reflectante en el interior de un cuerpo muy caliente (colada grande, lago de lava), que
    # alfa y beta pierden; sólo cuenta si alfa o beta lo rodean.
    gamma_espectral = (r12 >= u["gamma_rho12"]) & (r11 >= u["gamma_rho11"]) & (r8a >= u["gamma_rho8a"]) & ok
    ab = alfa | beta
    # POR QUÉ: los vecinos fuera de la caja cuentan como «no alfa ni beta» (cval=0): un candidato en el borde no se
    # sabe rodeado.
    n_vecinos_ab = ndimage.convolve(ab.astype(np.int16), np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], np.int16),
                                    mode="constant", cval=0)
    if gamma_rodeo == "todos":
        rodeado = n_vecinos_ab == 8
    else:
        rodeado = n_vecinos_ab >= 1
    gamma = gamma_espectral & rodeado

    etiqueta = (alfa * BIT_ALFA + beta * BIT_BETA + s * BIT_S + gamma * BIT_GAMMA).astype(np.uint8)
    alerta = etiqueta > 0
    return alerta, etiqueta


def indice_termico(nir, swir1, swir2):
    """Ec. 5 (§2.3.2, p. 7): TI = rho8a + rho11 + rho12, proxy de la temperatura integrada del píxel."""
    r8a, r11, r12 = _como_float64(nir, swir1, swir2)
    return r8a + r11 + r12


def cumulos(alerta, conectividad: int = 8):
    """Paso 2 (§2.3.2): cada componente conexa de ALERT es un cúmulo. Devuelve ``(etiquetas, n)``; 0 = fondo.

    ``conectividad`` 8 por defecto (D-A2); 4 es la alternativa apagada.
    """
    if conectividad == 8:
        estructura = _VECINDAD_8
    elif conectividad == 4:
        estructura = _VECINDAD_4
    else:
        raise ValueError("conectividad debe ser 8 o 4")
    etiquetas, n = ndimage.label(np.asarray(alerta, dtype=bool), structure=estructura)
    return etiquetas, int(n)


def percentil_matlab(valores, p: float) -> float:
    """Percentil con la definición de prctile de MATLAB (D-A4)."""
    # POR QUÉ: el paper no define cómo calcula el percentil; MIROVA corre en MATLAB y su prctile usa las posiciones
    # 100(i - 0,5)/n con interpolación lineal, que difiere del percentil por defecto de numpy en muestras chicas.
    x = np.sort(np.asarray(valores, dtype=np.float64).ravel())
    n = x.size
    if n == 0:
        raise ValueError("sin valores")
    pos = p / 100.0 * n + 0.5  # índice base 1
    if pos <= 1:
        return float(x[0])
    if pos >= n:
        return float(x[-1])
    i = int(math.floor(pos))
    return float(x[i - 1] + (pos - i) * (x[i] - x[i - 1]))


_Z75_MENOS_Z25 = float(ndtri(0.75) - ndtri(0.25))


def recta_normplot(valores, *, normal: str = "cuartiles"):
    """Centro y desviación de la normal teórica contra la que se mide TIflex (D-A3).

    "cuartiles": la recta de referencia de normplot, que pasa por (Q1, 0,25) y (Q3, 0,75) con Q del prctile de
    MATLAB; "media_sd" (apagada): media y desviación muestral.
    """
    if normal not in ("cuartiles", "media_sd"):
        raise ValueError("normal debe ser 'cuartiles' o 'media_sd'")
    x = np.asarray(valores, dtype=np.float64).ravel()
    if normal == "cuartiles":
        # POR QUÉ: es la recta que el paper dibuja como «Normal Prob. Model» (D-A3, Figura 6a).
        q1, q3 = percentil_matlab(x, 25.0), percentil_matlab(x, 75.0)
        return 0.5 * (q1 + q3), (q3 - q1) / _Z75_MENOS_Z25
    return float(x.mean()), float(x.std(ddof=1))


def ti_flex(valores, *, normal: str = "cuartiles", medida: str = "con_signo") -> float:
    """TIflex (§2.3.3, p. 8; D-A3): el TI donde la distribución observada más se aparta de la normal teórica.

    ``normal``: "cuartiles" (recta de normplot por los cuartiles 25 y 75, por defecto) o "media_sd" (apagada).
    ``medida``: "con_signo" (observada menos teórica, por defecto) o "absoluta" (apagada). Requiere TI no todos
    iguales.
    """
    if medida not in ("con_signo", "absoluta"):
        raise ValueError("medida debe ser 'con_signo' o 'absoluta'")
    x = np.sort(np.asarray(valores, dtype=np.float64).ravel())
    n = x.size
    # POR QUÉ: la probabilidad observada en las posiciones de normplot, las mismas en que el paper dibuja cada píxel.
    p_obs = (np.arange(1, n + 1) - 0.5) / n
    mu, sd = recta_normplot(x, normal=normal)
    with np.errstate(divide="ignore", invalid="ignore"):
        # Con sd = 0 la normal es un escalón en mu; en x == mu la división da NaN y ese punto no se considera.
        p_teo = ndtr((x - mu) / sd)
    dif = p_obs - p_teo
    if medida == "absoluta":
        dif = np.abs(dif)
    # POR QUÉ: con signo, el máximo marca dónde termina la cola fría sobrerrepresentada (el halo); nanargmax toma el
    # primer máximo, el de menor TI.
    return float(x[int(np.nanargmax(dif))])


def paso3(ti, etiquetas, n: int, *, normal_flex: str = "cuartiles", medida_flex: str = "con_signo",
          paso_flex: float | None = None):
    """Paso 3 (§2.3.3, Ec. 6 y 7, Figura 3): análisis espacial y estadístico de cada cúmulo.

    Devuelve ``(caliente, info)``: ``caliente`` es la máscara final (bool) e ``info`` una lista, en el orden de las
    etiquetas 1..n, con ``n_pix``, ``n_caliente``, ``ecuacion`` (None, "6", "7" o "sin_dispersion"), ``ti_mean``,
    ``ti30``, ``ti_flex`` y ``ti_umbral``.
    """
    ti = np.asarray(ti, dtype=np.float64)
    etiquetas = np.asarray(etiquetas)
    caliente = np.zeros(etiquetas.shape, dtype=bool)
    info = []
    if n == 0:
        return caliente, info
    indices = ndimage.value_indices(etiquetas, ignore_value=0) if hasattr(ndimage, "value_indices") else None
    for k in range(1, n + 1):
        sel = indices[k] if indices is not None else np.nonzero(etiquetas == k)
        valores = ti[sel]
        npx = int(valores.size)
        registro = {"n_pix": npx, "n_caliente": npx, "ecuacion": None,
                    "ti_mean": None, "ti30": None, "ti_flex": None, "ti_umbral": None}
        if npx <= MAX_PIX_SIN_ANALISIS:
            # POR QUÉ: cúmulo chico, sin efecto de halo según el paper: se queda entero sin mirar su TI.
            caliente[sel] = True
            info.append(registro)
            continue
        media = float(valores.mean())
        registro["ti_mean"] = media
        registro["ti30"] = percentil_matlab(valores, PERCENTIL_EC7)
        if valores.max() == valores.min():
            # POR QUÉ (D-A6): sin dispersión no hay cola fría que cortar; el corte estricto lo borraría entero. La
            # comparación es exacta: la desviación de valores iguales puede salir 1e-17 por redondeo.
            registro["ecuacion"] = "sin_dispersion"
            caliente[sel] = True
            info.append(registro)
            continue
        flex = ti_flex(valores, normal=normal_flex, medida=medida_flex)
        if paso_flex is not None:
            # POR QUÉ (D-A3, apagado): hipótesis de que MIROVA da el quiebre en intervalos («in Bins»); lleva TIflex
            # al múltiplo de paso_flex más cercano.
            flex = float(np.floor(flex / paso_flex + 0.5) * paso_flex)
        registro["ti_flex"] = flex
        # POR QUÉ: Ec. 6, si el quiebre está bajo la media, separa la cola fría (halo) del núcleo; Ec. 7, si el
        # quiebre está sobre la media, marca la cola alta y no sirve para cortar el halo: el paper usa entonces el
        # percentil 30, «solución conservadora y fija» (p. 10). Empate: Ec. 7 (D-A5).
        if flex < media:
            registro["ecuacion"], umbral = "6", flex
        else:
            registro["ecuacion"], umbral = "7", registro["ti30"]
        registro["ti_umbral"] = umbral
        # POR QUÉ: la Figura 3 dice «Pixel Hot > TI_FLEX» y «Pixel Hot > 30%»: estricto (D-A5).
        quedan = valores > umbral
        filas, cols = sel
        caliente[filas[quedan], cols[quedan]] = True
        registro["n_caliente"] = int(quedan.sum())
        info.append(registro)
    return caliente, info


@dataclass
class ResultadoPisoA:
    """Resultado completo de los tres pasos sobre una escena (en memoria; no se publica tal cual)."""
    alerta_paso1: np.ndarray
    etiqueta: np.ndarray
    ti: np.ndarray
    cumulos_paso2: np.ndarray
    n_cumulos_paso2: int
    caliente: np.ndarray
    info_cumulos: list = field(default_factory=list)


def ejecutar(nir, swir1, swir2, valido=None, *, gamma_rodeo: str = "todos", conectividad: int = 8,
             normal_flex: str = "cuartiles", medida_flex: str = "con_signo",
             paso_flex: float | None = None) -> ResultadoPisoA:
    """Pasos 1, 2 y 3 sobre matrices. ``caliente`` es la máscara de píxeles que publica el piso A."""
    alerta, etiqueta = paso1(nir, swir1, swir2, valido, gamma_rodeo=gamma_rodeo)
    ti = indice_termico(nir, swir1, swir2)
    # POR QUÉ: el paper calcula el TI sólo en los alertados; fuera de ellos no se usa y se deja NaN para que nadie
    # lo lea como dato.
    ti = np.where(alerta, ti, np.nan)
    et, n = cumulos(alerta, conectividad)
    caliente, info = paso3(ti, et, n, normal_flex=normal_flex, medida_flex=medida_flex, paso_flex=paso_flex)
    return ResultadoPisoA(alerta, etiqueta, ti, et, n, caliente, info)


def _sig(x, cifras: int = 6):
    """Redondea a ``cifras`` cifras significativas (DISENO.md §4); None queda None."""
    if x is None:
        return None
    x = float(x)
    if x == 0 or not math.isfinite(x):
        return x
    return round(x, cifras - 1 - int(math.floor(math.log10(abs(x)))))


def _distancia_km(lat1, lon1, lat2, lon2) -> float:
    # POR QUÉ: círculo máximo (haversine); a escala de 10 km el error contra el elipsoide es despreciable para
    # decir si el calor está en el cráter.
    f1, f2 = math.radians(lat1), math.radians(lat2)
    df = f2 - f1
    dl = math.radians(lon2 - lon1)
    a = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * RADIO_TIERRA_KM * math.asin(min(1.0, math.sqrt(a)))


def detectar(esc, lat_crater=None, lon_crater=None, *, gamma_rodeo: str = "todos", conectividad: int = 8,
             normal_flex: str = "cuartiles", medida_flex: str = "con_signo", paso_flex: float | None = None):
    """Bloque ``piso_a`` del esquema ``swir-escenas-v1`` (DISENO.md §4) para una EscenaRecortada.

    ``esc`` necesita ``nir``, ``swir1``, ``swir2``, ``valido``, ``pixel_m`` y ``pixel_a_latlon(fila, col)``.
    ``lat_crater`` y ``lon_crater``: punto contra el que se mide ``dist_crater_km`` (None si no se pasa).
    Devuelve None si la escena no tiene ningún píxel con dato (A7: sin dato no es cero); con cobertura parcial,
    procesa los píxeles con dato (D-A12).
    """
    r8a, r11, r12 = _como_float64(esc.nir, esc.swir1, esc.swir2)
    valido = getattr(esc, "valido", None)
    con_dato = np.isfinite(r8a) & np.isfinite(r11) & np.isfinite(r12)
    if valido is not None:
        con_dato &= np.asarray(valido, dtype=bool)
    if not con_dato.any():
        return None

    res = ejecutar(r8a, r11, r12, valido, gamma_rodeo=gamma_rodeo, conectividad=conectividad,
                   normal_flex=normal_flex, medida_flex=medida_flex, paso_flex=paso_flex)
    filas, cols = np.nonzero(res.caliente)
    n_alerta = int(filas.size)
    n_cumulos = int(np.unique(res.cumulos_paso2[res.caliente]).size) if n_alerta else 0
    pixel_m = float(esc.pixel_m)

    bloque = {
        "metodo": METODO, "version": VERSION,
        "n_pix_paso1": int(res.alerta_paso1.sum()),
        "n_pix_alerta": n_alerta,
        "n_cumulos": n_cumulos,
        "area_caliente_m2": _sig(n_alerta * pixel_m * pixel_m),
        "ti_suma": 0.0, "ti_max": None,
        "centroide_lat": None, "centroide_lon": None, "dist_crater_km": None,
        "pixeles": [],
    }
    if n_alerta == 0:
        return bloque

    tis = res.ti[filas, cols]
    bloque["ti_suma"] = _sig(float(tis.sum()))
    bloque["ti_max"] = _sig(float(tis.max()))
    # POR QUÉ (D-A10): centroide geométrico de los píxeles calientes; el TI no pesa.
    lat_c, lon_c = esc.pixel_a_latlon(float(filas.mean()), float(cols.mean()))
    bloque["centroide_lat"], bloque["centroide_lon"] = _sig(lat_c), _sig(lon_c)
    if lat_crater is not None and lon_crater is not None:
        bloque["dist_crater_km"] = _sig(_distancia_km(lat_c, lon_c, float(lat_crater), float(lon_crater)))

    # POR QUÉ: hasta 200 píxeles por escena, los de mayor TI primero, para el mapa de la página (DISENO.md §4).
    orden = np.argsort(-tis, kind="stable")[:MAX_PIXELES_SALIDA]
    pixeles = []
    for i in orden:
        f, c = int(filas[i]), int(cols[i])
        lat, lon = esc.pixel_a_latlon(f, c)
        pixeles.append([_sig(lat), _sig(lon), _sig(float(tis[i])), etiqueta_texto(int(res.etiqueta[f, c]))])
    bloque["pixeles"] = pixeles
    return bloque
