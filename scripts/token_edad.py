# -*- coding: utf-8 -*-
"""Cuántos días le quedan al EARTHDATA_TOKEN (Fase 0, tarea 8c del plan de paridad).

POR QUÉ. El token de NASA Earthdata vive 60 días (docs/EARTHDATA_TOKEN_SETUP.md:12). En julio de
2026 venció sin aviso y el NRT pasó 13 días "verde" sin datos (S123). Nadie se entera de un
vencimiento hasta que ya pasó, así que hace falta un aviso ANTES.

Cómo. El token es un JWT: su parte central trae el campo `exp` (segundos UNIX) con la fecha de
vencimiento REAL. Se decodifica sin verificar la firma (no hace falta: sólo se lee una fecha) y sin
llamar a ninguna API. El plan proponía leer `updated_at` del secret, pero eso es la fecha en que
alguien lo pegó, no la de vencimiento, y exige un permiso sobre secrets que el token del workflow
no necesita tener.

SEGURIDAD: el valor del token nunca se imprime ni se escribe; sólo la fecha y los días.

Estados: `ok` (> DIAS_AVISO), `renovar` (<= DIAS_AVISO), `vencido` (< 0), `desconocido` (no hay
token o no es un JWT legible).
"""
from __future__ import annotations

import base64
import json
import os
import sys
from datetime import datetime, timezone

DIAS_AVISO = 10   # vida 60 días, rotar a los 50 (REGISTRO_CREDENCIALES.md, docs/EARTHDATA_TOKEN_SETUP.md:42)
# S214 (auditoría S213, VC-04). POR QUÉ: el JWT pone `exp` en segundos (RFC 7519), pero si llegara en milisegundos
# `fromtimestamp` fallaba (OSError en Windows; en Linux, donde corre el healthcheck, un año fuera de rango que quedaba
# como `desconocido`, sin issue) y el aviso no llegaba. 1e11 s es el año 5138: un token de 60 días no vence ahí, así que
# un `exp` mayor se lee como milisegundos. Guard: tests/test_token_edad_exp_raro_vc04_s214.py
EXP_MAX_SEGUNDOS = 10 ** 11


def leer_vencimiento(token: str) -> tuple[datetime | None, str | None]:
    """(fecha de vencimiento UTC del `exp`, None) o (None, causa por la que no se pudo leer)."""
    partes = (token or "").strip().split(".")
    if len(partes) != 3:
        return None, "el token no es un JWT (no tiene tres partes separadas por punto)"
    carga = partes[1] + "=" * (-len(partes[1]) % 4)
    try:
        exp = json.loads(base64.urlsafe_b64decode(carga.encode("ascii")))["exp"]
    except KeyError:
        return None, "el JWT no trae el campo exp"
    except (ValueError, TypeError):
        return None, "la parte central del JWT no se puede leer como objeto JSON"
    try:
        exp = int(exp)
    except (ValueError, TypeError, OverflowError):
        return None, "el campo exp no es un número entero finito"
    if exp > EXP_MAX_SEGUNDOS:
        exp //= 1000
    try:
        return datetime.fromtimestamp(exp, tz=timezone.utc), None
    # OSError (Windows), ValueError (año fuera de rango en Linux) y OverflowError: el `exp` no es una fecha ni en
    # segundos ni en milisegundos (por ejemplo, microsegundos). Queda `desconocido` y no tumba el paso.
    except (ValueError, OSError, OverflowError):
        return None, "el campo exp está fuera de rango (no es fecha ni en segundos ni en milisegundos)"


def vencimiento_jwt(token: str) -> datetime | None:
    """Fecha de vencimiento (UTC) del campo `exp` de un JWT; None si no se puede leer."""
    return leer_vencimiento(token)[0]


def estado_token(token: str, ahora: datetime) -> dict:
    vence = vencimiento_jwt(token)
    if vence is None:
        return {"estado": "desconocido", "vence_utc": None, "dias_restantes": None}
    dias = (vence - ahora).total_seconds() / 86400
    estado = "vencido" if dias < 0 else ("renovar" if dias <= DIAS_AVISO else "ok")
    return {"estado": estado, "vence_utc": vence.isoformat(timespec="minutes"),
            "dias_restantes": round(dias, 1)}


def main() -> int:
    token = os.environ.get("EARTHDATA_TOKEN", "")
    res = estado_token(token, datetime.now(timezone.utc))
    print(f"EARTHDATA_TOKEN: estado={res['estado']} vence={res['vence_utc']} "
          f"dias_restantes={res['dias_restantes']}")
    # S214 (verificador de #1205). POR QUÉ: el healthcheck no abre issue por `desconocido`, así que un token presente
    # que no se puede leer terminaba en un paso verde y mudo. La anotación `::warning::` queda en la corrida y, como el
    # workflow pasa esta salida por `tee -a "$GITHUB_STEP_SUMMARY"`, también en el resumen. Sin token no se avisa aquí:
    # el secreto ausente es de C-506. La causa nunca incluye el valor del token.
    if token.strip() and res["estado"] == "desconocido":
        causa = leer_vencimiento(token)[1]
        print(f"::warning title=EARTHDATA_TOKEN ilegible::No se pudo leer el vencimiento del token: {causa}. "
              f"El aviso de renovación no funciona hasta revisarlo (scripts/token_edad.py).")
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:
        with open(salida, "a", encoding="utf-8") as fh:
            for k, v in res.items():
                fh.write(f"{k}={'' if v is None else v}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
