# -*- coding: utf-8 -*-
"""S220: en las pasadas VIIRS 375 con muestras I04 llevadas al techo, el record guarda también la cifra con el valor
del archivo (diag_codigo_mirova.vrp_mw_valor_archivo).

POR QUÉ. Desde S217 (enable_v375_saturadas_al_techo, producción) la muestra I04 saturada entra al remuestreo con el
techo del sensor (TECHO_I04_W) y el record publica esa cifra, que es la que reproduce a MIROVA. La radiancia que guarda
el L1B (lo que el detector alcanzó a contar) da otra cifra, que ningún record guardaba: el tablero avisa la saturación
pero no podía mostrarla al lado. Reprocesar para tenerla fue aprobado por Nicolás el 2026-12-12. Producción sigue
publicando con el techo: el campo nuevo es sólo diagnóstico, no entra en la detección ni en vrp_mw.

Qué fija esta prueba, con el recorte real de Nevados de Chillán del 2026-12-03 19:42 (el de
tests/test_v375_saturadas_al_techo_s217.py):
  1. con saturadas al techo, vrp_mw sigue siendo la cifra con el techo y el campo nuevo vale exactamente el vrp_mw del
     mismo gránulo corrido sin el techo (el valor del archivo);
  2. el campo es lo único que cambia: el record sin él es el de la corrida con el techo de siempre (mismos píxeles,
     clase, posición, cúmulo);
  3. sin muestras al techo (bits borrados), sin quality_flags, con el flag apagado o en VIIRS 750 y MODIS, el campo no
     aparece;
  4. si la corrida con el valor del archivo no detecta nada, el campo vale 0,0 (no se omite: «sin alerta» es dato).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline import profile as PERFIL  # noqa: E402
import test_v375_saturadas_al_techo_s217 as S217  # noqa: E402  (recorte real armado como L1B y su lector)

CLAVE = "vrp_mw_valor_archivo"


def _json(rec):
    return json.loads(json.dumps(rec, default=float))


@pytest.fixture(scope="module")
def l1b_real(tmp_path_factory):
    return S217._l1b_real(tmp_path_factory.mktemp("real_s220"))


def _correr(monkeypatch, l1b, geo, flag, familia="VIIRS375"):
    monkeypatch.setattr(PERFIL, S217.FLAG, flag, raising=False)
    return _json(S217._correr(l1b, geo, familia=familia))


def test_con_saturadas_guarda_la_cifra_del_archivo(l1b_real, monkeypatch):
    archivo = _correr(monkeypatch, *l1b_real, flag=False)
    techo = _correr(monkeypatch, *l1b_real, flag=True)
    assert techo["vrp_mw"] == pytest.approx(S217.CON_TECHO["vrp_mw"], abs=0.01)      # lo publicado no cambia
    assert archivo["vrp_mw"] == S217.PUBLICADO["vrp_mw"]                              # control: 43,663 sin techo
    assert techo["diag_codigo_mirova"][CLAVE] == archivo["vrp_mw"]


def test_el_campo_es_lo_unico_que_cambia(l1b_real, monkeypatch):
    techo = _correr(monkeypatch, *l1b_real, flag=True)
    assert techo["diag_codigo_mirova"].pop(CLAVE) is not None
    assert techo["n_anomalous_pixels"] == S217.CON_TECHO["n"]
    # la corrida con el valor del archivo no deja rastro: ni sus píxeles, ni su cúmulo, ni su temperatura
    archivo = _correr(monkeypatch, *l1b_real, flag=False)
    assert techo["anomaly_pixels"] != archivo["anomaly_pixels"]
    assert techo["primary_cluster"] != archivo["primary_cluster"]
    assert techo["t_max_k"] != archivo["t_max_k"]


def test_sin_saturadas_no_aparece(tmp_path, monkeypatch):
    l1b, geo = S217._l1b_real(tmp_path, sin_saturadas=True)
    rec = _correr(monkeypatch, l1b, geo, flag=True)
    assert rec["diag_codigo_mirova"]["px_saturados_al_techo"] == 0
    assert CLAVE not in rec["diag_codigo_mirova"]


def test_flag_apagado_no_aparece(l1b_real, monkeypatch):
    assert CLAVE not in _correr(monkeypatch, *l1b_real, flag=False)["diag_codigo_mirova"]


def test_sin_quality_flags_no_aparece(l1b_real, monkeypatch):
    l1b, geo = l1b_real
    rad = MV.leer_radiancia_l1b(l1b, bandas=("I04", "I05"))
    rad = {k: v for k, v in rad.items() if k in ("I04", "I05")}
    lat, lon, ang = MV.leer_geo_l1b(geo)
    monkeypatch.setattr(PERFIL, S217.FLAG, True, raising=False)
    rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, S217.VOLC, S217.V_LAT, S217.V_LON, S217.INNER, "VIIRS_NOAA21",
                                  familia="VIIRS375")
    assert CLAVE not in rec["diag_codigo_mirova"]


@pytest.mark.parametrize("familia", ("VIIRS750", "MODIS"))
def test_otras_familias_no_aparece(l1b_real, monkeypatch, familia):
    assert CLAVE not in _correr(monkeypatch, *l1b_real, flag=True, familia=familia)["diag_codigo_mirova"]


def test_sin_deteccion_con_el_archivo_vale_cero(l1b_real, monkeypatch):
    """Si sin el techo el detector no alerta nada, el campo es 0,0 y no falta. Se fuerza envolviendo procesar_grilla:
    su segunda llamada (la del valor del archivo) devuelve vrp_mw 0,0; la primera (la publicada) queda intacta."""
    real = MV.procesar_grilla
    vistas = []

    def falso(m13g, *a, **k):
        rec = real(m13g, *a, **k)
        vistas.append(rec["vrp_mw"])
        if len(vistas) == 2:          # la segunda corrida es la del valor del archivo
            rec = dict(rec, vrp_mw=0.0)
        return rec

    monkeypatch.setattr(MV, "procesar_grilla", falso)
    rec = _correr(monkeypatch, *l1b_real, flag=True)
    assert len(vistas) == 2
    assert rec["vrp_mw"] == pytest.approx(S217.CON_TECHO["vrp_mw"], abs=0.01)
    assert rec["diag_codigo_mirova"][CLAVE] == 0.0
