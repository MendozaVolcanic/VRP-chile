"""Pruebas del piso B de la capa SWIR (S216): método de Layana et al. 2020 adaptado, EXPERIMENTAL, no es MIROVA.

Layana S., Aguilera F., Rojo G. et al. (2020). Volcanic Anomalies Monitoring System (VOLCANOMS), a Low-Cost
Volcanic Monitoring System Based on Landsat Images. Remote Sensing 12(10):1589, DOI 10.3390/rs12101589.

Cada número esperado se calcula a mano aquí mismo (o se cita de dónde sale): las pruebas no llaman al detector para
fabricar su propia respuesta.
"""

import math
from types import SimpleNamespace

import numpy as np
import pytest

from swir import detector_piso_b as pb

# K1 y K2 de la banda 10 de un MTL real de Landsat 8 Colección 2:
# LC08_L1GT_119158_20260909_20260915_02_T2 (proyecto hermano Chillan-Landsat-Termico, datos_noche/.../MTL.txt,
# líneas 263 y 264: K1_CONSTANT_BAND_10 = 774.8853, K2_CONSTANT_BAND_10 = 1321.0789).
K1_L8_B10 = 774.8853
K2_L8_B10 = 1321.0789
EPS, TAU, UP = 0.82, 0.97, 0.19     # valores por defecto de VIPS (S1); el 0,29 de §2.5 ya no se resta (S221)


# ---------------------------------------------------------------------------------------------------------------
# Escena sintética
# ---------------------------------------------------------------------------------------------------------------

def _escena(nir, swir1, swir2, *, tir=None, plataforma="Landsat-8", pixel_m=30.0, sat=None, nube="ninguna",
            valido=None, meta=None):
    forma = nir.shape
    falso = np.zeros(forma, dtype=bool)
    sat = sat if sat is not None else {}
    if meta is None:
        meta = {"K1": K1_L8_B10, "K2": K2_L8_B10} if tir is not None else {}
    if isinstance(nube, str):
        nube = falso.copy()                       # máscara de nube presente y vacía
    return SimpleNamespace(
        id_escena="sintetica", plataforma=plataforma, sensor="OLI" if "Landsat" in plataforma else "MSI",
        pixel_m=pixel_m,
        # La reflectancia no la usa el piso B; se pone algo finito para que no estorbe.
        nir=np.full(forma, 0.2, dtype=np.float32), swir1=np.full(forma, 0.2, dtype=np.float32),
        swir2=np.full(forma, 0.2, dtype=np.float32),
        rad_nir=nir, rad_swir1=swir1, rad_swir2=swir2,
        tir_rad=tir, tir_tb_k=None,
        saturado_nir=sat.get("nir", falso.copy()), saturado_swir1=sat.get("swir1", falso.copy()),
        saturado_swir2=sat.get("swir2", falso.copy()),
        nube=nube, valido=valido if valido is not None else ~falso, meta=meta,
    )


def _fondo_alterno(forma, centro, delta):
    """Matriz con valores centro - delta y centro + delta alternados en damero: media centro, desvío delta."""
    filas, cols = np.indices(forma)
    signo = np.where((filas + cols) % 2 == 0, -1.0, 1.0)
    return centro + delta * signo


def _escena_umbral():
    """6 x 6 = 36 píxeles. NIR constante 1 en toda la caja (así el cociente SWIR/NIR es el propio SWIR, exacto).

    Fondo SWIR1 en damero de 19 y 21: la mediana de los cocientes es 20 (17 y 17 valores), el residuo de la Ec. 8
    en el fondo es -1 o +1, media 0, desvío poblacional 1, y el umbral de la Ec. 10 vale 0 + 3 x 1 = 3, todo exacto
    en coma flotante. SWIR2 igual con 9 y 11 (cociente mediano 10, umbral 3).
    Los dos candidatos están en (0, 0) y (0, 1), una casilla de cada color, para que el fondo siga equilibrado.
    Candidato A: exceso 3,001 en SWIR1 y 3,002 en SWIR2 (sobre el umbral; SWIR2 mayor que SWIR1, como pide Planck).
    Candidato B: 2,999 y 2,9995 (bajo el umbral).
    """
    forma = (6, 6)
    nir = np.full(forma, 1.0)
    swir1 = _fondo_alterno(forma, 20.0, 1.0)
    swir2 = _fondo_alterno(forma, 10.0, 1.0)
    cand = np.zeros(forma, dtype=bool)
    cand[0, 0] = cand[0, 1] = True
    swir1[0, 0], swir1[0, 1] = 23.001, 22.999
    swir2[0, 0], swir2[0, 1] = 13.002, 12.9995
    return nir, swir1, swir2, cand


def _tir_desde_termica(r_term, off=0.0):
    """Invierte la Ec. 32 con los valores por defecto de VIPS: L = R_term x eps x tau + U + offset.

    Sin offset por defecto: desde S221 el piso B no resta el 0,29 a la banda 10 en Colección 2 (doble corrección;
    tests/test_swir_piso_b_banda10_c2_s221.py)."""
    return r_term * EPS * TAU + UP + off


# ---------------------------------------------------------------------------------------------------------------
# Ecuaciones sueltas
# ---------------------------------------------------------------------------------------------------------------

def test_ec8_cociente_mediano_y_pixel_a_pixel_a_mano():
    # Cocientes SWIR/NIR de los no anómalos: 2/1, 4/2, 6/2 = 2, 2, 3; mediana 2 (la media sería 7/3).
    swir = np.array([2.0, 4.0, 6.0, 10.0])
    nir = np.array([1.0, 2.0, 2.0, 3.0])
    no_termico = np.array([True, True, True, False])
    r = pb.cociente_fondo(swir, nir, no_termico)
    assert r == pytest.approx(2.0)
    # Ec. 8 en el anómalo: 10 - 3 x 2 = 4.
    assert pb.pixel_a_pixel(swir, nir, r)[3] == pytest.approx(4.0)


def test_ec8_mediana_de_cocientes_y_no_cociente_de_medianas():
    # Cocientes 1/1, 6/2, 12/6 = 1, 3, 2: mediana 2. El cociente de medianas sería 6/2 = 3.
    swir = np.array([1.0, 6.0, 12.0])
    nir = np.array([1.0, 2.0, 6.0])
    assert pb.cociente_fondo(swir, nir, np.ones(3, dtype=bool)) == pytest.approx(2.0)


def test_ec8_cociente_ignora_nir_no_positivo():
    swir = np.array([2.0, 4.0, 5.0, 5.0, 5.0])
    nir = np.array([1.0, 2.0, 0.0, 0.0, 0.0])
    no_termico = np.ones(5, dtype=bool)
    # Los tres últimos tienen NIR 0: no entran (división indefinida; si entraran, la mediana sería infinita).
    # Mediana de 2 y 2 = 2.
    assert pb.cociente_fondo(swir, nir, no_termico) == pytest.approx(2.0)


def test_ec8_un_pixel_de_sombra_no_mueve_el_cociente():
    # H3 del verificador: un píxel de fondo con NIR casi nulo tiene cociente enorme; con la media movía la radiancia
    # de un foco un 20 %. Con la mediana, 9 cocientes de 2 y uno de 1000 dan 2.
    swir = np.array([2.0] * 9 + [3.0])
    nir = np.array([1.0] * 9 + [0.003])
    assert pb.cociente_fondo(swir, nir, np.ones(10, dtype=bool)) == pytest.approx(2.0)


def test_ec10_umbral_mu_mas_3_sigma_a_mano():
    valores = np.array([1.0, 2.0, 3.0, 4.0, 10.0, 100.0])
    no_termico = np.array([True, True, True, True, True, False])
    umbral, mu, sigma = pb.umbral_wooster_rothery(valores, no_termico, pb.K_SWIR)
    # Media 4 (la mediana sería 3), desvío poblacional sqrt((9+4+1+0+36)/5) = sqrt(10). El 100 es térmico y no entra.
    assert mu == pytest.approx(4.0)
    assert sigma == pytest.approx(math.sqrt(10.0))
    assert umbral == pytest.approx(4.0 + 3.0 * math.sqrt(10.0))


def test_k_de_cada_banda_es_el_del_paper():
    # Ec. 10 (SWIR, Wooster y Rothery): 3 sigma. Ec. 33 (sólo la banda TIR, Blackett): 2 sigma.
    assert pb.K_SWIR == 3
    assert pb.K_TIR == 2


def test_ec32_radiancia_tir_termica_a_mano():
    # (10 - 0,29 - 0,19) / (0,82 x 0,97) = 9,52 / 0,7954 = 11,968820...
    r = pb.radiancia_tir_termica(np.array([10.0]), upwelling=0.19, emisividad=0.82, transmisividad=0.97,
                                 offset_b10=0.29)
    assert r[0] == pytest.approx(9.52 / 0.7954)


def test_ec35_temperatura_brillo_con_k1_k2_de_mtl_real_l8():
    # T = K2 / ln(K1/L + 1) con L = 10: 1321,0789 / ln(78,488530) = 302,79470 K.
    t = pb.temperatura_brillo(np.array([10.0, -1.0, 0.0]), K1_L8_B10, K2_L8_B10)
    assert t[0] == pytest.approx(1321.0789 / math.log(774.8853 / 10.0 + 1.0))
    assert t[0] == pytest.approx(302.79470, abs=1e-4)
    # Radiancia no positiva: sin temperatura (no hay logaritmo real que la represente).
    assert np.isnan(t[1]) and np.isnan(t[2])


def test_ec36_flujo_radiativo_con_t4():
    # Ec. 36 impresa como sigma*eps*T^2*A: errata; Stefan-Boltzmann es T^4 (ver detector).
    # 5,670374419e-8 x 0,82 x 300^4 x 900 = 338963,64 W.
    q = pb.flujo_radiativo_w(np.array([300.0]), emisividad=0.82, area_m2=900.0)
    assert q[0] == pytest.approx(5.670374419e-8 * 0.82 * 300.0 ** 4 * 900.0)
    assert q[0] == pytest.approx(338963.64, rel=1e-6)


def test_nir_fuera_de_fondo_usa_3_sigma():
    # NIR de fondo 1..5: media 3, desvío sqrt(2); umbral 3 + 3 sqrt(2) = 7,243. Un térmico con NIR 6,5 queda bajo
    # 3 sigma (pero sobre 2 sigma = 5,83): no se avisa. Con NIR 7,5, sí.
    nir = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.5])
    fondo = np.array([True] * 5 + [False])
    termico = np.array([False] * 5 + [True])
    assert not pb.nir_sobre_fondo(nir, termico, fondo)
    nir[5] = 7.5
    assert pb.nir_sobre_fondo(nir, termico, fondo)


def _planck(e1, e2, mu1=0.0, mu2=0.0, t1=True, t2=True, sat1=False, sat2=False):
    a = lambda x, t=float: np.array([x], dtype=t)
    return bool(pb.marca_planck(a(e1), a(e2), mu1, mu2, a(t1, bool), a(t2, bool), a(sat1, bool), a(sat2, bool))[0])


def test_marca_planck_por_pixel():
    # Exceso sobre el fondo: SWIR1 mayor que SWIR2 marca; igual o menor, no.
    assert _planck(5.0, 4.0)
    assert not _planck(4.0, 4.0)
    assert not _planck(3.0, 12.0)
    # Basta con ser térmico en una banda (también sólo SWIR1, que es el caso del reflejo).
    assert _planck(5.0, 4.0, t1=True, t2=False)
    assert _planck(5.0, 4.0, t1=False, t2=True)
    assert not _planck(5.0, 4.0, t1=False, t2=False)
    # Cualquier banda saturada exime (su radiancia es cota inferior).
    assert not _planck(5.0, 4.0, sat1=True)
    assert not _planck(5.0, 4.0, sat2=True)
    # Sin tolerancia: 4,8 contra 4 marca. Unidades de radiancia, no de reflectancia: 10 contra 8 marca.
    assert _planck(4.8, 4.0)
    assert _planck(10.0, 8.0)
    # Exceso medido sobre la media del fondo: 5 - 2 = 3 contra 4 - 0 = 4 no marca, aunque 5 > 4.
    assert not _planck(5.0, 4.0, mu1=2.0, mu2=0.0)


# ---------------------------------------------------------------------------------------------------------------
# medir(): umbral, conjunto no térmico, salvaguardas
# ---------------------------------------------------------------------------------------------------------------

def test_medir_justo_sobre_y_justo_bajo_mu_mas_3_sigma():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    for banda, esperado in (("swir1", 3.001), ("swir2", 3.002)):
        b = res[banda]
        assert b["k"] == 3
        assert b["mu"] == pytest.approx(0.0, abs=1e-12)
        assert b["sigma"] == pytest.approx(1.0)
        assert b["n_pix"] == 1, banda          # sólo el candidato A
        assert b["radiancia_w_m2_sr_um"] == pytest.approx(esperado, rel=1e-6)
    assert "reflejo_posible" not in res["advertencias"]
    assert "descartado_planck" not in res["advertencias"]


def test_medir_exactamente_en_el_umbral_cuenta():
    # Ec. 10: «each DN >= DN_threshold» (p. 5). Exceso exacto 3 = umbral exacto 3 (todo exacto con NIR 1).
    nir, swir1, swir2, cand = _escena_umbral()
    swir1[0, 0], swir2[0, 0] = 23.0, 13.0
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["swir1"]["n_pix"] == 1
    assert res["swir2"]["n_pix"] == 1


def test_medir_exceso_cero_no_es_termico_aunque_el_fondo_no_varie():
    # Fondo con cociente idéntico en todos los píxeles: desvío 0, umbral 0. Un candidato del mismo material tiene
    # exceso 0 = umbral, pero no tiene calor: se exige exceso positivo (decisión propia, punto 5).
    forma = (5, 5)
    nir = np.full(forma, 1.0)
    swir1 = np.full(forma, 20.0)
    swir2 = np.full(forma, 10.0)
    cand = np.zeros(forma, dtype=bool)
    cand[2, 2] = True
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["swir1"]["n_pix"] == 0
    assert res["swir2"]["n_pix"] == 0


def test_medir_conjunto_no_termico_excluye_saturados_nube_e_invalidos():
    """Seis píxeles fuera de los candidatos con SWIR enorme: saturado en SWIR1, en NIR, dos en SWIR2, con nube e
    inválido. Si alguno entrara al fondo, el desvío crecería mucho y el candidato A quedaría bajo el umbral.
    Tres son de suma par (valor 19) y tres de suma impar (21): el fondo que queda tiene 14 y 14, media 20, desvío 1.
    """
    nir, swir1, swir2, cand = _escena_umbral()
    forma = nir.shape
    sat = {b: np.zeros(forma, dtype=bool) for b in ("swir1", "swir2", "nir")}
    nube = np.zeros(forma, dtype=bool)
    valido = np.ones(forma, dtype=bool)
    sat["swir1"][5, 5] = True      # par
    sat["nir"][5, 2] = True        # impar
    sat["swir2"][4, 5] = True      # impar
    sat["swir2"][4, 4] = True      # par
    nube[5, 4] = True              # impar
    valido[5, 3] = False           # par
    for (f, c) in ((5, 5), (5, 4), (5, 3), (5, 2), (4, 5), (4, 4)):
        swir1[f, c] = 500.0
        swir2[f, c] = 500.0
    res = pb.medir(_escena(nir, swir1, swir2, sat=sat, nube=nube, valido=valido), cand)
    for banda in ("swir1", "swir2"):
        assert res[banda]["mu"] == pytest.approx(0.0, abs=1e-12)
        assert res[banda]["sigma"] == pytest.approx(1.0)
        assert res[banda]["n_pix"] == 1
    assert "nube" in res["advertencias"]


def test_candidato_fuera_del_dato_valido_no_se_mide():
    nir, swir1, swir2, cand = _escena_umbral()
    valido = np.ones(nir.shape, dtype=bool)
    valido[0, 0] = False                      # el candidato A cae fuera del dato válido
    res = pb.medir(_escena(nir, swir1, swir2, valido=valido), cand)
    assert res["swir1"]["n_pix"] == 0          # se midió el candidato B (bajo el umbral)
    assert res["swir2"]["n_pix"] == 0
    assert "candidatos_sin_dato" in res["advertencias"]
    assert "sin_candidatos_piso_a" not in res["advertencias"]


def test_candidato_con_una_banda_no_finita_no_se_mide_en_ninguna():
    nir, swir1, swir2, cand = _escena_umbral()
    swir2[0, 0] = np.nan                      # SWIR1 sigue sobre el umbral, pero el píxel no está completo
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["swir1"]["n_pix"] == 0
    assert "candidatos_sin_dato" in res["advertencias"]


def test_todos_los_candidatos_sin_dato_da_null():
    # El piso A marcó, pero ningún candidato se pudo medir: sin dato (null), no cero, y no «sin candidatos».
    nir, swir1, swir2, cand = _escena_umbral()
    valido = np.ones(nir.shape, dtype=bool)
    valido[0, 0] = False
    swir1[0, 1] = np.nan
    tir = _tir_desde_termica(_fondo_alterno(nir.shape, 9.0, 1.0))
    tir[0, 1] = np.nan                         # el candidato B tampoco tiene TIR
    res = pb.medir(_escena(nir, swir1, swir2, valido=valido, tir=tir), cand)
    for banda in ("swir1", "swir2", "tir"):
        assert res[banda]["n_pix"] is None, banda
        assert res[banda]["radiancia_w_m2_sr_um"] is None, banda
    assert res["tir"]["flujo_radiativo_mw"] is None
    assert res["n_pix_dudosos_planck"] is None
    assert "candidatos_sin_dato" in res["advertencias"]
    assert "sin_candidatos_piso_a" not in res["advertencias"]


def test_candidatos_todos_fuera_de_valido_no_es_sin_candidatos():
    # El piso A sí marcó: el rótulo es «candidatos_sin_dato» y el resultado null, nunca «sin_candidatos_piso_a».
    nir, swir1, swir2, cand = _escena_umbral()
    valido = ~cand
    res = pb.medir(_escena(nir, swir1, swir2, valido=valido), cand)
    assert res["swir1"]["n_pix"] is None
    assert "candidatos_sin_dato" in res["advertencias"]
    assert "sin_candidatos_piso_a" not in res["advertencias"]


def test_tir_no_finito_en_los_candidatos_da_null():
    nir, swir1, swir2, cand = _escena_umbral()
    r_term = _fondo_alterno(nir.shape, 9.0, 1.0)
    tir = _tir_desde_termica(r_term)
    tir[0, 0] = tir[0, 1] = np.nan
    res = pb.medir(_escena(nir, swir1, swir2, tir=tir), cand)
    assert res["swir1"]["n_pix"] == 1
    assert res["tir"]["n_pix"] is None
    assert res["tir"]["flujo_radiativo_mw"] is None
    assert "candidatos_sin_dato" in res["advertencias"]


def test_candidatos_bajo_nube_se_excluyen():
    # Bajo la nube el sensor ve el techo de la nube, no el suelo (Layana 2020 p. 13 deja reportar «excessive clouds
    # over the anomaly»): el candidato A con nube no se mide y se avisa.
    nir, swir1, swir2, cand = _escena_umbral()
    nube = np.zeros(nir.shape, dtype=bool)
    nube[0, 0] = True
    tir = _tir_desde_termica(_fondo_alterno(nir.shape, 9.0, 1.0))
    tir[0, 0] = _tir_desde_termica(np.array([50.0]))[0]
    res = pb.medir(_escena(nir, swir1, swir2, nube=nube, tir=tir), cand)
    assert res["swir1"]["n_pix"] == 0          # queda el candidato B, medido y bajo el umbral
    assert res["swir2"]["n_pix"] == 0
    assert res["tir"]["n_pix"] == 0
    assert "candidatos_bajo_nube" in res["advertencias"]


def test_todos_los_candidatos_bajo_nube_da_null():
    nir, swir1, swir2, cand = _escena_umbral()
    nube = cand.copy()
    res = pb.medir(_escena(nir, swir1, swir2, nube=nube), cand)
    assert res["swir1"]["n_pix"] is None
    assert res["swir2"]["n_pix"] is None
    assert "candidatos_bajo_nube" in res["advertencias"]


def test_nube_fuera_de_los_candidatos_no_avisa_candidatos_bajo_nube():
    nir, swir1, swir2, cand = _escena_umbral()
    nube = np.zeros(nir.shape, dtype=bool)
    nube[5, 5] = nube[5, 4] = True
    res = pb.medir(_escena(nir, swir1, swir2, nube=nube), cand)
    assert "nube" in res["advertencias"]
    assert "candidatos_bajo_nube" not in res["advertencias"]


def test_sin_mascara_de_nube_se_avisa():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2, nube=None), cand)
    assert "sin_mascara_nube" in res["advertencias"]
    assert "nube" not in res["advertencias"]


def test_medir_mascara_vacia_da_cero_pixeles_aunque_haya_calor():
    nir, swir1, swir2, _ = _escena_umbral()
    swir1[3, 3] = 400.0                        # foco muy caliente, pero el piso A no marcó nada
    swir2[3, 3] = 800.0
    tir = np.full(nir.shape, 9.0)
    tir[3, 3] = 60.0
    vacia = np.zeros(nir.shape, dtype=bool)
    res = pb.medir(_escena(nir, swir1, swir2, tir=tir), vacia)
    assert res["swir1"]["n_pix"] == 0
    assert res["swir2"]["n_pix"] == 0
    assert res["swir1"]["radiancia_w_m2_sr_um"] == 0.0
    assert res["tir"]["n_pix"] == 0
    assert res["tir"]["flujo_radiativo_mw"] == 0.0
    assert res["n_pix_dudosos_planck"] == 0
    assert "sin_candidatos_piso_a" in res["advertencias"]


def test_sin_candidatos_y_sin_fondo_es_cero_no_null():
    # Sin candidatos no hacía falta fondo: se midió y no había nada (0), aunque todo el fondo esté saturado y el TIR
    # sea NaN.
    nir, swir1, swir2, _ = _escena_umbral()
    sat = {"nir": np.ones(nir.shape, dtype=bool)}
    tir = np.full(nir.shape, np.nan)
    res = pb.medir(_escena(nir, swir1, swir2, sat=sat, tir=tir), np.zeros(nir.shape, dtype=bool))
    assert res["swir1"]["n_pix"] == 0
    assert res["tir"]["n_pix"] == 0
    assert "sin_fondo" not in res["advertencias"]


def test_sin_fondo_da_null_y_no_cero():
    # A7 y contrato §4: si no se pudo medir, null, no 0. Caja entera marcada: no queda fondo.
    nir, swir1, swir2, _ = _escena_umbral()
    todo = np.ones(nir.shape, dtype=bool)
    tir = np.full(nir.shape, 9.0)
    res = pb.medir(_escena(nir, swir1, swir2, tir=tir), todo)
    for banda in ("swir1", "swir2", "tir"):
        b = res[banda]
        assert b["n_pix"] is None, banda
        assert b["radiancia_w_m2_sr_um"] is None, banda
        assert b["mu"] is None and b["sigma"] is None, banda
    assert res["tir"]["flujo_radiativo_mw"] is None
    assert res["tir"]["tb_max_k"] is None
    assert "sin_fondo" in res["advertencias"]


def test_sin_fondo_en_swir_sin_tir_se_avisa():
    nir, swir1, swir2, _ = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2, plataforma="Sentinel-2A", pixel_m=20.0), np.ones(nir.shape, bool))
    assert res["tir"] is None
    assert res["swir1"]["n_pix"] is None
    assert "sin_fondo" in res["advertencias"]


def test_sin_fondo_solo_en_tir_tambien_se_avisa():
    # SWIR con fondo; TIR con todo el fondo no finito: el TIR no se pudo medir.
    nir, swir1, swir2, cand = _escena_umbral()
    tir = np.full(nir.shape, np.nan)
    tir[0, 0] = 20.0
    res = pb.medir(_escena(nir, swir1, swir2, tir=tir), cand)
    assert res["swir1"]["n_pix"] == 1
    assert res["tir"]["n_pix"] is None
    assert "sin_fondo" in res["advertencias"]


# ---------------------------------------------------------------------------------------------------------------
# Falsos positivos por reflejo y la prueba de Planck
# ---------------------------------------------------------------------------------------------------------------

def _escena_fria_brillante(semilla=0, fondo="roca"):
    """Caja de 40 x 40 de fondo (roca o nieve) con ruido, más un manchón de nieve, uno de nube y uno de roca, sin
    calor.

    Valores en radiancia (W m-2 sr-1 um-1) con reflectancias típicas de libro: roca volcánica NIR 0,20, SWIR1 0,25,
    SWIR2 0,20; nieve NIR 0,85, SWIR1 0,10, SWIR2 0,05 (la nieve es oscura en SWIR); nube de agua NIR 0,75,
    SWIR1 0,55, SWIR2 0,35. La conversión a radiancia usa un factor por banda (ESUN/pi aproximado: 300, 75, 25):
    lo que importa es el cociente SWIR/NIR de cada material.
    """
    rng = np.random.default_rng(semilla)
    forma = (40, 40)
    f_nir, f_s1, f_s2 = 300.0, 75.0, 25.0
    base = {"roca": (0.20, 0.25, 0.20), "nieve": (0.85, 0.10, 0.05)}[fondo]
    rho_nir = base[0] + rng.normal(0, 0.01, forma)
    rho_s1 = base[1] + rng.normal(0, 0.01, forma)
    rho_s2 = base[2] + rng.normal(0, 0.01, forma)
    manchones = {}
    for nombre, (sl, valores) in {
        "nieve": ((slice(2, 10), slice(2, 10)), (0.85, 0.10, 0.05)),
        "nube": ((slice(25, 35), slice(25, 35)), (0.75, 0.55, 0.35)),
        "roca": ((slice(2, 10), slice(25, 35)), (0.20, 0.25, 0.20)),
    }.items():
        m = np.zeros(forma, dtype=bool)
        m[sl] = True
        rho_nir[m], rho_s1[m], rho_s2[m] = valores
        manchones[nombre] = m
    marcados = manchones["nieve"] | manchones["nube"] | manchones["roca"]
    return f_nir * rho_nir, f_s1 * rho_s1, f_s2 * rho_s2, marcados


@pytest.mark.parametrize("fondo", ["roca", "nieve"])
def test_escena_fria_y_brillante_no_da_termico_sin_marca(fondo):
    """Nieve, nube y roca marcadas enteras por el piso A, sin calor.

    Fondo de roca: nieve y nube quedan con exceso negativo y la roca con exceso nulo: 0 térmicos. Fondo nevado (H1
    del verificador): la roca desnuda y la nube tienen cociente SWIR/NIR mucho mayor que la nieve y pasan el umbral;
    por defecto se miden pero TODOS quedan marcados por la prueba de Planck (exceso SWIR1 mayor que SWIR2), y con el
    descarte encendido dan 0.
    """
    nir, swir1, swir2, marcados = _escena_fria_brillante(fondo=fondo)
    res = pb.medir(_escena(nir, swir1, swir2), marcados)
    n1, n2, dud = res["swir1"]["n_pix"], res["swir2"]["n_pix"], res["n_pix_dudosos_planck"]
    if fondo == "roca":
        assert n1 == 0 and n2 == 0 and dud == 0
    else:
        assert max(n1, n2) > 0                       # el caso existe: sin marca serían falsos positivos
        assert dud >= max(n1, n2)                    # ningún «térmico» sin marca
        assert "reflejo_posible_planck" in res["advertencias"]
    res = pb.medir(_escena(nir, swir1, swir2), marcados, descartar_planck=True)
    assert res["swir1"]["n_pix"] == 0
    assert res["swir2"]["n_pix"] == 0


@pytest.mark.parametrize("fondo", ["roca", "nieve"])
def test_control_positivo_un_foco_caliente_en_la_escena_brillante_si_se_ve(fondo):
    """A110: el instrumento tiene que poder dar distinto de 0, sin pasarse del rango del sensor.

    Un foco de unos 800 K emite unas 4 veces más por micrón a 2,19 um que a 1,61 um (cruce_planck.py); se suma 6 a
    SWIR1 y 24 a SWIR2 sobre un píxel del manchón de roca: SWIR2 queda en 5 + 24 = 29, bajo el máximo de 30,57 de la
    banda 7 de OLI (RADIANCE_MAXIMUM_BAND_7 del MTL LC08_L1GT_119158_20260909_20260915_02_T2, según el verificador).
    """
    nir, swir1, swir2, marcados = _escena_fria_brillante(fondo=fondo)
    swir1[5, 30] += 6.0
    swir2[5, 30] += 24.0
    assert swir2[5, 30] < 30.57
    res = pb.medir(_escena(nir, swir1, swir2), marcados)
    if fondo == "roca":
        assert res["swir1"]["n_pix"] == 1
        assert res["swir2"]["n_pix"] == 1
        assert res["n_pix_dudosos_planck"] == 0
    else:
        # Sobre nieve, los otros 99 píxeles del manchón de roca y los 100 de nube pasan y quedan marcados; el foco
        # (exceso SWIR2 mayor que SWIR1) se mide sin marca. Con el descarte encendido sólo queda el foco.
        assert res["swir2"]["n_pix"] - res["n_pix_dudosos_planck"] == 1
        res = pb.medir(_escena(nir, swir1, swir2), marcados, descartar_planck=True)
        assert res["swir2"]["n_pix"] == 1


def test_planck_por_defecto_marca_y_mide():
    nir, swir1, swir2, cand = _escena_umbral()
    swir1[0, 0] = 20.0 + 5.0                  # exceso SWIR1 5
    swir2[0, 0] = 10.0 + 4.0                  # exceso SWIR2 4: menor que SWIR1, raro para calor bajo unos 1550 K
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["swir1"]["n_pix"] == 1
    assert res["swir2"]["n_pix"] == 1
    assert res["n_pix_dudosos_planck"] == 1
    assert "reflejo_posible_planck" in res["advertencias"]
    assert "descartado_planck" not in res["advertencias"]


def test_planck_con_descarte_encendido_quita_el_pixel_de_las_dos_bandas():
    nir, swir1, swir2, cand = _escena_umbral()
    swir1[0, 0] = 20.0 + 5.0
    swir2[0, 0] = 10.0 + 4.0
    res = pb.medir(_escena(nir, swir1, swir2), cand, descartar_planck=True)
    assert res["swir1"]["n_pix"] == 0
    assert res["swir2"]["n_pix"] == 0
    assert res["n_pix_dudosos_planck"] == 1
    assert "descartado_planck" in res["advertencias"]


def test_planck_marca_exceso_solo_en_swir1():
    # El caso del reflejo: sólo SWIR1 pasa el umbral (exceso 5), SWIR2 sin exceso. Tiene que quedar marcado.
    nir, swir1, swir2, cand = _escena_umbral()
    swir1[0, 0] = 25.0
    swir2[0, 0] = 10.0
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["swir1"]["n_pix"] == 1 and res["swir2"]["n_pix"] == 0
    assert res["n_pix_dudosos_planck"] == 1


def test_planck_no_marca_si_swir2_esta_saturado():
    # Con SWIR2 saturado su radiancia es cota inferior: la comparación no vale.
    nir, swir1, swir2, cand = _escena_umbral()
    swir1[0, 0] = 20.0 + 5.0
    swir2[0, 0] = 10.0 + 4.0
    sat = {"swir2": np.zeros(nir.shape, dtype=bool)}
    sat["swir2"][0, 0] = True
    res = pb.medir(_escena(nir, swir1, swir2, sat=sat), cand, descartar_planck=True)
    assert res["swir1"]["n_pix"] == 1
    assert res["swir2"]["n_pix"] == 1
    assert res["n_pix_dudosos_planck"] == 0
    assert "saturado" in res["advertencias"]


def test_reflejo_posible_mira_los_termicos_de_cualquier_banda():
    # NIR del candidato A fuera del fondo; térmico sólo en SWIR1 en un caso y sólo en SWIR2 en el otro.
    for exceso1, exceso2 in ((3.001, 0.0), (0.0, 3.002)):
        nir, swir1, swir2, cand = _escena_umbral()
        nir[0, 0] = 51.0
        swir1[0, 0] = exceso1 + 51.0 * 20.0
        swir2[0, 0] = exceso2 + 51.0 * 10.0
        res = pb.medir(_escena(nir, swir1, swir2), cand)
        assert "reflejo_posible" in res["advertencias"], (exceso1, exceso2)


def test_saturado_por_nir_y_reflejo_posible_se_avisan():
    nir, swir1, swir2, cand = _escena_umbral()
    forma = nir.shape
    sat = {"nir": np.zeros(forma, dtype=bool)}
    sat["nir"][0, 0] = True                   # el NIR del candidato A está saturado
    nir[0, 0] = 1.0 + 50.0                    # y sale del fondo (NIR de fondo constante 1)
    swir1[0, 0] = 3.001 + 51.0 * 20.0         # se compensa el NIR más alto (cocientes de fondo 20 y 10)
    swir2[0, 0] = 3.002 + 51.0 * 10.0
    res = pb.medir(_escena(nir, swir1, swir2, sat=sat), cand)
    assert res["swir1"]["n_pix"] == 1
    assert "saturado" in res["advertencias"]
    assert "reflejo_posible" in res["advertencias"]


# ---------------------------------------------------------------------------------------------------------------
# TIR
# ---------------------------------------------------------------------------------------------------------------

def test_sentinel2_sin_tir_da_tir_none():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2, plataforma="Sentinel-2B", pixel_m=20.0), cand)
    assert res["tir"] is None


@pytest.mark.parametrize("plataforma", ["Landsat-8", "Landsat-9"])
def test_tir_justo_sobre_y_justo_bajo_mu_mas_2_sigma(plataforma):
    """Fondo de radiancia TIR térmica (Ec. 32) alternando 8 y 10 (media 9, desvío 1): umbral 9 + 2 = 11.

    Se fabrica la radiancia del sensor invirtiendo la Ec. 32 con los valores por defecto de VIPS (S1); desde S221
    no se resta el 0,29 en ninguno de los dos (Colección 2 ya lo corrige). Candidato A: R_term 11,001; B: 10,999.
    """
    nir, swir1, swir2, cand = _escena_umbral()
    r_term = _fondo_alterno(nir.shape, 9.0, 1.0)
    r_term[0, 0], r_term[0, 1] = 11.001, 10.999
    res = pb.medir(_escena(nir, swir1, swir2, tir=_tir_desde_termica(r_term), plataforma=plataforma), cand)
    t = res["tir"]
    assert t["k"] == 2
    assert t["mu"] == pytest.approx(9.0)
    assert t["sigma"] == pytest.approx(1.0)
    assert t["n_pix"] == 1
    assert t["radiancia_w_m2_sr_um"] == pytest.approx(11.001, rel=1e-5)
    # Tb del píxel A con la Ec. 35 y K1, K2 del MTL real; flujo con Ec. 36 (T^4) y área de 30 m x 30 m.
    tb = K2_L8_B10 / math.log(K1_L8_B10 / 11.001 + 1.0)
    assert t["tb_max_k"] == pytest.approx(tb, rel=1e-5)
    assert t["flujo_radiativo_mw"] == pytest.approx(5.670374419e-8 * EPS * tb ** 4 * 900.0 / 1e6, rel=1e-5)


def test_tir_varios_pixeles_suma_radiancia_y_flujo_y_tb_es_el_maximo():
    nir, swir1, swir2, cand = _escena_umbral()
    swir1[0, 1], swir2[0, 1] = 23.001, 13.002   # el candidato B también térmico en SWIR (no importa para el TIR)
    r_term = _fondo_alterno(nir.shape, 9.0, 1.0)
    r_term[0, 0], r_term[0, 1] = 12.0, 20.0
    res = pb.medir(_escena(nir, swir1, swir2, tir=_tir_desde_termica(r_term)), cand)
    t = res["tir"]
    tb = [K2_L8_B10 / math.log(K1_L8_B10 / v + 1.0) for v in (12.0, 20.0)]
    assert t["n_pix"] == 2
    assert t["radiancia_w_m2_sr_um"] == pytest.approx(32.0, rel=1e-5)
    assert t["tb_max_k"] == pytest.approx(max(tb), rel=1e-5)
    flujo = sum(5.670374419e-8 * EPS * x ** 4 * 900.0 for x in tb) / 1e6
    assert t["flujo_radiativo_mw"] == pytest.approx(flujo, rel=1e-5)


def test_tir_fondo_excluye_nube():
    nir, swir1, swir2, cand = _escena_umbral()
    r_term = _fondo_alterno(nir.shape, 9.0, 1.0)
    r_term[0, 0] = 11.001
    nube = np.zeros(nir.shape, dtype=bool)
    nube[5, 5] = nube[5, 4] = True             # uno de cada color: el fondo sigue con media 9 y desvío 1
    r_term[5, 5] = r_term[5, 4] = 500.0
    res = pb.medir(_escena(nir, swir1, swir2, tir=_tir_desde_termica(r_term), nube=nube), cand)
    assert res["tir"]["sigma"] == pytest.approx(1.0)
    assert res["tir"]["n_pix"] == 1


def test_tir_exceso_no_positivo_no_es_termico():
    # Radiancia de la banda 10 muy baja: la Ec. 32 da negativo en toda la caja (fondo -5 y -3, media -4, desvío 1,
    # umbral -2). El candidato A, con -1, pasa el umbral, pero sin radiancia positiva no hay calor.
    nir, swir1, swir2, cand = _escena_umbral()
    r_term = _fondo_alterno(nir.shape, -4.0, 1.0)
    r_term[0, 0] = -1.0
    res = pb.medir(_escena(nir, swir1, swir2, tir=_tir_desde_termica(r_term)), cand)
    assert res["tir"]["mu"] == pytest.approx(-4.0)
    assert res["tir"]["n_pix"] == 0


def test_tir_sin_k1_k2_no_inventa_temperatura():
    nir, swir1, swir2, cand = _escena_umbral()
    r_term = _fondo_alterno(nir.shape, 9.0, 1.0)
    r_term[0, 0] = 11.001                      # un píxel térmico, pero sin K1 ni K2 en el metadato
    res = pb.medir(_escena(nir, swir1, swir2, tir=_tir_desde_termica(r_term), meta={}), cand)
    assert res["tir"]["n_pix"] == 1
    assert res["tir"]["tb_max_k"] is None
    assert res["tir"]["flujo_radiativo_mw"] is None
    assert "tir_sin_k1_k2" in res["advertencias"]


def test_tir_acepta_nombres_del_mtl_para_k1_k2():
    nir, swir1, swir2, cand = _escena_umbral()
    r_term = _fondo_alterno(nir.shape, 9.0, 1.0)
    r_term[0, 0] = 11.001
    meta = {"K1_CONSTANT_BAND_10": K1_L8_B10, "K2_CONSTANT_BAND_10": K2_L8_B10}
    res = pb.medir(_escena(nir, swir1, swir2, tir=_tir_desde_termica(r_term), meta=meta), cand)
    assert res["tir"]["tb_max_k"] == pytest.approx(K2_L8_B10 / math.log(K1_L8_B10 / 11.001 + 1.0), rel=1e-5)


# ---------------------------------------------------------------------------------------------------------------
# Forma del bloque
# ---------------------------------------------------------------------------------------------------------------

def test_bloque_rotulado_experimental_no_es_mirova():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["metodo"] == "layana2020_adaptado"
    assert res["experimental"] is True
    assert res["rotulo"] == "No es MIROVA"
    assert res["mascara_partida"] == "piso_a"
    assert res["version"] == 2   # 2 desde S221 (banda 10 sin 0,29; tests/test_swir_piso_b_banda10_c2_s221.py)
    assert "n_pix_dudosos_planck" in res
    assert set(res["swir1"]) == {"n_pix", "radiancia_w_m2_sr_um", "mu", "sigma", "k"}
    assert isinstance(res["advertencias"], list)


def test_mascara_de_otra_forma_se_rechaza():
    nir, swir1, swir2, _ = _escena_umbral()
    with pytest.raises(ValueError):
        pb.medir(_escena(nir, swir1, swir2), np.zeros((3, 3), dtype=bool))


def test_detector_no_importa_lectores_ni_pipeline():
    import ast
    import pathlib
    fuente = pathlib.Path(pb.__file__).read_text(encoding="utf-8")
    modulos = set()
    for nodo in ast.walk(ast.parse(fuente)):
        if isinstance(nodo, ast.Import):
            modulos.update(a.name for a in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            modulos.add(nodo.module)
    prohibidos = [m for m in modulos if m.startswith("pipeline") or "lector" in m or "detector_piso_a" in m]
    assert prohibidos == []
