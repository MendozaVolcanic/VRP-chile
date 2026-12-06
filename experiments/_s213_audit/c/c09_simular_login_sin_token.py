"""Frente C, medición C09: qué hace pipeline/fetch.py::auth (base e956bd923, l. 296-402) si el secret
EARTHDATA_TOKEN llega vacío (secret borrado o renombrado: en Actions un secret ausente vale cadena vacía) mientras
nrt.yml sigue pasando EARTHDATA_USERNAME y EARTHDATA_PASSWORD (el par que REGISTRO_CREDENCIALES.md fila 2 da por
VENCIDO y que ya bloqueó la cuenta 10 min, regla A71).

Simulación sin red: earthaccess.login se reemplaza por una función que registra la estrategia y lanza el error que
daría NASA con el par vencido; time.sleep no espera; el sondeo TCP a NASA se fuerza a «responde». No se llama a NASA.
Pregunta 1: si auth no reintentara con el par, el contador daría 0 o 1: se vería. Pregunta 2: si el instrumento
estuviera muerto (el reemplazo no se usa), el contador daría 0 y el script sale con código 2. Control positivo: con un
token presente, auth tiene que llamar al login una sola vez y volver sin error.
"""
import io
import os
import sys
import types

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
RAIZ = r"D:\vrp-trabajo\temporales\s213-audit\main"
sys.path.insert(0, RAIZ)
import pipeline.fetch as fetch  # noqa: E402

llamadas = []
esperas = []


def login_falso_falla(strategy=None, **kw):
    llamadas.append((strategy, os.environ.get("EARTHDATA_USERNAME"), bool(os.environ.get("EARTHDATA_TOKEN"))))
    raise RuntimeError("Authentication with Earthdata Login failed with: invalid_credentials (simulado)")


def login_falso_ok(strategy=None, **kw):
    llamadas.append((strategy, None, bool(os.environ.get("EARTHDATA_TOKEN"))))
    return True


import time as _t  # noqa: E402
_t.sleep = lambda s: esperas.append(s)  # auth() hace «import time» adentro (l. 322): se parcha el módulo
fetch._probe_nasa_auth = lambda timeout=5.0: True

# Caso A: token vacío y par vencido presente (lo que pasaría con el secret borrado)
os.environ["EARTHDATA_TOKEN"] = ""
os.environ["EARTHDATA_USERNAME"] = "usuario_ficticio"
os.environ["EARTHDATA_PASSWORD"] = "clave_ficticia"
fetch.earthaccess.login = login_falso_falla
try:
    fetch.auth()
    print("A: auth volvió sin error (inesperado)")
except Exception as e:  # noqa: BLE001
    print(f"A: auth lanzó {type(e).__name__}: {str(e)[:120]}")
n_a = len(llamadas)
print(f"A: intentos de login con el par usuario/clave: {n_a}; estrategias: {sorted(set(s for s, _, _ in llamadas))}; "
      f"esperas simuladas (s): {esperas} (suma {sum(esperas)} s = {sum(esperas)/60:.1f} min por job)")

# Control positivo: token presente
llamadas.clear(); esperas.clear()
os.environ["EARTHDATA_TOKEN"] = "a.b.c"
fetch.earthaccess.login = login_falso_ok
try:
    fetch.auth()
    print(f"CONTROL: con token, intentos {len(llamadas)}, sin error")
    ok_ctrl = len(llamadas) == 1
except Exception as e:  # noqa: BLE001
    print(f"CONTROL: con token lanzó {e}")
    ok_ctrl = False
if n_a == 0 or not ok_ctrl:
    print("CONTROL POSITIVO FALLIDO")
    sys.exit(2)
print("CONTROL POSITIVO OK")
print("Por corrida del NRT: la matriz de nrt.yml tiene 11 volcanes; cada job repetiría los intentos de arriba.")
