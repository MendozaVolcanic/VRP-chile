# -*- coding: utf-8 -*-
"""S229: la serie liviana del mosaico (scripts/build_serie_json.py) da las mismas pasadas que el archivo completo.

POR QUÉ. Las tarjetas muestran 6 meses y toda la historia con un archivo recortado. Si al recorte le faltara un campo que
alguna función del tablero lee, la tarjeta publicaría otra potencia, otra distancia o perdería un aviso, sin error a la
vista. Aquí el mismo código del mosaico arma el gráfico con los records completos y con los recortados y tiene que dar lo
mismo. Los casos cubren cada campo que esas funciones leen: pasada de la vía, anterior a la vía con píxeles, saturada, sin
fondo estimado, cráter no medido, escena vacía, lejana, de día y sobre el tope de 50.000 MW.

Control (A110): al quitar del recorte un campo cualquiera de los que importan, la comparación tiene que ponerse roja.
"""
import importlib.util
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("serie_s229", RAIZ / "scripts" / "build_serie_json.py")
S = importlib.util.module_from_spec(_s)
_s.loader.exec_module(S)
_m = importlib.util.spec_from_file_location("mosaico_s221_para_s229", RAIZ / "tests" / "test_mosaico_53_s221.py")
M = importlib.util.module_from_spec(_m)
_m.loader.exec_module(M)

FUNCIONES = ("mirovaEqVrp", "_havKm", "f5CoreMagnitude", "mirovaEqVrpCore", "isCirrusArtifact", "isDiffuseFieldArtifact",
             "isThermalArtifact", "parseUtcMs", "eqVrpDisplay", "fmtVRP", "esValorCensurado", "nombreSensor",
             "buildSparklineData", "etiquetaPasadaSparkline", "etiquetaDiaSparkline", "marcasSparkline")


def _r(dt, sensor="VIIRS_NOAA20", vrp=1.5, dist=0.8, via=True, **extra):
    r = {"datetime_utc": dt, "sensor": sensor, "vrp_mw": vrp, "vrp_mir_mw": vrp, "distance_class": "summit",
         "final_hotspot_dist_km": dist, "via_codigo_mirova": via, "t_max_k": 290.0, "t_bg_k": 270.0, "granule": "x" * 40,
         "n_anomalous_pixels": 2, "triggered_test1": False, "regimen": {"a": 1},
         "primary_cluster": {"vrp_mw": vrp, "centroid_dist_km": dist, "centroid_lat": -36.86, "centroid_lon": -71.37,
                             "n_pixels": 2, "geo_class": "summit"},
         "anomaly_pixels": [{"lat": -36.86, "lon": -71.37, "vrp_mw": vrp * 0.6, "bt_k": 300.0, "row": 1},
                            {"lat": -36.84, "lon": -71.37, "vrp_mw": vrp * 0.4, "bt_k": 280.0, "row": 2}],
         "diag_codigo_mirova": {"motivo_vacio": None, "s1": {"mu": 1}, "L_bk": 0.4, "alertados_sin_fondo": 0}}
    r.update(extra)
    return r


def _dg(**k):
    return dict({"motivo_vacio": None, "L_bk": 0.4, "alertados_sin_fondo": 0, "s1": {}}, **k)


CASOS = [
    _r("2026-10-01 05:00"),
    _r("2026-10-02 05:00", via=None, f5_core_vrp_mw=0.7),                      # K, con el núcleo guardado
    _r("2026-10-03 05:00", via=None, vrp=3.0),                                 # K, núcleo desde los píxeles
    _r("2026-10-04 05:00", via=None, vrp=20.0, t_max_k=260.0, sensor="MODIS_AQUA"),   # nube fría: 0
    _r("2026-10-05 05:00", distance_class="far", dist=2.0),
    _r("2026-10-06 05:00", vrp=60000.0),
    _r("2026-10-07 05:00", vrp=60000.0, vrp_exceeds_sanity_cap=True),
    _r("2026-10-08 05:00", vrp=38.2, diag_codigo_mirova=_dg(px_saturados_crater=1, px_saturados_al_techo=1, vrp_mw_valor_archivo=20.0)),
    _r("2026-10-09 05:00", diag_codigo_mirova=_dg(alertados_sin_fondo=1)),
    _r("2026-10-10 05:00", diag_codigo_mirova={"motivo_vacio": None, "L_bk": 0}),   # sin la clave: fondo inferido
    _r("2026-10-11 05:00", vrp=0, diag_codigo_mirova=_dg(px_mir_hueco_crater=4)),
    _r("2026-10-12 05:00", vrp=0, diag_codigo_mirova=_dg(crater_sin_posicion=True)),
    _r("2026-10-13 05:00", vrp=0, diag_codigo_mirova=_dg(motivo_vacio="sin_mir")),
    _r("2026-10-14 05:00", vrp=0),
    _r("2026-10-15 18:00", vrp=9.0),                                           # de día
    _r("2026-10-16 05:00", vrp=0.4, dist=7.9),                                 # fuera del radio de cumbre
    _r("2026-10-17 05:00", vrp=-0.03),
]


def _grafico(records):
    front = RAIZ / "frontend"
    req = "".join(f"const {n} = require({json.dumps(str(front / a))});\n" for n, a in (
        ("CraterNoMedido", "crater_no_medido.js"), ("CambioDetector", "cambio_detector.js"),
        ("DiurnoTablero", "diurno.js"), ("Periodo", "periodo.js"), ("EtiquetaSensor", "etiqueta_sensor.js")))
    consts = "".join(M._linea(M.MOS, c) + "\n" for c in ("const USE_F5_CORE = ", "const PATH_D_CAP_MW = ",
                                                        "const F5_R_CORE_KM = ", "const F5_BT_EXT_K = "))
    js = (req + consts + "const PERIODO = {dias: 0};\n" + "\n".join(M._fuente(M.MOS, f) for f in FUNCIONES) + """
const R = %s;
Date.now = () => Date.parse('2026-10-20T12:00:00Z');
DiurnoTablero.marcar(R, -36.86, -71.37);
const s = buildSparklineData(R, 5);
process.stdout.write(JSON.stringify({valores: s.values, observado: s.observado, dia: s.dia, desde: +s.labels[0],
  pasadas: s.pasadas.map(p => [p.t, p.v, p.dist, p.rec.sensor, etiquetaPasadaSparkline(p)]),
  marcas: marcasSparkline(s), dias: s.values.map((v, i) => etiquetaDiaSparkline(v, s.observado[i], s.noMedido[i], s.sat[i], s.sinFondo[i], s.satArchivo[i]))}));
""" % json.dumps(records))
    return M._node(js)


def test_el_mosaico_lee_lo_mismo_del_recorte_que_del_archivo_completo():
    completo, corto = _grafico(CASOS), _grafico([S.liviano(r) for r in CASOS])
    assert corto == completo
    v = [p[1] for p in completo["pasadas"]]
    assert len(v) == 8 and 0.7 in v and 60000.0 in v and 9.0 in v, v   # S253: la de día (9,0) entra      # los casos que importan llegan al gráfico
    assert len(completo["marcas"]) == 3, completo["marcas"]
    assert completo["dia"].count(9.0) == 1


@pytest.mark.parametrize("campo", ["final_hotspot_dist_km", "distance_class", "via_codigo_mirova", "f5_core_vrp_mw",
                                   "t_max_k", "vrp_exceeds_sanity_cap", "primary_cluster", "diag_codigo_mirova",
                                   "anomaly_pixels", "n_anomalous_pixels"])
def test_control_sin_un_campo_la_comparacion_falla(campo):
    corto = [{k: x for k, x in S.liviano(r).items() if k != campo} for r in CASOS]
    assert _grafico(corto) != _grafico(CASOS), campo


def test_pesa_poco_y_conserva_todas_las_pasadas():
    corto = [S.liviano(r) for r in CASOS]
    assert [(r["datetime_utc"], r["sensor"]) for r in corto] == [(r["datetime_utc"], r["sensor"]) for r in CASOS]
    vacia = S.liviano(_r("2026-10-14 05:00", vrp=0))
    assert vacia == {"datetime_utc": "2026-10-14 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0}
    solo_cumulo = S.liviano(_r("2026-10-14 05:00", vrp=0, primary_cluster={"vrp_mw": 0.4, "centroid_dist_km": 0.2}))
    assert solo_cumulo["primary_cluster"]["vrp_mw"] == 0.4, "la potencia puede estar sólo en el cúmulo"
    assert "granule" not in json.dumps(corto) and "regimen" not in json.dumps(corto) and "s1" not in json.dumps(corto)


def _arbol(tmp_path, once=S.ONCE):
    d = tmp_path / "data"
    for c in ("mirova_equivalent", "historia_34", "sombra_34"):
        (d / c).mkdir(parents=True)
    for v in once:
        (d / "mirova_equivalent" / f"{v}.json").write_text(json.dumps({"records": [_r("2026-10-02 05:00"), _r("2026-10-01 05:00")]}), encoding="utf-8")
    (d / "historia_34" / "Osorno.json").write_text(json.dumps({"records": [_r("2026-10-01 05:00", vrp=1.0), _r("2026-11-03 05:00", vrp=1.0)]}), encoding="utf-8")
    (d / "sombra_34" / "Osorno.json").write_text(json.dumps({"records": [_r("2026-11-03 05:00", vrp=2.0)]}), encoding="utf-8")
    (d / "sombra_34" / "Sollipulli.json").write_text(json.dumps({"records": [_r("2026-11-03 05:00")]}), encoding="utf-8")
    return d


def test_escribe_los_once_y_los_preliminares_con_la_sombra_encima(tmp_path):
    d, sal = _arbol(tmp_path), tmp_path / "serie"
    assert S.main(["--data", str(d), "--salida", str(sal)]) == 0
    assert len(list(sal.glob("*.json"))) == len(S.ONCE) + 2
    o = json.loads((sal / "Osorno.json").read_text(encoding="utf-8"))["records"]
    assert [(r["datetime_utc"], r["vrp_mw"]) for r in o] == [("2026-10-01 05:00", 1.0), ("2026-11-03 05:00", 2.0)]
    lascar = json.loads((sal / "Lascar.json").read_text(encoding="utf-8"))["records"]
    assert [r["datetime_utc"] for r in lascar] == ["2026-10-01 05:00", "2026-10-02 05:00"], "en orden de fecha"


def test_avisa_si_falta_uno_de_los_once(tmp_path):
    d = _arbol(tmp_path, once=S.ONCE[:-1])
    assert S.main(["--data", str(d), "--salida", str(tmp_path / "serie")]) == 2
    (d / "mirova_equivalent" / f"{S.ONCE[-1]}.json").write_text("{cortado", encoding="utf-8")
    assert S.main(["--data", str(d), "--salida", str(tmp_path / "serie")]) == 2


def test_los_once_son_los_de_la_lista_del_tablero():
    import re
    vol = (RAIZ / "frontend" / "volcanes.js").read_text(encoding="utf-8")
    once = {m.group(1) for m in re.finditer(r'\{[^{}]*?name:\s*"([^"]+)"[^{}]*?hasMirova:\s*true', vol)}
    assert once == set(S.ONCE)


def test_el_despliegue_arma_las_series_desde_data_del_repo():
    yml = (RAIZ / ".github" / "workflows" / "pages-deploy.yml").read_text(encoding="utf-8")
    assert "python scripts/build_serie_json.py --data data --salida _site/data/serie || echo" in yml
    assert yml.index("rm -rf _site/data/historia_34") < yml.index("build_serie_json.py")
