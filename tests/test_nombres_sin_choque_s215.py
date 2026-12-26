"""S215, decisión 16 del acta de la auditoría S213 (A-306, F-802): ningún nombre visible contiene el de otro volcán.

POR QUÉ. Con la etapa 1 de los 87 (S212, #1195) entraron «Hornopirén» y «Yanteles» con tarjeta propia, y dos entradas
viejas seguían llamándose «Yate-Hornopirén» y «Corcovado-Yanteles». Por sus coordenadas esas entradas son Yate (a 0,8 km)
y Corcovado (a 0,6 km): el ranking SERNAGEOMIN 2023 separa Yate (posición 20) de Hornopirén (29) y Corcovado (57) de
Yanteles (38). Un aviso «hay calor en Hornopirén» quedaba ambiguo entre dos tarjetas. Nicolás aprobó los nombres Yate y Corcovado.

QUÉ CAMBIA Y QUÉ NO. Cambia sólo el nombre que ve el operador (`display_name` de volcanoes.yaml y `display` de las dos
vistas del tablero que listan la sombra). La clave interna (`YateHornopiren`, `CorcovadoYanteles`) NO cambia: es el
nombre de los archivos de datos (sombra_34, historia_34, cobertura, experimental, mirova_equivalent, frontend/agua), de
la grilla en pipeline/grillas_mirova.yaml y de la matriz de sombra-34.yml y barrido-huecos.yml. Renombrarla obligaría a
mover la serie publicada y arriesga partirla si una corrida en curso escribe el archivo viejo; el operador no la ve.

QUÉ VIGILA. (1) Los nombres nuevos en las tres vistas. (2) Que ningún nombre visible del tablero contenga entero, como
palabras, el nombre visible de otro volcán (A92: por palabras, no por subcadena). Esto caza también un choque futuro,
como «Macá-Cay» si la etapa 2 suma un «Cay». (3) Que la serie siga llegando a la tarjeta con el nombre nuevo: la entrada
del tablero que se muestra «Yate» lee la clave cuyos archivos de datos existen y tienen records, y esa clave sigue en la
matriz de la sombra.
"""
import json
import re
import unicodedata
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
RENOMBRES = {"YateHornopiren": "Yate", "CorcovadoYanteles": "Corcovado"}
VISTAS = ("frontend/volcanes.js", "frontend/experimental/serie-detenida.html")   # S221: la lista de index.html está en volcanes.js
ENTRADA = re.compile(r'\{ name: "(\w+)",\s*display: "([^"]+)"')


def _yaml():
    return {v["name"]: v for v in yaml.safe_load((REPO / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}


def _vista(ruta):
    return dict(ENTRADA.findall((REPO / ruta).read_text(encoding="utf-8")))


def _palabras(nombre):
    s = unicodedata.normalize("NFKD", nombre.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", s)


def _contiene(largo, corto):
    a, b = _palabras(largo), _palabras(corto)
    return any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1))


@pytest.mark.parametrize("clave,nombre", sorted(RENOMBRES.items()))
def test_volcanoes_yaml_lleva_el_nombre_nuevo(clave, nombre):
    assert _yaml()[clave]["display_name"] == nombre


@pytest.mark.parametrize("ruta", VISTAS)
@pytest.mark.parametrize("clave,nombre", sorted(RENOMBRES.items()))
def test_tablero_lleva_el_nombre_nuevo(ruta, clave, nombre):
    assert _vista(ruta).get(clave) == nombre, (ruta, clave)


@pytest.mark.parametrize("ruta", VISTAS)
def test_ningun_nombre_visible_contiene_el_de_otro_volcan(ruta):
    vista = _vista(ruta)
    choques = sorted((a, vista[a], b, vista[b]) for a in vista for b in vista
                     if a != b and _contiene(vista[a], vista[b]))
    assert not choques, choques


def test_el_detector_de_choques_ve_los_choques_de_antes():
    """Control positivo (A110): con los nombres de antes de S215 el predicado tiene que encontrar los dos choques, y no
    tiene que confundir palabras sueltas compartidas (San Pedro y San José; Cordón Caulle y Cordón Cenizos)."""
    assert _contiene("Yate-Hornopirén", "Hornopirén")
    assert _contiene("Corcovado-Yanteles", "Yanteles")
    assert not _contiene("San Pedro", "San José")
    assert not _contiene("Puntiagudo-Cordón Cenizos", "Puyehue-Cordón Caulle")
    assert not _contiene("Yate", "Hornopirén") and not _contiene("Corcovado", "Yanteles")


@pytest.mark.parametrize("clave,nombre", sorted(RENOMBRES.items()))
def test_la_serie_sigue_llegando_a_la_tarjeta_con_el_nombre_nuevo(clave, nombre):
    """La tarjeta «Yate» lee data/sombra_34/<clave>.json y la historia de data/historia_34/<clave>.json (index.html:
    allData[v.name], Historia34.unirEnDatos(v.name, ...)). Si alguien renombrara la clave en el tablero sin mover los
    archivos, la tarjeta quedaría vacía: aquí falla."""
    vista = _vista("frontend/volcanes.js")   # S221: la lista de index.html
    claves = [k for k, d in vista.items() if d == nombre]
    assert claves == [clave]
    for carpeta in ("sombra_34", "historia_34"):
        ruta = REPO / "data" / carpeta / f"{clave}.json"
        assert ruta.is_file(), ruta
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        assert len(datos["records"]) > 100, (carpeta, clave)
    for wf in ("sombra-34.yml", "barrido-huecos.yml"):
        assert re.search(r"\b%s\b" % clave, (REPO / ".github" / "workflows" / wf).read_text(encoding="utf-8")), wf
    assert clave in yaml.safe_load((REPO / "pipeline" / "grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"]
