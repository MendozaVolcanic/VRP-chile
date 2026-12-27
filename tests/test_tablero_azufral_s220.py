# -*- coding: utf-8 -*-
"""S220: aviso de sólo display «la potencia puede incluir el campo geotermal El Azufral» en Puyehue-Cordón Caulle.

POR QUÉ. En Cordón Caulle la potencia publicada es la suma de todos los píxeles alertados (A10, D32, D36). El campo
geotermal El Azufral, a unos 3 km al suroeste del cráter 2011 y dentro del radio de la cumbre, deja píxeles alertados
en pasadas de producción: esas pasadas suman calor geotermal con el del cráter. El rótulo fue aprobado por Nicolás el
2026-12-11. Criterio, posición (Dorsch 2003) y radios en frontend/azufral.js.

QUÉ FIJA, ejecutando frontend/azufral.js con node:
(1) Un record real con un píxel en El Azufral (NOAA-20, 2026-08-21 05:48, data/mirova_equivalent de main) lleva el
    aviso; un record real de Cordón Caulle con sus alertados sólo en el cráter (NOAA-20, 2026-12-09 04:48) no lo lleva.
(2) El borde: la celda de VIIRS 375 al este del punto, con centro a 0,42 km (record real SNPP 2025-02-20 06:12), queda
    fuera con el radio de 0,4 km; la misma celda en VIIRS 750 (radio 0,8 km) entra.
(3) Sólo Cordón Caulle, sólo la vía «código MIROVA», sensor conocido.
(4) Textos para el operador, sin guiones largos ni medios; la nota de la ficha existe sólo para Cordón Caulle.
(5) No escribe en el record (congelado en modo estricto): no cambia potencia, clase ni posición.
(6) Las tres vistas cargan el módulo y lo usan en sus lugares (tabla, popup, tooltip y ficha en index; tarjeta en
    mosaico; conteo del período en diario).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada caso que marca tiene su control que no marca, y
el borde de 0,42 km fija el radio por los dos lados. (2) ¿Y si la carga muriera? `_node` exige returncode 0 y el
módulo se carga con require: si falta el archivo, la prueba cae.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "azufral.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(cuerpo, datos=None):
    js = ("'use strict';\nconst A = require(" + json.dumps(str(MODULO)) + ");\n"
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + cuerpo)
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# Records reales de data/mirova_equivalent/PuyehueCordonCaulle.json (origin/main d78870b0f, 2026-12-12), copiados con
# los campos que el aviso lee, para no depender de un reproceso.
EN_AZUFRAL = {
    "sensor": "VIIRS_NOAA20", "datetime_utc": "2026-08-21 05:48", "via_codigo_mirova": True, "vrp_mw": 0.388,
    "n_anomalous_pixels": 4, "distance_class": "summit", "final_hotspot_dist_km": 0.172,
    "primary_cluster": {"vrp_mw": 0.388, "n_pixels": 3, "centroid_lat": -40.52427, "centroid_lon": -72.1449,
                        "centroid_dist_km": 0.172, "single_pixel_mode": False, "geo_class": "summit"},
    "anomaly_pixels": [
        {"lat": -40.52213, "lon": -72.14942, "dist_km": 0.47, "bt_k": 276.81, "fila": 46, "col": 60},
        {"lat": -40.5254, "lon": -72.14486, "dist_km": 0.11, "bt_k": 279.14, "fila": 47, "col": 61},
        {"lat": -40.52529, "lon": -72.14043, "dist_km": 0.48, "bt_k": 275.81, "fila": 47, "col": 62},
        {"lat": -40.5463, "lon": -72.17053, "dist_km": 3.1, "bt_k": 271.64, "fila": 53, "col": 55}],
}
SOLO_CRATER = {
    "sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-09 04:48", "via_codigo_mirova": True, "vrp_mw": 0.61,
    "n_anomalous_pixels": 4, "distance_class": "summit", "final_hotspot_dist_km": 0.728,
    "primary_cluster": {"vrp_mw": 0.61, "n_pixels": 4, "centroid_lat": -40.5205, "centroid_lon": -72.1517,
                        "centroid_dist_km": 0.728, "single_pixel_mode": False, "geo_class": "summit"},
    "anomaly_pixels": [
        {"lat": -40.51887, "lon": -72.15398, "dist_km": 0.99, "bt_k": 282.99, "fila": 45, "col": 59},
        {"lat": -40.51876, "lon": -72.14956, "dist_km": 0.8, "bt_k": 284.12, "fila": 45, "col": 60},
        {"lat": -40.52224, "lon": -72.15384, "dist_km": 0.75, "bt_k": 282.54, "fila": 46, "col": 59},
        {"lat": -40.52213, "lon": -72.14942, "dist_km": 0.47, "bt_k": 282.31, "fila": 46, "col": 60}],
}
BORDE_ESTE = {   # celda de VIIRS 375 al este del punto, centro a 0,42 km de El Azufral
    "sensor": "VIIRS_SNPP", "datetime_utc": "2025-02-20 06:12", "via_codigo_mirova": True, "vrp_mw": 0.075,
    "n_anomalous_pixels": 1, "distance_class": "summit",
    "anomaly_pixels": [{"lat": -40.54619, "lon": -72.16611, "dist_km": 2.85, "bt_k": 281.16}],
}
PCC = "PuyehueCordonCaulle"


def test_record_real_en_el_azufral_y_su_control():
    o = _node("process.stdout.write(JSON.stringify(DATOS.map(r => A.azufralEnPasada(r, 'PuyehueCordonCaulle'))));",
              [EN_AZUFRAL, SOLO_CRATER])
    assert o[0] is not None and o[0]["n"] == 1 and o[0]["total"] == 4 and o[0]["campo"] == "El Azufral"
    assert 0.05 < o[0]["dMinKm"] < 0.12 and o[0]["radioKm"] == 0.4
    assert o[1] is None
    # El mismo record sin el píxel de El Azufral: sin aviso.
    sin = dict(EN_AZUFRAL, anomaly_pixels=EN_AZUFRAL["anomaly_pixels"][:3])
    assert _node("process.stdout.write(JSON.stringify(A.azufralEnPasada(DATOS, 'PuyehueCordonCaulle')));", sin) is None


def test_borde_del_radio_por_sensor():
    v750 = dict(BORDE_ESTE, sensor="VIIRS_NOAA20_750")
    modis = dict(BORDE_ESTE, sensor="MODIS_AQUA")
    o = _node("process.stdout.write(JSON.stringify(DATOS.map(r => A.azufralEnPasada(r, 'PuyehueCordonCaulle'))));",
              [BORDE_ESTE, v750, modis])
    assert o[0] is None                                   # VIIRS 375: 0,42 km > 0,4 km
    assert o[1] is not None and o[1]["radioKm"] == 0.8    # VIIRS 750: entra
    assert o[2] is not None and o[2]["radioKm"] == 0.85   # MODIS: entra (media diagonal 0,71 + 0,11 = 0,82 <= 0,85)
    assert 0.41 < o[1]["dMinKm"] < 0.43
    # Un píxel de VIIRS 375 a 0,39 km entra y a 0,41 km no (el radio exacto, por los dos lados).
    o2 = _node("""
const c = A.CAMPO, dLat = (km) => km / 111.195;
const mk = (km) => Object.assign({}, DATOS, {anomaly_pixels: [{lat: c.lat + dLat(km), lon: c.lon}]});
process.stdout.write(JSON.stringify([A.azufralEnPasada(mk(0.39), 'PuyehueCordonCaulle') !== null,
                                     A.azufralEnPasada(mk(0.41), 'PuyehueCordonCaulle') !== null]));""", BORDE_ESTE)
    assert o2 == [True, False]


def test_solo_cordon_caulle_la_via_y_sensor_conocido():
    casos = [
        [EN_AZUFRAL, "Lascar"],                                       # otro volcán
        [dict(EN_AZUFRAL, via_codigo_mirova=False), PCC],             # otra vía: lista y magnitud no garantizadas
        [dict(EN_AZUFRAL, sensor="GOES_19"), PCC],                    # sensor sin radio
        [dict(EN_AZUFRAL, anomaly_pixels=None), PCC],                 # sin píxeles
        [dict(EN_AZUFRAL, anomaly_pixels=[{"lat": None, "lon": None}]), PCC],
    ]
    o = _node("process.stdout.write(JSON.stringify(DATOS.map(([r, v]) => A.azufralEnPasada(r, v))));", casos)
    assert o == [None, None, None, None, None]
    assert _node("process.stdout.write(JSON.stringify(['MODIS_TERRA','VIIRS_SNPP','VIIRS_NOAA21_750','X'].map(A.grupoSensor)));") \
        == ["MODIS", "V375", "V750", None]


def test_textos_para_el_operador():
    o = _node("""
const m = A.azufralEnPasada(DATOS, 'PuyehueCordonCaulle');
process.stdout.write(JSON.stringify([A.textoAzufral(m), A.tituloAzufral(m), A.textoAzufral(null),
  A.notaFicha('PuyehueCordonCaulle'), A.notaFicha('Lascar')]));""", EN_AZUFRAL)
    assert o[0] == "la potencia puede incluir el campo geotermal El Azufral (1 de 4 píxeles, a 0,1 km)"
    assert "suma de todos los alertados" in o[1] and "no cambia" in o[1] and "10.5282/edoc.1828" in o[1]
    assert o[2] == ""
    assert "El Azufral" in o[3]["texto"] and "suma todos los píxeles alertados" in o[3]["texto"]
    assert "0,4 km" in o[3]["title"] and "0,8 km o menos (VIIRS 750 m)" in o[3]["title"] and "0,85 km o menos (MODIS)" in o[3]["title"]
    assert o[4] is None
    for t in (o[0], o[1], o[3]["texto"], o[3]["title"]):
        assert chr(0x2014) not in t and chr(0x2013) not in t   # sin guiones largos ni medios


def test_marca_dom_y_conteo():
    o = _node("""
const doc = {createElement: (tag) => ({tag, textContent: '', title: '', style: {}})};
const [a, b] = DATOS.map(r => A.marca(r, 'PuyehueCordonCaulle', doc, 'span'));
process.stdout.write(JSON.stringify([a && a.tag, a && a.textContent, a && a.title.length > 0, a && a.style.color, b,
  A.marca(DATOS[0], 'PuyehueCordonCaulle', null), A.contar(DATOS, 'PuyehueCordonCaulle'), A.contar(DATOS, 'Lascar')]));""",
              [EN_AZUFRAL, SOLO_CRATER])
    assert o[0] == "span" and o[1].startswith("♨ la potencia puede incluir") and o[2] is True and o[3] == "#80cbc4"
    assert o[4] is None and o[5] is None and o[6] == 1 and o[7] == 0


def test_no_escribe_en_el_record():
    o = _node("""
const congelar = (x) => { if (x && typeof x === 'object') { Object.values(x).forEach(congelar); Object.freeze(x); } return x; };
const r = congelar(DATOS);
const antes = JSON.stringify(r);
const m = A.azufralEnPasada(r, 'PuyehueCordonCaulle');
A.textoAzufral(m); A.tituloAzufral(m); A.contar([r], 'PuyehueCordonCaulle');
A.marca(r, 'PuyehueCordonCaulle', {createElement: () => ({style: {}})});
process.stdout.write(JSON.stringify([antes === JSON.stringify(r), !!m]));""", EN_AZUFRAL)
    assert o == [True, True]


def test_las_tres_vistas_cargan_y_usan_el_modulo():
    for vista in ("index.html", "diario.html", "mosaico.html"):
        src = (FRONT / vista).read_text(encoding="utf-8")
        assert re.search(r'<script src="azufral\.js"></script>', src), vista
        assert "AzufralTablero." in src, vista
        # Si el módulo no carga, la consola lo dice (como cambio_detector.js y provisorio_nrt.js): sin aviso no es sin calor geotermal.
        assert re.search(r'<script>if \(typeof AzufralTablero === "undefined"\) console\.warn\("VRP Chile: no cargó azufral\.js', src), vista
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    assert "AzufralTablero.notaFicha(v.name)" in idx                          # ficha del volcán
    assert re.search(r"AzufralTablero\.marca\(r, v\.name, document", idx)     # tabla de pasadas publicadas
    assert "popupAzufral" in idx                                             # popup del mapa
    assert "todasPasadasEvol(recs, innerKm, v.name)" in idx and "todasPasadasEvol(d.records, o.innerKm, o.volcan)" in idx
    assert "volcan: v.name });" in idx                                       # datosEvol recibe el volcán
    assert "popupAgua + popupCumbre + popupCrater + popupFondo + popupAzufral" in idx
    assert re.search(r"p\.azu \? \[\"  \" \+ AzufralTablero\.SIMBOLO", idx)  # tooltip del gráfico
    assert "AzufralTablero.marca(latestRec, v.name, document" in (FRONT / "mosaico.html").read_text(encoding="utf-8")
    assert "AzufralTablero.contar(stats.det_recs, volc.name)" in (FRONT / "diario.html").read_text(encoding="utf-8")


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        raise AssertionError("no encontré " + nombre)
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def test_la_marca_viaja_con_la_pasada_publicada_del_grafico():
    """todasPasadasEvol de index.html (real, con sus vecinas como stubs) pone p.azu en la pasada publicada con el píxel
    en El Azufral, y no en su control ni sin volcán (los llamados viejos de dos argumentos quedan igual)."""
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    previo = ("const AzufralTablero = A;\n"
              "function parseUtcMs(s) { return Date.parse(s.replace(' ', 'T') + ':00Z'); }\n"
              "function sensorGroup() { return 'VIIRS375'; }\nfunction isThermalArtifact() { return false; }\n"
              "function mirovaEqVrpDisplay(r) { return r.vrp_mw || 0; }\nfunction escenaSinDato() { return null; }\n"
              "function isValidDetection() { return true; }\nfunction distanciaClaseDePasada() { return 1; }\n"
              "function origenClaseDePasada() { return 'crater'; }\nfunction distanciaDePasada() { return 1; }\n" + _fuente(src, "todasPasadasEvol") + "\n")
    o = _node(previo + """
const a = todasPasadasEvol(DATOS, 20, 'PuyehueCordonCaulle'), b = todasPasadasEvol(DATOS, 20);
process.stdout.write(JSON.stringify([a.map(p => p.azu ? p.azu.n : null), b.map(p => p.azu || null)]));""",
              [EN_AZUFRAL, SOLO_CRATER])
    assert o == [[1, None], [None, None]]


def test_cada_radio_cubre_media_diagonal_mas_incertidumbre():
    """El radio de cada sensor es igual o mayor que la media diagonal de su celda más la incertidumbre de la coordenada
    (0,11 km), como dice el comentario de frontend/azufral.js (verificador de #1310, g2: MODIS 0,8 < 0,82)."""
    radios = _node("process.stdout.write(JSON.stringify(A.RADIO_KM));")
    lado = {"V375": 0.375, "V750": 0.75, "MODIS": 1.0}
    for g, l in lado.items():
        assert radios[g] >= l * 2 ** 0.5 / 2 + 0.11 - 1e-9, (g, radios[g])
    assert radios["V375"] == 0.4   # se mantiene: la celda de 0,418 km queda fuera (decisión abierta)
