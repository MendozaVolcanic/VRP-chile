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


# ---------------------------------------------------------------------------------------------------------------
# Escena sintética
# ---------------------------------------------------------------------------------------------------------------

def _escena(nir, swir1, swir2, *, tir=None, plataforma="Landsat-8", pixel_m=30.0, sat=None, nube=None,
            valido=None, meta=None):
    forma = nir.shape
    falso = np.zeros(forma, dtype=bool)
    sat = sat if sat is not None else {}
    if meta is None:
        meta = {"K1": K1_L8_B10, "K2": K2_L8_B10} if tir is not None else {}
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
    """6 x 6 = 36 píxeles. NIR constante 10 en toda la caja.

    Con NIR constante, el cociente medio no anómalo es media(SWIR)/10 y el residuo de la Ec. 8 en cada píxel no
    térmico es SWIR - media(SWIR): media 0. El fondo SWIR1 alterna 19 y 21 (damero), así que el desvío poblacional
    del residuo es 1 y el umbral de la Ec. 10 vale 0 + 3 x 1 = 3. Los dos candidatos están en (0, 0) y (0, 1), una
    casilla de cada color del damero, para que el fondo que queda siga teniendo 17 de 19 y 17 de 21.
    Candidato A: SWIR1 = 20 + 3,001 (residuo 3,001, sobre el umbral). Candidato B: 20 + 2,999 (bajo el umbral).
    SWIR2 igual con fondo 9 y 11 (media 10, desvío 1): A = 13,001, B = 12,999.
    """
    forma = (6, 6)
    nir = np.full(forma, 10.0)
    swir1 = _fondo_alterno(forma, 20.0, 1.0)
    swir2 = _fondo_alterno(forma, 10.0, 1.0)
    cand = np.zeros(forma, dtype=bool)
    cand[0, 0] = cand[0, 1] = True
    swir1[0, 0], swir1[0, 1] = 23.001, 22.999
    swir2[0, 0], swir2[0, 1] = 13.001, 12.999
    return nir, swir1, swir2, cand


# ---------------------------------------------------------------------------------------------------------------
# Ecuaciones sueltas
# ---------------------------------------------------------------------------------------------------------------

def test_ec8_cociente_medio_y_pixel_a_pixel_a_mano():
    # Cocientes SWIR/NIR de los no anómalos: 2/1, 4/2, 6/2 = 2, 2, 3; media 7/3.
    swir = np.array([2.0, 4.0, 6.0, 10.0])
    nir = np.array([1.0, 2.0, 2.0, 3.0])
    no_termico = np.array([True, True, True, False])
    r = pb.cociente_medio_no_anomalo(swir, nir, no_termico)
    assert r == pytest.approx(7.0 / 3.0)
    # Ec. 8 en el anómalo: 10 - 3 x 7/3 = 3.
    assert pb.pixel_a_pixel(swir, nir, r)[3] == pytest.approx(3.0)


def test_ec8_cociente_ignora_nir_no_positivo():
    swir = np.array([2.0, 4.0, 5.0])
    nir = np.array([1.0, 2.0, 0.0])
    no_termico = np.array([True, True, True])
    # El tercero tiene NIR 0: no entra al promedio del cociente (división indefinida). Media de 2 y 2 = 2.
    assert pb.cociente_medio_no_anomalo(swir, nir, no_termico) == pytest.approx(2.0)


def test_ec10_umbral_mu_mas_3_sigma_a_mano():
    valores = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 100.0])
    no_termico = np.array([True, True, True, True, True, False])
    umbral, mu, sigma = pb.umbral_wooster_rothery(valores, no_termico, pb.K_SWIR)
    # Media 3, desvío poblacional sqrt(2) (el 100 es térmico y no entra).
    assert mu == pytest.approx(3.0)
    assert sigma == pytest.approx(math.sqrt(2.0))
    assert umbral == pytest.approx(3.0 + 3.0 * math.sqrt(2.0))


def test_k_de_cada_banda_es_el_del_paper():
    # Ec. 10 (SWIR, Wooster y Rothery): 3 sigma. Ec. 33 (TIR, Blackett): 2 sigma.
    assert pb.K_SWIR == 3
    assert pb.K_TIR == 2


def test_ec32_radiancia_tir_termica_a_mano():
    # (10 - 0,29 - 0,19) / (0,82 x 0,97) = 9,52 / 0,7954 = 11,968820...
    r = pb.radiancia_tir_termica(np.array([10.0]), upwelling=0.19, emisividad=0.82, transmisividad=0.97,
                                 offset_b10=0.29)
    assert r[0] == pytest.approx(9.52 / 0.7954)


def test_ec35_temperatura_brillo_con_k1_k2_de_mtl_real_l8():
    # T = K2 / ln(K1/L + 1) con L = 10: 1321,0789 / ln(78,488530) = 302,79470 K.
    t = pb.temperatura_brillo(np.array([10.0]), K1_L8_B10, K2_L8_B10)
    assert t[0] == pytest.approx(1321.0789 / math.log(774.8853 / 10.0 + 1.0))
    assert t[0] == pytest.approx(302.79470, abs=1e-4)


def test_ec36_flujo_radiativo_con_t4():
    # Ec. 36 impresa como sigma*eps*T^2*A: errata; Stefan-Boltzmann es T^4 (ver detector).
    # 5,670374419e-8 x 0,82 x 300^4 x 900 = 338963,64 W.
    q = pb.flujo_radiativo_w(np.array([300.0]), emisividad=0.82, area_m2=900.0)
    assert q[0] == pytest.approx(5.670374419e-8 * 0.82 * 300.0 ** 4 * 900.0)
    assert q[0] == pytest.approx(338963.64, rel=1e-6)


# ---------------------------------------------------------------------------------------------------------------
# medir(): umbral, conjunto no térmico, salvaguardas
# ---------------------------------------------------------------------------------------------------------------

def test_medir_justo_sobre_y_justo_bajo_mu_mas_3_sigma():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    for banda, esperado in (("swir1", 3.001), ("swir2", 3.001)):
        b = res[banda]
        assert b["k"] == 3
        assert b["mu"] == pytest.approx(0.0, abs=1e-9)
        assert b["sigma"] == pytest.approx(1.0)
        assert b["n_pix"] == 1, banda          # sólo el candidato A
        assert b["radiancia_w_m2_sr_um"] == pytest.approx(esperado, rel=1e-5)
    assert "reflejo_posible" not in res["advertencias"]


def test_medir_conjunto_no_termico_excluye_saturados_nube_e_invalidos():
    """Cuatro píxeles fuera de los candidatos con SWIR enorme: saturado en SWIR1, saturado en NIR, con nube e inválido.

    Si alguno entrara al fondo, el desvío crecería mucho y el candidato A (residuo 3,001) quedaría bajo el umbral.
    Se eligen dos casillas de cada color del damero, (5,5) y (5,3) de suma par (valor 19), (5,4) y (5,2) de suma
    impar (valor 21): el fondo que queda tiene 16 de 19 y 16 de 21, media 20 y desvío 1, igual que sin ellos.
    """
    nir, swir1, swir2, cand = _escena_umbral()
    forma = nir.shape
    sat = {"swir1": np.zeros(forma, dtype=bool), "nir": np.zeros(forma, dtype=bool)}
    nube = np.zeros(forma, dtype=bool)
    valido = np.ones(forma, dtype=bool)
    sat["swir1"][5, 5] = True
    sat["nir"][5, 2] = True
    nube[5, 4] = True
    valido[5, 3] = False
    for (f, c) in ((5, 5), (5, 4), (5, 3), (5, 2)):
        swir1[f, c] = 500.0
        swir2[f, c] = 500.0
    res = pb.medir(_escena(nir, swir1, swir2, sat=sat, nube=nube, valido=valido), cand)
    for banda in ("swir1", "swir2"):
        assert res[banda]["mu"] == pytest.approx(0.0, abs=1e-9)
        assert res[banda]["sigma"] == pytest.approx(1.0)
        assert res[banda]["n_pix"] == 1
    assert "nube" in res["advertencias"]


def test_medir_mascara_vacia_da_cero_pixeles_aunque_haya_calor():
    nir, swir1, swir2, _ = _escena_umbral()
    swir1[3, 3] = 400.0                        # foco muy caliente, pero el piso A no marcó nada
    swir2[3, 3] = 400.0
    tir = np.full(nir.shape, 9.0)
    tir[3, 3] = 60.0
    vacia = np.zeros(nir.shape, dtype=bool)
    res = pb.medir(_escena(nir, swir1, swir2, tir=tir), vacia)
    assert res["swir1"]["n_pix"] == 0
    assert res["swir2"]["n_pix"] == 0
    assert res["swir1"]["radiancia_w_m2_sr_um"] == 0.0
    assert res["tir"]["n_pix"] == 0
    assert "sin_candidatos_piso_a" in res["advertencias"]


def _escena_fria_brillante(semilla=0):
    """Caja de 40 x 40 de roca con ruido, más un manchón de nieve y otro de nube, sin calor.

    Valores en radiancia (W m-2 sr-1 um-1) con reflectancias típicas de libro: roca volcánica NIR 0,20, SWIR1 0,25,
    SWIR2 0,20; nieve NIR 0,85, SWIR1 0,10, SWIR2 0,05 (la nieve es oscura en SWIR); nube de agua NIR 0,75,
    SWIR1 0,55, SWIR2 0,35. La conversión a radiancia usa un factor por banda (ESUN/pi aproximado: 300, 75, 25):
    lo que importa es que nieve y nube tienen SWIR y NIR altos y cociente SWIR/NIR menor que la roca.
    """
    rng = np.random.default_rng(semilla)
    forma = (40, 40)
    f_nir, f_s1, f_s2 = 300.0, 75.0, 25.0
    rho_nir = 0.20 + rng.normal(0, 0.01, forma)
    rho_s1 = 0.25 + rng.normal(0, 0.01, forma)
    rho_s2 = 0.20 + rng.normal(0, 0.01, forma)
    nieve = np.zeros(forma, dtype=bool)
    nieve[2:10, 2:10] = True
    nube = np.zeros(forma, dtype=bool)
    nube[25:35, 25:35] = True
    rho_nir[nieve], rho_s1[nieve], rho_s2[nieve] = 0.85, 0.10, 0.05
    rho_nir[nube], rho_s1[nube], rho_s2[nube] = 0.75, 0.55, 0.35
    return f_nir * rho_nir, f_s1 * rho_s1, f_s2 * rho_s2, nieve | nube


def test_escena_fria_y_brillante_da_cero_aunque_el_piso_a_la_marque():
    nir, swir1, swir2, brillante = _escena_fria_brillante()
    # Peor caso: el piso A se equivocó y marcó toda la nieve y la nube como candidatos.
    res = pb.medir(_escena(nir, swir1, swir2), brillante)
    assert res["swir1"]["n_pix"] == 0
    assert res["swir2"]["n_pix"] == 0


def test_control_positivo_un_foco_caliente_en_la_escena_brillante_si_se_ve():
    # A110: el instrumento tiene que poder dar distinto de 0. Mismo fondo, un píxel con exceso SWIR de calor.
    nir, swir1, swir2, brillante = _escena_fria_brillante()
    cand = brillante.copy()
    cand[18, 18] = True
    swir1[18, 18] += 60.0
    swir2[18, 18] += 60.0
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["swir1"]["n_pix"] == 1
    assert res["swir2"]["n_pix"] == 1


def test_sentinel2_sin_tir_da_tir_none():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2, plataforma="Sentinel-2B", pixel_m=20.0), cand)
    assert res["tir"] is None


def test_tir_justo_sobre_y_justo_bajo_mu_mas_2_sigma():
    """Fondo de radiancia TIR térmica (Ec. 32) alternando 8 y 10 (media 9, desvío 1): umbral 9 + 2 = 11.

    Se fabrica la radiancia del sensor invirtiendo la Ec. 32 con los valores por defecto de VIPS (S1):
    L = R_term x eps x tau + U + 0,29 (Landsat 8). Candidato A: R_term 11,001; B: 10,999.
    """
    nir, swir1, swir2, cand = _escena_umbral()
    eps, tau, up, off = 0.82, 0.97, 0.19, 0.29
    r_term = _fondo_alterno(nir.shape, 9.0, 1.0)
    r_term[0, 0], r_term[0, 1] = 11.001, 10.999
    tir = r_term * eps * tau + up + off
    res = pb.medir(_escena(nir, swir1, swir2, tir=tir), cand)
    t = res["tir"]
    assert t["k"] == 2
    assert t["mu"] == pytest.approx(9.0)
    assert t["sigma"] == pytest.approx(1.0)
    assert t["n_pix"] == 1
    assert t["radiancia_w_m2_sr_um"] == pytest.approx(11.001, rel=1e-5)
    # Tb del píxel A con la Ec. 35 y K1, K2 del MTL real; flujo con Ec. 36 (T^4) y área de 30 m x 30 m.
    tb = K2_L8_B10 / math.log(K1_L8_B10 / 11.001 + 1.0)
    assert t["tb_max_k"] == pytest.approx(tb, rel=1e-5)
    assert t["flujo_radiativo_mw"] == pytest.approx(5.670374419e-8 * eps * tb ** 4 * 900.0 / 1e6, rel=1e-5)


def test_tir_sin_k1_k2_no_inventa_temperatura():
    nir, swir1, swir2, cand = _escena_umbral()
    tir = np.full(nir.shape, 9.0)
    res = pb.medir(_escena(nir, swir1, swir2, tir=tir, meta={}), cand)
    assert res["tir"]["tb_max_k"] is None
    assert res["tir"]["flujo_radiativo_mw"] is None
    assert "tir_sin_k1_k2" in res["advertencias"]


def test_saturado_y_reflejo_posible_se_avisan():
    nir, swir1, swir2, cand = _escena_umbral()
    forma = nir.shape
    sat = {"swir1": np.zeros(forma, dtype=bool)}
    sat["swir1"][0, 0] = True                 # el candidato A está saturado: su radiancia es cota inferior
    nir[0, 0] = 10.0 + 50.0                   # y su NIR sale del fondo (NIR de fondo constante 10)
    swir1[0, 0] = 23.001 + 50.0 * 2.0         # se compensa el NIR más alto (cociente de fondo 2) para seguir sobre el umbral
    swir2[0, 0] = 13.001 + 50.0 * 1.0
    res = pb.medir(_escena(nir, swir1, swir2, sat=sat), cand)
    assert res["swir1"]["n_pix"] == 1
    assert "saturado" in res["advertencias"]
    assert "reflejo_posible" in res["advertencias"]


def test_solo_swir1_se_avisa_y_el_caso_normal_no():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert "solo_swir1" not in res["advertencias"]        # el candidato A es térmico en las dos bandas
    swir2[0, 0] = 10.0                                    # ahora sin exceso en SWIR2 (residuo 10 - media 10 = 0)
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["swir1"]["n_pix"] == 1 and res["swir2"]["n_pix"] == 0
    assert "solo_swir1" in res["advertencias"]


def test_bloque_rotulado_experimental_no_es_mirova():
    nir, swir1, swir2, cand = _escena_umbral()
    res = pb.medir(_escena(nir, swir1, swir2), cand)
    assert res["metodo"] == "layana2020_adaptado"
    assert res["experimental"] is True
    assert res["rotulo"] == "No es MIROVA"
    assert res["mascara_partida"] == "piso_a"
    assert res["version"] == 1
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
