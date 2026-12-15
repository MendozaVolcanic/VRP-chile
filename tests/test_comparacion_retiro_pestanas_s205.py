# -*- coding: utf-8 -*-
"""S205 (orden del tablero aprobado por Nicolás, 2026-11-29): comparacion.html queda sólo con «Vía, K y MIROVA».

POR QUÉ. Las pestañas «1 · Histograma de distancia», «2 · Scatter de acuerdo 1:1» y «3 · Preview extensión PCC»
eran previews de S115, de antes de la vía «código MIROVA»: medían el detector anterior contra el CSV consolidado y no
correspondían a ninguna decisión abierta. En una página pública confundían. Se retiraron con su código (queda en el
historial de git), junto con Chart.js y Leaflet, que sólo ellas usaban. Sólo presentación: ningún valor cambia.

QUÉ FIJA:
(1) No vuelven: ni sus botones, ni sus secciones, ni sus funciones, ni las bibliotecas que sólo ellas cargaban.
(2) La pestaña que se usa sigue entera: cada id que lee frontend/comparacion_via_k.js existe en la página, las tres
    tablas con descarga siguen marcadas y BASE_PATH (lo único que el módulo toma de la página) se define antes de
    cargarlo. El script de la página se ejecuta en node y da la ruta base correcta.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Volver a poner un botón de pestaña retirada, o
borrar un id que el módulo lee, hace caer (1) o (2) (mutaciones de S205). (2) ¿Y si la lectura no encontrara nada? Las
listas de ids y de tablas se exigen no vacías antes de comparar.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
HTML = FRONT / "comparacion.html"
VIA_K = FRONT / "comparacion_via_k.js"


def _html():
    return HTML.read_text(encoding="utf-8")


def test_las_pestanas_retiradas_no_vuelven():
    src = _html()
    botones = re.findall(r'<button[^>]*class="tab-btn[^"]*"[^>]*data-tab="([a-z]+)"', src)
    assert botones == ["viak"], botones
    for pane in ("pane-dist", "pane-scatter", "pane-pcc"):
        assert pane not in src, pane
    # los textos se buscan en lo que se ve, sin los comentarios que explican el retiro
    visible = re.sub(r"<!--.*?-->", "", src, flags=re.S)
    visible = "\n".join(l for l in visible.splitlines() if not l.lstrip().startswith("//"))
    assert "Vía, K y MIROVA" in visible, "control: el texto de la pestaña que queda sí se ve"
    for texto in ("Histograma de distancia", "Scatter de acuerdo", "Preview extensión PCC", "Propuesto (3 zonas)",
                  "PREVIEW S115"):
        assert texto not in visible, texto
    for f in ("renderDist", "renderScatter", "renderPcc", "drawPcc", "classifyPcc", "ourSummitDetections",
              "loadMirovaCsv", "setupTabs", "populateSelectors"):
        assert not re.search(r"\bfunction\s+" + f + r"\b", src), f
    cargas = re.findall(r'<(?:script|link)\b[^>]*(?:src|href)="([^"]+)"', src)
    assert "comparacion_via_k.js" in cargas, "control: la lectura de cargas ve los módulos de la página"
    # S226: Chart.js vuelve sólo para «Volcán en el tiempo» (comparacion_tiempo.js, aprobado por Nicolás el 2026-12-14);
    # Leaflet sigue fuera.
    assert not [c for c in cargas if re.search(r"leaflet", c, re.I)], "sólo lo usaban las pestañas retiradas"
    assert [c for c in cargas if re.search(r"chart\.js", c, re.I)] == \
        ["https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"] and "comparacion_tiempo.js" in cargas


def test_la_pestana_via_k_sigue_entera():
    src, mod = _html(), VIA_K.read_text(encoding="utf-8")
    ids_usados = set(re.findall(r'\$\("(vk-[a-z-]+)"\)', mod)) | set(re.findall(r'botones\("(vk-[a-z-]+)"', mod))
    assert len(ids_usados) >= 14, ids_usados
    ids_pagina = set(re.findall(r'\bid="([^"]+)"', src))
    assert ids_usados <= ids_pagina, sorted(ids_usados - ids_pagina)
    assert 'class="pane active" id="pane-viak"' in src
    marcadas = set(re.findall(r'<table[^>]*id="(vk-[a-z]+)"[^>]*data-descarga="', src))
    assert marcadas == {"vk-dia", "vk-grid", "vk-disc"}
    assert src.index("const BASE_PATH") < src.index('<script src="comparacion_via_k.js"></script>') \
        < src.index('<script src="descargas.js"></script>')


@pytest.mark.skipif(shutil.which("node") is None, reason="se ejecuta con node")
def test_el_script_de_la_pagina_corre_y_da_la_ruta_base():
    src = _html()
    bloques = re.findall(r"<script>(.*?)</script>", src, flags=re.S)
    assert len(bloques) == 1, "un solo script en línea (el resto se retiró)"
    out = []
    for ruta in ("/VRP-chile/frontend/comparacion.html", "/VRP-chile/comparacion.html"):
        js = ("const window = { location: { pathname: " + json.dumps(ruta) + " } };\n" + bloques[0]
              + "\nprocess.stdout.write(JSON.stringify(BASE_PATH));")
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr[-2000:]
        out.append(json.loads(r.stdout))
    assert out == ["/", ""]
