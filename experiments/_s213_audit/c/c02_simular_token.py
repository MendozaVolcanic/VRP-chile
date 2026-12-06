"""Frente C, medición C02: qué dice el aviso del token (scripts/token_edad.py de la base e956bd923) el día
antes, el día del umbral, el día después del vencimiento, y con un secret ausente o con otro formato.

Se simula la ausencia con tokens FABRICADOS (JWT sin firma válida, campo exp elegido); ningún token real se lee
ni se imprime, y no se llama a NASA.
Pregunta 1: si el aviso estuviera roto (no viera el vencimiento), el caso «vencido» saldría ok o desconocido: se
vería. Pregunta 2: si el instrumento estuviera muerto (no importa el módulo), no habría salida; control positivo:
un exp a 30 días tiene que dar «ok» y uno a -1 día «vencido», o el script sale con código 2.
Ventana: instantánea de main en D:\\vrp-trabajo\\temporales\\s213-audit\\main (e956bd923); fecha de referencia el
vencimiento registrado 2027-01-22 23:03 UTC (REGISTRO_CREDENCIALES.md fila 1).
"""
import base64
import importlib.util
import io
import json
import sys
from datetime import datetime, timedelta, timezone

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
RAIZ = r"D:\vrp-trabajo\temporales\s213-audit\main"
spec = importlib.util.spec_from_file_location("token_edad", RAIZ + r"\scripts\token_edad.py")
te = importlib.util.module_from_spec(spec)
spec.loader.exec_module(te)


def jwt_falso(exp: datetime) -> str:
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")  # noqa: E731
    return b({"alg": "RS256", "typ": "JWT"}) + "." + b({"exp": int(exp.timestamp()), "uid": "x"}) + ".firma"


VENCE = datetime(2027, 1, 22, 23, 3, tzinfo=timezone.utc)
casos = [
    ("hoy (2026-12-06 11:00)", jwt_falso(VENCE), datetime(2026, 12, 6, 11, 0, tzinfo=timezone.utc)),
    ("2027-01-12 23:04 (10 días antes)", jwt_falso(VENCE), VENCE - timedelta(days=10) + timedelta(minutes=1)),
    ("2027-01-12 22:00 (10,04 días antes)", jwt_falso(VENCE), VENCE - timedelta(days=10, hours=1)),
    ("2027-01-23 00:00 (día después)", jwt_falso(VENCE), VENCE + timedelta(hours=1)),
    ("secret ausente", "", datetime(2026, 12, 6, tzinfo=timezone.utc)),
    ("token opaco (no JWT, p. ej. si NASA cambia el formato)", "abcdef0123456789", datetime(2026, 12, 6, tzinfo=timezone.utc)),
    ("JWT sin campo exp", "eyJhbGciOiJIUzI1NiJ9." + base64.urlsafe_b64encode(b'{"uid":"x"}').decode().rstrip("=") + ".f",
     datetime(2026, 12, 6, tzinfo=timezone.utc)),
    ("control positivo exp a 30 días", jwt_falso(datetime(2026, 12, 6, tzinfo=timezone.utc) + timedelta(days=30)),
     datetime(2026, 12, 6, tzinfo=timezone.utc)),
    ("control positivo exp hace 1 día", jwt_falso(datetime(2026, 12, 5, tzinfo=timezone.utc)),
     datetime(2026, 12, 6, tzinfo=timezone.utc)),
]
res = {}
for nombre, tok, ahora in casos:
    r = te.estado_token(tok, ahora)
    res[nombre] = r
    print(f"{nombre:55s} -> {r}")
if res["control positivo exp a 30 días"]["estado"] != "ok" or res["control positivo exp hace 1 día"]["estado"] != "vencido":
    print("CONTROL POSITIVO FALLIDO")
    sys.exit(2)
print("\nQué hace el paso del issue con cada estado (nrt-healthcheck.yml l. 389-391 en la base):")
print("  desconocido -> 'sin issue', exit 0 (sólo una línea en el resumen del job)")
