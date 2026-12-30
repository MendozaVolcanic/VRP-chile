# -*- coding: utf-8 -*-
"""S217: detalles de tablero (decisión 9 del bloque de arranque S216, aprobada por Nicolás el 2026-12-10; vienen de la
auditoría integral S213, frente A: A-301, A-314 y A-315).

POR QUÉ. Un operador de turno lee estas vistas de noche y tiene que entender sin ambigüedad qué falta, desde cuándo y en
qué hora. Todo es sólo display: no cambia qué se detecta ni qué valor, nivel o clase se publica.

(1) CELDA SIN DATO. Desde #1226 (S215) la celda vacía es «·» en las tres vistas. Quedaban valores sin dato que salían
con «?»: la columna de noches del cuadro de desempeño de «Acerca de» («de ? noches»), la temperatura y la distancia del
popup de un píxel del mapa («BT max: ?», «Distancia al cráter: ?») y los mismos dos campos del popup del Laboratorio. Un
«?» se lee como «dato dudoso», no como «no hay dato»; pasan a «·», el mismo marcador de las tablas.

(2) AVISO NOCTURNO POR VOLCÁN. El aviso de S215 (#1222, decisión 3 del acta S213) es global: sale bajo el encabezado sólo
si a MÁS DE LA MITAD de los Tier A le falta la noche de una plataforma, para no encenderse con la noche suelta de borde
de franja. Pero al volcán que perdió su noche solo (1 o 2 de 11, borde de la franja de Aqua) nadie se lo decía: su
tarjeta seguía igual. Ahora cada tarjeta (index, mosaico y diario) dice «⊗ MODIS Aqua: sin pasada nocturna desde hace
N h» con el mismo juicio por volcán que usa el aviso global (cobertura.js, `faltaNocheVolcan`, un solo lugar): la
plataforma cerró su último día sin pasada nocturna y no llegó ninguna después; una cesada (Terra, Suomi NPP) no se
juzga. Se apaga solo cuando llega la pasada. La antigüedad va en «hace N h», que no depende de la zona horaria.

(4) UNA CONVENCIÓN DE HORA. index.html (S100, A-315 en S215): en la TARJETA, un instante va en hora de Chile con
«(Chile)» y su UTC en el texto de ayuda; una antigüedad, «hace N h». El encabezado, las tablas y los gráficos, que se
comparan con MIROVA y NASA, van en UTC con «UTC». La vista diaria ya cumplía (sus tarjetas sólo dicen «hace N h» y su
gráfico es UTC, como dice su cartel). El mosaico no: «Últ. detección: 2.6 h», «monitoreado · 3 h» y las pasadas de
cumbre, de cráter y de fondo en UTC. Pasa a la convención de index, con una copia de `fmtLocalCL` que da lo mismo.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código de antes? Sí: sobre origin/main be3f39b48 caen todas
(salida en D:/vrp-trabajo/temporales/s217/tablero/rojo_detalles.txt). (2) ¿Y sin nada que encontrar? Con la pasada
nocturna en cada día cerrado no hay aviso por volcán, y una plataforma cesada no se juzga (nulos).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "cobertura.js"
CESE = FRONT / "cese_plataformas.js"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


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


def _node(js, datos=None):
    r = subprocess.run(["node", "-e", "'use strict';\nconst DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + js],
                       input=json.dumps(datos or {}), capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# ── (1) «·» en lugar de «?» como valor sin dato ─────────────────────────────────────────────────────────────────────

# Un «?» que es el valor de un campo: tras `??`, o como rama de un ternario. No cuenta el «?» que arma una URL
# (`s ? "?" + s : ""`): va seguido de `+`.
SIGNO_PREGUNTA = re.compile(r'(?:\?\?|\?|:)\s*"\?"(?!\s*\+)')


@pytest.mark.parametrize("vista", ["index.html", "experimental/serie-detenida.html"])
def test_ningun_valor_sin_dato_sale_con_signo_de_pregunta(vista):
    src = (FRONT / vista).read_text(encoding="utf-8")
    malos = [src.count("\n", 0, m.start()) + 1 for m in SIGNO_PREGUNTA.finditer(src)]
    assert not malos, f"{vista}: valor sin dato con «?» en las líneas {malos}"


def test_control_el_patron_ve_el_signo_y_no_la_url():
    assert SIGNO_PREGUNTA.search('`BT: ${px.bt_k ?? "?"} K`')
    assert SIGNO_PREGUNTA.search('const t = bt == null ? "?" : bt.toFixed(1);')
    assert SIGNO_PREGUNTA.search('ventOnly ? "vent (legacy)" : "?")}')
    assert not SIGNO_PREGUNTA.search('location.pathname + (s ? "?" + s : "")')


@necesita_node
def test_popup_de_pixel_sin_temperatura_dice_punto_medio():
    html = (FRONT / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const tempC = \(bt\) => [^\n]*;", html)
    assert m, "no está la función de temperatura del popup"
    out = _node(m.group(0) + "\nprocess.stdout.write(JSON.stringify([tempC(null), tempC(300)]));")
    assert out == ["·", "26,9°C"], out


# ── (2) aviso nocturno por volcán ───────────────────────────────────────────────────────────────────────────────────

DIAS = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06"]
VIIRS = ["VIIRS_NOAA20", "VIIRS_NOAA21", "VIIRS_NOAA20_750", "VIIRS_NOAA21_750"]
AHORA = "2026-12-07T07:15:00Z"      # el 7-dic no está cerrado
TIER_A = ["Isluga", "Lascar", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue",
          "Llaima", "Villarrica", "PuyehueCordonCaulle", "Chaiten"]


def _r(sensor, minuto, sza):
    return {"sensor": sensor, "datetime_utc": minuto, "solar_zenith_deg": sza}


def _volcan(nombre, sin_aqua=(), aqua_hasta="2026-12-06", extra_sin=None, cerrados=None):
    """data/cobertura/<volcán>.json + records: Aqua de noche a las 07:25 hasta `aqua_hasta`, VIIRS cada noche, Terra
    cerrado sólo el 1-dic (cesó ese día a las 16:00 UTC)."""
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
        recs.append(_r("MODIS_AQUA", d + " 18:40", 40.0))          # la de tarde sigue llegando
        for p in VIIRS:
            recs.append(_r(p, d + " 05:42", 125.0))
    return {"volcan": nombre, "nombre": nombre, "records": recs,
            "cobertura": {"volcan": nombre, "no_medidas": [], "dias_cerrados": cer, "sin_pasada_nocturna": sin}}


def _borde():
    """Isluga pierde la noche de Aqua del 6-dic (borde de la franja); los otros 10, no."""
    return [_volcan(v, sin_aqua=("2026-12-06",), aqua_hasta="2026-12-05") if v == "Isluga" else _volcan(v)
            for v in TIER_A]


CARGA = ("const C = require(" + json.dumps(str(MODULO)) + ");\n"
         "const CESES = require(" + json.dumps(str(CESE)) + ").CESES;\n")


@necesita_node
def test_el_volcan_que_pierde_su_noche_solo_lo_dice_aunque_el_aviso_global_calle():
    out = _node(CARGA + """
const a = Date.parse(DATOS.a);
const global_ = C.sinNoche(DATOS.e, { ahoraMs: a, ceses: CESES });
const isl = DATOS.e[0], otro = DATOS.e[1];
const f = C.sinNocheVolcan(isl.cobertura, isl.records, { ahoraMs: a, ceses: CESES });
process.stdout.write(JSON.stringify({ global_: global_.length, f, texto: C.textoSinNocheVolcan(f, a),
  titulo: C.tituloSinNocheVolcan(f), otro: C.sinNocheVolcan(otro.cobertura, otro.records, { ahoraMs: a, ceses: CESES }) }));
""", {"e": _borde(), "a": AHORA})
    assert out["global_"] == 0, out                       # 1 de 11: el encabezado calla, como en S215
    assert [x["plataforma"] for x in out["f"]] == ["MODIS_AQUA"], out
    assert out["texto"] == "MODIS Aqua: sin pasada nocturna desde hace 48 h", out["texto"]
    assert "5 dic 07:25 UTC" in out["titulo"] and "borde de la franja" in out["titulo"], out["titulo"]
    assert out["otro"] == [], out                         # nulo: el vecino con su noche no avisa


@necesita_node
def test_mismo_juicio_que_el_aviso_global_en_la_caida_de_aqua():
    # Con los 11 sin Aqua de noche del 4 al 6-dic, el aviso global y la tarjeta hablan de la misma pasada.
    e = [_volcan(v, sin_aqua=("2026-12-04", "2026-12-05", "2026-12-06"), aqua_hasta="2026-12-03") for v in TIER_A]
    out = _node(CARGA + """
const a = Date.parse(DATOS.a);
const g = C.sinNoche(DATOS.e, { ahoraMs: a, ceses: CESES });
const v = DATOS.e.map(x => C.sinNocheVolcan(x.cobertura, x.records, { ahoraMs: a, ceses: CESES }));
process.stdout.write(JSON.stringify({ g: g.map(C.textoSinNoche), v: v.map(f => C.textoSinNocheVolcan(f, a)),
  ult: v.map(f => f[0] && f[0].ultimaMs), gdesde: g[0] && g[0].desdeMs }));
""", {"e": e, "a": AHORA})
    assert out["g"] == ["MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC (11 de 11 volcanes Tier A)"], out
    assert set(out["v"]) == {"MODIS Aqua: sin pasada nocturna desde hace 4 d"}, out
    assert set(out["ult"]) == {out["gdesde"]}, out


@necesita_node
def test_plataforma_cesada_no_se_juzga_por_volcan():
    cer = {d: ["MODIS_AQUA", "MODIS_TERRA"] + VIIRS for d in DIAS}
    e = [_volcan("Isluga", cerrados=cer, extra_sin={"2026-12-06": ["MODIS_TERRA"]})]
    out = _node(CARGA + """
const a = Date.parse(DATOS.a), x = DATOS.e[0];
process.stdout.write(JSON.stringify({ con: C.sinNocheVolcan(x.cobertura, x.records, { ahoraMs: a, ceses: CESES }),
  sin: C.sinNocheVolcan(x.cobertura, x.records, { ahoraMs: a, ceses: [] }).map(f => f.plataforma) }));
""", {"e": e, "a": AHORA})
    assert out["con"] == [], out                          # Terra cesó el 1-dic: no se avisa
    assert out["sin"] == ["MODIS_TERRA"], out             # control: sin la lista de ceses sí se juzgaría


DOM = r"""
const C = require(DATOS_MODULO);
global.CesePlataformas = require(DATOS_CESE);
function el() { return { style: {}, title: '', textContent: '', isConnected: true }; }
const COBS = {};
global.fetch = async (u) => { const n = decodeURIComponent(String(u).split('/').pop().replace('.json', ''));
  return COBS[n] ? { ok: true, status: 200, json: async () => COBS[n] } : { ok: false, status: 404, json: async () => null }; };
"""


def _dom(cuerpo, datos):
    js = ("const DATOS_MODULO = " + json.dumps(str(MODULO)) + ", DATOS_CESE = " + json.dumps(str(CESE)) + ";\n" + DOM +
          "(async () => {\n" + cuerpo + "\n})().catch(e => { console.error(e && e.stack || e); process.exit(1); });")
    return _node(js, datos)


@necesita_node
def test_pintar_en_la_tarjeta_y_apagarse_cuando_vuelve_la_pasada():
    out = _dom("""
const x = DATOS.e[0]; COBS[x.volcan] = x.cobertura;
const recs = x.records.slice(), h = el(), a = Date.parse(DATOS.a);
await C.pintarSinNocheVolcan(h, x.volcan, { records: () => recs, ahoraMs: a, base: '', antes: ' (', despues: ')' });
const uno = { texto: h.textContent, oculto: h.style.display === 'none', title: h.title };
recs.push({ sensor: 'MODIS_AQUA', datetime_utc: '2026-12-07 07:50', solar_zenith_deg: 117 });
await C.repintar();
const dos = { texto: h.textContent, oculto: h.style.display === 'none' };
const sano = el(); COBS.Lascar = DATOS.e[1].cobertura;
await C.pintarSinNocheVolcan(sano, 'Lascar', { records: DATOS.e[1].records, ahoraMs: a, base: '' });
const roto = el();
await C.pintarSinNocheVolcan(roto, 'NoExiste', { records: [], ahoraMs: a, base: '' });
process.stdout.write(JSON.stringify({ uno, dos, sano: sano.style.display, roto: roto.style.display }));
""", {"e": _borde(), "a": AHORA})
    assert out["uno"]["texto"] == " (⊗ MODIS Aqua: sin pasada nocturna desde hace 48 h)", out
    assert not out["uno"]["oculto"] and "Se apaga solo" in out["uno"]["title"], out
    assert out["dos"] == {"texto": "", "oculto": True}, out      # volvió la pasada: el sondeo la apaga
    assert out["sano"] == "none" and out["roto"] == "none", out  # sin falta, o sin archivo (lo dice la otra línea)


# Las tres vistas pintan la línea en la tarjeta de cada volcán, con los records de ese volcán.
@pytest.mark.parametrize("vista, funcion, records", [
    ("index.html", "function buildCards()", "(allData[v.name] || {}).records"),
    ("mosaico.html", "function renderMosaico()", "records"),
    ("diario.html", "function renderCard(", "(jsonData || {}).records"),
])
def test_las_tres_vistas_lo_pintan_en_la_tarjeta(vista, funcion, records):
    cuerpo = _funcion_js((FRONT / vista).read_text(encoding="utf-8"), funcion)
    m = re.search(r"CoberturaTablero\.pintarSinNocheVolcan\(\w+, (\w+)\.name, \{ records: \(\) => (.+?)(?: \|\| \[\])?(?:, \w+:| \})",
                  cuerpo)
    assert m, vista + ": la tarjeta no pinta el aviso nocturno del volcán"
    assert m.group(2).strip() == records, (vista, m.group(2))


# ── (4) una convención de hora: el mosaico como la tarjeta de index ──────────────────────────────────────────────────

@necesita_node
def test_mosaico_da_la_hora_de_chile_igual_que_index():
    idx = _funcion_js((FRONT / "index.html").read_text(encoding="utf-8"), "function fmtLocalCL(")
    mos = _funcion_js((FRONT / "mosaico.html").read_text(encoding="utf-8"), "function fmtLocalCL(")
    js = ("const I = (() => { " + idx + "; return fmtLocalCL; })();\nconst M = (() => { " + mos +
          "; return fmtLocalCL; })();\nconst T = ['2026-12-10 05:12', '2026-07-10 05:00', '2026-12-10 05:12:33'];\n"
          "process.stdout.write(JSON.stringify(T.map(t => [I(t), M(t)])));")
    out = _node(js)
    for i, m in out:
        assert i == m, (i, m)
    assert "02:12 (Chile)" in out[0][0] and "01:00 (Chile)" in out[1][0], out   # verano UTC-3, invierno UTC-4


def test_tarjeta_del_mosaico_sin_horas_utc_a_la_vista():
    # En la tarjeta sólo el texto de ayuda (title) lleva la hora UTC. Un literal « UTC» en una línea que no es de title
    # es una hora UTC a la vista.
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    cuerpo = _funcion_js(src, "function renderMosaico()") + "\n" + _funcion_js(src, "function avisoCraterMosaico(")
    # Se mira el código sin el comentario de fin de línea: un «title» dentro de un comentario no es texto de ayuda.
    lineas = [re.sub(r"\s//\s.*$", "", l) for l in cuerpo.splitlines() if not l.strip().startswith("//")]
    malos = [l.strip()[:140] for l in lineas
             if re.search(r'"[^"]*\bUTC\b[^"]*"', l) and not re.search(r"\btitle\s*[:=]", l)]
    assert not malos, "horas UTC a la vista en la tarjeta del mosaico:\n" + "\n".join(malos)
    # S225 (tarjeta simple): el pie «Últ. detección» pasó a la línea bajo el valor (sensor y hora), con la misma hora de Chile
    assert '[el("b", { textContent: sensorTxt }), " · " + horaTarjeta(latestTs) + (latestRec && latestRec._diurna === true' in cuerpo, \
        "la detección de la tarjeta con su hora de Chile, como la tarjeta de index"


@necesita_node
def test_frescura_del_mosaico_con_las_palabras_de_index():
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    js = (_funcion_js(src, "function parseUtcMs(") + "\n" + _funcion_js(src, "function monitoringFreshness(") + "\n"
          "const iso = h => new Date(Date.now() - h * 3600000).toISOString().slice(0, 16).replace('T', ' ');\n"
          "process.stdout.write(JSON.stringify([3, 50, 100].map(h => monitoringFreshness([{ datetime_utc: iso(h) }]).txt)));")
    assert _node(js) == ["última pasada hace 3 h", "datos atrasados · última pasada hace 2 d",   # S225: sin el prefijo de antes
                         "sin pasadas hace 4 d"]
