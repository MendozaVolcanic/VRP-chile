# -*- coding: utf-8 -*-
"""Se rehúsa a partir si hay otro reproceso de la historia en marcha o en cola (S249; lo corre el trabajo `plan`).

POR QUÉ. Los reprocesos bajan con el mismo permiso de NASA que el monitoreo en vivo. Con dos a la vez, NASA empieza a rechazar
bajadas y lo que se pierde puede ser la noche que se está vigilando. Si no se puede consultar, tampoco parte: no saber no es
lo mismo que saber que no hay otro.
LÍMITE: mira sólo al partir. Si reproc-historia-via.yml se despacha después, ese flujo no mira éste y corren juntos.

Uso: python experiments/_s249_compartida/otra_corrida.py <dueño/repo> [otro flujo que mirar ...]   Salida: 0 libre; 1 ocupado o sin respuesta."""
import json
import subprocess
import sys

OTROS = ("reproc-historia-via.yml", "reproc-retro-paquete.yml")


def main(repo: str, ejecutar=subprocess.check_output, ademas=()) -> int:
    for flujo in (*OTROS, *ademas):
        try:
            corridas = json.loads(ejecutar(["gh", "run", "list", "-R", repo, "--workflow", flujo, "--limit", "50",
                                            "--json", "databaseId,status"], text=True))
        except (subprocess.CalledProcessError, OSError, ValueError) as e:
            print(f"::error::no se pudo consultar si {flujo} está corriendo ({type(e).__name__}); no se parte")
            return 1
        activas = [c["databaseId"] for c in corridas if c["status"] != "completed"]
        if activas:
            print(f"::error::{flujo} tiene corridas activas o en cola: {activas}. Esperar a que terminen")
            return 1
    print("Ningún otro reproceso de la historia activo.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1], ademas=sys.argv[2:]))
