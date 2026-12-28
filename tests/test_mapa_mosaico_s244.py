# -*- coding: utf-8 -*-
"""S244: vista «Mapa» de las tarjetas del mosaico (frontend/mapa_mosaico.js).

QUÉ FIJA, ejecutando el módulo con node:
(1) la posición y la distancia salen del mismo punto que final_hotspot_dist_km: el cráter en los 11, las coordenadas del
    volcán en los preliminares, y la serie larga (sin final_hotspot_lat) cae en el mismo lugar por el centroide;
(2) todas las pasadas caben en el mapa y la escala mínima es común;
(3) el recuadro del píxel mide 375 m, 750 m o 1 km a escala, y la máxima y la última son las del gráfico;
(4) las imágenes de fondo cubren el mapa entero, pocas, y la cruz cae donde dice la proyección de Esri;
(5) un valor «<0,01» no rompe el dibujo; sin pasadas el mapa lo dice;
(6) la página usa las mismas pasadas del gráfico, recuerda la vista y sin el módulo sigue con el gráfico.
"""
import importlib.util
import json
import math
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
_m = importlib.util.spec_from_file_location("mosaico_s221_para_s244", RAIZ / "tests" / "test_mosaico_53_s221.py")
M = importlib.util.module_from_spec(_m)
_m.loader.exec_module(M)
CAB = ("const TG = require(" + json.dumps(str(FRONT / "tarjeta_grafico.js")) + "), MM = require(" + json.dumps(str(FRONT / "mapa_mosaico.js")) + ");\n"
       "const V = {name: 'Lascar', display: 'Láscar', lat: -23.369, lon: -67.732, vent_lat: -23.36293, vent_lon: -67.731416};\n"
       "const P = (t, v, sensor, lat, lon) => ({t, v, rec: {sensor, final_hotspot_lat: lat, final_hotspot_lon: lon}});\n"
       "const O = {TG, fmt: v => v < 0.005 ? '<0,01' : v.toFixed(2).replace('.', ','), hora: p => 'h' + p.t, desde: 'del cráter'};\n")


def _n(expr):
    return M._node(CAB + "process.stdout.write(JSON.stringify(" + expr + "));")


def test_se_mide_desde_el_crater_y_en_preliminares_desde_el_volcan():
    a, b, sin = _n("[MM.centro(V), MM.centro(Object.assign({}, V, {fuente: 'sombra_34'})), MM.centro({lat: -40, lon: -72})]")
    assert a == [-23.36293, -67.731416] and b == [-23.369, -67.732] and sin == [-40, -72]


def test_la_distancia_dibujada_es_la_publicada():
    # Láscar 2026-12-27 05:48 UTC, VIIRS 750 NOAA-20, del sitio: final_hotspot_dist_km = 0,478.
    x = _n("MM.lugar({final_hotspot_lat: -23.35874, final_hotspot_lon: -67.73255}, MM.centro(V))")
    assert abs(x["km"] - 0.478) < 0.005 and x["n"] > 0 > x["e"], x


def test_la_serie_larga_cae_por_el_centroide_y_sin_posicion_no_se_inventa():
    a, b, c = _n("[MM.lugar({primary_cluster: {centroid_lat: -23.35874, centroid_lon: -67.73255}}, MM.centro(V)),"
                 " MM.lugar({final_hotspot_lat: -23.35874, final_hotspot_lon: -67.73255}, MM.centro(V)), MM.lugar({final_hotspot_lat: null, primary_cluster: {}}, MM.centro(V))]")
    assert a == b and c is None
    o = _n("(() => { const A = MM.armar([P(1, 2, 'MODIS_AQUA', null, null), P(2, 1, 'MODIS_AQUA', -23.36, -67.73)], V, 400, 290, TG); return [A.puntos.length, A.sinLugar, A.max, A.ult.p.t, MM.svg(A, 400, 290, O).includes('MÁX')]; })()")
    assert o == [1, 1, None, 2, False], "si la máxima no trae posición, no se marca otra en su lugar"


def test_la_serie_larga_lleva_el_centroide():
    src = (RAIZ / "scripts" / "build_serie_json.py").read_text(encoding="utf-8")
    assert re.search(r'^CUMULO = \([^)]*"centroid_lat", "centroid_lon"', src, re.M)


def test_todas_caben_y_la_escala_minima_es_comun():
    o = _n("""[[0.3, 0.1], [3, 9], [-14, 2], [0, -6], [0, 8]].map(([e, n]) => { const c = MM.centro(V), w = 400, h = 290;
      const A = MM.armar([P(1, 1, 'VIIRS_NOAA20', c[0] + n / 110.95, c[1] + e / (111.32 * Math.cos(c[0] * Math.PI / 180)))], V, w, h, TG), k = h / 2 / A.medio, q = A.puntos[0];
      return [A.medio, w / 2 + q.e * k, h / 2 - q.n * k]; })""")
    assert o[0][0] == 1
    for medio, x, y in o:
        assert 5 < x < 395 and 24 < y < 285, (medio, x, y)   # bajo las cajas de los rótulos (24 px)


def test_el_recuadro_mide_el_pixel_a_escala():
    for sensor, km in (("VIIRS_NOAA20", 0.375), ("VIIRS_NOAA20_750", 0.75), ("MODIS_TERRA", 1.0)):
        s = _n(f"(() => {{ const A = MM.armar([P(1, 1, '{sensor}', -23.36, -67.73)], V, 400, 320, TG); return [MM.svg(A, 400, 320, O), A.medio]; }})()")
        lado = float(re.search(r'mm-pixel"[^>]*? width="([\d.]+)"', s[0]).group(1))
        assert abs(lado - km * 160 / s[1]) < 0.06, sensor
        assert "MÁX. Y ÚLTIMA" in s[0] and s[0].count("mm-caja") == 1


def test_maxima_y_ultima_las_del_grafico():
    s = _n("MM.svg(MM.armar([P(1, 9, 'MODIS_TERRA', -23.36, -67.73), P(2, 5, 'VIIRS_NOAA20', -23.37, -67.73), P(3, 0.001, 'VIIRS_NOAA20', -23.37, -67.74)], V, 400, 290, TG), 400, 290, O)")
    assert "MÁX.: 9,00 MW" in s and "ÚLTIMA: &lt;0,01 MW" in s and "<0,01" not in s
    assert s.count('class="mm-pto"') == 3


def test_el_fondo_cubre_el_mapa_con_pocas_imagenes():
    for lat, w, h, medio in ((-18.17, 420, 290, 1.6), (-39.42, 420, 290, 1.6), (-54, 343, 290, 1.6), (-40.5, 1300, 800, 8)):
        t = _n(f"MM.fondo([{lat}, -71.9], {medio}, {w}, {h})")
        assert min(i["x"] for i in t) <= 0 and max(i["x"] + i["w"] for i in t) >= w, (lat, t)
        assert min(i["y"] for i in t) <= 0 and max(i["y"] + i["h"] for i in t) >= h, (lat, t)
        assert len(t) <= (16 if w < 500 else 60), (lat, len(t))
        for i in t:   # nítidas: ni estiradas a más del doble, ni bajadas de más
            assert 90 < i["w"] < 400 and abs(i["w"] / i["h"] - 1) < 0.02, i


def test_la_cruz_cae_en_la_imagen_que_toca():
    lat, lon = -39.420227, -71.939876
    t = _n(f"MM.fondo([{lat}, {lon}], 1.6, 420, 290)")
    i = next(i for i in t if i["x"] <= 210 < i["x"] + i["w"] and i["y"] <= 145 < i["y"] + i["h"])
    z, y, x = map(int, i["url"].rsplit("/", 3)[1:])
    fx = (lon + 180) / 360 * 2 ** z
    fy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** z
    assert (int(fx), int(fy)) == (x, y)
    assert abs((210 - i["x"]) / i["w"] - fx % 1) < 0.01 and abs((145 - i["y"]) / i["h"] - fy % 1) < 0.01


def test_globo_y_mapa_sin_pasadas():
    g = _n("MM.textoPunto(MM.armar([P(1, 9, 'MODIS_TERRA', -23.36293, -67.731416), P(2, 5, 'VIIRS_NOAA20', -23.36293, -67.731416)], V, 400, 290, TG), 1, O)")
    assert g == "h2 · VIIRS 375\n5,00 MW a 0,0 km del cráter\n2 pasadas en este mismo punto"
    s = _n("MM.svg(MM.armar([], V, 400, 290, TG), 400, 290, Object.assign({vacio: 'Sin calor'}, O))")
    assert "Sin calor" in s and "mm-caja" not in s and "NaN" not in s and "Infinity" not in s


def test_la_pagina_usa_las_pasadas_del_grafico_y_recuerda_la_vista():
    f = M._fuente(M.MOS, "armarGrafico")
    assert f.index("pasadas = datos.pasadas.filter") < f.index("MapaMosaico.pintar(mapa, pasadas, v,") < f.index("g.chart = renderSparkline(")
    assert "leyenda, der)), wrap, nota, mapa];" in f, "el clic en el mapa no debe abrir el volcán (se corta en g.partes)"
    linea = M._linea(M.MOS, "const TARJETAS = ")
    js = "globalThis.localStorage = {getItem: k => ({vrp_mosaico_vista: 'mapa'})[k]};\n" + M._fuente(M.MOS, "preferencia") + "\n" + linea
    assert M._node(js + "\nprocess.stdout.write(JSON.stringify(TARJETAS.mapa));") is True
    b = M._fuente(M.MOS, "initBarraTarjetas")
    assert 'if (typeof MapaMosaico === "undefined") { TARJETAS.mapa = false;' in b
    assert M.MOS.index('<script src="mapa_mosaico.js"></script>') < M.MOS.index("<script>\n")


def test_el_mapa_dice_sus_limites_y_da_credito_al_fondo():
    nota = re.search(r'<div id="nota-mapa">([\s\S]*?)</div>', M.MOS).group(1)
    for x in ("375 m", "cualquier parte", "centro del grupo de píxeles", "un solo recuadro", "de archivo", "Nicanor", "preliminares"):
        assert x in nota, x
    js = (FRONT / "mapa_mosaico.js").read_text(encoding="utf-8")
    fuentes = re.search(r"Sources: ([^'\"]+)", js).group(1).strip()
    assert "Fondo: Esri" in _n("MM.svg(MM.armar([], V, 400, 290, TG), 400, 290, O)"), "en foco la nota no se ve: el crédito va en el mapa"
    assert fuentes in (FRONT / "index.html").read_text(encoding="utf-8"), "el mismo crédito que la página del volcán"


def test_el_norte_va_arriba_y_el_este_a_la_derecha_en_el_dibujo():
    s = _n("MM.svg(MM.armar([P(1, 9, 'VIIRS_NOAA20_750', -23.36293 + 0.5 / 110.95, -67.731416 + 1 / (111.32 * Math.cos(23.36293 * Math.PI / 180)))], V, 400, 320, TG), 400, 320, O)")
    x, y = map(float, re.search(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+" class="mm-pto"', s).groups())
    assert abs(x - (200 + 160)) < 0.2 and abs(y - (160 - 80)) < 0.2, (x, y)   # S246: 160 px por km


def test_la_maxima_lleva_el_terreno_de_todos_sus_pixeles():
    o = _n("""(() => { const p = P(1, 102, 'VIIRS_NOAA20_750', -23.363, -67.7314);
      p.rec.anomaly_pixels = [[-23.363, -67.7314], [-23.3698, -67.7314], [-23.363, -67.7387]].map(([lat, lon]) => ({lat, lon})); p.rec.n_anomalous_pixels = 3; p.rec.primary_cluster = {n_pixels: 2}; p.dist = 0.71;
      const A = MM.armar([p], V, 400, 290, TG), q = P(1, 5, 'MODIS_AQUA', -23.363, -67.7314); q.rec.primary_cluster = {n_pixels: 9};
      const B = MM.armar([q], V, 400, 290, TG), n = s => s.split('mm-pixel').length - 1;
      return [n(MM.svg(A, 400, 290, O)), MM.textoPunto(A, 0, O), n(MM.svg(B, 400, 290, O)), MM.textoPunto(B, 0, O)]; })()""")
    assert o[0] == 3 and o[2] == 1
    assert o[1] == "h1 · VIIRS 750\n102,00 MW a 0,7 km del cráter\ncentro de un grupo de 2 píxeles\n1 píxel caliente más, aparte", "la distancia es la publicada"
    assert o[3].endswith("centro de un grupo de 9 píxeles")


PINTAR = """
const hechos = {}, img = {addEventListener(t, f) { hechos[t] = f; }, remove() { hechos.quitada = true; }}, globo = {style: {}, hidden: true, offsetWidth: 80, offsetHeight: 40};
const caja = {clientWidth: 300, clientHeight: 60, querySelector: () => globo, querySelectorAll: () => [img], getBoundingClientRect: () => ({left: 0, top: 0})};
const muchas = Array.from({length: 900}, (_, i) => P(i, 1 + i / 1000, 'VIIRS_NOAA20', -23.363 + (i % 30) * 1e-4, -67.7314));
MM.pintar(caja, muchas, V, O);
"""


def test_pintar_a_la_medida_con_todas_las_pasadas_y_globo_de_la_tocada():
    o = M._node(CAB + PINTAR + """
const toca = i => caja.onpointermove({clientX: 10, clientY: 10, target: {getAttribute: () => i}});
toca('7'); const a = [globo.hidden, globo.textContent.split(' ')[0]]; toca(null); const b = globo.hidden; hechos.error();
process.stdout.write(JSON.stringify([caja.innerHTML.includes('<svg width="300" height="60"'), caja.innerHTML.split('mm-pto').length - 1, a, b, hechos.quitada]));""")
    assert o == [True, 900, [False, "h7"], True, True]


def test_si_la_caja_cambia_de_alto_se_vuelve_a_dibujar():
    o = M._node(CAB + """let avisar, veces = 0, fuera = false; globalThis.ResizeObserver = class { constructor(f) { avisar = f; } observe() {} disconnect() { fuera = true; } };
globalThis.setTimeout = f => f(); globalThis.clearTimeout = () => {};""" + PINTAR + """
const med = MM.vigilar(caja, () => { veces++; MM.pintar(caja, muchas, V, O); });
avisar(); const quieta = veces; caja.clientHeight = 200; avisar(); avisar(); const alto = veces; caja.clientHeight = 0; avisar(); const oculta = veces;
caja.clientHeight = 290; med.revisar(); med.revisar(); med.soltar();
process.stdout.write(JSON.stringify([quieta, alto, oculta, veces, fuera, caja.innerHTML.includes('height="290"')]));""")
    assert o == [0, 1, 1, 2, True, True], "sólo cuando cambia, una vez, nunca oculta, y también si el navegador no avisó"
    f = M._fuente(M.MOS, "armarGrafico")
    assert "g.medida = MapaMosaico.vigilar(mapa, () => { if (TARJETAS.mapa) g.dibujar(); });" in f
    assert "if (g.medida) g.medida.soltar();" in M._linea(M.MOS, "function soltar(g)")
    assert "g.medida.revisar(); return;" in f
    assert f.index("{ g.chart.destroy(); g.chart = null; }") < f.index("MapaMosaico.pintar(")


def test_la_vista_cambia_lo_que_se_ve():
    css = (FRONT / "tarjetas_mosaico.css").read_text(encoding="utf-8")
    assert "body.vista-mapa .mc-mapa { display: block; } body.vista-mapa .mc-chart-wrap { display: none; }" in css
    assert re.search(r"^\.mc-mapa \{ display: none;", css, re.M)
    assert 'document.body.classList.toggle("vista-mapa", TARJETAS.mapa);' in M._fuente(M.MOS, "pintarBarraTarjetas")


def test_un_pixel_que_no_cabe_se_dice():
    s = _n("""(() => { const p = P(1, 2, 'VIIRS_NOAA20', -23.363, -67.7314); p.rec.anomaly_pixels = [{lat: -23.363, lon: -67.7314}, {lat: -23.533, lon: -67.7314}];
      return MM.svg(MM.armar([p], V, 400, 290, TG), 400, 290, O); })()""")
    assert s.count("mm-pixel") == 1 and "1 píxel fuera del mapa" in s
