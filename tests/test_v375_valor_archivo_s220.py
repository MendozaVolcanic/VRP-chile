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
  2. el campo es lo único que cambia: el record sin él es, clave por clave y con la miniatura, el que daba el código
     de antes de S220 (dorado de origin/main fd3b48482);
  3. sin muestras al techo (bits borrados), sin quality_flags, con el flag apagado o en VIIRS 750 y MODIS, el campo no
     aparece;
  4. si la corrida con el valor del archivo no detecta nada, el campo vale 0,0 (no se omite: «sin alerta» es dato);
  5. si esa corrida falla, la pasada se publica igual y el campo queda en null.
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
sys.path.insert(0, str(REPO / "tests" / "datos_s220_valor_archivo"))

from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline import profile as PERFIL  # noqa: E402
import test_v375_saturadas_al_techo_s217 as S217  # noqa: E402  (recorte real armado como L1B y su lector)

CLAVE = "vrp_mw_valor_archivo"
DATOS = REPO / "tests" / "datos_s220_valor_archivo"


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


def _igual_con_tolerancia(a, b, ruta="record"):
    """Igualdad clave por clave; los números con tolerancia relativa 1e-9 (el dorado se generó en Windows y la prueba
    corre también en el Linux del CI)."""
    if isinstance(a, dict):
        assert isinstance(b, dict) and sorted(a) == sorted(b), f"{ruta}: claves {sorted(a)} != {sorted(b)}"
        for k in a:
            _igual_con_tolerancia(a[k], b[k], f"{ruta}.{k}")
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), f"{ruta}: largo distinto"
        for i, (x, y) in enumerate(zip(a, b)):
            _igual_con_tolerancia(x, y, f"{ruta}[{i}]")
    elif isinstance(a, float) and isinstance(b, (int, float)) and not isinstance(b, bool):
        assert b == pytest.approx(a, rel=1e-9, abs=1e-12), f"{ruta}: {a} != {b}"
    else:
        assert a == b, f"{ruta}: {a!r} != {b!r}"


def test_el_campo_es_lo_unico_que_cambia(l1b_real, monkeypatch):
    """El record con el campo nuevo quitado es el de ANTES de S220, clave por clave y con la miniatura: el dorado se
    generó con el código de origin/main fd3b48482 (tests/datos_s220_valor_archivo/generar_dorado.py), no con el que se
    prueba, para que caiga si la segunda corrida deja rastro (píxeles, clase, posición, cúmulo, contadores de
    saturación, radiancia del llamador o la grilla que dibuja la miniatura)."""
    import base64
    import zlib
    import generar_dorado as GD  # noqa: E402  (tests/datos_s220_valor_archivo, en sys.path arriba)
    dorado = json.loads((DATOS / "dorado_base_fd3b48482.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(MV, "GENERAR_MINIATURA", True)
    monkeypatch.setattr(PERFIL, S217.FLAG, True, raising=False)
    rec = GD.normalizar(S217._correr(*l1b_real, familia="VIIRS375"))
    assert rec["diag_codigo_mirova"].pop(CLAVE) == pytest.approx(S217.PUBLICADO["vrp_mw"], abs=0.01)
    u8 = {}
    for nombre, r in (("rec", rec), ("dorado", dorado)):
        m = r["_miniatura"]
        u8[nombre] = np.frombuffer(zlib.decompress(base64.b64decode(m.pop("u8_zlib_b64"))), np.uint8)
    assert u8["rec"].shape == u8["dorado"].shape
    # la imagen se cuantiza a 0..255: tolerancia de 1 nivel por redondeo entre plataformas
    assert int(np.abs(u8["rec"].astype(int) - u8["dorado"].astype(int)).max()) <= 1
    _igual_con_tolerancia(dorado, rec)


def test_si_la_corrida_del_archivo_falla_la_pasada_se_publica(l1b_real, monkeypatch):
    """Un campo de diagnóstico no puede tumbar una pasada que se publica bien (mismo criterio que el lector del bit de
    saturación, verificador S191): si la segunda corrida lanza, el record sale con la cifra del techo y el campo en
    null («no se pudo calcular», distinto de 0,0, que es «calculado y sin alerta»)."""
    real = MV.procesar_grilla
    vistas = []

    def falla_la_segunda(*a, **k):
        vistas.append(1)
        if len(vistas) == 2:
            raise ValueError("falla forzada en la corrida del valor del archivo")
        return real(*a, **k)

    monkeypatch.setattr(MV, "procesar_grilla", falla_la_segunda)
    rec = _correr(monkeypatch, *l1b_real, flag=True)
    assert len(vistas) == 2
    assert rec["vrp_mw"] == pytest.approx(S217.CON_TECHO["vrp_mw"], abs=0.01)
    assert rec["n_anomalous_pixels"] == S217.CON_TECHO["n"]
    assert CLAVE in rec["diag_codigo_mirova"] and rec["diag_codigo_mirova"][CLAVE] is None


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
