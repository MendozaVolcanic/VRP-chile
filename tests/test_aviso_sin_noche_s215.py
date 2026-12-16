# -*- coding: utf-8 -*-
"""S215 (acta de la auditoría integral S213, decisión 3: A-301 y C-501). Aviso chico por sensor cuando una plataforma
deja de dar pasadas nocturnas.

EL FENÓMENO. Los Tier A se vigilan de noche con MODIS (desde el cese de Terra, sólo Aqua) y con VIIRS (NOAA-20 y
NOAA-21). El 4, 5 y 6-dic-2026 no llegó ninguna pasada nocturna de Aqua en los 11 Tier A (la de tarde sí) y el tablero
siguió en «Sistema Operativo»: la frescura se mide con la última pasada nocturna de cualquier sensor, y VIIRS llegaba
cada noche. Para el turno, una mirada MODIS menos cada noche era invisible.

EL DATO (S214, VC-03, #1206). `scripts/cobertura_publicada.py` escribe en data/cobertura/<volcán>.json
`sin_pasada_nocturna` = {fecha: [plataformas]}: el día-plataforma CERRADO (buscado entero, después del fin del día más
las 3 h de latencia de LANCE) sin ningún record de esa plataforma con `solar_zenith_deg` > 90. Por plataforma, no por
sensor; sólo días cerrados (el día en curso nunca aparece); se recalcula en cada corrida.

EL AVISO (frontend/cobertura.js, `sinNoche` y `pintarSinNoche`; lo llaman index.html y mosaico.html). Por sensor, una
línea bajo el encabezado, «MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC (11 de 11 volcanes Tier A)», cuando en
MÁS DE LA MITAD de los Tier A que cerraron el último día de esa plataforma ese día quedó sin pasada nocturna y ninguna
pasada nocturna de ella llegó después. El umbral es medido (A115): en los 30 días de data/cobertura de origin/main
17c6b1897, una noche legítima sin pasada (borde de la franja de Aqua) marcó 1 o 2 volcanes (6 casos) y la caída de Aqua
11 de 11 (3 noches): D:/vrp-trabajo/temporales/s215/s215-tablero/m01_racimos_sin_noche_salida.txt.

NO ES EL AVISO DE CESE QUE SE QUITÓ EN S178 (#984: los textos de la vía, del detector K y del cese de Suomi
NPP, que eran permanentes y anunciaban un cambio planificado). Éste depende de los datos y se apaga solo cuando vuelve
una pasada nocturna. Una plataforma cesada (scripts/ceses_esperados.json y frontend/cese_plataformas.js: Suomi NPP desde
el 2-nov, Terra desde el 1-dic 16:00 UTC) no se juzga, y una que ya no cierra días tampoco.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main `sinNoche` no existe y las
vistas no lo llaman: todas caen (salida roja en D:/vrp-trabajo/temporales/s215/s215-tablero/). Las mutaciones que deben
matar están en el INFORME.md de esa carpeta. (2) ¿Y si no hubiera nada que encontrar? Con la pasada nocturna en cada día
cerrado, o con 2 de 11 marcados (borde de franja), no hay aviso (nulos, A110).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / "frontend"
MODULO = FRONT / "cobertura.js"
CESE = FRONT / "cese_plataformas.js"

TIER_A = ["Isluga", "Lascar", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue",
          "Llaima", "Villarrica", "PuyehueCordonCaulle", "Chaiten"]
DIAS = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06"]
VIIRS = ["VIIRS_NOAA20", "VIIRS_NOAA21", "VIIRS_NOAA20_750", "VIIRS_NOAA21_750"]
AHORA = "2026-12-07T07:15:00Z"      # día en curso: el 7-dic no está cerrado

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _r(sensor, minuto, sza):
    return {"sensor": sensor, "datetime_utc": minuto, "solar_zenith_deg": sza}


def _volcan(nombre, sin_aqua=(), aqua_hasta="2026-12-03", extra_sin=None, records_extra=(), cerrados=None,
            sin_campo=False):
    """Un volcán como data/cobertura/<volcán>.json + sus records. Aqua de noche a las 07:25 cada día hasta `aqua_hasta`;
    VIIRS de noche cada día; Terra cerrado sólo el 1-dic (cesó ese día a las 16:00 UTC)."""
    cer = cerrados or {d: (["MODIS_AQUA", "MODIS_TERRA"] if d == "2026-12-01" else ["MODIS_AQUA"]) + VIIRS for d in DIAS}
    sin = {}
    for d in sin_aqua:
        sin.setdefault(d, []).append("MODIS_AQUA")
    for d, ps in (extra_sin or {}).items():
        sin.setdefault(d, []).extend(ps)
    recs = []
    for d in DIAS:
        if d <= aqua_hasta:
            recs.append(_r("MODIS_AQUA", d + " 07:25", 118.0))
        recs.append(_r("MODIS_AQUA", d + " 18:40", 40.0))          # Aqua de tarde sigue llegando
        for p in VIIRS:
            recs.append(_r(p, d + " 05:42", 125.0))
    recs.extend(records_extra)
    cob = {"volcan": nombre, "no_medidas": [], "dias_cerrados": cer}
    if not sin_campo:
        cob["sin_pasada_nocturna"] = sin
    return {"volcan": nombre, "nombre": nombre, "cobertura": cob, "records": recs}


def _caida_aqua(**kw):
    """Los 11 sin Aqua de noche el 4, 5 y 6-dic (lo que pasó)."""
    return [_volcan(v, sin_aqua=("2026-12-04", "2026-12-05", "2026-12-06"), **kw) for v in TIER_A]


def _node(cuerpo, datos):
    js = ("'use strict';\nconst C = require(" + json.dumps(str(MODULO)) + ");\n"
          "const CESES = require(" + json.dumps(str(CESE)) + ").CESES;\n"
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + cuerpo)
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _sin_noche(entradas, ahora=AHORA):
    return _node("console.log(JSON.stringify(C.sinNoche(DATOS.e, {ahoraMs: Date.parse(DATOS.a), ceses: CESES})"
                 ".map(x => Object.assign({}, x, {texto: C.textoSinNoche(x), titulo: C.tituloSinNoche(x)}))));",
                 {"e": entradas, "a": ahora})


# ── lo que pasó: Aqua sin noche en los 11 ────────────────────────────────────────────────────────────────────────────

def test_caida_de_aqua_da_un_aviso_de_modis_con_la_ultima_pasada_nocturna():
    r = _sin_noche(_caida_aqua())
    assert [x["sensor"] for x in r] == ["MODIS"], r
    a = r[0]
    assert a["plataformas"] == ["MODIS_AQUA"] and a["siguen"] == []
    assert a["afectados"] == 11 and a["juzgados"] == 11
    assert a["texto"] == "MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC (11 de 11 volcanes Tier A)", a["texto"]
    assert "Aqua" in a["titulo"] and "se apaga solo" in a["titulo"].lower()
    assert "no cambia ninguna potencia" in a["titulo"]


def test_desde_es_la_ultima_pasada_nocturna_mas_reciente_entre_los_afectados():
    """Isluga perdió la suya un día antes (borde de franja el 3-dic): el aviso dice desde cuándo no llega a NINGUNO."""
    e = _caida_aqua()
    e[0] = _volcan("Isluga", sin_aqua=("2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06"), aqua_hasta="2026-12-02")
    r = _sin_noche(e)
    assert r[0]["texto"].startswith("MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC"), r[0]["texto"]
    assert "Isluga: última pasada nocturna 2 dic 07:25 UTC" in r[0]["titulo"], r[0]["titulo"]


def test_sin_pasada_nocturna_conocida_dice_el_primer_dia_cerrado_sin_ella():
    e = [_volcan(v, sin_aqua=("2026-12-04", "2026-12-05", "2026-12-06"), aqua_hasta="2026-11-01") for v in TIER_A]
    r = _sin_noche(e)
    assert r[0]["texto"] == "MODIS: sin pasadas nocturnas desde el 4 dic (11 de 11 volcanes Tier A)", r[0]["texto"]


# ── se apaga solo ────────────────────────────────────────────────────────────────────────────────────────────────────

def test_se_apaga_cuando_vuelve_la_pasada_nocturna_aunque_el_dia_no_este_cerrado():
    vuelta = [_r("MODIS_AQUA", "2026-12-07 07:50", 117.0)]
    r = _sin_noche(_caida_aqua(records_extra=vuelta))
    assert r == [], r


def test_pasada_de_dia_no_apaga_el_aviso():
    tarde = [_r("MODIS_AQUA", "2026-12-07 18:30", 45.0)]
    r = _sin_noche(_caida_aqua(records_extra=tarde))
    assert [x["sensor"] for x in r] == ["MODIS"], r


def test_ultimo_dia_cerrado_con_noche_apaga_el_aviso_aunque_haya_dias_viejos_marcados():
    """El 4 y 5 sin Aqua, el 6 con Aqua: ya volvió, no hay aviso (los días viejos siguen marcados en el dato)."""
    e = [_volcan(v, sin_aqua=("2026-12-04", "2026-12-05"), aqua_hasta="2026-12-03",
                 records_extra=[_r("MODIS_AQUA", "2026-12-06 08:10", 116.0)]) for v in TIER_A]
    assert _sin_noche(e) == []
    # Manda el dato del día cerrado, no los records cargados: si la página conserva una lectura anterior de los records
    # (falla de red, R4FEF-109) sin la pasada del 6, la cobertura ya dice que el 6 tuvo noche y no hay aviso.
    e2 = [_volcan(v, sin_aqua=("2026-12-04", "2026-12-05"), aqua_hasta="2026-12-03") for v in TIER_A]
    assert _sin_noche(e2) == []


# ── nulos (A110) ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_nulo_todas_las_noches_medidas_no_avisa():
    e = [_volcan(v, aqua_hasta="2026-12-06") for v in TIER_A]
    assert _sin_noche(e) == []


@pytest.mark.parametrize("n", [1, 2, 5])
def test_borde_de_franja_en_pocos_volcanes_no_avisa(n):
    """Lo medido: una noche legítima sin pasada marca 1 o 2 volcanes; 5 de 11 tampoco es mayoría."""
    e = [_volcan(v, sin_aqua=("2026-12-06",), aqua_hasta="2026-12-05") if i < n else _volcan(v, aqua_hasta="2026-12-06")
         for i, v in enumerate(TIER_A)]
    assert _sin_noche(e) == [], n


def test_mayoria_de_seis_de_once_si_avisa():
    e = [_volcan(v, sin_aqua=("2026-12-06",), aqua_hasta="2026-12-05") if i < 6 else _volcan(v, aqua_hasta="2026-12-06")
         for i, v in enumerate(TIER_A)]
    r = _sin_noche(e)
    assert len(r) == 1 and r[0]["afectados"] == 6 and r[0]["juzgados"] == 11, r
    assert r[0]["texto"].endswith("(6 de 11 volcanes Tier A)")


def test_dia_en_curso_sin_noche_no_avisa():
    """El 7-dic aún no cierra: aunque no haya pasada nocturna de Aqua ese día, el dato no lo marca y no hay aviso."""
    cer = {d: ["MODIS_AQUA"] + VIIRS for d in DIAS}
    e = [_volcan(v, aqua_hasta="2026-12-06", cerrados=cer) for v in TIER_A]
    assert _sin_noche(e, ahora="2026-12-07T23:00:00Z") == []


def test_cobertura_sin_el_campo_no_se_juzga():
    """Los preliminares (y archivos de antes de S214) no traen `sin_pasada_nocturna`: no cuentan ni como sanos."""
    e = [_volcan(v, sin_aqua=("2026-12-06",), aqua_hasta="2026-12-05", sin_campo=True) for v in TIER_A]
    assert _sin_noche(e) == []
    e2 = e[:5] + [_volcan(v, sin_aqua=("2026-12-06",), aqua_hasta="2026-12-05") for v in TIER_A[5:]]
    r = _sin_noche(e2)
    assert r and r[0]["juzgados"] == 6 and r[0]["afectados"] == 6, r
    e3 = [dict(x, cobertura=None) for x in e2]           # archivo ilegible: tampoco se juzga
    assert _sin_noche(e3) == []


# ── Terra y Suomi NPP: cese anunciado, no se juzgan ─────────────────────────────────────────────────────────────────

def test_terra_cesada_no_dispara_aunque_el_dato_la_marque():
    """Lastarria trae MODIS_TERRA del 1-dic en `sin_pasada_nocturna` (dato real de origin/main). Aunque los 11 la
    traigan, Terra cesó el 1-dic 16:00 UTC (CESES) y ya no cierra días: no hay aviso."""
    e = [_volcan(v, aqua_hasta="2026-12-06", extra_sin={"2026-12-01": ["MODIS_TERRA"]}) for v in TIER_A]
    assert _sin_noche(e) == []
    # Aun si Terra siguiera cerrando el último día, su cese la saca del juicio.
    cer = {d: ["MODIS_AQUA", "MODIS_TERRA"] + VIIRS for d in DIAS}
    e2 = [_volcan(v, aqua_hasta="2026-12-06", cerrados=cer, extra_sin={"2026-12-06": ["MODIS_TERRA"]}) for v in TIER_A]
    assert _sin_noche(e2) == []
    # Control: sin la lista de ceses, esa misma Terra sí se juzga (el instrumento ve la diferencia).
    r = _node("console.log(JSON.stringify(C.sinNoche(DATOS.e, {ahoraMs: Date.parse(DATOS.a), ceses: []})"
              ".map(x => x.plataformas)));", {"e": e2, "a": AHORA})
    assert r == [["MODIS_TERRA"]], r


# ── por sensor: parcial ──────────────────────────────────────────────────────────────────────────────────────────────

def test_viirs_750_sin_noaa21_dice_cual_falta_y_cual_sigue():
    e = []
    for v in TIER_A:
        x = _volcan(v, aqua_hasta="2026-12-06", extra_sin={"2026-12-06": ["VIIRS_NOAA21_750"]})
        x["records"] = [r for r in x["records"] if not (r["sensor"] == "VIIRS_NOAA21_750" and r["datetime_utc"] >= "2026-12-06")]
        e.append(x)
    r = _sin_noche(e)
    assert [x["sensor"] for x in r] == ["VIIRS 750"], r
    assert r[0]["plataformas"] == ["VIIRS_NOAA21_750"] and r[0]["siguen"] == ["VIIRS_NOAA20_750"]
    assert r[0]["texto"] == ("VIIRS 750: sin pasadas nocturnas de NOAA-21 desde 5 dic 05:42 UTC (sigue NOAA-20; "
                             "11 de 11 volcanes Tier A)"), r[0]["texto"]


# ── en las vistas ────────────────────────────────────────────────────────────────────────────────────────────────────

PINTAR = r"""
const hijos = [];
function el(tag) { return { tag, id: '', style: {}, attrs: {}, title: '', _t: '', children: [], parentNode: null,
  setAttribute(k, v) { this.attrs[k] = v; }, appendChild(c) { this.children.push(c); c.parentNode = this; return c; },
  set textContent(v) { this._t = String(v); this.children = []; }, get textContent() { return this._t + this.children.map(c => c.textContent).join(''); } }; }
const header = el('header');
const body = el('body');
body.insertBefore = (n, ref) => { const i = ref == null ? hijos.length : hijos.indexOf(ref); hijos.splice(i < 0 ? 0 : i, 0, n); n.parentNode = body; };
header.parentNode = body; hijos.push(header);
Object.defineProperty(header, 'nextSibling', { get() { return hijos[hijos.indexOf(header) + 1] || null; } });
global.document = { body, createElement: el, querySelector: s => (s === 'header' ? header : null),
  getElementById: id => hijos.find(h => h.id === id) || null };
let por = {};
global.fetch = async (u) => { const n = decodeURIComponent(u.split('/').pop().replace('.json', ''));
  return { ok: true, status: 200, json: async () => por[n] }; };
(async () => {
  const out = {};
  for (const x of DATOS.e) por[x.volcan] = x.cobertura;
  const fuente = () => DATOS.e.map(x => ({ volcan: x.volcan, nombre: x.nombre, records: x.records }));
  const d1 = await C.pintarSinNoche(document, fuente, { ahoraMs: Date.parse(DATOS.a), ceses: CESES, base: '' });
  const a = document.getElementById('aviso-sin-noche');
  out.uno = { orden: hijos.map(h => h.tag + (h.id ? '#' + h.id : '')), texto: a && a.textContent, oculto: a && a.style.display === 'none', title: a && a.title, rol: a && a.attrs.role };
  // Vuelve la pasada: el sondeo (repintar, sin volver a llamar a pintarSinNoche) la ve y el mismo host se oculta.
  for (const x of DATOS.e) x.records.push({ sensor: 'MODIS_AQUA', datetime_utc: '2026-12-07 07:50', solar_zenith_deg: 117 });
  await C.repintar();
  out.dos = { n: hijos.filter(h => h.id === 'aviso-sin-noche').length, oculto: a.style.display === 'none', texto: a.textContent };
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || e); process.exit(1); });
"""


def test_pintar_pone_una_linea_bajo_el_encabezado_y_la_quita_cuando_vuelve():
    out = _node(PINTAR, {"e": _caida_aqua(), "a": AHORA})
    assert out["uno"]["orden"] == ["header", "div#aviso-sin-noche"], out
    assert not out["uno"]["oculto"] and out["uno"]["rol"] == "note"
    assert "MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC" in out["uno"]["texto"], out
    assert out["dos"]["n"] == 1 and out["dos"]["oculto"] and out["dos"]["texto"] == "", out


@pytest.mark.parametrize("vista", ["index.html", "mosaico.html"])
def test_las_vistas_con_encabezado_global_llaman_al_aviso_con_los_tier_a(vista):
    txt = (FRONT / vista).read_text(encoding="utf-8")
    assert re.search(r'<script src="cobertura\.js"></script>', txt)
    assert re.search(r'<script src="cese_plataformas\.js"></script>', txt), "los ceses vienen de cese_plataformas.js"
    assert "CoberturaTablero.pintarSinNoche(document" in txt, vista + " no pinta el aviso por sensor"


def test_index_pasa_solo_los_tier_a_y_lo_repinta_en_el_sondeo():
    txt = (FRONT / "index.html").read_text(encoding="utf-8")
    i = txt.index("CoberturaTablero.pintarSinNoche(document")
    tramo = txt[i - 400:i + 400]
    assert "esPreliminar" in tramo, "el aviso se juzga sobre los Tier A, no sobre los preliminares"
    # repintar() del sondeo de 5 min vuelve a juzgar (cobertura.js guarda la fuente)
    mod = MODULO.read_text(encoding="utf-8")
    assert re.search(r"function repintar\(\)[\s\S]{0,600}sinNocheFuente", mod), "repintar no vuelve a juzgar el aviso"


def test_no_reintroduce_el_aviso_de_cese_de_s178():
    for vista in ("index.html", "mosaico.html", "diario.html"):
        txt = (FRONT / vista).read_text(encoding="utf-8")
        assert "insertarAviso(" not in txt, vista
    assert "raiz.CesePlataformas = CesePlataformas;" in CESE.read_text(encoding="utf-8")


# ── S215, cambios del verificador (s215-tablero2) ───────────────────────────────────────────────────────────────────
# POR QUÉ. El verificador limpio del PR #1222 mostró que las pruebas de cableado buscaban subcadenas: invertir el filtro
# de index.html a `esPreliminar(v)` (mutante S15) apagaba el aviso en producción con todo verde, y lo mismo quitar la
# llamada de la carga o del refresco de mosaico (S16, S17) o ignorar los ceses por defecto (S18). Estas pruebas corren
# el código de cada vista (extraído del HTML tal cual) con un DOM de mentira y miran si la línea aparece con datos que
# la disparan y no aparece con datos que no. También fijan la frontera «exactamente la mitad» (S2) y el mínimo de
# volcanes juzgados (con 1 archivo leído de 11 no puede decir «1 de 1 volcanes Tier A»).

def _funcion_js(txt, cabecera):
    """El texto de la función que empieza en `cabecera` hasta su llave de cierre (salta cadenas y comentarios)."""
    i = txt.index(cabecera)
    j = txt.index("{", i)
    prof, k, n = 0, j, len(txt)
    while k < n:
        c = txt[k]
        if c in "\"'`":
            k += 1
            while k < n and txt[k] != c:
                k += 2 if txt[k] == "\\" else 1
        elif txt.startswith("//", k):
            k = txt.index("\n", k)
            continue
        elif c == "{":
            prof += 1
        elif c == "}":
            prof -= 1
            if prof == 0:
                return txt[i:k + 1]
        k += 1
    raise AssertionError("no cierra: " + cabecera)


DOM = r"""
global.window = global;
global.CesePlataformas = require(DATOS_CESE);
const C = require(DATOS_MODULO);
global.CoberturaTablero = C;
const hijos = [];
function el(tag) { return { tag, id: '', style: {}, attrs: {}, title: '', _t: '', children: [], parentNode: null,
  setAttribute(k, v) { this.attrs[k] = v; }, appendChild(c) { this.children.push(c); c.parentNode = this; return c; },
  set textContent(v) { this._t = String(v); this.children = []; }, get textContent() { return this._t + this.children.map(c => c.textContent).join(''); } }; }
const header = el('header'), body = el('body'), otros = {};
body.insertBefore = (n, ref) => { const i = ref == null ? hijos.length : hijos.indexOf(ref); hijos.splice(i < 0 ? 0 : i, 0, n); n.parentNode = body; };
header.parentNode = body; hijos.push(header);
Object.defineProperty(header, 'nextSibling', { get() { return hijos[hijos.indexOf(header) + 1] || null; } });
global.document = { body, createElement: el, querySelector: s => (s === 'header' ? header : null),
  getElementById: id => hijos.find(h => h.id === id) || (id === 'aviso-sin-noche' ? null : (otros[id] || (otros[id] = el('div')))) };
const COBS = {};
global.fetch = async (u) => { const n = decodeURIComponent(String(u).split('/').pop().replace('.json', ''));
  return COBS[n] ? { ok: true, status: 200, json: async () => COBS[n] } : { ok: false, status: 404, json: async () => null }; };
const espera = () => new Promise(r => setTimeout(r, 30));
function aviso() { const a = hijos.find(h => h.id === 'aviso-sin-noche'); return a && a.style.display !== 'none' ? a.textContent : ''; }
"""


def _vista(cuerpo, datos):
    js = ("'use strict';\nconst DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "const DATOS_MODULO = " + json.dumps(str(MODULO)) + ", DATOS_CESE = " + json.dumps(str(CESE)) + ";\n" + DOM +
          "(async () => {\n" + cuerpo + "\n})().catch(e => { console.error(e && e.stack || e); process.exit(1); });")
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _vuelta(e):
    """Los mismos volcanes con la pasada nocturna de Aqua que vuelve el 7-dic 07:50 (el aviso debe apagarse)."""
    return [dict(x, records=x["records"] + [_r("MODIS_AQUA", "2026-12-07 07:50", 117.0)]) for x in e]


# index.html: la línea de buildCards con el filtro de verdad (`esPreliminar` real de la página), sobre 11 Tier A más
# preliminares que SÍ traen el dato y tuvieron noche. Si el filtro se invierte (S15) se juzgan sólo los preliminares
# (sanos): sin aviso. Si se quita (M10), 11 de 23: sin aviso. Sólo con el filtro correcto sale «11 de 11».
def _index(entradas, prelim):
    txt = (FRONT / "index.html").read_text(encoding="utf-8")
    linea = next(l for l in txt.splitlines() if "CoberturaTablero.pintarSinNoche(document" in l)
    assert linea in _funcion_js(txt, "function buildCards()"), "el aviso se pinta al armar las tarjetas"
    espre = _funcion_js(txt, "function esPreliminar(v)")
    vols = ([{"name": x["volcan"], "display": x["nombre"] + " (display)"} for x in entradas] +
            [{"name": x["volcan"], "display": x["nombre"], "fuente": "sombra_34"} for x in prelim])
    todos = entradas + prelim
    cuerpo = ("for (const x of DATOS.todos) COBS[x.volcan] = x.cobertura;\n"
              "const VOLCANOES = DATOS.vols, allData = {};\n"
              "for (const x of DATOS.todos) allData[x.volcan] = { records: x.records };\n" + espre + "\n" + linea + "\n"
              "await espera();\nprocess.stdout.write(JSON.stringify({ texto: aviso(), "
              "titulo: (hijos.find(h => h.id === 'aviso-sin-noche') || {}).title || '' }));")
    return _vista(cuerpo, {"todos": todos, "vols": vols})


def _prelim(n=12):
    return [_volcan("Prelim%02d" % i, aqua_hasta="2026-12-06") for i in range(n)]


def test_index_cableado_aviso_con_caida_y_sin_aviso_sin_ella():
    out = _index(_caida_aqua(), _prelim())
    assert out["texto"] == "⊗ MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC (11 de 11 volcanes Tier A)", out
    assert "Chaiten (display)" in out["titulo"], "usa el nombre para mostrar de la página"
    assert _index([_volcan(v, aqua_hasta="2026-12-06") for v in TIER_A], _prelim())["texto"] == ""
    assert _index(_vuelta(_caida_aqua()), _prelim())["texto"] == ""


# mosaico.html: iniciarMosaico de verdad (carga y refresco de 15 min) con sus dependencias de mentira. En la carga los
# records no traen la pasada que vuelve (aviso); en el refresco sí (se apaga). S17 (la carga no llama) deja la primera
# vacía; S16 (el refresco no rejuzga) deja la segunda encendida.
def test_mosaico_cableado_en_la_carga_y_en_el_refresco():
    txt = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    fn = _funcion_js(txt, "function _avisoSinNoche()") + "\n" + _funcion_js(txt, "async function iniciarMosaico()")
    caida = _caida_aqua()
    cuerpo = ("for (const x of DATOS.caida) COBS[x.volcan] = x.cobertura;\n"
              "const TIER_A = DATOS.caida.map(x => ({ name: x.volcan, display: x.nombre }));\n"
              "let ronda = 'caida'; const allData = {};\n"
              "async function loadVolcano(v) { allData[v.name] = { records: DATOS[ronda].find(x => x.volcan === v.name).records }; }\n"
              "function initPeriodo() {} function renderMirovaFreshness() {} function renderMosaico() {} function _etiquetaActualizado() {}\n"
              # S221: el mosaico con los 53 activos (selector, preliminares después de los 11, refresco de los visibles)
              "function initVolcanesSel() {} function initOrdenSel() {} async function cargarPreliminares() {} function volcanesARefrescar() { return TIER_A; }\n"
              "function initSonido() {} function initBarraTarjetas() {} function revisarNuevos() {}\n"   # S222: el aviso de dato nuevo, fuera de esta prueba
              "let tic = null; global.setInterval = (f, ms) => { tic = { f, ms }; return 1; };\n" + fn + "\n"
              "await iniciarMosaico(); await espera(); const carga = aviso();\n"
              "ronda = 'vuelta'; await tic.f(); await espera();\n"
              "process.stdout.write(JSON.stringify({ carga, refresco: aviso(), ms: tic.ms }));")
    out = _vista(cuerpo, {"caida": caida, "vuelta": _vuelta(caida)})
    assert out["carga"].startswith("⊗ MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC"), out
    assert out["refresco"] == "" and out["ms"] == 15 * 60 * 1000, out


# diario.html: init de verdad (los 11 Tier A uno por uno) con la carga de datos de mentira.
def _diario(entradas):
    txt = (FRONT / "diario.html").read_text(encoding="utf-8")
    fn = _funcion_js(txt, "function _avisoSinNoche(") + "\n" + _funcion_js(txt, "async function init()")
    cuerpo = ("for (const x of DATOS.e) COBS[x.volcan] = x.cobertura;\n"
              "const TIER_A = DATOS.e.map(x => ({ name: x.volcan }));\n"
              "async function loadVolcanoData(v) { return { records: DATOS.e.find(x => x.volcan === v.name).records }; }\n"
              "async function loadMirovaRef(v) { return []; }\n"
              "function initPeriodo() {} function renderCard() {}\n" + fn + "\n"
              "await init(); await espera();\nprocess.stdout.write(JSON.stringify({ texto: aviso() }));")
    return _vista(cuerpo, {"e": entradas})


def test_diario_cableado_aviso_con_caida_y_sin_aviso_sin_ella():
    assert _diario(_caida_aqua())["texto"].startswith("⊗ MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC")
    assert _diario([_volcan(v, aqua_hasta="2026-12-06") for v in TIER_A])["texto"] == ""
    assert _diario(_vuelta(_caida_aqua()))["texto"] == ""


def test_diario_lleva_el_aviso_y_los_comentarios_no_dicen_lo_contrario():
    """El comentario de mosaico decía que diario no lo lleva «porque no tiene encabezado global»: falso, diario tiene
    <header> y las 11 tarjetas Tier A."""
    d = (FRONT / "diario.html").read_text(encoding="utf-8")
    assert "<header>" in d and "CoberturaTablero.pintarSinNoche(document" in d
    for vista in ("index.html", "mosaico.html", "diario.html"):
        assert "no tiene encabezado global" not in (FRONT / vista).read_text(encoding="utf-8"), vista


# Camino por defecto de pintarSinNoche: sin `ceses` en las opciones usa window.CesePlataformas (S18).
def test_pintar_sin_ceses_explicitos_usa_los_de_cese_plataformas():
    cer = {d: ["MODIS_AQUA", "MODIS_TERRA"] + VIIRS for d in DIAS}
    e = [_volcan(v, aqua_hasta="2026-12-06", cerrados=cer, extra_sin={"2026-12-06": ["MODIS_TERRA"]}) for v in TIER_A]
    cuerpo = ("for (const x of DATOS.e) COBS[x.volcan] = x.cobertura;\n"
              "const f = () => DATOS.e.map(x => ({ volcan: x.volcan, nombre: x.nombre, records: x.records }));\n"
              "const con = await C.pintarSinNoche(document, f, { ahoraMs: Date.parse(DATOS.a), base: '' });\n"
              "delete global.CesePlataformas;\n"
              "const sin = await C.pintarSinNoche(document, f, { ahoraMs: Date.parse(DATOS.a), base: '' });\n"
              "process.stdout.write(JSON.stringify({ con: con.map(a => a.plataformas), sin: sin.map(a => a.plataformas) }));")
    out = _vista(cuerpo, {"e": e, "a": AHORA})
    assert out["con"] == [], out                       # Terra cesada: no se avisa
    assert out["sin"] == [["MODIS_TERRA"]], out        # control: sin el módulo de ceses sí se juzgaría


# ── frontera «más de la mitad» (S2) y mínimo de volcanes juzgados ────────────────────────────────────────────────────

@pytest.mark.parametrize("total,afectados,avisa", [(10, 5, False), (10, 6, True), (4, 2, False), (4, 3, True)])
def test_exactamente_la_mitad_no_avisa(total, afectados, avisa):
    nombres = (TIER_A + ["Extra"])[:total]
    e = [_volcan(v, sin_aqua=("2026-12-06",), aqua_hasta="2026-12-05") if i < afectados else _volcan(v, aqua_hasta="2026-12-06")
         for i, v in enumerate(nombres)]
    r = _sin_noche(e)
    assert bool(r) == avisa, r


@pytest.mark.parametrize("pedidos,leidos,avisa", [(11, 1, False), (11, 5, False), (11, 6, True), (11, 11, True),
                                                    (10, 5, False), (10, 6, True)])
def test_minimo_de_volcanes_juzgados(pedidos, leidos, avisa):
    """Con pocas coberturas leídas (falla de red) el aviso no puede decir «1 de 1 volcanes Tier A»: hace falta haber
    juzgado más de la mitad de los volcanes pedidos (6 de los 11; con 10 pedidos, 5 leídos es la mitad y no basta),
    todos afectados en este caso."""
    e = [x if i < leidos else dict(x, cobertura=None) for i, x in enumerate(_caida_aqua()[:pedidos])]
    r = _sin_noche(e)
    assert bool(r) == avisa, r
    if avisa:
        assert r[0]["texto"].endswith("(%d de %d volcanes Tier A)" % (leidos, leidos)), r[0]["texto"]


def test_pasada_nocturna_del_propio_ultimo_dia_apaga_aunque_la_cobertura_no_la_traiga():
    """Records más nuevos que la cobertura (la cobertura se leyó antes de que llegara la pasada del 6-dic, o la trajo el
    Standard después): una pasada nocturna del mismo último día cerrado ya apaga el aviso (mutante S7, `>=` a `>`)."""
    e = _caida_aqua(records_extra=[_r("MODIS_AQUA", "2026-12-06 07:40", 117.0)])
    assert _sin_noche(e) == []
