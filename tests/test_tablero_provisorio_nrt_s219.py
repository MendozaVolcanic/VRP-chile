# -*- coding: utf-8 -*-
"""S219 (decisión 4 del bloque S219): marca de sólo display «provisorio (NRT)».

POR QUÉ. El sistema publica primero con el L1B rápido de NASA (NRT, minutos u horas después de la pasada) y
`pipeline/store.py` reemplaza el record cuando llega la versión definitiva (Standard, horas o días después). Al pasar a
Standard el valor puede moverse unos puntos (medido en S218: hasta 8 % por la geolocalización; 25,33 a 24,28 MW en una
alerta de Nevados de Chillán). El geólogo de turno tiene que saber qué dato todavía puede cambiar, sin un botón
NRT/Standard: cada pasada que no tiene su Standard lleva el rótulo, y el title explica qué significa.

CRITERIO (frontend/provisorio_nrt.js). Provisorio = `product_version` es un texto no vacío distinto de "standard". En
origin/main del 2026-12-11 los valores son sólo "nrt" y "standard" y ningún record de data/mirova_equivalent,
data/sombra_34 ni data/historia_34 viene sin el campo (conteo: D:/vrp-trabajo/temporales/s219/provisorio_nrt/
conteo_versiones.txt). Un record sin campo NO se marca: el rótulo afirmaría un origen que el record no dice.

QUÉ FIJA, ejecutando con node el módulo y las funciones de las tres páginas sobre un DOM simulado (no texto del código):
(1) esProvisorio marca "nrt" (y un valor desconocido distinto de standard) y no marca "standard", el campo ausente, null
    ni el texto vacío; con dos records reales de Nevados de Chillán, el NRT sí y el Standard no; no escribe en el record.
(2) Textos del rótulo, del title, del conteo, del popup y de la línea de tooltip.
(3) ProvisorioNrt.poner agrega el rótulo AL ELEMENTO (no sólo lo crea); con Standard no agrega nada.
(4) index.html ponerProvisorio y popupProvisorio, mosaico.html ponerProvisorioTarjeta y diario.html ponerProvisoriasDiario,
    extraídas de cada página y ejecutadas con su propio el(): el rótulo queda dentro de la celda, la tarjeta o la línea de
    estadísticas; con el control Standard (o 0 provisorias) no.
(5) Si el módulo no carga, cada página lo dice con console.warn (el bloque en línea de la página, ejecutado).
(6) Cableado: cada lugar que muestra el valor de una pasada llama a esas funciones con el record de esa pasada. La lista
    de lugares con y sin rótulo está en el cuerpo del PR #1298.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada prueba tiene su control que no debe marcar; las
mutaciones a mano están en D:/vrp-trabajo/temporales/s219/provisorio_nrt/mutaciones_salida.txt (y la segunda tanda en
mutaciones2_salida.txt). (2) ¿Y si la carga muriera? `_node` exige returncode 0 y el módulo se carga con require: si
falta el archivo, la prueba cae.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "provisorio_nrt.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")

# DOM mínimo: createElement con appendChild; textContent del padre = el propio más el de los hijos, como el navegador.
DOM_FALSO = r"""
function _nodo(tag) {
  return { tagName: String(tag).toUpperCase(), className: "", title: "", _t: "", hijos: [],
    appendChild(h) { this.hijos.push(h); return h; },
    get textContent() { return this._t + this.hijos.map(h => h.textContent).join(""); },
    set textContent(v) { this._t = String(v); this.hijos = []; } };
}
global.document = { createElement: _nodo, createTextNode: (t) => ({ textContent: String(t), hijos: [] }) };
"""


def _node(cuerpo, datos=None, previo="", con_modulo=True):
    js = ("'use strict';\n" + DOM_FALSO +
          ("const P = require(" + json.dumps(str(MODULO)) + ");\n" if con_modulo else "") +
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + previo + cuerpo)
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# Records reales de data/mirova_equivalent/NevadosDeChillan.json (origin/main del 2026-12-11), recortados a los campos
# que importan aquí, copiados para no depender del NRT vivo.
CHILLAN_NRT = {"sensor": "MODIS_AQUA", "datetime_utc": "2026-11-23 07:40", "product_version": "nrt",
               "vrp_mw": 25.33, "distance_class": "summit", "via_codigo_mirova": True}
CHILLAN_STD = {"sensor": "MODIS_AQUA", "datetime_utc": "2026-12-10 08:35", "product_version": "standard",
               "granule": "MYD021KM.A2026344.0835.061.2026344191709.hdf", "vrp_mw": 41.035,
               "distance_class": "summit", "via_codigo_mirova": True}


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        raise AssertionError("no encontré " + nombre)
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _pagina(vista, *funciones):
    src = (FRONT / vista).read_text(encoding="utf-8")
    return "global.ProvisorioNrt = P;\n" + "\n".join(_fuente(src, f) for f in ("el",) + funciones) + "\n"


# ── (1) criterio ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_criterio_y_su_control():
    base = {"sensor": "VIIRS_NOAA20_750", "datetime_utc": "2026-12-10 05:06", "vrp_mw": 1.0}
    casos = [
        dict(base, product_version="nrt"),        # marca
        dict(base, product_version="standard"),   # control: el mismo record en Standard
        dict(base, product_version="NRT"),        # mayúsculas: marca
        dict(base, product_version="Standard "),  # Standard con espacio: no marca
        dict(base, product_version="otra"),       # valor desconocido distinto de standard: marca
        dict(base),                               # sin campo: no marca (no hay de qué afirmar el origen)
        dict(base, product_version=None),         # null: no marca
        dict(base, product_version=""),           # vacío: no marca
        None,                                     # sin record
    ]
    o = _node("process.stdout.write(JSON.stringify(DATOS.map(r => P.esProvisorio(r))));", casos)
    assert o == [True, False, True, False, True, False, False, False, False]


def test_records_reales_de_chillan_y_conteo():
    o = _node("process.stdout.write(JSON.stringify([DATOS.map(r => P.esProvisorio(r)), P.contar(DATOS), "
              "P.contar([DATOS[1]]), P.contar(null)]));", [CHILLAN_NRT, CHILLAN_STD, dict(CHILLAN_NRT)])
    assert o == [[True, False, True], 2, 0, 0]


def test_no_escribe_en_el_record():
    o = _node("""
const r = Object.freeze(Object.assign({}, DATOS));
const antes = JSON.stringify(r);
P.esProvisorio(r); P.htmlPopup(r); P.lineas(r); P.poner(document.createElement('td'), r, 'x');
process.stdout.write(JSON.stringify([antes === JSON.stringify(r)]));""", CHILLAN_NRT)
    assert o == [True]


# ── (2) textos ───────────────────────────────────────────────────────────────────────────────────────────────────────

def test_textos_para_el_operador():
    o = _node("process.stdout.write(JSON.stringify([P.ROTULO, P.TITULO, P.textoConteo(0), P.textoConteo(1), "
              "P.textoConteo(3), P.tituloConteo(2), P.htmlPopup(DATOS[0]), P.htmlPopup(DATOS[1]), P.lineas(DATOS[0]), "
              "P.lineas(DATOS[1])]));", [CHILLAN_NRT, CHILLAN_STD])
    assert o[0] == "provisorio (NRT)"
    assert "Standard" in o[1] and "puede cambiar" in o[1] and "no cambia" in o[1]
    assert o[2] == ""
    assert o[3] == "1 detección provisoria (NRT)"
    assert o[4] == "3 detecciones provisorias (NRT)"
    assert "Standard" in o[5] and "puede cambiar" in o[5]
    assert o[6].startswith("<span") and ">provisorio (NRT)</span><br>" in o[6] and 'title="' + o[1] + '"' in o[6]
    assert o[7] == ""
    assert o[8] == ["  provisorio (NRT)"] and o[9] == []
    for t in o[:7]:
        assert "\u2014" not in t and "\u2013" not in t


# ── (3) el módulo agrega el rótulo al elemento ───────────────────────────────────────────────────────────────────────

def test_poner_agrega_al_elemento_y_no_con_standard():
    o = _node("""
const td = document.createElement('td'); td.textContent = 'MODIS_AQUA';
const a = P.poner(td, DATOS[0], 'marca-provisorio');
const td2 = document.createElement('td'); td2.textContent = 'MODIS_AQUA';
const b = P.poner(td2, DATOS[1], 'marca-provisorio');
const c = P.poner(null, DATOS[0], 'marca-provisorio');
const td3 = document.createElement('div');
P.poner(td3, DATOS[0], 'mc-provisorio', 'Valor provisorio (NRT)');
process.stdout.write(JSON.stringify([td.textContent, td.hijos.length, a && a.className, a && a.title === P.TITULO,
  td2.textContent, td2.hijos.length, b, c, td3.textContent]));""", [CHILLAN_NRT, CHILLAN_STD])
    assert o[0] == "MODIS_AQUA · provisorio (NRT)" and o[1] == 1 and o[2] == "marca-provisorio" and o[3] is True
    assert o[4] == "MODIS_AQUA" and o[5] == 0 and o[6] is None and o[7] is None
    assert o[8] == "Valor provisorio (NRT)"


# ── (4) funciones de cada página, ejecutadas ─────────────────────────────────────────────────────────────────────────

def test_index_pone_el_rotulo_en_la_celda():
    o = _node("""
const td = el('td'); td.textContent = 'MODIS_AQUA';
ponerProvisorio(td, 'marca-provisorio', DATOS[0]);
const td2 = el('td'); td2.textContent = 'MODIS_AQUA';
ponerProvisorio(td2, 'marca-provisorio', DATOS[1]);
process.stdout.write(JSON.stringify([td.textContent, td.hijos[0] && td.hijos[0].className, td2.textContent,
  lineasProvisorio(true),
  lineasProvisorio(false), esProvisorioSeguro(DATOS[0]), esProvisorioSeguro(DATOS[1])]));""",
              [CHILLAN_NRT, CHILLAN_STD],
              previo=_pagina("index.html", "ponerProvisorio", "lineasProvisorio", "esProvisorioSeguro"))
    assert o[0] == "MODIS_AQUA · provisorio (NRT)" and o[1] == "marca-provisorio"
    assert o[2] == "MODIS_AQUA"
    assert o[3] == ["  provisorio (NRT)"] and o[4] == []
    assert o[5] is True and o[6] is False


def test_index_maximo_diario_dice_si_su_pasada_es_provisoria():
    # Gráfico «VRP Chile (max diario)» (y su copia en «Comparación»): el tooltip dice «provisorio (NRT)» si la pasada que
    # da el máximo del día lo es. El mismo día con una NRT menor y una Standard mayor: no; con la NRT mayor: sí.
    nrt_men = dict(CHILLAN_NRT, datetime_utc="2026-12-01 05:00", vrp_mw=3.0)
    std_may = dict(CHILLAN_STD, datetime_utc="2026-12-01 07:00", vrp_mw=9.0)
    nrt_may = dict(CHILLAN_NRT, datetime_utc="2026-12-02 05:00", vrp_mw=9.0)
    std_men = dict(CHILLAN_STD, datetime_utc="2026-12-02 07:00", vrp_mw=3.0)
    cero = dict(CHILLAN_NRT, datetime_utc="2026-12-03 05:00", vrp_mw=0)
    o = _node("process.stdout.write(JSON.stringify(maxDiarioProv(DATOS, r => r.vrp_mw)));",
              [std_men, nrt_may, std_may, nrt_men, cero],
              previo=_pagina("index.html", "maxDiarioProv", "esProvisorioSeguro"))
    assert o == [{"x": "2026-12-01", "y": 9.0, "prov": False}, {"x": "2026-12-02", "y": 9.0, "prov": True}]


def test_mosaico_pone_el_rotulo_en_la_tarjeta():
    o = _node("""
const card = el('div', { className: 'mini-card' });
ponerProvisorioTarjeta(card, DATOS[0], '2026-11-23 07:40');
const card2 = el('div', { className: 'mini-card' });
ponerProvisorioTarjeta(card2, DATOS[1], '2026-12-10 08:35');
const card3 = el('div', { className: 'mini-card' });
ponerProvisorioTarjeta(card3, null, null);
const h = card.hijos[0];
process.stdout.write(JSON.stringify([card.hijos.length, h && h.className, h && h.textContent, h && h.title.indexOf(P.TITULO) >= 0,
  h && h.title.indexOf('2026-11-23 07:40 UTC') >= 0, card2.hijos.length, card3.hijos.length]));""",
              [CHILLAN_NRT, CHILLAN_STD], previo=_pagina("mosaico.html", "ponerProvisorioTarjeta"))
    assert o == [1, "mc-provisorio", "Valor provisorio (NRT)", True, True, 0, 0]


def test_diario_pone_el_conteo_en_las_estadisticas():
    o = _node("""
const s1 = el('span', 'stat');
ponerProvisoriasDiario(s1, 4);
const s2 = el('span', 'stat');
ponerProvisoriasDiario(s2, 0);
const s3 = el('span', 'stat');
ponerProvisoriasDiario(s3, null);
const h = s1.hijos[0];
process.stdout.write(JSON.stringify([s1.hijos.length, h && h.className, h && h.textContent, h && h.title === P.tituloConteo(4),
  s2.hijos.length, s3.hijos.length]));""", None, previo=_pagina("diario.html", "ponerProvisoriasDiario"))
    assert o == [1, "provisorio", " · 4 detecciones provisorias (NRT)", True, 0, 0]


# ── (5) aviso si el módulo no carga ──────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("vista", ["index.html", "diario.html", "mosaico.html"])
def test_aviso_en_consola_si_el_modulo_no_carga(vista):
    src = (FRONT / vista).read_text(encoding="utf-8")
    m = re.search(r'<script src="provisorio_nrt\.js"></script>(?:<!--.*?-->)?\s*<script>(.*?)</script>', src)
    assert m, vista + ": el aviso va en un <script> pegado al que carga el módulo"
    bloque = m.group(1)
    o = _node("""
const avisos = [];
const consola = { warn: (...a) => avisos.push(a.join(' ')), error: (...a) => avisos.push(a.join(' ')) };
new Function('console', 'ProvisorioNrt', BLOQUE)(consola, undefined);
const sinAviso = []; new Function('console', 'ProvisorioNrt', BLOQUE)({ warn: (...a) => sinAviso.push(1), error: (...a) => sinAviso.push(1) }, P);
process.stdout.write(JSON.stringify([avisos, sinAviso.length]));""".replace("BLOQUE", json.dumps(bloque)), None)
    assert len(o[0]) == 1 and "provisorio_nrt.js" in o[0][0], o
    assert o[1] == 0


# ── (6) cableado ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_cada_lugar_que_muestra_el_valor_de_una_pasada_usa_la_marca():
    for vista in ("index.html", "diario.html", "mosaico.html"):
        src = (FRONT / vista).read_text(encoding="utf-8")
        assert re.search(r'<script src="provisorio_nrt\.js"></script>', src), vista
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    assert idx.count('ponerProvisorio(td, "marca-provisorio", r)') == 2            # las dos ramas de la tabla del volcán
    assert 'ponerProvisorio(tdSensor, "marca-provisorio", det.record)' in idx     # tabla principal «Detecciones NRT»
    assert 'ponerProvisorio(act, "vc-provisorio", det.rec)' in idx                # tarjeta, detección nocturna
    assert "detDia" not in idx                                                    # S225: la detección diurna salió de la tarjeta
    assert 'ProvisorioNrt.esProvisorio(r)) p.prov = true;' in idx                             # evolución por pasada
    assert '.concat(p.prov && typeof ProvisorioNrt !== "undefined" ? ["  " + ProvisorioNrt.ROTULO] : [])' in idx
    assert ".concat(lineasProvisorio(p.prov)) : [];" in idx                                   # tooltip de distancia
    assert "prov: esProvisorioSeguro(r) });" in idx                                          # distancia por pasada
    assert idx.count("lineasProvisorio(ctx.raw && ctx.raw.prov)") == 2                       # máximo diario (2 gráficos)
    assert "data: maxDiarioProv(ours, eqVrp)," in idx
    assert "(p.prov && typeof ProvisorioNrt" in idx                                          # recuadro de la última pasada
    mos = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    assert "ponerProvisorioTarjeta(card, latestRec, latestTs)" in mos
    assert "dia48" not in mos                                                     # S225: la línea ☀ salió de la tarjeta del mosaico
    dia = (FRONT / "diario.html").read_text(encoding="utf-8")
    assert "ProvisorioNrt.contar(detRecs)" in dia and "ponerProvisoriasDiario(s1, stats.provisorias)" in dia
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    assert ".marca-provisorio" in css and ".vc-provisorio" in css
    assert ".mc-provisorio" in mos and ".card-stats .provisorio" in dia


POPUP = '(typeof ProvisorioNrt !== "undefined" ? ProvisorioNrt.htmlPopup(r) : "") +'


def test_popups_de_index_con_y_sin_modulo():
    # Los cuatro popups con el valor de una pasada (punto del mapa del volcán, píxel medido, fila sin marcador, mapa
    # general) llevan la línea con la expresión en línea. Sin el módulo (no cargó, o una prueba que extrae las funciones
    # del mapa sin el resto de la página: CI de #1298, test_mapa_todos_los_pixels_s175) da "" y no ReferenceError.
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    assert idx.count(POPUP) == 4
    assert "popupProvisorio" not in idx
    expr = POPUP[:-2]
    o = _node("""
const f = new Function('ProvisorioNrt', 'r', 'return ' + EXPR + ';');
process.stdout.write(JSON.stringify([f(undefined, DATOS[0]), f(P, DATOS[0]) === P.htmlPopup(DATOS[0]), f(P, DATOS[1])]));
""".replace("EXPR", json.dumps(expr)), [CHILLAN_NRT, CHILLAN_STD])
    assert o == ["", True, ""]
