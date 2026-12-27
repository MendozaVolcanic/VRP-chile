# -*- coding: utf-8 -*-
"""S245: tres defectos chicos del tablero.

QUÉ FIJA: (1) la portada y el mosaico no tocan el almacenamiento del navegador fuera de un try: si está bloqueado, leerlo
lanza una excepción y la portada quedaba sin tarjetas; (2) el aviso de la comparación corta una huella larga sin espacios,
que a 375 px ensanchaba la página a 444; (3) las noches sin pasadas de los años anteriores se nombran en la clave, con su
fecha, y su franja se ve aunque mida menos de un píxel.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"
necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _leer(n):
    return (FRONT / n).read_text(encoding="utf-8")


def _sueltos(src):
    """Líneas que usan el almacenamiento sin un `try {` antes en la misma línea o en la anterior."""
    lineas, out = src.splitlines(), []
    for i, l in enumerate(lineas):
        for m in re.finditer(r"\b(?:local|session)Storage\s*(?:\.|\[|\|\|)", l.split("//")[0]):
            if "try {" not in l[:m.start()] and "try {" not in (lineas[i - 1] if i else ""):
                out.append((i + 1, l.strip()))
    return out


def test_el_detector_de_usos_sueltos_ve_los_dos_casos():
    assert _sueltos('  sessionStorage.removeItem("x");') and _sueltos("a = localStorage['x'];")
    assert not _sueltos("try { localStorage.setItem(a, b); } catch (e) {}\n") and not _sueltos("  try {\n    const v = sessionStorage.getItem(k);")


def test_portada_y_mosaico_no_usan_el_almacenamiento_sin_try():
    for pagina in ("index.html", "mosaico.html"):
        src = _leer(pagina)
        modulos = [m for m in re.findall(r'<script src="([\w]+\.js)', src) if (FRONT / m).exists()]
        assert len(modulos) > 10
        for f in [pagina] + modulos:
            assert _sueltos(_leer(f)) == [], f


def test_el_aviso_de_la_comparacion_corta_palabras_largas():
    regla = re.search(r"\.vk-aviso \{([^}]*)\}", _leer("comparacion.html")).group(1)
    assert "overflow-wrap:anywhere" in regla


@necesita_node
def test_texto_de_las_noches_sin_pasadas():
    js = "const H = require(" + json.dumps(str(FRONT / "historia_atras.js")) + r""");
const h = (a, b) => [Date.parse(a + "Z"), Date.parse(b + "Z")];
console.log(JSON.stringify([
  H.textoHuecos([h("2024-07-30T06:36", "2024-08-02T03:00")]), H.textoHuecos([h("2023-03-01T00:00", "2023-03-03T12:30")]),
  H.textoHuecos([h("2022-12-29T05:00", "2023-01-04T05:00"), h("2024-07-30T06:36", "2024-08-02T03:00")]), H.textoHuecos([]), H.textoHuecos(null)]));"""
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["31 jul y 1 ago 2024", "2 mar 2023", "30 dic 2022 a 3 ene 2023; 31 jul y 1 ago 2024", "", ""]


def test_la_pagina_dibuja_la_franja_y_la_nombra_una_vez():
    src = _leer("index.html")
    pl = src[src.index("const lineasEvolPlugin = {"):src.index("const hLinea =")]
    franja = pl[pl.index("of o.huecos"):]
    assert "HistoriaAtras.COLOR_HUECO" in franja and "Math.max(p1 - p0, 4)" in franja
    assert "sin datos" not in franja                       # el nombre va en la clave, no también dentro del gráfico
    assert src.count("HistoriaAtras.claveHuecos(") == 1 and "huecos: esAtras ? huecosAtras : null" in src
