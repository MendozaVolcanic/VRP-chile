# -*- coding: utf-8 -*-
"""S235: cuatro fallas chicas de presentación halladas al recorrer el tablero publicado como una persona de turno.

QUÉ FIJA, ejecutando el código de las páginas con node:
(1) en la tarjeta del mosaico, con dos sensores en el mismo minuto, el rótulo ÚLTIMA dice la misma pasada que el número
    grande (la más fuerte de ese instante, la regla de latestVRP). Caso real: Láscar, 2026-12-24 05:42 UTC, 0,557 MW en
    VIIRS 375 y 0,45 MW en VIIRS 750: el número decía 0.56 y el rótulo 0.45;
(2) los ejes de fecha de index, diario y archivo dicen los meses en español (el adaptador de Chart.js trae sólo inglés);
(3) el diario escribe «Láscar» con tilde;
(4) si un archivo .js no llega (404 o vacío) y la página se detiene, lo dice, en vez de quedar en «Cargando».
No revisa el dibujo: eso se miró en Chrome sobre una copia del sitio.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"


def _node(codigo, tz="America/Santiago"):
    import os
    r = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=60,
                       env={**os.environ, "TZ": tz})
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def _leer(nombre):
    return (FRONT / nombre).read_text(encoding="utf-8")


@pytest.mark.parametrize("orden", ["[a, b]", "[b, a]"])
def test_ultima_con_empate_de_hora_es_la_mas_fuerte(orden):
    js = ("const T = require(" + json.dumps(str(FRONT / "tarjeta_grafico.js")) + ");"
          "const a = {t: 5, v: 0.557}, b = {t: 5, v: 0.45}, vieja = {t: 1, v: 0.66};"
          "const p = [vieja].concat(" + orden + ");"
          "const m = T.maximaYUltima(p); process.stdout.write(JSON.stringify([m.max.v, m.ult.v]));")
    assert _node(js) == [0.66, 0.557]


def test_ultima_sigue_siendo_la_mas_nueva():
    js = ("const T = require(" + json.dumps(str(FRONT / "tarjeta_grafico.js")) + ");"
          "process.stdout.write(JSON.stringify(T.maximaYUltima([{t: 1, v: 9}, {t: 3, v: 1}, {t: 2, v: 5}]).ult.t));")
    assert _node(js) == 3


def test_marca_de_fecha_en_espanol():
    js = ("const P = require(" + json.dumps(str(FRONT / "periodo.js")) + ");"
          "const f = (s, u) => P.marcaFecha.call({_unit: u}, new Date(s).getTime());"
          "process.stdout.write(JSON.stringify([f('2026-12-24T12:00', 'day'), f('2026-01-05T12:00', 'week'),"
          "f('2026-08-01T00:00', 'month'), f('2026-04-24T09:30', 'hour')]));")
    assert _node(js) == ["24 dic", "5 ene", "ago 2026", "24 abr 09:30"]


def test_todos_los_ejes_de_fecha_a_la_vista_usan_la_marca():
    for nombre in ("index.html", "diario.html", "archivo.html"):
        texto = _leer(nombre)
        ejes = [m.start() for m in re.finditer(r"""type:\s*["']time["']""", texto)]
        assert ejes, nombre
        for i in ejes:
            trozo = texto[i:i + 620]
            if re.search(r"display:\s*false", trozo[:160]):
                continue   # el minigráfico no muestra su eje
            assert re.search(r"callback\(ms\) \{ return Periodo\.(marcaFecha\.call\(this, ms\)|rotuloEje\(ms, )", trozo), (nombre, trozo[:120])
    assert 'src="periodo.js"' in _leer("archivo.html")


def test_diario_escribe_lascar_con_tilde():
    fila = next(x for x in _leer("diario.html").splitlines() if '{ name: "Lascar"' in x)
    assert 'display: "Láscar"' in fila


GUARDIA = re.compile(r'<script id="guardia-carga">(.*?)</script>', re.S)


@pytest.mark.parametrize("pagina,ident", [("index.html", "status-text"), ("mosaico.html", "updated-label"), ("diario.html", None)])
def test_si_un_script_falta_la_pagina_lo_dice(pagina, ident):
    html = _leer(pagina)
    m = GUARDIA.search(html)
    assert m, pagina + ": sin guardia de carga"
    assert m.start() < html.index('src="periodo.js"'), "va antes que los módulos del tablero"
    js = ("let f; const window = {addEventListener: (n, g) => { if (n === 'error') f = g; }};"
          "const punto = {className: 'status-dot'}, et = {textContent: 'Cargando datos', previousElementSibling: punto};"
          "const grid = {children: [], textContent: ''};"
          "const document = {getElementById: i => i === " + json.dumps(ident) + " ? et : i === 'grid' && " + json.dumps(ident is None) + " ? grid : null};"
          + m.group(1) +
          "const o = ident => (et.textContent + '|' + punto.className + '|' + grid.textContent);"
          "f({}); const recurso = o(); f({message: 'VOLCANOES is not defined'}); const caido = o();"
          "et.textContent = 'Datos al día'; punto.className = 'status-dot mon-fresh'; grid.children = [1]; grid.textContent = 'x';"
          "f({message: 'otro'}); process.stdout.write(JSON.stringify([recurso, caido, o()]));")
    recurso, caido, sano = _node(js)
    assert recurso == "Cargando datos|status-dot|"            # una imagen que no llega no es una caída
    assert "No se pudo cargar el tablero" in caido
    if ident:
        assert "mon-stale" in caido
    assert sano == "Datos al día|status-dot mon-fresh|x"  # con la página ya pintada no se toca
