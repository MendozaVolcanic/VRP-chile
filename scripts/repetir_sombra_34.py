#!/usr/bin/env python3
# ════════════════════════════════════════════════════════════════════
# FICHA SDA · repetir_sombra_34.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Que la corrida de respaldo de los volcanes preliminares repita sólo los que fallaron o quedaron incompletos ese día.
# Lógica        : Busca la corrida diaria completa de sombra-34.yml despachada en las últimas 20 h y devuelve los volcanes
#                 cuyo trabajo terminó bien y bajó todo, para que el respaldo los salte. Sin esa corrida, o si algo no se puede leer,
#                 no salta ninguno.
# Modelo/método : Regla fija sobre el historial de GitHub Actions. NO es caja negra (punto 5.5 Res.372).
# Datos entrada : API de Actions del repo. SIN datos personales. No cambia ninguna detección ni valor publicado.
# Variables     : evento, rama, título, estado y hora de cada corrida; resultado de cada trabajo.
# Limitaciones  : Un volcán que terminó bien pudo no tener todavía una pasada que NASA publicó más tarde: la recoge la corrida
#                 del día siguiente, que busca 8 días hacia atrás.
# Refs/datos    : S241. Entrenamiento: No aplica (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""S241 (aprobado por Nicolás el 2026-12-26): los preliminares se miden una vez al día completos.

POR QUÉ. Los satélites pasan de noche sobre Chile y NASA publica esas pasadas antes del mediodía UTC: la corrida de las
11:01 UTC encuentra casi todo. La segunda, por el cron de GitHub, volvía a leer los 42 volcanes para hallar 74 de 5.010
pasadas (1,5 %), 54 de ellas en volcanes cuyo trabajo había fallado en la mañana. Lo que sí vale de la segunda es ser
respaldo: si la de la mañana no llegó, corre completa; si llegó, repite los volcanes que fallaron.

POR QUÉ sólo exime una corrida DESPACHADA y completa. Una corrida del cron que no repite nada termina verde en todos sus
trabajos; si contara, el cron del día siguiente se creería eximido y, con el despacho externo caído, nadie mediría nada.

POR QUÉ no basta que el trabajo termine verde (S243, aprobado por Nicolás el 2026-12-27). Si NASA deja de responder mientras se
lee la noche de hoy, el trabajo salta esas descargas y termina verde: es lo correcto en la corrida de cada hora, que vuelve
en un rato, pero aquí dejaba al volcán sin su noche hasta el día siguiente. El 2026-12-27 pasó en cuatro volcanes. El
trabajo lo deja escrito en una anotación («Cobertura incompleta»), y con ella el respaldo lo repite.

LADO SEGURO. Ante cualquier duda (API caída, sin corrida, corrida a medio terminar) la lista sale vacía y corren los 42.

Uso (sombra-34.yml, trabajo `plan`): python scripts/repetir_sombra_34.py >> "$GITHUB_OUTPUT"
     (cobertura-sombra-34.yml): python scripts/repetir_sombra_34.py --medidos jobs.jsonl   imprime cuántos midió
Prueba: tests/test_repetir_sombra_34_s241.py.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

WORKFLOW = "sombra-34.yml"
# La diaria sale a las 11:01 UTC y el cron (13:07) llega con horas de atraso, a veces hasta la madrugada siguiente. 20 h
# alcanzan las 07:00 del otro día y nunca llegan a la diaria del día anterior.
HORAS = 20
PASO_MEDIR = "Run VRP pipeline, perfil sombra_34"
INCOMPLETA = "Cobertura incompleta"   # título de la anotación que escribe scripts/run_pipeline.py
JOB = re.compile(r"^process \(([A-Za-z0-9]+)\)$")


def diaria(runs, nombre, ahora):
    """La corrida completa (título igual al nombre del flujo) despachada en main y terminada hace menos de HORAS, o None."""
    def sirve(r):
        creada = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        return (r.get("event") == "workflow_dispatch" and r.get("head_branch") == "main" and nombre
                and r.get("display_title") == nombre and r.get("status") == "completed"
                and timedelta(0) <= ahora - creada <= timedelta(hours=HORAS))
    return max((r for r in runs if sirve(r)), key=lambda r: r["created_at"], default=None)


def terminados(jobs):
    """Volcanes cuyo trabajo terminó bien, incluida la revisión de que salieron datos."""
    return sorted(m.group(1) for j in jobs if (m := JOB.match(j.get("name") or "")) and j.get("conclusion") == "success")


def incompletos(jobs, repo, api):
    """Volcanes con el trabajo verde que no pudieron buscar o bajar todo, según las anotaciones del propio trabajo."""
    return sorted(m.group(1) for j in jobs if (m := JOB.match(j.get("name") or "")) and j.get("conclusion") == "success"
                  and any((a.get("title") or "").startswith(INCOMPLETA)
                          for a in api(f"repos/{repo}/check-runs/{j['id']}/annotations?per_page=100")))


def _api(ruta):
    r = subprocess.run(["gh", "api", ruta], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return json.loads(r.stdout)


def listos(evento, repo, nombre, ahora, api=_api):
    """(volcanes que el respaldo puede saltar, explicación para el log)."""
    if evento != "schedule":
        return [], "corrida despachada: se miden todos los pedidos"
    try:
        r = diaria(api(f"repos/{repo}/actions/workflows/{WORKFLOW}/runs?event=workflow_dispatch&per_page=100")
                   ["workflow_runs"], nombre, ahora)
        if r is None:
            return [], f"no hay corrida diaria despachada en las últimas {HORAS} h: el respaldo mide todos"
        jobs = api(f"repos/{repo}/actions/runs/{r['id']}/jobs?filter=latest&per_page=100")["jobs"]
        faltos = incompletos(jobs, repo, api)
        ok = [v for v in terminados(jobs) if v not in faltos]
        return ok, (f"la diaria de {r['created_at']} terminó bien en {len(ok)} volcanes: se saltan y se repite el resto"
                    + (f"; verdes pero incompletos: {', '.join(faltos)}" if faltos else ""))
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as e:
        return [], f"no se pudo leer el historial ({type(e).__name__}: {e}): el respaldo mide todos"


def medidos(lineas):
    """En cuántos volcanes corrió la medición (jobs.jsonl de cobertura-sombra-34.yml: una línea por trabajo)."""
    jobs = [json.loads(x) for x in lineas if x.strip()]
    return sum(1 for j in jobs if JOB.match(j.get("name") or "")
               and any(s.get("name") == PASO_MEDIR and s.get("conclusion") not in (None, "skipped") for s in j.get("steps") or []))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--medidos"]:
        with open(argv[1], encoding="utf-8") as fh:
            print(medidos(fh))
        return
    e = os.environ
    ok, motivo = listos(e.get("GITHUB_EVENT_NAME"), e.get("GITHUB_REPOSITORY"), e.get("GITHUB_WORKFLOW"),
                        datetime.now(timezone.utc))
    print(motivo, file=sys.stderr)
    print("listos=" + json.dumps(ok))


if __name__ == "__main__":
    main()
