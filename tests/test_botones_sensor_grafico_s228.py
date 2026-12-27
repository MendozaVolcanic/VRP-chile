# -*- coding: utf-8 -*-
"""S228 (aprobado por Nicolás el 2026-12-15): botones para apagar un sensor o las pasadas de día en el gráfico del volcán.

POR QUÉ. Apagar un sensor era un clic en la leyenda de Chart.js que nada anunciaba, y como la serie «Pasada diurna» junta
los tres sensores, al apagar VIIRS 375 sus soles seguían dibujados. Sólo display: ningún valor publicado cambia.

QUÉ FIJA, con las funciones reales de index.html y vista_grafico.js en node:
(1) con un sensor apagado no quedan ni su serie nocturna, ni sus soles, ni sus grises, ni sus rayas de arriba, en las tres
    ventanas y en los tres modos; con «Día» apagado no queda ningún sol ni raya diurna, y la noche queda igual;
(2) el recuadro de la última pasada sigue nombrando una pasada de día aunque el día no se dibuje;
(3) los botones llevan aria-pressed, avisan con su clave y una nota dice qué dejó de contar el resto de la página;
(4) hay un solo estado: los botones y la leyenda de la cabecera llaman a alternarSeries, que lo guarda en vrp_sensors_v3.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? El control con todo encendido exige que los soles y las
rayas estén. (2) ¿Y si la carga muriera? `_node` exige returncode 0.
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
IDX = (FRONT / "index.html").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")

_s = importlib.util.spec_from_file_location("vista_s205", RAIZ / "tests" / "test_tablero_vista_grafico_s205.py")
VISTA = importlib.util.module_from_spec(_s)
_s.loader.exec_module(VISTA)
CARGAR_VISTA = ("new Function('module', require('fs').readFileSync(" + json.dumps(str(FRONT / "vista_grafico.js"))
                + ", 'utf8'))(undefined);\n")


def _node(js, tmp_path):
    f = tmp_path / "p.js"
    js = "const Periodo = require(" + json.dumps(str(FRONT / "periodo.js")) + ");\n" + js   # S242: líneas de tiempo
    f.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _bloque(desde, hasta):
    i = IDX.index(desde)
    return IDX[i:IDX.index(hasta, i)]


# El bloque entero de la evolución (constantes, plugins y armarEvolucion) más los botones, con una página mínima.
def _pagina():
    return (VISTA.DOM + CARGAR_VISTA + """
const VistaGrafico = window.VistaGrafico;
const el = (t, c) => { const e = mk(t); if (c) e.className = c; e.getContext = () => ({});
  Object.defineProperty(e, "firstChild", { get: () => e.children[0] }); e.removeChild = c => { e.children.splice(e.children.indexOf(c), 1); c.parentNode = null; };
  return e; };
const hechos = [];
class ChartF { constructor(ctx, cfg) { Object.assign(this, cfg); } destroy() {} update() {} }
globalThis.Chart = ChartF;
let charts = {}, detailSensor = "COMB", includeFarDistance = false, _fullHistoryLoaded = true, currentVolcano = null;
const allData = {}, BASE_PATH = "", LEVELS = [{ max: 0 }, { max: 1, label: "a" }, { max: Infinity, label: "b" }];
const sensorVisible = { MODIS: true, VIIRS375: true, VIIRS750: true }; const TXT_NIVELES = "";
const ETIQUETA_SENSOR = { MODIS: "MODIS", VIIRS375: "VIIRS 375", VIIRS750: "VIIRS 750" };
const DiurnoTablero = { SIMBOLO: "\\u2600", RAYOS: "#ffc400", iconoSol: () => "sol", TEXTO: "" };
const nombreSensor = s => s, parseUtcMs = s => Date.parse(s.replace(" ", "T") + "Z"), getLevel = v => ({ key: "nd", label: "x" });
const sensorGroup = s => s.startsWith("MODIS") ? "MODIS" : s.includes("750") ? "VIIRS750" : "VIIRS375";
const isThermalArtifact = () => false, escenaSinDato = () => null, isValidDetection = r => r.v > 0, esAnclaHonesta = () => false;
const mirovaEqVrpDisplay = (r, km, lejos) => (lejos || !r.lejos ? r.v : 0);
const setPersistedJSON = (k, v) => hechos.push([k, JSON.stringify(v)]);
const renderDetail = () => hechos.push("detalle"), buildLegend = () => hechos.push("leyenda"), buildCards = () => {}, buildAlertSummary = () => {},
      buildOverviewMap = () => {}, buildNRTTable = () => {};
window.scrollY = 0; window.scrollTo = () => {};
""" + _bloque("const EVOL_DIAS = [", "// ── Sensor legend ───")
            + """
const hace = h => new Date(Date.now() - h * 3600000).toISOString().slice(0, 16).replace("T", " ");
const R = [];
let h = 100;
for (const s of ["MODIS_AQUA", "VIIRS_SNPP", "VIIRS_SNPP_750"]) for (const dia of [false, true]) for (const [v, lejos] of [[2, false], [3, true], [0, false]])
  R.push({ datetime_utc: hace(h--), sensor: s, v, lejos, _diurna: dia, hotspot_dist_km: 1, n_anomalous_pixels: 0 });
R.push({ datetime_utc: hace(2), sensor: "VIIRS_SNPP", v: 5, _diurna: true, hotspot_dist_km: 1 });   // la última: de día
R.reverse().reverse();
const V = { name: "X", inner_radius_km: 5, radius_km: 25, fuente: "sombra_34" };
function ver() {
  const host = el("div"), o = {};
  for (const modo of ["log", "lin", "dist"]) { evolModo = modo; armarEvolucion(host, V, { records: R }, 5, {});
    o[modo] = EVOL_PANELES.map(k => { const ds = charts[k].data.datasets, pts = ds.filter(d => !d.ultimaPasada).flatMap(d => d.data.map(x => x.p));
      const g = {}; for (const p of pts) { const c = p.grupo + (p.dia ? " dia" : " noche"); g[c] = (g[c] || 0) + 1; }
      return { g, estrella: ds.some(d => d.ultimaPasada), marcas: charts[k].options.plugins.lineasEvol.marcas.length,
               leyenda: ds.filter((d, i) => charts[k].options.plugins.legend.labels.filter({ datasetIndex: i }, { datasets: ds })).map(d => d.claveLeyenda || d.label) }; }); }
  o.caja = host.querySelector(".evol-ultima").textContent;
  return o;
}
""")


def test_apagar_un_sensor_o_el_dia_en_todas_las_ventanas_y_modos(tmp_path):
    o = _node(_pagina() + """
const out = { todo: ver() };
alternarSeries("VIIRS375"); out.sin375 = ver(); alternarSeries("VIIRS375");
alternarSeries("DIA"); out.sinDia = ver(); out.hechosDia = hechos.slice(-2); alternarSeries("DIA"); out.vuelta = ver();
out.hechos = hechos.slice(0, 3);
console.log(JSON.stringify(out));""", tmp_path)
    todos = {f"{g} {t}": 2 for g in ("MODIS", "VIIRS375", "VIIRS750") for t in ("noche", "dia")}
    todos["VIIRS375 dia"] = 3
    for modo in ("log", "lin", "dist"):
        for i in range(3):
            assert o["todo"][modo][i]["g"] == todos, (modo, i)                      # control: los soles estaban
            assert o["todo"][modo][i]["marcas"] == 6 and o["todo"][modo][i]["estrella"]
            assert o["sin375"][modo][i]["g"] == {k: v for k, v in todos.items() if "375" not in k}
            assert o["sin375"][modo][i]["marcas"] == 4
            assert o["sinDia"][modo][i]["g"] == {k: v for k, v in todos.items() if "noche" in k}
            assert o["sinDia"][modo][i]["marcas"] == 3
            assert o["sinDia"][modo][i]["estrella"] is False                        # la última es de día: sin su sol, sin estrella
            assert set(o["todo"][modo][i]["leyenda"]) == {"fuera", "★ Última pasada"}   # lo demás lo dicen los botones
    assert "de día" in o["sinDia"]["caja"]                                           # el estado del volcán no se esconde
    assert o["vuelta"] == o["todo"]
    assert o["hechos"][0] == ["vrp_sensors_v3", '{"MODIS":true,"VIIRS375":false,"VIIRS750":true}']
    assert "detalle" in o["hechos"] and "leyenda" in o["hechos"]
    assert o["hechosDia"][1] == "detalle"                                            # el día no redibuja la portada


def test_botones_accesibles_y_nota(tmp_path):
    o = _node(_pagina() + """
const dp = mk("div"), evolHost = mk("div"); dp.appendChild(evolHost);
const clics = [];
detailSensor = "COMB"; sensorVisible.VIIRS375 = false;
const sec = VistaGrafico.montar(dp, { evolHost, evol: ventanasEvol(), filtros: filtrosGrafico(), alFiltrar: k => clics.push(k) });
// montar usa append(...) de nodos: los botones van antes del gráfico
const b = sec.querySelectorAll(".vg-filtro");
b[1].oyentes.click();
const orden = sec.children.map(c => c.className);
detailSensor = "MODIS";
console.log(JSON.stringify({ b: b.map(x => [x.attrs["data-clave"], x.attrs["aria-pressed"], x.querySelector(".vg-filtro-txt").textContent]), clics, orden,
  nota: sec.querySelector(".vg-filtros-nota").textContent, soloModis: filtrosGrafico().map(f => f.clave), modisApagado: (sensorVisible.MODIS = false, filtrosGrafico().map(f => f.clave)),
  tres: VistaGrafico.textoApagados(["MODIS", "VIIRS 750", "VIIRS 375"].map(r => ({ clave: r, rotulo: r, encendido: false }))),
  sinNota: VistaGrafico.textoApagados([{ clave: "MODIS", encendido: true }]), dia: VistaGrafico.textoApagados([{ clave: "DIA", encendido: false }]) }));""",
              tmp_path)
    assert sorted(o["b"]) == sorted([["MODIS", "true", "MODIS"], ["VIIRS750", "true", "VIIRS 750"],
                                     ["VIIRS375", "false", "VIIRS 375"], ["DIA", "true", "Día"]])
    assert o["clics"] == [o["b"][1][0]]
    assert o["orden"][1] == "vg-filtros"   # entre la cabecera y el gráfico
    assert "VIIRS 375" in o["nota"] and "VRE" in o["nota"] and "siguen contando" in o["nota"]
    assert o["tres"].startswith("Apagado: MODIS, VIIRS 750 y VIIRS 375. ")
    assert o["soloModis"] == ["DIA"] and o["modisApagado"] == ["MODIS", "DIA"]   # S239: el sensor de la pestaña, sólo si está apagado
    assert o["sinNota"] == "" and o["dia"] == "Las pasadas de día no se dibujan."


def test_un_solo_estado_y_las_barras_lo_respetan():
    leyenda = _bloque("function buildLegend()", "// ── UTC Clock")
    assert "alternarSeries(s.key)" in leyenda and "setPersistedJSON" not in leyenda
    rd = _bloque("function renderDetail()", "// ── S184: evolución")
    assert "alFiltrar: alternarSeries" in rd
    assert "puntosDiarios(sensorVisible.DIA === false ? [] : filteredDia" in rd
    dist = rd[rd.index("function buildDistanceData"):rd.index("function buildVREData")]
    assert re.search(r"_diurna === true && sensorVisible\.DIA === false\) continue", dist)
