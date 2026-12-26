# -*- coding: utf-8 -*-
"""S214, decisión 11 del acta de la auditoría S213 (C-504, C-509), aprobada por Nicolás el 2026-12-07: sacar del sitio de
GitHub Pages las carpetas de experimentos de data/ sin romper ninguna página.

POR QUÉ: el sitio tiene techo de 1 GB y llevaba 520 MB de experimentos `data/_*/` que ningún operador lee desde el
sitio; además cualquier carpeta `data/_sNNN_*` nueva se publicaba sola. Nicolás decidió esto en vez de reescribir la historia
del repositorio. Lo que una página del sitio sí lee (hoy `data/_s99_test1_eq16/`, en
frontend/experimental/beyond-mirova.html) se queda.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import podar_sitio_pages as podar  # noqa: E402

WF = ROOT / ".github" / "workflows" / "pages-deploy.yml"


def _sitio(tmp_path, paginas):
    s = tmp_path / "_site"
    for rel, texto in paginas.items():
        p = s / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8")
    return s


def test_saca_los_experimentos_que_ninguna_pagina_lee(tmp_path):
    s = _sitio(tmp_path, {
        "index.html": "fetch(`${BASE_PATH}data/mirova_equivalent/${n}.json`)",
        "experimental/beyond-mirova.html": "fetch(`${BASE_PATH}data/_s99_test1_eq16/Villarrica.json`)",
        "data/_s99_test1_eq16/Villarrica.json": "{}",
        "data/_s154_reproc_k_historico/Lascar.json": "x" * 1000,
        "data/_f70_a/Lascar.json": "x" * 500,
        "data/mirova_equivalent/Lascar.json": "{}",
        "data/experimental_v2/Lascar.json": "{}",
        "data/mirova_equivalent/_nota.json": "{}",
    })
    borradas, conservadas, antes, despues = podar.podar(s)
    assert borradas == ["_f70_a", "_s154_reproc_k_historico"]
    assert conservadas == ["_s99_test1_eq16"]
    assert (s / "data/_s99_test1_eq16/Villarrica.json").exists()
    assert not (s / "data/_f70_a").exists() and not (s / "data/_s154_reproc_k_historico").exists()
    # lo que no empieza con guion bajo, ni un archivo con guion bajo dentro de otra carpeta, no se toca
    assert (s / "data/mirova_equivalent/Lascar.json").exists() and (s / "data/experimental_v2/Lascar.json").exists()
    assert (s / "data/mirova_equivalent/_nota.json").exists()
    assert antes - despues == 1500


def test_medir_no_borra(tmp_path):
    s = _sitio(tmp_path, {"index.html": "", "data/_f70_a/x.json": "x" * 10})
    borradas, _, antes, despues = podar.podar(s, medir=True)
    assert borradas == ["_f70_a"] and (s / "data/_f70_a/x.json").exists() and antes - despues == 10


def test_una_mencion_dentro_de_data_no_salva_una_carpeta(tmp_path):
    """Sólo cuentan las páginas del sitio: un archivo bajo data/ que nombra un experimento (aunque sea .js) no lo
    publica."""
    s = _sitio(tmp_path, {"index.html": "", "data/mirova_equivalent/x.js": 'fetch("data/_f70_a/x.json")',
                          "data/_f70_a/x.json": "{}"})
    assert podar.podar(s)[0] == ["_f70_a"]


def test_control_las_paginas_reales_conservan_lo_que_leen():
    """Contra el frontend real: toda carpeta data/_*/ que nombra una página existe en el repositorio y se conserva."""
    usadas = podar.nombradas(ROOT / "frontend")
    assert "_s99_test1_eq16" in usadas
    for n in usadas:
        assert (ROOT / "data" / n).is_dir(), f"una página nombra data/{n}/ y la carpeta no existe"


def test_control_hay_experimentos_que_sacar_en_el_repositorio():
    """Si no quedara ninguna carpeta data/_*/ sin lector, esta prueba no estaría mirando nada."""
    usadas = podar.nombradas(ROOT / "frontend")
    assert [p for p in (ROOT / "data").glob("_*") if p.is_dir() and p.name not in usadas]


def _paso_prepare():
    y = yaml.safe_load(WF.read_text(encoding="utf-8"))
    return next(s for s in y["jobs"]["build"]["steps"] if s.get("name") == "Prepare Pages artifact")["run"]


def test_el_deploy_poda_despues_de_copiar_data_y_antes_de_subir():
    run = _paso_prepare()
    i_cp = run.index("cp -r data _site/data")
    i_podar = run.index("python scripts/podar_sitio_pages.py _site")
    assert i_cp < i_podar
    linea = next(l for l in run.splitlines() if "podar_sitio_pages.py" in l)
    assert "--medir" not in linea and "|| true" not in linea


def test_un_commit_solo_de_experimentos_no_dispara_el_deploy():
    y = yaml.safe_load(WF.read_text(encoding="utf-8"))
    paths = y["on"]["push"]["paths"]
    assert "!data/_*/**" in paths and paths.index("!data/_*/**") > paths.index("data/**")


# ── verificador de #1219: falla en voz alta y los .js también cuentan ───────────────────────────────────────────

def test_un_js_fuera_de_data_conserva_su_carpeta(tmp_path):
    s = _sitio(tmp_path, {"index.html": "", "js/lector.js": 'fetch(BASE + "data/_f70_a/x.json")',
                          "data/_f70_a/x.json": "{}", "data/_f70_b/x.json": "{}"})
    borradas, conservadas, _, _ = podar.podar(s)
    assert conservadas == ["_f70_a"] and borradas == ["_f70_b"]
    assert (s / "data/_f70_a/x.json").exists()


def test_main_sin_data_sale_con_error(tmp_path):
    s = _sitio(tmp_path, {"index.html": ""})
    assert podar.main([str(s)]) == 2


def test_sitio_sin_paginas_sale_con_error_y_no_borra(tmp_path):
    """Si el sitio no tiene páginas (frontend no copiado), no hay con qué decidir qué se lee: error, nada borrado."""
    s = _sitio(tmp_path, {"data/_f70_a/x.json": "{}", "data/mirova_equivalent/Lascar.json": "{}"})
    assert podar.main([str(s)]) != 0
    assert (s / "data/_f70_a/x.json").exists()


def test_carpeta_nombrada_ausente_sale_con_error(tmp_path):
    """Una página que lee un experimento que no llegó al sitio quedaría rota: el deploy no debe publicar."""
    s = _sitio(tmp_path, {"experimental/beyond-mirova.html": 'fetch("data/_s99_test1_eq16/Villarrica.json")',
                          "data/_f70_a/x.json": "{}"})
    assert podar.main([str(s)]) != 0
    assert (s / "data/_f70_a/x.json").exists()


def test_control_sitio_sano_sale_0(tmp_path):
    s = _sitio(tmp_path, {"index.html": 'fetch("data/_s99_test1_eq16/V.json")', "data/_s99_test1_eq16/V.json": "{}",
                          "data/_f70_a/x.json": "{}"})
    assert podar.main([str(s)]) == 0
    assert not (s / "data/_f70_a").exists()


# ── S237 (decisión 6 de S236, aprobada por Nicolás el 2026-12-24): los 34 JSON de abril del detector anterior ──────────
# POR QUÉ: data/mirova_equivalent/ guarda, además de los 11 con MIROVA, una semana de abril de 2026 de otros 34 volcanes,
# medida con el detector de entonces. Ninguna página los lee (los preliminares salen de la sombra), pero quien baje el
# archivo por su dirección creería que es el estado del volcán. Salen del sitio y se quedan en el repositorio.

VOLCANES_JS = """const VOLCANOES_ALL = [
  { name: "Lascar", display: "Láscar", hasMirova: true, vent_lat: -23 },  { name: "Socompa", display: "Socompa" },
  { name: "Antuco", display: "Antuco", radius_km: 10 },  { name: "Copahue", inner_radius_km: 4, hasMirova: true },
  { name: "Osorno", hasMirova: false },
];"""


def _sitio_volcanes(tmp_path, js=VOLCANES_JS, **otros):
    d = {"index.html": "", "volcanes.js": js, "data/mirova/Antuco.json": "{}", "data/experimental_v2/Antuco.json": "{}"}
    d.update({f"data/mirova_equivalent/{v}.json": "x" * 100 for v in ("Lascar", "Antuco", "Copahue", "Osorno")})
    return _sitio(tmp_path, {**d, **otros})


def _quedan(s):
    return sorted(p.name for p in (s / "data/mirova_equivalent").iterdir())


def test_saca_los_volcanes_que_no_publican_desde_esa_carpeta(tmp_path, capsys):
    s = _sitio_volcanes(tmp_path)
    assert podar.main([str(s)]) == 0
    assert _quedan(s) == ["Copahue.json", "Lascar.json"]
    assert (s / "data/mirova/Antuco.json").exists() and (s / "data/experimental_v2/Antuco.json").exists(), "sólo esa carpeta"
    out = capsys.readouterr().out
    assert "2 (Antuco, Osorno)" in out and "::warning::" not in out


def test_el_tamano_cuenta_los_volcanes_sacados(tmp_path):
    _, _, antes, despues = podar.podar(_sitio_volcanes(tmp_path))
    assert antes - despues == 200


def test_una_direccion_web_en_la_entrada_no_esconde_la_marca(tmp_path):
    s = _sitio_volcanes(tmp_path, js=VOLCANES_JS.replace('display: "Láscar"', 'url: "https://ejemplo.cl"'))
    assert podar.main([str(s)]) == 0 and _quedan(s) == ["Copahue.json", "Lascar.json"]


def test_medir_no_saca_volcanes(tmp_path):
    s = _sitio_volcanes(tmp_path)
    assert podar.main([str(s), "--medir"]) == 0 and len(_quedan(s)) == 4


def test_un_volcan_que_una_pagina_pide_por_su_nombre_se_queda(tmp_path):
    s = _sitio_volcanes(tmp_path, **{"otra.html": 'fetch("data/mirova_equivalent/Antuco.json")'})
    podar.podar(s)
    assert _quedan(s) == ["Antuco.json", "Copahue.json", "Lascar.json"]


def test_si_la_lista_no_se_entiende_no_saca_ninguno_y_avisa(tmp_path, capsys):
    """Un volcanes.js con otra forma no puede vaciar la carpeta que lee el tablero, ni frenar la publicación."""
    for js in ("const VOLCANOES_ALL = [];", VOLCANES_JS.replace('name: "Lascar"', 'name: "Otro"'),
               # Verificador de #1436 (H8): una entrada que la expresión no calza se perdía sin aviso.
               *[VOLCANES_JS.replace("hasMirova: true, vent", m + ", vent") for m in ("hasMirova : true", '"hasMirova": true', "hasMirova: !0")],
               VOLCANES_JS.replace('display: "Láscar"', 'links: { a: 1 }'), VOLCANES_JS.replace('name: "Lascar"', "name: 'Lascar'"),
               VOLCANES_JS.replace('name: "Lascar", display: "Láscar", hasMirova: true', 'hasMirova: true, name: "Lascar"')):
        s = _sitio_volcanes(tmp_path / str(abs(hash(js))), js=js)
        assert podar.main([str(s)]) == 0 and len(_quedan(s)) == 4
        assert "::warning::" in capsys.readouterr().out


def _listas_del_frontend():
    """Los volcanes que cada página pide a data/mirova_equivalent, leídos de su lista."""
    beyond = (ROOT / "frontend/experimental/beyond-mirova.html").read_text(encoding="utf-8")
    diario = (ROOT / "frontend/diario.html").read_text(encoding="utf-8")
    bloque = lambda t, ini: t[t.index(ini):t.index("];", t.index(ini))]
    nombres = lambda t: set(re.findall(r'name:\s*"(\w+)"', t))
    return nombres(bloque(beyond, "const TIER_A = [")), nombres(bloque(diario, "const TIER_A = ["))


def test_control_paginas_reales_todas_las_que_leen_la_carpeta_quedan_con_su_archivo():
    publican = podar.publicados(ROOT / "frontend")
    assert len(publican) == 11
    for lista in _listas_del_frontend():
        assert len(lista) >= 11 and lista == publican


def test_control_el_repositorio_conserva_los_34():
    """Se sacan del sitio, no del repositorio."""
    enteros = {p.stem for p in (ROOT / "data/mirova_equivalent").glob("*.json")}
    assert podar.publicados(ROOT / "frontend") <= enteros
    assert len(enteros - podar.publicados(ROOT / "frontend")) == 34


def test_la_poda_corre_antes_de_armar_los_recientes():
    run = _paso_prepare()
    assert run.index("podar_sitio_pages.py _site") < run.index("build_recent_json.py")

# ── S237 (aprobado por Nicolás el 2026-12-25): data/experimental/, la serie vieja del laboratorio ──────────────────────
# POR QUÉ: son 84 MB de la configuración anterior a S124. El laboratorio lee data/experimental_v2/ y sólo nombra la vieja
# en un texto, así que publicarla ocupa el sitio y ofrece una serie que ya no representa nada.

LAB = ('fetchJSON(BASE_PATH + "data/experimental_v2/" + v.name + ".json");  // data/experimental/ es la vieja\n'
       '"la serie anterior quedó en <code>data/experimental/</code>"')


def _sitio_lab(tmp_path, **otros):
    return _sitio(tmp_path, {"index.html": "", "experimental/index.html": LAB, "data/experimental/Lascar.json": "x" * 700,
                             "data/experimental_v2/Lascar.json": "{}", "data/experimental_ndc_focus/x.json": "{}", **otros})


def test_saca_la_serie_vieja_del_laboratorio_y_nada_mas(tmp_path, capsys):
    s = _sitio_lab(tmp_path)
    assert podar.main([str(s)]) == 0
    assert not (s / "data/experimental").exists()
    assert (s / "data/experimental_v2/Lascar.json").exists() and (s / "data/experimental_ndc_focus/x.json").exists()
    assert (s / "experimental/index.html").exists(), "la página del laboratorio no es la carpeta de datos"
    out = capsys.readouterr().out
    assert "Series retiradas sacadas del sitio: experimental" in out and "::warning::" not in out


def test_la_serie_vieja_cuenta_en_el_tamano_y_medir_no_la_borra(tmp_path):
    s = _sitio_lab(tmp_path)
    _, _, antes, despues = podar.podar(s, medir=True)
    assert antes - despues == 700 and (s / "data/experimental/Lascar.json").exists()


def test_si_una_pagina_vuelve_a_pedir_la_serie_vieja_se_queda_y_avisa(tmp_path, capsys):
    formas = ['fetch("data/experimental/" + v + ".json")', "fetch('data/experimental/' + v)", "fetch(`data/experimental/${v}.json`)",
              'fetch("data/experimental/Lascar.json")', 'const D = "data/experimental"; fetch(D + "/x.json")']
    for i, f in enumerate(formas):
        s = _sitio_lab(tmp_path / str(i), **{"nueva.js": f})
        assert podar.main([str(s)]) == 0 and (s / "data/experimental/Lascar.json").exists(), f
        assert "::warning::" in capsys.readouterr().out, f


def test_control_ninguna_pagina_real_pide_la_serie_vieja():
    assert podar.retiradas_que_se_piden(ROOT / "frontend") == set()


def test_el_laboratorio_dice_que_la_serie_vieja_no_se_publica():
    html = (ROOT / "frontend/experimental/serie-detenida.html").read_text(encoding="utf-8")
    i = html.index("la serie anterior ")
    assert "sólo en el repositorio" in html[i:i + 200], html[i:i + 200]


def test_un_commit_solo_de_la_serie_vieja_no_dispara_el_deploy():
    paths = yaml.safe_load(WF.read_text(encoding="utf-8"))["on"]["push"]["paths"]
    assert "!data/experimental/**" in paths and paths.index("!data/experimental/**") > paths.index("data/**")
