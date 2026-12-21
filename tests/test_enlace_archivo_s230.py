"""S230: la vista principal y el mosaico enlazan la página de archivo (frontend/archivo.html, #1381).

POR QUÉ: la página existe y se publica, pero sin un enlace en la barra de navegación nadie la encuentra. La prueba exige
el enlace en las dos vistas, que apunte a un archivo que existe en el repositorio (un enlace roto daría 404 en el sitio)
y que el texto del enlace sea el mismo en las dos.
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"


def _enlace(pagina):
    html = (FRONT / pagina).read_text(encoding="utf-8")
    m = re.search(r'<a href="archivo\.html"[^>]*id="link-archivo"[^>]*>([^<]+)</a>', html)
    assert m, f"{pagina} no enlaza archivo.html en la barra"
    return m.group(1)


def test_las_dos_vistas_enlazan_el_archivo_con_el_mismo_texto():
    assert _enlace("index.html") == _enlace("mosaico.html") == "📁 Archivo"


def test_el_enlace_apunta_a_una_pagina_que_existe():
    assert (FRONT / "archivo.html").is_file()


def test_control_la_prueba_detecta_un_enlace_ausente(tmp_path):
    html = (FRONT / "mosaico.html").read_text(encoding="utf-8").replace('id="link-archivo"', 'id="otro"')
    assert not re.search(r'<a href="archivo\.html"[^>]*id="link-archivo"', html)
