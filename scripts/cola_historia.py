# -*- coding: utf-8 -*-
"""Cola del reproceso de la historia: despacha en GitHub el paso siguiente cuando el anterior termina (S247).

FICHA (Resolución CPLT N°372). No detecta, no publica y no cambia ningún valor: sólo decide qué reproceso parte después.
Lo reprocesado queda como artifacts de 30 días; se arma, se revisa y se publica aparte (scripts/armar_historia_atras.py).

POR QUÉ. La historia de los 53 volcanes retrocede un año por vuelta (aprobado por Nicolás el 2026-12-27) y cada vuelta son
unas 80 horas de GitHub. Hasta S246 el paso siguiente lo pedía una cadena en un computador: un reinicio la cortaba y
GitHub quedaba horas sin trabajo. Dejarla programada en GitHub fue aprobado por Nicolás el 2026-12-28.

REGLAS, y por qué:
- Un reproceso a la vez, también si lo despachó otra persona: comparten el permiso de NASA con el NRT, que va primero.
- Un paso con trozos rojos se relanza una sola vez, sólo los rojos (A64: NASA falla de a ratos). Si vuelve a quedar rojo se
  sigue con el próximo paso; el aviso de los rojos lo da reproc-watchdog.yml y se completan a mano.
- Si tras relanzar falló la mitad o más, la cola se DETIENE con error: eso no es un corte pasajero sino el permiso vencido o
  el código roto, y seguir gastaría la cola entera sin producir nada.
- Una corrida cancelada también la detiene: la canceló una persona. Se retoma relanzando esa corrida.
- El paso se reconoce por el título de su corrida («Historia 2024_b»). La cola no guarda estado propio que pueda quedar
  en desacuerdo con lo que de verdad corrió.
Para pausarla: desactivar «Cola del reproceso de la historia» en Actions. Para alargarla: agregar años a ANIOS.

Uso: python scripts/cola_historia.py [--en-seco]      (necesita gh y GH_REPO)
Salida: 0 esperó, despachó, relanzó o terminó la cola; 1 detenida o sin datos.
Prueba: tests/test_cola_historia_s247.py
"""
from __future__ import annotations

import json
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FLUJO = "reproc-historia-via.yml"
PERFIL = "_s172_retro_paquete"
GRUPOS = {
    "11": "Isluga,Lascar,Lastarria,Tupungatito,PlanchonPeteroa,NevadosDeChillan,Copahue,Llaima,Villarrica,PuyehueCordonCaulle,Chaiten",
    "a": "Antuco,DescabezadoGrande,CerroAzulQuizapu,LagunaDelMaule,NevadoDeLongavi,Callaqui,Lonquimay,Tolhuaca,Sollipulli,"
         "Quetrupillan,Lanin,MochoChoshuenco",
    "b": "CarranLosVenados,AntillancaCasablanca,Osorno,Calbuco,YateHornopiren,Huequi,Michinmahuida,CorcovadoYanteles,Melimoyu,"
         "Mentolat,MacaCay,Hudson",
    "c": "Tinguiririca,Taapaca,Parinacota,Guallatiri,Irruputuncu,Ollague,SanPedro,SanJose,Socompa,Maipo,Fui,PuntiagudoCordonCenizos",
    "d": "Hornopiren,ApagadoHualaihue,Yanteles,Lautaro,Reclus,MonteBurney",
}
# 2024 sin el 31-jul ni el 1-ago: los archivos de esos días están dañados en NASA (S245).
VENTANA_2024 = "2024-01-01:2024-07-30,2024-08-02:2025-02-14"
ANIOS = (2023, 2022)
# El primero lo despachó la cadena vieja, antes de que las corridas llevaran título: va con su número.
PASOS = ([("2024_a", GRUPOS["a"], VENTANA_2024, 52168601576)] +
         [(f"2024_{g}", GRUPOS[g], VENTANA_2024, None) for g in "bcd"] +
         [(f"{a}_{g}", v, f"{a}-01-01:{a}-12-31", None) for a in ANIOS for g, v in GRUPOS.items()])


def titulo(paso: str) -> str:
    return f"Historia {paso}"


def decidir(runs: list, jobs_de, pasos=PASOS) -> tuple:
    """(acción, detalle) con acción en esperar, despachar, relanzar, detener, terminada.

    runs: corridas del flujo, la más nueva primero. jobs_de(id) da las conclusiones de sus trabajos en el último intento
    de cada uno. Función pura: no llama a nada más."""
    viva = next((r for r in runs if r["status"] != "completed"), None)
    if viva:
        return "esperar", f"corre {viva['databaseId']} ({viva['displayTitle']})"
    for paso in pasos:
        nombre, _, _, numero = paso
        r = next((r for r in runs if r["databaseId"] == numero or r["displayTitle"] == titulo(nombre)), None)
        if r is None:
            return "despachar", paso
        if r["conclusion"] == "success":
            continue
        if r["conclusion"] != "failure":
            return "detener", f"{nombre}: la corrida {r['databaseId']} terminó en «{r['conclusion']}»"
        if r["attempt"] < 2:
            return "relanzar", r["databaseId"]
        jobs = jobs_de(r["databaseId"])
        malos = sum(c != "success" for c in jobs)
        if not jobs or 2 * malos >= len(jobs):
            return "detener", f"{nombre}: {malos} de {len(jobs)} trabajos sin éxito en la corrida {r['databaseId']} tras relanzarla"
    return "terminada", f"{len(pasos)} pasos hechos"


def gh(*args) -> str:
    p = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", timeout=120)
    if p.returncode:
        raise RuntimeError(f"gh {' '.join(args[:3])}: {p.stderr.strip()[:300]}")
    return p.stdout


def main(argv=None) -> int:
    en_seco = "--en-seco" in (sys.argv[1:] if argv is None else argv)
    try:
        runs = json.loads(gh("run", "list", "-w", FLUJO, "--limit", "200", "--json", "databaseId,displayTitle,status,conclusion,attempt"))
        if not runs:   # el flujo ya corrió decenas de veces: una lista vacía es una respuesta mala, no una cola sin empezar
            raise RuntimeError("GitHub no devolvió ninguna corrida del flujo")
        accion, que = decidir(runs, lambda i: gh("api", f"repos/{{owner}}/{{repo}}/actions/runs/{i}/jobs?filter=latest&per_page=100",
                                                "--paginate", "--jq", '.jobs[].conclusion // "x"').split())
        print(f"{accion}: {que[0] if accion == 'despachar' else que}")
        if accion == "detener":
            print(f"::error::Cola de la historia detenida. {que}")
            return 1
        if en_seco:
            return 0
        if accion == "despachar":
            nombre, volcanes, ventanas, _ = que
            gh("workflow", "run", FLUJO, "--ref", "main", "-f", f"profile={PERFIL}", "-f", f"volcanoes={volcanes}",
               "-f", f"ventanas={ventanas}", "-f", f"paso={nombre}")
        elif accion == "relanzar":
            gh("run", "rerun", str(que), "--failed")
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as e:
        print(f"::error::Cola de la historia: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
