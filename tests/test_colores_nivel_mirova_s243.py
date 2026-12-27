"""S243: los colores de nivel del tablero son los de MIROVA y en las tarjetas del mosaico el color dice el sensor.

POR QUÉ: cada color estaba corrido un nivel hacia lo grave (5 MW salía amarillo aquí y verde en MIROVA) y el gráfico del
volcán ya usaba los de MIROVA, así que la misma página se contradecía. Se fija:
(1) una sola tabla de colores, igual en las hojas de estilo, en los gráficos, en el mapa y en las miniaturas;
(2) ninguna regla de nivel usa las variables de otros avisos (frescura, preliminar), que conservan su valor;
(3) el texto con color de nivel se lee: contraste de 4,5 o más sobre cada fondo en que aparece;
(4) la clave sale de los cortes de cada página y el aviso del cambio se retira solo en su fecha;
(5) color y forma por sensor iguales en el mosaico y en la página del volcán; en distancia, la forma dice dónde.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import test_tablero_evolucion_como_mirova_s184 as s184

FRONT = Path(__file__).resolve().parents[1] / "frontend"
PAGINAS = ("index.html", "mosaico.html", "experimental/serie-detenida.html")
SRC = {p: (FRONT / p).read_text(encoding="utf-8") for p in PAGINAS}
NIVELES = ("vlow", "low", "mod", "high", "vhigh")
TEXTO = dict(zip(NIVELES, ("#dbe4ee", "#4fdc62", "#ffdc00", "#ff9a3d", "#ff8278")))
TRAZO = dict(zip(NIVELES, ("#dbe4ee", "#2ecc40", "#ffdc00", "#ff851b", "#ff4136")))
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere node")


def _node(js):
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _mod(archivo):
    return "require(" + json.dumps(str(FRONT / archivo)) + ")"


def _vars(src):
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", re.search(r":root\s*\{(.*?)\}", src, re.S).group(1)))


def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _contraste(a, b):
    def lum(c):
        r, g, z = [(v / 255) / 12.92 if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * r + 0.7152 * g + 0.0722 * z
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


@pytest.mark.parametrize("p", PAGINAS)
def test_misma_tabla_en_las_tres_hojas_y_lo_demas_intacto(p):
    v = _vars(SRC[p])
    assert {k: v.get("niv-" + k) for k in NIVELES} == TEXTO
    assert {k: v.get("niv-" + k + "-t") for k in NIVELES} == TRAZO
    assert v["niv-nd"] == "var(--muted)"
    assert [v[k] for k in ("green", "yellow", "orange", "red")] == ["#00d084", "#ffc107", "#ff7043", "#f44336"]


def _reglas_de_nivel(src):
    return re.findall(r"(?:^|\})[ \t]*(\.(?:badge|band|lvl-badge|mc-vrp\.lvl|alert-box\.ab|evol-ultima)-(vlow|low|mod|high|vhigh)\b[^{}\n]*)\{([^}]*)(?=\})", src, re.M)


@pytest.mark.parametrize("p,n", [("index.html", 24), ("mosaico.html", 10), ("experimental/serie-detenida.html", 19)])
def test_cada_regla_de_nivel_usa_el_color_de_su_nivel(p, n):
    reglas = _reglas_de_nivel(SRC[p])
    assert len(reglas) >= n, len(reglas)
    for sel, niv, cuerpo in reglas:
        usadas = set(re.findall(r"var\(--([\w-]+)\)", cuerpo))
        assert usadas and usadas <= {"niv-" + niv, "niv-" + niv + "-t"}, (sel, cuerpo)
        for r, g, b in re.findall(r"rgba\((\d+),\s*(\d+),\s*(\d+)", cuerpo):
            assert [int(r), int(g), int(b)] == _rgb(TRAZO[niv]), (sel, cuerpo)
    for niv in NIVELES:
        assert any(x[1] == niv for x in reglas), niv


@pytest.mark.parametrize("p", PAGINAS)
def test_ningun_nivel_se_pinta_con_las_variables_de_otros_avisos(p):
    for linea in SRC[p].splitlines():
        if re.search(r"\b(level|lv)\.key\b", linea):
            assert not re.search(r"--(green|yellow|orange|red)\b|\"(green|yellow|orange|red)\"", linea), linea.strip()[:160]
    for k in ("green", "yellow", "orange"):   # la escalera vieja partía en varias líneas
        assert not re.search(r"level\.key === \"\w+\"\s*\?\s*\"var\(--" + k, SRC[p])


def test_graficos_mapa_y_miniaturas_con_la_misma_tabla(tmp_path):
    idx = SRC["index.html"]
    tabla = re.search(r"const COLOR_NIVEL = (\{[^}]*\});", idx).group(1)
    o = _node("const c = " + tabla + ", N = " + _mod("tarjeta_grafico.js") + ".NIVELES;\n"
              "process.stdout.write(JSON.stringify([c, N.map(n => [n.clave, n.rgb])]));")
    assert {k: o[0][k] for k in NIVELES} == TRAZO and o[0]["nd"] == "#7a8fa6"
    assert o[1] == [[k, ",".join(map(str, _rgb(TRAZO[k])))] for k in NIVELES]
    assert "COLOR_NIVEL[" in s184._fuente(idx, "colorBarraNivel") and "const alertColors = COLOR_NIVEL;" in idx
    franjas = re.search(r"const MIROVA_BANDS = \[(.*?)\];", idx, re.S).group(1)
    assert [list(map(int, x)) for x in re.findall(r"rgba\((\d+),\s*(\d+),\s*(\d+)", franjas)] == [_rgb(TRAZO[k]) for k in NIVELES]
    lineas = _node("const c = " + re.search(r"const EVOL_COLOR_LINEA = (\{[^}]*\})", idx).group(1) + ";process.stdout.write(JSON.stringify(c));")
    assert [lineas[k] for k in ("1", "10", "100", "1000")] == [TRAZO[k] for k in NIVELES[1:]]
    mini = (FRONT / "miniaturas.js").read_text(encoding="utf-8")
    assert re.findall(r'data-nivel="(\w+)"\] \.mini-marco \{ border-color: var\(--niv-(\w+)-t, (#\w+)\)', mini) == [(k, k, TRAZO[k]) for k in NIVELES]


@pytest.mark.parametrize("p", PAGINAS)
def test_el_texto_de_nivel_se_lee_sobre_su_fondo(p):
    v = _vars(SRC[p])
    fondos = [_rgb(v[k]) for k in ("card", "surface", "bg")]
    bajos = [(k, f, round(_contraste(_rgb(v["niv-" + k]), f), 2)) for k in NIVELES for f in fondos]
    for sel, niv, cuerpo in _reglas_de_nivel(SRC[p]):
        m = re.search(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)", cuerpo)
        if m and "color: var(--niv-" in cuerpo.replace("border-left-color", ""):
            a = float(m.group(4))
            for f in fondos:
                mezcla = [int(m.group(i + 1)) * a + f[i] * (1 - a) for i in range(3)]
                bajos.append((sel.strip(), f, round(_contraste(_rgb(v["niv-" + niv]), mezcla), 2)))
    assert len(bajos) > 15 and all(c >= 4.5 for *_, c in bajos), [b for b in bajos if b[2] < 4.5]


@pytest.mark.parametrize("p", PAGINAS)
def test_los_cortes_no_cambian(p):
    b = re.search(r"const LEVELS = \[(.*?)\];", SRC[p], re.S).group(1)
    assert re.findall(r'key: "(\w+)",.*?max: (\w+)', b) == [("nd", "0"), ("vlow", "1"), ("low", "10"), ("mod", "100"), ("high", "1000"), ("vhigh", "Infinity")]


def test_clave_con_los_cortes_de_la_pagina():
    lv = "const LEVELS = [" + re.search(r"const LEVELS = \[(.*?)\];", SRC["index.html"], re.S).group(1) + "];\n"
    h = _node(lv + "process.stdout.write(JSON.stringify(" + _mod("clave_niveles.js") + ".html(LEVELS)));")
    texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()
    assert texto == ("Nivel en MW, con los colores de MIROVA: Muy bajo, menos de 1 Bajo, 1 a 10 Moderado, 10 a 100 "
                     "Alto, 100 a 1000 Muy alto, 1000 o más")
    assert re.findall(r"var\(--niv-(\w+)-t\)", h) == list(NIVELES)


def test_clave_a_la_vista_en_portada_volcan_y_mosaico():
    idx, mos = SRC["index.html"], SRC["mosaico.html"]
    assert re.search(r'</span></div><div class="clave-niveles" id="clave-niveles"></div><div class="volcano-grid" id="volcano-grid">', idx)
    assert "ClaveNiveles.pintar(document.getElementById(\"clave-niveles\"), LEVELS)" in idx
    assert "ClaveNiveles.nodo(document, LEVELS)" in s184._fuente(idx, "armarEvolucion")
    assert "ClaveNiveles.html(LEVELS)" in mos
    for s in (idx, mos):
        assert s.count('<script src="clave_niveles.js"></script>') == 1 and "ClaveNiveles.avisar(document" in s
    assert "main > .clave-niveles { order: 1;" in (FRONT / "celular_index.css").read_text(encoding="utf-8")


AVISO = """
const C = %s;
const nodos = [];
const mk = t => ({ t, hijos: [], style: {}, textContent: "", append(...x) { this.hijos.push(...x); }, setAttribute() {}, addEventListener(e, f) { this.clic = f; },
  remove() { nodos.splice(nodos.indexOf(this), 1); } });
const doc = { createElement: mk, getElementById: id => nodos.find(n => n.id === id) || null,
  querySelector: () => ({ after: n => nodos.push(n) }), body: { prepend: n => nodos.push(n) } };
const mem = {}, st = { getItem: k => mem[k] || null, setItem: (k, v) => { mem[k] = v; } };
const roto = { getItem() { throw new Error("x"); }, setItem() { throw new Error("x"); } };
const T = s => Date.parse(s), n = () => nodos.length, out = [];
C.avisar(doc, st, T("2027-01-28T02:59:00Z")); out.push(n()); C.avisar(doc, st, T("2027-01-10T00:00:00Z")); out.push(n());
const a = nodos[0]; out.push(a.hijos.map(h => h.textContent).join("|"));
C.avisar(doc, st, T("2027-01-28T03:00:00Z")); out.push(n());
C.avisar(doc, st, T("2027-01-10T00:00:00Z")); nodos[0].hijos.find(h => h.t === "button").clic(); out.push(n());
C.avisar(doc, st, T("2027-01-10T00:00:00Z")); out.push(n());
for (const k of Object.keys(require.cache)) delete require.cache[k];   // otra carga de la página
const D = %s;
D.avisar(doc, roto, T("2027-01-10T00:00:00Z")); out.push(n()); nodos[0].hijos.find(h => h.t === "button").clic();
D.avisar(doc, roto, T("2027-01-10T00:00:00Z")); out.push(n());
process.stdout.write(JSON.stringify(out));
"""


def test_aviso_del_cambio_con_fecha_de_termino():
    o = _node(AVISO % (_mod("clave_niveles.js"), _mod("clave_niveles.js")))
    assert o[:2] == [1, 1], "se ve hasta el 27 de enero en Chile y no se duplica"
    assert "colores de MIROVA" in o[2] and "no cambiaron" in o[2] and "27 de enero" in o[2] and "Entendido" in o[2]
    assert o[3] == 0, "una página abierta lo retira al vencer"
    assert o[4:6] == [0, 0], "con «Entendido» no vuelve"
    assert o[6:] == [1, 0], "sin almacén se ve, y se puede cerrar"


def test_color_y_forma_del_sensor_iguales_en_mosaico_y_volcan(tmp_path):
    pts = [{"t": i + 1, "grupo": g, "y": 2.0, "enCrater": c, "dist": 1.0 if c else 12.0, "sensor": "X"}
           for i, (g, c) in enumerate([("MODIS", True), ("VIIRS750", True), ("VIIRS375", True), ("MODIS", False), ("VIIRS750", False), ("VIIRS375", False)])]
    o = s184._node(tmp_path, """
const f = (m, d) => datasetsEvol(DATOS, m, false, 25, null, d).map(d => [d.label, d.borderColor, d.data.map(x => typeof d.pointStyle === "function" ? d.pointStyle({ raw: x }) : d.pointStyle)]);
console.log(JSON.stringify({ log: f("log", 30), lin: f("lin", 365), dist: f("dist", 30) }));""", pts)
    tg = _node("const T = " + _mod("tarjeta_grafico.js") + ";process.stdout.write(JSON.stringify(T.FAMILIAS.map(f => [f, T.COLOR[f], T.FORMA[f], T.iconoForma(f)])));")
    mosaico = {f.replace(" ", ""): [c, s] for f, c, s, _ in tg}
    assert all('fill="' + c + '"' in ic for _, c, _, ic in tg)
    for modo in ("log", "lin"):
        d = o[modo]
        assert {x[0].replace(" ", "").rstrip("m"): [x[1], x[2][0]] for x in d[:3]} == mosaico, modo
        assert d[3][2] == ["triangle", "circle", "rect"], "fuera del cráter: gris, con la forma de su sensor"
    assert [x[2] for x in o["dist"]] == [["circle"], ["circle"], ["circle"], ["rect"] * 3], "en distancia la forma dice dónde"


def test_los_botones_del_volcan_llevan_la_forma_salvo_en_distancia_y_barras():
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    regla = r'\.vista-grafico:not\(\[data-ventana="barras"\]\):has\(\.evol-por-sensor\) \.vg-filtro\[data-clave="%s"\] \.vg-filtro-color \{ ([^}]*)\}'
    assert "border-radius: 0" in re.search(regla % "VIIRS375", css).group(1)
    assert "clip-path: polygon" in re.search(regla % "MODIS", css).group(1)
    assert 'host.className = "evol" + (evolModo === "dist" ? "" : " evol-por-sensor");' in SRC["index.html"]


def test_muy_bajo_no_lleva_franja_en_las_tarjetas():
    o = _node("const T = " + _mod("tarjeta_grafico.js") + """, llenas = [];
const ctx = { save() {}, restore() {}, set fillStyle(v) { this.f = v; }, fillRect() { llenas.push(this.f); } };
const y = { min: 0, max: 150, getPixelForValue: v => 200 - v };
T.plugin.beforeDatasetsDraw({ ctx, chartArea: { left: 0, right: 10, top: 0, bottom: 200 }, scales: { y } }, null, { pasadas: [] });
process.stdout.write(JSON.stringify(llenas));""")
    assert o == ["rgba(46,204,64,0.12)", "rgba(255,220,0,0.12)", "rgba(255,133,27,0.12)"]
