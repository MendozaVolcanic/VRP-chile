# -*- coding: utf-8 -*-
"""S240: el botón «TIF de esta pasada», junto al KMZ, en el mapa del volcán (aprobado por Nicolás el 2026-12-25).

POR QUÉ. El KMZ sólo trae los píxeles alertados; para medir el calor alrededor hace falta la escena completa, que el
repositorio vrp-chile-geotiff publica en Releases, un archivo por pasada. Se recoge cada varias horas y guarda 45 días:
un enlace armado sin mirar puede no abrir. El botón consulta la lista de archivos y sólo enlaza los que existen.

QUÉ FIJA, ejecutando el módulo en node: (1) el nombre es el que escribe pipeline/grillas_pasada.py; (2) una pasada sin
archivo no lleva enlace y dice por qué; (3) si la lista no se pudo leer no se afirma que falte: se enlaza la página de
archivos del volcán; (4) una respuesta tardía no pinta una pasada que ya no se muestra; (5) index.html lo muestra sólo en los
volcanes con MIROVA, que son los que tienen archivos.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MODULO = RAIZ / "frontend" / "tif_pasada.js"
INDEX = RAIZ / "frontend" / "index.html"
necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")

REC = {"datetime_utc": "2026-12-25 05:24:00", "sensor": "VIIRS_NOAA21_750"}
NOMBRE = "Lascar_20261225_0524_VIIRS_NOAA21_750.tif"


def _node(cuerpo):
    js = "const T = require(" + json.dumps(str(MODULO)) + ");\n(async () => {" + cuerpo + "})().catch(e => { console.error(e); process.exit(1); });"
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _estado(nombres, rec=REC):
    lista = "null" if nombres is None else "new Set(%s)" % json.dumps(nombres)
    return _node("console.log(JSON.stringify(T.estado('Lascar', %s, %s)))" % (json.dumps(rec), lista))


@necesita_node
@pytest.mark.parametrize("fecha", ["2026-12-25 05:24:00", "2026-12-25T05:24:00Z", "2026-12-25 05:24"])
def test_nombre_igual_al_del_repositorio(fecha):
    assert _node("console.log(JSON.stringify(T.nombre('Lascar', %s)))" % json.dumps({**REC, "datetime_utc": fecha})) == NOMBRE


def test_el_exportador_arma_el_mismo_nombre():
    """El nombre nace en pipeline/grillas_pasada.py (npz) y el repositorio de GeoTIFF sólo cambia la extensión."""
    texto = (RAIZ / "pipeline" / "grillas_pasada.py").read_text(encoding="utf-8")
    assert 'f"{volcan}_{sello}_{llave[1]}.npz"' in texto, "cambió cómo se nombra la grilla"


@necesita_node
def test_con_archivo_enlaza_ese_archivo():
    e = _estado([NOMBRE])
    assert e["tipo"] == "archivo"
    assert e["href"] == "https://github.com/MendozaVolcanic/vrp-chile-geotiff/releases/download/Lascar/" + NOMBRE


@necesita_node
def test_sin_archivo_no_hay_enlace():
    vecino = NOMBRE.replace("_750", "")          # misma pasada, otro producto: no vale
    e = _estado([vecino])
    assert e["tipo"] == "falta" and "href" not in e and e["titulo"]


@necesita_node
def test_dice_si_es_nueva_o_anterior_al_archivo():
    viejo = _estado([NOMBRE], {**REC, "datetime_utc": "2026-11-01 05:24:00"})["titulo"]
    nuevo = _estado([NOMBRE], {**REC, "datetime_utc": "2026-12-26 05:24:00"})["titulo"]
    assert "45 días" in viejo and "25-12-2026" in viejo and "horas" in nuevo and viejo != nuevo


@necesita_node
def test_si_la_lista_no_responde_enlaza_la_pagina_del_volcan():
    e = _estado(None)
    assert e["tipo"] == "pagina" and e["href"].endswith("/releases/tag/Lascar")


@necesita_node
def test_lista_pide_una_vez_por_volcan_y_reintenta_tras_una_falla():
    out = _node("""
      let n = 0, modo = 'mal';
      const pedir = async () => { n++; if (modo === 'mal') return { ok: false }; return { ok: true, json: async () => ({ assets: [{ name: 'a.tif' }, { name: 'z.zip' }] }) }; };
      const a = await T.lista('Lascar', pedir); modo = 'bien';
      const b = await T.lista('Lascar', pedir); const c = await T.lista('Lascar', pedir);
      const d = await T.lista('Isluga', async () => { throw new Error('sin red'); });
      console.log(JSON.stringify({ a, b: [...b], c: [...c], d, n }));""")
    assert out == {"a": None, "b": ["a.tif"], "c": ["a.tif"], "d": None, "n": 2}


@necesita_node
def test_una_respuesta_tardia_no_pinta_una_pasada_que_ya_no_se_muestra():
    """Dos pasadas tocadas seguidas dejan el enlace de la segunda; y si el mapa quedó sin pasada antes de que llegara la
    lista, la respuesta no puede dejar un enlace a la pasada anterior."""
    out = _node("""
      const hijo = () => ({ attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
      globalThis.document = { createElement: t => Object.assign(hijo(), { tag: t }) };
      const host = { hijos: [], appendChild(x) { this.hijos.push(x); }, replaceChildren(...x) { this.hijos = x; } };
      const sueltas = [];
      const pedir = () => new Promise(r => sueltas.push(r));
      const mostrar = T.montar(host, 'Villarrica', pedir);
      const r1 = { datetime_utc: '2026-12-25 04:48:00', sensor: 'VIIRS_NOAA20' }, r2 = { datetime_utc: '2026-12-25 05:30:00', sensor: 'VIIRS_NOAA21' };
      const p1 = mostrar(r1), p2 = mostrar(r2);
      const resp = { ok: true, json: async () => ({ assets: [r1, r2].map(r => ({ name: T.nombre('Villarrica', r) })) }) };
      await new Promise(r => setTimeout(r, 5)); sueltas.forEach(f => f(resp)); await p1; await p2;
      const h = host.hijos, antes = h[0].href;
      const host2 = { hijos: [], replaceChildren(...x) { this.hijos = x; } }, sueltas2 = [];
      const m2 = T.montar(host2, 'Copahue', () => new Promise(r => sueltas2.push(r)));
      const q = m2(r1); m2(null); await new Promise(r => setTimeout(r, 5));
      sueltas2[0]({ ok: true, json: async () => ({ assets: [{ name: T.nombre('Copahue', r1) }] }) }); await q;
      console.log(JSON.stringify({ n: h.length, antes, tag: h[0].tag, consultas: sueltas.length, vacio: host2.hijos[0].tag, apagado: host2.hijos[0].disabled }));""")
    assert out["n"] == 1 and out["tag"] == "a" and out["antes"].endswith("Villarrica_20261225_0530_VIIRS_NOAA21.tif")
    assert out["consultas"] == 1
    assert out["vacio"] == "button" and out["apagado"] is True


@necesita_node
def test_la_lista_vence_a_los_diez_minutos():
    """Con la página abierta toda la noche, una pasada nueva no aparecería nunca si la lista no se volviera a pedir."""
    assert _node("""let n = 0, t = 1e12; Date.now = () => t;
      const pedir = async () => { n++; return { ok: true, json: async () => ({ assets: [] }) }; };
      await T.lista('Copahue', pedir); t += 9 * 60000; await T.lista('Copahue', pedir); const antes = n;
      t += 2 * 60000; await T.lista('Copahue', pedir); console.log(JSON.stringify([antes, n]));""") == [1, 2]


@necesita_node
def test_la_consulta_lleva_plazo():
    """Sin plazo, una red que no contesta dejaría el botón en «Buscando» para siempre."""
    assert _node("""let s; await T.lista('Llaima', async (u, o) => { s = o && o.signal; return { ok: false }; });
      console.log(JSON.stringify(s instanceof AbortSignal));""") is True


def test_index_lo_carga_y_lo_muestra_solo_en_los_que_tienen_archivos():
    texto = INDEX.read_text(encoding="utf-8")
    assert '<script src="tif_pasada.js"></script>' in texto
    assert re.search(r"v\.hasMirova && typeof TifPasada !== \"undefined\"", texto)
    assert re.search(r"if \(mostrarTif\) mostrarTif\(r\)", texto), "medir() tiene que avisar qué pasada se muestra"
    con = re.findall(r'name: "(\w+)"[^\n]*hasMirova: true', (RAIZ / "frontend" / "volcanes.js").read_text(encoding="utf-8"))
    bloque = re.search(r"VOLCANES = frozenset\((.*?)\)", (RAIZ / "pipeline" / "grillas_pasada.py").read_text(encoding="utf-8"), re.S).group(1)
    assert len(con) == 11 and set(con) == set(re.findall(r'"(\w+)"', bloque))
