# -*- coding: utf-8 -*-
"""S231 (ronda 16 de Codex, R16FAD-108): la revisión del sitio servido mira también los JSON que S230 agregó al sitio.

POR QUÉ. #1380 y #1381 agregaron al despliegue dos salidas que lee el sitio: `data/marcas_preliminares.json` (las
marcas «sin réplica», agua y borde de las detecciones de los volcanes preliminares, que lee index.html) y
`data/archivo/*.json` (el archivo de detecciones que lee archivo.html). `scripts/vigilar_pages_servido.py` sólo revisa
los JSON de cinco carpetas (data/mirova_equivalent, data/mirova, data/alerts, data/cobertura, data/serie): si Pages
sirviera vacíos esos dos, la revisión quedaba en verde sin pedirlos, y en index.html las marcas desaparecen sin
aviso (el tablero vuelve en silencio a su tabla fija). La ronda 16 de Codex lo mostró con un sitio simulado y su
verificador Claude lo confirmó.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el defecto? Sí: sobre el código anterior, el manifiesto no trae
ninguno de los dos y la revisión con ellos servidos vacíos da «ok» (las dos pruebas de abajo caen). (2) ¿Podría dar
verde sin mirar nada? No: la prueba exige que esos archivos se pidan y que un largo 0 sea problema; un JSON de otra
carpeta que no lee el tablero sigue fuera (control). Sin red: la descarga se inyecta.

Fuera de alcance, a propósito: si el artefacto NO trae esos archivos (su generación falló, y el workflow publica igual
con un aviso), esta revisión no lo ve, porque arma su lista desde el artefacto (V16-C-701 del verificador). Convertir
esa ausencia en falla cambia la regla «si falla, el sitio se publica igual» y se decide en el acta de la ronda 16.
"""
import io
import sys
import tarfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import vigilar_pages_servido as V  # noqa: E402

INDEX = b"<html><script src='periodo.js'></script></html>"
PERIODO = b"const Periodo = {};\n" * 50
JSON = b'{"x": 1}'
MARCAS = "data/marcas_preliminares.json"
ARCHIVO_INDICE = "data/archivo/indice.json"
ARCHIVO_VOLCAN = "data/archivo/Lascar.json"


def _tar(tmp_path, miembros):
    ruta = tmp_path / "artifact.tar"
    with tarfile.open(ruta, "w") as t:
        for nombre, datos in miembros.items():
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            t.addfile(info, io.BytesIO(datos))
    return ruta


def _artefacto(tmp_path):
    return _tar(tmp_path, {
        "./index.html": INDEX,
        "./periodo.js": PERIODO,
        "./" + MARCAS: JSON,
        "./" + ARCHIVO_INDICE: JSON,
        "./" + ARCHIVO_VOLCAN: JSON,
        "./data/otra_cosa.json": JSON,
        "./data/archivo/sub/z.json": JSON,
    })


def test_manifiesto_incluye_marcas_y_archivo_por_largo(tmp_path):
    m = V.manifiesto_desde_tar(_artefacto(tmp_path))
    for nombre in (MARCAS, ARCHIVO_INDICE, ARCHIVO_VOLCAN):
        assert m.get(nombre) == {"bytes": len(JSON), "sha256": None, "tipo": "no_vacio"}, nombre
    # control: un JSON que el sitio no lee, o una subcarpeta, sigue fuera
    assert "data/otra_cosa.json" not in m
    assert "data/archivo/sub/z.json" not in m


def test_marcas_o_archivo_servidos_vacios_no_quedan_en_verde(tmp_path):
    m = V.manifiesto_desde_tar(_artefacto(tmp_path))
    pedidos = []

    def bajar(nombre, tipo, intento):
        pedidos.append(nombre)
        if nombre in (MARCAS, ARCHIVO_INDICE):
            return {"status": 200, "largo": 0, "error": None}
        if tipo == "completo":
            return {"status": 200, "cuerpo": INDEX if nombre == "index.html" else PERIODO, "error": None}
        return {"status": 200, "largo": len(JSON), "error": None}

    r = V.vigilar(m, bajar, intentos=3, espera_s=0, dormir=lambda _s: None, log=lambda *_: None)
    assert MARCAS in pedidos and ARCHIVO_INDICE in pedidos
    assert r["estado"] == "mal", r
    problemas = " ".join(str(p) for p in r["problemas"])
    assert MARCAS in problemas and ARCHIVO_INDICE in problemas
