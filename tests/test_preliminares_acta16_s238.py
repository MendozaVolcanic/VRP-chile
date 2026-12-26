# -*- coding: utf-8 -*-
"""S238 (acta de la ronda 16 de Codex, decisiones 3, 4, 8 y 9, aprobado por Nicolás el 2026-12-25). Sólo rótulos.

POR QUÉ. (3, R16FAD-102) Que ninguna otra pasada de la noche vea calor en el mismo lugar es un indicio de artefacto sólo
si hubo otra pasada que miró. Sin otra pasada válida no se sabe nada, y el tablero decía lo mismo en los dos casos.
(4, R16FAD-105) Las marcas describen lo que el tablero publica: si el tablero esconde una detección (artefacto, sensor
apagado, sin energía) o la muestra aparte (pasada de día), las marcas nocturnas no pueden contarla. (8, R16FAD-106 y
V16-B-701) El radio de la clase se mide desde el centro de la grilla de MIROVA cuando el record lo dice; el archivo no
decía desde dónde y dibujaba el círculo en el cráter. (9, R16FAD-107) La energía acumulada no integra entre pasadas.

LAS DOS PREGUNTAS DEL INSTRUMENTO. ¿Fallarían con el defecto? Sí: cada prueba cae sobre el código anterior. ¿Pueden dar
verde sin mirar? No: el predicado se corre con node sobre copias alteradas de index.html, y la copia sin alterar publica.
"""
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
NODE = shutil.which("node")
requiere_node = pytest.mark.skipif(NODE is None, reason="sin node")


def _mod(nombre, archivo):
    s = importlib.util.spec_from_file_location(nombre, RAIZ / "scripts" / archivo)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


M = _mod("marcas_s238", "build_marcas_preliminares.py")
A = _mod("archivo_s238", "build_archivo_json.py")
LAT, LON = -20.73, -68.55


# ---------- decisión 3: sin otra pasada y sin réplica son cosas distintas ----------
def _rec(dt, sensor="VIIRS_NOAA20", lat=LAT, vrp=0.1, vacio=None):
    return {"datetime_utc": dt, "sensor": sensor, "primary_cluster": {"vrp_mw": vrp},
            "anomaly_pixels": [{"lat": lat, "lon": LON}] if vrp else [], "diag_codigo_mirova": {"motivo_vacio": vacio}}


def test_sin_replica_exige_otra_pasada_que_miro():
    base = _rec("2026-05-01 06:00")
    otra_banda = _rec("2026-05-01 06:00", "VIIRS_NOAA20_750")
    invalida = _rec("2026-05-01 07:40", "VIIRS_NOAA21", vacio="escena_invalida")
    otra_noche = _rec("2026-05-02 06:00", "VIIRS_NOAA21")
    assert M.sin_replica(LAT, LON, base, [base, otra_banda, invalida, otra_noche]) is None, "nadie más miró esa noche"
    sin_calor = _rec("2026-05-01 07:40", "VIIRS_NOAA21", vrp=0)
    lejos = _rec("2026-05-01 07:40", "VIIRS_NOAA21", lat=LAT + 0.05)
    assert M.sin_replica(LAT, LON, base, [base, sin_calor]) is True
    assert M.sin_replica(LAT, LON, base, [base, lejos]) is True
    assert M.sin_replica(LAT, LON, base, [base, sin_calor, _rec("2026-05-01 08:30", "VIIRS_SNPP")]) is False


@requiere_node
def test_el_tablero_rotula_distinto_cada_caso():
    J = {"detecciones": {"Antuco|a|S": {"sin_replica": True, "sin_otra_pasada": False},
                         "Antuco|b|S": {"sin_replica": None, "sin_otra_pasada": True},
                         "Antuco|c|S": {"sin_replica": False, "sin_otra_pasada": False}}}
    js = ("const E = require(" + json.dumps(str(FRONT / "evaluacion_preliminares.js")) + "), J = " + json.dumps(J) + ";"
          "const v = {name: 'Antuco', fuente: 'sombra_34'};"
          "console.log(JSON.stringify(['a', 'b', 'c'].map(t => { const r = {datetime_utc: t, sensor: 'S'};"
          " return [E.sinReplica(J, v, r), E.marcasDeteccion(J, v, r).map(x => x.corto), E.htmlMarcas(J, v, r)]; })));")
    a, b, c = json.loads(subprocess.run([NODE, "-e", js], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert a[:2] == [True, ["no se repitió esa noche"]]
    assert b[:2] == [False, ["sin otra pasada esa noche"]]
    assert "Sin otra pasada esa noche" in b[2] and "réplica" not in b[2]
    assert c == [False, [], ""]


# ---------- decisión 4: el predicado usa los filtros del tablero ----------
def _det(dt="2026-03-01 06:00", sensor="VIIRS_NOAA20", vrp=0.05, **extra):
    r = {"datetime_utc": dt, "sensor": sensor, "via_codigo_mirova": True, "vrp_mw": vrp, "sensor_zenith_deg": 5.0,
         "t_bg_k": 270.0, "t_max_k": 300.0, "distance_class": None, "diag_codigo_mirova": {"motivo_vacio": None},
         "primary_cluster": {"vrp_mw": vrp, "centroid_dist_km": 0.5, "centroid_lat": LAT, "centroid_lon": LON, "n_pixels": 1},
         "anomaly_pixels": [{"lat": LAT, "lon": LON, "bt_k": 300.0, "vrp_mw": vrp}]}
    r.update(extra)
    return r


def _datos(tmp_path, recs):
    d = tmp_path / "data"
    (d / "sombra_34").mkdir(parents=True)
    (d / "sombra_34" / "Irruputuncu.json").write_text(json.dumps({"records": recs}), encoding="utf-8")
    return d


def _front(tmp_path, viejo=None, nuevo=None):
    if viejo is None:
        return FRONT
    f = tmp_path / "frontend"
    f.mkdir()
    for n in ("cambio_detector.js", "diurno.js", "agua.js", "volcanes.js"):
        shutil.copy(FRONT / n, f / n)
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    assert src.count(viejo) == 1, viejo
    (f / "index.html").write_text(src.replace(viejo, nuevo), encoding="utf-8")
    return f


ARTEFACTO = "function isThermalArtifact(r, innerKm = 10) {"


@requiere_node
def test_control_sin_alterar_publica(tmp_path):
    assert len(M.correr_predicado(_datos(tmp_path, [_det()]), _front(tmp_path))["filas"]) == 1


@requiere_node
def test_el_artefacto_termico_que_esconde_el_tablero_no_se_marca(tmp_path):
    # anterior a la vía, píxel más caliente bajo 0 °C y 50 MW: la firma de cirrus de isCirrusArtifact
    frio = _det("2026-03-02 06:00", vrp=50.0, via_codigo_mirova=None, t_max_k=260.0)
    filas = M.correr_predicado(_datos(tmp_path, [_det(), frio]), _front(tmp_path))["filas"]
    assert [f["datetime_utc"] for f in filas] == ["2026-03-01 06:00"]


@requiere_node
def test_mutante_que_esconde_todo_detiene_el_guion(tmp_path):
    # si el tablero escondiera todo, las marcas no pueden seguir saliendo como si nada
    f = _front(tmp_path, ARTEFACTO, ARTEFACTO + " return true;")
    with pytest.raises(RuntimeError, match="control"):
        M.correr_predicado(_datos(tmp_path, [_det()]), f)


@requiere_node
def test_mutante_que_no_esconde_artefactos_detiene_el_guion(tmp_path):
    f = _front(tmp_path, ARTEFACTO, ARTEFACTO + " return false;")
    with pytest.raises(RuntimeError, match="control"):
        M.correr_predicado(_datos(tmp_path, [_det()]), f)


@requiere_node
def test_sensor_apagado_por_defecto_en_el_tablero_no_se_marca(tmp_path):
    f = _front(tmp_path, '"vrp_sensors_v3", { MODIS: true,', '"vrp_sensors_v3", { MODIS: false,')
    filas = M.correr_predicado(_datos(tmp_path, [_det(), _det("2026-03-02 06:00", "MODIS_AQUA")]), f)["filas"]
    assert [x["sensor"] for x in filas] == ["VIIRS_NOAA20"]


@requiere_node
def test_filtro_que_ya_no_existe_detiene_el_guion(tmp_path):
    f = _front(tmp_path, "function isValidDetection(r) {", "function esValida(r) {")
    with pytest.raises(RuntimeError, match="isValidDetection"):
        M.correr_predicado(_datos(tmp_path, [_det()]), f)


@requiere_node
def test_el_dia_no_entra_a_las_marcas_nocturnas(tmp_path):
    # 18:00 UTC es pleno día en Irruputuncu; la noche siguiente cae en la misma «noche» (fecha UTC menos 12 h)
    dia = _det("2026-03-01 18:00", "VIIRS_NOAA21")
    J = M.armar(_datos(tmp_path, [_det("2026-03-02 06:00"), dia]), FRONT)
    assert list(J["detecciones"]) == ["Irruputuncu|2026-03-02 06:00|VIIRS_NOAA20"]
    d = J["detecciones"]["Irruputuncu|2026-03-02 06:00|VIIRS_NOAA20"]
    assert d["sin_otra_pasada"] is True and d["sin_replica"] is None, "la pasada de día no es réplica nocturna"


# ---------- decisión 8: origen de la clase en el archivo ----------
VOLC = {"name": "Lascar", "display_name": "Láscar", "lat": -23.369, "lon": -67.732, "vent_lat": -23.36293,
        "vent_lon": -67.731416, "inner_radius_km": 5}
CENTRO = {"origen_dist_clase": "centro_grilla_x0y0", "origen_clase_lat": -23.37001, "origen_clase_lon": -67.73}


def test_columna_con_el_origen_de_la_clase():
    con = dict(zip(A.COLUMNAS, A.fila(_det(distance_class="summit", **CENTRO), VOLC, preliminar=False)))
    sin = dict(zip(A.COLUMNAS, A.fila(_det(distance_class="summit"), VOLC, preliminar=False)))
    assert con["origen_dist_clase"] == "centro_grilla_x0y0" and sin["origen_dist_clase"] == ""
    assert con["class"] == sin["class"] == 1, "la columna no reclasifica"
    assert (con["Volc_LAT"], con["Volc_LON"]) == (-23.36293, -67.731416), "Max_Dist sigue midiendo desde el cráter"


def test_el_documento_trae_el_centro_solo_si_el_record_lo_trae():
    assert A.centro_clase([_det(), _det(**CENTRO)]) == [-23.37001, -67.73]
    assert A.centro_clase([_det()]) is None
    assert A.centro_clase([_det(origen_dist_clase="centro_grilla_x0y0")]) is None, "sin coordenadas no se inventa"
    assert A.centro_clase([_det(origen_clase_lat=-23.37001, origen_clase_lon=-67.73)]) is None, "sin declarar el origen, no"


HTML = (FRONT / "archivo.html").read_text(encoding="utf-8")


def test_el_circulo_va_en_el_centro_de_la_clase():
    f = HTML[HTML.index("function dibujarMapa(sets) {"):HTML.index("function tabla(")]
    assert re.search(r"L\.circle\(origenClase,", f) and "sets[0].doc.centro_clase" in f
    assert f.count("leyCirculo") == 3, "las dos vistas del mapa dicen desde dónde se mide el círculo"


def test_el_generador_escribe_el_centro_en_el_documento(tmp_path):
    d = tmp_path / "data"
    (d / "mirova_equivalent").mkdir(parents=True)
    for v in A.ONCE:
        extra = CENTRO if v == "Lascar" else {}
        (d / "mirova_equivalent" / f"{v}.json").write_text(json.dumps({"records": [_det(**extra)]}), encoding="utf-8")
    (tmp_path / "v.yaml").write_text("volcanoes:\n- name: Lascar\n", encoding="utf-8")
    assert A.main(["--data", str(d), "--volcanes", str(tmp_path / "v.yaml"), "--salida", str(tmp_path / "s")]) == 0
    doc = {v: json.loads((tmp_path / "s" / f"{v}.json").read_text(encoding="utf-8"))["centro_clase"] for v in ("Lascar", "Isluga")}
    assert doc == {"Lascar": [-23.37001, -67.73], "Isluga": None}


@requiere_node
def test_el_mapa_dibuja_y_explica_el_circulo():
    f = HTML[HTML.index("function dibujarMapa(sets) {"):HTML.index("function tabla(")]
    js = '''const cir = [], ley = {textContent: ""}, $ = () => ley, CLASES_VRP = [], nombreSensor = x => x, colorVrp = x => x;
let mapa = {setView() {}}, capa = null, modoMapa = "puntos";
const capaFalsa = {addTo() { return this; }, bindTooltip() { return this; }, remove() {}};
const L = {layerGroup: () => capaFalsa, circle: (c, o) => { cir.push([c, o.radius]); return capaFalsa; },
  circleMarker: (c, o) => { if (o.color) cir.push([c]); return capaFalsa; }, rectangle: () => capaFalsa};
const VOLCANOES_ALL = [{name: "Lascar", lat: 1, lon: 2, vent_lat: 3, vent_lon: 4, inner_radius_km: 5}];
''' + f + '''
const fila = {Volc_LAT: 3, Volc_LON: 4, LAT: 3, LON: 4, VRP: 1e6, timeUTC: ""};
const ver = (doc, filas, preliminar, modo) => { cir.length = 0; modoMapa = modo; dibujarMapa([{name: "Lascar", doc, filas, preliminar}]); return [...cir, ley.textContent]; };
console.log(JSON.stringify([ver({centro_clase: [7, 8]}, [fila], false, "puntos"), ver({centro_clase: null}, [fila], true, "grilla"), ver({centro_clase: null}, [], false, "puntos")]));'''
    con, sin, vacio = json.loads(subprocess.run([NODE, "-e", js], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert con[:2] == [[[7, 8], 5000], [[3, 4]]] and "desde el centro de la grilla de MIROVA. Punto blanco: cráter." in con[2]
    assert sin[:2] == [[[3, 4], 5000], [[3, 4]]] and "desde el punto blanco. Punto blanco: posición del catálogo." in sin[2]
    assert vacio[0] == [[3, 4], 5000], "sin filas, el punto blanco sigue siendo el cráter que dice la leyenda"


@requiere_node
def test_las_tasas_por_cenit_no_cuentan_el_dia(tmp_path, monkeypatch):
    vistas = []
    real = M.contar_pasadas_v375
    monkeypatch.setattr(M, "contar_pasadas_v375", lambda recs: vistas.append(sorted(k[0] for k in recs)) or real(recs))
    M.armar(_datos(tmp_path, [_det("2026-03-02 06:00"), _det("2026-03-01 18:00", "VIIRS_NOAA21")]), FRONT)
    assert [v for v in vistas if v] == [["2026-03-02 06:00"]]


def test_el_aviso_cuenta_bien_las_columnas_propias():
    assert len(A.COLUMNAS) - 19 == 5 and "más cinco nuestras al final" in HTML


# ---------- decisión 9 ----------
def test_el_panel_de_energia_dice_que_suma_maximos_diarios():
    panel = re.search(r"<h3>Energía acumulada \(J\)</h3>.*?</section>", HTML, re.S).group(0)
    assert "suma el máximo de cada día" in panel and "no integra" in panel


def test_textos_limpios():
    for p in (FRONT / "evaluacion_preliminares.js", FRONT / "archivo.html", Path(__file__)):
        s = p.read_text(encoding="utf-8")
        assert chr(0x2014) not in s and chr(0x2013) not in s, p.name
