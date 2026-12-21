# -*- coding: utf-8 -*-
"""S216 (SWIR-P): página aparte de la capa SWIR diurna (`frontend/swir.html` + `frontend/swir.js`).

POR QUÉ. Tarea del 2026-12-09: tener en la misma plataforma la capa SWIR de 20 a 30 m (Sentinel-2 y Landsat
8/9) en dos pisos: piso A, réplica de la capa OLI/MSI de MIROVA (Massimetti et al. 2020), y piso B, experimental
(Layana et al. 2020), rotulado «No es MIROVA». La vista principal (`index.html`, `diario.html`, `mosaico.html`) es la
réplica de MIROVA: quien la mira no puede confundir una capa experimental con MIROVA. Estas pruebas vigilan:

1. Separación: ninguna de las tres vistas principales lee la capa. Se recorren todos los JS que cargan, de forma
   transitiva (`<script ... src=...>` con cualquier comilla y orden de atributos, y todo literal `*.js` dentro de un JS
   o de un `<script>` en línea, que es como se inyecta otro JS), y en ellos no puede aparecer «swir» como palabra. Lo
   único permitido en las páginas es un enlace a `swir.html` en `index.html`. Una construcción por partes
   («"sw" + "ir"») no se puede ver por texto: queda fuera de esta guarda (verificador de #1264, H4).
2. Rótulos: arriba y en cada panel, visibles (sin `hidden` ni `display:none`), con DOI; el enlace de la vista
   principal se lee entero en celular.
3. La página consume sólo la salida publicada del visor de Chillán y su propia carpeta `data/swir/`.
4. El ejemplo de `tests/fixtures/swir/` cumple el esquema `swir-escenas-v1` del contrato (DISENO.md §4 de S216).
5. Con node: la decisión «sin dato», «cero», «cero que no descarta calor» y «alerta» (A7) y que el gráfico y las tablas
   la usen; el escape del HTML; el resumen de Chillán.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

import _texto_visible_frontend as tvf

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
PAGINA = FRONT / "swir.html"
JS = FRONT / "swir.js"
FIXTURE = RAIZ / "tests" / "fixtures" / "swir" / "Lascar" / "escenas.json"

ROT_A = ("Réplica del algoritmo SWIR de MIROVA (Massimetti et al. 2020). De día, 20 a 30 m. "
         "No es el VRP en MW de la vista principal")
ROT_B = "Experimental, no es MIROVA (método de Layana et al. 2020, adaptado a proceso automático)"
ROT_CH = "Proyecto hermano con método propio, no es MIROVA"
ROT_ENLACE = "Capa SWIR 20 a 30 m (día). No es el VRP de MIROVA"
DOI_A = "10.3390/rs12050820"
DOI_B = "10.3390/rs12101589"
URL_CHILLAN = "https://mendozavolcanic.github.io/Chillan-Landsat-Termico/"

VISTAS = ("index.html", "diario.html", "mosaico.html", "comparacion.html")  # S217: verificador de conjunto, H4
# Lecturas de la capa en una página (HTML). Frontera de palabra (A92): «myswir/» no, «data/swir/» y «'swir/'» sí.
LECTURA_SWIR = [
    re.compile(r"\bdata/swir\b"),
    re.compile(r"\bswir/"),
    re.compile(r"""["'`]swir["'`]"""),
    re.compile(r"\bswir\.js\b"),
    re.compile(r"\bescenas\.json\b"),
]
# «swir» como palabra (letras y dígitos alrededor no; «/», «.», «_», comillas sí).
PALABRA_SWIR = re.compile(r"(?i)(?<![a-z0-9])swir(?![a-z0-9])")
SCRIPT_SRC = re.compile(r"""<script\b[^>]*?\bsrc\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))""", re.I)
SCRIPT_EN_LINEA = re.compile(r"<script\b(?![^>]*\bsrc\s*=)[^>]*>(.*?)</script>", re.I | re.S)
LITERAL_JS = re.compile(r"""["'`]([^"'`\s]+?\.m?js)(?:\?[^"'`]*)?["'`]""")

# Vocabulario final de piso_b.advertencias de swir/detector_piso_b.py (#1261, cabeza c797263d7).
ADVERTENCIAS_PISO_B = {"sin_candidatos_piso_a", "candidatos_sin_dato", "candidatos_bajo_nube", "sin_fondo",
                       "sin_mascara_nube", "nube", "saturado", "reflejo_posible", "reflejo_posible_planck",
                       "descartado_planck", "sin_radiancia", "tir_sin_k1_k2"}

TIER_A = ["Lascar", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue",
          "Llaima", "Villarrica", "PuyehueCordonCaulle", "Chaiten"]


def _lee(p):
    return p.read_text(encoding="utf-8")


def _local(src):
    s = src.strip()
    return not re.match(r"(?i)^(https?:)?//", s) and not s.startswith("data:")


def _norm(src):
    return src.split("?")[0].split("#")[0].lstrip("./")


def cargados(front, pagina):
    """JS locales que carga una página, transitivo. Devuelve (existentes, faltantes)."""
    html = _lee(front / pagina)
    cola = [_norm(next(g for g in m.groups() if g)) for m in SCRIPT_SRC.finditer(html)]
    for bloque in SCRIPT_EN_LINEA.findall(html):
        cola += [_norm(x) for x in LITERAL_JS.findall(bloque) if _local(x)]
    cola = [c for c in cola if _local(c)]
    vistos, faltan = [], []
    while cola:
        c = cola.pop(0)
        if c in vistos or c in faltan:
            continue
        f = front / c
        if not f.is_file():
            faltan.append(c)
            continue
        vistos.append(c)
        cola += [_norm(x) for x in LITERAL_JS.findall(_lee(f)) if _local(x)]
    return vistos, faltan


def problemas_separacion(front):
    malos = []
    for pagina in VISTAS:
        html = _lee(front / pagina)
        sin_enlace = re.sub(r'<a href="swir\.html"[^>]*>[^<]*</a>', "", html)
        malos += [(pagina, m) for m in (x.group(0) for pat in LECTURA_SWIR for x in pat.finditer(sin_enlace))]
        for bloque in SCRIPT_EN_LINEA.findall(html):
            malos += [(pagina + " <script>", m.group(0)) for m in PALABRA_SWIR.finditer(bloque)]
        existentes, faltan = cargados(front, pagina)
        malos += [(pagina, "carga " + c) for c in faltan if PALABRA_SWIR.search(c)]
        for c in existentes:
            malos += [(f"{pagina} -> {c}", m.group(0)) for m in PALABRA_SWIR.finditer(_lee(front / c))]
    return malos


# ------------------------------------------------------------------------------------------------ 1. separación
def test_las_vistas_principales_no_leen_la_capa_swir():
    for pagina in VISTAS:
        existentes, _ = cargados(FRONT, pagina)
        # S217: comparacion.html carga 2 JS (las otras, 8 o más); el control pide al menos los que carga hoy cada una.
        minimo = 2 if pagina == "comparacion.html" else 5
        assert len(existentes) >= minimo, f"control: no se encontraron los JS que carga {pagina}"
    assert not problemas_separacion(FRONT)


def test_solo_index_enlaza_la_pagina_y_con_su_rotulo():
    html = _lee(FRONT / "index.html")
    assert re.findall(r'<a href="swir\.html"[^>]*>([^<]*)</a>', html) == [ROT_ENLACE]
    assert len(re.findall(r"swir\.html", html)) == 1, "un solo enlace a la página, también con parámetros"
    for pagina in ("diario.html", "mosaico.html"):
        assert "swir.html" not in _lee(FRONT / pagina), pagina


@pytest.mark.parametrize("variante", [
    '<script defer src="otro.js"></script>',
    "<script src='otro.js'></script>",
    "<script type=module src=otro.js></script>",
    '<script src="base.js"></script>',
    '<script>const s = document.createElement("script"); s.src = "otro.js";</script>',
    '<script>fetch("dat" + "a/swir/x.json")</script>',
    '<script type="module">import("./otro.mjs");</script>',
])
def test_control_la_guarda_ve_cada_forma_de_cargar_la_capa(tmp_path, variante):
    for nombre in VISTAS:
        (tmp_path / nombre).write_text("<html>" + "".join(f'<script src="j{i}.js"></script>' for i in range(5))
                                       + "</html>", encoding="utf-8")
    for i in range(5):
        (tmp_path / f"j{i}.js").write_text("// limpio\n", encoding="utf-8")
    for malo in ("otro.js", "otro.mjs"):
        (tmp_path / malo).write_text('fetch("data/" + "swir/" + "Lascar/escenas.json");\n', encoding="utf-8")
    (tmp_path / "base.js").write_text('const s = document.createElement("script"); s.src = "./otro.js";\n',
                                      encoding="utf-8")
    assert not problemas_separacion(tmp_path), "control: el mini frontend limpio da problemas"
    (tmp_path / "diario.html").write_text("<html>" + variante + "</html>", encoding="utf-8")
    assert problemas_separacion(tmp_path), variante


def test_control_el_enlace_y_la_prosa_no_son_lecturas(tmp_path):
    for nombre in VISTAS:
        (tmp_path / nombre).write_text('<html><a href="swir.html" id="link-swir">Capa SWIR</a>'
                                       "<p>banda SWIR de MODIS</p></html>", encoding="utf-8")
    assert not problemas_separacion(tmp_path)
    assert not PALABRA_SWIR.search("const myswir2 = swirl;")
    assert PALABRA_SWIR.search("x = 'SWIR'") and PALABRA_SWIR.search("data/swir/") and PALABRA_SWIR.search("swir_1")


def test_la_pagina_swir_no_usa_la_logica_de_vrp_ni_otros_origenes():
    for f in (PAGINA, JS):
        t = _lee(f)
        for prohibido in ("mirovaEqVrp", "data/mirova_equivalent", "vrpTablero"):
            assert prohibido not in t, f"{f.name} usa {prohibido}"
    html = _lee(PAGINA)
    assert [next(g for g in m.groups() if g) for m in SCRIPT_SRC.finditer(html)] == ["swir.js"]
    assert not re.search(r"<link\b", html, re.I), "la página no carga hojas externas"
    js = _lee(JS)
    fetchs = sorted(m.strip() for m in re.findall(r"\bfetch\(\s*([^,)]+)", js))
    assert fetchs == sorted(['`data/swir/${v.nombre}/escenas.json`', 'URL_CHILLAN + "datos.json"']), fetchs
    assert f'const URL_CHILLAN = "{URL_CHILLAN}";' in js


# ------------------------------------------------------------------------------------------------ 2. rótulos
def _texto_visible(f):
    return [t for _, t, tipo in tvf.textos(f) if tipo in ("html", "js")]


def _panel(html, ident):
    ini = html.index(f'id="{ident}"')
    return html[ini:html.index("</section>", ini)]


def test_la_pagina_tiene_los_tres_rotulos_arriba_y_en_cada_panel():
    html = _lee(PAGINA)
    visibles = " \n ".join(_texto_visible(PAGINA))
    for rot in (ROT_A, ROT_B, ROT_CH):
        assert visibles.count(rot) >= 2, f"rótulo ausente o sólo una vez (arriba y en su panel): {rot}"
    cab = html[:html.index('id="panel-piso-a"')]
    for rot in (ROT_A, ROT_B, ROT_CH):
        assert rot in cab, f"rótulo no está arriba: {rot}"
    for ident, rot in (("panel-piso-a", ROT_A), ("panel-piso-b", ROT_B), ("panel-chillan", ROT_CH)):
        assert rot in _panel(html, ident), f"{ident} no repite su rótulo"


def test_los_rotulos_no_estan_ocultos():
    html = _lee(PAGINA)
    for m in re.finditer(r'<div class="(?:rotulo|panel-rotulo)[^"]*"([^>]*)>', html):
        assert not re.search(r"\bhidden\b|display\s*:\s*none|visibility\s*:\s*hidden", m.group(1)), m.group(0)
    css = html[html.index("<style>"):html.index("</style>")]
    for regla in re.findall(r"([^{}]*\b(?:rotulo|rotulos|panel-rotulo|rot-[a-z]+)\b[^{}]*)\{([^}]*)\}", css):
        assert not re.search(r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?![.\d])", regla[1]), regla


def test_la_pagina_cita_los_dos_papers_con_doi():
    html = _lee(PAGINA)
    for doi in (DOI_A, DOI_B):
        assert f"https://doi.org/{doi}" in html, doi


def test_nota_del_piso_a_cuenta_pixeles_y_dice_que_su_validacion_esta_pendiente():
    a = _panel(_lee(PAGINA), "panel-piso-a")
    assert "No es una potencia: es un número de píxeles." in a
    # S217 (verificador de conjunto, H3): la comparación con MOUNTS ya se midió; la de MIROVA sigue pendiente.
    assert "Comparación contra MOUNTS" in a and "56 con el mismo número de píxeles" in a
    assert "menos píxeles que MOUNTS" in a
    assert "La comparación contra la capa OLI/MSI de MIROVA sigue pendiente" in a
    assert "no leas estas cuentas como las que publica MIROVA" in a
    assert "Sentinel-2 (20 m) y Landsat (30 m)" in a


def test_piso_b_dice_que_es_una_suma_y_que_no_se_compara_entre_sensores():
    b = _panel(_lee(PAGINA), "panel-piso-b")
    assert "suma de la radiancia térmica de los píxeles calientes" in b
    assert "no se comparan entre Sentinel-2 (20 m) y Landsat (30 m)" in b
    js = _lee(JS)
    assert '"Suma de radiancia térmica SWIR (W/m²/sr/µm)"' in js
    assert "<th>SWIR1: suma (W/m²/sr/µm)</th><th>SWIR2: suma (W/m²/sr/µm)</th>" in js


def test_la_pagina_no_tiene_guiones_largos_ni_voseo():
    voseo = ("mirá", "tocá", "elegí", "fijate", "probá", "podés", "tenés", "querés", "sabés", "hacés", "ponés", "decís",
             "andá", "vení", "usá", "revisá", "vos", "sos")
    for f in (PAGINA, JS):
        for t in _texto_visible(f):
            assert "\u2014" not in t and "\u2013" not in t, f"{f.name}: guion largo o medio en {t!r}"
            for v in voseo:
                assert not re.search(rf"(?<!\w){v}(?!\w)", t, re.I), f"{f.name}: voseo «{v}» en {t!r}"


def test_la_pagina_avisa_sin_escenas_y_datos_de_prueba():
    js = _lee(JS)
    assert "Sin escenas procesadas todavía" in js
    assert re.search(r'id="aviso-prueba"[^>]*hidden[^>]*>DATOS DE PRUEBA', _lee(PAGINA))
    # Una sola asignación que lo enciende, la de la función pura (y la que lo apaga al cambiar de volcán).
    assert sorted(re.findall(r'\$\("aviso-prueba"\)\.hidden = ([^;]+);', js)) == ["!esDePrueba(doc)", "true"]


def test_el_enlace_de_index_se_lee_entero_en_celular():
    """Verificador de #1264, H1: en celular los enlaces de la cabecera son `nowrap` + `overflow: hidden` en dos
    columnas de seis, y el rótulo se cortaba en «No es el». El enlace va solo en su fila, al final, y puede partirse."""
    css = _lee(FRONT / "celular_index.css")
    ini = css.index("@media (max-width: 600px)")
    bloque = css[ini:]
    m = re.search(r"\.header-right > #link-swir \{([^}]*)\}", bloque)
    assert m, "falta la regla del enlace SWIR en celular"
    regla = m.group(1)
    assert re.search(r"grid-column:\s*1\s*/\s*-1", regla)
    assert re.search(r"white-space:\s*normal", regla)
    assert re.search(r"order:\s*1\b", regla)
    assert 'id="link-swir"' in _lee(FRONT / "index.html")


# ------------------------------------------------------------------------------------------------ 3. Chillán
def test_chillan_se_lee_de_la_salida_publicada_y_nunca_de_disco():
    for f in (PAGINA, JS):
        t = _lee(f)
        assert not re.search(r"\b[A-Za-z]:[\\/]", t), f"{f.name} tiene una ruta de disco de Windows"
        for prohibido in ("file:", "OneDrive", "Automatizacion web", "Escritorio", "/Users/", "D:/vrp"):
            assert prohibido not in t, f"{f.name} nombra {prohibido}"
    assert URL_CHILLAN in _lee(PAGINA)


# ------------------------------------------------------------------------------------------------ 4. esquema
def _es_fecha_z(s):
    return isinstance(s, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", s) is not None


def validar_escenas(doc):
    """Validación simple del esquema `swir-escenas-v1` (DISENO.md §4 de S216). Devuelve la lista de problemas."""
    p = []
    if doc.get("esquema") != "swir-escenas-v1":
        p.append("esquema")
    if doc.get("volcan") not in TIER_A:
        p.append("volcan")
    if not _es_fecha_z(doc.get("generado_utc")):
        p.append("generado_utc")
    if "prueba" in doc and doc["prueba"] is not True:
        p.append("prueba sólo puede ser true (y sólo en ejemplos)")
    esc = doc.get("escenas")
    if not isinstance(esc, list):
        return p + ["escenas"]
    ids = [e.get("id_escena") for e in esc]
    if len(set(ids)) != len(ids):
        p.append("id_escena repetido")
    fechas = [e.get("fecha_utc") for e in esc]
    if fechas != sorted(fechas):
        p.append("escenas sin ordenar por fecha_utc")
    for e in esc:
        i = e.get("id_escena")
        for k in ("id_escena", "plataforma", "sensor", "fuente", "nivel", "fecha_utc", "pixel_m", "caja",
                  "calidad", "piso_a", "piso_b", "error"):
            if k not in e:
                p.append(f"{i}: falta {k}")
        if e.get("plataforma") not in ("Sentinel-2A", "Sentinel-2B", "Sentinel-2C", "Landsat-8", "Landsat-9"):
            p.append(f"{i}: plataforma")
        if e.get("sensor") not in ("MSI", "OLI"):
            p.append(f"{i}: sensor")
        if not _es_fecha_z(e.get("fecha_utc")):
            p.append(f"{i}: fecha_utc")
        if e.get("pixel_m") not in (20, 30):
            p.append(f"{i}: pixel_m")
        a = e.get("piso_a")
        if a is None:
            if not (isinstance(e.get("error"), str) and e["error"]):
                p.append(f"{i}: piso_a null sin error que diga por qué")
        else:
            n = a.get("n_pix_alerta")
            if not (isinstance(n, int) and n >= 0):
                p.append(f"{i}: n_pix_alerta")
            pix = a.get("pixeles", [])
            if len(pix) > 200:
                p.append(f"{i}: más de 200 pixeles")
            tis = [x[2] for x in pix]
            if tis != sorted(tis, reverse=True):
                p.append(f"{i}: pixeles sin ordenar por TI")
            if any(len(x) != 4 or x[3] not in ("alfa", "beta", "s", "gamma") for x in pix):
                p.append(f"{i}: pixel sin [lat, lon, ti, etiqueta alfa|beta|s|gamma]")
        b = e.get("piso_b")
        if b is not None:
            if b.get("experimental") is not True or b.get("rotulo") != "No es MIROVA":
                p.append(f"{i}: piso_b sin rótulo experimental")
            if e.get("sensor") == "MSI" and b.get("tir") is not None:
                p.append(f"{i}: piso_b.tir en Sentinel-2")
            n_d = b.get("n_pix_dudosos_planck", "falta")
            if not (n_d is None or (isinstance(n_d, int) and n_d >= 0)):
                p.append(f"{i}: piso_b.n_pix_dudosos_planck")
            if not set(b.get("advertencias", [])) <= ADVERTENCIAS_PISO_B:
                p.append(f"{i}: advertencia fuera del vocabulario de #1261")
    return p


def test_el_ejemplo_cumple_el_esquema_del_contrato():
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert validar_escenas(doc) == []
    estados = {("nulo" if e["piso_a"] is None else ("cero" if e["piso_a"]["n_pix_alerta"] == 0 else "alerta"))
               for e in doc["escenas"]}
    assert estados == {"nulo", "cero", "alerta"}, "el ejemplo cubre sin dato, cero y alerta"
    etiquetas = {p[3] for e in doc["escenas"] if e["piso_a"] for p in e["piso_a"]["pixeles"]}
    assert etiquetas == {"alfa", "beta", "s", "gamma"}


def test_el_ejemplo_se_declara_de_prueba():
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert doc.get("prueba") is True
    assert all(e["id_escena"].startswith("PRUEBA_") for e in doc["escenas"])


def test_control_el_validador_ve_un_esquema_roto():
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    doc["escenas"][3]["error"] = None          # piso_a null sin error
    doc["escenas"][0]["piso_a"]["pixeles"].reverse()
    doc["escenas"].append(dict(doc["escenas"][0]))
    p = validar_escenas(doc)
    assert any("sin error" in x for x in p) and any("TI" in x for x in p) and "id_escena repetido" in p, p


def test_los_volcanes_de_la_pagina_son_los_tier_a_de_volcanoes_yaml():
    vs = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]
    tier_a = {v["name"] for v in vs if v.get("radius_km") == 25}
    assert tier_a == set(TIER_A)
    js = _lee(JS)
    ini = js.index("const VOLCANES_SWIR = [")
    bloque = js[ini:js.index("];", ini)]
    assert set(re.findall(r'nombre:\s*"([A-Za-z]+)"', bloque)) == tier_a
    for v in vs:
        if v["name"] in tier_a:
            m = re.search(rf'nombre:\s*"{v["name"]}"[^}}]*lat:\s*(-?[\d.]+),\s*lon:\s*(-?[\d.]+)', bloque)
            assert m and float(m.group(1)) == v["lat"] and float(m.group(2)) == v["lon"], v["name"]


# ------------------------------------------------------------------------------------------------ 5. lógica JS
def _node(cuerpo):
    js = JS.as_posix()
    fx = FIXTURE.as_posix()
    prog = (f"const S = require({json.dumps(js)});\n"
            f"const D = JSON.parse(require('fs').readFileSync({json.dumps(fx)}, 'utf8'));\n{cuerpo}")
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


@NODE
def test_marca_del_piso_a_sin_dato_cero_y_cero_que_no_descarta_calor():
    out = _node("""const extra = [{piso_a: {n_pix_alerta: null}, error: null}, {piso_a: {n_pix_alerta: 3}, error: "x"},
  {error: null}, {piso_a: {n_pix_alerta: 0}, error: "", calidad: {pix_total: 10, pix_validos: 10, frac_nube_caja: 0}},
  {piso_a: {n_pix_alerta: 0}, error: null, calidad: {pix_total: 10, pix_validos: 8, frac_nube_caja: 0}},
  {piso_a: {n_pix_alerta: 0}, error: null, calidad: null}];
process.stdout.write(JSON.stringify([...D.escenas, ...extra].map(e => { const m = S.marcaPisoA(e); return [m.tipo, m.valor, m.texto]; })));""")
    assert out == [
        ["alerta", 9, "9"], ["alerta", 5, "5"], ["cero", 0, "0"], ["sin_dato", None, "sin dato"],
        ["cero_dudoso", 0, "0 (nube 62 %)"],
        ["sin_dato", None, "sin dato"], ["sin_dato", None, "sin dato"], ["sin_dato", None, "sin dato"],
        ["cero", 0, "0"], ["cero_dudoso", 0, "0 (dato en 80 % de la caja)"],
        ["cero_dudoso", 0, "0 (sin máscara de nube)"]]


@NODE
def test_marca_del_piso_b_sin_fondo_o_sin_radiancia_es_sin_dato():
    out = _node("""const limpia = {pix_total: 10, pix_validos: 10, frac_nube_caja: 0};
const b = (x, adv, cal, dud) => ({error: null, calidad: cal === undefined ? limpia : cal,
  piso_b: {swir1: x, advertencias: adv || [], n_pix_dudosos_planck: dud === undefined ? 0 : dud}});
const casos = [{error: null, piso_b: null}, b(null, ["sin_radiancia"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: null}, ["sin_fondo"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, ["sin_candidatos_piso_a"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, ["nube"]),
  b({n_pix: 6, radiancia_w_m2_sr_um: 40.1, mu: 1.0}, []),
  b({n_pix: 6, radiancia_w_m2_sr_um: 40.1, mu: 1.0}, ["saturado"]),
  {error: "falló", piso_b: {swir1: {n_pix: 6, radiancia_w_m2_sr_um: 40.1, mu: 1.0}, advertencias: []}},
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, ["sin_mascara_nube"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, [], {pix_total: 10, pix_validos: 8, frac_nube_caja: 0}),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, [], {pix_total: 10, pix_validos: 10, frac_nube_caja: null}),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, [], null),
  b({n_pix: null, radiancia_w_m2_sr_um: null, mu: null}, ["sin_fondo"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: null, mu: 1.2}, []),
  b({n_pix: 4, radiancia_w_m2_sr_um: null, mu: 1.2}, []),
  // Vocabulario de #1261 (cabeza 471bd3122): sin candidatos el fondo no hace falta (mu null y aun así cero medido);
  // candidatos bajo nube o sin dato: el cero no descarta calor y la suma es cota inferior; descartado_planck
  // (descarte encendido) puede quitar calor real: cota inferior; reflejo_posible_planck: medida dudosa con su cuenta.
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: null}, ["sin_candidatos_piso_a"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, ["candidatos_bajo_nube", "nube"]),
  b({n_pix: 3, radiancia_w_m2_sr_um: 20, mu: 1.0}, ["candidatos_bajo_nube"]),
  b({n_pix: 3, radiancia_w_m2_sr_um: 20, mu: 1.0}, ["descartado_planck"]),
  b({n_pix: 3, radiancia_w_m2_sr_um: 20, mu: 1.0}, ["candidatos_bajo_nube", "saturado"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, ["descartado_planck"]),
  b({n_pix: 3, radiancia_w_m2_sr_um: 20, mu: 1.0}, ["candidatos_sin_dato"]),
  b({n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, ["candidatos_sin_dato"]),
  b({n_pix: 6, radiancia_w_m2_sr_um: 40.1, mu: 1.0}, ["reflejo_posible_planck"], undefined, 2),
  b({n_pix: 6, radiancia_w_m2_sr_um: 40.1, mu: 1.0}, ["reflejo_posible_planck", "saturado"], undefined, 6),
  b({n_pix: 6, radiancia_w_m2_sr_um: 40.1, mu: 1.0}, ["reflejo_posible_planck"], undefined, null)];
process.stdout.write(JSON.stringify([...casos.map(e => S.marcaBandaB(e, "swir1")), ...D.escenas.map(e => S.marcaBandaB(e, "tir"))]
  .map(m => [m.tipo, m.texto])));""")
    assert out == [
        ["sin_dato", "sin dato"], ["sin_dato", "sin dato"], ["sin_dato", "sin dato"],
        ["cero", "0 (sin píxeles)"], ["cero_dudoso", "0 (sin píxeles; con nube en la caja)"],
        ["medido", "40.1"], ["medido", "≥ 40.1 (saturado)"], ["sin_dato", "sin dato"],
        # Un cero del piso B es dudoso por los mismos motivos que el del piso A (re-verificación de #1264, F1).
        ["cero_dudoso", "0 (sin píxeles; sin máscara de nube)"],
        ["cero_dudoso", "0 (sin píxeles; dato en 80 % de la caja)"],
        ["cero_dudoso", "0 (sin píxeles; sin máscara de nube)"],
        ["cero_dudoso", "0 (sin píxeles; sin máscara de nube)"],
        # «No se pudo medir» con valores null (#1261): sin dato, nunca cero.
        ["sin_dato", "sin dato"], ["sin_dato", "sin dato"], ["sin_dato", "sin dato"],
        ["cero", "0 (sin píxeles)"], ["cero_dudoso", "0 (sin píxeles; candidatos bajo nube)"],
        ["medido", "≥ 20 (candidatos bajo nube)"], ["medido", "≥ 20 (descartados por Planck)"],
        ["medido", "≥ 20 (saturado; candidatos bajo nube)"], ["cero_dudoso", "0 (sin píxeles; descartados por Planck)"],
        ["medido", "≥ 20 (candidatos sin dato)"], ["cero_dudoso", "0 (sin píxeles; candidatos sin dato)"],
        ["medido_dudoso", "40.1 (2 píxeles con posible reflejo)"],
        ["medido_dudoso", "≥ 40.1 (saturado; 6 píxeles con posible reflejo)"],
        ["medido_dudoso", "40.1 (píxeles con posible reflejo)"],
        # tir en el ejemplo: S2 no tiene térmico; Landsat-9 medido con candidatos bajo nube; Landsat-8 sin fondo.
        ["no_aplica", "· (Sentinel-2 no tiene térmico)"],
        ["medido", "≥ 12.4 (candidatos sin dato; candidatos bajo nube)"],
        ["no_aplica", "· (Sentinel-2 no tiene térmico)"], ["no_aplica", "· (Sentinel-2 no tiene térmico)"],
        ["sin_dato", "sin dato"]]


@NODE
def test_cada_advertencia_del_piso_b_tiene_efecto_declarado():
    out = _node("process.stdout.write(JSON.stringify(S.ADVERTENCIAS_B));")
    # Vocabulario final de #1261 (cabeza c797263d7, detector_piso_b.py puntos 2, 14 y 16).
    assert {k: v["efecto"] for k, v in out.items()} == {
        "sin_candidatos_piso_a": "cero",          # se midió y no había candidatos: cero medido
        "sin_fondo": "sin_dato",                  # sin fondo no hay umbral: no se pudo medir
        "sin_radiancia": "sin_dato",              # la escena no trae radiancia: no se midió
        "saturado": "cota_inferior",              # radiancia saturada: la suma es un mínimo
        "candidatos_sin_dato": "cota_inferior",   # candidatos fuera del dato: se mide el resto (todos: null)
        "candidatos_bajo_nube": "cota_inferior",  # candidatos excluidos bajo nube: suma mínima, cero no descarta
        "nube": "dudoso",                         # nube en la caja: un cero no descarta calor bajo ella
        "sin_mascara_nube": "dudoso",             # sin máscara no se sabe si hay nube: ídem
        "descartado_planck": "cota_inferior",     # descarte encendido: puede quitar calor real (punto 14)
        "reflejo_posible_planck": "medida_dudosa",  # marcados y medidos: la suma puede incluir reflejo
        "reflejo_posible": "aviso",               # puede ser reflejo: se explica al lado
        "tir_sin_k1_k2": "aviso",                 # sin temperatura ni flujo; la radiancia sí se midió
    }
    assert all(v["texto"] for v in out.values())
    assert "solo_swir1" not in _lee(JS)


def _clases_svg(svg):
    return {int(i): c for c, i in re.findall(r'<g class="marca ([a-z_]+)" data-i="(\d+)"', svg)}


@NODE
def test_el_grafico_del_piso_a_dibuja_lo_que_dice_la_marca():
    svg = _node("""const it = D.escenas.map((e, i) => ({e, i}));
process.stdout.write(JSON.stringify(S.svgPalitos(it, [S.SERIE_A], "x")));""")
    assert _clases_svg(svg) == {0: "alerta", 1: "alerta", 2: "cero", 3: "sin_dato", 4: "cero_dudoso"}
    grupos = dict(re.findall(r'<g class="marca [a-z_]+" data-i="(\d+)">(.*?)</g>', svg))
    assert "<path" in grupos["3"] and "<line" not in grupos["3"] and "<circle" not in grupos["3"]
    assert "<circle" in grupos["2"] and "stroke-dasharray" not in grupos["2"]
    assert "<circle" in grupos["4"] and "stroke-dasharray" in grupos["4"]
    assert "<line" in grupos["0"]


@NODE
def test_el_grafico_del_piso_b_no_dibuja_cero_donde_no_midio():
    svg = _node("""const it = D.escenas.map((e, i) => ({e, i}));
process.stdout.write(JSON.stringify(S.svgPalitos(it, S.SERIES_B, "x")));""")
    tipos = re.findall(r'<g class="marca ([a-z_]+)" data-i="(\d+)"', svg)
    assert ("sin_dato", "4") in tipos and ("cero", "4") not in tipos and ("cero_dudoso", "4") not in tipos
    assert ("cero", "2") in tipos and ("medido_dudoso", "0") in tipos and ("medido", "1") in tipos
    dudosos = re.findall(r'<g class="marca medido_dudoso" data-i="0">(.*?)</g>', svg)
    assert len(dudosos) == 2 and all("<line" in g and "stroke-dasharray" in g for g in dudosos)


@NODE
def test_las_tablas_usan_la_marca_y_escapan_el_html():
    out = _node("""const it = D.escenas.map((e, i) => ({e, i}));
const mal = JSON.parse(JSON.stringify(D.escenas[0])); mal.plataforma = '<img src=x onerror=1>'; mal.error = '<b>x</b>';
mal.piso_b.advertencias = ['<i>z</i>'];
process.stdout.write(JSON.stringify([S.filasTablaA(it, 1), S.filasTablaB(it), S.filasTablaA([{e: mal, i: 0}], null),
  S.filasTablaB([{e: mal, i: 0}])]));""")
    ta, tb, mala, malb = out
    filas = dict(re.findall(r'<tr data-i="(\d+)" class="fila ([a-z_]+)', ta))
    assert filas == {"0": "alerta", "1": "alerta", "2": "cero", "3": "sin_dato", "4": "cero_dudoso"}
    celdas = {i: re.findall(r"<td[^>]*>(.*?)</td>", f) for i, f in re.findall(r'<tr data-i="(\d+)"[^>]*>(.*?)</tr>', ta)}
    assert celdas["3"][5] == "sin dato" and celdas["2"][5] == "0" and celdas["4"][5] == "0 (nube 62 %)"
    assert 'class="fila alerta seleccionada"' in ta
    # dist_crater_km lo calcula swir/correr.py contra el centro de la caja (H8): el lat, lon de volcanoes.yaml, salvo
    # Cordón Caulle desde S220, que usa el vent (cráter de 2011; swir/volcanes_swir.yaml, centro: vent).
    assert ("<th>Dist. al centro de la caja (punto del catálogo; en Cordón Caulle, desde el cambio de caja, cráter de 2011) (km)</th>"
            in ta)
    filas_b = [f for f in re.findall(r"<tr>(.*?)</tr>", tb) if "<td" in f]
    assert len(filas_b) == 5
    # Cada celda de cada banda, exacta (re-verificación de #1264, F3: el texto de la advertencia no basta).
    celdas_b = {}
    for f in filas_b:
        c = re.findall(r"<td[^>]*>(.*?)</td>", f)
        celdas_b[c[0]] = c[2:5]
    assert celdas_b == {
        "2026-12-02 14:31 UTC": ["sin dato", "sin dato", "sin dato"],
        "2026-11-28 14:37 UTC": ["sin dato", "sin dato", "· (Sentinel-2 no tiene térmico)"],
        "2026-11-26 14:37 UTC": ["0 (sin píxeles)", "0 (sin píxeles)", "· (Sentinel-2 no tiene térmico)"],
        "2026-11-24 14:31 UTC": ["≥ 61.2 (candidatos sin dato; candidatos bajo nube)",
                                 "≥ 80.5 (candidatos sin dato; candidatos bajo nube)",
                                 "≥ 12.4 (candidatos sin dato; candidatos bajo nube); Tb máx. 318.2 K; "
                                 "flujo 1.7 MW (experimental)"],
        "2026-11-21 14:37 UTC": ["40.1 (2 píxeles con posible reflejo)", "55 (2 píxeles con posible reflejo)",
                                 "· (Sentinel-2 no tiene térmico)"],
    }
    # La columna de advertencias dice cuántos píxeles marcó la prueba de Planck y de cuántos térmicos por banda.
    fila_s2b = [f for f in filas_b if "2026-11-21" in f][0]
    assert "2 píxeles marcados (SWIR1: 6 y SWIR2: 7 píxeles térmicos)" in fila_s2b
    for t in (mala, malb):
        assert "<img" not in t and "<b>x" not in t and "<i>z" not in t
        assert "&lt;img src=x onerror=1&gt;" in t


@NODE
def test_filtro_por_sensor():
    out = _node("""process.stdout.write(JSON.stringify(["todos", "s2", "landsat"].map(s =>
  S.filtrarSensor(D.escenas, s).map(x => x.i))));""")
    assert out == [[0, 1, 2, 3, 4], [0, 2, 3], [1, 4]]


@NODE
def test_colores_de_las_cuatro_condiciones_distintos():
    out = _node("""process.stdout.write(JSON.stringify(["alfa", "beta", "s", "gamma", "otra"].map(S.colorEtiqueta)));""")
    assert len(set(out)) == 5


@NODE
def test_cartel_de_prueba_solo_con_prueba_true():
    out = _node("""process.stdout.write(JSON.stringify([S.esDePrueba(D), S.esDePrueba({prueba: "true"}),
  S.esDePrueba({}), S.esDePrueba(null)]));""")
    assert out == [True, False, False, False]


@NODE
def test_posicion_en_km_respecto_del_centro_de_la_caja():
    out = _node("""const c = {centro_lat: -23.369, centro_lon: -67.732};
process.stdout.write(JSON.stringify([S.kmDesdeCentro(-23.369, -67.732, c), S.kmDesdeCentro(-23.369 + 1/110.574, -67.732, c),
  S.kmDesdeCentro(-23.369, -67.732 + 1/(111.320*Math.cos(-23.369*Math.PI/180)), c)]));""")
    assert out[0] == [0, 0]
    assert abs(out[1][0]) < 1e-9 and abs(out[1][1] - 1) < 1e-6
    assert abs(out[2][0] - 1) < 1e-6 and abs(out[2][1]) < 1e-9


@NODE
def test_resumen_de_chillan_con_la_forma_publicada():
    out = _node("""const d = {generado: "2026-12-09", lava_criterio: {umbral_c: 15.0, min_noches: 2, celdas: 216,
  por_noche: {"2026-11-28": 193, "2026-12-05": 0, "2026-12-06": 0}},
  escenas: [{fecha: "2026-12-04", hora: "14:34", satelite: "Landsat 9", tipo: "dia", nivel: "L2SP T1", nube_escena: 94.36},
            {fecha: "2026-12-06", hora: "03:19", satelite: "Landsat 9", tipo: "noche", nivel: "L1GT T2"}]};
const raro = {escenas: [{tipo: "noche"}]};
process.stdout.write(JSON.stringify([S.resumenChillan(d), S.resumenChillan({}), S.resumenChillan(null),
  S.htmlResumenChillan(S.resumenChillan(d)), S.htmlResumenChillan(S.resumenChillan(raro))]));""")
    r, vacio, nulo, html, html_raro = out
    assert r["generado"] == "2026-12-09" and r["n_escenas"] == 2
    assert r["ultima"] == {"fecha": "2026-12-06", "hora": "03:19", "satelite": "Landsat 9", "tipo": "noche",
                           "nivel": "L1GT T2", "nube_escena": None}
    assert r["ultima_noche"] == {"fecha": "2026-12-06", "celdas": 0} and r["umbral_c"] == 15.0
    assert vacio is None and nulo is None
    assert "2026-12-06 03:19 UTC" in html
    assert "null" not in html_raro and "undefined" not in html_raro


@NODE
def test_mensaje_de_carga_distingue_no_existe_de_falla():
    out = _node("""process.stdout.write(JSON.stringify([S.mensajeCarga(404, "Láscar"), S.mensajeCarga(500, "Láscar"),
  S.mensajeCarga(0, "Láscar"), S.documentoValido({esquema: "swir-escenas-v1", escenas: []}),
  S.documentoValido({esquema: "otro", escenas: []}), S.documentoValido(null)]));""")
    assert out[0].startswith("Sin escenas procesadas todavía")
    assert not out[1].startswith("Sin escenas") and "500" in out[1]
    assert not out[2].startswith("Sin escenas")
    assert out[3:] == [True, False, False]


@NODE
def test_escape_en_el_mapa_y_en_el_resumen_de_chillan():
    """Re-verificación de #1264, F3: el resumen de Chillán escribe en innerHTML un JSON remoto, y el mapa, etiquetas
    del archivo de escenas; los dos escapan. Y el mapa pinta cada condición con su color, no uno fijo."""
    out = _node("""const e = JSON.parse(JSON.stringify(D.escenas[0])); e.piso_a.pixeles[0][3] = '<img src=x onerror=1>';
const d = {generado: '<img src=x onerror=2>', escenas: [{fecha: '<b>f</b>', hora: '03:19', satelite: '<script>x</script>',
  tipo: 'noche', nivel: '<i>n</i>'}], lava_criterio: {por_noche: {'<u>n</u>': '<img src=x onerror=3>'}, umbral_c: 15}};
process.stdout.write(JSON.stringify([S.svgMapa(e), S.htmlResumenChillan(S.resumenChillan(d)), S.svgMapa(D.escenas[0])]));""")
    mapa, chillan, mapa_ok = out
    for t in (mapa, chillan):
        assert not re.search(r"<(img|script|b|i|u)\b", t), t
    assert "&lt;img src=x onerror=1&gt;" in mapa
    assert "&lt;img src=x onerror=2&gt;" in chillan and "&lt;img src=x onerror=3&gt;" in chillan
    colores = set(re.findall(r'<rect x="[^"]*" y="[^"]*" width="[^"]*" height="[^"]*" fill="(#[0-9a-fA-F]+)"', mapa_ok))
    assert len(colores) == 4, colores


@NODE
def test_la_marca_de_planck_no_toca_el_termico():
    """La prueba de Planck compara SWIR1 con SWIR2 (detector_piso_b.py, punto 14); el térmico de Landsat se mide aparte
    y su suma no se marca como posible reflejo."""
    out = _node("""const e = {error: null, plataforma: "Landsat-9", calidad: {pix_total: 10, pix_validos: 10, frac_nube_caja: 0},
  piso_b: {swir1: {n_pix: 3, radiancia_w_m2_sr_um: 20, mu: 1}, tir: {n_pix: 3, radiancia_w_m2_sr_um: 12.4, mu: 8},
           advertencias: ["reflejo_posible_planck"], n_pix_dudosos_planck: 2}};
process.stdout.write(JSON.stringify([S.marcaBandaB(e, "tir"), S.marcaBandaB(e, "swir1")].map(m => [m.tipo, m.texto])));""")
    assert out == [["medido", "12.4"], ["medido_dudoso", "20 (2 píxeles con posible reflejo)"]]


@NODE
def test_cero_con_poca_nube_no_dice_nube_0_por_ciento():
    # S217, R14FAB-104 (decisión 3 del acta de la ronda 14): el productor publica la fracción de nube redondeada hacia
    # arriba (1 píxel nublado de 251.001 da 0,0001). Cualquier fracción mayor que cero hace dudoso el cero, y el texto
    # no puede decir «nube 0 %», que se lee como despejado.
    out = _node("""const c = (f) => ({piso_a: {n_pix_alerta: 0}, error: null,
  calidad: {pix_total: 251001, pix_validos: 251001, frac_nube_caja: f}});
const b = (f) => ({error: null, plataforma: "Landsat-9", calidad: c(f).calidad,
  piso_b: {swir1: {n_pix: 0, radiancia_w_m2_sr_um: 0, mu: 1.2}, advertencias: [], n_pix_dudosos_planck: 0}});
const fr = [0, 0.0001, 0.0049, 0.006, 0.62, 1];
process.stdout.write(JSON.stringify([fr.map(f => S.marcaPisoA(c(f)).texto), fr.map(f => S.marcaPisoA(c(f)).tipo),
  fr.map(f => S.marcaBandaB(b(f), "swir1").texto), fr.map(f => S.textoNube(c(f)))]));""")
    assert out[0] == ["0", "0 (nube <1 %)", "0 (nube <1 %)", "0 (nube 1 %)", "0 (nube 62 %)", "0 (nube 100 %)"]
    assert out[1] == ["cero"] + ["cero_dudoso"] * 5
    assert out[2][:2] == ["0 (sin píxeles)", "0 (sin píxeles; nube <1 %)"]
    # la columna de nube de la tabla tampoco dice «0 %» con nube (Láscar, Landsat 2026-12-04, 0,29 %, lo decía)
    assert out[3] == ["0 %", "<1 %", "<1 %", "1 %", "62 %", "100 %"]
