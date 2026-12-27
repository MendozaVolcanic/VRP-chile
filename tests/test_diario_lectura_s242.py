"""S242: revisión por fecha legible y números escritos igual en todo el tablero.

POR QUÉ: en diario.html una pasada de día de decenas de MW dejaba como una línea plana la noche que se compara con MIROVA, y
una línea unía alertas de MIROVA separadas por noches que nadie midió. Además unas páginas escribían 0.31 y otras 0,31. Se fija:
(1) el eje lineal lo pone la noche y ningún sol se pierde: va al borde con su cifra y vuelve a su lugar en logarítmica;
(2) con muchas pasadas de día el sol pasa detrás de las barras, y el nuestro se distingue del de MIROVA;
(3) lo que se lee lleva coma decimal y el CSV sigue con punto;
(4) el eje de la comparación es el de la página del volcán.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import test_tablero_evolucion_como_mirova_s184 as s184

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere node")


def _js(tmp_path, cuerpo, modulo="diario_lectura.js"):
    f = tmp_path / "x.js"
    f.write_text("const D = require(%s);\n" % json.dumps(str(FRONT / modulo)) + cuerpo, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


DS = """
const noche = ys => ({ data: ys.map((y, i) => ({ x: i, y })) });
const sol = (ys, x) => Object.assign({ mirovaDia: true, data: ys.map((y, i) => ({ x: i, y })) }, x);
"""


def test_el_eje_lo_fija_la_noche(tmp_path):
    o = _js(tmp_path, DS + """
const t = ys => D.topeNoche([noche(ys), sol([53])]);
console.log(JSON.stringify([t([0.31]), t([102]), t([0.09, 0.02]), t([8]), t([]) === undefined]));""")
    assert o == [0.4, 150, 0.15, 10, True]


def test_ningun_sol_se_pierde_y_vuelve_a_su_lugar(tmp_path):
    o = _js(tmp_path, DS + """
const ds = [noche([0.3]), sol([53, 0.2])]; const foto = () => ds[1].data.map(p => [p.y, p.real === undefined ? null : p.real]);
D.acotar(ds, 0.4); const a = foto(); D.acotar(ds, 0.4); const b = foto(); D.acotar(ds, 60); const c = foto();
D.acotar(ds, 0.4); D.acotar(ds, null); console.log(JSON.stringify({ a, b, c, d: foto(), n: ds[0].data[0].y }));""")
    assert o["a"] == o["b"] == [[0.4, 53], [0.2, None]]       # repetir no pierde la cifra
    assert o["c"] == o["d"] == [[53, None], [0.2, None]] and o["n"] == 0.3


def test_simbolos_del_dia(tmp_path):
    o = _js(tmp_path, DS + """
const muchos = Array.from({ length: 30 }, () => 5), S = () => "SOL";
const ds = [noche([1]), sol([5]), sol(muchos, { diurnaPropia: true }), sol(muchos)]; D.vestir(ds, () => S); D.vestir(ds, () => S);
const q = (d, raw) => [d.pointStyle({ raw }), d.pointBackgroundColor({ raw })];
console.log(JSON.stringify({ pocos: q(ds[1], { y: 5 }), borde: q(ds[1], { y: 1, real: 5 }), propio: q(ds[2], { y: 5 }), bordePropio: q(ds[2], { y: 1, real: 5 }), mirova: q(ds[3], { y: 5 }),
  orden: [ds[1].order, ds[2].order], intacta: Object.keys(ds[0]) }));""")
    assert o["pocos"][0] == "SOL" and o["borde"][0] == "triangle" and o["borde"][1] != "#ffc400"   # hueco: es de MIROVA
    assert o["bordePropio"] == ["triangle", "#ffc400"]
    assert o["propio"] == ["circle", "#ffc400"] and o["mirova"][0] == "circle" and o["mirova"][1] != "#ffc400"
    assert o["orden"] == [None, 9] and o["intacta"] == ["data"]


def test_cifras_del_borde_sin_encimarse_y_serie_apagada(tmp_path):
    o = _js(tmp_path, DS + """
const ds = [sol([1, 1, 1])]; ds[0].data.forEach((p, i) => { p.real = [3.2, 53, 9.96][i]; }); const T = []; let ver = true;
const ctx = { save() {}, restore() {}, fillText: (t, x) => T.push([t, x]) };
const c = { chartArea: { left: 0, right: 300, top: 0 }, ctx, data: { datasets: ds }, isDatasetVisible: () => ver, getDatasetMeta: () => ({ data: [{ x: 100 }, { x: 110 }, { x: 299 }] }) };
D.plugin.afterDatasetsDraw(c); ver = false; D.plugin.afterDatasetsDraw(c); console.log(JSON.stringify(T));""")
    assert o == [["☀ 53", 110], ["☀ 10,0", 282]]              # el de 3,2 a 10 px del de 53 queda en su globo


def test_diario_cableado():
    src = (FRONT / "diario.html").read_text(encoding="utf-8")
    assert src.index('src="diario_lectura.js"') < src.index("function chartConfig")
    i = src.index("label: `MIROVA ${MIROVA_SENSOR_LABEL[b]}`")
    assert "showLine: false" in src[i:i + 120]                 # sin línea entre noches no medidas
    assert "item.raw.real" in src and "DiarioLectura.acotar(ch.data.datasets, tope)" in src
    t = (FRONT / "diario_lectura.js").read_text(encoding="utf-8")
    assert "\u2014" not in t and "\u2013" not in t


def test_csv_con_punto(tmp_path):
    o = _js(tmp_path, "console.log(JSON.stringify(['0,310', '-1,5', '5,00 *', '26-dic 03:06', 'a 1,2 km', '1,2,3', '7', ''].map(D.numeroCsv)));", "descargas.js")
    assert o == ["0.310", "-1.5", "5.00 *", "26-dic 03:06", "a 1,2 km", "1,2,3", "7", ""]
    assert "numeroCsv(textoCelda(c.innerText))" in (FRONT / "descargas.js").read_text(encoding="utf-8")


SIN_COMA = re.compile(r"\.toFixed\(\w+\)(?!\.replace\(\"\.\", \",\"\))")
# lo que no es texto para leer: coordenadas, un número que sigue siendo número, y horas enteras
EXENTAS = ("lat.toFixed", "CenterLat.toFixed", "parseFloat(cumulative.toFixed", "horas.toFixed(0)")


@pytest.mark.parametrize("pagina", ["index.html", "mosaico.html", "diario.html", "archivo.html", "crater_no_medido.js", "diurno.js"])
def test_lo_que_se_lee_lleva_coma(pagina):
    malas = [f"{i}: {ln.strip()[:120]}" for i, ln in enumerate((FRONT / pagina).read_text(encoding="utf-8").splitlines(), 1)
             if SIN_COMA.search(ln) and not any(x in ln for x in EXENTAS)]
    assert not malas, "\n".join(malas)


def test_control_del_patron_de_coma():
    assert SIN_COMA.search('v.toFixed(2) + " MW"') and not SIN_COMA.search('v.toFixed(2).replace(".", ",") + " MW"')


def test_comparacion_mismo_eje_y_fechas_en_espanol(tmp_path):
    casos = [[], [0.003, 5], [91], [25000]]
    nuestro = s184._node(tmp_path, "console.log(JSON.stringify(DATOS.map(ejeLogEvol)));", casos)
    o = _js(tmp_path, "console.log(JSON.stringify({ e: %s.map(D.ejeLog), f: [D.fechaEje(new Date(2026, 2, 1).getTime()), D.fechaEje(new Date(2026, 11, 9).getTime())] }));" % json.dumps(casos), "comparacion_tiempo.js")
    assert o["e"] == nuestro and o["f"] == ["1 mar", "9 dic"]


def test_energia_del_archivo_con_prefijo(tmp_path):
    src = (FRONT / "archivo.html").read_text(encoding="utf-8")
    f = tmp_path / "e.js"
    f.write_text(s184._fuente(src, "energia") + "\nconsole.log(JSON.stringify([0, 5e12, 3e13, 2.5e9, 1.25e15].map(energia)));", encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert json.loads(r.stdout) == ["0", "5 TJ", "30 TJ", "2,5 GJ", "1,25 PJ"], r.stderr
    assert "toExponential" not in src
