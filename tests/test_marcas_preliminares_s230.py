# -*- coding: utf-8 -*-
"""S230: marcas vivas de las detecciones de los volcanes preliminares (scripts/build_marcas_preliminares.py).

POR QUÉ. En un volcán sin actividad, el detector de MIROVA marca también lagos tibios, píxeles del borde del barrido y
detecciones sueltas. La auditoría S230 (42 preliminares, 629 publicadas) las separó a mano con criterios físicos; este
guion hace lo mismo en cada despliegue para que las detecciones futuras lleguen al tablero con su marca. Las pruebas usan
datos sintéticos con la respuesta conocida de antemano:
  - una fuente fija en la cumbre que se ve cerca del nadir y se apaga hacia el borde es «volcánica»;
  - una fuente fija con tasa plana con el cenit es «dudosa»;
  - un píxel sobre la capa de agua es «agua»; uno solo, de borde (cenit 55° o más) y sin fuente, es «borde»;
  - la réplica tiene que venir de OTRA pasada de la noche (la otra banda del mismo paso no cuenta);
  - una VIIRS 750 sin detección de la banda I del mismo paso a 2 km queda sin respaldo.
Control (A110): un volcán de puntos repartidos al azar no puede salir con fuente fija.
"""
import importlib.util
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("marcas_s230", RAIZ / "scripts" / "build_marcas_preliminares.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)

NODE = shutil.which("node")


def _fila(volcan, dt, lat, lon, cenit=5.0, familia="V375", sensor="VIIRS_NOAA20", n_pix=1, sobre_agua=0, agua_frac=0.0,
          lat_v=-20.73, lon_v=-68.55, vrp=0.05):
    from datetime import datetime, timedelta
    noche = (datetime.strptime(dt, "%Y-%m-%d %H:%M") - timedelta(hours=12)).date().isoformat()
    return {"volcan": volcan, "datetime_utc": dt, "sensor": sensor, "familia": familia, "noche": noche, "lat": lat,
            "lon": lon, "lat_v": lat_v, "lon_v": lon_v, "cenit": cenit, "n_pix": n_pix, "sobre_agua": sobre_agua,
            "agua_frac": agua_frac, "pub_crater": vrp}


def _dias(n, hora="06:00"):
    from datetime import date, timedelta
    d0 = date(2026, 1, 1)
    return [f"{(d0 + timedelta(days=i)).isoformat()} {hora}" for i in range(n)]


def test_fuente_fija_que_cae_con_el_cenit_es_volcanica():
    filas = [_fila("A", dt, -20.73, -68.55, cenit=5.0) for dt in _dias(25)]
    clas = M.clasificar(filas, {"A": [100, 100, 100]}, n_volcanes=42)
    assert {f["clase"] for f in clas} == {"real_volc"}


def test_fuente_fija_plana_con_el_cenit_es_dudosa():
    dts = _dias(30)
    filas = [_fila("A", dt, -20.73, -68.55, cenit=(5.0 if i % 3 == 0 else 50.0)) for i, dt in enumerate(dts)]
    clas = M.clasificar(filas, {"A": [100, 100, 100]}, n_volcanes=42)
    assert {f["clase"] for f in clas} == {"fuente_dudosa"}


def test_puntos_al_azar_no_forman_fuente_control():
    import random
    rnd = random.Random(1)
    filas = []
    for dt in _dias(20):
        r, t = 5.0 * math.sqrt(rnd.random()), 2 * math.pi * rnd.random()
        filas.append(_fila("A", dt, -20.73 + r * math.sin(t) / 111.0, -68.55 + r * math.cos(t) / 104.0, cenit=30.0))
    clas = M.clasificar(filas, {"A": [100, 100, 100]}, n_volcanes=42)
    assert {f["clase"] for f in clas} == {"aislada"}


def test_tres_noches_entre_muchas_no_superan_el_nulo():
    """Con 40 publicadas en 5,5 km, tres noches juntas son lo que el azar ya da: no es fuente significativa."""
    import random
    rnd = random.Random(7)
    dts = _dias(40)
    filas = [_fila("A", dt, -20.73, -68.55, cenit=5.0) for dt in dts[:3]]
    for dt in dts[3:]:
        r, t = 2.5 + 2.5 * rnd.random(), 2 * math.pi * rnd.random()
        filas.append(_fila("A", dt, -20.73 + r * math.sin(t) / 111.0, -68.55 + r * math.cos(t) / 104.0, cenit=30.0))
    clas = M.clasificar(filas, {"A": [100, 100, 100]}, n_volcanes=42)
    assert all(not f["fuente_significativa"] for f in clas)
    assert {f["clase"] for f in clas[:3]} == {"aislada"}


def test_agua_y_borde():
    filas = [_fila("B", "2026-02-01 06:00", -20.70, -68.50, sobre_agua=1, agua_frac=0.9),
             _fila("B", "2026-03-01 06:00", -20.75, -68.60, cenit=60.0, n_pix=1),
             _fila("B", "2026-04-01 06:00", -20.78, -68.52, cenit=60.0, n_pix=3)]
    clas = M.clasificar(filas, {"B": [10, 10, 10]}, n_volcanes=42)
    assert [f["clase"] for f in clas] == ["agua", "borde", "aislada"]


def test_clase_por_volcan():
    assert M.clase_volcan(["real_volc", "aislada"], "X") == "volcanico"
    assert M.clase_volcan(["agua", "agua", "aislada"], "X") == "agua"
    assert M.clase_volcan(["fuente_dudosa", "aislada", "borde"], "X") == "fuente_dudosa"
    assert M.clase_volcan(["aislada", "borde"], "X") == "aislada"
    assert M.clase_volcan([], "X") == "sin_publicadas"
    assert M.clase_volcan(["aislada"], "NevadoDeLongavi") == "incendio_lejano"


def _rec(dt, sensor, pixeles, valida=True, vrp=0.1):
    return {"datetime_utc": dt, "sensor": sensor, "primary_cluster": {"vrp_mw": vrp},
            "anomaly_pixels": [{"lat": a, "lon": o} for a, o in pixeles],
            "diag_codigo_mirova": {"motivo_vacio": None if valida else "sin_dato"}}


def test_replica_solo_de_otra_pasada_de_la_noche():
    lat, lon = -20.73, -68.55
    d = 1.5 / 111.0
    base = _rec("2026-05-01 06:00", "VIIRS_NOAA20", [(lat, lon)])
    otra_banda = _rec("2026-05-01 06:00", "VIIRS_NOAA20_750", [(lat, lon)])
    assert M.sin_replica(lat, lon, base, [base, otra_banda]) is None   # S238: nadie más miró esa noche
    otra = _rec("2026-05-01 07:40", "VIIRS_NOAA21", [(lat + d, lon)])
    assert M.sin_replica(lat, lon, base, [base, otra]) is False
    lejos = _rec("2026-05-01 07:40", "VIIRS_NOAA21", [(lat + 3 * d, lon)])
    assert M.sin_replica(lat, lon, base, [base, lejos]) is True
    invalida = _rec("2026-05-01 07:40", "VIIRS_NOAA21", [(lat, lon)], valida=False)
    assert M.sin_replica(lat, lon, base, [base, invalida]) is None
    otra_noche = _rec("2026-05-02 06:00", "VIIRS_NOAA21", [(lat, lon)])
    assert M.sin_replica(lat, lon, base, [base, otra_noche]) is None


def test_v750_sin_banda_i():
    lat, lon = -20.73, -68.55
    idx = {("2026-05-01 06:00", "VIIRS_NOAA20"): _rec("2026-05-01 06:00", "VIIRS_NOAA20", [(lat + 1.0 / 111, lon)])}
    assert M.v750_sin_banda_i(lat, lon, "2026-05-01 06:00", "VIIRS_NOAA20_750", idx) is False
    idx2 = {("2026-05-01 06:00", "VIIRS_NOAA20"): _rec("2026-05-01 06:00", "VIIRS_NOAA20", [(lat + 3.0 / 111, lon)])}
    assert M.v750_sin_banda_i(lat, lon, "2026-05-01 06:00", "VIIRS_NOAA20_750", idx2) is True
    idx3 = {("2026-05-01 06:00", "VIIRS_NOAA20"): _rec("2026-05-01 06:00", "VIIRS_NOAA20", [], valida=False)}
    assert M.v750_sin_banda_i(lat, lon, "2026-05-01 06:00", "VIIRS_NOAA20_750", idx3) is None
    assert M.v750_sin_banda_i(lat, lon, "2026-05-01 06:00", "VIIRS_NOAA20_750", {}) is None
    assert M.v750_sin_banda_i(lat, lon, "2026-05-01 06:00", "VIIRS_NOAA20", idx) is None   # no es V750


def _rec_tablero(dt, lat, lon, cenit, vrp=0.05, con_det=True):
    r = {"datetime_utc": dt, "sensor": "VIIRS_NOAA20", "via_codigo_mirova": True, "vrp_mw": vrp if con_det else 0,
         "sensor_zenith_deg": cenit, "t_bg_k": 270.0, "distance_class": None,
         "diag_codigo_mirova": {"motivo_vacio": None}}
    if con_det:
        r["primary_cluster"] = {"vrp_mw": vrp, "centroid_dist_km": 0.5, "centroid_lat": lat, "centroid_lon": lon,
                                "n_pixels": 1}
        r["anomaly_pixels"] = [{"lat": lat, "lon": lon, "bt_k": 300.0, "vrp_mw": vrp}]
    else:
        r["primary_cluster"] = {"vrp_mw": 0}
        r["anomaly_pixels"] = []
    return r


@pytest.mark.skipif(NODE is None, reason="sin node")
def test_extremo_a_extremo_con_el_predicado_del_tablero(tmp_path):
    datos = tmp_path / "data"
    (datos / "sombra_34").mkdir(parents=True)
    (datos / "historia_34").mkdir()
    irr = []
    for dt in _dias(30):
        irr.append(_rec_tablero(dt, -20.73, -68.55, 5.0))
        irr.append(_rec_tablero(dt.replace("06:00", "07:40"), -20.73, -68.55, 60.0, con_det=False))
    (datos / "sombra_34" / "Irruputuncu.json").write_text(json.dumps({"records": irr}), encoding="utf-8")
    lm = [_rec_tablero("2026-03-01 06:00", -36.056836, -70.501398, 20.0, vrp=0.2)]
    (datos / "historia_34" / "LagunaDelMaule.json").write_text(json.dumps({"records": lm}), encoding="utf-8")
    sal = tmp_path / "marcas.json"
    rc = M.main(["--data", str(datos), "--frontend", str(RAIZ / "frontend"), "--salida", str(sal)])
    assert rc == 0
    J = json.loads(sal.read_text(encoding="utf-8"))
    assert J["calculado_utc"]
    assert J["volcanes"]["Irruputuncu"]["clase"] == "volcanico"
    assert J["volcanes"]["LagunaDelMaule"]["clase"] == "agua"
    assert J["volcanes"]["NevadoDeLongavi"]["clase"] == "incendio_lejano"
    assert J["volcanes"]["Osorno"]["clase"] == "sin_publicadas"
    d = J["detecciones"]["Irruputuncu|2026-01-05 06:00|VIIRS_NOAA20"]
    assert d["agua"] is False and d["borde"] is False and d["v750_sin_banda_i"] is None
    assert d["sin_replica"] is True    # la pasada de las 07:40 no detectó nada
    assert J["detecciones"]["LagunaDelMaule|2026-03-01 06:00|VIIRS_NOAA20"]["agua"] is True
    assert len(J["detecciones"]) == 31


def test_sin_datos_sale_con_error(tmp_path):
    assert M.main(["--data", str(tmp_path / "no_existe"), "--frontend", str(RAIZ / "frontend"),
                   "--salida", str(tmp_path / "x.json")]) == 2


def test_paso_en_el_despliegue():
    """Se arma en cada despliegue, después de la poda, y si falla el sitio se publica igual (sin marcas)."""
    yml = (RAIZ / ".github" / "workflows" / "pages-deploy.yml").read_text(encoding="utf-8")
    paso = ("python scripts/build_marcas_preliminares.py --data data --frontend frontend "
            "--salida _site/data/marcas_preliminares.json || echo")
    assert paso in yml
    assert yml.index("podar_sitio_pages.py _site") < yml.index("build_marcas_preliminares.py")


def test_umbrales_son_los_de_la_auditoria():
    """Los umbrales vienen de a03, a04 y a07 de la auditoría S230; cambiarlos exige rehacerla (verificador del PR #1380:
    16 mutaciones de umbral sobrevivían a las pruebas de comportamiento)."""
    assert (M.RADIO_FUENTE_KM, M.NOCHES_FUENTE, M.DISCO_NULO_KM, M.SORTEOS_NULO, M.ALFA) == (1.0, 3, 5.5, 2000, 0.05)
    assert M.FRANJAS_CENIT == ((0, 20), (20, 40), (40, 75))
    assert (M.TASA_NADIR_MIN, M.RAZON_NADIR_BORDE, M.AGUA_FUENTE_MED, M.CENIT_BORDE) == (0.02, 3.0, 0.5, 55.0)
    assert (M.RADIO_REPLICA_KM, M.RADIO_BANDA_I_KM) == (2.0, 2.0)


def test_noche_es_la_fecha_utc_menos_12_horas():
    assert M.noche_de("2026-05-02 06:00") == "2026-05-01"
    assert M.noche_de("2026-05-01 13:00") == "2026-05-01"
    assert M.noche_de("2026-05-01 11:59") == "2026-04-30"


def test_replica_exige_deteccion_en_la_otra_pasada():
    lat, lon = -20.73, -68.55
    base = _rec("2026-05-01 06:00", "VIIRS_NOAA20", [(lat, lon)])
    sin_det = _rec("2026-05-01 07:40", "VIIRS_NOAA21", [(lat, lon)], vrp=0)
    assert M.sin_replica(lat, lon, base, [base, sin_det]) is True


def test_pasadas_v375_por_franja_sin_v750_ni_invalidas():
    recs = {("a", "VIIRS_NOAA20"): {"sensor": "VIIRS_NOAA20", "sensor_zenith_deg": 5.0},
            ("a", "VIIRS_NOAA20_750"): {"sensor": "VIIRS_NOAA20_750", "sensor_zenith_deg": 5.0},
            ("b", "VIIRS_SNPP"): {"sensor": "VIIRS_SNPP", "sensor_zenith_deg": 30.0,
                                  "diag_codigo_mirova": {"motivo_vacio": "x"}},
            ("c", "VIIRS_SNPP"): {"sensor": "VIIRS_SNPP", "sensor_zenith_deg": 50.0},
            ("d", "MODIS_AQUA"): {"sensor": "MODIS_AQUA", "sensor_zenith_deg": 5.0},
            ("e", "VIIRS_NOAA21"): {"sensor": "VIIRS_NOAA21", "sensor_zenith_deg": 80.0}}
    assert M.contar_pasadas_v375(recs) == [1, 0, 1]


def test_bonferroni_por_numero_de_volcanes():
    assert M.umbral_nulo(40, 42) > M.umbral_nulo(40, 1)


def test_volcan_informa_su_fuente_y_el_umbral_del_nulo():
    filas = [_fila("A", dt, -20.73, -68.55) for dt in _dias(5)]
    clas = M.clasificar(filas, {"A": [100, 100, 100]}, n_volcanes=42)
    assert all(f["umbral_nulo"] == M.umbral_nulo(5, 42) for f in clas)
    assert {f["fuente_noches"] for f in clas} == {5}
