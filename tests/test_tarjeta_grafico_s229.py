# -*- coding: utf-8 -*-
"""S229: gráfico de las tarjetas del mosaico con ejes, escala lineal o logarítmica, franjas de nivel y rótulos.

QUÉ FIJA, ejecutando frontend/tarjeta_grafico.js y renderSparkline de mosaico.html con node:
(1) los ejes: marcas redondas en lineal con aire arriba; en logarítmica el mismo eje en todas las tarjetas, que sólo se
    estira si un valor se sale; las fechas en el día de Chile;
(2) las franjas tienen los mismos cortes y nombres que los niveles de las etiquetas (LEVELS de mosaico.html);
(3) la máxima y la última son de las pasadas a la vista, y sus cajas no se pisan ni se salen del gráfico;
(4) apagar un sensor en una tarjeta lo saca del gráfico, de los rótulos y del CSV;
(5) si tarjeta_grafico.js no carga, la tarjeta sigue mostrando sus puntos;
(6) la historia no se pide si el período cabe en lo leído, una falla no la vuelve a pedir en bucle y un clic en los
    controles no abre el volcán.
"""
import importlib.util
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
_m = importlib.util.spec_from_file_location("mosaico_s221_para_s229b", RAIZ / "tests" / "test_mosaico_53_s221.py")
M = importlib.util.module_from_spec(_m)
_m.loader.exec_module(M)
TG = "const TarjetaGrafico = require(" + json.dumps(str(FRONT / "tarjeta_grafico.js")) + ");\n"


def _tg(expr):
    return M._node(TG + "process.stdout.write(JSON.stringify(" + expr + "));")


def test_eje_lineal_con_marcas_redondas_y_aire():
    for maxv, esperado in ((0.53, 0.8), (2.18, 3), (51.0, 80), (7.7, 15)):
        e = _tg(f"TarjetaGrafico.ejeY([0.1, {maxv}], false)")
        assert e["min"] == 0 and e["max"] == esperado, (maxv, e)
        assert e["marcas"][0] == 0 and e["marcas"][-1] == esperado and 3 <= len(e["marcas"]) <= 6, e
    assert _tg("TarjetaGrafico.ejeY([], false)")["max"] == 0.2


def test_eje_logaritmico_comun_y_solo_se_estira():
    a, b = _tg("[TarjetaGrafico.ejeY([0.02, 0.5], true), TarjetaGrafico.ejeY([0.1, 90], true)]")
    assert a == b == {"min": 0.005, "max": 150, "marcas": [0.01, 0.1, 1, 10, 100]}
    g = _tg("TarjetaGrafico.ejeY([0.001, 5000], true)")
    assert g["min"] < 0.001 and g["max"] > 5000 and g["marcas"][-1] == 1000, g
    assert _tg("TarjetaGrafico.ejeY([], true)")["min"] == 0.005


def test_fechas_del_eje_en_el_dia_de_chile():
    o = _tg("[TarjetaGrafico.ejeX(Date.parse('2026-12-01T02:00:00Z'), Date.parse('2026-12-11T15:00:00Z'), 1),"
            " TarjetaGrafico.ejeX(Date.parse('2025-02-15T12:00:00Z'), Date.parse('2026-12-16T12:00:00Z'), 2)]")
    assert [m["label"] for m in o[0]] == ["30 nov", "11 dic"], "02:00 UTC del 1 es la noche del 30 en Chile"
    assert o[1][0]["label"] == "feb 25" and o[1][2]["label"] == "dic 26"


def test_franjas_con_los_cortes_y_nombres_de_los_niveles():
    bloque = re.search(r"const LEVELS = \[([\s\S]*?)\];", M.MOS).group(1)
    niveles = re.findall(r'label: "([^"]+)",\s*max: ([\dInfinity]+)', bloque)[1:]
    fr = M._node(TG + "process.stdout.write(JSON.stringify(TarjetaGrafico.NIVELES.map(n => [n.rotulo.toLowerCase(), String(n.hasta)])));")
    assert fr == [[a.lower(), b] for a, b in niveles] and len(fr) == 5
    assert _tg("TarjetaGrafico.NIVELES.slice(1).every((n, i) => n.desde === TarjetaGrafico.NIVELES[i].hasta)") is True


def test_maxima_y_ultima():
    o = _tg("[TarjetaGrafico.rotulos([{t: 1, v: 3, dist: 0.5}, {t: 2, v: 9, dist: null}, {t: 3, v: 1, dist: 6.04}], v => v.toFixed(1)).map(r => r.texto),"
            " TarjetaGrafico.rotulos([{t: 1, v: 3, dist: 0.5}], v => v.toFixed(1)).map(r => r.texto), TarjetaGrafico.rotulos([], null)]")
    assert o == [["MÁX.: 9.0 MW", "ÚLTIMA: 1.0 MW · 6.0 km"], ["MÁX. Y ÚLTIMA: 3.0 MW · 0.5 km"], []]


def test_los_rotulos_no_se_pisan_ni_se_salen():
    o = _tg("""(() => { const a = {left: 46, right: 380, top: 5, bottom: 190}, mal = [];
      for (let px = 46; px <= 380; px += 11) for (let py = 5; py <= 190; py += 9) {
        const c = []; for (const [x, y] of [[px, py], [370, 180]]) { const l = TarjetaGrafico.lugarRotulo(x, y, 130, 18, a, [[x, y]], c);
          if (!l) { mal.push(['sin lugar', px, py]); continue; }
          if (l[0] < a.left || l[0] + 130 > a.right || l[1] < a.top || l[1] + 18 > a.bottom) mal.push(['fuera', px, py]);
          if (c.some(b => l[0] < b[0] + 130 && l[0] + 130 > b[0] && l[1] < b[1] + 18 && l[1] + 18 > b[1])) mal.push(['pisa', px, py]);
          c.push([l[0], l[1], 130, 18]); } }
      return mal; })()""")
    assert o == []


RENDER = ("buildSparklineData", "renderSparkline", "marcasSparkline", "colorPuntoDistancia", "parseUtcMs", "fmtVRP", "nombreSensor")


def _grafico(opc, con_modulo=True):
    js = ((TG if con_modulo else "") + "const Periodo = require(" + json.dumps(str(FRONT / "periodo.js")) + "), PERIODO = {dias: 30};\n"
          "function eqVrpDisplay(r) { return r._y; }\nfunction esValorCensurado() { return false; }\n"
          + "\n".join(M._fuente(M.MOS, f) for f in RENDER) + """
Date.now = () => Date.parse('2026-12-16T12:00:00Z');
let cfg; class Chart { constructor(c, k) { cfg = k; } }
const R = [['2026-12-10 05:00', 'VIIRS_NOAA20', 2, 0.5], ['2026-12-11 05:00', 'MODIS_AQUA', 9, 0.6], ['2026-12-12 05:00', 'VIIRS_NOAA21_750', 4, 6.2]]
  .map(([datetime_utc, sensor, _y, final_hotspot_dist_km]) => ({datetime_utc, sensor, _y, final_hotspot_dist_km}));
renderSparkline({}, buildSparklineData(R, 5), null, """ + opc + """);
const p = cfg.data.datasets.find(d => d.pasada), y = cfg.options.scales.y;
process.stdout.write(JSON.stringify({y: p.data.map(d => d.y), formas: p.data.map((_, i) => p.pointStyle({dataIndex: i})),
  colores: p.data.map((_, i) => p.pointBackgroundColor({dataIndex: i})), tipo: y.type, min: y.min, max: y.max, ejes: [y.display, cfg.options.scales.x.display],
  rotulados: cfg.options.plugins.tarjetaGrafico.pasadas.length, plugins: cfg.plugins.map(x => x.id),
  piso: cfg.data.datasets[0].data.every(d => d.y >= y.min), rayas: cfg.data.datasets[1].data.every(d => d.y == null || (d.y >= y.min && d.y < y.max / 10))}));""")
    return M._node(js)


def test_grafico_con_ejes_forma_por_sensor_y_color_por_distancia():
    o = _grafico("{log: false}")
    assert o["y"] == [2, 9, 4] and o["formas"] == ["rect", "triangle", "circle"], o
    assert o["colores"] == ["#f44336", "#f44336", "#cfd8dc"] and o["ejes"] == [True, True] and o["tipo"] == "linear"
    assert o["plugins"] == ["tarjetaGrafico"] and o["rayas"]


def test_en_logaritmica_nada_vale_cero():
    o = _grafico("{log: true}")
    assert o["tipo"] == "logarithmic" and o["min"] == 0.005 and o["piso"] and o["rayas"], o


def test_un_sensor_apagado_sale_del_grafico_y_de_los_rotulos():
    o = _grafico("{ocultos: new Set(['MODIS'])}")
    assert o["y"] == [2, 4] and o["rotulados"] == 2 and o["max"] < 9, o


def test_sin_el_modulo_la_tarjeta_conserva_sus_puntos():
    o = _grafico("{log: true, ocultos: new Set(['MODIS'])}", con_modulo=False)
    assert o["y"] == [2, 9, 4] and o["tipo"] == "linear" and o["max"] > 9 and o["ejes"] == [False, False] and o["plugins"] == []


def test_csv_de_lo_que_muestra_el_grafico():
    o = _tg("TarjetaGrafico.filasCsv([{t: Date.parse('2026-12-10T05:06:00Z'), v: 0.049, dist: null, rec: {sensor: 'X'}}], 'Láscar', 'publicada', s => 'sensor ' + s)")
    assert o == [["volcan", "serie", "fecha_utc", "sensor", "vrp_mw", "distancia_km"], ["Láscar", "publicada", "2026-12-10 05:06", "sensor X", 0.049, ""]]


def test_lo_reciente_gana_a_la_historia():
    o = _tg("TarjetaGrafico.unir([{datetime_utc: 'a', sensor: 1, v: 1}, {datetime_utc: 'b', sensor: 1, v: 1}], [{datetime_utc: 'b', sensor: 1, v: 2}, {datetime_utc: 'b', sensor: 2, v: 3}])")
    assert [(r["datetime_utc"], r["sensor"], r["v"]) for r in o] == [("a", 1, 1), ("b", 1, 2), ("b", 2, 3)]


SERIE = ("const Periodo = require(" + json.dumps(str(FRONT / "periodo.js")) + ");\nconst BASE_PATH = '', PLAZO_HISTORIA_MS = 1, series = {};\nglobalThis.window = {};\n"
         "let pedidos = 0, ahora = Date.parse('2026-12-16T12:00:00Z'), respuesta; Date.now = () => ahora;\n"
         "async function leerJSON(u) { pedidos++; return respuesta; }\nfunction esPreliminar() { return false; }\n"
         "const v = {name: 'Lascar'}, allData = {Lascar: {records: [{datetime_utc: '2026-09-07 05:00', sensor: 'A'}]}};\n")


def _serie(cuerpo):
    return M._node(TG + SERIE + "\n".join(M._fuente(M.MOS, f) for f in ("parseUtcMs", "necesitaSerie", "cargarSerie", "recordsDeTarjeta"))
                   + "\n(async () => {" + cuerpo + "})().then(o => process.stdout.write(JSON.stringify(o)));")


def test_la_historia_se_pide_solo_si_hace_falta():
    assert _serie("return [30, 90, 180, 0].map(d => necesitaSerie(v, {dias: d})).concat(necesitaSerie(v, {desde: '2026-12-01', hasta: '2026-12-02'}),"
                  " necesitaSerie(v, {desde: '2026-01-01', hasta: '2026-01-02'}));") == [False, False, True, True, False, True]


def test_la_historia_se_baja_una_vez_y_una_falla_espera_un_minuto():
    o = _serie("""respuesta = {datos: null, falla: 'HTTP 404'};
      await cargarSerie(v); await cargarSerie(v); const a = [pedidos, series.Lascar.estado, recordsDeTarjeta(v).length];
      ahora += 61000; respuesta = {datos: {records: [{datetime_utc: '2025-03-01 05:00', sensor: 'A'}]}, falla: null};
      await Promise.all([cargarSerie(v), cargarSerie(v)]); await cargarSerie(v);
      return [a, [pedidos, series.Lascar.estado, recordsDeTarjeta(v).length]];""")
    assert o == [[1, "falla", 1], [2, "lista", 2]]


def test_una_falla_no_se_vuelve_a_pedir_en_bucle_y_el_clic_no_sube():
    f = M._fuente(M.MOS, "armarGrafico")
    assert '(s.estado === "falla" && Date.now() >= s.reintentarMs)' in f
    assert 'p.addEventListener("click", ev => ev.stopPropagation())' in f
    assert f.index("if (g.suelto) return;") < f.index("cargarSerie(v)")


def test_la_pagina_carga_el_modulo_antes_del_script_principal():
    for a in ("descargas.js", "tarjeta_grafico.js"):
        assert M.MOS.index(f'<script src="{a}"></script>') < M.MOS.index("<script>\n"), a
    assert 'href="tarjetas_mosaico.css"' in M.MOS
