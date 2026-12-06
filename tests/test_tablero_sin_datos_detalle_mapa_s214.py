# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, hallazgos A-303 y VA-01, CONFIRMADOS por el verificador VA): el encabezado del detalle
y el popup del mapa general dicen «Sin anomalía», no «Sin datos», a un volcán vigilado y tranquilo.

QUÉ PASABA. Desde S180 la tarjeta dice «Sin anomalía» cuando el volcán tiene una pasada medida en las últimas 48 h y
ninguna anomalía publicada; «Sin datos» queda para cuando no hay pasada medida (S192, F5-101; S207, R7FT-110). El
criterio vive en `rotuloNivel`, pero el encabezado del detalle (`level.label + " · máx "`) y el popup del mapa general
(`lv.label`) seguían usando el rótulo crudo del nivel cero. En el sitio vivo del 2026-12-06, 47 de los 53 volcanes del
mapa decían «Sin datos» en el popup teniendo una pasada medida en 48 h, 5 de ellos de los 11 Tier A
(experiments/_s213_audit/va/VEREDICTO.md, s_navegador_salidas.txt). La misma pantalla se contradecía: la tarjeta
«Sin anomalía», el detalle y el popup «Sin datos».

POR QUÉ IMPORTA. «Sin datos» se lee como «el sistema no mira ese volcán». Para el turno es otra cosa que «se midió y no
hubo nada»: lo primero pide revisar la cadena, lo segundo no.

QUÉ FIJA, con la página entera de index.html en node (arnés de tests/test_tablero_falla_de_carga_r4fef.py; el `L` de
Leaflet se cambia por uno que guarda el HTML de cada popup):
(1) Llaima (Tier A) con una pasada nocturna de hace 6 h y 0 MW: el encabezado del detalle dice «Sin anomalía · máx» y
    el popup del mapa «Sin anomalía»; ninguno dice «Sin datos».
(2) Antuco (preliminar) con la sombra detenida hace 6 días: el detalle y el popup siguen en «Sin datos» (sin pasada en
    48 h el sistema no sabe si hay anomalía, R7FT-110). Es el control de que el arreglo no pinta «Sin anomalía» siempre.
(3) La tarjeta, el detalle y el popup de un mismo volcán dicen lo mismo (el caso que vio el verificador en Copahue).
Sólo cambia el rótulo: nivel, color, tamaño del marcador y valores quedan igual.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main previo (420146b57) (1) y (3)
caen: detalle y popup decían «Sin datos». Las mutaciones van en la descripción del PR. (2) ¿Y si la carga muriera?
`_correr` exige returncode 0, cada caso exige 53 tarjetas sin errores de script y al menos 53 popups de volcán; si el
arnés cambia y el reemplazo del `L` no encuentra su línea, la prueba cae con mensaje.
"""
import json
import shutil
import subprocess

import pytest

import test_tablero_falla_de_carga_r4fef as arnes  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")

L_ORIGINAL = "const L = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : L), apply: () => L, construct: () => L });"
# Mismo talón, pero `bindPopup(html)` guarda el HTML en estado.popups (lo que el turno lee al tocar el marcador).
L_CON_POPUPS = ("estado.popups = [];\n  const L = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : "
                "k === 'bindPopup' ? (h => { estado.popups.push(String(h)); return L; }) : L), apply: () => L, construct: () => L });")
ANTES_DE_LEER = "  leer();\n  if (caso.detalle) {"
CON_POPUPS = "  leer();\n  out.popups = estado.popups;\n  if (caso.detalle) {"


def _correr(casos):
    h = arnes.HARNESS
    assert h.count(L_ORIGINAL) == 1, "el arnés de test_tablero_falla_de_carga_r4fef cambió su talón de Leaflet"
    assert h.count(ANTES_DE_LEER) == 1, "el arnés de test_tablero_falla_de_carga_r4fef cambió su lectura"
    h = h.replace(L_ORIGINAL, L_CON_POPUPS).replace(ANTES_DE_LEER, CON_POPUPS)
    datos = {"front": str(arnes.FRONT), "ahora": "2026-11-25T07:00:00Z", "casos": casos}
    r = subprocess.run(["node", "-e", h], input=json.dumps(datos), capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _popup(caso, display):
    """El popup del marcador del volcán en el mapa general (empieza con su nombre en negrita)."""
    p = [x for x in caso["popups"] if x.startswith("<b>" + display + "</b><br>")]
    assert len(p) >= 1, "no encontré el popup de " + display
    return p[-1]   # el último dibujo del mapa (buildOverviewMap se llama más de una vez)


def _encabezado(detalle):
    """Texto del detalle hasta el rótulo «· máx», donde va el nivel del período."""
    i = detalle.find(" · máx")
    assert i > 0, detalle[:300]
    return detalle[max(0, i - 40):i + 12]


@pytest.fixture(scope="module")
def pagina():
    return _correr({
        "llaima": arnes._index(detalle="Llaima"),
        "antuco_detenida": arnes._index(detalle="Antuco", edadSombraH=6 * 24),
    })


def test_control_la_pagina_monta(pagina):
    for k, c in pagina.items():
        assert c["rechazo"] is None and not c["errores"], (k, c["rechazo"], c["errores"])
        assert c["tarjetas"] == 53, (k, c["tarjetas"])
        volcanes = [x for x in c["popups"] if x.startswith("<b>") and "<small>" in x]
        assert len(volcanes) >= 53, (k, len(volcanes))


def test_detalle_de_un_volcan_tranquilo_dice_sin_anomalia(pagina):
    enc = _encabezado(pagina["llaima"]["detalle"])
    assert "Sin anomalía · máx" in enc, enc
    assert "Sin datos" not in enc, enc


def test_popup_de_un_volcan_tranquilo_dice_sin_anomalia(pagina):
    p = _popup(pagina["llaima"], "Llaima")
    assert "Sin anomalía" in p and "Sin datos" not in p, p


def test_sin_pasada_en_48h_sigue_sin_datos(pagina):
    c = pagina["antuco_detenida"]
    enc = _encabezado(c["detalle"])
    assert "Sin datos · máx" in enc, enc
    p = _popup(c, "Antuco")
    assert "Sin datos" in p and "Sin anomalía" not in p, p
    # Los 11 siguen al día en el mismo caso: su popup no cambia por la sombra.
    p = _popup(c, "Llaima")
    assert "Sin anomalía" in p, p


def test_tarjeta_detalle_y_popup_dicen_lo_mismo(pagina):
    c = pagina["llaima"]
    tarjeta = c["porVolcan"]["Llaima"]
    assert "Sin anomalía" in tarjeta, tarjeta
    assert "Sin anomalía" in _encabezado(c["detalle"])
    assert "Sin anomalía" in _popup(c, "Llaima")
