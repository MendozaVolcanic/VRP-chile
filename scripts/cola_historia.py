# -*- coding: utf-8 -*-
"""Cola del reproceso de la historia: despacha en GitHub el paso siguiente cuando el anterior termina (S247).

FICHA (Resolución CPLT N°372). No detecta, no publica y no cambia ningún valor: sólo decide qué reproceso parte después.
Lo reprocesado queda como artifacts de 30 días; se arma, se revisa y se publica aparte (scripts/armar_historia_atras.py).

POR QUÉ. La historia de los 53 volcanes retrocede un año por vuelta (aprobado por Nicolás el 2026-12-27) y cada vuelta son
unas 80 horas de GitHub. Hasta S246 el paso siguiente lo pedía una cadena en un computador: un reinicio la cortaba y
GitHub quedaba horas sin trabajo. Dejarla programada en GitHub fue aprobado por Nicolás el 2026-12-28.

REGLAS, y por qué:
- Un reproceso de la historia a la vez, también si lo despachó otra persona: comparten el permiso de NASA con el NRT, que va primero.
- Un paso con trozos rojos se relanza una sola vez, sólo los rojos (A64: NASA falla de a ratos). Si vuelve a quedar rojo se
  sigue con el próximo paso y los trozos que faltan quedan anotados en un issue, para completarlos a mano. No basta con
  reproc-watchdog.yml: mira sólo la corrida más nueva, y aquí la siguiente parte enseguida y taparía la fallida.
- Detenerse, un error y el término de la cola también van a ese issue. Corre sola durante días: un rojo en Actions no lo
  mira nadie. Cada aviso se escribe una vez.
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
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FLUJO = "reproc-historia-via.yml"
PERFIL = "_s172_retro_paquete"
ASUNTO = "Cola del reproceso de la historia: revisar"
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
    """(acción, detalle, avisos) con acción en esperar, despachar, relanzar, detener, terminada.

    runs: corridas del flujo, la más nueva primero. jobs_de(id) da [(nombre, conclusión)] de sus trabajos en el último
    intento de cada uno. avisos: los pasos que quedaron con trozos rojos. Función pura: no llama a nada más."""
    avisos = []
    viva = next((r for r in runs if r["status"] != "completed"), None)
    if viva:
        return "esperar", f"corre {viva['databaseId']} ({viva['displayTitle']})", avisos
    for paso in pasos:
        nombre, _, _, numero = paso
        r = next((r for r in runs if r["databaseId"] == numero or r["displayTitle"] == titulo(nombre)), None)
        if r is None:
            return "despachar", paso, avisos
        if r["conclusion"] == "success":
            continue
        if r["conclusion"] != "failure":
            return "detener", f"{nombre}: la corrida {r['databaseId']} terminó en «{r['conclusion']}»", avisos
        if r["attempt"] < 2:
            return "relanzar", r["databaseId"], avisos
        jobs = jobs_de(r["databaseId"])
        malos = sorted(n for n, c in jobs if c != "success")
        if not jobs or 2 * len(malos) >= len(jobs):
            return "detener", f"{nombre}: {len(malos)} de {len(jobs)} trabajos sin éxito en la corrida {r['databaseId']} tras relanzarla", avisos
        avisos.append(f"{nombre}: faltan {len(malos)} de {len(jobs)} trabajos en la corrida {r['databaseId']}, ya relanzada una vez. "
                      f"Completarlos antes de publicar ese grupo: {'; '.join(malos)}")
    return "terminada", f"los {len(pasos)} pasos están hechos ({pasos[-1][0]} fue el último)", avisos


def gh(*args) -> str:
    # Sólo las lecturas se reintentan (GitHub devuelve 502 a ratos): repetir un despacho que sí entró lanzaría dos.
    lee = args[0] == "api" or args[1] in ("list", "view")
    for espera in ((10, 30, None) if lee else (None,)):
        p = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", timeout=120)
        if not p.returncode:
            return p.stdout
        if espera:
            time.sleep(espera)
    raise RuntimeError(f"gh {' '.join(args[:3])}: {p.stderr.strip()[:300]}")


def avisar(texto: str) -> None:
    """Escribe el aviso en el issue de la cola, una sola vez aunque el issue ya esté cerrado."""
    print(f"::warning::{texto}")
    hay = [i for i in json.loads(gh("issue", "list", "--state", "all", "--search", f'"{ASUNTO}" in:title', "--limit", "30",
                                    "--json", "number,title,state,body,comments")) if i["title"] == ASUNTO]
    if any(texto in t for i in hay for t in [i["body"], *(c["body"] for c in i["comments"])]):
        return
    abierto = next((i for i in hay if i["state"] == "OPEN"), None)
    if abierto:
        gh("issue", "comment", str(abierto["number"]), "--body", texto)
    else:
        gh("issue", "create", "--title", ASUNTO, "--body", texto + "\n\nLas reglas de la cola están en scripts/cola_historia.py.")


def avisar_sin_caer(texto: str) -> None:
    try:
        avisar(texto)
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as e:
        print(f"::error::No se pudo escribir el aviso: {e}")


def esperar_que_aparezca(paso: str) -> None:
    """La corrida despachada tarda unos segundos en salir en la lista; hasta entonces otra cola la despacharía de nuevo."""
    for _ in range(12):
        time.sleep(10)
        if any(r["displayTitle"] == titulo(paso) for r in json.loads(gh("run", "list", "-w", FLUJO, "--limit", "5", "--json", "displayTitle"))):
            return
    raise RuntimeError(f"se despachó {paso} y su corrida no aparece")


def main(argv=None) -> int:
    en_seco = "--en-seco" in (sys.argv[1:] if argv is None else argv)
    try:
        runs = json.loads(gh("run", "list", "-w", FLUJO, "--limit", "200", "--json", "databaseId,displayTitle,status,conclusion,attempt"))
        if not runs:   # el flujo ya corrió decenas de veces: una lista vacía es una respuesta mala, no una cola sin empezar
            raise RuntimeError("GitHub no devolvió ninguna corrida del flujo")
        accion, que, avisos = decidir(runs, lambda i: [tuple(x.split("\t")) for x in gh(
            "api", f"repos/{{owner}}/{{repo}}/actions/runs/{i}/jobs?filter=latest&per_page=100", "--paginate",
            "--jq", '.jobs[] | .name + "\\t" + (.conclusion // "sin terminar")').splitlines()])
        print(f"{accion}: {que[0] if accion == 'despachar' else que}")
        if en_seco:
            print("\n".join(avisos))
            return 0
        for a in avisos:   # que no se pueda escribir un aviso no detiene el trabajo: se reintenta en la próxima hora
            avisar_sin_caer(a)
        if accion == "detener":
            avisar(f"La cola está DETENIDA. {que}")
            return 1
        if accion == "terminada":
            avisar(f"La cola terminó: {que}. Para seguir, agregar años a ANIOS.")
        if accion == "despachar":
            nombre, volcanes, ventanas, _ = que
            gh("workflow", "run", FLUJO, "--ref", "main", "-f", f"profile={PERFIL}", "-f", f"volcanoes={volcanes}",
               "-f", f"ventanas={ventanas}", "-f", f"paso={nombre}")
            esperar_que_aparezca(nombre)
        elif accion == "relanzar":
            gh("run", "rerun", str(que), "--failed")
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as e:
        print(f"::error::Cola de la historia: {e}")
        if not en_seco:   # el detalle va sólo al registro: trae números que cambian y se comentaría cada hora
            avisar_sin_caer("La cola no pudo avanzar por un error de GitHub. El detalle está en su última corrida en rojo.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
