# -*- coding: utf-8 -*-
"""S215 (auditoría S213, A-314): el texto que ve el operador en el tablero no lleva guiones largos (U+2014) ni medios (U+2013).

POR QUÉ. Regla del proyecto, decidida por Nicolás: nada de lo que se muestra o se proyecta lleva esos guiones. La auditoría
S213 contó 45 en la página de Puyehue-Cordón Caulle: el nombre del volcán («Puyehue», guion medio, «Cordón Caulle»,
mientras la vista diaria lo escribía con guion corto), los rangos de la escala («1», guion medio, «10 MW»), el popup del mapa general,
los avisos de MIROVA y, sobre todo, la raya (U+2014) de las celdas vacías. Se reemplazan por coma, dos puntos, punto y
coma o «a» en los rangos, y la celda vacía pasa a «·» (punto medio) en las tres vistas: no dice «sin dato», porque en
varias celdas el vacío significa «no aplica» o «MIROVA no publicó», no un dato perdido. Sólo presentación.

QUÉ FIJA. Ningún texto visible de los .html, .js, .css y .json de frontend/ y sus subcarpetas (texto y atributos del
HTML, líneas de CSS y literales de cadena del JavaScript y del JSON, ya decodificados) tiene U+2014 ni U+2013. Los
comentarios y las expresiones regulares no cuentan: no se muestran (el de kmz_pixeles.js es justamente el que los saca
del nombre del KMZ). Desde S215 (s215-lab) entran también el Laboratorio (frontend/experimental/, al que se llega desde
un botón del tablero: 42 guiones visibles sobre origin/main bedc49569, con la raya de celda vacía también pasada a «·»)
y las hojas .css y el .json sueltos: una raya en un `content:` de CSS llega a la pantalla igual que una de JS.
Desde S217 (decisión 9 del bloque S216) entran también las capas de agua `frontend/agua/*.geojson`: el popup del
mapa toma de sus `properties` la fuente y el volcán (frontend/agua.js), así que una raya escrita por el generador
(scripts/generar_capa_agua.py) llegaría a la pantalla. Hoy tienen 0 (D:/vrp-trabajo/temporales/s217/tablero/
m01_guiones_geojson_salida.txt); la prueba evita que entre una.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si hubiera un guion? Sí: el control sintético mete uno en cada lugar
por donde puede llegar a la pantalla (cadena, plantilla, texto HTML, atributo `title`, CSS, escape `\\u2014`, entidad
`&mdash;`) y exige que el extractor los vea todos, y que no vea los de comentarios ni regex. Sobre origin/main de hoy
(c27e6bb94) esta prueba dio 54 guiones visibles. (2) ¿Y si el extractor muriera en silencio? Se exige que encuentre
cientos de literales en index.html y el texto de cada vista, así que un extractor que devuelve vacío falla.
"""
import importlib.util
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
_spec = importlib.util.spec_from_file_location("_texto_visible_frontend", RAIZ / "tests" / "_texto_visible_frontend.py")
tvf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tvf)

GUION = re.compile("[\u2013\u2014]")


EXTENSIONES = ("*.html", "*.js", "*.css", "*.json", "*.geojson")


def _archivos():
    return sorted(f for ext in EXTENSIONES for f in FRONT.rglob(ext))


def test_la_cobertura_incluye_laboratorio_css_y_json():
    # Si la lista de archivos perdiera una carpeta o una extensión, la prueba de arriba pasaría sin mirarla.
    nombres = {f.relative_to(FRONT).as_posix() for f in _archivos()}
    for esperado in ("index.html", "experimental/index.html", "experimental/serie-detenida.html", "experimental/beyond-mirova.html",
                     "vista_volcan.css", "celular_index.css", "mirova_imgs_index.json",
                     "agua/Calbuco.geojson"):
        assert esperado in nombres, esperado


def test_ningun_guion_largo_ni_medio_en_texto_visible():
    malos = []
    for f in _archivos():
        for ln, t, tipo in tvf.textos(f):
            if GUION.search(t):
                malos.append(f"{f.relative_to(FRONT).as_posix()}:{ln} [{tipo}] {t.strip()[:120]}")
    assert not malos, "guiones largos o medios en texto visible:\n" + "\n".join(malos)


def test_las_tres_vistas_usan_el_mismo_marcador_de_celda_vacia():
    # La raya de celda vacía pasó a «·» en index, diario y mosaico; ninguna usa otro marcador suelto en su lugar.
    for nombre in ("index.html", "diario.html", "mosaico.html", "experimental/serie-detenida.html"):
        lits = [t for _, t, tipo in tvf.textos(FRONT / nombre) if tipo == "js"]
        assert "·" in lits, nombre + ": sin el marcador «·» de celda vacía"
        for otro in ("-", "s/d", "n/d", "N/A", "--"):
            assert otro not in lits, f"{nombre}: marcador de celda vacía distinto: {otro!r}"


def test_el_nombre_de_puyehue_es_el_mismo_en_las_tres_vistas():
    # S221: index.html y mosaico.html toman el nombre de la lista compartida, frontend/volcanes.js
    for nombre in ("volcanes.js", "diario.html", "experimental/serie-detenida.html"):
        assert "Puyehue-Cordón Caulle" in (FRONT / nombre).read_text(encoding="utf-8"), nombre


def test_control_el_extractor_ve_cada_camino_a_la_pantalla(tmp_path):
    js = tmp_path / "x.js"
    js.write_text(
        "// comentario con \u2014 no cuenta\n"
        "/* bloque con \u2013 no cuenta */\n"
        "const r = s.replace(/[\u2013\u2014]/g, '-');\n"            # regex: código, no cuenta
        "const a = 'cadena \u2014 A';\n"                         # 1
        "const b = `plantilla ${x ? \"interna \u2013 B\" : y} \u2013 C`;\n"   # 2 y 3
        "const c = \"escape \\u2014 D\";\n"                 # 4
        "const d = x / 2, e = \"tras división \u2014 E\";\n"     # 5 (el / no abre regex)
        "el.innerHTML = '&mdash; F';\n",                    # 6
        encoding="utf-8")
    vistos = [t for _, t, _ in tvf.textos(js) if GUION.search(t)]
    assert len(vistos) == 6, vistos
    assert not any("no cuenta" in t for t in vistos), vistos
    h = tmp_path / "x.html"
    h.write_text(
        "<!-- comentario \u2014 no cuenta -->\n<title>T \u2014 G</title>\n<p title=\"tooltip \u2013 H\">texto &ndash; I</p>\n"
        "<style>/* \u2014 no cuenta */ .x::after { content: \"\u2014\"; }</style>\n"
        "<script>// \u2014 no cuenta\nconst z = 'J \u2014 z';</script>\n",
        encoding="utf-8")
    vistos = [(tipo, t) for _, t, tipo in tvf.textos(h) if GUION.search(t)]
    assert sorted(tipo for tipo, _ in vistos) == ["css", "html", "html", "js"], vistos
    assert not any("no cuenta" in t for _, t in vistos), vistos
    css = tmp_path / "x.css"
    css.write_text(
        "/* bloque con \u2014 no cuenta */\n"
        ".a::after { content: \"\u2014 K\"; }\n"                 # raya literal en content
        ".b::before { content: \"\\2013  L\"; }\n"             # escape de CSS
        ".c { color: red; }\n",
        encoding="utf-8")
    vistos = [t for _, t, tipo in tvf.textos(css) if tipo == "css" and GUION.search(t)]
    assert len(vistos) == 2 and not any("no cuenta" in t for t in vistos), vistos
    jsn = tmp_path / "x.json"
    jsn.write_text('{"rotulo": "M \u2014 m", "n": "escape \\u2013 N", "k\u2014O": 1, "ok": "sin guion"}\n',
                   encoding="utf-8")
    vistos = [t for _, t, tipo in tvf.textos(jsn) if tipo == "json" and GUION.search(t)]
    assert len(vistos) == 3, vistos
    # S217: una capa de agua se lee como JSON (con sus escapes), no como HTML: el escape `\\u2014` de sus
    # properties cuenta, igual que el carácter suelto.
    geo = tmp_path / "x.geojson"
    geo.write_text('{"type": "FeatureCollection", "properties": {"fuente": "JRC \\u2014 P", "volcan": "Q \u2013 q"}, '
                   '"features": []}\n', encoding="utf-8")
    vistos = [t for _, t, tipo in tvf.textos(geo) if tipo == "json" and GUION.search(t)]
    assert len(vistos) == 2, vistos


def test_control_el_extractor_no_muere_en_silencio():
    idx = tvf.textos(FRONT / "index.html")
    assert sum(1 for *_, tipo in idx if tipo == "js") > 1000, "extractor de JS casi vacío en index.html"
    for nombre, frase in (("index.html", "Ordenar volcanes"), ("diario.html", "Revisión por fecha"),   # S225: la sección se renombró
                          ("mosaico.html", "Mosaico panorámico")):
        assert any(frase in t for _, t, _ in tvf.textos(FRONT / nombre)), nombre
