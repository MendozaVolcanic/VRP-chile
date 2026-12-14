"""Pruebas de scripts/versionar_recursos.py (S223): sufijo de versión por contenido en el sitio publicado.

POR QUÉ: sin versión en la dirección, el navegador puede juntar durante diez minutos (max-age=600 de GitHub Pages) un
index.html nuevo con un .js viejo tras un despliegue. Estas pruebas fijan que el sufijo depende del contenido, que no
toca lo que no es local ni lo que no existe, que no cambia el número de líneas (citas G8) y que el despliegue lo corre
sobre _site después de armarlo y antes de subir el artefacto.
"""
import os
import sys

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

import versionar_recursos as vr  # noqa: E402


def _sitio(tmp_path):
    (tmp_path / "a.js").write_text("var a = 1;\n", encoding="utf-8")
    (tmp_path / "b.css").write_text("body{}\n", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "c.html").write_text('<script src="../a.js"></script>\n', encoding="utf-8")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "x.html").write_text('<script src="../a.js"></script>\n', encoding="utf-8")
    html = (
        '<link rel="stylesheet" href="b.css" /><script src="a.js"></script><!-- misma línea -->\n'
        '<script src="https://cdn.example.org/lib.js"></script>\n'
        '<script src="//cdn.example.org/lib2.js"></script>\n'
        '<script src="/abs.js"></script>\n'
        '<script src="no_existe.js"></script>\n'
        '<script src="a.js?v=ya"></script>\n'
        '<a href="diario.html">diario</a>\n'
        "<script>fetch('data/x.json')</script>\n"
    )
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    return html


def test_sufijo_por_contenido_y_sin_tocar_lo_ajeno(tmp_path):
    original = _sitio(tmp_path)
    n = vr.versionar_sitio(str(tmp_path), log=lambda *_: None)
    nuevo = (tmp_path / "index.html").read_text(encoding="utf-8")
    ha, hb = vr.huella(str(tmp_path / "a.js")), vr.huella(str(tmp_path / "b.css"))
    assert len(ha) == 10 and ha != hb
    assert f'src="a.js?v={ha}"' in nuevo and f'href="b.css?v={hb}"' in nuevo
    for intacto in ('src="https://cdn.example.org/lib.js"', 'src="//cdn.example.org/lib2.js"', 'src="/abs.js"',
                    'src="no_existe.js"', 'src="a.js?v=ya"', 'href="diario.html"', "fetch('data/x.json')"):
        assert intacto in nuevo, intacto
    assert nuevo.count("\n") == original.count("\n")
    # la página de una subcarpeta resuelve la ruta relativa; data/ no se recorre
    assert f'src="../a.js?v={ha}"' in (tmp_path / "sub" / "c.html").read_text(encoding="utf-8")
    assert (tmp_path / "data" / "x.html").read_text(encoding="utf-8") == '<script src="../a.js"></script>\n'
    assert n == 3


def test_idempotente_y_cambia_con_el_contenido(tmp_path):
    _sitio(tmp_path)
    vr.versionar_sitio(str(tmp_path), log=lambda *_: None)
    una = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert vr.versionar_sitio(str(tmp_path), log=lambda *_: None) == 0
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == una
    # otro contenido, otra huella (mutación: si la huella fuera fija, esto fallaría)
    texto, _ = vr.versionar_html('<script src="a.js"></script>', str(tmp_path))
    (tmp_path / "a.js").write_text("var a = 2;\n", encoding="utf-8")
    texto2, _ = vr.versionar_html('<script src="a.js"></script>', str(tmp_path))
    assert texto != texto2


def test_conserva_finales_de_linea_crlf(tmp_path):
    (tmp_path / "a.js").write_text("x", encoding="utf-8")
    (tmp_path / "p.html").write_bytes(b'<script src="a.js"></script>\r\n<p>x</p>\r\n')
    vr.versionar_sitio(str(tmp_path), log=lambda *_: None)
    datos = (tmp_path / "p.html").read_bytes()
    assert datos.count(b"\r\n") == 2 and b"?v=" in datos


def test_el_despliegue_lo_corre_sobre_site_antes_de_subir():
    with open(os.path.join(RAIZ, ".github", "workflows", "pages-deploy.yml"), encoding="utf-8") as f:
        wf = yaml.safe_load(f)
    pasos = wf["jobs"]["build"]["steps"]
    prep = next(p for p in pasos if p.get("name") == "Prepare Pages artifact")["run"]
    lineas = [l.strip() for l in prep.splitlines() if l.strip() and not l.strip().startswith("#")]
    i_cp = next(i for i, l in enumerate(lineas) if l.startswith("cp -r frontend/. _site/"))
    i_v = lineas.index("python scripts/versionar_recursos.py _site")
    assert i_v > i_cp
    i_subir = next(i for i, p in enumerate(pasos) if "upload-pages-artifact" in str(p.get("uses", "")))
    i_prep = next(i for i, p in enumerate(pasos) if p.get("name") == "Prepare Pages artifact")
    assert i_prep < i_subir


def test_las_paginas_reales_quedan_con_version(tmp_path):
    """Sobre una copia de frontend/ (si está en el checkout): todo <script src> local de index.html queda versionado."""
    fe = os.path.join(RAIZ, "frontend")
    if not os.path.isdir(fe):
        import pytest
        pytest.skip("frontend/ no está en este checkout (worktree sparse)")
    import shutil
    for nombre in os.listdir(fe):
        if nombre.endswith((".html", ".js", ".css")):
            shutil.copy(os.path.join(fe, nombre), tmp_path / nombre)
    antes = (tmp_path / "index.html").read_text(encoding="utf-8")
    vr.versionar_sitio(str(tmp_path), log=lambda *_: None)
    despues = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert despues.count("\n") == antes.count("\n")
    import re
    locales = re.findall(r'<script src="([^":]+)"', despues)
    assert locales and all("?v=" in s for s in locales), [s for s in locales if "?v=" not in s]
