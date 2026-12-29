# -*- coding: utf-8 -*-
"""S248: MODIS se mide como MIROVA: sin las filas repetidas, con los triángulos en grados y con el fondo de cada celda.

POR QUÉ. (1) Cuando MODIS mira de lado, cada barrido pisa al anterior y el mismo suelo sale dos veces; MIROVA borra la copia
del barrido que viene después. (2) Une los píxeles en triángulos trazados en grados (D40). (3) La potencia es el calor de la
celda menos el del suelo que tendría sin foco: MIROVA usa la media de las vecinas NO alertadas de cada celda. Las tres van
juntas: por separado casi no mejoran. Prueba con la regla escrita antes (experiments/_s248_fondo_modis y
_s248_modis_completo): en los meses de juicio de 2025 el fondo es el de MIROVA en 96 % de las pasadas contra 17 %; ninguna alerta se
pierde y ninguna falsa se enciende en 715 pasadas. Aprobado por Nicolás el 2026-12-28 (A45, tag pre-s248-modis).

LAS DOS PREGUNTAS. (1) ¿Mide lo que dice? Recortes reales de Terra con la potencia y el fondo que publicó MIROVA. (2) ¿Puede
fallar? Los mismos, con el interruptor apagado, dan otra cosa.
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import pipeline.profile as PERFIL  # noqa: E402
from pipeline.process_modis import merge_mir_bands  # noqa: E402

FLAG = "ENABLE_MODIS_FILAS_GRADOS_FONDO"
DATOS = REPO / "tests" / "datos_s248_modis"
# recorte de Terra, volcán, MW de MIROVA, ¿alerta con el método anterior?
ARCHIVO = (1.064898901, 0.903077596, 3.058422661)   # Tot_Lmir_hot, Tot_Lmir_bk y VRP (MW) del archivo de MIROVA
CASOS = [("m_202611131255", "NevadosDeChillan", 10.26, False),   # de día
         ("m_202610250100", "NevadosDeChillan", 0.0, True),
         ("m_202503280235", "Lascar", None, True)]


@pytest.fixture(autouse=True)
def _sin_reglas_s250(monkeypatch):
    """S250: producción lleva reglas nuevas; los recortes no traen la banda 32 y aquí se vigilan las filas y el fondo."""
    from test_v375_saturadas_al_techo_s217 import sin_reglas_s250
    sin_reglas_s250(monkeypatch)


def _correr(caso):
    v = {x["name"]: x for x in yaml.safe_load((REPO / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}[caso[1]]
    z = np.load(DATOS / f"{caso[0]}.npz")
    rad = {"MIR": merge_mir_bands(z["b21"].astype(float), z["b22"].astype(float), True), "TIR": z["b31"].astype(float)}
    ang = {k: z[k] for k in ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")}
    return MV.calcular_vrp_granulo(rad, z["lat_mxd03"], z["lon_mxd03"], ang, caso[1], v["vent_lat"], v["vent_lon"],
                                   v["inner_radius_km"], "MODIS_TERRA", familia="MODIS", linea0=int(z["linea0"]))


@pytest.mark.parametrize("caso", CASOS[:2], ids=[c[0] for c in CASOS[:2]])
def test_da_la_potencia_de_mirova(caso, monkeypatch):
    monkeypatch.setattr(PERFIL, FLAG, True, raising=False)
    r = _correr(caso)
    assert r["vrp_mw"] == pytest.approx(caso[2], abs=0.01)
    d = r["diag_codigo_mirova"]
    assert d["triangulos"] == "grados" and d["fondo"] == "vecinas" and d["filas_repetidas"] is True


def test_da_el_fondo_que_publica_mirova_con_seis_celdas(monkeypatch):
    """Láscar 2025-03-28 02:35, archivo público de MIROVA v2.5: 6 celdas, con la radiancia caliente y el fondo sumados."""
    H, B, MW = ARCHIVO
    monkeypatch.setattr(PERFIL, FLAG, True, raising=False)
    r = _correr(CASOS[2])
    d = r["diag_codigo_mirova"]
    assert r["n_anomalous_pixels"] == 6
    assert d["L_hot"] == pytest.approx(H, rel=1e-3) and d["L_bk"] == pytest.approx(B, rel=1e-3)
    assert r["vrp_mw"] == pytest.approx(MW, rel=2e-3)


@pytest.mark.parametrize("caso", CASOS, ids=[c[0] for c in CASOS])
def test_apagado_es_el_de_antes(caso, monkeypatch):
    monkeypatch.setattr(PERFIL, FLAG, False, raising=False)
    r = _correr(caso)
    assert (r["vrp_mw"] > 0) is caso[3]
    assert not {"triangulos", "fondo", "filas_repetidas"} & set(r["diag_codigo_mirova"])


# ------------------------------------------------------------------------------------------------ el fondo
def _escena(celdas, n=21):
    m = np.arange(n * n, dtype=float).reshape(n, n) / 1000 + 0.1
    al = np.zeros((n, n), bool)
    for f, c in celdas:
        al[f, c] = True
        m[f, c] = 2.0
    return m, al


def test_fondo_de_una_celda_es_la_media_de_sus_ocho_vecinas():
    m, al = _escena([(10, 10)])
    v = m[9:12, 9:12].ravel()
    assert MV.fondo_de_vecinas(m, al)[10, 10] == pytest.approx(np.delete(v, 4).mean())


def test_fondo_no_cuenta_a_las_otras_alertadas():
    m, al = _escena([(10, 10), (10, 11)])
    f = MV.fondo_de_vecinas(m, al)
    assert f[10, 10] == pytest.approx((m[9, 9:12].sum() + m[11, 9:12].sum() + m[10, 9]) / 7)


@pytest.mark.parametrize("n,radio", [(4, 1), (5, 2), (30, 2), (31, 3)])
def test_ventana_segun_cuantas_alertadas(n, radio):
    """3, 5 o 7 celdas con los cortes del código de MIROVA. La de 7 no tiene ninguna pasada de MODIS que la compruebe."""
    m, al = _escena([(2, 2)] + [(15 + k // 6 % 6, 10 + k % 6) for k in range(n - 1)], n=41)
    assert al.sum() == n
    w = m[2 - min(radio, 2):3 + radio, 2 - min(radio, 2):3 + radio]
    assert MV.fondo_de_vecinas(m, al)[2, 2] == pytest.approx((w.sum() - 2.0) / (w.size - 1))


def test_sin_vecina_libre_agranda_la_ventana():
    m, al = _escena([(f, c) for f in range(8, 13) for c in range(8, 13)])   # 5 x 5 llena: la del centro no tiene libre
    f = MV.fondo_de_vecinas(m, al)
    libre = ~al[7:14, 7:14]
    assert f[10, 10] == pytest.approx(m[7:14, 7:14][libre].mean())


def test_vecinas_sin_dato_no_cuentan_y_sin_ninguna_queda_sin_fondo():
    m, al = _escena([(10, 10)])
    m[9, 9:12] = np.nan
    assert MV.fondo_de_vecinas(m, al)[10, 10] == pytest.approx(np.mean([m[10, 9], m[10, 11], *m[11, 9:12]]))
    m[~al] = np.nan
    assert np.isnan(MV.fondo_de_vecinas(m, al)[10, 10])


def test_junto_a_un_hueco_sigue_siendo_escena_no_medida(monkeypatch):
    """Decisión del 2026-11-20 (S192): si toda alertada de MODIS queda pegada a un hueco de datos, la pasada no se midió. La media
    de las vecinas siempre encuentra alguna y la publicaría; esa regla no se toca con el fondo nuevo."""
    import test_via_fondo_nulo_s192 as F
    monkeypatch.setattr(PERFIL, FLAG, True, raising=False)
    rec = F._rec(3933, "MODIS", "MODIS_TERRA")[3]
    assert rec["vrp_mw"] == 0.0 and rec["diag_codigo_mirova"]["motivo_vacio"] == "fondo_no_estimado"
    assert rec["diag_codigo_mirova"]["alertados_sin_fondo"] == 1


# ------------------------------------------------------------------------------------------------ las filas
@pytest.mark.parametrize("sentido", (1, -1))
def test_se_borra_la_copia_del_barrido_que_viene_despues(sentido):
    lat = np.concatenate([np.arange(10) + 7.0 * s for s in range(4)])[:, None] * np.ones((1, 3)) * sentido   # se pisan 3 filas
    q = MV.filas_repetidas_modis(lat)
    espera = np.zeros(40, bool)
    for s in (1, 2, 3):
        espera[10 * s:10 * s + 3] = True
    assert np.array_equal(q, np.repeat(espera[:, None], 3, 1))


def test_sin_traslape_no_borra_nada_y_un_recorte_respeta_el_barrido():
    lat = np.arange(40.0)[:, None]
    assert not MV.filas_repetidas_modis(lat).any()
    todo = np.concatenate([np.arange(10) + 7.0 * s for s in range(4)])[:, None]
    assert np.array_equal(MV.filas_repetidas_modis(todo)[14:], MV.filas_repetidas_modis(todo[14:], linea0=14) | (np.arange(14, 40) < 14)[:, None])


# ------------------------------------------------------------------------------------------------ VIIRS y perfiles
def test_viirs_no_cambia(monkeypatch):
    import test_viirs_triangulos_en_grados_s248 as T
    r = []
    for on in (True, False):
        monkeypatch.setattr(PERFIL, FLAG, on, raising=False)
        r.append(repr(T._correr(T.CASOS[0])))
    assert r[0] == r[1]


def test_perfiles_en_que_va_encendido(monkeypatch):
    """Los mismos que trazan VIIRS en grados: lo que se publica, el que rehace la historia y el laboratorio."""
    con = {"a": set(), "b": set()}
    for nombre in sorted(PERFIL.VALID_PROFILES):
        monkeypatch.setenv("VRP_PROFILE", nombre)
        t = PERFIL._load_profile().get("thresholds") or {}
        con["a"] |= {nombre} if t.get("enable_modis_filas_grados_fondo", False) else set()
        con["b"] |= {nombre} if t.get("enable_viirs_triangulos_en_grados", False) else set()
    assert "mirova_equivalent" in con["a"] and con["a"] == con["b"]


@pytest.mark.parametrize("perfil,esperado", [("mirova_equivalent", "True"), ("sombra_34", "True"), ("_s190_ab_diurno_via_on", "False")])
def test_flag_efectivo_por_perfil(perfil, esperado):
    r = subprocess.run([sys.executable, "-c", f"import pipeline.profile as p; print(getattr(p, {FLAG!r}, 'AUSENTE'))"], cwd=REPO,
                       env=dict(os.environ, VRP_PROFILE=perfil, PYTHONIOENCODING="utf-8"), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and r.stdout.strip().splitlines()[-1] == esperado, r.stdout + r.stderr
