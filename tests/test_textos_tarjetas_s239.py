"""S239 (aprobado por Nicolás el 2026-12-25): el tablero dice cada cosa una vez.

POR QUÉ. El turno leía el mismo dato dos y tres veces y los avisos que cambian una lectura quedaban entre repeticiones. Al
acortar hay dos riesgos: que un rótulo sea también la clave con que otro módulo decide, y que se pierda un aviso.

QUÉ EXIGE, corriendo los módulos reales con node: (1) la línea «Anoche» reconoce el rótulo de nube que escribe nubes.js; (2) la
hora corta es la de Chile y la página lo dice una vez; (3) con calor de lago conocido hay una sola línea, y otra distinta si la
detección NO cae sobre agua; (4) la marca de despertar de un preliminar se ve siempre; (5) los niveles en palabras son los de
LEVELS; (6) el rótulo «ÚLTIMA» calla sus MW sólo si son los del número grande; (7) la línea punteada de cada satélite sin
servicio queda explicada; (8) el crédito a MIROVA sigue en todas las vistas; (9) el tope del minigráfico no pisa lo de arriba.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"
IDX = (FRONT / "index.html").read_text(encoding="utf-8")
MOS = (FRONT / "mosaico.html").read_text(encoding="utf-8")
necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout)


def _req(archivo, nombre):
    return "const " + nombre + " = require(" + json.dumps(str(FRONT / archivo)) + ");\n"


def _funcion(src, nombre):
    i = src.index("function " + nombre + "(")
    p, n = src.index("{", i), 0
    for k in range(p, len(src)):
        n += {"{": 1, "}": -1}.get(src[k], 0)
        if n == 0:
            return src[i:k + 1]
    raise AssertionError(nombre)


@necesita_node
def test_anoche_reconoce_el_rotulo_de_nube_que_escribe_nubes_js():
    o = _node(_req("nubes.js", "N") + _req("anoche.js", "A") + """
const ahora = Date.parse("2026-12-25T15:00:00Z"), v = {name: "Llaima", display: "Llaima"};
const con = rotulo => { const r = A.resumir({ volcanes: [v], ahoraMs: ahora, detDe: () => null, rotuloDe: () => rotulo,
  datosDe: () => ({ records: [{ datetime_utc: "2026-12-25 06:00" }], updated: "2026-12-25T12:00:00Z" }) });
  return [r.cubiertos.length, r.noMirados.length, r.sinAnomalia.length]; };
console.log(JSON.stringify([con(N.TEXTO_CUBIERTO), con(N.TEXTO_SIN_DATO), con("Sin anomalía"), con("Un rótulo nuevo")]));""")
    assert o == [[1, 0, 0], [0, 0, 1], [0, 0, 1], [0, 1, 0]], "un volcán nublado no es uno que no se miró, ni uno en calma"
    for src in (IDX, MOS):
        assert "rotulo-nube" not in src or src.count('/nub|actualizar/i.test(badge.textContent)') == 2   # S245: también «nube sin dato», igual de largo


@necesita_node
def test_hora_corta_es_la_de_chile_y_se_dice_una_vez():
    for src in (IDX, MOS):
        o = _node(_funcion(src, "fmtLocalCL") + "\n" + _funcion(src, "horaTarjeta") + """
console.log(JSON.stringify([horaTarjeta("2026-12-25 05:24"), fmtLocalCL("2026-12-25 05:24"), horaTarjeta("2026-07-10 05:00")]));""")
        assert o == ["25-dic 02:24", "25-dic 02:24 (Chile)", "10-jul 01:00"], o
    assert re.search(r'class="orden-nota">Horas de Chile\. ● última pasada de noche', IDX)
    assert "(la mayor de la noche, 48 h, hora de Chile)" in IDX, "la barra va sobre una tabla en UTC"
    assert "hora de Chile. ● última pasada de noche" in MOS and 'id="foco-horas"' in MOS, "en foco no se ve la nota de arriba"
    assert "Horas de Chile" in (FRONT / "miniaturas.js").read_text(encoding="utf-8")
    assert "Horas en UTC" in (FRONT / "diario.html").read_text(encoding="utf-8")


@necesita_node
def test_calor_de_lago_en_una_linea_y_otra_si_no_cae_sobre_agua():
    o = _node(_req("agua.js", "A") + """
const f = A.avisoFijo("LagunaDelMaule"), m = s => ({ fraccion: s ? 1 : 0.1, sobreAgua: s, ladoKm: 0.375, nAgua: 1, n: 1, dT: 5 });
console.log(JSON.stringify([null, m(true), m(false)].map(x => A.avisoTarjeta(f, x))));""")
    sin, sobre, fuera = o
    assert sin["texto"] == sobre["texto"] == "💧 calor de lago, no volcánico"
    assert fuera["texto"] == "💧 calor de lago conocido, pero esta detección no cae sobre agua"
    assert "100 %" in sobre["title"] and "38 de las 39" in sobre["title"], "lo que salió de la vista queda en el globo"
    assert "fija ? AguaTablero.avisoTarjeta(fija, m)" in IDX and "host.textContent = t.texto" in IDX
    assert "const t = AguaTablero.avisoTarjeta(fijaAgua, m); ag.textContent = t.texto; ag.title = t.title;" in MOS


@necesita_node
def test_preliminares_la_marca_de_despertar_nunca_se_omite():
    o = _node(_req("evaluacion_preliminares.js", "E") + "globalThis.AguaTablero = require("
              + json.dumps(str(FRONT / "agua.js")) + """);
const J = { criterio_despertar: { noches: 3, dias: 10, mw_repetido: 0.1, radio_km: 1, mw_fuerte: 5 }, volcanes: {}, detecciones: {}, calculado_utc: "x" };
const fuerte = { fuerte: { vigente: true, vrp_mw: 12, datetime_utc: "2026-12-25 05:00" } };
J.volcanes.NevadoDeLongavi = { clase: "incendio_lejano", despertar: fuerte }; J.volcanes.Osorno = { clase: "sin_publicadas", despertar: fuerte };
E.marcas = J;
const v = n => ({ name: n, fuente: "sombra_34" }), av = n => { const a = E.avisoFijoDe(v(n), E.evaluacionDe(v(n), J)); return a && a.corto; };
const ver = (n, clase) => E.enTarjeta(v(n), { clase });
console.log(JSON.stringify({ longavi: av("NevadoDeLongavi"), osorno: av("Osorno"), sinClase: E.avisoFijoDe(v("NevadoDeLongavi")).corto,
  ver: [ver("Osorno", "sin_publicadas"), ver("LagunaDelMaule", "agua"), ver("Osorno", "agua"), ver("Guallatiri", "volcanico"), ver("Osorno", "aislada")] }));""")
    assert "Calor fuerte: 12 MW" in o["longavi"] and "incendios" not in o["longavi"] and "Calor fuerte: 12 MW" in o["osorno"], o
    assert "incendios" in o["sinClase"]
    assert o["ver"] == [False, False, True, True, True], "una clase se calla sólo si otra línea de la tarjeta ya lo dice"
    assert "avisoFijoDe(v, ev) : null;" in IDX and "!ev ? EvaluacionPreliminares" not in IDX


def test_niveles_en_palabras_son_los_de_levels():
    cortes = re.findall(r'label: "([^"]+)",\s*max: ([\dInfinity]+)', re.search(r"const LEVELS = \[([\s\S]*?)\];", IDX).group(1))[1:]
    txt = re.search(r'const TXT_NIVELES = "([^"]+)"', IDX).group(1)
    partes, desde = [], None
    for nombre, hasta in cortes:
        partes.append(nombre + (f", menos de {hasta} MW" if desde is None else f", más de {desde}" if hasta == "Infinity" else f", {desde} a {hasta}"))
        desde = hasta
    assert txt == " Niveles, en la escala de MIROVA: " + "; ".join(partes) + "."
    assert IDX.count("+ TXT_NIVELES;") == 2, "en los dos «¿Cómo leer este gráfico?»"


@necesita_node
def test_ultima_calla_sus_mw_solo_si_son_los_del_numero_grande():
    o = _node(_req("tarjeta_grafico.js", "T") + """
const p = [{t: 1, v: 9, dist: 2}, {t: 3, v: 1, dist: 0.34}], f = x => x.toFixed(1).replace(".", ","), r = (q, n) => T.rotulos(q, f, n).map(x => x.texto);
console.log(JSON.stringify([r(p, {t: 3, v: 1}), r(p, {t: 5, v: 1}), r(p, null), r([p[1]], {t: 3, v: 1}), r(p, {t: 3, v: 2})]));""")
    completo = ["MÁX.: 9,0 MW · 2,0 km", "ÚLTIMA: 1,0 MW · 0,3 km"]
    assert o == [[completo[0], "ÚLTIMA · 0,3 km"], completo, completo, ["MÁX. Y ÚLTIMA · 0,3 km"], completo]


@necesita_node
def test_la_linea_punteada_queda_explicada():
    o = _node(_req("cese_plataformas.js", "C") + "console.log(JSON.stringify([C.textoClave(), C.CESES.map(c => c.plataforma)]));")
    assert all(p + " (" in o[0] for p in o[1]) and "ya no hay satélite" in o[0], o
    assert "CesePlataformas.textoClave()" in MOS and "CesePlataformas.textoClave()" in (FRONT / "diario.html").read_text(encoding="utf-8")
    assert "sinRotuloCese: !ampliada && !TARJETAS.foco" in MOS, "en foco la clave no se ve: ahí el rótulo sigue en el gráfico"


@pytest.mark.parametrize("pagina", ["index", "mosaico", "diario", "comparacion", "archivo", "series", "swir", "metodo"])
def test_credito_a_mirova_en_todas_las_vistas(pagina):
    html = (FRONT / (pagina + ".html")).read_text(encoding="utf-8")
    franja = html[html.index('<div class="credito-mirova"'):]
    assert re.match(r'<div class="credito-mirova"[^>]*>Basado en el método <a href="https://www\.mirovaweb\.it/"[^>]*>MIROVA</a> '
                    r"\(Coppola et al\.\), Universidad de Turín\. Este tablero no es de MIROVA ni está afiliado a ella\.", franja), franja[:300]


def test_botones_de_la_tarjeta_del_mosaico():
    # El período propio encendido cambia el gráfico: se ve siempre. Sin puntero (celular) se ven todos.
    css = (FRONT / "tarjetas_mosaico.css").read_text(encoding="utf-8")
    regla = re.search(r"@media \(hover: hover\) and \(pointer: fine\) \{([\s\S]*?)\n\}", css).group(1)
    assert ".mini-card .mc-al-pasar:not(.activo) { opacity: 0;" in regla and css.count("opacity: 0;") == 1
    assert ".mini-card:hover .mc-al-pasar, .mini-card:focus-within .mc-al-pasar { opacity: 1; }" in regla
    # El ✓ del dato nuevo va en la primera línea y ésta le deja su lugar: más abajo tapaba la hora de la detección.
    top = int(re.search(r"\.mc-dato-nuevo \{ position: absolute; top: (\d+)px", MOS).group(1))
    assert top <= 8 and ".mini-card.dato-nuevo .mc-header { padding-right: 32px; }" in MOS


def test_el_tope_del_minigrafico_no_pisa_lo_de_arriba():
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    alto = -int(re.search(r"\.vc-spark-tope \{[^}]*top: (-\d+)px", css).group(1))
    for regla in (r"\.volcano-card \.vc-spark \{ margin-top: (\d+)px", r"\.vc-compacta \.vc-spark \{[^}]*margin-top: (\d+)px"):
        assert int(re.search(regla, css).group(1)) >= alto, regla
