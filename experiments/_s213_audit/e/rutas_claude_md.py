# -*- coding: utf-8 -*-
"""Frente E S213: ¿existen en la base las rutas que CLAUDE.md, MEMORY.md y el bloque S213 citan como respaldo?

Un cierre que cita un archivo que ya no existe no tiene respaldo citable (A111). Este script extrae toda ruta con
forma `carpeta/archivo.ext` (y `archivo.py:NN`) de esos documentos y la busca en el árbol de main e956bd923 y de
loop/activo fcca5106e con `git ls-tree`.
Pregunta 1: si una ruta faltara, ¿lo veríamos? Sí: sale como FALTA. Pregunta 2: control: una ruta inventada
(`pipeline/no_existe_s213.py`) tiene que salir FALTA y `pipeline/store.py` tiene que salir OK; si no, sale con 1.
Para `archivo.py:NN` se informa además el número de líneas del archivo en main (una cita a una línea mayor que el
largo del archivo está rota).
"""
import io, os, re, subprocess, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
MAIN, LOOP = "e956bd92364a2f460b7097304c1cad1003b9fc8d", "fcca5106e906655bef75194ce1f3429c4a8586dd"
MEM = r"C:\Users\nmend\.claude\projects\C--Users-nmend-OneDrive-Escritorio-claude-Volcanologia-VRP-Chile\memory\MEMORY.md"


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env={**os.environ, "MSYS_NO_PATHCONV": "1"}).stdout


arbol = {c: set(git("ls-tree", "-r", "--name-only", c).split("\n")) for c in (MAIN, LOOP)}
dirs = {c: {os.path.dirname(p) for p in arbol[c]} | {p.rsplit("/", 2)[0] for p in arbol[c] if p.count("/") > 1} for c in arbol}
assert "pipeline/store.py" in arbol[MAIN] and "pipeline/no_existe_s213.py" not in arbol[MAIN], "control falla"

fuentes = {
    "CLAUDE.md (main)": git("show", f"{MAIN}:CLAUDE.md"),
    "MEMORY.md (memoria)": open(MEM, encoding="utf-8").read(),
    "tasks/BLOQUE_ARRANQUE_S213.md (loop)": git("show", f"{LOOP}:tasks/BLOQUE_ARRANQUE_S213.md"),
}
rx = re.compile(r"(?<![\w/.])((?:pipeline|scripts|tests|docs|experiments|frontend|tasks|data|config|\.github)/[\w./-]+?\.(?:py|md|yaml|yml|json|html|js|csv|txt))(?::(\d+))?")
falta = 0
for nombre, txt in fuentes.items():
    vistos = set()
    print(f"== {nombre}")
    for m in rx.finditer(txt):
        ruta, ln = m.group(1), m.group(2)
        if (ruta, ln) in vistos:
            continue
        vistos.add((ruta, ln))
        en_main, en_loop = ruta in arbol[MAIN], ruta in arbol[LOOP]
        extra = ""
        if ln and en_main:
            n = git("show", f"{MAIN}:{ruta}").count("\n")
            extra = f" (cita l. {ln}; el archivo tiene {n} líneas en main)" + ("  CITA FUERA DE RANGO" if int(ln) > n else "")
        estado = "OK" if (en_main or en_loop) else "FALTA"
        if estado == "FALTA" or "FUERA" in extra:
            falta += 1
            print(f"  {estado}: {ruta}{':' + ln if ln else ''}{extra}")
        elif ln:
            print(f"  OK: {ruta}:{ln}{extra}")
    print(f"  rutas distintas revisadas: {len(vistos)}")
print(f"TOTAL FALTA o fuera de rango: {falta}")
