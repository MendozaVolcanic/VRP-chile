# -*- coding: utf-8 -*-
"""S230: dos ajustes chicos de las tarjetas del mosaico (sólo display).

QUÉ FIJA, ejecutando los módulos del tablero con node:
(1) la clave de la barra explica las rayas naranjas de arriba del gráfico: llena, una pasada no midió el cráter; hueca,
    sensor saturado en el cráter; con el mismo color que dibuja el plugin de crater_no_medido.js, y sin ese módulo la
    clave no se rompe;
(2) cese_plataformas.js entrega la caja de cada rótulo «sin Terra» o «sin Suomi NPP» tal como lo escribe, y los rótulos de
    máxima y última de tarjeta_grafico.js la esquivan (antes sólo pagaban un costo por ir arriba y podían rozarla).
"""
import importlib.util
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
_m = importlib.util.spec_from_file_location("mosaico_s221_para_s230", RAIZ / "tests" / "test_mosaico_53_s221.py")
M = importlib.util.module_from_spec(_m)
_m.loader.exec_module(M)

CESE = json.dumps(str(FRONT / "cese_plataformas.js"))
TG = json.dumps(str(FRONT / "tarjeta_grafico.js"))
CNM = json.dumps(str(FRONT / "crater_no_medido.js"))

# Contexto de canvas falso: mide 5 px por letra y anota textos y rectángulos llenos.
CTX = """const out = {textos: [], rects: []};
const ctx = new Proxy({measureText: s => ({width: s.length * 5}),
  fillText(s, x, y) { out.textos.push([s, x, y, this.textAlign]); },
  fillRect(x, y, w, h) { out.rects.push([x, y, w, h]); }},
  {get: (o, k) => (k in o ? o[k] : () => {}), set: (o, k, v) => { o[k] = v; return true; }});
"""
# Un año de eje, gráfico angosto: los dos ceses de 2026 quedan pegados al borde derecho, arriba.
EJE = """const t0 = Date.parse('2026-01-01T00:00:00Z'), t1 = Date.parse('2026-12-16T00:00:00Z');
const a = {left: 46, right: 346, top: 0, bottom: 190};
const x = {type: 'time', min: t0, max: t1, getPixelForValue: t => 46 + 300 * (t - t0) / (t1 - t0)};
const y = {min: 0, max: 100, getPixelForValue: v => 190 - 190 * v / 100};
"""


def test_la_caja_del_cese_es_donde_se_escribe():
    o = M._node("const C = require(" + CESE + ");\n" + CTX + EJE + """
C.crearPlugin(C.CESES).afterDatasetsDraw({ctx, chartArea: a, scales: {x}});
process.stdout.write(JSON.stringify({textos: out.textos, cajas: C.cajasRotulos({ctx, chartArea: a, scales: {x}})}));""")
    assert [t[0] for t in o["textos"]] == ["sin Suomi NPP", "sin Terra"]
    assert len(o["cajas"]) == 2
    for (txt, xt, yt, alin), (bx, by, bw, bh) in zip(o["textos"], o["cajas"]):
        assert bw == len(txt) * 5 and bh > 0
        assert (bx + bw == xt) if alin == "right" else (bx == xt), (txt, xt, bx, bw, alin)
        assert by < yt <= by + bh, (txt, yt, by, bh)


def test_fuera_del_rango_no_hay_caja():
    o = M._node("const C = require(" + CESE + ");\n" + CTX + """
const t0 = Date.parse('2025-01-01T00:00:00Z'), t1 = Date.parse('2025-06-01T00:00:00Z');
const x = {type: 'time', min: t0, max: t1, getPixelForValue: t => 46 + 300 * (t - t0) / (t1 - t0)};
process.stdout.write(JSON.stringify(C.cajasRotulos({ctx, chartArea: {left: 46, right: 346, top: 0, bottom: 190}, scales: {x}})));""")
    assert o == []


def _choques_con_el_cese(tarjeta_js):
    # Barrido: la máxima bajo los rótulos de cese (25-nov, eje de un año) a varias alturas, y la última al final. Cuenta
    # los casos en que la caja de la máxima o de la última pisa un rótulo «sin ...». Con el costo de S229 eran 105.
    return M._node("globalThis.CesePlataformas = require(" + CESE + ");\nconst T = require(" + json.dumps(str(tarjeta_js))
                   + ");\n" + EJE + """
const pisa = (r, b) => r[0] < b[0] + b[2] && r[0] + r[2] > b[0] && r[1] < b[1] + b[3] && r[1] + r[3] > b[1];
const tc = Date.parse('2026-11-25T00:00:00Z'); let casos = 0, choques = 0;
for (let vm = 20; vm <= 99; vm += 2) for (let vd = 1; vd < vm; vd += 3) {
  const rects = [];
  const ctx = new Proxy({measureText: s => ({width: s.length * 5}), fillText() {}, fillRect(x, y, w, h) { rects.push([x, y, w, h]); }},
    {get: (o, k) => (k in o ? o[k] : () => {}), set: (o, k, v) => { o[k] = v; return true; }});
  const pasadas = [{t: tc, v: vm, dist: 0.3}, {t: t1 - 86400000, v: vd, dist: 0.2}];
  T.plugin.afterDatasetsDraw({ctx, chartArea: a, scales: {x, y}}, {}, {pasadas, fmt: v => v.toFixed(1)});
  const cese = CesePlataformas.cajasRotulos({ctx, chartArea: a, scales: {x}});
  casos++; if (rects.some(r => cese.some(b => pisa(r, b)))) choques++;
}
process.stdout.write(JSON.stringify({casos, choques}));""")


def test_maxima_y_ultima_no_pisan_el_rotulo_del_cese():
    o = _choques_con_el_cese(FRONT / "tarjeta_grafico.js")
    assert o["casos"] > 500 and o["choques"] == 0, o


def test_la_clave_explica_las_rayas_con_el_color_del_plugin():
    o = M._node("const CraterNoMedido = require(" + CNM + ");\n" + M._fuente(M.MOS, "claveRayasCrater")
                + "\nprocess.stdout.write(JSON.stringify({html: claveRayasCrater(), color: CraterNoMedido.COLOR}));")
    assert "una pasada no midió el cráter" in o["html"] and "sensor saturado en el cráter" in o["html"]
    assert o["html"].count(o["color"]) == 2 and 'class="raya hueca"' in o["html"]
    sin = M._node(M._fuente(M.MOS, "claveRayasCrater") + "\nprocess.stdout.write(JSON.stringify(claveRayasCrater()));")
    assert sin == ""
    assert "claveRayasCrater()" in M._fuente(M.MOS, "initBarraTarjetas")


def _rotulos_por_caso(ancho, alto, con_cese):
    # Cuántos rótulos (máxima y última) se dibujan en cada caso del barrido, en una tarjeta de ancho × alto px.
    return M._node(("globalThis.CesePlataformas = require(" + CESE + ");\n" if con_cese else "")
                   + "const T = require(" + json.dumps(str(FRONT / "tarjeta_grafico.js")) + ");\n" + f"""
const t0 = Date.parse('2026-01-01T00:00:00Z'), t1 = Date.parse('2026-12-16T00:00:00Z');
const a = {{left: 46, right: {46 + ancho}, top: 0, bottom: {alto}}};
const x = {{type: 'time', min: t0, max: t1, getPixelForValue: t => 46 + {ancho} * (t - t0) / (t1 - t0)}};
const y = {{min: 0, max: 100, getPixelForValue: v => {alto} - {alto} * v / 100}};
""" + """
const tc = Date.parse('2026-11-25T00:00:00Z'), n = [];
for (let vm = 20; vm <= 99; vm += 2) for (let vd = 1; vd < vm; vd += 3) {
  let k = 0;
  const ctx = new Proxy({measureText: s => ({width: s.length * 5}), fillText() {}, fillRect() { k++; }},
    {get: (o, q) => (q in o ? o[q] : () => {}), set: (o, q, v) => { o[q] = v; return true; }});
  T.plugin.afterDatasetsDraw({ctx, chartArea: a, scales: {x, y}}, {}, {pasadas: [{t: tc, v: vm, dist: 0.3}, {t: t1 - 86400000, v: vd, dist: 0.2}], fmt: v => v.toFixed(1)});
  n.push(k);
}
process.stdout.write(JSON.stringify(n));""")


def test_en_una_tarjeta_baja_no_se_pierde_ningun_rotulo():
    # Verificador de #1375: tomar el cese como ocupado dejaba sin lugar a la máxima o la última en tarjetas bajas (153 de
    # 787 casos a 180 × 100 px). Con el respaldo, nunca se dibujan menos rótulos que sin esquivar el cese.
    for ancho, alto in ((180, 100), (300, 120), (300, 190)):
        con, sin = _rotulos_por_caso(ancho, alto, True), _rotulos_por_caso(ancho, alto, False)
        assert len(con) == len(sin) > 500
        menos = [i for i, (c, s) in enumerate(zip(con, sin)) if c < s]
        assert menos == [], (ancho, alto, len(menos))
