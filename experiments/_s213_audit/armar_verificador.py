"""Arma el prompt del verificador de un frente de la auditoría S213 (docs/PLAN_AUDITORIA_S213.md §4).

POR QUÉ: el verificador recibe sólo título, archivo:línea y gravedad de cada hallazgo, sin el razonamiento del auditor
(guía maestra §5), con el preámbulo entero y el bloque <verificador> de docs/_prompts/PREAMBULO-AUDITOR.md. Corte
fijado antes de lanzar (plan §4): gravedad 3 o más, todo lo que sostiene una decisión, y el informe entero si el frente
no reencontró su línea base roja. Este script toma los ids que se le pasan (o todos con --todos) desde hallazgos.csv.

Uso: python experiments/_s213_audit/armar_verificador.py <letra> (--todos | id1 id2 ...)
Salida: experiments/_s213_audit/prompts/V<letra>.txt, una copia en D:\\vrp-trabajo\\temporales\\s213-audit\\encargos\\ y
la línea con su sha256 agregada a prompts/SHA256_VERIFICADORES.txt.
"""
import csv
import hashlib
import io
import re
import sys
from pathlib import Path

# (stdout ya va en utf-8: lo envuelve armar_prompts al importarse)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import armar_prompts as ap  # noqa: E402

RAIZ = ap.RAIZ
REPO_WIN = ap.REPO_WIN


def main():
    letra = sys.argv[1].upper()
    carp, _ = ap.FRENTES[letra]
    filas = list(csv.DictReader(open(RAIZ / "experiments" / "_s213_audit" / carp / "hallazgos.csv", encoding="utf-8")))
    if sys.argv[2] != "--todos":
        pedidos = set(sys.argv[2:])
        filas = [f for f in filas if f["id"] in pedidos]
    lista = "\n".join(f"- {f['id']} | gravedad del auditor {f['gravedad']} | {f['titulo']} | {f['archivo_linea']}"
                      for f in filas)

    tareas = ap.TAREAS.read_text(encoding="utf-8")
    huecos = ap.bloques_codigo(ap.seccion(tareas, r"Huecos comunes"))[0]
    m = re.search(r"«DEFINICIONES_DE_LA_VARA» =\n(.*?)\n«LIMITES_DE_RECURSOS» = (.*)", huecos, flags=re.S)
    definiciones, limites = m.group(1).strip(), m.group(2).strip()
    md = ap.git_show(ap.BASE_MAIN, "docs/_prompts/PREAMBULO-AUDITOR.md")
    verif = [b for b in ap.bloques_codigo(md) if "<verificador>" in b][0].strip()
    plan179 = ap.git_show(ap.BASE_LOOP, "docs/PLAN_AUDITORIA_S179.md")
    autonomia = re.search(r"### 6\.3 Bloque.*?```text\n(<autonomia>.*?</autonomia>)\n```", plan179, flags=re.S).group(1)

    carpeta = rf"{REPO_WIN}\experiments\_s213_audit\v{carp}" + "\\"
    temporal = rf"D:\vrp-trabajo\temporales\s213-audit\v{carp}" + "\\"
    rango = f"V{letra}-01 en adelante"
    p = ap.preambulo().replace("«DEFINICIONES_DE_LA_VARA»", definiciones)
    p = p.replace("«CARPETA»", carpeta).replace("«RANGO»", rango)
    v = verif.replace("«CARPETA»", carpeta).replace("«RANGO»", rango)
    a = autonomia.replace("«CARPETA»", carpeta).replace("«LIMITES_DE_RECURSOS»", limites)
    tarea = (
        f"<tarea>\nEres el verificador del frente {letra} de la auditoría S213. Tu carpeta (VEREDICTO.md, caminos.md, "
        f"hallazgos.csv, scripts y salidas): {carpeta} . Tu temporal: {temporal} . Créalas si no existen. Declara en el "
        f"encabezado el modelo y el esfuerzo con que corres de verdad.\n\n"
        f"No abras experiments\\_s213_audit\\{carp}\\ (el informe del auditor: heredarías su razonamiento), ni "
        f"docs/PLAN_AUDITORIA_S213.md, ni otras carpetas de experiments\\_s213_*. Mide sobre la misma base: código en main "
        f"{ap.BASE_MAIN}, documentos del loop en {ap.BASE_LOOP}, instantáneas en D:\\vrp-trabajo\\temporales\\s213-audit\\main\\ "
        f"y ...\\loop\\. La memoria del proyecto está en "
        f"C:\\Users\\nmend\\.claude\\projects\\C--Users-nmend-OneDrive-Escritorio-claude-Volcanologia-VRP-Chile\\memory\\ "
        f"(sólo leer). Corren otras sesiones de auditoría en paralelo: ningún proceso tuyo de más de 2 GB.\n\n"
        f"Hallazgos a verificar ({len(filas)}), con el id del auditor, su gravedad, su título y dónde mirar:\n{lista}\n\n"
        f"Además de los veredictos, di para cada uno qué arreglo propondrías (sin implementarlo) y si es decisión de "
        f"Nicolás.\n</tarea>"
    )
    prompt = f"{p}\n\n{v}\n\n{tarea}\n\n{a}\n"
    restos = re.findall(r"«[A-Z_]+»", prompt)
    if restos:
        sys.exit(f"quedan huecos {sorted(set(restos))}")
    nombre = f"V{letra}.txt"
    for destino in (ap.SALIDA / nombre, Path(r"D:\vrp-trabajo\temporales\s213-audit\encargos") / nombre):
        destino.write_text(prompt, encoding="utf-8", newline="\n")
    h = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    linea = f"V{letra}\t{len(filas)} hallazgos\t{len(prompt)} caracteres\tsha256 {h}"
    with open(ap.SALIDA / "SHA256_VERIFICADORES.txt", "a", encoding="utf-8", newline="\n") as f:
        f.write(linea + "\n")
    print(linea)


if __name__ == "__main__":
    main()
