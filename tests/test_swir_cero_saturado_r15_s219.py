# -*- coding: utf-8 -*-
"""Un cero del piso A con píxeles saturados en la caja no descarta calor (R15FAC-115 = F4-401, decisión 2 del acta
de la ronda 15 de Codex, aprobada por Nicolás el 2026-12-11).

POR QUÉ. Sobre lava muy caliente el detector de OLI se sobresatura: la banda 7 (y a veces la 6) llega con un DN bajo y
el bit de saturación de QA_RADSAT encendido. El lector convierte ese DN como reflectancia normal y el piso A, que por
decisión escrita no mira las máscaras de saturación (D-A11 de `swir/detector_piso_a.py`), no lo alerta: en La Palma
(Landsat 8, 2021-10-28) quedaron sin alerta los píxeles del centro de la boca. Si la escena entera da 0, la página la
rotulaba «sin alerta con la caja despejada», que el operador lee como «miramos y no hay calor». El detector no cambia:
sólo el rótulo. Un cero con `calidad.pix_saturados` mayor que 0 pasa a «cero que no descarta calor», como ya hace el
piso B con su advertencia `saturado`.

QUÉ CUENTA `pix_saturados`. `swir/correr.py::_calidad` une las máscaras `saturado_nir`, `saturado_swir1` y
`saturado_swir2` del lector (Landsat: bits 4, 5 y 6 de QA_RADSAT, B5, B6 y B7; Sentinel-2: valor SATURATED o capa
L1A de B8A, B11 y B12) dentro de los píxeles válidos. Son las tres bandas que lee el piso A (rho8a, rho11, rho12), así
que una saturación en cualquiera de ellas puede torcer sus pruebas. El umbral es «más de 0», sin número inventado,
igual que la nube y el dato parcial.

Medido al escribir esto (`impacto.py` de la sesión, sobre `data/swir/` de origin/main, 112 escenas): de 102 ceros del
piso A, 14 traen píxeles saturados y los 14 ya eran dudosos por nube; el cambio no mueve hoy ningún rótulo publicado.

Línea base roja (S219, origin/main a2bd325f7): sin el motivo de saturación en `motivoCeroDudoso`, fallan las pruebas
del cero saturado (de punta a punta y en las dos marcas) y la del texto de la página; los controles pasan.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

from swir import correr as C
from swir.detector_piso_a import detectar

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "frontend" / "swir.js"
HTML = RAIZ / "frontend" / "swir.html"

NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")

LIMPIA = {"pix_total": 3600, "pix_validos": 3600, "frac_nube_caja": 0}


def _marcas(escenas):
    """[tipo, texto] de marcaPisoA y de marcaBandaB(swir1) para cada escena, con la misma lógica que usa la página."""
    prog = (f"const S = require({json.dumps(JS.as_posix())});\n"
            f"const es = {json.dumps(escenas)};\n"
            "process.stdout.write(JSON.stringify(es.map(e => { const a = S.marcaPisoA(e);"
            " const b = e.piso_b ? S.marcaBandaB(e, 'swir1') : null;"
            " return [a.tipo, a.texto, b && b.tipo, b && b.texto]; })));")
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _escena(sat_swir=None, caliente=False):
    """Caja sintética de 60 x 60 píxeles despejada y válida (el arreglo del verificador de la ronda 15, p20.py)."""
    rng = np.random.default_rng(0)
    forma = (60, 60)
    r8a = 0.30 + 0.01 * rng.standard_normal(forma)
    r11 = 0.15 + 0.01 * rng.standard_normal(forma)
    r12 = 0.10 + 0.01 * rng.standard_normal(forma)
    if caliente:  # píxel caliente medido: rho11 y rho12 sobre 1, sin saturar
        r11[30, 30], r12[30, 30] = 1.5, 1.6
    sat = np.zeros(forma, bool)
    if sat_swir:  # SWIR1 y SWIR2 marcadas saturadas con reflectancia baja (la firma de la sobresaturación)
        sat[30, 30] = True
    return NS(nir=r8a, swir1=r11, swir2=r12, valido=np.ones(forma, bool), pixel_m=30.0,
              pixel_a_latlon=lambda f, c: (-36.0 - f * 1e-4, -71.0 + c * 1e-4),
              saturado_nir=np.zeros(forma, bool), saturado_swir1=sat, saturado_swir2=sat.copy(),
              nube=np.zeros(forma, bool), meta={})


def _registro(esc):
    """Lo que la página recibe de esa escena: el piso A del detector y la calidad del flujo, sin tocar ninguno."""
    return {"error": None, "plataforma": "Landsat-8", "piso_a": detectar(esc), "calidad": C._calidad(esc)}


@NODE
def test_cero_con_swir_saturadas_no_es_cero_limpio_de_punta_a_punta():
    sat, caliente, fria = _registro(_escena(sat_swir=True)), _registro(_escena(caliente=True)), _registro(_escena())
    # El detector no cambia (D-A11): la saturación con reflectancia baja da 0 y el flujo cuenta 1 píxel saturado.
    assert sat["piso_a"]["n_pix_alerta"] == 0 and sat["calidad"]["pix_saturados"] == 1
    assert caliente["piso_a"]["n_pix_alerta"] == 1 and caliente["calidad"]["pix_saturados"] == 0
    assert fria["piso_a"]["n_pix_alerta"] == 0 and fria["calidad"]["pix_saturados"] == 0
    out = _marcas([sat, caliente, fria])
    assert out[0][:2] == ["cero_dudoso", "0 (1 píxel saturado)"]
    # controles: el píxel caliente medido sigue en alerta y el cero sin saturados con la caja despejada sigue limpio
    assert out[1][:2] == ["alerta", "1"]
    assert out[2][:2] == ["cero", "0"]


def _saturar(esc, banda, valido=True):
    """Marca saturado el píxel (10, 10) sólo en `banda`; con valido=False lo deja además fuera del dato válido."""
    m = np.zeros(esc.valido.shape, bool)
    m[10, 10] = True
    setattr(esc, f"saturado_{banda}", m)
    if not valido:
        esc.valido = esc.valido.copy()
        esc.valido[10, 10] = False
    return esc


@NODE
def test_cuenta_saturacion_de_cada_banda_del_piso_a_y_solo_en_pixeles_validos():
    # Verificador de #1288 (hallazgo 4): la cuenta une NIR, SWIR1 y SWIR2 y sólo dentro de `valido`. Con la saturación
    # en una sola banda, quitar esa banda de la unión deja el cero limpio; un píxel saturado fuera del dato válido
    # (relleno u ocluido) no se midió y no cuenta (su ausencia ya la dice el motivo «dato en N % de la caja»).
    regs = [_registro(_saturar(_escena(), b)) for b in ("nir", "swir1", "swir2")]
    invalido = _registro(_saturar(_escena(), "swir2", valido=False))
    assert [r["calidad"]["pix_saturados"] for r in regs + [invalido]] == [1, 1, 1, 0]
    assert all(r["piso_a"]["n_pix_alerta"] == 0 for r in regs + [invalido])
    out = _marcas(regs + [invalido])
    assert [o[:2] for o in out[:3]] == [["cero_dudoso", "0 (1 píxel saturado)"]] * 3
    # el inválido ya es dudoso por dato parcial, no por saturación (lo que lo separa es pix_saturados 0, arriba)
    assert out[3][0] == "cero_dudoso" and "saturado" not in out[3][1]


@NODE
def test_el_motivo_cuenta_los_saturados_y_no_inventa_uno_sin_el_campo():
    c = lambda **k: {"error": None, "piso_a": {"n_pix_alerta": k.pop("n", 0)}, "calidad": {**LIMPIA, **k}}
    out = _marcas([c(pix_saturados=0), c(pix_saturados=1), c(pix_saturados=66), c(), c(pix_saturados=None),
                   c(n=5, pix_saturados=66), c(pix_saturados=66, frac_nube_caja=0.4)])
    assert [o[:2] for o in out] == [
        ["cero", "0"], ["cero_dudoso", "0 (1 píxel saturado)"], ["cero_dudoso", "0 (66 píxeles saturados)"],
        # un registro sin el campo no trae evidencia de saturación: no se inventa un motivo
        ["cero", "0"], ["cero", "0"],
        # una alerta con saturados sigue siendo alerta: el número no cambia
        ["alerta", "5"],
        # con nube y saturados se dice la nube primero, como antes: ningún rótulo publicado cambia de texto
        ["cero_dudoso", "0 (con nube)"]]


@NODE
def test_los_dos_pisos_rotulan_igual_el_cero_saturado():
    # La misma escena no puede dar un cero limpio en un piso y dudoso en el otro (re-verificación de #1264, F1).
    e = {"error": None, "plataforma": "Landsat-9", "piso_a": {"n_pix_alerta": 0},
         "calidad": {**LIMPIA, "pix_saturados": 3},
         "piso_b": {"swir1": {"n_pix": 0, "radiancia_w_m2_sr_um": 0, "mu": 1.2}, "advertencias": [],
                    "n_pix_dudosos_planck": 0}}
    out = _marcas([e, {**e, "calidad": {**LIMPIA, "pix_saturados": 0}}])
    assert out[0] == ["cero_dudoso", "0 (3 píxeles saturados)", "cero_dudoso", "0 (sin píxeles; 3 píxeles saturados)"]
    assert out[1] == ["cero", "0", "cero", "0 (sin píxeles)"]


def test_la_leyenda_y_el_resumen_nombran_la_saturacion():
    js, html = JS.read_text(encoding="utf-8"), HTML.read_text(encoding="utf-8")
    assert "dato parcial o con píxeles saturados: no descarta calor" in html
    assert "dudosas (nube, sin máscara de nube, dato parcial o saturación)" in js and "cuenta.sin_dato ?" in js
