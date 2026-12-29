# -*- coding: utf-8 -*-
"""S248: en VIIRS los triángulos de la interpolación se trazan en grados de longitud y latitud, como MIROVA.

POR QUÉ. Para llevar los píxeles del satélite a la grilla se interpola dentro de triángulos que unen píxeles vecinos. A 37
grados sur un grado de longitud mide 20 % menos que uno de latitud: trazados en grados o en metros, los triángulos unen
píxeles distintos. Con un foco chico eso cambia cuánto calor recibe la celda del cráter y si pasa el umbral. Prueba con la
regla escrita antes (rama s247-probe-bowtie, experiments/_s247_triangulacion, run 52324850508, 1.232 pasadas): las alertas
con la cifra de MIROVA suben de 45-50 % a 70-96 % y ninguna de 1 MW o más se pierde. Aprobado por Nicolás el 2026-12-28 (A45, tag
pre-s248-triangulos). MODIS no cambia: su prueba no cumplió.

LAS DOS PREGUNTAS. (1) ¿Mide lo que dice? Tres recortes reales con la cifra que publicó MIROVA. (2) ¿Puede fallar? Los
mismos recortes con el interruptor apagado dan la respuesta contraria.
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
sys.path.insert(0, str(REPO / "tests"))
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import pipeline.profile as PERFIL  # noqa: E402
from test_v375_saturadas_al_techo_s217 import con_banda32  # noqa: E402  (S250: producción pide la banda 32)

FLAG = "ENABLE_VIIRS_TRIANGULOS_EN_GRADOS"
DATOS = REPO / "tests" / "datos_s248_triangulos"
# recorte, volcán, sensor, familia, MW de MIROVA, MW con triángulos en metros
CASOS = [("v_0776", "PuyehueCordonCaulle", "VIIRS_NOAA20_750", "VIIRS750", 0.46, 0.0),    # 2026-10-27 04:54
         ("v_0394", "PuyehueCordonCaulle", "VIIRS_NOAA20", "VIIRS375", 0.36, 0.0),        # 2026-11-07 06:30
         ("v_0273", "NevadosDeChillan", "VIIRS_NOAA21_750", "VIIRS750", 0.0, 13.677)]     # 2026-11-28 19:36, de día


def _correr(caso, familia=None, sensor=None):
    nombre, volcan, sen, fam, _, _ = caso
    v = {x["name"]: x for x in yaml.safe_load((REPO / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}[volcan]
    z = np.load(DATOS / f"{nombre}.npz")
    rad = {k: z[k] for k in z.files if k not in ("lat", "lon") and not k.startswith("ang_")}
    ang = {k[4:]: z[k] for k in z.files if k.startswith("ang_")}
    if familia == "MODIS":
        b = MV.FAMILIAS[fam]["bandas"]
        rad = dict(zip(MV.FAMILIAS["MODIS"]["bandas"], (rad[b[0]], rad[b[1]])))
    return MV.calcular_vrp_granulo(con_banda32(rad), z["lat"], z["lon"], ang, volcan, v["vent_lat"], v["vent_lon"], v["inner_radius_km"],
                                   sensor or sen, familia=familia or fam)


@pytest.mark.parametrize("caso", CASOS, ids=[c[0] for c in CASOS])
def test_en_grados_da_la_cifra_de_mirova(caso, monkeypatch):
    monkeypatch.setattr(PERFIL, FLAG, True, raising=False)
    r = _correr(caso)
    assert r["vrp_mw"] == pytest.approx(caso[4], abs=0.01)
    assert r["diag_codigo_mirova"]["triangulos"] == "grados"


@pytest.mark.parametrize("caso", CASOS, ids=[c[0] for c in CASOS])
def test_apagado_es_el_de_antes(caso, monkeypatch):
    monkeypatch.setattr(PERFIL, FLAG, False, raising=False)
    r = _correr(caso)
    assert r["vrp_mw"] == pytest.approx(caso[5], abs=0.01)
    assert "triangulos" not in r["diag_codigo_mirova"]


def test_modis_no_cambia(monkeypatch):
    """MODIS traza en grados con su propio interruptor (tests/test_modis_filas_grados_fondo_s248.py); éste no lo toca."""
    monkeypatch.setattr(PERFIL, "ENABLE_MODIS_FILAS_GRADOS_FONDO", False, raising=False)
    recs = []
    for on in (True, False):
        monkeypatch.setattr(PERFIL, FLAG, on, raising=False)
        recs.append(_correr(CASOS[0], familia="MODIS", sensor="MODIS_TERRA"))
    assert recs[0] is not None and "triangulos" not in recs[0]["diag_codigo_mirova"]
    assert repr(recs[0]) == repr(recs[1])


def test_remuestreo_en_grados_es_el_delaunay_sobre_lon_lat():
    from pyproj import Transformer
    from scipy.interpolate import LinearNDInterpolator
    z = np.load(DATOS / "v_0776.npz")
    g = MV.grilla_del_volcan("PuyehueCordonCaulle", paso_m=750.0, clave_roi="roi_v750")
    a, _ = MV.remuestrear_grilla(z["lat"], z["lon"], z["M13"], z["M15"], g, en_grados=True)
    n, p = g["n"], g["paso"]
    i = np.arange(n) + 0.5
    X, Y = np.meshgrid(g["ul_x"] + p * i, g["ul_y"] - p * i)
    LO, LA = Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True).transform(X, Y)
    ok = (MV._haversine(z["lat"], z["lon"], g["centro_lat"], g["centro_lon"]) < MV.RADIO_RECORTE_KM) & np.isfinite(z["M13"])
    espera = LinearNDInterpolator(np.column_stack([z["lon"][ok], z["lat"][ok]]), z["M13"][ok].astype(float))(LO, LA)
    np.testing.assert_allclose(a, espera, rtol=1e-6)
    m, _ = MV.remuestrear_grilla(z["lat"], z["lon"], z["M13"], z["M15"], g)
    assert np.mean(np.abs(a / m - 1) > 1e-4) > 0.05, "control: en metros es otra grilla"


# ------------------------------------------------------------------------------------------------ perfiles
def _valor(perfil):
    r = subprocess.run([sys.executable, "-c", f"import pipeline.profile as p; print(getattr(p, {FLAG!r}, 'AUSENTE'))"], cwd=REPO,
                       env=dict(os.environ, VRP_PROFILE=perfil, PYTHONIOENCODING="utf-8"), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout.strip().splitlines()[-1]


def test_perfiles_con_la_via_de_viirs_en_grados_son_los_declarados(monkeypatch):
    """Lo que se publica (producción y los volcanes de la sombra), el perfil con que se rehace la historia y el laboratorio, que se
    compara con producción pasada a pasada, van en grados. Los brazos de S190 quedan en metros. Los históricos que extienden producción sin declararlo lo heredan y no corren: son
    los mismos de S217 (A117, A118)."""
    import test_v375_saturadas_al_techo_s217 as S217
    encontrados = set()
    for nombre in sorted(PERFIL.VALID_PROFILES):
        monkeypatch.setenv("VRP_PROFILE", nombre)
        t = PERFIL._load_profile().get("thresholds") or {}
        if t.get("enable_viirs_triangulos_en_grados", False) and t.get("enable_v375_codigo_mirova", False):
            encontrados.add(nombre)
    assert encontrados == S217.PERFILES_CON_TECHO_Y_VIA_375 | {"sombra_34", "sombra_codigo_mirova", "_s172_retro_paquete", "laboratorio"} | {
        p.stem for p in (REPO / "pipeline" / "profiles").glob("_s19[56]_lab_*.yaml")}


@pytest.mark.parametrize("perfil,esperado", [("mirova_equivalent", "True"), ("sombra_34", "True"), ("laboratorio", "True"),
                                             ("_s190_ab_diurno_via_control", "False"), ("_s190_ab_diurno_via_on", "False")])
def test_flag_efectivo_por_perfil(perfil, esperado):
    assert _valor(perfil) == esperado
