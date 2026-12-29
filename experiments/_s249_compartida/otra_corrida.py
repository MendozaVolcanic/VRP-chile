# -*- coding: utf-8 -*-
"""Se rehúsa a partir si hay otro reproceso de la historia en marcha o en cola (S249; lo corre el trabajo `plan`).

POR QUÉ. Los reprocesos bajan con el mismo permiso de NASA que el monitoreo en vivo. Con dos a la vez, NASA empieza a rechazar
bajadas y lo que se pierde puede ser la noche que se está vigilando. Si no se puede consultar, tampoco parte: no saber no es
lo mismo que saber que no hay otro.
LÍMITE: mira sólo al partir. Si reproc-historia-via.yml se despacha después, ese flujo no mira éste y corren juntos.

MUERTAS (S250): GitHub puede dejar una corrida «en cola» para siempre, sin trabajos y sin dejar cancelarla. Se nombran a mano por su
número, y aquí se comprueba que de verdad no tengan ningún trabajo y lleven más de 20 minutos así; si no, cuentan como ocupado.
Uso: python experiments/_s249_compartida/otra_corrida.py <dueño/repo> [ID,ID]   Salida: 0 libre; 1 ocupado o sin respuesta."""
import json
import subprocess
import sys
from datetime import datetime, timezone

OTROS = ("reproc-historia-via.yml", "reproc-retro-paquete.yml")


MINUTOS_MUERTA = 20


def _muerta(repo: str, corrida: int, ejecutar) -> bool:
    d = json.loads(ejecutar(["gh", "api", f"repos/{repo}/actions/runs/{corrida}"], text=True))
    n = json.loads(ejecutar(["gh", "api", f"repos/{repo}/actions/runs/{corrida}/jobs"], text=True))["total_count"]
    edad = datetime.now(timezone.utc) - datetime.fromisoformat(d["created_at"].replace("Z", "+00:00"))
    return d["status"] == "queued" and n == 0 and edad.total_seconds() > MINUTOS_MUERTA * 60


def main(repo: str, muertas: str = "", ejecutar=subprocess.check_output) -> int:
    nombradas = {int(x) for x in muertas.split(",") if x.strip()}
    for flujo in OTROS:
        try:
            corridas = json.loads(ejecutar(["gh", "run", "list", "-R", repo, "--workflow", flujo, "--limit", "50",
                                            "--json", "databaseId,status"], text=True))
        except (subprocess.CalledProcessError, OSError, ValueError) as e:
            print(f"::error::no se pudo consultar si {flujo} está corriendo ({type(e).__name__}); no se parte")
            return 1
        activas = [c["databaseId"] for c in corridas if c["status"] != "completed"]
        try:
            activas = [i for i in activas if not (i in nombradas and _muerta(repo, i, ejecutar))]
        except (subprocess.CalledProcessError, OSError, ValueError, KeyError) as e:
            print(f"::error::no se pudo comprobar si {sorted(nombradas)} están muertas ({type(e).__name__}); no se parte")
            return 1
        if activas:
            print(f"::error::{flujo} tiene corridas activas o en cola: {activas}. Esperar a que terminen")
            return 1
    print("Ningún otro reproceso de la historia activo.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(*sys.argv[1:3]))
