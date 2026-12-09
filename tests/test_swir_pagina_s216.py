# -*- coding: utf-8 -*-
"""S216 (SWIR-P): página aparte de la capa SWIR diurna (`frontend/swir.html` + `frontend/swir.js`).

POR QUÉ. Nicolás pidió el 2026-12-09 tener en la misma plataforma la capa SWIR de 20 a 30 m (Sentinel-2 y Landsat
8/9) en dos pisos: piso A, réplica de la capa OLI/MSI de MIROVA (Massimetti et al. 2020), y piso B, experimental
(Layana et al. 2020), rotulado «No es MIROVA». La vista principal (`index.html`, `diario.html`, `mosaico.html`) es la
réplica de MIROVA: quien la mira no puede confundir una capa experimental con MIROVA. Estas pruebas vigilan:

1. Separación: ninguna de las tres vistas principales ni los JS que incluyen lee `data/swir` (frontera de palabra,
   A92; también las construcciones por partes como `'swir/'` o `"swir"`).
2. Rótulos: la página dice arriba y en cada panel qué es réplica de MIROVA, qué es experimental y qué es de otro
   proyecto, con DOI.
3. La página consume sólo la salida publicada del visor de Chillán (nunca su carpeta local ni rutas `C:`).
4. El ejemplo de `tests/fixtures/swir/` cumple el esquema `swir-escenas-v1` del contrato (DISENO.md §4 de S216).
5. La lógica pura de `swir.js` (sin dato contra cero, resumen de Chillán, posición en km) se prueba con node.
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
DOI_A = "10.3390/rs12050820"
DOI_B = "10.3390/rs12101589"
URL_CHILLAN = "https://mendozavolcanic.github.io/Chillan-Landsat-Termico/"

# Lo que delata una lectura de la capa SWIR desde una vista principal. Frontera de palabra (A92): `\bswir/` no ve
# «myswir/», pero sí «data/swir/», «'swir/'» y «"swir/" + v».
LECTURA_SWIR = [
    re.compile(r"\bdata/swir\b"),
    re.compile(r"\bswir/"),
    re.compile(r"""["'`]swir["'`]"""),
    re.compile(r"\bswir\.js\b"),
    re.compile(r"\bescenas\.json\b"),
]

TIER_A = ["Lascar", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue",
          "Llaima", "Villarrica", "PuyehueCordonCaulle", "Chaiten"]


def _lee(p):
    return p.read_text(encoding="utf-8")


def _js_locales(html):
    """Los `<script src="x.js">` locales (sin http) que incluye una página."""
    return [s for s in re.findall(r'<script\s+src="([^"]+)"', html) if not s.startswith("http")]


def _lecturas_swir(texto):
    return [m.group(0) for pat in LECTURA_SWIR for m in pat.finditer(texto)]


def _vigilados():
    out = []
    for nombre in ("index.html", "diario.html", "mosaico.html"):
        html = _lee(FRONT / nombre)
        out.append((nombre, html))
        for src in _js_locales(html):
            out.append((f"{nombre} -> {src}", _lee(FRONT / src)))
    return out


# ------------------------------------------------------------------------------------------------ 1. separación
def test_las_vistas_principales_no_leen_la_capa_swir():
    vigilados = _vigilados()
    assert len(vigilados) > 3, "control: no se encontraron los JS que incluyen las vistas principales"
    malos = [(n, _lecturas_swir(t)) for n, t in vigilados if _lecturas_swir(t)]
    assert not malos, f"una vista principal lee la capa SWIR: {malos}"


def test_control_el_patron_ve_cada_forma_de_leer_la_capa():
    for trozo in ('fetch("data/swir/Lascar/escenas.json")', "const b = 'data/' + 'swir/' + v;",
                  'const d = ["data", "swir", v].join("/");', '<script src="swir.js"></script>',
                  "fetch(`data/${'swir'}/x`)"):
        assert _lecturas_swir(trozo), trozo
    # El enlace a la página (si se agrega) y palabras que contienen «swir» no son lecturas.
    for trozo in ('<a href="swir.html">Capa SWIR</a>', "const myswir = 1;", "banda SWIR de MODIS"):
        assert not _lecturas_swir(trozo), trozo


def test_la_pagina_swir_no_usa_la_logica_de_vrp_de_la_vista_principal():
    for f in (PAGINA, JS):
        t = _lee(f)
        for prohibido in ("mirovaEqVrp", "data/mirova_equivalent", "vrpTablero"):
            assert prohibido not in t, f"{f.name} usa {prohibido}"
    assert _js_locales(_lee(PAGINA)) == ["swir.js"], "la página sólo incluye su propio JS"


# ------------------------------------------------------------------------------------------------ 2. rótulos
def _texto_visible(f):
    return [t for _, t, tipo in tvf.textos(f) if tipo in ("html", "js")]


def test_la_pagina_tiene_los_tres_rotulos_arriba_y_en_cada_panel():
    html = _lee(PAGINA)
    visibles = " \n ".join(_texto_visible(PAGINA))
    for rot in (ROT_A, ROT_B, ROT_CH):
        assert visibles.count(rot) >= 2, f"rótulo ausente o sólo una vez (arriba y en su panel): {rot}"
    # Arriba: los tres antes del primer panel.
    cab = html[:html.index('id="panel-piso-a"')]
    for rot in (ROT_A, ROT_B, ROT_CH):
        assert rot in cab, f"rótulo no está arriba: {rot}"
    # En su panel.
    for ident, rot in (("panel-piso-a", ROT_A), ("panel-piso-b", ROT_B), ("panel-chillan", ROT_CH)):
        ini = html.index(f'id="{ident}"')
        fin = html.index("</section>", ini)
        assert rot in html[ini:fin], f"{ident} no repite su rótulo"


def test_la_pagina_cita_los_dos_papers_con_doi():
    html = _lee(PAGINA)
    for doi in (DOI_A, DOI_B):
        assert f"https://doi.org/{doi}" in html, doi


def test_la_pagina_no_tiene_guiones_largos_ni_voseo():
    for f in (PAGINA, JS):
        for t in _texto_visible(f):
            assert "\u2014" not in t and "\u2013" not in t, f"{f.name}: guion largo o medio en {t!r}"
            for vos in ("mirá", "tocá", "elegí", "fijate", "probá", "podés", "tenés", "querés"):
                assert not re.search(rf"\b{vos}\b", t, re.I), f"{f.name}: voseo «{vos}» en {t!r}"


def test_la_pagina_avisa_sin_escenas_y_datos_de_prueba():
    js = _lee(JS)
    assert "Sin escenas procesadas todavía" in js
    # El cartel está en la página, oculto, y lo enciende el campo «prueba» del archivo (el ejemplo lo trae en true).
    assert re.search(r'id="aviso-prueba"[^>]*hidden[^>]*>DATOS DE PRUEBA', _lee(PAGINA))
    assert '$("aviso-prueba").hidden = doc.prueba !== true;' in js


# ------------------------------------------------------------------------------------------------ 3. Chillán
def test_chillan_se_lee_de_la_salida_publicada_y_nunca_de_disco():
    for f in (PAGINA, JS):
        t = _lee(f)
        assert not re.search(r"\b[A-Za-z]:[\\/]", t), f"{f.name} tiene una ruta de disco de Windows"
        for prohibido in ("file:", "OneDrive", "Automatizacion web", "Escritorio", "/Users/", "D:/vrp"):
            assert prohibido not in t, f"{f.name} nombra {prohibido}"
    assert URL_CHILLAN in _lee(PAGINA)
    assert URL_CHILLAN + "datos.json" in _lee(JS) or "datos.json" in _lee(JS)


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
            if any(len(x) != 4 for x in pix):
                p.append(f"{i}: pixel sin [lat, lon, ti, etiqueta]")
        b = e.get("piso_b")
        if b is not None:
            if b.get("experimental") is not True or b.get("rotulo") != "No es MIROVA":
                p.append(f"{i}: piso_b sin rótulo experimental")
            if e.get("sensor") == "MSI" and b.get("tir") is not None:
                p.append(f"{i}: piso_b.tir en Sentinel-2")
    return p


def test_el_ejemplo_cumple_el_esquema_del_contrato():
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert validar_escenas(doc) == []
    estados = {("nulo" if e["piso_a"] is None else ("cero" if e["piso_a"]["n_pix_alerta"] == 0 else "alerta"))
               for e in doc["escenas"]}
    assert estados == {"nulo", "cero", "alerta"}, "el ejemplo cubre sin dato, cero y alerta"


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
    # Centro igual al de volcanoes.yaml (no se copia a mano con otro valor).
    for v in vs:
        if v["name"] in tier_a:
            m = re.search(rf'nombre:\s*"{v["name"]}"[^}}]*lat:\s*(-?[\d.]+),\s*lon:\s*(-?[\d.]+)', bloque)
            assert m and float(m.group(1)) == v["lat"] and float(m.group(2)) == v["lon"], v["name"]


# ------------------------------------------------------------------------------------------------ 5. lógica JS
def _node(cuerpo):
    js = JS.as_posix()
    prog = f"const S = require({json.dumps(js)});\n{cuerpo}"
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


@NODE
def test_sin_dato_no_es_cero():
    fx = FIXTURE.as_posix()
    out = _node(f"""const d = JSON.parse(require('fs').readFileSync({json.dumps(fx)}, 'utf8'));
const extra = [{{piso_a: {{n_pix_alerta: null}}, error: null}}, {{piso_a: {{n_pix_alerta: 3}}, error: "x"}},
               {{error: null}}, {{piso_a: {{n_pix_alerta: 0}}, error: ""}}];
process.stdout.write(JSON.stringify([...d.escenas, ...extra].map(e => [S.estadoPisoA(e), S.textoAlertas(e)])));""")
    assert out == [["alerta", "9"], ["alerta", "5"], ["cero", "0"], ["sin_dato", "sin dato"], ["cero", "0"],
                   ["sin_dato", "sin dato"], ["sin_dato", "sin dato"], ["sin_dato", "sin dato"], ["cero", "0"]]


@NODE
def test_piso_b_sin_dato_no_es_cero():
    out = _node("""const c = [null, {swir1: null}, {swir1: {n_pix: 0, radiancia_w_m2_sr_um: 0}},
                   {swir1: {n_pix: 6, radiancia_w_m2_sr_um: 40.1}}];
process.stdout.write(JSON.stringify(c.map(b => S.textoRadiancia({piso_b: b, error: null}, "swir1"))));""")
    assert out == ["sin dato", "sin dato", "0 (sin píxeles)", "40.1"]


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
process.stdout.write(JSON.stringify([S.resumenChillan(d), S.resumenChillan({}), S.resumenChillan(null)]));""")
    r, vacio, nulo = out
    assert r["generado"] == "2026-12-09" and r["n_escenas"] == 2
    assert r["ultima"] == {"fecha": "2026-12-06", "hora": "03:19", "satelite": "Landsat 9", "tipo": "noche",
                           "nivel": "L1GT T2", "nube_escena": None}
    assert r["ultima_noche"] == {"fecha": "2026-12-06", "celdas": 0} and r["umbral_c"] == 15.0
    assert vacio is None and nulo is None


@NODE
def test_mensaje_de_carga_distingue_no_existe_de_falla():
    out = _node("""process.stdout.write(JSON.stringify([S.mensajeCarga(404, "Láscar"), S.mensajeCarga(500, "Láscar"),
  S.mensajeCarga(0, "Láscar"), S.documentoValido({esquema: "swir-escenas-v1", escenas: []}),
  S.documentoValido({esquema: "otro", escenas: []}), S.documentoValido(null)]));""")
    assert out[0].startswith("Sin escenas procesadas todavía")
    assert not out[1].startswith("Sin escenas") and "500" in out[1]
    assert not out[2].startswith("Sin escenas")
    assert out[3:] == [True, False, False]


def test_el_enlace_desde_la_vista_principal_dice_que_no_es_mirova():
    """El único rastro de la capa en la vista principal es un enlace con su rótulo (DISENO.md §5)."""
    html = _lee(FRONT / "index.html")
    assert re.findall(r'<a href="swir\.html"[^>]*>([^<]*)</a>', html) == [
        "Capa SWIR 20 a 30 m (día). No es el VRP de MIROVA"]
