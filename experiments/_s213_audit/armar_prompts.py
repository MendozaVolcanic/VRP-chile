"""Arma los prompts de la auditoría S213 (docs/PLAN_AUDITORIA_S213.md §4) desde experiments/_s213_audit/TAREAS.md.

POR QUÉ: el preámbulo se pega entero y los huecos se llenan por programa; un hueco sin llenar no da error, el agente lo
lee como texto y adivina. Este script falla (salida 1) si queda algún «HUECO» en un prompt armado, o si el bloque del
preámbulo de main no es el que se leyó al armar el plan (su sha256 se imprime y se guarda).
Molde: experiments/_s179_audit/armar_prompts.py. El bloque <autonomia> para Fable 5.2 se toma de
docs/PLAN_AUDITORIA_S179.md §6.3 (rama loop/activo en la base del loop), igual que en S179; sirve también con Opus.

Uso: python experiments/_s213_audit/armar_prompts.py   (desde la raíz del repo)
Salida: experiments/_s213_audit/prompts/{A..G}.txt y SHA256.txt.
"""
import hashlib
import io
import re
import subprocess
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

RAIZ = Path(__file__).resolve().parents[2]
TAREAS = RAIZ / "experiments" / "_s213_audit" / "TAREAS.md"
GUIA_52 = Path(r"C:\Users\nmend\OneDrive\Escritorio\claude\GUIA_PROMPTING_prompting-claude-fable-5-2_ORIGINAL.md")
BASE_MAIN = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
BASE_LOOP = "fcca5106e906655bef75194ce1f3429c4a8586dd"
SALIDA = RAIZ / "experiments" / "_s213_audit" / "prompts"
REPO_WIN = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"

FRENTES = {
    "A": ("a", "301 a 399"), "B": ("b", "401 a 499"), "C": ("c", "501 a 599"), "D": ("d", "601 a 699"),
    "E": ("e", "701 a 799"), "F": ("f", "801 a 899"), "G": ("g", "901 a 999"),
}


def git_show(ref, ruta):
    return subprocess.run(["git", "show", f"{ref}:{ruta}"], cwd=RAIZ, capture_output=True,
                          check=True).stdout.decode("utf-8")


def bloques_codigo(texto):
    return re.findall(r"```text\n(.*?)\n```", texto, flags=re.S)


def preambulo():
    md = git_show(BASE_MAIN, "docs/_prompts/PREAMBULO-AUDITOR.md")
    for b in bloques_codigo(md):
        if "<preambulo_auditor>" in b:
            ini = b.index("<preambulo_auditor>")
            fin = b.index("</preambulo_auditor>") + len("</preambulo_auditor>")
            return b[ini:fin]
    sys.exit("no encontré <preambulo_auditor> en el preámbulo")


def seccion(texto, titulo_regex):
    m = re.search(rf"^## {titulo_regex}.*?$(.*?)(?=^## |\Z)", texto, flags=re.S | re.M)
    if not m:
        sys.exit(f"no encontré la sección {titulo_regex}")
    return m.group(1)


def main():
    tareas = TAREAS.read_text(encoding="utf-8")
    pre = preambulo()
    sha_pre = hashlib.sha256((pre + "\n").encode("utf-8")).hexdigest()

    huecos = bloques_codigo(seccion(tareas, r"Huecos comunes"))[0]
    m = re.search(r"«DEFINICIONES_DE_LA_VARA» =\n(.*?)\n«LIMITES_DE_RECURSOS» = (.*)", huecos, flags=re.S)
    definiciones, limites = m.group(1).strip(), m.group(2).strip()
    comunes = bloques_codigo(seccion(tareas, r"Líneas comunes"))[0].strip()

    plan179 = git_show(BASE_LOOP, "docs/PLAN_AUDITORIA_S179.md")
    m = re.search(r"### 6\.3 Bloque.*?```text\n(<autonomia>.*?</autonomia>)\n```", plan179, flags=re.S)
    autonomia = m.group(1).strip()

    guia = GUIA_52.read_text(encoding="utf-8")
    m = re.search(r"```text wrap\n(# Communicating clearly.*?)\n```", guia, flags=re.S)
    comunicar = m.group(1).strip() + (
        "\n\nEscribe en español de Chile, con tú (nunca voseo). Sin guiones largos ni medios: delatan texto generado y "
        "el informe puede salir a otras personas. Rutas absolutas completas, porque Nicolás las pega en el explorador."
    )

    SALIDA.mkdir(parents=True, exist_ok=True)
    resumen = [f"preambulo (main {BASE_MAIN[:9]})\tsha256 {sha_pre}"]
    for letra, (carp, rango) in FRENTES.items():
        frente = bloques_codigo(seccion(tareas, rf"{letra}\. "))[0].strip()
        carpeta = rf"{REPO_WIN}\experiments\_s213_audit\{carp}" + "\\"
        temporal = rf"D:\vrp-trabajo\temporales\s213-audit\{carp}" + "\\"
        p = pre.replace("«DEFINICIONES_DE_LA_VARA»", definiciones)
        p = p.replace("«CARPETA»", carpeta).replace("«RANGO»", rango)
        a = autonomia.replace("«CARPETA»", carpeta).replace("«LIMITES_DE_RECURSOS»", limites)
        tarea = (
            f"<tarea>\nEres el auditor del frente {letra}. Tu carpeta (informe INFORME.md, hallazgos.csv, scripts y "
            f"salidas): {carpeta} . Tu temporal para lo pesado: {temporal} . Créalas si no existen. Declara en el "
            f"encabezado el modelo y el esfuerzo con que corres de verdad.\n\n"
            f"{frente}\n\n{comunes}\n</tarea>"
        )
        prompt = f"{p}\n\n{tarea}\n\n<informe>\n{comunicar}\n</informe>\n\n{a}\n"
        restos = re.findall(r"«[A-Z_]+»", prompt)
        if restos:
            sys.exit(f"{letra}: quedan huecos {sorted(set(restos))}")
        if "—" in prompt or "–" in prompt:
            print(f"AVISO {letra}: el prompt trae guiones largos o medios (vienen de un bloque copiado)")
        ruta = SALIDA / f"{letra}.txt"
        ruta.write_text(prompt, encoding="utf-8", newline="\n")
        h = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        resumen.append(f"{letra}\t{len(prompt)} caracteres\tsha256 {h}")
    print("\n".join(resumen))
    (SALIDA / "SHA256.txt").write_text("\n".join(resumen) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
