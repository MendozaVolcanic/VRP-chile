# -*- coding: utf-8 -*-
"""S238: marca de despertar en los preliminares: «calor que se repite» y «calor fuerte». Sólo rótulo.

POR QUÉ. Un preliminar no tiene a MIROVA al lado, y su clase no mira la potencia (R16FAD-103): una fuente que crece sigue
«sin confirmar». Un foco que despierta vuelve noche tras noche al mismo punto; un artefacto dura una pasada. La marca va
aparte y no cambia la clase. No calla nada: también marca una laguna tibia, porque un lago de cráter puede calentarse.

QUÉ FIJA: noches distintas (no pasadas), mismo punto, ventana, sólo hacia atrás en el tiempo; los números viven en
DESPERTAR del guion y el texto los lee del JSON; la tarjeta sólo muestra lo reciente; siempre dice «sin confirmar».
"""
import importlib.util
import json
import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MOD = RAIZ / "frontend" / "evaluacion_preliminares.js"
_s = importlib.util.spec_from_file_location("marcas_despertar", RAIZ / "scripts" / "build_marcas_preliminares.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
requiere_node = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")
LAT, LON = -20.73, -68.55
KM = 1 / 111.2


def _f(dt, mw=0.2, dlat=0.0, sensor="VIIRS_NOAA20"):
    noche = (datetime.strptime(dt, "%Y-%m-%d %H:%M") - timedelta(hours=12)).date().isoformat()
    return {"datetime_utc": dt, "noche": noche, "sensor": sensor, "lat": LAT + dlat * KM, "lon": LON, "pub_crater": mw}


def _rep(filas):
    return [d["calor_repetido"] for d in M.despertar(filas)]


def test_tres_noches_en_siete_dias_en_el_mismo_punto():
    r = _rep([_f("2026-03-02 05:00", 0.1), _f("2026-03-05 05:00", 0.4), _f("2026-03-08 06:00", 0.15)])
    assert r[:2] == [None, None], "hasta la tercera noche no se sabe"
    assert r[2] == {"noches": 3, "desde": "2026-03-02 05:00", "vrp_max": 0.4}


@pytest.mark.parametrize("filas,por_que", [
    ([_f("2026-03-02 05:00"), _f("2026-03-02 06:00"), _f("2026-03-02 07:00"), _f("2026-03-03 05:00")], "varias pasadas de una noche son una noche"),
    ([_f("2026-03-02 05:00"), _f("2026-03-05 05:00"), _f("2026-03-09 05:00")], "la primera queda fuera de los 7 días"),
    ([_f("2026-03-02 05:00"), _f("2026-03-05 05:00", dlat=1.2), _f("2026-03-08 05:00")], "otro punto"),
    ([_f("2026-03-02 05:00"), _f("2026-03-05 05:00", 0.099), _f("2026-03-08 05:00")], "bajo la potencia mínima"),
])
def test_no_es_calor_que_se_repite(filas, por_que):
    assert _rep(filas) == [None] * len(filas), por_que


def test_el_orden_de_entrada_no_importa_y_una_pasada_posterior_no_cuenta():
    a, b, c = _f("2026-03-02 05:00"), _f("2026-03-03 05:00"), _f("2026-03-04 05:00")
    assert [bool(x) for x in _rep([c, a, b])] == [True, False, False]


def test_el_umbral_es_el_aprobado_y_el_radio_sale_de_ahi(monkeypatch):
    # aprobado por Nicolás el 2026-12-25: cambiarlo pide otra decisión
    assert {k: v for k, v in M.DESPERTAR.items() if k != "vigente_dias"} == {
        "mw_repetido": 0.1, "noches": 3, "dias": 7, "radio_km": 1.0, "mw_fuerte": 10.0}
    fs = [_f("2026-03-02 05:00"), _f("2026-03-05 05:00", dlat=1.2), _f("2026-03-08 05:00")]
    monkeypatch.setattr(M, "DESPERTAR", dict(M.DESPERTAR, radio_km=1.5))
    assert _rep(fs)[2]["noches"] == 3


def test_calor_fuerte_es_una_sola_pasada():
    assert [d["calor_fuerte"] for d in M.despertar([_f("2026-03-02 05:00", 9.99), _f("2026-06-02 05:00", 10.0)])] == [False, True]


def test_resumen_del_volcan_y_vigencia():
    fs = [_f("2026-03-02 05:00", 0.1), _f("2026-03-05 05:00", 12.0), _f("2026-03-08 06:00", 0.15), _f("2026-05-01 06:00", 0.05)]
    ds = M.despertar(fs)
    r = M.resumen_despertar(fs, ds, datetime(2026, 3, 20))
    assert r["repetido"] == {"noches": 3, "desde": "2026-03-02 05:00", "hasta": "2026-03-08 06:00", "vrp_max": 12.0, "vigente": True}
    assert r["fuerte"] == {"datetime_utc": "2026-03-05 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 12.0, "vigente": True}
    assert M.resumen_despertar(fs, ds, datetime(2026, 4, 7, 6))["repetido"]["vigente"] is True, "30 días justos"
    v = M.resumen_despertar(fs, ds, datetime(2026, 4, 5))
    assert (v["repetido"]["vigente"], v["fuerte"]["vigente"]) == (True, False), "30 días desde cada pasada"
    assert M.resumen_despertar([], [], datetime(2026, 4, 5)) == {"repetido": None, "fuerte": None}


def test_la_noche_no_es_la_fecha_utc():
    # 02:00 y 14:00 UTC del mismo día son dos noches; 23:00 y 05:00 del día siguiente, una
    assert _rep([_f("2026-03-02 02:00"), _f("2026-03-02 14:00"), _f("2026-03-03 14:00")])[2]["noches"] == 3
    assert _rep([_f("2026-03-02 23:00"), _f("2026-03-03 05:00"), _f("2026-03-03 23:00"), _f("2026-03-04 05:00")]) == [None] * 4


def test_la_potencia_es_la_del_grupo_y_no_la_del_volcan():
    fs = [_f("2026-01-02 05:00", 50.0), _f("2026-03-02 05:00"), _f("2026-03-03 05:00", 30.0, dlat=5), _f("2026-03-04 05:00", 0.3), _f("2026-03-06 05:00")]
    assert _rep(fs)[4] == {"noches": 3, "desde": "2026-03-02 05:00", "vrp_max": 0.3}


def test_el_resumen_toma_el_ultimo_repetido_y_el_mayor_fuerte_vigente():
    fs = [_f(f"2026-03-0{d} 05:00") for d in (1, 2, 3)] + [_f(f"2026-06-0{d} 05:00", mw) for d, mw in ((1, 0.2), (2, 500.0), (5, 10.2))]
    r = M.resumen_despertar(fs, M.despertar(fs), datetime(2026, 6, 10))
    assert r["repetido"]["hasta"] == "2026-06-05 05:00" and r["repetido"]["vigente"] is True
    assert r["fuerte"]["vrp_mw"] == 500.0, "la pasada menor y más nueva no tapa a la mayor"
    assert M.resumen_despertar(fs, M.despertar(fs), datetime(2026, 7, 3, 5))["fuerte"]["vrp_mw"] == 10.2, "la mayor ya no es vigente"
    assert M.resumen_despertar(fs, M.despertar(fs), datetime(2026, 7, 5, 5))["fuerte"]["vigente"] is True, "30 días justos"
    f = M.resumen_despertar(fs, M.despertar(fs), datetime(2026, 9, 1))["fuerte"]
    assert (f["vrp_mw"], f["vigente"]) == (10.2, False), "sin vigentes, la última"


def _rec(dt, mw=0.2):
    return {"datetime_utc": dt, "sensor": "VIIRS_NOAA20", "via_codigo_mirova": True, "vrp_mw": mw, "sensor_zenith_deg": 30.0, "t_bg_k": 270.0,
            "t_max_k": 300.0, "distance_class": None, "diag_codigo_mirova": {"motivo_vacio": None},
            "primary_cluster": {"vrp_mw": mw, "centroid_dist_km": 0.5, "centroid_lat": LAT, "centroid_lon": LON, "n_pixels": 1},
            "anomaly_pixels": [{"lat": LAT, "lon": LON, "bt_k": 300.0, "vrp_mw": mw}]}


@requiere_node
def test_llega_al_json_sin_cambiar_la_clase(tmp_path, monkeypatch):
    d = tmp_path / "data"
    (d / "sombra_34").mkdir(parents=True)
    (d / "sombra_34" / "Irruputuncu.json").write_text(json.dumps({"records": [
        _rec("2026-03-02 05:00"), _rec("2026-03-04 05:00"), _rec("2026-03-06 05:00", 11.0)]}), encoding="utf-8")
    J = M.armar(d, RAIZ / "frontend")
    k = "Irruputuncu|2026-03-06 05:00|VIIRS_NOAA20"
    assert J["criterio_despertar"] == M.DESPERTAR
    assert J["detecciones"][k]["calor_repetido"]["noches"] == 3 and J["detecciones"][k]["calor_fuerte"] is True
    assert J["volcanes"]["Irruputuncu"]["despertar"]["repetido"]["hasta"] == "2026-03-06 05:00"
    assert J["volcanes"]["Osorno"]["despertar"] == {"repetido": None, "fuerte": None}
    clases = {q: v["clase"] for q, v in J["volcanes"].items()}, {q: v["clase"] for q, v in J["detecciones"].items()}
    monkeypatch.setattr(M, "DESPERTAR", dict(M.DESPERTAR, mw_repetido=99, mw_fuerte=99))
    K = M.armar(d, RAIZ / "frontend")
    assert K["detecciones"][k]["calor_repetido"] is None and K["detecciones"][k]["calor_fuerte"] is False
    assert clases == ({q: v["clase"] for q, v in K["volcanes"].items()}, {q: v["clase"] for q, v in K["detecciones"].items()})


# ---------- lo que se ve ----------
REP = {"noches": 3, "desde": "2026-03-02 05:00", "hasta": "2026-03-08 06:00", "vrp_max": 0.4, "vigente": True}
FUE = {"datetime_utc": "2026-03-05 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 12.912, "vigente": True}


def _js(cuerpo, despertar, criterio=None):
    J = {"criterio_despertar": criterio or M.DESPERTAR, "volcanes": {n: {"clase": "aislada", "despertar": despertar} for n in ("Antuco", "NevadoDeLongavi", "Lascar")},
         "detecciones": {"Antuco|2026-03-08 06:00|S": {"calor_repetido": {"noches": 3, "desde": "2026-03-02 05:00", "vrp_max": 0.4}, "calor_fuerte": False, "vrp_mw": 0.15},
                         "Antuco|2026-03-05 05:00|S": {"calor_repetido": None, "calor_fuerte": True, "vrp_mw": 12.912}}}
    js = ("const E = require(" + json.dumps(str(MOD)) + "), J = " + json.dumps(J) + "; E.marcas = J;"
          "const P = n => ({name: n, fuente: n === 'Lascar' ? undefined : 'sombra_34'}); process.stdout.write(JSON.stringify(" + cuerpo + "));")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", check=True).stdout)


@requiere_node
def test_la_tarjeta_dice_fechas_potencia_y_que_no_esta_confirmado():
    a = _js("E.avisoFijoDe(P('Antuco'))", {"repetido": REP, "fuerte": FUE})
    for t in ("Calor que se repite", "3 noches", "2026-03-02", "2026-03-08", "0,4 MW", "Calor fuerte", "12,91 MW", "2026-03-05", "Marca automática, sin confirmar"):
        assert t in a["corto"], t
    assert "0,1 MW" in a["largo"] and "10 MW" in a["largo"] and "automática" in a["largo"]
    solo = _js("E.avisoFijoDe(P('Antuco')).corto", {"repetido": REP, "fuerte": None})
    assert "Calor que se repite" in solo and "fuerte" not in solo


@requiere_node
def test_la_tarjeta_calla_lo_viejo_lo_ausente_y_a_los_once():
    viejo = {"repetido": dict(REP, vigente=False), "fuerte": dict(FUE, vigente=False)}
    assert _js("[E.avisoFijoDe(P('Antuco')), E.avisoFijoDe(P('Lascar'))]", viejo) == [None, None]
    assert _js("E.avisoFijoDe(P('Lascar'))", {"repetido": REP, "fuerte": FUE}) is None
    assert _js("(E.marcas = null, E.avisoFijoDe(P('Antuco')))", {"repetido": REP, "fuerte": FUE}) is None
    assert _js("(delete J.volcanes.Antuco.despertar, E.avisoFijoDe(P('Antuco')))", {}) is None, "un JSON anterior a la marca"


@requiere_node
def test_longavi_conserva_su_aviso_de_incendios():
    a = _js("E.avisoFijoDe(P('NevadoDeLongavi'))", {"repetido": REP, "fuerte": None})
    assert "incendios" in a["corto"] and "Calor que se repite" in a["corto"] and "incendios" in a["largo"]


@requiere_node
def test_el_globo_lleva_la_marca():
    r, f = _js("['2026-03-08 06:00', '2026-03-05 05:00'].map(t => E.htmlMarcas(J, P('Antuco'), {datetime_utc: t, sensor: 'S'}))", {})
    for t in ("Calor que se repite", "3 noches", "2026-03-02", "0,4 MW", "sin confirmar"):
        assert t in r, t
    assert "Calor fuerte" in f and "12,91 MW" in f and "2026-03-05" in f and "sin confirmar" in f and "se repite" not in f


@requiere_node
def test_el_texto_lee_los_numeros_del_json():
    c = dict(M.DESPERTAR, mw_repetido=0.25, noches=4, dias=9, mw_fuerte=20, radio_km=1.5)
    largo = _js("E.avisoFijoDe(P('Antuco')).largo", {"repetido": REP, "fuerte": FUE}, c)
    for t in ("0,25 MW", "4 noches", "9 días", "20 MW", "1,5 km"):
        assert t in largo, t


def test_textos_limpios():
    for p in (MOD, RAIZ / "scripts" / "build_marcas_preliminares.py", Path(__file__)):
        s = p.read_text(encoding="utf-8")
        assert chr(0x2014) not in s and chr(0x2013) not in s, p.name
