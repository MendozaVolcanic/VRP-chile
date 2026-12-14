# -*- coding: utf-8 -*-
"""S224: una sola petición de prueba a LAADS con el token del laboratorio antes de la tanda (A71: sin reintentos en
ciclo). Imprime sólo el vencimiento (exp) del token, nunca el token. Sale con 1 ante 401/403 o cualquier rechazo."""
import base64, importlib.util, json, os, sys
from datetime import datetime, timezone
tok = open(os.path.expanduser("~/.earthdata_token"), encoding="utf-8").read().strip()
try:
    pl = tok.split(".")[1]
    exp = json.loads(base64.urlsafe_b64decode(pl + "=" * (-len(pl) % 4)))["exp"]
    print("token exp:", datetime.fromtimestamp(exp, timezone.utc).isoformat())
except Exception as ex:
    print("exp no legible:", type(ex).__name__)
spec = importlib.util.spec_from_file_location("v1", "experiments/_s224_areas_tanda/lectores/v1_leer.py")
V1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V1)
V1.PT = (-36.863, -71.377)
ps = V1.pasadas("VJ1", "2026-01-10T00:00:00Z", "2026-01-11T12:00:00Z")
print("pasadas en CMR para la prueba:", len(ps))
try:
    V1.firmar(ps[0]["geo"])
    print("prueba OK: LAADS acepta el token")
except Exception as ex:
    print("PRUEBA RECHAZADA:", type(ex).__name__, str(ex)[:120])
    sys.exit(1)
