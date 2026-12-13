"""S221: la nota del piso B en frontend/swir.html dice lo medido contra lo publicado por Layana 2020 y la versión 1.

POR QUÉ: la página es lo que ven la autora del método y el equipo. Hasta S220 la nota sólo decía que el último paso
manual se reemplaza por una regla propia; desde S221 hay una comparación medida contra los casos publicados
(experiments/_s221_piso_b/tabla_publicados_salida.txt) y un arreglo de la banda 10 que deja dos versiones del TIR de
Landsat 8 en el registro. Las cifras de la nota son las de esa salida; si se rehace la comparación, se cambian las dos.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PAGINA = RAIZ / "frontend" / "swir.html"
SALIDA = RAIZ / "experiments" / "_s221_piso_b" / "tabla_publicados_salida.txt"


def _panel_b():
    html = PAGINA.read_text(encoding="utf-8")
    ini = html.index('id="panel-piso-b"')
    return html[ini:html.index("</section>", ini)]


def test_nota_del_piso_b_dice_la_comparacion_con_lo_publicado():
    b = _panel_b()
    assert "Contra lo que publicó la autora" in b
    assert "11 escenas Landsat 8, 19 valores" in b
    assert "da calor donde ella da calor y cero donde da cero" in b
    assert "mediana 0,79 de lo publicado" in b
    assert "entre 0,29 y 1,46 veces" in b


def test_las_cifras_de_la_nota_son_las_de_la_salida_del_script():
    s = SALIDA.read_text(encoding="utf-8")
    assert "prod    swir2: n=7" in s and "mediana=0.79" in s.split("prod    swir2:")[1].splitlines()[0]
    fila_s1 = s.split("prod    swir1:")[1].splitlines()[0]
    razones = [float(x) for x in fila_s1.split("razones=[")[1].split("]")[0].split(",")]
    assert (min(razones), max(razones)) == (0.29, 1.46)
    filas = [l for l in s.splitlines() if l.startswith(("Lascar ", "Villarrica "))]
    assert len(filas) == 19 and len({l.split()[1] + l.split()[0] for l in filas}) == 11


def test_nota_del_piso_b_avisa_la_version_1_del_termico_de_landsat_8():
    b = _panel_b()
    assert "versión 1 del registro" in b
    assert "0,36 W/m²/sr/µm por píxel más baja" in b
