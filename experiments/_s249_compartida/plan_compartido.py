# -*- coding: utf-8 -*-
"""Reparto del reproceso que comparte imágenes (S249; .github/workflows/reproc-compartido.yml).

POR QUÉ. Una imagen sólo se comparte entre volcanes que se procesan en el mismo trabajo. Por eso se reparte por ventanas de
días, con todos los volcanes pedidos en cada una, y no por volcán. Las reglas de qué se puede pedir (perfil, volcanes,
ventanas sin solape, C-vía mínima, días que no cruzan de tramo) son las del reparto de hoy
(experiments/_s180_reemplazo_via/plan_trozos_historia.py), que se llama sin copiarlo; aquí sólo se juntan los volcanes que
quedaron con la misma ventana.

DÍAS POR TRABAJO. Con el costo de la sección 4 de tasks/S248_PLAN_HISTORIA.md, compartiendo, un día toma cerca de 26 minutos
con los 42 volcanes de noche y 19 con los 11 de día y noche (cálculo, no medición). El paso tiene 170: 3 días.

Emite por stdout `jobs=<json>` para $GITHUB_OUTPUT."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "experiments" / "_s180_reemplazo_via"))
import plan_trozos_historia as PH  # noqa: E402

PT = PH.PT


def planificar(perfil: str, volcanes: str, ventanas: str, max_dias: int = 3) -> list[dict]:
    tope = PT.MAX_JOBS
    PT.MAX_JOBS = float("inf")        # el tope es de la matriz de aquí, no de los trozos por volcán que se juntan abajo
    try:
        por_volcan, saltados = PH.planificar(perfil, volcanes, ventanas, max_dias, max_dias)
    finally:
        PT.MAX_JOBS = tope
    if saltados:
        raise PT.Rehusado(f"REHUSADO: el reparto dejó días fuera: {saltados}")
    juntos: dict = {}
    for j in por_volcan:
        for t in j["tramos"].split():
            juntos.setdefault((t, j["minimo"]), []).append(j["vol"])
    jobs = [{"idx": n, "start": t.split(":")[0], "end": t.split(":")[1], "tramos": t, "vols": ",".join(vols), "minimo": m}
            for n, ((t, m), vols) in enumerate(sorted(juntos.items()), 1)]
    if len(jobs) > tope:
        raise PT.Rehusado(f"REHUSADO: {len(jobs)} trabajos, más que el tope de {tope} de una matriz")
    return jobs


def main() -> None:
    jobs = planificar(os.environ["PERFIL"], os.environ["VOLCANES"], os.environ["VENTANAS"], int(os.environ["MAX_DIAS"] or 3))
    print(f"jobs={json.dumps(jobs)}")
    print(f"{len(jobs)} trabajos", file=sys.stderr)


if __name__ == "__main__":
    main()
