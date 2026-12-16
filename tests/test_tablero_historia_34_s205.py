# -*- coding: utf-8 -*-
"""S205: historia de los 32 preliminares a pedido (frontend/historia_34.js; Tarea 8 del plan
docs/superpowers/plans/2026-11-13-historia-34-volcanos-via.md).

POR QUÉ. La sombra diaria de los 32 empieza el 2026-11-03; su historia con la misma vía desde el 2025-02-15 está en
data/historia_34/<V>.json (unos 14 MB cada una), fuera de Pages. Bajar las 32 al abrir la página serían unos 450 MB:
se baja sólo la del volcán abierto y sólo si lo que se mira empieza antes del primer record de su sombra. Se une por
(datetime_utc, sensor); un volcán sin historia (404) se ve como hoy. Sólo display: ningún valor publicado cambia.

QUÉ FIJA:
(1) unir: junta por (datetime_utc, sensor), en orden de fecha, sin duplicar, y en un choque gana la sombra; necesita:
    sólo si lo mirado empieza antes de la sombra (y «todo»).
(2) pedir con un fetch falso: un 200 deja la historia lista, preparada y unida a los datos del volcán; un 404 no
    cambia nada ni se vuelve a pedir; una falla se reintenta recién al minuto, y sólo cuando la página vuelve a pedir
    (S215, R7FT-102: el aviso lo dice así y no promete un reintento automático); un volcán de los 11 o un período que
    cabe en la sombra no piden nada; se guardan a lo más las historias de 3 volcanes.
(3) La página lo cablea: loadVolcano une la historia DESPUÉS de notarRecords (las marcas de cambio de detector son
    globales y los 32 nunca corrieron K) y en la misma línea (G8); renderDetail pide con el comienzo del período o de
    la ventana del gráfico, lo que empiece antes, y el selector de ventana vuelve a pedir.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Mutaciones comprobadas al escribirla: `necesita` que
devuelve siempre true cae (1) y (2); sin el corte del reintento cae (2); sin `alCambiar: pedirHistoria34` cae (3).
(2) ¿Y si la carga muriera? `_node` exige returncode 0 y cada caso compara contra valores esperados.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "historia_34.js"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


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


@necesita_node
def test_unir_y_necesita():
    js = "const H = require(" + json.dumps(str(MODULO)) + ");\n" + """
const hist = [{ datetime_utc: "2025-02-15 01:45", sensor: "MODIS_TERRA", f: "h" },
              { datetime_utc: "2026-11-02 06:18", sensor: "VIIRS_NOAA20", f: "h" },
              { datetime_utc: "2026-11-03 01:55", sensor: "VIIRS_NOAA20", f: "h" }];        // choque: gana la sombra
const sombra = [{ datetime_utc: "2026-11-03 01:55", sensor: "VIIRS_NOAA20", f: "s" },
                { datetime_utc: "2026-11-03 01:55", sensor: "VIIRS_NOAA20_750", f: "s" }];
const u = H.unir(hist, sombra);
const t0 = H.primerRecordMs(sombra);
console.log(JSON.stringify({ u: u.map(r => r.datetime_utc + "|" + r.sensor + "|" + r.f), sinHist: H.unir(null, sombra) === sombra,
  t0: new Date(t0).toISOString(), vacio: H.primerRecordMs([]),
  antes: H.necesita(t0 - 1, t0), despues: H.necesita(t0, t0), todo: H.necesita(-Infinity, t0), sinSombra: H.necesita(0, Infinity) }));
"""
    o = _node(js)
    assert o["u"] == ["2025-02-15 01:45|MODIS_TERRA|h", "2026-11-02 06:18|VIIRS_NOAA20|h",
                      "2026-11-03 01:55|VIIRS_NOAA20|s", "2026-11-03 01:55|VIIRS_NOAA20_750|s"]
    assert o["sinHist"] is True
    assert o["t0"] == "2026-11-03T01:55:00.000Z" and o["vacio"] is None   # Infinity sale como null en JSON
    assert o["antes"] is True and o["despues"] is False and o["todo"] is True and o["sinSombra"] is False


@necesita_node
def test_pedir_con_fetch_falso():
    js = r"""
global.window = global;
let AHORA = Date.parse("2026-11-29T12:00:00Z"); const DateReal = Date;
global.Date = class extends DateReal { static now() { return AHORA; } }; Date.parse = DateReal.parse;
const PEDIDOS = []; let RESP = {};
global.fetch = url => { PEDIDOS.push(url.split("/").pop()); const r = RESP[url.split("/").pop()] || { status: 404 };
  if (r.red) return Promise.reject(new TypeError("Failed to fetch"));
  return Promise.resolve({ status: r.status, ok: r.status === 200, json: async () => r.body }); };
new Function("module", require("fs").readFileSync(""" + json.dumps(str(MODULO)) + r""", "utf8"))(undefined);
const H = Historia34;
const espera = () => new Promise(r => setTimeout(r, 0));
const SOMBRA = [{ datetime_utc: "2026-11-03 01:55", sensor: "VIIRS_NOAA20" }];
const v = n => ({ name: n, fuente: "sombra_34" });
const out = {}; let listos = [];
const o = desde => ({ desdeMs: desde, preparar: recs => recs.forEach(r => r.preparado = true), alListo: e => listos.push(e) });
const ANTES = Date.parse("2026-10-30T00:00:00Z"), DESPUES = Date.parse("2026-11-20T00:00:00Z");
(async () => {
  // sin sombra leída: no se sabe dónde empieza, no se pide
  H.pedir(v("A"), o(ANTES)); out.sinSombra = PEDIDOS.length;
  const datosA = { records: SOMBRA.slice() }; H.unirEnDatos("A", SOMBRA, datosA);
  H.pedir(v("A"), o(DESPUES)); out.cabe = PEDIDOS.length;                        // el período cabe en la sombra
  H.pedir({ name: "Llaima", hasMirova: true }, o(ANTES)); out.once = PEDIDOS.length;   // los 11 no
  RESP["A.json"] = { status: 200, body: { records: [{ datetime_utc: "2025-02-15 01:45", sensor: "MODIS_TERRA" }] } };
  H.pedir(v("A"), o(ANTES)); out.cargando = [H.estado("A"), H.textoEstado("A")];
  H.pedir(v("A"), o(ANTES)); out.unaVez = PEDIDOS.length;
  await espera(); await espera(); await espera();
  out.lista = [H.estado("A"), H.textoEstado("A"), listos.slice()];
  H.unirEnDatos("A", null, datosA);
  out.unida = datosA.records.map(r => r.datetime_utc + (r.preparado ? "+p" : ""));
  const recarga = { records: SOMBRA.slice() }; H.unirEnDatos("A", SOMBRA, recarga);   // el sondeo de 5 min relee la sombra
  out.recarga = recarga.records.length;
  // 404: se ve como hoy y no se vuelve a pedir
  H.unirEnDatos("B", SOMBRA, { records: [] }); H.pedir(v("B"), o(ANTES)); await espera(); await espera(); await espera();
  out.b404 = [H.estado("B"), H.textoEstado("B")]; const n404 = PEDIDOS.length; H.pedir(v("B"), o(ANTES)); out.b404Otra = PEDIDOS.length - n404;
  // falla de red: lo dice y reintenta recién al minuto
  RESP["C.json"] = { red: true }; H.unirEnDatos("C", SOMBRA, { records: [] }); H.pedir(v("C"), o(ANTES));
  await espera(); await espera(); await espera();
  out.fallo = [H.estado("C"), H.textoEstado("C")];
  const n0 = PEDIDOS.length; H.pedir(v("C"), o(ANTES)); out.antesDelMinuto = PEDIDOS.length - n0;
  AHORA += 30000; H.pedir(v("C"), o(ANTES)); out.a30s = PEDIDOS.length - n0;   // S215 (verificador): ni a medio minuto
  AHORA += 31000; H.pedir(v("C"), o(ANTES)); out.trasElMinuto = PEDIDOS.length - n0;
  await espera(); await espera(); await espera();
  // a lo más 3 historias en memoria: la cuarta desplaza a la más vieja
  for (const n of ["D", "E", "F"]) { RESP[n + ".json"] = { status: 200, body: { records: [] } }; H.unirEnDatos(n, SOMBRA, { records: [] });
    H.pedir(v(n), o(ANTES)); await espera(); await espera(); await espera(); }
  out.enMemoria = ["A", "D", "E", "F"].map(n => H.estado(n));
  console.log(JSON.stringify(out));
})();
"""
    o = _node(js)
    assert o["sinSombra"] == 0 and o["cabe"] == 0 and o["once"] == 0
    assert o["cargando"] == ["cargando", "cargando historia…"]
    assert o["unaVez"] == 1
    assert o["lista"] == ["lista", None, ["lista"]]
    assert o["unida"] == ["2025-02-15 01:45+p", "2026-11-03 01:55"]
    assert o["recarga"] == 2
    assert o["b404"] == ["sin_historia", None] and o["b404Otra"] == 0
    assert o["fallo"][0] == "fallo" and "no se pudo bajar la historia de antes del 2026-11-03" in o["fallo"][1]
    # S215 (R7FT-102): nada reintenta solo; el texto no promete un reintento automático y dice qué lo dispara.
    assert "se reintenta" not in o["fallo"][1], o["fallo"][1]
    assert "Para reintentar, cambia el período, el sensor o la ventana del gráfico (pasado un minuto)" in o["fallo"][1],         o["fallo"][1]
    assert o["antesDelMinuto"] == 0 and o["a30s"] == 0 and o["trasElMinuto"] == 1
    assert o["enMemoria"] == [None, "lista", "lista", "lista"], o["enMemoria"]


def test_la_pagina_cablea_la_historia():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    lineas = src.splitlines()
    assert [i for i, l in enumerate(lineas, 1) if 'src="historia_34.js"' in l] == \
           [i for i, l in enumerate(lineas, 1) if 'src="descargas.js"' in l], "misma línea que los otros módulos (G8)"
    lv = _fuente(src, "loadVolcano")
    i_notar = lv.index("CambioDetector.notarRecords(allData[v.name].records)")
    i_unir = lv.index("if (sombra && window.Historia34) Historia34.unirEnDatos(v.name, data && data.records, allData[v.name]);")
    assert i_notar < i_unir, "la historia se une después de notarRecords"
    linea = [l for l in lineas if "Historia34.unirEnDatos(v.name, data && data.records" in l]
    assert len(linea) == 1 and "DiurnoTablero.marcar(allData[v.name].records, v.lat, v.lon);" in linea[0], "misma línea (G8)"
    rd = _fuente(src, "renderDetail")
    assert "Historia34.pedir(v, { desdeMs: Math.min(inicioPeriodo, desdeVentana)," in rd
    assert "const ahora = Date.now(), inicioPeriodo = Periodo.intervalo(currentPeriodo, ahora)[0];" in rd
    assert "preparar: recs => { derivarClaseSombra(recs); if (window.DiurnoTablero) DiurnoTablero.marcar(recs, v.lat, v.lon); }" in rd
    assert rd.index("pedirHistoria34();") < rd.index('el("div", "historia-34-estado")')
    assert "alCambiar: pedirHistoria34 }) : null;" in rd   # S226: montar devuelve el panel (enlace a la comparación)
    js = MODULO.read_text(encoding="utf-8")
    assert 'HISTORIA_34_BASE = "https://raw.githubusercontent.com/MendozaVolcanic/VRP-chile/main/data/historia_34/"' in js
    assert "notarRecords" not in js.split("(function (raiz)")[1], "el módulo no toca las marcas globales de cambio de detector"


@necesita_node
def test_unir_no_confunde_sensores_de_la_misma_hora():
    """R7FT-105 (auditoría Codex, ronda 7): el choque de test_unir_y_necesita traía el mismo sensor en los dos lados, así
    que la clave podía perder el sensor, o juntar VIIRS 375 con 750, y la prueba seguía en verde. Una pasada VIIRS da dos
    records con la misma hora (375 y 750 m): que la sombra traiga uno no borra el otro de la historia."""
    o = _node("const H = require(" + json.dumps(str(MODULO)) + ");\n" + """
const r = (sensor, f, dt) => ({ datetime_utc: dt || "2026-11-03 01:55", sensor, f });
const u = H.unir([r("VIIRS_NOAA20", "h"), r("VIIRS_NOAA20_750", "h"), r("VIIRS_NOAA20", "h", "2026-11-02 06:18")], [r("VIIRS_NOAA20", "s")]);
console.log(JSON.stringify(u.map(x => x.datetime_utc + "|" + x.sensor + "|" + x.f).sort()));""")
    assert o == ["2026-11-02 06:18|VIIRS_NOAA20|h", "2026-11-03 01:55|VIIRS_NOAA20_750|h", "2026-11-03 01:55|VIIRS_NOAA20|s"]
