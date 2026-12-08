# -*- coding: utf-8 -*-
"""S215 (R8FV-113 de la ronda 8 de Codex, acta S213): los números del detector de día y de noche quedan fijos.

POR QUÉ. Desde S193 la vía procesa MODIS de día (`enable_daytime_modis: true`, D27 superada en MODIS), así que la rama
diurna del detector (`detectar_mirova`, `pipeline/mirova_v750_codigo.py`, .m l. 177-199) decide alertas publicadas.
Hasta S215 ninguna prueba fijaba sus números: cambiar el NTI absoluto de día de -0,5 a -0,6 dejaba verde toda la suite
(Codex r8 lo midió con 922 pruebas), y una regresión así cambiaría cuántas anomalías diurnas ve la vía sin aviso.

Qué fija, y contra qué:
  1. los siete números de cada rama (NTI absoluto, multiplicadores sigma de las regiones 1 y 2, pisos de contraste NTI
     y ETI de las dos regiones) son los de MIROVA_VIIRS750_hotspot_detection.m, leídos del propio .m del OSF;
  2. esos números llegan a las DOS pasadas contextuales (un espía sobre `_pasada_contextual`);
  3. el NTI absoluto se usa de verdad: una celda a NTI -0,55 es alerta directa de noche y no de día, una a -0,45 lo es
     de día; una a -0,75 no lo es de noche y una a -0,65 sí. Así muere un umbral corrido hacia cualquiera de los lados.
Mutaciones comprobadas al escribirla (descripción del PR #1238): una por constante de cada rama, el NTI absoluto
corrido 0,01 y 0,1 hacia cada lado y el cruce de ramas; todas mueren.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from pipeline import mirova_v750_codigo as MV  # noqa: E402

PUNTO_M = REPO / "experiments/_s158_d17_diseno/osf_codigo_mirova/MIROVA_VIIRS750_hotspot_detection.m"

# Orden de la tupla del detector: (u_abs, s1, s2, n1, n2, e1, e2). Valores del .m l. 177-199.
NOCHE = (-0.7, 10, 5, 0.02, 0.003, 0.01, 0.003)
DIA = (-0.5, 15, 15, 0.02, 0.02, 0.02, 0.02)
NOMBRES_M = ("absoluteNTIthreshold", "sigmaMultiplierROI1", "sigmaMultiplierROI2", "minimumNTIcontrastROI1",
             "minimumNTIcontrastROI2", "minimumETIcontrastROI1", "minimumETIcontrastROI2")

LADO = 21
T_FONDO_K = 280.0


def _valores_del_m():
    """Las dos ramas del `if dayflag == 0 ... else ... end` del .m, como dos tuplas en el orden de NOMBRES_M."""
    texto = PUNTO_M.read_text(encoding="utf-8", errors="replace")
    bloque = re.search(r"if dayflag == 0(.*?)\n\s*else(.*?)\n\s*end", texto, re.S)
    assert bloque, "no se encontró el bloque dayflag del .m"
    ramas = []
    for cuerpo in bloque.groups():
        vals = {}
        for nombre, valor in re.findall(r"(\w+)\s*=\s*(-?[\d.]+)\s*;", cuerpo):
            vals[nombre] = float(valor)
        ramas.append(tuple(vals[n] for n in NOMBRES_M))
    return ramas[0], ramas[1]


def _escena(nti_celda=None):
    """Grilla 21 x 21 cerca de 280 K (ruido fijo de 0,5 K para que la regresión del ETI esté bien condicionada; NTI
    cerca de -0,93), región 2 en el 7 x 7 central. nti_celda pone la celda central a ese NTI subiendo sólo M13
    (m13 = m15 (1 + nti) / (1 - nti))."""
    t = T_FONDO_K + np.random.default_rng(215).normal(0.0, 0.5, (LADO, LADO))
    m15 = MV.temperatura_a_radiancia(t, MV.LAMBDA_M15)
    m13 = MV.temperatura_a_radiancia(t, MV.LAMBDA_M13)
    if nti_celda is not None:
        c = LADO // 2
        m13[c, c] = m15[c, c] * (1 + nti_celda) / (1 - nti_celda)
    box = np.ones((LADO, LADO))
    c = LADO // 2
    box[c - 3:c + 4, c - 3:c + 4] = 2
    return m13, m15, box


def test_los_numeros_fijados_aqui_son_los_del_punto_m():
    noche_m, dia_m = _valores_del_m()
    assert noche_m == pytest.approx(NOCHE, abs=0)
    assert dia_m == pytest.approx(DIA, abs=0)


@pytest.mark.parametrize("dayflag,esperado", [(0, NOCHE), (1, DIA)])
def test_las_dos_pasadas_reciben_los_numeros_de_su_rama(monkeypatch, dayflag, esperado):
    llamadas = []
    original = MV._pasada_contextual

    def espia(nti_roi, bt15, m15, excl, m0, m1, m2, excluidos, s1, s2, n1, n2, e1, e2, **kw):
        llamadas.append((s1, s2, n1, n2, e1, e2))
        return original(nti_roi, bt15, m15, excl, m0, m1, m2, excluidos, s1, s2, n1, n2, e1, e2, **kw)

    monkeypatch.setattr(MV, "_pasada_contextual", espia)
    m13, m15, box = _escena()
    _, d = MV.detectar_mirova(m13, m15, box, dayflag, 40.0, devolver_diag=True)
    assert d["motivo"] is None
    assert len(llamadas) == 2, "el detector corre dos pasadas contextuales"
    for args in llamadas:
        assert args == esperado[1:]


@pytest.mark.parametrize("dayflag,nti,es_absoluta", [
    (0, -0.75, False), (0, -0.65, True), (0, -0.55, True),   # noche: corte en -0,7
    (1, -0.55, False), (1, -0.45, True),                     # día: corte en -0,5
    # Verificador limpio S215: a ±0,005 del corte, para que también muera un corrimiento de 0,01 hacia cualquier lado.
    (0, -0.705, False), (0, -0.695, True),
    (1, -0.505, False), (1, -0.495, True),
])
def test_nti_absoluto_de_cada_rama_decide_la_alerta_directa(dayflag, nti, es_absoluta):
    m13, m15, box = _escena(nti_celda=nti)
    mascara, d = MV.detectar_mirova(m13, m15, box, dayflag, 40.0, devolver_diag=True)
    assert d["n_abs"] == (1 if es_absoluta else 0)
    if es_absoluta:
        assert mascara[LADO // 2, LADO // 2]
