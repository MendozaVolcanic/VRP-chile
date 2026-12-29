"""S236. Controles semanales de los datos publicados: cada control tiene que ver el defecto que busca (A110).

A un record sano se le siembra un defecto por control. Si un control deja de ver el suyo, falla aquí y en el flujo
semanal, que corre estas pruebas antes de revisar los datos.
"""
import copy
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("controles_datos_publicados", RAIZ / "scripts" / "controles_datos_publicados.py")
cd = importlib.util.module_from_spec(spec); sys.modules[spec.name] = cd; spec.loader.exec_module(cd)

AHORA = datetime(2026, 12, 24, 16)
VS, CESES = cd.volcanes(RAIZ), cd.leer_ceses(RAIZ)
V = VS["Lascar"]


def sano():
    t = datetime(2026, 12, 20, 5, 42)
    return {"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-20 05:42", "processed_utc": "2026-12-20T09:00:00Z",
            "granule": "VJ102IMG.A2026354.0542.021.2026354120000.nc", "product_version": "standard",
            "via_codigo_mirova": True, "regimen": {"perfil": "mirova_equivalent"}, "vrp_mw": 0.506, "n_anomalous_pixels": 1,
            "anomaly_pixels": [{"bt_k": 290.0}], "primary_cluster": {"vrp_mw": 0.506, "centroid_lat": V["lat"], "centroid_lon": V["lon"]},
            "t_max_k": 290.0, "t_bg_k": 265.0, "distance_class": "summit", "final_hotspot_lat": V["lat"],
            "final_hotspot_lon": V["lon"], "final_hotspot_dist_km": 0.0, "sensor_zenith_deg": 30.0, "sensor_azimuth_deg": 100.0,
            "solar_zenith_deg": round(cd.cenit_solar(t, V["lat"], V["lon"]), 2), "solar_azimuth_deg": 150.0,
            "diag_codigo_mirova": {"L_hot": 0.5, "L_bk": 0.3, "n_abs": 0, "n_p1": 1, "n_p2": 0, "motivo_vacio": None,
                                   "dayflag": 0, "sunglint": 150.0}}


def codigos(r):
    return set(cd.controlar(r, V, AHORA, CESES))


def test_un_record_sano_pasa_todo():
    assert codigos(sano()) == set()


D = "diag_codigo_mirova"
SIEMBRAS = [
    ("sensor_desconocido", {"sensor": "VIIRS_X"}),
    ("fecha_imposible", {"datetime_utc": "2027-01-01 00:00"}),
    ("fecha_imposible", {"datetime_utc": "ayer"}),
    ("granulo_de_otro_sensor", {"granule": "VJ202IMG.A2026354.0542.021.2026354120000.nc"}),
    ("hora_distinta_al_granulo", {"granule": "VJ102IMG.A2026354.0548.021.2026354120000.nc"}),
    ("satelite_despues_de_su_cese", {"sensor": "VIIRS_SNPP", "granule": "VNP02IMG.A2026354.0542.002.2026354120000.nc"}),
    ("version_no_calza_con_el_granulo", {"product_version": "nrt"}),
    ("sin_via_o_sin_regimen", {"via_codigo_mirova": False}),
    ("sin_via_o_sin_regimen", {"regimen": None}),
    ("procesado_antes_de_la_pasada", {"processed_utc": "2026-12-20T05:00:00Z"}),
    ("potencia_imposible", {"vrp_mw": -1.0}),
    ("potencia_imposible", {"vrp_mw": None}),
    ("potencia_distinta_a_sus_radiancias", {"vrp_mw": 0.52}),
    ("cumulo_distinto_a_la_suma", {"primary_cluster": {"vrp_mw": 0.4}}),
    ("lista_de_pixeles_distinta_al_conteo", {"anomaly_pixels": []}),
    ("pases_no_suman_el_conteo", {D: {"n_p1": 3}}),
    ("alerta_sin_potencia_o_al_reves", {"vrp_mw": 0.0}),
    ("alerta_sin_potencia_o_al_reves", {"n_anomalous_pixels": 0}),
    ("escena_vacia_con_potencia", {D: {"motivo_vacio": "sunglint"}}),
    ("temperatura_maxima_imposible", {"t_max_k": 900.0}),
    ("fondo_imposible", {"t_bg_k": 0.0}),
    ("maxima_bajo_el_fondo", {"t_bg_k": 300.0}),
    ("maxima_distinta_al_pixel_mas_caliente", {"t_max_k": 291.0}),
    ("angulo_imposible", {"sensor_zenith_deg": 75.0}),
    ("angulo_imposible", {"solar_azimuth_deg": None}),
    ("sol_fuera_de_efemerides", {"solar_zenith_deg": 100.0}),
    ("dia_y_noche_cambiados", {D: {"dayflag": 1}}),
    ("reflejo_solar_mal_declarado", {D: {"dayflag": 1, "sunglint": 5.0}}),
    ("campo_ausente", {D: None}),
    ("campo_ausente", {D: {"L_hot": None}}),
    ("campo_ausente", {D: {"n_p1": None}}),
    ("campo_ausente", {D: {"dayflag": None}}),
    ("campo_ausente", {"primary_cluster": None}),
    ("campo_ausente", {"t_max_k": None}),
    ("campo_ausente", {"t_bg_k": None}),
    ("fondo_imposible", {"t_bg_k": 5000.0, "vrp_mw": 1.266, D: {"L_bk": 0.0}}),
    ("cumulo_distinto_a_la_suma", {"vrp_mw": 0.0, "primary_cluster": {"vrp_mw": 500.0}, D: {"L_bk": 0.6}}),
    ("alerta_sin_posicion", {"final_hotspot_lat": None}),
    ("distancia_no_calza_con_la_posicion", {"final_hotspot_dist_km": 3.0}),
    ("posicion_distinta_a_la_del_cumulo", {"primary_cluster": {"centroid_lat": V["lat"] + 0.01}}),
    ("foco_fuera_de_la_grilla", {"final_hotspot_lat": V["lat"] + 0.4}),
    ("clase_no_calza_con_el_radio", {"distance_class": "far"}),
]


def sembrar(cambio):
    r = copy.deepcopy(sano())
    for k, v in cambio.items():
        r[k] = {**r[k], **v} if isinstance(v, dict) and isinstance(r[k], dict) else v
    return r


@pytest.mark.parametrize("codigo,cambio", SIEMBRAS)
def test_cada_control_ve_su_defecto_y_no_tiene_excusa(codigo, cambio):
    r = sembrar(cambio)
    assert codigo in codigos(r) and cd.causa(r, codigo) is None


@pytest.mark.parametrize("reglas,avisa", [
    (None, True), (["v375_techo_367k"], True), (["v375_sin_corte_reflejo"], False), (["modis_sin_corte_reflejo"], False)])
def test_una_pasada_con_reflejo_medida_a_proposito_no_es_un_defecto(reglas, avisa):
    """S250: sin el corte de reflejo el detector corre igual, y el record lo dice en reglas_mirova."""
    r = sembrar({D: {"dayflag": 1, "sunglint": 5.0, "reglas_mirova": reglas}})
    assert ("reflejo_solar_mal_declarado" in codigos(r)) is avisa


def test_hay_siembra_para_todos_los_controles():
    import re
    fuente = (RAIZ / "scripts" / "controles_datos_publicados.py").read_text(encoding="utf-8")
    cuerpo = fuente[fuente.index("def controlar("):fuente.index("def causa(")]
    escritos = set(re.findall(r'mal\("(\w+)"', cuerpo)) | set(re.findall(r'\["(\w+)"\]$', cuerpo, re.M)) | {"angulo_imposible"}
    assert escritos == {c for c, _ in SIEMBRAS}


@pytest.mark.parametrize("cambio,codigo,causa", [
    ({"vrp_mw": 0.0, "n_anomalous_pixels": 0, "anomaly_pixels": [], D: {"L_bk": 0.0, "motivo_vacio": "fondo_no_estimado"}},
     "potencia_distinta_a_sus_radiancias", "vacia"),
    ({"vrp_mw": 0.0, "primary_cluster": {"vrp_mw": -0.76}, D: {"L_bk": 0.6}}, "alerta_sin_potencia_o_al_reves", "exceso_no_positivo"),
    ({"vrp_mw": 1.266, "t_bg_k": 0.0, D: {"L_bk": 0.0}}, "fondo_imposible", "fondo_cero"),
])
def test_las_causas_conocidas_se_reconocen_y_excusan_solo_lo_suyo(cambio, codigo, causa):
    r = sembrar(cambio)
    assert codigo in codigos(r) and cd.causa(r, codigo) == causa
    assert cd.causa(r, "distancia_no_calza_con_la_posicion") is None and cd.causa(r, "record_repetido") is None


@pytest.fixture(autouse=True)
def _sin_minimo_mensual(monkeypatch, request):
    """Los archivos de prueba traen uno o dos records; el mínimo por mes tiene su propia prueba."""
    if "mes_que_perdio" not in request.node.name:
        monkeypatch.setattr(cd, "meses_pobres", lambda *a: [])


def _archivo(tmp_path, recs, volcan="Lascar", conocidos={}):
    f = tmp_path / "Lascar.json"
    f.write_text(json.dumps({"volcano": volcan, "records": recs}), encoding="utf-8")
    return cd.revisar_archivo(("mirova_equivalent", str(f), V, AHORA, CESES, conocidos))


def _otro():
    return {**sano(), "datetime_utc": "2026-12-20 05:36", "granule": "VJ102IMG.A2026354.0536.021.2026354120000.nc"}


@pytest.mark.parametrize("recs,volcan,codigo", [
    (lambda: [sano(), sano()], "Lascar", "record_repetido"),
    (lambda: [_otro(), {**sano(), "granule": _otro()["granule"]}], "Lascar", "granulo_repetido"),
    (lambda: [sano(), _otro()], "Lascar", "fuera_de_orden"),
    (lambda: [sano()], "Villarrica", "archivo_de_otro_volcan")])
def test_controles_del_archivo_entero(tmp_path, recs, volcan, codigo):
    assert codigo in {x[1] for x in _archivo(tmp_path, recs(), volcan)[3]}


@pytest.mark.parametrize("cambio", [{"nti_max": float("nan")}, {D: {"L_hot": float("nan")}}, {"anomaly_pixels": [{"bt_k": float("inf")}]}])
def test_un_valor_no_finito_se_avisa_donde_este(tmp_path, cambio):
    """json de Python acepta NaN; JSON.parse del navegador no, y el tablero de ese volcán no cargaría."""
    nuevos = _archivo(tmp_path, [_otro(), sembrar(cambio)])[3]
    assert [(x[1], x[4]) for x in nuevos] == [("valor_no_finito", "2026-12-20 05:42")]


def test_un_record_ilegible_no_tumba_el_control(tmp_path):
    nuevos = _archivo(tmp_path, [_otro(), sembrar({"t_max_k": "x"}), "basura"])[3]
    assert [x[1] for x in nuevos] == ["record_ilegible", "record_ilegible"]


def test_una_causa_conocida_deja_de_excusar_si_es_masiva(tmp_path):
    """Un fondo en 0 aislado es D36; en muchas pasadas del mismo volcán es una falla."""
    def r(i):
        m = f"{i + 38:02d}"
        return sembrar({"vrp_mw": 1.266, "t_bg_k": 0.0, "primary_cluster": {"vrp_mw": 1.266}, D: {"L_bk": 0.0},
                        "datetime_utc": f"2026-12-20 05:{m}", "granule": f"VJ102IMG.A2026354.05{m}.021.2026354120000.nc"})
    assert _archivo(tmp_path, [r(i) for i in range(5)])[3] == []
    assert "causa_conocida_demasiado_frecuente" in {x[1] for x in _archivo(tmp_path, [r(i) for i in range(6)])[3]}


def _meses(quitar=(), por_mes=20):
    """Records mínimos de Aqua, de marzo de 2025 a noviembre de 2026."""
    ms = [(2025, m) for m in range(3, 13)] + [(2026, m) for m in range(1, 12)]
    return [("MODIS_AQUA", f"{a}-{m:02d}") for a, m in ms if (a, m) not in quitar for _ in range(por_mes)]


def test_un_mes_que_perdio_sus_records_se_avisa():
    from collections import Counter
    f = lambda pares, corpus="mirova_equivalent": cd.meses_pobres(corpus, Counter(pares), "2025-02", AHORA, {**CESES, **{
        s: datetime(2025, 2, 1) for s in cd.PREFIJOS.values() if s != "MODIS_AQUA"}})
    assert f(_meses()) == []
    assert f(_meses({(2026, 7)})) == [("MODIS_AQUA", "2026-07: 0 records")]
    assert len(f(_meses(por_mes=5))) == 21
    assert f(_meses({(2026, 11)}), "historia_34") == [], "la historia termina el 2-nov"
    assert len(f([])) == 21, "un satélite entero que falta"


def test_un_archivo_sano_no_da_nada(tmp_path):
    assert _archivo(tmp_path, [_otro(), sano()])[3] == []


def test_la_lista_de_conocidos_excusa_solo_ese_record(tmp_path):
    r = sembrar({"sensor_zenith_deg": 75.0})
    clave = ("mirova_equivalent", "angulo_imposible", "Lascar", "VIIRS_NOAA20", "2026-12-20 05:42")
    _, _, _, nuevos, explicados, usados = _archivo(tmp_path, [r], conocidos={clave: {"sensor_zenith_deg": 75.0}})
    assert nuevos == [] and explicados == {"angulo_imposible: lista": 1} and usados == {clave}
    assert _archivo(tmp_path, [{**_otro(), "sensor_zenith_deg": 75.0}], conocidos={clave: {"sensor_zenith_deg": 75.0}})[3] != []


def test_un_caso_conocido_que_cambia_de_valores_vuelve_a_avisar(tmp_path):
    """S245 (R19-A-07): lo revisado fue una inclinación de 75 grados; con 250, sin ángulo o con otro defecto es algo nuevo."""
    clave = ("mirova_equivalent", "angulo_imposible", "Lascar", "VIIRS_NOAA20", "2026-12-20 05:42")
    con = {clave: {"sensor_zenith_deg": 75.0, "solar_azimuth_deg": 150.0}}
    f = lambda **c: [x[1] for x in _archivo(tmp_path, [sembrar({"sensor_zenith_deg": 75.0, **c})], conocidos=con)[3]]
    assert f() == [], "control: el mismo caso sigue excusado"
    assert f(processed_utc="2026-12-22T09:00:00Z") == [], "volver a escribirlo igual no avisa"
    assert f(sensor_zenith_deg=250.0) == f(sensor_zenith_deg=None) == f(solar_azimuth_deg=None) == ["angulo_imposible"]
    assert f(solar_zenith_deg=100.0) == ["sol_fuera_de_efemerides"], "el ángulo excusado no tapa el Sol"
    assert f(**{D: {"dayflag": 1}}) == ["dia_y_noche_cambiados"]


@pytest.mark.parametrize("grupo", [{"campos": [], "casos": [["Lascar", "S", "h"]]}, {"campos": ["vrp_mw"], "casos": [["Lascar", "S", "h"]]}])
def test_un_caso_conocido_sin_valores_no_se_acepta(tmp_path, grupo):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"grupos": [{"carpeta": "sombra_34", "control": "x", **grupo}]}), encoding="utf-8")
    with pytest.raises(ValueError, match="sin los valores"):
        cd.leer_conocidos(f)


def _arbol(tmp_path, recs, minimos, monkeypatch):
    for f in ("volcanoes.yaml", "pipeline/grillas_mirova.yaml", "scripts/ceses_esperados.json"):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes((RAIZ / f).read_bytes())
    (tmp_path / "data/mirova_equivalent").mkdir(parents=True)
    (tmp_path / "data/mirova_equivalent/Lascar.json").write_text(json.dumps({"volcano": "Lascar", "records": recs}), encoding="utf-8")
    (tmp_path / "vacio.json").write_text('{"grupos": []}', encoding="utf-8")
    monkeypatch.setattr(cd, "CARPETAS", minimos)
    return cd.main(["--raiz", str(tmp_path), "--conocidos", str(tmp_path / "vacio.json"), "--procesos", "1",
                    "--resumen-out", str(tmp_path / "r.txt")])


def test_codigos_de_salida(tmp_path, monkeypatch):
    uno = {"mirova_equivalent": 1}
    assert _arbol(tmp_path / "a", [sano()], uno, monkeypatch) == 0
    assert _arbol(tmp_path / "b", [sembrar({"vrp_mw": 0.9})], uno, monkeypatch) == 1
    assert "potencia_distinta_a_sus_radiancias" in (tmp_path / "b/r.txt").read_text(encoding="utf-8")
    assert _arbol(tmp_path / "c", [sano()], {"mirova_equivalent": 11}, monkeypatch) == 2, "faltan volcanes: sin dato"
    assert _arbol(tmp_path / "d", [], uno, monkeypatch) == 2, "archivo sin records: sin dato"


def test_ceses_lista_y_configuracion_reales():
    assert {"MODIS_TERRA", "VIIRS_SNPP", "VIIRS_SNPP_750"} <= set(CESES) and all(CESES.values())
    grupos = json.loads((RAIZ / "config/controles_datos_conocidos.json").read_text(encoding="utf-8"))["grupos"]
    assert all(len(g["motivo"]) > 30 and g["casos"] and g["carpeta"] in cd.CARPETAS for g in grupos)
    assert sum(v["replica"] for v in VS.values()) == 11
    con = cd.leer_conocidos(RAIZ / "config/controles_datos_conocidos.json")
    assert con and len(con) == sum(len(g["casos"]) for g in grupos)
    # Fijan lo que mira su control: sin uno de estos campos, un defecto en él volvería a quedar tapado.
    mira = {"angulo_imposible": {"sensor_zenith_deg", "solar_zenith_deg", "sensor_azimuth_deg", "solar_azimuth_deg"},
            "alerta_sin_potencia_o_al_reves": {"vrp_mw", "n_anomalous_pixels"},
            "distancia_no_calza_con_la_posicion": {"final_hotspot_lat", "final_hotspot_lon", "final_hotspot_dist_km"}}
    assert all(set(g["campos"]) >= mira[g["control"]] for g in grupos), "un control nuevo en la lista se declara aquí"


def test_el_flujo_solo_lee_y_esta_vigilado():
    f = RAIZ / ".github/workflows/controles-datos.yml"
    y = yaml.safe_load(f.read_text(encoding="utf-8"))
    assert y["permissions"] == {"contents": "read", "issues": "write"} and "on" in y
    pasos = y["jobs"]["controles"]["steps"]
    bajados = pasos[0]["with"]["sparse-checkout"].split()
    assert {f"data/{c}" for c in cd.CARPETAS} | {"config", "pipeline", "scripts", "tests"} <= set(bajados)
    nombre = y["on"]["workflow_run"]["workflows"][0]
    # Sólo donde está la carpeta de flujos completa: en la corrida semanal se baja una parte del repo.
    otro = f.parent / "audit-weekly.yml"
    if otro.exists():
        assert yaml.safe_load(otro.read_text(encoding="utf-8"))["name"] == nombre
    assert "wf: 'controles-datos.yml'" in (RAIZ / "scripts/nrt_monitor_decision.js").read_text(encoding="utf-8")
