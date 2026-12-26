"""A-308 (auditoría S213): las listas de volcanes del frontend van de norte a sur.

POR QUÉ. El tablero ofrece «Norte a sur» y el mosaico dice «norte → sur»; el turno lee las tarjetas de arriba abajo
como un recorrido del arco volcánico. La vista diaria (`diario.html`) arma sus tarjetas en el orden de su lista
`TIER_A`, que tenía a Isluga (el más al norte de los 11) al final, después de Chaitén. En `index.html` la lista
`VOLCANOES_ALL` tenía a Lonquimay (-38,38) antes que Tolhuaca (-38,31); hoy las tarjetas y el selector se ordenan por
latitud y no se nota, pero cualquier vista nueva que recorra la lista tal cual heredaría el error.

Se compara la latitud escrita en cada lista: cada volcán debe estar al sur (latitud menor o igual) del anterior.
"""
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"

LISTAS = [
    ("volcanes.js", "const VOLCANOES_ALL = ["),   # S221: la lista de index.html y mosaico.html (antes, una en cada una)
    ("diario.html", "const TIER_A = ["),
    # S215 (s215-lab): el Laboratorio (frontend/experimental/index.html) tenía el mismo par Lonquimay antes de Tolhuaca.
    ("experimental/serie-detenida.html", "const VOLCANOES = ["),
]
RE_VOLCAN = re.compile(r'name:\s*"(\w+)".*?\blat:\s*(-?\d+(?:\.\d+)?)')


def _lista(archivo, inicio):
    html = (FRONT / archivo).read_text(encoding="utf-8")
    i = html.index(inicio)
    j = html.index("\n];", i)
    return [(m.group(1), float(m.group(2))) for m in RE_VOLCAN.finditer(html[i:j])]


def _fuera_de_orden(vols):
    return [(a, la, b, lb) for (a, la), (b, lb) in zip(vols, vols[1:]) if lb > la]


@pytest.mark.parametrize("archivo,inicio", LISTAS, ids=[a for a, _ in LISTAS])
def test_lista_de_volcanes_norte_a_sur(archivo, inicio):
    vols = _lista(archivo, inicio)
    assert len(vols) >= 11, f"{archivo}: sólo {len(vols)} volcanes leídos (instrumento muerto)"
    malos = _fuera_de_orden(vols)
    assert not malos, f"{archivo}: pares fuera de orden norte a sur (el segundo está más al norte): {malos}"


def test_control_detecta_un_par_invertido():
    assert _fuera_de_orden([("Chaiten", -42.8), ("Isluga", -19.2)]) == [("Chaiten", -42.8, "Isluga", -19.2)]
    assert _fuera_de_orden([("Isluga", -19.2), ("Chaiten", -42.8)]) == []
