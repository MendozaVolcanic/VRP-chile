# -*- coding: utf-8 -*-
"""S241 (aprobado por Nicolás el 2026-12-26): la página «Método y cómo citar» no se aparta de sus fuentes.

POR QUÉ. El sitio daba tres juegos de porcentajes y ninguna forma de citar. Esta página repite una sola tabla, la de
README.es.md; si alguien actualiza una sin la otra, el lector citaría una cifra vieja."""
import json
import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
SENSORES = {"VIIRS 375 m": "VIIRS375", "VIIRS 750 m": "VIIRS750", "MODIS": "MODIS"}


def _html():
    return (FRONT / "metodo.html").read_text(encoding="utf-8")


def _tabla():
    return {f[0]: f[1:] for f in re.findall(r'<tr><th scope="row">([^<]+)</th><td>([^<]+)</td><td>([^<]+)</td></tr>', _html())}


def test_la_tabla_es_la_del_readme():
    readme = (RAIZ / "README.es.md").read_text(encoding="utf-8")
    filas = {c[0]: tuple(c[1:3]) for c in ([x.strip() for x in ln.strip("|").split("|")] for ln in readme.splitlines()
                                            if re.match(r"\| (VIIRS|MODIS)", ln)) if "pasadas" in c[1]}
    assert set(filas) == set(SENSORES) and _tabla() == filas
    ventana = "del 22 de octubre al 21 de diciembre de 2026"
    assert ventana in readme and ventana in _html()


def test_la_tabla_es_la_de_su_medicion():
    d = json.loads((RAIZ / "experiments/_s232_portada/cifra.json").read_text(encoding="utf-8"))
    for nombre, clave in SENSORES.items():
        esperado = tuple("{} % de {} pasadas".format(str(p).replace(".", ","), n) for p, n in
                         (d[f"con D-9, ventana completa | solo {m}"]["sensor"][clave] for m in ("noche", "dia")))
        assert _tabla()[nombre] == esperado


def test_no_hay_otros_porcentajes_en_la_pagina():
    cuerpo = _html()[_html().index("<main>"):]
    assert len(re.findall(r"\d %", cuerpo)) == 6


def test_las_citas_son_las_de_citation_cff_con_mirova_primero():
    h, cff = _html(), yaml.safe_load((RAIZ / "CITATION.cff").read_text(encoding="utf-8"))
    refs = {r["doi"]: r for r in cff["references"] if "doi" in r}
    pos = []
    for doi in ("10.1144/SP426.5", "10.3390/s22051713", "10.17605/OSF.IO/ZM62W"):
        cita = next(c for c in re.findall(r'<div class="cita">.*?</div>', h) if "https://doi.org/" + doi in c)
        assert refs[doi]["title"] in cita
        assert all(a["family-names"] in cita for a in refs[doi]["authors"])
        pos.append(h.index(cita))
    assert cff["title"] in h and cff["repository-code"] in h and max(pos) < h.index(cff["title"])
    assert all((x in h) for x in ("CC BY 4.0", "AGPL-3.0-or-later")) and set(cff["license"]) == {"AGPL-3.0-or-later", "CC-BY-4.0"}


def test_enlazada_desde_el_sitio():
    for v in ("archivo", "comparacion"):
        assert 'href="metodo.html"' in (FRONT / f"{v}.html").read_text(encoding="utf-8"), v
