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
