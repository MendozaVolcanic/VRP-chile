# -*- coding: utf-8 -*-
"""S209 (pedido de Nicolás, 2026-12-02: «necesitamos tener kmz para descargar de los pixeles de las anomalias»):
el mapa del volcán baja un KMZ con un polígono por píxel alertado, para abrirlo en Google Earth.

POR QUÉ. El turno de OVDAS quiere ver sobre la topografía qué terreno cubrió cada píxel que alertó: un flujo, una
fumarola, un lago tibio. La vía «código MIROVA» no mide en la geometría de barrido: interpola cada gránulo a la grilla
UTM fija de MIROVA por volcán (pipeline/grillas_mirova.yaml; celdas de 1000, 750 y 375 m) y guarda en cada record el
centro de cada celda alertada. Un píxel es entonces un cuadrado de esa grilla UTM, girado respecto del norte
geográfico por la convergencia de meridianos (1 a 2 grados en Chile). frontend/kmz_pixeles.js arma ese cuadrado en el
navegador, sin dato nuevo en el record: sólo display, ningún valor publicado cambia.

QUÉ FIJA, ejecutando el módulo en node:
(1) esquinasCelda reproduce, a menos de 0,5 m, las esquinas exactas de la celda que calcula pyproj desde la grilla de
    MIROVA, en zona 19 (Chillán, MODIS), zona 18 (Chaitén, VIIRS 375) y en el norte (Isluga, VIIRS 750).
(2) zonaUtm(centro_lon) da la zona del EPSG de la grilla en los 45 volcanes.
(3) kml() da un XML válido con un Placemark por píxel, su hora (TimeStamp) y los datos que pide el turno (VRP de la
    pasada, temperatura de brillo, distancia al cráter, sensor, satélite, lado de la celda, versión y detector).
(4) kmz() es un zip que Python abre, con doc.kml y CRC correcto.
(5) index.html carga el módulo en la línea de los módulos de display (guard G8) y el mapa tiene los botones.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Sí: sin el giro por convergencia el error en
Chillán MODIS supera 5 m (control explícito); un nombre con «&» sin escapar rompe el XML (control). (2) ¿Podría pasar
sin mirar nada? `_node` exige returncode 0 y el número de polígonos se compara con el del record real.
"""
import io
import json
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "kmz_pixeles.js"
GRILLAS = RAIZ / "pipeline" / "grillas_mirova.yaml"
KML_NS = "{http://www.opengis.net/kml/2.2}"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(cuerpo):
    js = "const K = require(" + json.dumps(str(MODULO)) + ");\n" + cuerpo
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _grillas():
    yaml = pytest.importorskip("yaml")
    return yaml.safe_load(GRILLAS.read_text(encoding="utf-8"))["volcanes"]


def _celda_exacta(volcan, paso, fila, col):
    """Centro y esquinas (SO, SE, NE, NO) de la celda (fila, col) de la grilla de MIROVA, con la regla de
    pipeline/mirova_v750_codigo.py (grilla_del_volcan y latlon_de: fila 0 al norte)."""
    pyproj = pytest.importorskip("pyproj")
    g = _grillas()[volcan]
    n = int(math.floor(50000 / paso)) + 1
    ul_x = g["x0"] - 25000 - paso / 2
    ul_y = g["y0"] - 25000 + (n - 1) * paso + paso / 2
    t = pyproj.Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True)
    x0, x1 = ul_x + paso * col, ul_x + paso * (col + 1)
    y1, y0 = ul_y - paso * fila, ul_y - paso * (fila + 1)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    centro = t.transform(cx, cy)
    esquinas = [t.transform(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return g, centro, esquinas


def _dist_m(a, b):
    """Distancia en metros entre dos (lon, lat) cercanos (equirectangular sobre WGS84, basta a esta escala)."""
    lat = math.radians((a[1] + b[1]) / 2)
    # Radios de WGS84 en la latitud media: el error de esta distancia es de milímetros a la escala de una celda.
    a_, e2 = 6378137.0, 6.69437999014e-3
    s2 = math.sin(lat) ** 2
    m = a_ * (1 - e2) / (1 - e2 * s2) ** 1.5
    nn = a_ / math.sqrt(1 - e2 * s2)
    dy = math.radians(a[1] - b[1]) * m
    dx = math.radians(a[0] - b[0]) * nn * math.cos(lat)
    return math.hypot(dx, dy)


def _error_max_m(volcan, paso, girar=True):
    g, centro, exactas = _celda_exacta(volcan, paso, 20, 30)
    lon0 = (int((g["centro_lon"] + 180) // 6) + 1) * 6 - 183
    out = _node("console.log(JSON.stringify(K.esquinasCelda(%r, %r, %r, %r, %s)))"
                % (centro[1], centro[0], paso, lon0, "true" if girar else "false"))
    assert len(out) == 5 and out[0] == out[4], "anillo cerrado de 4 esquinas"
    return max(min(_dist_m(e, c) for c in out[:4]) for e in exactas)


@necesita_node
@pytest.mark.parametrize("volcan,paso", [("NevadosDeChillan", 1000), ("Chaiten", 375), ("Isluga", 750)])
def test_esquinas_iguales_a_la_grilla_de_mirova(volcan, paso):
    assert _error_max_m(volcan, paso) < 0.5


@necesita_node
def test_control_sin_giro_el_error_se_ve():
    assert _error_max_m("NevadosDeChillan", 1000, girar=False) > 5


@necesita_node
def test_zona_utm_igual_a_la_de_la_grilla_en_los_45():
    g = _grillas()
    lons = {k: v["centro_lon"] for k, v in g.items()}
    zonas = _node("console.log(JSON.stringify(Object.fromEntries(Object.entries(%s).map(([k, l]) => [k, K.zonaUtm(l)]))))"
                  % json.dumps(lons))
    assert len(zonas) == 55   # S212: más los 10 de la etapa 1 de los 87
    assert {k: z for k, z in zonas.items() if z != g[k]["epsg"] - 32700} == {}


def _ultima_con_pixeles(volcan="NevadosDeChillan"):
    ruta = RAIZ / "data" / "mirova_equivalent" / f"{volcan}.json"
    if not ruta.exists():
        pytest.skip(f"sin {ruta.name} en este checkout")
    recs = json.loads(ruta.read_text(encoding="utf-8"))["records"]
    return [r for r in recs if r.get("anomaly_pixels") and r.get("via_codigo_mirova")][-1]


def _kml_de(tmp_path, pasadas, volcan):
    arch = tmp_path / "entrada.json"
    arch.write_text(json.dumps({"pasadas": pasadas, "volcan": volcan}), encoding="utf-8")
    js = ("const e = JSON.parse(require('fs').readFileSync(%s, 'utf8'));\n"
          "console.log(JSON.stringify(K.kml(e.pasadas, {volcan: e.volcan, generado: '2026-12-02 19:00 UTC'})));"
          % json.dumps(str(arch)))
    return _node(js)


@necesita_node
def test_kml_un_poligono_por_pixel_con_sus_datos(tmp_path):
    r = _ultima_con_pixeles()
    volcan = {"name": "NevadosDeChillan", "label": "Nevados de Chillán", "lat": -36.863, "lon": -71.377}
    texto = _kml_de(tmp_path, [{"record": r, "vrpMw": 8.821, "via": True, "ladoKm": 1.0}], volcan)
    raiz = ET.fromstring(texto)
    marcas = [p for p in raiz.iter(KML_NS + "Placemark") if p.find(KML_NS + "Polygon") is not None]
    assert len(marcas) == len(r["anomaly_pixels"])
    datos = {d.get("name") for d in marcas[0].iter(KML_NS + "Data")}
    assert {"fecha_utc", "sensor", "satelite", "vrp_pasada_mw", "n_pixeles_pasada", "bt_k", "bt_c", "dist_crater_km",
            "lado_celda_m", "version_producto", "granulo", "detector"} <= datos
    assert marcas[0].find(f"{KML_NS}TimeStamp/{KML_NS}when").text == r["datetime_utc"].replace(" ", "T") + ":00Z"
    valores = {d.get("name"): d.find(KML_NS + "value").text for d in marcas[0].iter(KML_NS + "Data")}
    assert valores["vrp_pasada_mw"] == "8.821" and valores["lado_celda_m"] == "1000"
    anillo = marcas[0].find(f".//{KML_NS}coordinates").text.split()
    assert len(anillo) == 5 and anillo[0] == anillo[-1]


def _datos(marca):
    return {d.get("name"): d.find(KML_NS + "value").text for d in marca.iter(KML_NS + "Data")}


def _poligonos(texto):
    raiz = ET.fromstring(texto)
    return [p for p in raiz.iter(KML_NS + "Placemark") if p.find(KML_NS + "Polygon") is not None]


@necesita_node
@pytest.mark.parametrize("sensor,paso", [("MODIS_AQUA", 1000), ("VIIRS_NOAA21_750", 750), ("VIIRS_NOAA21", 375)])
def test_el_archivo_trae_las_celdas_exactas_de_la_grilla(tmp_path, sensor, paso):
    """S209 (verificador limpio, hallazgo 2): lo que se prueba es el KML que baja el turno, no sólo la función de
    geometría. Cada esquina escrita, en orden lon,lat, a menos de 1,5 m de la esquina exacta de su celda (fila, col)
    de la grilla de MIROVA (el centro del record viene redondeado a 1e-5°, ~1 m). Mata: lat,lon al revés, kml() sin
    giro (17 m en MODIS), meridiano central de la zona vecina, lado equivocado."""
    ruta = RAIZ / "data" / "mirova_equivalent" / "NevadosDeChillan.json"
    if not ruta.exists():
        pytest.skip("sin el JSON de Chillán en este checkout")
    recs = json.loads(ruta.read_text(encoding="utf-8"))["records"]
    r = [x for x in recs if x["sensor"] == sensor and x.get("anomaly_pixels") and x.get("via_codigo_mirova")][-1]
    volcan = {"name": "NevadosDeChillan", "label": "Nevados de Chillán", "lat": -36.863, "lon": -71.377}
    texto = _kml_de(tmp_path, [{"record": r, "vrpMw": r["vrp_mw"], "via": True, "ladoKm": paso / 1000}], volcan)
    marcas = _poligonos(texto)
    assert len(marcas) == len(r["anomaly_pixels"])
    for marca, px in zip(marcas, r["anomaly_pixels"]):
        _, centro, exactas = _celda_exacta("NevadosDeChillan", paso, px["fila"], px["col"])
        assert _dist_m(centro, (px["lon"], px["lat"])) < 1.5, "la fila y columna del record no son su celda"
        escritas = [tuple(map(float, s.split(",")[:2])) for s in marca.find(f".//{KML_NS}coordinates").text.split()]
        assert len(escritas) == 5 and escritas[0] == escritas[-1]
        assert max(min(_dist_m(e, c) for c in escritas[:4]) for e in exactas) < 1.5
        d = _datos(marca)
        # S212: bt_c se compara con tolerancia de medio decimal. El tablero redondea con toFixed de JS y la prueba con
        # Python; en el borde (287,40 K = 14,25 °C, Chillán VIIRS NOAA-21 del 2026-12-05) uno da 14,3 y el otro 14,2.
        # Una fórmula equivocada (sin restar, o con 273 en vez de 273,15) sigue cayendo.
        assert d["bt_k"] == f"{px['bt_k']:.2f}"
        assert abs(float(d["bt_c"]) - (px["bt_k"] - 273.15)) <= 0.05 + 1e-9, (d["bt_c"], px["bt_k"])
        assert d["dist_crater_km"] == f"{px['dist_km']:.2f}"
        assert d["n_pixeles_pasada"] == str(len(r["anomaly_pixels"])) and d["lado_celda_m"] == str(paso)


@necesita_node
def test_la_distancia_se_mide_desde_el_vent_y_el_kmz_lo_marca(tmp_path):
    """S209 (verificador limpio, hallazgo 1): el pipeline mide dist_km desde el vent de volcanoes.yaml
    (pipeline/mirova_v750_codigo.py, posicion_de con vent_lat/vent_lon), que en Puyehue-Cordón Caulle está a 7,6 km del
    centro del tablero. El KMZ marca ese punto y dice desde dónde mide; sin vent distinto, un solo punto."""
    r = _ultima_con_pixeles()
    pcc = {"name": "PuyehueCordonCaulle", "label": "PCC", "lat": -40.590, "lon": -72.117,
           "vent_lat": -40.525499, "vent_lon": -72.146137}
    texto = _kml_de(tmp_path, [{"record": r, "vrpMw": 1.0, "via": True, "ladoKm": 1.0}], pcc)
    raiz = ET.fromstring(texto)
    puntos = [p for p in raiz.iter(KML_NS + "Placemark") if p.find(KML_NS + "Point") is not None]
    coords = [p.find(f".//{KML_NS}coordinates").text.strip() for p in puntos]
    assert any(c.startswith("-72.146137,-40.525499") for c in coords), "falta el punto desde el que se mide"
    assert any(c.startswith("-72.117,-40.59") for c in coords)
    assert "desde el cráter de referencia" in texto
    # control: sin vent, un solo punto (el centro), que es también el de la distancia
    sin_vent = _kml_de(tmp_path, [{"record": r, "vrpMw": 1.0, "via": True, "ladoKm": 1.0}],
                       {"name": "X", "label": "X", "lat": -36.863, "lon": -71.377})
    assert len([p for p in ET.fromstring(sin_vent).iter(KML_NS + "Placemark") if p.find(KML_NS + "Point") is not None]) == 1


@necesita_node
def test_dia_y_fondo_sin_estimar(tmp_path):
    """S209 (verificador, gravedad 2): una pasada de día lo dice (reflejo solar) y un fondo 0 K o nulo sale vacío, como
    «sin fondo» en el tablero (fondoMedidoK), no como 0,00 K. Control: un fondo real se escribe."""
    r = dict(_ultima_con_pixeles())
    volcan = {"name": "X", "label": "X", "lat": -36.863, "lon": -71.377}
    dia = dict(r, _diurna=True, t_bg_k=0.0)
    d = _datos(_poligonos(_kml_de(tmp_path, [{"record": dia, "vrpMw": 1.0, "via": True, "ladoKm": 1.0}], volcan))[0])
    assert d["pasada_de_dia"] == "sí" and d["fondo_k"] in ("", None)
    noche = dict(r, _diurna=False, t_bg_k=250.5)
    texto = _kml_de(tmp_path, [{"record": noche, "vrpMw": 1.0, "via": True, "ladoKm": 1.0}], volcan)
    d2 = _datos(_poligonos(texto)[0])
    assert d2["pasada_de_dia"] == "no" and d2["fondo_k"] == "250.50"
    assert "reflejo solar" not in texto


@necesita_node
def test_kml_escapa_el_texto(tmp_path):
    r = _ultima_con_pixeles()
    volcan = {"name": "X", "label": "Volcán <A> & B", "lat": -36.863, "lon": -71.377}
    texto = _kml_de(tmp_path, [{"record": r, "vrpMw": 1.0, "via": True, "ladoKm": 1.0}], volcan)
    assert "Volcán &lt;A&gt; &amp; B" in texto
    ET.fromstring(texto)


@necesita_node
def test_kmz_es_un_zip_que_se_abre(tmp_path):
    r = _ultima_con_pixeles()
    arch = tmp_path / "entrada.json"
    arch.write_text(json.dumps(r), encoding="utf-8")
    out = _node(("const r = JSON.parse(require('fs').readFileSync(%s, 'utf8'));\n"
                 "const p = [{record: r, vrpMw: 8.821, via: true, ladoKm: 1.0}];\n"
                 "const o = {volcan: {name: 'NevadosDeChillan', label: 'Nevados de Chillán', lat: -36.863, lon: -71.377},"
                 " generado: '2026-12-02 19:00 UTC'};\n"
                 "console.log(JSON.stringify({zip: Buffer.from(K.kmz(p, o)).toString('base64'), kml: K.kml(p, o),"
                 " crc: K.crc32(Buffer.from('123456789'))}));") % json.dumps(str(arch)))
    import base64
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(out["zip"])))
    assert z.namelist() == ["doc.kml"]
    assert z.testzip() is None
    assert z.read("doc.kml").decode("utf-8") == out["kml"]
    assert out["crc"] == 0xCBF43926


@necesita_node
def test_nombre_de_archivo():
    out = _node('console.log(JSON.stringify([K.nombreArchivo("Nevados de Chillán", "pasada", "2026-12-02 08:25"), '
                'K.nombreArchivo("Puyehue-Cordón Caulle", "periodo", "2026-12-02 19:04:33")]))')
    assert out == ["VRP_Nevados_de_Chillan_pasada_20261202_0825.kmz",
                   "VRP_Puyehue-Cordon_Caulle_periodo_20261202_1904.kmz"]


def test_index_carga_el_modulo_y_tiene_los_botones():
    texto = (FRONT / "index.html").read_text(encoding="utf-8")
    lineas = texto.splitlines()
    con = [i for i, l in enumerate(lineas, 1) if 'src="kmz_pixeles.js"' in l]
    con_cobertura = [i for i, l in enumerate(lineas, 1) if 'src="cobertura.js"' in l]
    assert con == con_cobertura, "kmz_pixeles.js debe cargarse en la misma línea que cobertura.js (guard G8)"
    assert 'pixeles-kmz' in texto and "KmzPixeles.kmz(" in texto
