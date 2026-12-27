# -*- coding: utf-8 -*-
"""S242: «Ver un año antes» en la página del volcán (frontend/historia_atras.js).

POR QUÉ. Lo publicado empieza el 2025-02-15 y los años anteriores están comprimidos en data/historia_atras/<V>/<año>.json.gz.
Se baja uno por clic, nunca al abrir. Dos lecturas serían engañosas: que la tarjeta, «lo normal» o un aviso cambien según si
alguien apretó el botón, y que un tramo sin pasadas o mirado con menos VIIRS se lea como un volcán tranquilo.

QUÉ FIJA: (1) el módulo: qué años pide cada clic, 404, falla y reintento, todo o nada, unión por (fecha, sensor), huecos y
la frase de los satélites; (2) datosEvol: lo anterior va aparte de `pasadas`, de donde salen «última pasada» y «última con
calor»; (3) la página: los records anteriores no entran a allData y sí al período elegido; el selector y la hoja de estilo.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "historia_atras.js"
necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")
REQ = "const H = require(" + json.dumps(str(MODULO)) + ");\n"


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    assert m, "no encontré la función " + nombre
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


FETCH = REQ + r"""
const zlib = require("zlib"), PED = []; let R = {};
const gz = (n, a, recs, sats) => ({ status: 200, b: zlib.gzipSync(JSON.stringify({ volcano: n, anio: a, satelites: sats || [], records: recs })) });
global.fetch = async url => { const k = url.slice(H.BASE.length).replace(".json.gz", ""); PED.push(k); const r = R[k] || { status: 404 };
  if (r.red) throw new TypeError("Failed to fetch");
  return { status: r.status, ok: r.status === 200, arrayBuffer: async () => { const b = r.b; return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); } }; };
const v = { name: "V" }, est = [];
const o = { preparar: rs => rs.forEach(r => r.prep = true), resumir: rs => rs.map(r => ({ dt: r.datetime_utc, sensor: r.sensor, prep: r.prep })), alCambiar: e => est.push(e) };
const rec = (dt, s) => ({ datetime_utc: dt, sensor: s || "MODIS_AQUA" });
"""


@necesita_node
def test_un_clic_un_anio():
    o = _node(FETCH + r"""(async () => {
R = { "V/2025": gz("V", 2025, [rec("2025-02-14 05:00"), rec("2025-02-15 00:00")]), "V/2024": gz("V", 2024, [rec("2024-03-01 05:00")]), "V/2023": gz("V", 2023, []) };
const out = { antes: [H.records("V").length, H.ventana("V", Date.UTC(2026, 0, 1))] };
await H.pedir(v, o); out.p1 = PED.slice(); out.v1 = H.ventana("V", Date.UTC(2026, 0, 1)); out.recs = H.records("V").map(r => [r.datetime_utc, r.prep, r._atras]);
out.pas = H.pasadas("V").length;
await H.pedir(v, o); out.p2 = PED.slice(3 - 1); out.v2 = H.ventana("V", 0).rotulo;
await H.pedir(v, o); out.p3 = PED.slice(3); out.fin = [H.estado("V"), H.textoEstado("V"), H.ventana("V", 0).rotulo];
await H.pedir(v, o); out.p4 = PED.length; out.est = est; console.log(JSON.stringify(out)); })();""")
    assert o["antes"] == [0, None]
    assert o["p1"] == ["V/2025", "V/2024"]                    # el resto de 2025 viene con 2024: sin él quedaría un hueco
    assert o["v1"] == {"dias": 731, "rotulo": "Desde 2024"}
    assert o["recs"] == [["2025-02-14 05:00", True, True], ["2024-03-01 05:00", True, True]]   # nada desde el corte
    assert o["pas"] == 2
    assert o["p2"] == ["V/2023"] and o["v2"] == "Desde 2023"  # un año vacío no detiene el control
    assert o["p3"] == ["V/2022"] and o["fin"] == ["fin", "Por ahora no hay datos publicados anteriores a 2023.", "Desde 2023"]
    assert o["p4"] == 4                                       # apagado: no vuelve a pedir
    assert o["est"] == ["bajando", "lista", "bajando", "lista", "bajando", "fin"]


@necesita_node
def test_todo_o_nada_y_reintento():
    o = _node(FETCH + r"""(async () => { const out = {};
R = { "V/2025": gz("V", 2025, [rec("2025-01-02 05:00")]), "V/2024": { red: true } };
await H.pedir(v, o); out.red = [H.estado("V"), H.textoEstado("V"), H.records("V").length, H.ventana("V", 0)];
R["V/2024"] = { status: 503 }; await H.pedir(v, o); out.http = H.textoEstado("V");
const b = gz("V", 2024, [rec("2024-01-02 05:00")]).b; R["V/2024"] = { status: 200, b: b.subarray(0, 40) };
await H.pedir(v, o); out.cortado = [H.textoEstado("V"), H.records("V").length];
R["V/2024"] = gz("Otro", 2024, []); await H.pedir(v, o); out.ajeno = H.textoEstado("V");
const D = global.DecompressionStream; delete global.DecompressionStream; const n = PED.length;
await H.pedir(v, o); out.viejo = [H.textoEstado("V"), PED.length - n]; global.DecompressionStream = D;
R["V/2024"] = { status: 200, b }; await H.pedir(v, o); out.ok = [H.estado("V"), H.textoEstado("V"), H.records("V").length];
// sin 2024 pero con enero de 2025: se muestra lo que hay y se dice que no hay más; sin ninguno de los dos, nada
R = { "W/2025": gz("W", 2025, [rec("2025-01-02 05:00")]) };
await H.pedir({ name: "W" }, o); out.solo25 = [H.estado("W"), H.ventana("W", 0).rotulo];
await H.pedir({ name: "X" }, o); out.nada = [H.estado("X"), H.ventana("X", 0)];
out.memoria = H.records("V").length; console.log(JSON.stringify(out)); })();""")
    assert o["red"] == ["fallo", "No se pudo bajar 2024 y 2025: falla de red. Puedes reintentar.", 0, None]
    assert "HTTP 503" in o["http"]
    assert "dañado" in o["cortado"][0] and o["cortado"][1] == 0
    assert "no es de ese volcán" in o["ajeno"]
    assert "versión más nueva" in o["viejo"][0] and o["viejo"][1] == 0
    assert o["ok"] == ["lista", None, 2]
    assert o["solo25"] == ["fin", "Desde 2025"] and o["nada"] == ["fin", None]
    assert o["memoria"] == 0                                  # se guardan los años de dos volcanes


@necesita_node
def test_unir_huecos_y_satelites():
    o = _node(REQ + r"""
const D = 86400000, r = (dt, s, f) => ({ datetime_utc: dt, sensor: s, f });
const hoy = ["MODIS_AQUA", "VIIRS_NOAA20", "VIIRS_NOAA20_750", "VIIRS_NOAA21"].map(s => r("2026-12-26 05:00", s)).concat(r("2026-11-01 05:00", "VIIRS_SNPP"));
const h = H.satelitesDeHoy(hoy), a = (anio, ...satelites) => ({ anio, satelites });
console.log(JSON.stringify({
 u: H.unir([r("2025-01-02 01:00", "A", "v"), r("2024-01-01 01:00", "A", "v")], [r("2025-01-02 01:00", "A", "n"), r("2025-01-02 01:00", "B", "n")]).map(x => x.datetime_utc + x.sensor + x.f),
 g: H.huecos([{ t: 0 }, { t: 1.95 * D }, { t: 4.81 * D }, { t: 5.7 * D }]).map(x => x.map(t => +(t / D).toFixed(2))), h,
 uno: H.textoSatelites([a(2015, "AQUA", "SNPP", "TERRA")], h),
 grupo: H.textoSatelites([a(2013, "AQUA", "SNPP", "TERRA"), a(2012, "AQUA", "SNPP", "TERRA"), a(2011, "AQUA", "TERRA"), a(2010)], h),
 mismos: H.textoSatelites([a(2024, "AQUA", "NOAA20", "NOAA21", "SNPP", "TERRA")], h), sinHoy: H.textoSatelites([a(2015, "AQUA")], []),
 menos: H.textoSatelites([a(2019, "NOAA20", "SNPP")], h) }));""")
    assert o["u"] == ["2024-01-01 01:00Av", "2025-01-02 01:00An", "2025-01-02 01:00Bn"]   # en un choque gana lo cargado
    assert o["g"] == [[1.95, 4.81]]   # dos noches sin datos (31-jul y 1-ago de 2024: 2,86 días); una sola, no
    assert sorted(o["h"]) == ["AQUA", "NOAA20", "NOAA21"]
    cola = " Una noche en blanco ahí dice menos."
    # tres satélites, como hoy, pero un solo VIIRS: también avisa
    assert o["uno"] == "Menos VIIRS, los que ven el calor débil, que hoy (Aqua, NOAA-20 y NOAA-21): 2015, sólo Terra, Aqua y Suomi NPP." + cola
    assert ": 2011, sólo Terra y Aqua; 2012 a 2013, sólo Terra, Aqua y Suomi NPP." in o["grupo"]
    assert o["mismos"] is None and o["sinHoy"] is None
    assert o["menos"].startswith("Menos satélites que hoy (")


@necesita_node
def test_lo_anterior_no_entra_a_la_ultima_pasada():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    o = _node("const HistoriaAtras = require(" + json.dumps(str(MODULO)) + ");\n" + _fuente(src, "datosEvol") + r"""
const unirHistoriaEvol = (h, r) => r, todasPasadasEvol = r => r, tMinRecords = () => 0;
const p = (dt, grupo, y) => ({ dt, sensor: grupo, grupo, y });
const d = { records: [p("2026-01-01 05:00", "MODIS", 0), p("2026-01-02 05:00", "VIIRS375", 1)] }, atras = [p("2015-03-03 05:00", "MODIS", 9000), p("2015-03-03 06:00", "VIIRS375", 5)];
const f = (sensorKey, atras) => { const x = datosEvol({ d, sensorKey, visible: {}, atras }); return [x.pasadas.length, x.todos.length, (x.conAtras || []).map(q => q.dt.slice(0, 4) + q.grupo)]; };
console.log(JSON.stringify([f("COMB", atras), f("MODIS", atras), f("COMB", null)]));""")
    assert o[0] == [2, 1, ["2015MODIS", "2015VIIRS375", "2026MODIS", "2026VIIRS375"]]
    assert o[1] == [1, 0, ["2015MODIS", "2026MODIS"]]
    assert o[2] == [2, 1, []]


@necesita_node
def test_el_selector_muestra_la_ventana_solo_si_existe():
    o = _node("const V = require(" + json.dumps(str(FRONT / "vista_grafico.js")) + ");\n" + r"""
const f = [{ dias: 30 }, { dias: 90 }, { dias: 365 }], D = 86400000;
const con = V.opciones(f.concat({ dias: 1000, rotulo: "Desde 2024" }), "todo"), sin = V.opciones(f, "todo");
console.log(JSON.stringify([con.map(x => x.rotulo), sin.length, V.desdeMs("atras", con, 2000 * D, 7) / D, V.desdeMs("atras", sin, 2000 * D, 7) / D]));""")
    assert o == [["1 mes", "3 meses", "1 año", "Desde 2024", "Todo el período (barras)"], 4, 1000, 1635]


def test_la_pagina_cablea():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    lineas = src.splitlines()
    assert [i for i, l in enumerate(lineas, 1) if 'src="historia_atras.js"' in l] == \
           [i for i, l in enumerate(lineas, 1) if 'src="historia_34.js"' in l]           # misma línea (G8)
    assert "HistoriaAtras" not in _fuente(src, "loadVolcano")                            # nada se baja ni se une al cargar
    assert not re.search(r"allData\[[^\]]+\]\.records\s*=[^;\n]*HistoriaAtras", src)
    rd = _fuente(src, "renderDetail")
    assert "Periodo.filtrar(atras.length ? HistoriaAtras.unir(atras, d.records) : d.records, currentPeriodo)" in rd
    assert "if (r._atras) continue;" in _fuente(src, "computeMetrics")                       # MIROVA no tiene referencia de esos años aquí
    assert "anomaliaRelativa(d.records, det, innerKm)" in rd
    prep = rd[rd.index("HistoriaAtras.montar(panelGrafico"):]
    orden = [prep.index(x) for x in ("derivarClaseSombra(recs)", "enrichWithMirovaConfirmation(recs,", "marcarReferenciaPendiente(recs,",
                                     "DiurnoTablero.marcar(recs,", "todasPasadasEvol(recs, innerKm, v.name)")]
    assert orden == sorted(orden)
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    for regla in ('.vista-grafico:not([data-ventana="atras"]) .evol-panel-atras', '.vista-grafico[data-ventana="atras"] .evol-panel:not(.evol-panel-atras)',
                  '.vista-grafico:not([data-ventana="atras"]) .ha-solo-atras { display: none; }'):
        assert regla in css, regla


def test_sin_guiones_largos():
    for f in (MODULO, RAIZ / "scripts" / "armar_historia_atras.py", FRONT / "vista_volcan.css"):
        t = f.read_text(encoding="utf-8")
        assert "\u2014" not in t and "\u2013" not in t, f.name


def test_el_rotulo_de_la_maxima_dice_el_ano_en_la_ventana_larga():
    """En tres años de gráfico, «2 feb» no dice de cuál (S243)."""
    src = (Path(__file__).resolve().parents[1] / "frontend" / "index.html").read_text(encoding="utf-8")
    assert 'Periodo.rotuloEje(ms, 0) + (esAtras ? " " + new Date(ms).getFullYear() : "")' in src
