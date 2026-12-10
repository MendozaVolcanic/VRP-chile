# -*- coding: utf-8 -*-
"""S216 (R13FAA-106 de la ronda 13 de Codex, decisión 1 del acta aprobada por Nicolás el 2026-12-09): el corte de
reflejo solar de 12 grados queda fijo.

POR QUÉ. De día el Sol puede reflejarse en el suelo, en agua o en hielo hacia el sensor (reflejo especular) y producir
una anomalía en el infrarrojo medio que no es calor volcánico. MIROVA descarta la escena entera cuando el ángulo de
reflejo es menor que 12 grados: «sunglint < 12» en MIROVA_VIIRS750_hotspot_detection.m l. 87-89 (código operacional del
OSF, D34). La vía hace lo mismo en `detectar_mirova` (`pipeline/mirova_v750_codigo.py`, primera línea del detector), y la
comparten los tres sensores. Desde S216 el día de VIIRS está encendido en producción, así que ese corte decide qué se
publica de día. Hasta esta prueba ninguna lo fijaba: con «sunglint < 11» pasaban las 250 pruebas de los 7 archivos que
mencionan el reflejo (verificador de la ronda 13, `pytest_mutante_glint11.txt`), y en los datos reales hay 2 pasadas
diurnas rechazadas a 11,5 grados (y una a 12,0) que con ese cambio habrían entrado a la detección de día.

Qué fija:
  1. el número del .m es 12 y la comparación es estricta («<»), leídos del propio .m;
  2. a 11,99, 11,9 y 11,5 grados la escena se rechaza con motivo «sunglint» aunque traiga una anomalía clara; a 12,0 y a
     12,1 grados la misma escena se detecta. Así muere un corte corrido a 11 o a 13 y un «<» cambiado por «<=»;
  3. un reflejo no finito (NaN) también rechaza, como en el .m («~isfinite(sunglint)»);
  4. el rechazo vale de día y de noche (el .m no mira dayflag para esto).
No cambia el detector: es sólo una prueba.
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

CORTE_M = 12.0   # .m l. 87: «if ~isfinite(sunglint) || sunglint < 12»
LADO = 21
T_FONDO_K = 280.0
NTI_ANOMALIA = -0.3   # sobre el NTI absoluto de día (-0,5) y de noche (-0,7): alerta directa en las dos ramas


def _escena():
    """Grilla 21 x 21 cerca de 280 K con ruido fijo y una celda central caliente (NTI -0,3), región 2 en el 7 x 7
    central. Sin el corte de reflejo, la celda es alerta directa de día y de noche."""
    t = T_FONDO_K + np.random.default_rng(216).normal(0.0, 0.5, (LADO, LADO))
    m15 = MV.temperatura_a_radiancia(t, MV.LAMBDA_M15)
    m13 = MV.temperatura_a_radiancia(t, MV.LAMBDA_M13)
    c = LADO // 2
    m13[c, c] = m15[c, c] * (1 + NTI_ANOMALIA) / (1 - NTI_ANOMALIA)
    box = np.ones((LADO, LADO))
    box[c - 3:c + 4, c - 3:c + 4] = 2
    return m13, m15, box


def test_el_corte_del_punto_m_es_doce_grados_estricto():
    texto = PUNTO_M.read_text(encoding="utf-8", errors="replace")
    hallado = re.findall(r"if\s+~isfinite\(sunglint\)\s*\|\|\s*sunglint\s*(<=?)\s*(\d+(?:\.\d+)?)", texto)
    assert hallado == [("<", "12")], hallado
    assert float(hallado[0][1]) == CORTE_M


@pytest.mark.parametrize("dayflag", [0, 1])
@pytest.mark.parametrize("angulo,rechaza", [
    (11.5, True),    # las dos pasadas reales a 11,5 grados (verificador r13): un corte de 11 las dejaría entrar
    (11.9, True),    # bajo el corte: mata el mutante «< 11»
    (11.99, True),   # a una centésima: mata un corte corrido por fracciones de grado
    (12.0, False),   # en el corte: no se rechaza (comparación estricta); mata «< 13» y «<= 12»
    (12.1, False),
])
def test_corte_de_reflejo_en_doce_grados(dayflag, angulo, rechaza):
    m13, m15, box = _escena()
    mascara, d = MV.detectar_mirova(m13, m15, box, dayflag, angulo, devolver_diag=True)
    c = LADO // 2
    if rechaza:
        assert d["motivo"] == "sunglint"
        assert not mascara.any()
    else:
        assert d["motivo"] is None
        assert mascara[c, c], "la misma escena sin reflejo debe detectar la celda caliente"


@pytest.mark.parametrize("dayflag", [0, 1])
def test_reflejo_no_finito_rechaza(dayflag):
    m13, m15, box = _escena()
    mascara, d = MV.detectar_mirova(m13, m15, box, dayflag, float("nan"), devolver_diag=True)
    assert d["motivo"] == "sunglint"
    assert not mascara.any()
