# -*- coding: utf-8 -*-
"""S226: el panel «Últimas 10 pasadas» deja bajar cada miniatura (PNG) y un KMZ de las pasadas marcadas, con la escena
de cada una puesta en Google Earth bajo sus píxeles alertados.

POR QUÉ. MIROVA ofrece el TIF y el KMZ sólo de la última pasada. El turno quiere ver, sobre la topografía, si había
nubes o si la escena quedó cortada en el borde de la franja bajo los píxeles que alertaron. La miniatura es el NTI de la
grilla UTM fija de MIROVA del volcán (pipeline/grillas_mirova.yaml), así que su lugar en el terreno sale de las cuatro
esquinas de esa grilla; el navegador no tiene pyproj, y scripts/generar_esquinas_grillas.py las deja calculadas en
frontend/esquinas_grillas.js. Sólo display: ninguna detección ni valor publicado cambia.

QUÉ FIJA:
(1) frontend/esquinas_grillas.js está al día con el yaml y sus esquinas son el borde exterior de la grilla, a menos de
    5 cm de un cálculo independiente con pyproj, en los volcanes del yaml y las tres familias; control: el centro de la
    celda extrema queda a más de un tercio de paso (la prueba distingue borde de centro).
(2) Cubre todo volcán con miniaturas, con el mismo n de celdas que el índice.
(3) kmz_pixeles.js arma un zip de varios archivos que Python abre (CRC correcto) y un KML con un GroundOverlay por
    escena (gx:LatLonQuad con las esquinas, transparencia, antes que los polígonos de la carpeta) y la nota de la pasada.
(4) miniaturas.js: cada tarjeta con imagen trae «⭳ PNG» y una casilla; la casilla «todas» marca todas; el botón
    «⭳ KMZ de las marcadas» existe; una pasada sin imagen va sólo con píxeles y el KMZ lo dice; sin record del tablero,
    sin polígonos y lo dice; el nombre del PNG sigue el criterio de KmzPixeles.nombreArchivo.
(5) index.html carga esquinas_grillas.js en la línea de los módulos (guard G8) y pasa a montar la conversión del record
    del mapa (pixelesMedidos y eqVrp, sin copia: A102).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Sí: las esquinas se comparan contra pyproj con
control de borde contra centro; el KML se parsea con ElementTree (un gx: sin namespace lo rompe) y el zip lo abre
zipfile. (2) ¿Podría pasar sin mirar nada? _node exige returncode 0 y cada caso exige conteos exactos.
"""
import base64
import io
import json
import math
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
ESQUINAS = FRONT / "esquinas_grillas.js"
KMZ = FRONT / "kmz_pixeles.js"
MINI = FRONT / "miniaturas.js"
GRILLAS = RAIZ / "pipeline" / "grillas_mirova.yaml"
KML_NS = "{http://www.opengis.net/kml/2.2}"
GX_NS = "{http://www.google.com/kml/ext/2.2}"
PASOS = {"VIIRS375": 375.0, "VIIRS750": 750.0, "MODIS": 1000.0}

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el frontend se prueba con node")


def _node(js, entrada=None):
    r = subprocess.run(["node", "-e", js], input=json.dumps(entrada or {}), capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _esquinas_js():
    return _node("process.stdout.write(JSON.stringify(require(" + json.dumps(str(ESQUINAS)) + ")));")


def _dist_m(a, b):
    lat = math.radians((a[1] + b[1]) / 2)
    a_, e2 = 6378137.0, 6.69437999014e-3
    s2 = math.sin(lat) ** 2
    m = a_ * (1 - e2) / (1 - e2 * s2) ** 1.5
    n = a_ / math.sqrt(1 - e2 * s2)
    return math.hypot(math.radians(a[0] - b[0]) * n * math.cos(lat), math.radians(a[1] - b[1]) * m)


# ── (1) y (2) esquinas ────────────────────────────────────────────────────────────────────────────────────────────
def test_esquinas_al_dia_con_el_yaml():
    r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "generar_esquinas_grillas.py"), "--revisar"],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


@necesita_node
def test_esquinas_son_el_borde_exterior_segun_pyproj():
    yaml = pytest.importorskip("yaml")
    pyproj = pytest.importorskip("pyproj")
    ref = yaml.safe_load(GRILLAS.read_text(encoding="utf-8"))["volcanes"]
    E = _esquinas_js()
    assert set(E) == set(ref)
    peor = 0.0
    for v, g in ref.items():
        t = pyproj.Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True)
        for fam, paso in PASOS.items():
            n = int(math.floor(50000 / paso)) + 1
            oeste = g["x0"] - 25000 - paso / 2
            norte = g["y0"] - 25000 + (n - 1) * paso + paso / 2
            este, sur = oeste + n * paso, norte - n * paso
            esperado = [t.transform(x, y) for x, y in ((oeste, sur), (este, sur), (este, norte), (oeste, norte))]
            e = E[v][fam]
            assert e["n"] == n and e["paso"] == paso and e["epsg"] == g["epsg"], (v, fam)
            for a, b in zip(e["quad"], esperado):
                peor = max(peor, _dist_m(a, b))
            # control: el centro de la celda SO está a media celda en diagonal, lejos del borde
            centro_so = t.transform(oeste + paso / 2, sur + paso / 2)
            assert _dist_m(e["quad"][0], centro_so) > paso / 3, (v, fam)
    assert peor < 0.05, f"peor error {peor:.3f} m"


@necesita_node
def test_esquinas_cubren_los_volcanes_con_miniaturas_y_su_n():
    E = _esquinas_js()
    indices = sorted((RAIZ / "data" / "miniaturas").glob("*/indice.json"))
    assert indices, "no hay data/miniaturas/*/indice.json"
    for ruta in indices:
        idx = json.loads(ruta.read_text(encoding="utf-8"))
        v = ruta.parent.name
        assert v in E, v
        for fam, entradas in (idx.get("familias") or {}).items():
            for e in entradas:
                if e.get("n"):
                    assert e["n"] == E[v][fam]["n"], (v, fam, e["datetime_utc"])


# ── (3) kmz_pixeles.js: zip de varios archivos y GroundOverlay ────────────────────────────────────────────────────
PNG_FALSO = [137, 80, 78, 71, 13, 10, 26, 10, 1, 2, 3, 4, 5]
QUAD = [[-71.7, -37.1], [-71.1, -37.1], [-71.1, -36.6], [-71.7, -36.6]]


@necesita_node
def test_zip_de_varios_archivos_se_abre():
    out = _node("const K = require(" + json.dumps(str(KMZ)) + ");\n"
                "const z = K.zipArchivos([['doc.kml', K.utf8('<kml/>')], ['escenas/a.png', Uint8Array.from("
                + json.dumps(PNG_FALSO) + ")], ['escenas/b.png', new Uint8Array(0)]]);\n"
                "process.stdout.write(JSON.stringify({zip: Buffer.from(z).toString('base64'),"
                " uno: Buffer.from(K.zipUnArchivo('doc.kml', K.utf8('<kml/>'))).toString('base64')}));")
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(out["zip"])))
    assert z.testzip() is None
    assert z.namelist() == ["doc.kml", "escenas/a.png", "escenas/b.png"]
    assert z.read("escenas/a.png") == bytes(PNG_FALSO) and z.read("doc.kml") == b"<kml/>"
    z1 = zipfile.ZipFile(io.BytesIO(base64.b64decode(out["uno"])))
    assert z1.namelist() == ["doc.kml"] and z1.testzip() is None


def _kmz_con_escena():
    pasadas = [
        {"record": {"datetime_utc": "2026-12-14 07:50", "sensor": "MODIS_AQUA", "anomaly_pixels": [
            {"lat": -36.86, "lon": -71.38, "bt_k": 320.0, "dist_km": 0.5}]},
         "vrpMw": 19.774, "via": True, "ladoKm": 1.0,
         "escena": {"archivo": "escenas/VRP_X_MODIS_AQUA_20261214_0750.png", "png": PNG_FALSO, "quad": QUAD},
         "nota": "Escena NTI de la pasada."},
        {"record": {"datetime_utc": "2026-12-13 05:00", "sensor": "MODIS_TERRA", "anomaly_pixels": []},
         "vrpMw": None, "via": False, "ladoKm": 1.0, "nota": "Sin imagen: detector K."},
    ]
    js = ("const K = require(" + json.dumps(str(KMZ)) + ");\n"
          "const IN = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "for (const p of IN) if (p.escena) p.escena.png = Uint8Array.from(p.escena.png);\n"
          "const op = {volcan: {name: 'NevadosDeChillan', label: 'Nevados de Chillán', lat: -36.86, lon: -71.38}};\n"
          "process.stdout.write(JSON.stringify({kml: K.kml(IN, op), zip: Buffer.from(K.kmz(IN, op)).toString('base64')}));")
    return _node(js, pasadas)


@necesita_node
def test_kml_trae_la_escena_bajo_los_poligonos():
    out = _kmz_con_escena()
    raiz = ET.fromstring(out["kml"].encode("utf-8"))
    carpetas = raiz.findall(f".//{KML_NS}Folder")
    assert len(carpetas) == 2
    c0 = carpetas[0]
    hijos = [h.tag for h in c0]
    go = c0.find(f"{KML_NS}GroundOverlay")
    assert go is not None
    assert hijos.index(f"{KML_NS}GroundOverlay") < hijos.index(f"{KML_NS}Placemark"), "la escena va antes (debajo)"
    assert go.find(f"{KML_NS}Icon/{KML_NS}href").text == "escenas/VRP_X_MODIS_AQUA_20261214_0750.png"
    color = go.find(f"{KML_NS}color").text
    assert len(color) == 8 and 0x40 <= int(color[:2], 16) < 0xff, "con transparencia"
    coords = go.find(f"{GX_NS}LatLonQuad/{KML_NS}coordinates").text.split()
    assert [[float(x) for x in c.split(",")[:2]] for c in coords] == QUAD
    assert go.find(f"{KML_NS}TimeStamp/{KML_NS}when").text == "2026-12-14T07:50:00Z"
    assert "Escena NTI de la pasada." in c0.find(f"{KML_NS}description").text
    # la pasada sin imagen: sin GroundOverlay, con su nota, sin VRP inventado
    c1 = carpetas[1]
    assert c1.find(f"{KML_NS}GroundOverlay") is None
    assert "Sin imagen: detector K." in c1.find(f"{KML_NS}description").text
    assert "sin dato" in c1.find(f"{KML_NS}name").text and " MW" not in c1.find(f"{KML_NS}name").text


@necesita_node
def test_kmz_lleva_doc_y_las_escenas():
    out = _kmz_con_escena()
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(out["zip"])))
    assert z.testzip() is None
    assert z.namelist() == ["doc.kml", "escenas/VRP_X_MODIS_AQUA_20261214_0750.png"]
    assert z.read("escenas/VRP_X_MODIS_AQUA_20261214_0750.png") == bytes(PNG_FALSO)
    assert z.read("doc.kml").decode("utf-8") == out["kml"]


@necesita_node
def test_nombre_de_archivo_con_extension():
    out = _node("const K = require(" + json.dumps(str(KMZ)) + ");\n"
                "process.stdout.write(JSON.stringify([K.nombreArchivo('Nevados de Chillán', 'MODIS_AQUA', '2026-12-14 07:50', 'png'),"
                " K.nombreArchivo('Nevados de Chillán', 'periodo', '2026-12-14 07:50')]));")
    assert out == ["VRP_Nevados_de_Chillan_MODIS_AQUA_20261214_0750.png", "VRP_Nevados_de_Chillan_periodo_20261214_0750.kmz"]


# ── (4) miniaturas.js en un DOM mínimo ─────────────────────────────────────────────────────────────────────────────
HARNESS = r"""
'use strict';
const fs = require('fs'), vm = require('vm');
const IN = JSON.parse(fs.readFileSync(0, 'utf8'));
class El {
  constructor(tag) { this.tag = tag; this.children = []; this.parent = null; this.className = ''; this._text = null;
    this.title = ''; this.dataset = {}; this.attrs = {}; this.style = {}; this.oyentes = {}; this.checked = false;
    this.disabled = false; }
  set textContent(t) { this.children = []; this._text = String(t); }
  get textContent() { return this._text != null && !this.children.length ? this._text
    : this.children.map(c => c.textContent).join(' '); }
  appendChild(c) { c.parent = this; this.children.push(c); return c; }
  removeChild(c) { this.children = this.children.filter(x => x !== c); return c; }
  get firstChild() { return this.children[0] || null; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  addEventListener(t, f) { (this.oyentes[t] = this.oyentes[t] || []).push(f); }
  disparar(t) { for (const f of this.oyentes[t] || []) f({ target: this }); }
  remove() { if (this.parent) this.parent.removeChild(this); }
  getContext() { return null; }
}
function buscar(el, cls, out = []) {
  if ((' ' + el.className + ' ').includes(' ' + cls + ' ')) out.push(el);
  for (const c of el.children) buscar(c, cls, out);
  return out;
}
const tick = () => new Promise(r => setImmediate(r));
(async () => {
  const document = { createElement: t => new El(t), getElementById: () => null, head: new El('head'), documentElement: {} };
  const sb = { document, console, Date, String, Math, Number, JSON, Object, Array, Map, Set, Uint8Array, encodeURIComponent,
    setTimeout, Promise, Image: class { set src(v) { this._src = v; } }, getComputedStyle: () => ({ getPropertyValue: () => '' }),
    fetch: async () => ({ ok: true, json: async () => ({ n_ultimas: 10, familias: { MODIS: IN.entradas } }) }) };
  vm.createContext(sb);
  vm.runInContext(fs.readFileSync(IN.kmz, 'utf8'), sb, { filename: 'kmz_pixeles.js' });
  vm.runInContext(fs.readFileSync(IN.esq, 'utf8'), sb, { filename: 'esquinas_grillas.js' });
  vm.runInContext(fs.readFileSync(IN.mini, 'utf8') + '\n;globalThis.Miniaturas = Miniaturas;', sb, { filename: 'miniaturas.js' });
  const recs = IN.records;
  const opts = { sensor: 'MODIS', fmtHora: s => s, getLevel: () => ({ key: 'low' }),
    recordDe: e => recs.find(r => r.datetime_utc === e.datetime_utc && r.sensor === e.sensor) || null,
    vrpDe: (e, r) => r ? (r.vrp_mw || 0) : null,
    kmzDe: r => ({ record: r, pixeles: r.anomaly_pixels, vrpMw: r.vrp_mw, via: true, ladoKm: 1 }),
    volcanKmz: () => ({ name: 'NevadosDeChillan', label: 'Nevados de Chillán', lat: -36.86, lon: -71.38 }) };
  const host = new El('div');
  const p = sb.Miniaturas.montar(host, 'NevadosDeChillan', opts);
  await tick(); await tick();
  const tarjetas = buscar(p, 'mini-tarjeta');
  const out = {
    n: tarjetas.length,
    png: tarjetas.map(t => buscar(t, 'mini-png').map(b => b.textContent)),
    casillas: tarjetas.map(t => buscar(t, 'mini-marcar').length),
    kmzBoton: buscar(p, 'mini-kmz').map(b => ({ texto: b.textContent, disabled: b.disabled })),
    todas: buscar(p, 'mini-todas').length,
    texto: p.textContent,
  };
  // «todas» marca todas las casillas y habilita el botón
  const todas = buscar(p, 'mini-todas')[0];
  todas.checked = true; todas.disparar('change');
  out.marcadasTrasTodas = buscar(p, 'mini-marcar').filter(c => c.checked).length;
  out.kmzTrasTodas = buscar(p, 'mini-kmz').map(b => ({ texto: b.textContent, disabled: b.disabled }));
  // la lista que va al KMZ (función pura), con un PNG falso por pasada con imagen
  const lista = sb.Miniaturas._pasadasKmz(IN.entradas, 'MODIS', 'NevadosDeChillan', opts,
    e => e.archivo ? Uint8Array.from([1, 2, 3]) : null);
  out.lista = lista.map(x => ({ pix: (x.pixeles || []).length, escena: x.escena ? { archivo: x.escena.archivo,
    quad: x.escena.quad, nbytes: x.escena.png.length } : null, nota: x.nota || '', vrp: x.vrpMw, via: x.via,
    dt: x.record.datetime_utc }));
  out.nombre = sb.Miniaturas._nombrePng('Nevados de Chillán', IN.entradas[0]);
  out.quadMODIS = sb.EsquinasGrillas.NevadosDeChillan.MODIS.quad;
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || e); process.exit(1); });
"""


def _entradas():
    base = {"granule": "g", "product_version": "standard", "motivo_vacio": None, "dayflag": 0, "n": 51,
            "distance_class": "summit", "final_hotspot_dist_km": 0.5, "sensor_zenith_deg": 30, "sensor_azimuth_deg": 90}
    return [
        dict(base, datetime_utc="2026-12-14 07:50", sensor="MODIS_AQUA", archivo="MODIS/20261214_0750_MODIS_AQUA.png",
             sin_imagen=None, alertadas=[[25, 25]], n_anomalous_pixels=1, vrp_mw=19.7),
        dict(base, datetime_utc="2026-12-13 05:00", sensor="MODIS_TERRA", archivo=None, sin_imagen="detector_k",
             alertadas=None, n_anomalous_pixels=1, vrp_mw=2.0, n=None),
        dict(base, datetime_utc="2026-12-12 05:00", sensor="MODIS_AQUA", archivo="MODIS/20261212_0500_MODIS_AQUA.png",
             sin_imagen=None, alertadas=[], n_anomalous_pixels=0, vrp_mw=0.0, distance_class=None),
    ]


def _records():
    # la tercera pasada no está en el store del tablero: sin polígonos
    return [
        {"datetime_utc": "2026-12-14 07:50", "sensor": "MODIS_AQUA", "vrp_mw": 19.7, "via_codigo_mirova": True,
         "anomaly_pixels": [{"lat": -36.86, "lon": -71.38, "bt_k": 330.0, "dist_km": 0.5}], "distance_class": "summit"},
        {"datetime_utc": "2026-12-13 05:00", "sensor": "MODIS_TERRA", "vrp_mw": 2.0, "via_codigo_mirova": False,
         "anomaly_pixels": [{"lat": -36.87, "lon": -71.37, "bt_k": 310.0, "dist_km": 1.0}], "distance_class": "summit"},
    ]


@pytest.fixture(scope="module")
def panel():
    if shutil.which("node") is None:
        pytest.skip("el frontend se prueba con node")
    return _node(HARNESS, {"kmz": str(KMZ), "esq": str(ESQUINAS), "mini": str(MINI),
                           "entradas": _entradas(), "records": _records()})


def test_cada_tarjeta_con_imagen_tiene_png_y_casilla(panel):
    assert panel["n"] == 3
    assert panel["png"] == [["⭳ PNG"], [], ["⭳ PNG"]], "la pasada sin imagen no ofrece PNG"
    assert panel["casillas"] == [1, 1, 1]
    assert panel["todas"] == 1
    assert len(panel["kmzBoton"]) == 1 and panel["kmzBoton"][0]["disabled"] is True, "sin marcadas, deshabilitado"
    assert panel["marcadasTrasTodas"] == 3
    assert panel["kmzTrasTodas"][0]["disabled"] is False and "(3)" in panel["kmzTrasTodas"][0]["texto"]


def test_el_panel_no_promete_mas_de_las_10(panel):
    assert "sólo las 10 últimas pasadas de cada sensor" in panel["texto"]


def test_lista_del_kmz(panel):
    l0, l1, l2 = panel["lista"]
    # con imagen y record: escena con las esquinas de la grilla MODIS y los polígonos del record
    assert l0["escena"] == {"archivo": "escenas/VRP_Nevados_de_Chillan_MODIS_AQUA_20261214_0750.png",
                            "quad": panel["quadMODIS"], "nbytes": 3}
    assert l0["pix"] == 1 and l0["vrp"] == 19.7
    # sin imagen (detector K): sólo los píxeles, y la nota lo dice
    assert l1["escena"] is None and l1["pix"] == 1 and "Sin imagen" in l1["nota"]
    # con imagen y sin record del tablero: escena sin polígonos, sin VRP, y la nota lo dice
    assert l2["escena"] is not None and l2["pix"] == 0 and l2["vrp"] is None
    assert "no se encontró esta pasada en los datos del volcán" in l2["nota"].lower()
    assert panel["nombre"] == "VRP_Nevados_de_Chillan_MODIS_AQUA_20261214_0750.png"


# ── (5) cableado en index.html ─────────────────────────────────────────────────────────────────────────────────────
def test_index_carga_las_esquinas_y_pasa_la_conversion_del_mapa():
    lineas = (FRONT / "index.html").read_text(encoding="utf-8").splitlines()
    con = [i for i, l in enumerate(lineas, 1) if 'src="esquinas_grillas.js"' in l]
    con_cobertura = [i for i, l in enumerate(lineas, 1) if 'src="cobertura.js"' in l]
    assert con and con == con_cobertura, "esquinas_grillas.js en la misma línea que cobertura.js (guard G8)"
    montar = [l for l in lineas if "Miniaturas.montar(dp, v.name," in l]
    assert len(montar) == 1
    assert "kmzDe: (r) =>" in montar[0] and "pixelesMedidos(r)" in montar[0] and "eqVrp(r)" in montar[0]
    assert "volcanKmz: () =>" in montar[0]
