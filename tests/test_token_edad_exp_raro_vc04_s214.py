# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, VC-04): el aviso de vencimiento del EARTHDATA_TOKEN no se cae ni calla cuando el
campo `exp` del JWT viene en milisegundos o fuera de rango.

POR QUÉ. `scripts/token_edad.py` lee la fecha de vencimiento del token para avisar 10 días antes (en julio de 2026 el
token venció sin aviso y el NRT pasó 13 días sin datos, S123). El estándar del JWT (RFC 7519) pone `exp` en segundos,
pero si NASA lo emitiera en milisegundos el script fallaba: en Windows con OSError sin capturar (el paso queda rojo y
el paso que abre el issue no corre) y en Linux, donde corre el healthcheck, con un `desconocido` que no abre issue.
Un `exp` absurdo (1e20) daba OverflowError en las dos plataformas. En ningún caso llegaba el aviso. Ahora un `exp`
que en segundos caería después del año 5138 se lee como milisegundos (un token de 60 días no puede vencer en el año
5000), y cualquier otro valor que la plataforma no pueda convertir queda como `desconocido` sin excepción.

Tokens sintéticos; nunca el token real (A71).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría antes del arreglo? Sí: contra origin/main las de milisegundos fallan
(OSError en Windows, None en Linux) y las de fuera de rango lanzan OverflowError. (2) ¿Podría pasar sin mirar nada?
No: el control con `exp` en segundos sigue exigiendo la fecha exacta, y la de milisegundos exige el estado correcto
(`renovar` a 5 días, `ok` a 30), no sólo que no haya excepción.
"""
import base64
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import token_edad  # noqa: E402
from scripts.token_edad import estado_token, vencimiento_jwt  # noqa: E402

AHORA = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def _jwt_exp(exp):
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f"{b({'alg': 'RS256', 'typ': 'JWT'})}.{b({'exp': exp, 'uid': 'x'})}.firma"


def test_control_exp_en_segundos_sigue_igual():
    vence = AHORA + timedelta(days=30)
    assert vencimiento_jwt(_jwt_exp(int(vence.timestamp()))) == vence


@pytest.mark.parametrize("dias,estado", [(30, "ok"), (5, "renovar"), (-1, "vencido")])
def test_exp_en_milisegundos_da_la_fecha_y_el_estado(dias, estado):
    vence = AHORA + timedelta(days=dias)
    ms = int(vence.timestamp()) * 1000
    assert vencimiento_jwt(_jwt_exp(ms)) == vence
    r = estado_token(_jwt_exp(ms), AHORA)
    assert r["estado"] == estado and r["dias_restantes"] == float(dias)


@pytest.mark.parametrize("exp", [10 ** 20, 10 ** 30, 1e300, -(10 ** 20)])
def test_exp_fuera_de_rango_es_desconocido_sin_excepcion(exp):
    r = estado_token(_jwt_exp(exp), AHORA)
    assert r == {"estado": "desconocido", "vence_utc": None, "dias_restantes": None}


def test_main_no_se_cae_con_exp_en_milisegundos(tmp_path, monkeypatch, capsys):
    """El paso `token` del healthcheck corre main(): tiene que terminar en 0 y escribir el estado."""
    ms = int((datetime.now(timezone.utc) + timedelta(days=5)).timestamp()) * 1000
    salida = tmp_path / "github_output"
    monkeypatch.setenv("EARTHDATA_TOKEN", _jwt_exp(ms))
    monkeypatch.setenv("GITHUB_OUTPUT", str(salida))
    assert token_edad.main() == 0
    escrito = salida.read_text(encoding="utf-8")
    assert "estado=renovar" in escrito
    assert _jwt_exp(ms) not in capsys.readouterr().out + escrito  # el token nunca se imprime
