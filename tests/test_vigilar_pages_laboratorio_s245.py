# -*- coding: utf-8 -*-
"""S245 (R19-B-09 de la ronda 19 de Codex; aprobado por Nicolás el 2026-12-27): la revisión del sitio mira el laboratorio.

POR QUÉ. La ficha nocturna de Villarrica y el visor NHI se leen para saber si anoche hubo calor. Si el sitio entrega vacío su
guion o su serie, la página queda «Cargando» y nadie recibía aviso: la revisión sólo pedía los archivos del tablero.
La lista de lo que piden las páginas se saca de las propias páginas: una fuente nueva sin revisar falla aquí.
"""
import io
import re
import sys
import tarfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import vigilar_pages_servido as V  # noqa: E402

EXP = RAIZ / "frontend" / "experimental"
NOCHE = "data/laboratorio_noche/villarrica/"
LARGO = ["data/laboratorio_nhi/indice.json", "data/laboratorio_nhi/lascar_crater/serie.json", NOCHE + "serie.json", NOCHE + "estado.json",
         "data/laboratorio_termico/lascar_crater/serie.json", "experimental/areas/series.json", "experimental/radios/calor.json"]
ENTEROS = ["experimental/noche.html", "experimental/noche.js", "experimental/nhi.js", "experimental/radios/fondos.js"]
FUERA = [NOCHE + "recortes/a.png", "experimental/radios/fondos/a.jpg", "data/laboratorio_nhi/lascar_crater/recortes/a.png",
         "data/experimental_v2/Lascar.json", "otra/pagina.html"]
D = b'{"x": 1}'


def _manifiesto(tmp_path, nombres):
    ruta = tmp_path / "artifact.tar"
    with tarfile.open(ruta, "w") as t:
        for n in nombres:
            info = tarfile.TarInfo("./" + n)
            info.size = len(D)
            t.addfile(info, io.BytesIO(D))
    return V.manifiesto_desde_tar(ruta)


def test_que_entra_y_como(tmp_path):
    m = _manifiesto(tmp_path, LARGO + ENTEROS + FUERA)
    assert {n: x["tipo"] for n, x in m.items()} == {**dict.fromkeys(LARGO, "no_vacio"), **dict.fromkeys(ENTEROS, "completo")}


@pytest.mark.parametrize("vacio", [NOCHE + "serie.json", NOCHE + "estado.json", "experimental/noche.js", "experimental/areas/series.json"])
def test_servido_vacio_no_queda_en_verde(tmp_path, vacio):
    m = _manifiesto(tmp_path, ["index.html", "periodo.js"] + LARGO + ENTEROS)

    def bajar(malo):
        def f(nombre, tipo, intento):
            b = b"" if nombre == malo else D
            return {"status": 200, "error": None, **({"cuerpo": b} if tipo == "completo" else {"largo": len(b), "largo_real": len(b)})}
        return f
    correr = lambda malo: V.vigilar(m, bajar(malo), intentos=3, espera_s=0, dormir=lambda s: None, log=lambda *a: None)
    assert correr(None)["estado"] == "ok"
    r = correr(vacio)
    assert r["estado"] == "mal" and [p["archivo"] for p in r["problemas"]] == [vacio]


def test_todo_lo_que_piden_las_paginas_se_revisa():
    """Los archivos reales de experimental/, y las carpetas de laboratorio que nombra su código."""
    for f in EXP.rglob("*"):
        if f.suffix in (".html", ".js", ".css", ".json", ".geojson"):
            assert V._tipo("experimental/" + f.relative_to(EXP).as_posix(), V.CARPETAS_JSON), f.name
    codigo = "".join(p.read_text(encoding="utf-8") for p in sorted(EXP.glob("*.js")) + sorted(EXP.glob("*.html")))
    carpetas = set(re.findall(r"data/(laboratorio_\w+)/", codigo))
    assert {"laboratorio_nhi", "laboratorio_noche"} <= carpetas
    assert all(V._tipo(f"data/{c}/zona/serie.json", V.CARPETAS_JSON) for c in carpetas)
    noche = (EXP / "noche.js").read_text(encoding="utf-8")
    assert {V._tipo(NOCHE + n, V.CARPETAS_JSON) for n in re.findall(r'leer\("(\w+\.json)"\)', noche)} == {"no_vacio"}
