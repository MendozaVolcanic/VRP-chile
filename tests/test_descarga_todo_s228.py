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
import csv
import io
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
    f = IDX.index("function fuentesVolcan(")
    return IDX[f:IDX.index("\n}\n", f) + 3] + IDX[i:IDX.index('if (typeof DescargaTodo !== "undefined")', i)]


PREVIO = """
const H = require(%s), Descargas = D;
const Historia34 = H, SOMBRA_34_BASE = "S/", BASE_PATH = "", PLAZO_HISTORIA_MS = 1, allData = {};
const esPreliminar = v => v.fuente === "sombra_34", origenClaseDePasada = () => "crater";
const derivadas = []; const derivarClaseSombra = rs => derivadas.push(rs.length);
const enrichWithMirovaConfirmation = () => {}, PasadaPartida = { marcar() {} }, DiurnoTablero = { marcar: rs => rs.forEach(r => { r._diurna = r.datetime_utc.includes(" 18:"); }) };
const todasPasadasEvol = ([r]) => [{ estado: r.e, y: r.y }];
const pedidos = []; let RESP = {};
const leerJSON = async u => { pedidos.push(u); const a = RESP[u]; return Array.isArray(a) ? a.shift() : a || { datos: null, falla: "HTTP 404" }; };
""" % json.dumps(str(FRONT / "historia_34.js"))


def test_la_fila_dice_serie_turno_y_publicacion():
    o = _node(PREVIO + _reglas() + """
const once = { name: "Lascar", display: "Láscar", inner_radius_km: 5 }, prel = { name: "Osorno", display: "Osorno", fuente: "sombra_34" };
const f = (v, r) => { const x = filaDeTodo(v, Object.assign({ datetime_utc: "2026-12-01 06:00", sensor: "MODIS_AQUA" }, r)); return x.slice(0, 8).concat(x.length === COLUMNAS_TODO.length, x[8]); };
console.log(JSON.stringify({ c: COLUMNAS_TODO.slice(0, 9), a: f(once, { e: "crater", y: 1.5, _diurna: true }), b: f(prel, { e: "fuera", y: 2 }),
  sd: f(prel, { e: "sin_datos" }), nm: f(prel, { e: "no_medido" }), nada: f(once, { e: "nada" }) }));""")
    assert o["c"] == ["volcan", "volcan_nombre", "serie", "turno", "publicada", "estado", "vrp_publicado_mw", "vrp_incluyendo_lejanas_mw", "datetime_utc"]
    assert o["a"] == ["Lascar", "Láscar", "referencia_mirova", "dia", "si", "crater", 1.5, 1.5, True, "2026-12-01 06:00"]
    assert o["b"][2:8] == ["preliminar", "noche", "no", "fuera", 0, 2]   # fuera del cráter: no suma en lo publicado
    assert o["sd"][4:8] == ["no", "sin_datos", "", ""] and o["nm"][6:8] == ["", ""] and o["nada"][6:8] == [0, 0]


def test_ida_y_vuelta_por_el_lector_csv_y_suma_de_lo_publicado():
    """El archivo entero (filaDeTodo, armar y campoCsv reales) leído con csv de Python: un texto con coma, comillas y salto
    vuelve igual (no se escapa dos veces) y sumar la columna publicada da la suma de las filas publicadas."""
    raro = 'a,b "q"\nc'
    txt = _node(PREVIO + _reglas() + "const raro = " + json.dumps(raro) + """;
const v = { name: "Lascar", display: "Láscar, norte", inner_radius_km: 5 };
const R = [["crater", 1.5], ["fuera", 40], ["crater", 2], ["nada"], ["no_publicada"], ["sin_datos"]].map(([e, y]) => ({ e, y, datetime_utc: "2026-12-01 06:00", sensor: "MODIS_AQUA", discarded_reason: raro, vrp_mw: 7 }));
const r = await T.armar({ volcanes: [v], columnas: COLUMNAS_TODO, campo: D.campoCsv, leer: async () => ({ records: R, faltas: [] }), fila: filaDeTodo });
// y el CSV de un volcán, que usa los mismos valores
let blob = null; const Blob0 = Blob;
globalThis.URL.createObjectURL = b => { blob = b; return "blob:x"; }; globalThis.URL.revokeObjectURL = () => {};
globalThis.document = { createElement: () => ({ click() {} }), body: { appendChild() {}, removeChild() {} } };
exportCSV(v, R);
const leerBlob = async b => Buffer.from(await b.arrayBuffer()).toString("utf8");
console.log(JSON.stringify([await leerBlob(new Blob(r.partes)), await leerBlob(blob)]));""")
    filas = list(csv.DictReader(io.StringIO(txt[0].lstrip("\ufeff"), newline="")))
    assert len(filas) == 6 and all(f["discarded_reason"] == raro and f["volcan_nombre"] == "Láscar, norte" for f in filas)
    num = lambda x: float(x or 0)
    assert sum(num(f["vrp_publicado_mw"]) for f in filas) == sum(num(f["vrp_incluyendo_lejanas_mw"]) for f in filas if f["publicada"] == "si") == 3.5
    assert sum(num(f["vrp_incluyendo_lejanas_mw"]) for f in filas) == 43.5
    uno = list(csv.DictReader(io.StringIO(txt[1].lstrip("\ufeff"), newline="")))
    assert len(uno) == 6 and all(f["discarded_reason"] == raro and f["vrp_mw"] == "7" for f in uno)


def test_los_csv_dicen_por_que_una_escena_quedo_vacia_y_si_el_volcan_es_preliminar():
    """R5FB-105 (auditoría Codex, ronda 5). POR QUÉ: una escena que no se pudo medir se guarda con 0 MW, igual que una
    noche tranquila; sin el motivo, en la planilla no se distinguen. El de todos los volcanes ya trae «serie»; el de uno
    trae «preliminar». Las dos columnas van al final, para no correr las de siempre."""
    o = _node(PREVIO + _reglas() + """
let blob = null; globalThis.URL.createObjectURL = b => { blob = b; return "blob:x"; }; globalThis.URL.revokeObjectURL = () => {};
globalThis.document = { createElement: () => ({ click() {} }), body: { appendChild() {}, removeChild() {} } };
const b = { datetime_utc: "2026-12-01 06:00", sensor: "VIIRS_NOAA20_750", vrp_mw: 0, n_anomalous_pixels: 0 };
const R = [Object.assign({ e: "sin_datos", diag_codigo_mirova: { motivo_vacio: "escena_invalida" } }, b),
           Object.assign({ e: "nada", diag_codigo_mirova: { motivo_vacio: null } }, b), Object.assign({ e: "nada" }, b)];
const uno = async v => { exportCSV(v, R); return Buffer.from(await blob.arrayBuffer()).toString("utf8"); };
const prel = { name: "Osorno", display: "Osorno", fuente: "sombra_34" }, once = { name: "Lascar", display: "Láscar" };
console.log(JSON.stringify({ prel: await uno(prel), once: await uno(once), todo: R.map(r => filaDeTodo(prel, r)), c: COLUMNAS_TODO }));""")
    for cual, marca in (("prel", "si"), ("once", "no")):
        filas = list(csv.reader(io.StringIO(o[cual].lstrip("\ufeff"), newline="")))
        assert filas[0][-3:] == ["motivo_vacio", "pasada_parcial", "preliminar"]
        assert [f[-3:] for f in filas[1:]] == [["escena_invalida", "no", marca], ["", "no", marca], ["", "no", marca]]
        assert all(len(f) == len(filas[0]) for f in filas)
    i = o["c"].index("motivo_vacio")
    assert [f[i] or "" for f in o["todo"]] == ["escena_invalida", "", ""] and {f[o["c"].index("serie")] for f in o["todo"]} == {"preliminar"}


def test_cancelar_dentro_de_un_volcan_no_guarda():
    """montar() real con una página mínima: se aprieta Cancelar mientras se arman las filas del único volcán, o mientras se
    lee; no se crea ni se baja ningún archivo. Control: sin cancelar, sí."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("vista_s205", Path(__file__).with_name("test_tablero_vista_grafico_s205.py"))
    vista = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(vista)
    o = _node(vista.DOM + "const FUENTE = require('fs').readFileSync(" + json.dumps(str(FRONT / "descarga_todo.js")) + ", 'utf8');" + """
async function correr(cuando) {
  let creados = 0, clics = 0;
  URL.createObjectURL = () => { creados++; return "blob:x"; }; URL.revokeObjectURL = () => {};
  const pag = mk("main"), barra = mk("div"); barra.className = "orden-tarjetas"; pag.appendChild(barra);
  barra.insertAdjacentElement = (d, c) => pag.appendChild(c);
  document.querySelector = s => pag.querySelector(s); document.getElementById = () => null;
  document.createElement = t => { const e = mk(t); e.click = () => { clics++; }; e.removeAttribute = k => { delete e[k]; }; return e; };
  window.Descargas = D;
  new Function("module", FUENTE)(undefined);
  let parar = null, n = 0;
  window.DescargaTodo.montar({ volcanes: [{ name: "A" }], esPreliminar: () => false, columnas: ["n"],
    leer: async () => { if (cuando === "leyendo") parar(); return { records: new Array(cuando === "filas" ? 40 : 3).fill(1), faltas: [] }; },
    fila: () => { if (cuando === "filas") { if (n++ === 5) parar(); const t = Date.now(); while (Date.now() - t < 2); } return [1]; } });
  const b = pag.querySelectorAll("button"), bajar = b.find(x => /Preparar/.test(x.textContent)), can = b.find(x => x.textContent === "Cancelar");
  parar = () => can.oyentes.click();
  await bajar.oyentes.click();
  return [creados, clics, pag.querySelector(".descarga-todo-txt").textContent];
}
console.log(JSON.stringify([await correr("filas"), await correr("leyendo"), await correr("nunca")]));""")
    cancelada = [0, 0, "Descarga cancelada: no se guardó ningún archivo."]
    assert o[0] == cancelada and o[1] == cancelada
    assert o[2][:2] == [1, 1] and o[2][2].startswith("Listo: 3 pasadas")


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


def test_un_solo_lugar_arma_las_direcciones():
    o = _node(PREVIO + _reglas() + """
const p = { name: "Osorno", fuente: "sombra_34" }, m = { name: "Lascar", hasMirova: true };
console.log(JSON.stringify([fuentesVolcan(p), fuentesVolcan(p, "_recent").propia, fuentesVolcan(m), fuentesVolcan(m, "_recent").propia]));""")
    assert o[0]["propia"] == o[1] == "S/Osorno.json" and o[0]["mirova"] is None and o[0]["historia"].endswith("/historia_34/Osorno.json")
    assert o[2] == {"propia": "data/mirova_equivalent/Lascar.json", "mirova": "data/mirova/Lascar.json", "historia": None}
    assert o[3] == "data/mirova_equivalent/Lascar_recent.json"
    for f in ("loadVolcano", "leerSerieCompleta"):                     # el tablero y el CSV la usan, y no arman rutas propias
        i = IDX.index("async function " + f + "(")
        cuerpo = IDX[i:IDX.index("\n}\n", i)]
        assert "fuentesVolcan(v" in cuerpo and "SOMBRA_34_BASE" not in cuerpo and '"data/' not in cuerpo, f


def test_cableado():
    lineas = IDX.splitlines()
    con = [i for i, l in enumerate(lineas) if 'src="descarga_todo.js"' in l]
    assert con == [i for i, l in enumerate(lineas) if 'src="descargas.js"' in l] and len(con) == 1
    i = IDX.index("function exportCSV(")
    assert "COLUMNAS_CSV" in IDX[i:i + 420] and "valoresCsv(r)" in IDX[i:i + 420]
    js = (FRONT / "descarga_todo.js").read_text(encoding="utf-8")
    assert "\u2014" not in js and "\u2013" not in js
