# -*- coding: utf-8 -*-
"""S230: archivo de detecciones con el formato del archivo histórico de MIROVA (OSF v2.5), para 2025-2026.

POR QUÉ. El explorador del archivo de MIROVA (mirovaweb.it/ARCHIVE/Explore_Archive.php) termina el 2025-12-31. La página
frontend/archivo.html ofrece la misma función con nuestras detecciones: filtros, gráficos, mapa y tres descargas CSV
(crudo, agregado y estadísticas). Las filas las arma al desplegar scripts/build_archivo_json.py; los filtros, agregados y
estadísticas, frontend/archivo.js. Sólo display: no detecta, no clasifica de nuevo y no cambia ningún valor publicado.

QUÉ FIJA: (1) las 19 columnas del OSF v2.5 en su orden y qué dato nuestro va en cada una (LAT/LON del alertado más
caliente, no del cúmulo; Max_Dist en metros; VRP en W); (2) la clase: la del record y, si viene vacía, la del tablero
(centroide contra el radio interior, 5 km en los preliminares) con la marca Clase_derivada; (3) sólo filas con potencia,
la sombra encima de la historia, el índice con los preliminares marcados; (4) archivo.js: filtros, máximo diario, energía
acumulada y estadísticas iguales a las de MIROVA sobre sus propios números (verificado en su explorador el 2026-12-20);
(5) el despliegue lo arma y la página no carga los archivos completos.
"""
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("archivo_s230", RAIZ / "scripts" / "build_archivo_json.py")
A = importlib.util.module_from_spec(_s)
_s.loader.exec_module(A)

OSF_V25 = ["id", "timeUTC", "IDvolc", "Dayflag", "Satellite", "Resolution", "SatZen", "SatAzi", "Npix", "Tot_Lmir_hot",
           "Tot_Lmir_bk", "VRP", "LAT", "LON", "Max_Dist", "Volc_Name", "Volc_LAT", "Volc_LON", "class"]

VOLC = {"name": "Lascar", "display_name": "Láscar", "lat": -23.369, "lon": -67.732, "vent_lat": -23.36293,
        "vent_lon": -67.731416, "inner_radius_km": 5, "gvp_id": 355100}


def _r(dt="2026-12-20 06:18", sensor="VIIRS_NOAA20", vrp=0.065, **extra):
    r = {"datetime_utc": dt, "sensor": sensor, "vrp_mw": vrp, "via_codigo_mirova": True, "n_anomalous_pixels": 2,
         "distance_class": "summit", "sensor_zenith_deg": 48.92, "sensor_azimuth_deg": -83.33,
         "diag_codigo_mirova": {"dayflag": 0, "L_hot": 0.25, "L_bk": 0.18},
         "primary_cluster": {"vrp_mw": vrp, "centroid_dist_km": 1.075, "centroid_lat": -23.3622, "centroid_lon": -67.7362},
         "hotspot_lat": -23.1, "hotspot_lon": -67.1,
         "anomaly_pixels": [{"lat": -23.36216, "lon": -67.73619, "dist_km": 0.5, "bt_k": 272.18},
                            {"lat": -23.37, "lon": -67.74, "dist_km": 1.41, "bt_k": 290.5}]}
    r.update(extra)
    return r


def _d(fila):
    return dict(zip(A.COLUMNAS, fila))


def test_las_primeras_19_columnas_son_las_del_osf_v25():
    assert A.COLUMNAS[:19] == OSF_V25
    assert A.COLUMNAS[19:] == ["Sensor", "Via_codigo_MIROVA", "Preliminar", "Clase_derivada", "origen_dist_clase"]


def test_cada_columna_lleva_el_dato_que_define_el_esquema():
    f = _d(A.fila(_r(), VOLC, preliminar=False))
    assert f["timeUTC"] == "2026-12-20 06:18:00"
    assert f["IDvolc"] == 355100 and f["Volc_Name"] == "Láscar"
    assert (f["Volc_LAT"], f["Volc_LON"]) == (-23.36293, -67.731416), "el punto desde el que medimos la distancia"
    assert (f["Satellite"], f["Resolution"], f["Dayflag"]) == (4, 375, 0)
    assert (f["SatZen"], f["SatAzi"], f["Npix"]) == (48.92, -83.33, 2)
    assert (f["Tot_Lmir_hot"], f["Tot_Lmir_bk"]) == (0.25, 0.18)
    assert f["VRP"] == pytest.approx(65000.0), "VRP en W, como el OSF"
    assert (f["LAT"], f["LON"]) == (-23.37, -67.74), "el alertado más caliente (bt_k), no hotspot_* del cúmulo"
    assert f["Max_Dist"] == pytest.approx(1410.0), "el alertado más lejano, en metros"
    assert (f["class"], f["Clase_derivada"], f["Via_codigo_MIROVA"], f["Preliminar"]) == (1, 0, 1, 0)
    assert f["Sensor"] == "VIIRS_NOAA20"


@pytest.mark.parametrize("sensor,sat,res", [("MODIS_TERRA", 1, 1000), ("MODIS_AQUA", 2, 1000), ("VIIRS_SNPP", 3, 375),
                                            ("VIIRS_SNPP_750", 3, 750), ("VIIRS_NOAA20_750", 4, 750),
                                            ("VIIRS_NOAA21", 5, 375), ("VIIRS_NOAA21_750", 5, 750)])
def test_codigos_de_satelite_y_resolucion(sensor, sat, res):
    f = _d(A.fila(_r(sensor=sensor), VOLC, preliminar=False))
    assert (f["Satellite"], f["Resolution"]) == (sat, res)


def test_clase_vacia_se_completa_como_el_tablero_y_queda_marcada():
    lejos = _d(A.fila(_r(distance_class="far"), VOLC, preliminar=False))
    assert (lejos["class"], lejos["Clase_derivada"]) == (0, 0)
    pc = {"vrp_mw": 1, "centroid_dist_km": 4.0}
    # preliminar: 5 km (RADIO_CUMBRE_SOMBRA_KM de index.html); volcán sin radio interior
    pre = {"name": "Osorno", "display_name": "Osorno", "lat": -41.1, "lon": -72.49}
    assert _d(A.fila(_r(distance_class=None, primary_cluster=pc), pre, preliminar=True))["class"] == 1
    lej = _d(A.fila(_r(distance_class=None, primary_cluster=dict(pc, centroid_dist_km=6.0)), pre, preliminar=True))
    assert (lej["class"], lej["Clase_derivada"], lej["Preliminar"], lej["IDvolc"]) == (0, 1, 1, "")
    # Tier A sin clase (caída a K): su radio interior
    cerca = _d(A.fila(_r(distance_class=None, primary_cluster=dict(pc, centroid_dist_km=4.9)), VOLC, preliminar=False))
    assert (cerca["class"], cerca["Clase_derivada"]) == (1, 1)
    sin = _d(A.fila(_r(distance_class=None, primary_cluster=None), VOLC, preliminar=False))
    assert (sin["class"], sin["Clase_derivada"]) == ("", 0), "sin centroide no se clasifica"


def test_record_sin_pixeles_ni_diag_deja_vacio_lo_que_no_hay():
    f = _d(A.fila(_r(anomaly_pixels=[], diag_codigo_mirova=None, via_codigo_mirova=None, sensor_zenith_deg=None,
                     solar_zenith_deg=120.0), VOLC, preliminar=False))
    assert (f["LAT"], f["LON"]) == (-23.1, -67.1), "sin píxeles, el más caliente que guardó el record"
    assert (f["Max_Dist"], f["Tot_Lmir_hot"], f["SatZen"], f["Via_codigo_MIROVA"]) == ("", "", "", 0)
    assert f["Dayflag"] == 0, "sin dayflag de la vía, el Sol bajo el horizonte es noche"


def test_el_radio_de_los_preliminares_es_el_del_tablero():
    idx = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    assert float(re.search(r"^const RADIO_CUMBRE_SOMBRA_KM = (\d+(?:\.\d+)?);", idx, re.M).group(1)) == A.RADIO_PRELIMINAR_KM


def _arbol(tmp_path, once=A.ONCE):
    d = tmp_path / "data"
    for c in ("mirova_equivalent", "historia_34", "sombra_34"):
        (d / c).mkdir(parents=True)
    for v in once:
        (d / "mirova_equivalent" / f"{v}.json").write_text(json.dumps({"records": [
            _r("2026-10-02 05:00"), _r("2026-10-01 05:00"), _r("2026-10-03 05:00", vrp=0)]}), encoding="utf-8")
    (d / "historia_34" / "Osorno.json").write_text(json.dumps({"records": [
        _r("2026-10-01 05:00", vrp=1.0), _r("2026-11-03 05:00", vrp=1.0)]}), encoding="utf-8")
    (d / "sombra_34" / "Osorno.json").write_text(json.dumps({"records": [_r("2026-11-03 05:00", vrp=2.0)]}), encoding="utf-8")
    yml = "volcanoes:\n" + "".join(f"- name: {v}\n  display_name: {v}\n  lat: -30.0\n  lon: -70.0\n  inner_radius_km: 5\n"
                                   for v in list(once) + ["Osorno"])
    (tmp_path / "volcanoes.yaml").write_text(yml, encoding="utf-8")
    return d


def test_escribe_solo_filas_con_potencia_y_la_sombra_encima(tmp_path):
    d, sal = _arbol(tmp_path), tmp_path / "archivo"
    assert A.main(["--data", str(d), "--volcanes", str(tmp_path / "volcanoes.yaml"), "--salida", str(sal)]) == 0
    o = json.loads((sal / "Osorno.json").read_text(encoding="utf-8"))
    assert o["columnas"] == A.COLUMNAS
    assert [(_d(f)["timeUTC"], _d(f)["VRP"]) for f in o["filas"]] == [("2026-10-01 05:00:00", 1e6), ("2026-11-03 05:00:00", 2e6)]
    assert [_d(f)["id"] for f in o["filas"]] == [1, 2]
    la = json.loads((sal / "Lascar.json").read_text(encoding="utf-8"))
    assert [_d(f)["timeUTC"] for f in la["filas"]] == ["2026-10-01 05:00:00", "2026-10-02 05:00:00"], "en orden, sin la vacía"
    ind = {v["name"]: v for v in json.loads((sal / "indice.json").read_text(encoding="utf-8"))["volcanes"]}
    assert ind["Osorno"]["preliminar"] is True and ind["Lascar"]["preliminar"] is False
    assert (ind["Osorno"]["n"], ind["Osorno"]["desde"], ind["Osorno"]["hasta"]) == (2, "2026-10-01 05:00:00", "2026-11-03 05:00:00")


def test_avisa_si_falta_uno_de_los_once(tmp_path):
    d = _arbol(tmp_path, once=A.ONCE[:-1])
    assert A.main(["--data", str(d), "--volcanes", str(tmp_path / "volcanoes.yaml"), "--salida", str(tmp_path / "a")]) == 2


def test_el_despliegue_arma_el_archivo_desde_data_del_repo():
    yml = (RAIZ / ".github" / "workflows" / "pages-deploy.yml").read_text(encoding="utf-8")
    linea = "python scripts/build_archivo_json.py --data data --volcanes volcanoes.yaml --salida _site/data/archivo || echo"
    assert linea in yml
    assert yml.index("rm -rf _site/data/historia_34") < yml.index("build_archivo_json.py")


def test_la_pagina_lee_el_archivo_precalculado_y_avisa_lo_que_no_es_de_mirova():
    html = (RAIZ / "frontend" / "archivo.html").read_text(encoding="utf-8")
    assert "data/archivo/" in html and "data/mirova_equivalent/" not in html and "data/historia_34/" not in html
    assert '<script src="archivo.js"></script>' in html
    for aviso in ("no son de MIROVA", "sin referencia de MIROVA", "2025-12-31"):
        assert aviso in html, aviso
    assert "—" not in html and "–" not in html and not re.search(r"\bpico\b", html)


# ── archivo.js con node ─────────────────────────────────────────────────────────────────────────────────────────────
pytestmark_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(js):
    cab = "const R = require(" + json.dumps(str(RAIZ / "frontend" / "archivo.js")) + ");\n"
    r = subprocess.run(["node", "-e", cab + "const out = (() => {\n" + js + "\n})(); console.log(JSON.stringify(out));"],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# Primeras seis filas de Láscar en el archivo de MIROVA (clase 1), sólo hora y VRP en W.
MIROVA_LASCAR = [("2000-02-25 03:35:01", 5026462.22347111), ("2000-02-27 03:20:01", 3250983.19093306),
                 ("2000-03-01 03:50:01", 1461996.70459917), ("2000-03-02 03:20:01", 1426273.94494870),
                 ("2000-03-03 03:40:01", 4258132.61293570), ("2000-03-05 03:25:01", 2170076.30052040)]


def _filas_js(pares):
    return json.dumps([{"timeUTC": t, "VRP": v, "Satellite": 1, "Dayflag": 0, "class": 1} for t, v in pares])


@pytestmark_node
def test_energia_acumulada_diaria_igual_a_la_de_mirova():
    o = _node("const ag = R.agregar(" + _filas_js(MIROVA_LASCAR) + "); return ag.filter(a => a.cum_energy_daily_J !== '');")
    cum = {a["date"]: a["cum_energy_daily_J"] for a in o}
    # valores del export «Aggregate» de MIROVA para Láscar (2026-12-20)
    assert cum["2000-02-25"] == 0
    assert cum["2000-02-26"] == pytest.approx(434286336107.9, rel=1e-9)
    assert cum["2000-02-27"] == pytest.approx(434286336107.9, rel=1e-9)
    assert cum["2000-02-28"] == pytest.approx(715171283804.52, rel=1e-9)
    assert cum["2000-03-02"] == pytest.approx(841487799081.89, rel=1e-9)


@pytestmark_node
def test_maximo_diario_y_medias_semanal_y_mensual():
    o = _node("return R.agregar(" + _filas_js([("2026-03-02 05:00:00", 2e6), ("2026-03-02 07:00:00", 4e6),
                                               ("2026-03-04 05:00:00", 3e6), ("2026-03-10 05:00:00", 1e6)]) + ");")
    por = {a["date"]: a for a in o}
    assert por["2026-03-02"]["daily_max_VRP_W"] == 4e6
    assert por["2026-03-02"]["weekly_avg_VRP_W"] == pytest.approx(3e6), "media de las observaciones, semana de lunes"
    assert por["2026-03-09"]["weekly_avg_VRP_W"] == pytest.approx(1e6)
    assert por["2026-03-01"]["monthly_avg_VRP_W"] == pytest.approx(2e6), "media de las medias semanales del mes"
    assert por["2026-03-09"]["cum_energy_weekly_J"] == pytest.approx(3e6 * 604800)


@pytestmark_node
def test_estadisticas_con_las_reglas_de_mirova():
    o = _node("return R.estadisticas(" + _filas_js(MIROVA_LASCAR) + ");")
    m = dict(o)
    vals = sorted(v / 1e6 for _, v in MIROVA_LASCAR)
    assert m["Observations"] == 6 and m["First observation"] == "2000-02-25 03:35:01"
    assert m["Median (MW)"] == pytest.approx((vals[2] + vals[3]) / 2)
    import statistics
    assert m["Std. deviation (MW)"] == pytest.approx(statistics.stdev(vals)), "desvío muestral (n-1), como MIROVA"
    assert m["Low (<10 MW)"] == "6 (100.00%)" and m["MODIS Terra"] == 6 and m["VIIRS NOAA-21"] == 0
    assert m["Night observations"] == 6 and m["Day observations"] == 0


@pytestmark_node
def test_filtros():
    filas = json.dumps([
        {"timeUTC": "2026-01-02 05:00:00", "VRP": 2e6, "Satellite": 1, "Resolution": 1000, "Dayflag": 0, "class": 1,
         "SatZen": 10, "SatAzi": 5, "Max_Dist": 1500, "LAT": -23.3, "LON": -67.7, "Preliminar": 0},
        {"timeUTC": "2026-01-03 05:00:00", "VRP": 9e6, "Satellite": 5, "Resolution": 375, "Dayflag": 1, "class": 0,
         "SatZen": 60, "SatAzi": -90, "Max_Dist": 8000, "LAT": -23.4, "LON": -67.8, "Preliminar": 0}])
    o = _node(f"""const F = {filas};
return [R.filtrar(F, {{}}).length, R.filtrar(F, {{clase: "1"}}).length, R.filtrar(F, {{satelite: "5"}}).length,
  R.filtrar(F, {{resolucion: "375"}}).length, R.filtrar(F, {{dia: "0"}}).length, R.filtrar(F, {{vrpMin: 5}}).length,
  R.filtrar(F, {{distMax: 2}}).length, R.filtrar(F, {{desde: "2026-01-03"}}).length, R.filtrar(F, {{hasta: "2026-01-02"}}).length,
  R.filtrar(F, {{zenMax: 30, aziMin: 0}}).length, R.filtrar(F, {{latMin: -23.35}}).length, R.filtrar(F, {{lonMax: -67.75}}).length];""")
    assert o == [2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]


@pytestmark_node
def test_csv_crudo_con_las_columnas_del_archivo():
    o = _node("""const cols = ["id","timeUTC","VRP","Volc_Name"];
return R.csvCrudo(cols, [[1, "2026-01-02 05:00:00", 65000, "Láscar, Chile"]]);""")
    assert o.splitlines() == ["id,timeUTC,VRP,Volc_Name", '1,"2026-01-02 05:00:00",65000,"Láscar, Chile"']


@pytestmark_node
def test_la_media_mensual_del_mes_anterior_no_se_pierde_en_el_borde():
    # verificador S230: datos desde el 2026-12-02 (semana del lunes 2026-11-30): la media de noviembre tiene que salir
    o = _node("return R.agregar(" + _filas_js([("2026-12-02 05:00:00", 2e6), ("2026-12-09 05:00:00", 4e6)]) + ");")
    por = {a["date"]: a for a in o}
    assert por["2026-11-01"]["monthly_avg_VRP_W"] == pytest.approx(2e6)
    assert por["2026-12-01"]["monthly_avg_VRP_W"] == pytest.approx(4e6)



def test_el_aviso_lee_la_primera_pasada_diurna_de_los_datos(tmp_path):
    # S230: el día histórico (#1378) adelantó la primera pasada diurna con potencia y el aviso, con la fecha escrita, quedó
    # diciendo otra; y vendrá día anterior al 1-sep. La fecha sale de los datos: el índice la trae y la página la pinta.
    d, sal = _arbol(tmp_path), tmp_path / "archivo"
    f = d / "mirova_equivalent" / "Lascar.json"
    recs = json.loads(f.read_text(encoding="utf-8"))["records"]
    recs.append(_r("2026-08-15 18:00", diag_codigo_mirova={"dayflag": 1, "L_hot": 1, "L_bk": 0.5}))
    recs.append(_r("2026-08-10 18:00", vrp=0, diag_codigo_mirova={"dayflag": 1}))   # sin potencia: no cuenta
    f.write_text(json.dumps({"records": recs}), encoding="utf-8")
    assert A.main(["--data", str(d), "--volcanes", str(tmp_path / "volcanoes.yaml"), "--salida", str(sal)]) == 0
    assert json.loads((sal / "indice.json").read_text(encoding="utf-8"))["primera_diurna"] == "2026-08-15 18:00:00"
    html = (RAIZ / "frontend" / "archivo.html").read_text(encoding="utf-8")
    aviso = re.search(r'<div class="aviso">(.*?)</div>', html, re.S).group(1)
    # verificador #1388: no basta con vigilar una redacción. En el aviso no queda ninguna fecha ni conteo escrito salvo el
    # fin del archivo de MIROVA, que es un hecho fijo; los demás los pinta el script desde indice.json.
    assert re.findall(r"\d{4}-\d{2}-\d{2}", aviso) == ["2025-12-31"], re.findall(r"\d{4}-\d{2}-\d{2}", aviso)
    assert not re.search(r"\b\d+ volcanes", aviso), "el número de preliminares sale del índice"
    for span in ("desdeArchivo", "nPrelim", "fraseDiurna"):
        assert f'<span id="{span}">' in aviso and f'$("{span}")' in html, span
    assert "ind.primera_diurna" in html and "avisoSinIndice()" in html
