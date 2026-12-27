# -*- coding: utf-8 -*-
"""S242: líneas de tiempo de los gráficos (frontend/periodo.js, `rejilla`), pedidas por Nicolás el 2026-12-27.

POR QUÉ. Sin líneas verticales no se puede decir a ojo qué noche fue un punto. Cada franja tiene que ser una noche entera: una
línea a la medianoche de Chile la partiría en dos. En ventanas largas, una por día se vuelve un achurado.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")


def _node(expr, antes=""):
    js = antes + "const P = require(" + json.dumps(str(FRONT / "periodo.js")) + "), T = s => Date.parse(s + 'Z');\n" \
         "const f = x => x.map(t => new Date(t).toISOString().slice(0, 16));\nconsole.log(JSON.stringify(" + expr + "));"
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_una_linea_por_noche_y_ninguna_la_parte():
    r = _node("f(P.rejilla(T('2026-11-26T15:00'), T('2026-12-26T15:00')))")
    assert r[0] == "2026-11-27T00:00" and r[-1] == "2026-12-26T00:00" and len(r) == 30
    assert all(x.endswith("T00:00") for x in r), "las pasadas nocturnas van de 00 a 08 UTC"


@pytest.mark.parametrize("desde,n,separacion", [("2026-09-27T00:00", 14, 7), ("2026-06-27T00:00", 27, 7)])
def test_tres_y_seis_meses_van_por_semana(desde, n, separacion):
    r = _node(f"P.rejilla(T('{desde}'), T('2026-12-27T00:00'))")
    assert len(r) == n and {b - a for a, b in zip(r, r[1:])} == {separacion * 86400000}


def test_mas_de_200_dias_va_por_mes():
    r = _node("f(P.rejilla(T('2025-02-15T00:00'), T('2026-12-27T00:00')))")
    assert len(r) == 22 and all(x[8:] == "01T00:00" for x in r) and r[0] == "2025-03-01T00:00"


def test_bordes():
    assert _node("[P.rejilla(5, 5), P.rejilla(9, 1), P.rejilla(NaN, 5), P.rejilla(1, 2)]") == [[], [], [], []]


def test_las_fechas_del_eje_caen_sobre_una_linea():
    for desde in ("2026-11-27T00:00", "2026-09-27T03:00", "2025-02-15T00:00"):
        todas, marcas = _node(f"[P.rejilla(T('{desde}'), T('2026-12-27T00:00')), P.marcasEje(T('{desde}'), T('2026-12-27T00:00'), 5)]")
        assert set(marcas) <= set(todas) and 3 <= len(marcas) <= 6, (desde, len(marcas))


def test_el_rotulo_por_mes_dice_el_mes_que_empieza():
    """En Chile las 00:00 UTC del 1 de marzo son la tarde del 28 de febrero: el eje de un año decía «28 feb»."""
    js = "process.env.TZ = 'America/Santiago';"
    r = _node("[P.rotuloEje(T('2026-03-01T00:00'), 365 * 86400000), P.rotuloEje(T('2026-03-02T00:00'), 30 * 86400000)]", js)
    assert r == ["mar 2026", "1 mar"]


def test_los_dos_graficos_la_usan():
    for pagina in ("mosaico.html", "index.html"):
        s = (FRONT / pagina).read_text(encoding="utf-8")
        assert "Periodo.rejillaPlugin" in s, pagina
    dibujo = _node("(() => { const px = []; P.rejillaPlugin.beforeDatasetsDraw({ chartArea: { top: 0, bottom: 9 }, scales: { x: { min: 0, "
                   "max: 3 * 86400000, getPixelForValue: t => t / 864000 } }, ctx: { save() {}, restore() {}, beginPath() {}, stroke() {}, "
                   "lineTo() {}, moveTo: x => px.push(x) } }); return px; })()")
    assert dibujo == [0.5, 100.5, 200.5, 300.5]
