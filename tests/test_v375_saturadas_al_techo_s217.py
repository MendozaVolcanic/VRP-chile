# -*- coding: utf-8 -*-
"""S217: las muestras I04 saturadas de VIIRS 375 entran a la vía con la radiancia del techo del sensor.

POR QUÉ. Un foco de lava muy caliente satura el canal de 3,74 µm (I4) de VIIRS: el detector llega a su cuenta máxima y
la radiancia real no se puede medir. El L1B de NASA (VJ202IMG, NPP_PR02 v3.0.0) NO guarda esa muestra en el techo: guarda
la radiancia calibrada de la cuenta saturada (3,41 a 3,46 W m-2 sr-1 um-1, unos 357 K, distinta en cada muestra) y
enciende el bit 4 (Saturation) de I04_quality_flags. Lo midió el diagnóstico S217 (run 48615999496,
experiments/_s217_saturacion_v375/diagnostico_l1b.py) en Nevados de Chillán, 2026-12-03 19:42 y 2026-12-09 19:30. El SDR
de NOAA guarda la saturada en el máximo de su escala (4,651); la guía de NASA (VIIRS L1B UserGuide, Aug 2021) da el
Reported Range de I4 = 4,65933 (Tabla C.3, pág. 42) y manda fijar la radiancia saturada en ese valor sólo para la
Day-Night Band (Tabla C.2, pág. 41): para I04 el techo es inferencia, respaldada por el SDR y por las cifras de MIROVA. Con el
valor del L1B la vía publicó 43,663 MW donde MIROVA publicó 113,55; con el techo da 116,74. Nicolás autorizó corregirlo
(A45, 2026-12-10; tag pre-s217-saturacion-v375), detrás de enable_v375_saturadas_al_techo.

Qué fija esta prueba:
  1. saturadas_al_techo: sólo las muestras con la marca y radiancia finita pasan al techo; las NaN (bandera) y las demás
     no cambian; no muta la entrada; cuenta las cambiadas;
  2. el techo es el Reported Range de I4 de la Tabla C.3 y no cabe en la codificación uint16 del L1B;
  3. con el recorte REAL de la pasada del 2026-12-03 19:42 (±47 km, armado como L1B y leído con los lectores de la vía):
     flag apagado = lo publicado (43,663 MW, 9 px, 357,25 K); flag encendido = 116,736 MW, 21 px (MIROVA 113,55);
  4. sin muestras saturadas el record con el flag encendido es el de apagado (salvo las dos claves de diagnóstico nuevas);
  5. VIIRS 750 y MODIS no cambian con el flag aunque traigan la marca;
  6. con el flag el marcador px_saturados_crater cubre la caja C13 del cráter (media diagonal, 3,447 km), no 0,75 km;
     sin el flag, el radio de siempre;
  7. el flag: apagado en profile.py, encendido en mirova_equivalent y declarado apagado en el laboratorio, las sombras y
     los brazos de reproceso ya medidos que heredan producción; la guardia K de VIIRS no corre la vía.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline import profile as PERFIL  # noqa: E402

FIX = REPO / "tests" / "datos_s217_saturacion" / "VJ202IMG_A2026337_1942_recorte47km.npz"
FLAG = "ENABLE_V375_SATURADAS_AL_TECHO"
VOLC, V_LAT, V_LON, INNER = "NevadosDeChillan", -36.863, -71.377, 5.0   # volcanoes.yaml (vent_lat, vent_lon, inner)
# Record publicado de esa pasada (data/mirova_equivalent/NevadosDeChillan.json en origin/main 139f2f4d4, granule
# VJ202IMG.A2026337.1942.021.2026338000554.nc): vrp_mw 43.663, 9 alertados, t_max_k 357.25, px_saturados_crater 2.
PUBLICADO = {"vrp_mw": 43.663, "n": 9, "t_max_k": 357.25, "sat": 2}
# La vía de main con las dos saturadas en 4,65933 sobre este recorte (diagnostico.txt §4 de S217).
CON_TECHO = {"vrp_mw": 116.736, "n": 21}
MIROVA_MW = 113.55          # tabla de MIROVA, Nevados de Chillán VIIRS375 2026-12-03 19:42 (Mirova-v1)


# S250: producción enciende nueve reglas de MIROVA (D42 a D45 y D47). Lo que se grabó antes de ellas se mide sin ellas; lo
# nuevo lo vigilan tests/test_encender_viirs_s250.py y tests/test_reglas_mirova_s250.py.
REGLAS_VIIRS_S250 = ("ENABLE_V375_TECHO_367K", "ENABLE_V375_CAJA_CENTRO", "ENABLE_V375_CAJA_CAULLE", "ENABLE_V375_DIA_20_15",
                     "ENABLE_V375_PISO_DIA_004", "ENABLE_VIIRS_FONDO_DESDE_SUR")


def con_banda32(rad):
    """La escena de MODIS de una prueba, con la banda 32 que producción pide desde S250 (D45): la misma temperatura y los mismos
    huecos que la 31, en su longitud de onda. Una escena de VIIRS sale igual."""
    if "TIR" not in rad or "TIR32" in rad:
        return rad
    t = MV.radiancia_a_temperatura(np.array(rad["TIR"], float), MV.LAMBDA_MODIS_B31)
    return {**rad, "TIR32": MV.temperatura_a_radiancia(t, MV.LAMBDA_MODIS_B32)}


def sin_reglas_s250(monkeypatch):
    for k in REGLAS_VIIRS_S250:
        monkeypatch.setattr(PERFIL, k, False)
    for k in ("MODIS_BANDA32_NOCHE", "MODIS_BANDA32_DIA"):
        monkeypatch.setattr(PERFIL, k, "apagada")
    monkeypatch.setattr(PERFIL, "ENABLE_MODIS_CAJA_PROPIA", False)
    sin_reglas_s251(monkeypatch)


def sin_reglas_s251(monkeypatch):
    """Las cuatro del borde de la escena (D48 y D49), que producción enciende desde S251; las vigila tests/test_encender_recorte_s251.py."""
    for k in ("ENABLE_MODIS_RECORTE_CUADRO", "ENABLE_V375_RECORTE_CUADRO", "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA",
              "ENABLE_MODIS_FONDO_NULO_POR_VECINAS"):
        monkeypatch.setattr(PERFIL, k, False)


def _flag(monkeypatch, valor):
    sin_reglas_s250(monkeypatch)
    monkeypatch.setattr(PERFIL, FLAG, valor, raising=False)
    # S248: las cifras de referencia de esta prueba se publicaron con los triángulos en metros; aquí se vigila el techo
    monkeypatch.setattr(PERFIL, "ENABLE_VIIRS_TRIANGULOS_EN_GRADOS", False)


# ------------------------------------------------------------------------------------------- recorte real como L1B
def _l1b_real(tmp_path, qf_extra=None, sin_saturadas=False):
    """Arma un L1B y un GEO de NASA con el recorte guardado (DN crudos, atributos y banderas del archivo original)."""
    import h5py
    z = np.load(FIX)
    meta = json.loads(str(z["meta"]))
    qf = z["I04_quality_flags"].copy()
    if sin_saturadas:
        qf &= ~np.uint16(MV.BIT_SATURACION_VIIRS)
    if qf_extra:
        for (f, k), bit in qf_extra.items():
            qf[f, k] |= np.uint16(bit)
    l1b, geo = tmp_path / "l1b.nc", tmp_path / "geo.nc"
    with h5py.File(l1b, "w") as f:
        obs = f.create_group("observation_data")
        for b in ("I04", "I05", "I05_quality_flags"):
            obs.create_dataset(b, data=z[b])
        obs.create_dataset("I04_quality_flags", data=qf)
        for b in ("I04", "I05"):
            a = meta["attrs_obs"][b]
            obs[b].attrs["scale_factor"] = np.array(a["scale_factor"], np.float64)
            obs[b].attrs["add_offset"] = np.array(a["add_offset"], np.float64)
            obs[b].attrs["valid_max"] = np.array(a["valid_max"], np.uint16)
    with h5py.File(geo, "w") as f:
        g = f.create_group("geolocation_data")
        for k in ("latitude", "longitude", "sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth"):
            g.create_dataset(k, data=z["geo_" + k])
            if "scale_factor" in meta["attrs_geo"][k]:
                g[k].attrs["scale_factor"] = np.array(meta["attrs_geo"][k]["scale_factor"], np.float64)
    return l1b, geo


def _correr(l1b, geo, familia="VIIRS375"):
    rad = MV.leer_radiancia_l1b(l1b, bandas=("I04", "I05"))
    lat, lon, ang = MV.leer_geo_l1b(geo)
    if familia != "VIIRS375":   # mismo arreglo con los nombres de banda de la otra familia (sólo el camino del código)
        b_mir, b_tir = MV.FAMILIAS[familia]["bandas"]
        rad = {b_mir: rad["I04"], b_tir: rad["I05"], "saturado_mir": rad["saturado_mir"]}
    return MV.calcular_vrp_granulo(rad, lat, lon, ang, VOLC, V_LAT, V_LON, INNER, "VIIRS_NOAA21", familia=familia)


@pytest.fixture(scope="module")
def l1b_real(tmp_path_factory):
    return _l1b_real(tmp_path_factory.mktemp("real"))


# ------------------------------------------------------------------------------------------------ 1. la función
def test_saturadas_al_techo_cambia_solo_las_marcadas_con_radiancia_finita():
    rad = np.array([[1.0, 3.43, np.nan], [0.5, 3.45, 2.0]])
    sat = np.array([[False, True, True], [False, True, False]])
    antes = rad.copy()
    nuevo, n = MV.saturadas_al_techo(rad, sat)
    assert n == 2
    assert nuevo[0, 1] == MV.TECHO_I04_W and nuevo[1, 1] == MV.TECHO_I04_W
    assert np.isnan(nuevo[0, 2])                                 # bandera (NaN) con la marca: sigue sin dato
    assert nuevo[0, 0] == 1.0 and nuevo[1, 0] == 0.5 and nuevo[1, 2] == 2.0
    np.testing.assert_array_equal(rad, antes)                    # la entrada no se toca


def test_saturadas_al_techo_sin_marcas_devuelve_lo_mismo():
    rad = np.array([[1.0, 3.43], [0.5, np.nan]])
    nuevo, n = MV.saturadas_al_techo(rad, np.zeros(rad.shape, bool))
    assert n == 0
    np.testing.assert_array_equal(nuevo, rad)


# --------------------------------------------------------------------------------------------- 2. el valor del techo
def test_techo_es_el_reported_range_de_i4_y_no_cabe_en_el_uint16_del_l1b():
    assert MV.TECHO_I04_W == 4.65933                       # Tabla C.3 del VIIRS L1B UserGuide (Aug 2021), pág. 42
    z = np.load(FIX)
    a = json.loads(str(z["meta"]))["attrs_obs"]["I04"]
    max_codificable = a["valid_max"][0] * a["scale_factor"][0] + a["add_offset"][0]
    assert max_codificable == pytest.approx(4.0017, abs=1e-4)
    assert MV.TECHO_I04_W > max_codificable
    src = (REPO / "pipeline" / "mirova_v750_codigo.py").read_text(encoding="utf-8")
    assert "Tabla C.3" in src and "4.65933" in src


# ------------------------------------------------------------------------------- 3. la pasada real del 2026-12-03
def test_recorte_real_trae_las_dos_saturadas_del_crater(l1b_real):
    rad = MV.leer_radiancia_l1b(l1b_real[0], bandas=("I04", "I05"))
    sat = rad["saturado_mir"]
    assert int(sat.sum()) == 2
    np.testing.assert_allclose(sorted(rad["I04"][sat]), [3.429631, 3.455514], atol=1e-6)   # lo que guarda NASA


def test_flag_apagado_da_lo_publicado(l1b_real, monkeypatch):
    _flag(monkeypatch, False)
    rec = _correr(*l1b_real)
    assert rec["vrp_mw"] == PUBLICADO["vrp_mw"]
    assert rec["n_anomalous_pixels"] == PUBLICADO["n"] and rec["t_max_k"] == PUBLICADO["t_max_k"]
    d = rec["diag_codigo_mirova"]
    assert d["px_saturados_crater"] == PUBLICADO["sat"]
    assert "px_saturados_al_techo" not in d and "px_saturados_radio_km" not in d


def test_flag_encendido_lleva_las_saturadas_al_techo_y_se_acerca_a_mirova(l1b_real, monkeypatch):
    _flag(monkeypatch, True)
    rec = _correr(*l1b_real)
    assert rec["vrp_mw"] == pytest.approx(CON_TECHO["vrp_mw"], abs=0.01)
    assert rec["n_anomalous_pixels"] == CON_TECHO["n"]
    assert abs(rec["vrp_mw"] / MIROVA_MW - 1) < 0.03
    d = rec["diag_codigo_mirova"]
    assert d["px_saturados_al_techo"] == 2
    assert d["px_saturados_crater"] == 2


# ----------------------------------------------------------------------- 4. sin saturadas no cambia nada publicado
def test_sin_saturadas_el_flag_no_cambia_el_record(tmp_path, monkeypatch):
    l1b, geo = _l1b_real(tmp_path, sin_saturadas=True)
    _flag(monkeypatch, False)
    r0 = json.loads(json.dumps(_correr(l1b, geo), default=float))
    _flag(monkeypatch, True)
    r1 = json.loads(json.dumps(_correr(l1b, geo), default=float))
    assert r1["diag_codigo_mirova"].pop("px_saturados_al_techo") == 0
    assert r1["diag_codigo_mirova"].pop("px_saturados_radio_km") == pytest.approx(3.447, abs=1e-3)
    assert r0 == r1


def test_sin_quality_flags_el_flag_no_cambia_nada(l1b_real, monkeypatch):
    """Un L1B sin I04_quality_flags (o una grilla sintética) no trae la marca: con el flag encendido el record es bit a
    bit el de apagado, sin las claves nuevas (no medido). Así lo exigen las pruebas byte a byte del laboratorio contra
    producción (test_laboratorio_paso3_s195.py, test_laboratorio_piso_s196.py)."""
    l1b, geo = l1b_real
    rad = MV.leer_radiancia_l1b(l1b, bandas=("I04", "I05"))
    rad = {k: v for k, v in rad.items() if k in ("I04", "I05")}
    lat, lon, ang = MV.leer_geo_l1b(geo)
    recs = []
    for valor in (False, True):
        _flag(monkeypatch, valor)
        recs.append(json.loads(json.dumps(MV.calcular_vrp_granulo(rad, lat, lon, ang, VOLC, V_LAT, V_LON, INNER,
                                                                  "VIIRS_NOAA21", familia="VIIRS375"), default=float)))
    assert "px_saturados_al_techo" not in recs[1]["diag_codigo_mirova"]
    assert recs[0] == recs[1]


# --------------------------------------------------------------------------------- 5. VIIRS 750 y MODIS no cambian
@pytest.mark.parametrize("familia", ("VIIRS750", "MODIS"))
def test_otras_familias_no_cambian_con_el_flag(l1b_real, monkeypatch, familia):
    _flag(monkeypatch, False)
    r0 = json.loads(json.dumps(_correr(*l1b_real, familia=familia), default=float))
    _flag(monkeypatch, True)
    r1 = json.loads(json.dumps(_correr(*l1b_real, familia=familia), default=float))
    assert r0 == r1


# ------------------------------------------------------------------------------------ 6. radio del marcador
def _muestra_a(dist_km, tol=0.15):
    """Una muestra del recorte, sin la marca, a ~dist_km del cráter (fila, col del recorte)."""
    z = np.load(FIX)
    d = MV._haversine(z["geo_latitude"].astype(float), z["geo_longitude"].astype(float), V_LAT, V_LON)
    libre = (z["I04_quality_flags"] == 0) & (z["I04"] <= 65527)
    f, k = np.unravel_index(np.argmin(np.where(libre, np.abs(d - dist_km), np.inf)), d.shape)
    assert abs(d[f, k] - dist_km) < tol, "el recorte no tiene una muestra a esa distancia (error de armado)"
    return int(f), int(k)


def test_con_el_flag_el_marcador_cubre_la_caja_c13(tmp_path, monkeypatch):
    extra = {_muestra_a(1.5): MV.BIT_SATURACION_VIIRS, _muestra_a(3.0): MV.BIT_SATURACION_VIIRS,
             _muestra_a(4.5): MV.BIT_SATURACION_VIIRS}
    l1b, geo = _l1b_real(tmp_path, qf_extra=extra)
    _flag(monkeypatch, True)
    d = _correr(l1b, geo)["diag_codigo_mirova"]
    assert d["px_saturados_crater"] == 4                       # 2 reales + 1,5 km + 3,0 km; la de 4,5 km no
    assert d["px_saturados_al_techo"] == 5                     # al techo van todas las del recorte
    assert d["px_saturados_radio_km"] == pytest.approx(MV.FAMILIAS["VIIRS375"]["lado_sensible"] * 0.375 / 2 * math.sqrt(2),
                                                       abs=1e-3)


def test_al_techo_cuenta_solo_el_recorte_de_45_km(tmp_path, monkeypatch):
    """px_saturados_al_techo cuenta las muestras que entran al remuestreo (a menos de 45 km del centro de la grilla), no
    las de todo el gránulo: una saturada a ~46,5 km del cráter (más de 45 del centro) no cuenta."""
    f, k = _muestra_a(46.5, tol=0.3)
    g = MV.grilla_del_volcan(VOLC, paso_m=MV.FAMILIAS["VIIRS375"]["paso_m"], clave_roi=MV.FAMILIAS["VIIRS375"]["clave_roi"])
    z = np.load(FIX)
    assert MV._haversine(float(z["geo_latitude"][f, k]), float(z["geo_longitude"][f, k]),
                         g["centro_lat"], g["centro_lon"]) > MV.RADIO_RECORTE_KM
    l1b, geo = _l1b_real(tmp_path, qf_extra={(f, k): MV.BIT_SATURACION_VIIRS})
    _flag(monkeypatch, True)
    assert _correr(l1b, geo)["diag_codigo_mirova"]["px_saturados_al_techo"] == 2


def test_sin_el_flag_el_marcador_mide_a_075_km(tmp_path, monkeypatch):
    l1b, geo = _l1b_real(tmp_path, qf_extra={_muestra_a(1.5): MV.BIT_SATURACION_VIIRS})
    _flag(monkeypatch, False)
    assert _correr(l1b, geo)["diag_codigo_mirova"]["px_saturados_crater"] == 2


# ------------------------------------------------------------------------------------------------ 7. el flag
def _valor(perfil, attr):
    env = dict(os.environ, VRP_PROFILE=perfil, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", f"import pipeline.profile as p; print(getattr(p, {attr!r}, 'AUSENTE'))"],
                       cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout.strip().splitlines()[-1]


def test_flag_por_defecto_apagado_en_profile_py():
    src = (REPO / "pipeline" / "profile.py").read_text(encoding="utf-8")
    assert 'ENABLE_V375_SATURADAS_AL_TECHO: bool = bool(_t.get("enable_v375_saturadas_al_techo", False))' in src


@pytest.mark.parametrize("perfil,esperado", [
    ("mirova_equivalent", "True"),
    ("laboratorio", "False"), ("sombra_34", "True"), ("sombra_codigo_mirova", "False"),
    ("_s172_retro_paquete", "False"), ("_s190_ab_diurno_via_control", "False"), ("_s190_ab_diurno_via_on", "False"),
    ("_s172_retro_k", "False"), ("_s195_lab_control", "False"), ("_s196_lab_control", "False"), ("_s196_lab_p250", "False"),
])
def test_flag_por_perfil(perfil, esperado):
    assert _valor(perfil, FLAG) == esperado


@pytest.mark.parametrize("perfil", ("guardia_k_viirs", "guardia_k_modis", "experimental"))
def test_guardias_y_experimental_no_corren_la_via_de_375(perfil):
    assert _valor(perfil, "ENABLE_V375_CODIGO_MIROVA") == "False"

# ------------------------------------------------------------------------------------------------ 8. S218, verificador
# H2 del verificador de #1279: los perfiles históricos que extienden mirova_equivalent heredan el flag encendido. No
# corren en producción, pero un reproceso A/B con uno de ellos daría para Chillán otra cifra que la de su época sin
# aviso (A118). El conjunto queda declarado: un perfil nuevo que herede el flag con la vía de 375 encendida tiene que
# entrar aquí a propósito. El valor efectivo se mide con el cargador real (pipeline.profile._load_profile), no con una
# reconstrucción de la herencia.
PERFILES_CON_TECHO_Y_VIA_375 = frozenset({
    "mirova_equivalent",
    "_s172_retro_s248",   # S249: rehace la historia de los 11 con el detector vigente completo
    "_s172_retro_s250",   # S250: el mismo más las reglas de MIROVA en prueba (D42 a D46)
    "_s172_retro_s251",   # S251: el de S250 más las del borde de la escena (D48 y D49); el que mide como producción
    "sombra_34",   # S251: los 42 preliminares llevan las reglas generales de los 11
    "_s172_retro_prelim_s251",   # S251: los 42 preliminares con esas reglas, sólo para medir
    "_f70_a", "_f70_b", "_s124_kernelbg_ab", "_s124_villarrica_op_ab", "_s125_cloudmask_off", "_s125_cloudmask_on",
    "_s125_mag_a", "_s125_mag_b", "_s125_mag_c", "_s125_mag_control", "_s125_viirs_e", "_s125_viirs_f",
    "_s125_viirs_g", "_s135_ab_a_control", "_s135_ab_b_nokeeppeak", "_s135_ab_c_cond", "_s135_ab_d_ambos",
    "_s135_ab_e_sp_off", "_s142_ab_control", "_s142_ab_lit_con_compuerta", "_s142_ab_lit_keep_peak",
    "_s142_ab_lit_sin_fondo", "_s142_ab_lit_sp_suelto", "_s142_ab_literal", "_s142_verif_flags_nuevos",
    "_s146_ab_sin_prioridad_debil", "_s146_ab_sin_test1", "_s147_ab_sin_test1_caja", "_s147_ab_sin_test1_caja_max",
    "_s147_ab_sin_test1_max", "_s149_ab_sin_test1_b22", "_s149_ab_sin_test1_b22_max", "_s149_ab_sin_test1_gemelo",
    "_s150_etiqueta_cumulo", "_s150_k_etiqueta", "_s150_k_etiqueta_sin_tope", "_s150_max_sin_d22",
    "_s150_sin_tope_d9", "_s151_ab_control_gemelo", "_s151_ab_diurno_control", "_s151_ab_diurno_on",
    "_s151_ab_sin_test1_b22_max_caja", "_s151_ab_vrp_max", "_s154_ab_diurno_k_control", "_s154_ab_diurno_k_on",
    "_s154_reproc_k_historico", "_s157_ab_d25_k_control", "_s157_ab_d25_k_gemelo", "_s157_ab_d25_k_on",
    "_s157_ab_d25_k_on_h1", "_s99_test1_core", "_s99_test1_ctx", "_s99_test1_ctxpeak", "_s99_test1_eq16",
})


def test_perfiles_que_heredan_el_techo_con_la_via_de_375_son_los_declarados(monkeypatch):
    encontrados = set()
    for nombre in sorted(PERFIL.VALID_PROFILES):
        monkeypatch.setenv("VRP_PROFILE", nombre)
        t = PERFIL._load_profile().get("thresholds") or {}
        if t.get("enable_v375_saturadas_al_techo", False) and t.get("enable_v375_codigo_mirova", False):
            encontrados.add(nombre)
    assert "mirova_equivalent" in encontrados, "control: producción tiene que salir con el flag y la vía"
    assert encontrados == PERFILES_CON_TECHO_Y_VIA_375, (
        f"nuevos: {sorted(encontrados - PERFILES_CON_TECHO_Y_VIA_375)}; "
        f"ya no: {sorted(PERFILES_CON_TECHO_Y_VIA_375 - encontrados)}")


def test_calcular_vrp_granulo_no_modifica_la_radiancia_del_llamador(l1b_real, monkeypatch):
    """H3 del verificador de #1279: el reemplazo trabaja sobre una copia; el arreglo del llamador sigue con 357 K."""
    _flag(monkeypatch, True)
    l1b, geo = l1b_real
    rad = MV.leer_radiancia_l1b(l1b, bandas=("I04", "I05"))
    lat, lon, ang = MV.leer_geo_l1b(geo)
    antes = {k: np.array(v, copy=True) for k, v in rad.items() if v is not None}
    MV.calcular_vrp_granulo(rad, lat, lon, ang, VOLC, V_LAT, V_LON, INNER, "VIIRS_NOAA21", familia="VIIRS375")
    sat = np.asarray(rad["saturado_mir"], bool) & np.isfinite(rad["I04"])
    assert sat.sum() > 0, "control: el recorte trae saturadas"
    assert not np.any(np.asarray(rad["I04"])[sat] == MV.TECHO_I04_W), "la radiancia del llamador quedó en el techo"
    for k, v in antes.items():
        np.testing.assert_array_equal(np.asarray(rad[k]), v, err_msg=k)
