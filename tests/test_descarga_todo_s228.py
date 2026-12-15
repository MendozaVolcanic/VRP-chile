# -*- coding: utf-8 -*-
"""S228 (aprobado por Nicolás el 2026-12-15): un CSV con todas las pasadas de todos los volcanes del tablero.

POR QUÉ. Son unos 630 MB de JSON: hay que leer un volcán a la vez, soltar el hilo para no congelar la pestaña y no callar
un volcán que no se pudo leer. Y cada fila tiene que decir lo mismo que el tablero: qué se publica, de noche o de día, y si
el volcán tiene referencia de MIROVA o es preliminar. Sólo display.

QUÉ FIJA: (1) armar(): una cabecera, una fila por pasada, volcanes en serie, pausas dentro de un volcán, cancelación y
fallas nombradas; (2) filaDeTodo (la real de index.html): serie, turno, publicada y la potencia vacía cuando no se midió;
(3) leerSerieCompleta: sombra más historia en los preliminares, un 404 de la historia no es falla y otra falla sí, con un
reintento; (4) el CSV de un volcán usa las mismas columnas; el módulo carga en la línea G8.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"
IDX = (FRONT / "index.html").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(js):
    cab = "const T = require(" + json.dumps(str(FRONT / "descarga_todo.js")) + "), D = require(" + json.dumps(str(FRONT / "descargas.js")) + ");\n"
    r = subprocess.run(["node", "-e", cab + "(async () => {\n" + js + "\n})().catch(e => { console.error(e.stack); process.exit(1); });"],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_armar_en_serie_con_pausas_fallas_y_cancelacion():
    o = _node("""
const vs = ["A", "B", "C"].map(n => ({ name: n, display: "Volcán " + n }));
let vivos = 0, maxVivos = 0, reloj = 0, pausas = 0; const avances = [];
const o = { volcanes: vs, columnas: ["volcan", "n"], campo: D.campoCsv, ahora: () => (reloj += 10), pausa: async () => { pausas++; },
  leer: async v => { vivos++; maxVivos = Math.max(maxVivos, vivos); await null; vivos--; if (v.name === "B") return { records: [], faltas: ["HTTP 500"] };
                     if (v.name === "C") return { records: [1, 2, 3, 4, 5, 6, 7, 8, 9], faltas: [] }; return { records: [1, 2], faltas: [] }; },
  fila: (v, r) => [v.name + ",x", r], alAvance: a => avances.push(a.hechos) };
const r = await T.armar(o);
const txt = Buffer.from(await new Blob(r.partes).arrayBuffer()).toString("utf8");
let n = 0;
const c = await T.armar(Object.assign({}, o, { cancelado: () => ++n > 2 }));
const explota = await T.armar(Object.assign({}, o, { leer: async () => { throw new Error("red"); } }));
console.log(JSON.stringify({ txt, filas: r.filas, bytes: r.bytes === Buffer.byteLength(txt), faltas: r.faltas.map(f => f.volcan.name + f.falta), maxVivos, pausas, avances: avances.slice(0, 4),
  c: c.cancelado, nFallas: explota.faltas.length, fin: T.textoFinal(r), ok: T.textoFinal({ filas: 1234567, bytes: 8.2e7, faltas: [] }) }));""")
    lineas = o["txt"].split("\r\n")
    assert lineas[0] == "\ufeffvolcan,n" and lineas[1] == '"A,x",1' and len(lineas) == 1 + 11 + 1
    assert o["filas"] == 11 and o["bytes"] and o["faltas"] == ["BHTTP 500"]
    assert o["maxVivos"] == 1 and o["pausas"] >= 2 and o["avances"] == [0, 1, 2, 3]
    assert o["c"] is True and o["nFallas"] == 3
    assert "INCOMPLETO" in o["fin"] and "Volcán B (HTTP 500)" in o["fin"]
    assert o["ok"] == "Listo: 1.234.567 pasadas, 82 MB."


def _reglas():
    i = IDX.index("const COLUMNAS_CSV = ")
    return IDX[i:IDX.index('if (typeof DescargaTodo !== "undefined")', i)]


PREVIO = """
const H = require(%s);
const Historia34 = H, SOMBRA_34_BASE = "S/", BASE_PATH = "", PLAZO_HISTORIA_MS = 1, allData = {};
const esPreliminar = v => v.fuente === "sombra_34", origenClaseDePasada = () => "crater";
const derivadas = []; const derivarClaseSombra = rs => derivadas.push(rs.length);
const enrichWithMirovaConfirmation = () => {}, DiurnoTablero = { marcar: rs => rs.forEach(r => { r._diurna = r.datetime_utc.includes(" 18:"); }) };
const todasPasadasEvol = ([r]) => [{ estado: r.e, y: r.y }];
const pedidos = []; let RESP = {};
const leerJSON = async u => { pedidos.push(u); const a = RESP[u]; return Array.isArray(a) ? a.shift() : a || { datos: null, falla: "HTTP 404" }; };
""" % json.dumps(str(FRONT / "historia_34.js"))


def test_la_fila_dice_serie_turno_y_publicacion():
    o = _node(PREVIO + _reglas() + """
const once = { name: "Lascar", display: "Láscar", inner_radius_km: 5 }, prel = { name: "Osorno", display: "Osorno", fuente: "sombra_34" };
const f = (v, r) => { const x = filaDeTodo(v, Object.assign({ datetime_utc: "2026-12-01 06:00", sensor: "MODIS_AQUA" }, r)); return x.slice(0, 7).concat(x.length === COLUMNAS_TODO.length, x[7]); };
console.log(JSON.stringify({ c: COLUMNAS_TODO.slice(0, 8), a: f(once, { e: "crater", y: 1.5, _diurna: true }), b: f(prel, { e: "fuera", y: 2 }),
  sd: f(prel, { e: "sin_datos" }), nm: f(prel, { e: "no_medido" }), nada: f(once, { e: "nada" }) }));""")
    assert o["c"] == ["volcan", "volcan_nombre", "serie", "turno", "publicada", "estado", "vrp_tablero_mw", "datetime_utc"]
    assert o["a"] == ["Lascar", "Láscar", "referencia_mirova", "dia", "si", "crater", 1.5, True, "2026-12-01 06:00"]
    assert o["b"][2:7] == ["preliminar", "noche", "no", "fuera", 2]
    assert o["sd"][4:7] == ["no", "sin_datos", ""] and o["nm"][6] == "" and o["nada"][6] == 0


def test_leer_serie_completa():
    o = _node(PREVIO + _reglas() + """
const P = { name: "Osorno", fuente: "sombra_34" }, S = "S/Osorno.json", HI = H.HISTORIA_34_BASE + "Osorno.json";
const rec = d => ({ datetime_utc: d, sensor: "MODIS_AQUA" }), ok = (...d) => ({ datos: { records: d.map(rec) }, falla: null });
const ver = async v => { const r = await leerSerieCompleta(v); return [r.records.map(x => x.datetime_utc), r.faltas]; };
RESP = { [S]: ok("2026-11-04 06:00"), [HI]: ok("2026-10-01 18:00") }; const a = await ver(P);
RESP = { [S]: ok("2026-11-04 06:00") }; const b = await ver(P);
RESP = { [S]: ok("2026-11-04 06:00"), [HI]: { datos: null, falla: "falla de red" } }; pedidos.length = 0; const c = await ver(P), nc = pedidos.length;
const L = "data/mirova_equivalent/Lascar.json";
RESP = { [L]: [{ datos: null, falla: "falla de red" }, ok("2026-11-04 06:00")] }; const d = await ver({ name: "Lascar" });
RESP = {}; const e = await ver({ name: "Lascar" });
console.log(JSON.stringify({ a, b, c, nc, d, e, derivadas }));""")
    assert o["a"] == [["2026-10-01 18:00", "2026-11-04 06:00"], []]
    assert o["b"] == [["2026-11-04 06:00"], []]                       # sin historia todavía: no es una falla
    assert o["c"][1] == ["historia: falla de red"] and o["nc"] == 3   # se reintentó una vez
    assert o["d"] == [["2026-11-04 06:00"], []]
    assert o["e"] == [[], ["HTTP 404"]]                               # en los 11 sí lo es
    assert o["derivadas"] == [2, 1, 1]


def test_cableado():
    lineas = IDX.splitlines()
    con = [i for i, l in enumerate(lineas) if 'src="descarga_todo.js"' in l]
    assert con == [i for i, l in enumerate(lineas) if 'src="descargas.js"' in l] and len(con) == 1
    i = IDX.index("function exportCSV(")
    assert "COLUMNAS_CSV" in IDX[i:i + 300] and "valoresCsv(r)" in IDX[i:i + 300]
    js = (FRONT / "descarga_todo.js").read_text(encoding="utf-8")
    assert "\u2014" not in js and "\u2013" not in js
