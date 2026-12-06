# -*- coding: utf-8 -*-
"""Frente E S213: estado que declara el ENCABEZADO de cada divergencia D contra el que declaran las marcas de su cuerpo.

POR QUÉ. CLAUDE.md (l. 295) manda leer «el estado de cada D en su encabezado». Si el encabezado dice ABIERTA y una
marca posterior del cuerpo dice RESUELTA (o al revés), el lector que obedece la regla lee un estado equivocado.
Además se compara con la lista de abiertas que da la memoria del proyecto (MEMORY.md l. 83).

Instrumento: parte docs/MIROVA_DIVERGENCES.md de main e956bd923 en secciones D1..D36 (encabezados ## o ### que
empiezan con «D<n>»), extrae del encabezado y del cuerpo las palabras de estado (ABIERTA, CERRADA, RESUELTA, ADOPTADA,
DECLARADA, DELIBERADA, CONGELADA, REFUTADA, CONDICIONADA) y lista las secciones cuyo cuerpo trae un estado de cierre
(RESUELTA, ADOPTADA, CERRADA) en una marca con sesión S180 o posterior que el encabezado no dice, o viceversa.
Pregunta 1: si un encabezado contradijera su cuerpo, ¿lo veríamos? Sólo si la marca usa esas palabras: es un piso.
Pregunta 2: control: un texto sintético con encabezado ABIERTA y marca «S190: RESUELTA» tiene que salir MIXTO.
"""
import io, os, re, subprocess, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
MAIN = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
EST = r"\b(ABIERTA|CERRADA|RESUELTA|ADOPTADA|DECLARADA|DELIBERADA|CONGELADA|REFUTADA|CONDICIONADA|SUPERADA)\b"
CIERRE = {"RESUELTA", "ADOPTADA", "CERRADA", "SUPERADA"}


def secciones(txt):
    lin = txt.split("\n")
    idx = [(i, l) for i, l in enumerate(lin) if re.match(r"^#{2,3} D\d+[':]?\b|^#{2,3} D\d+'? ", l)]
    for k, (i, l) in enumerate(idx):
        fin = idx[k + 1][0] if k + 1 < len(idx) else len(lin)
        yield i + 1, l, lin[i + 1:fin]


def analizar(enc, cuerpo):
    e_enc = set(re.findall(EST, enc))
    marcas = []
    for j, l in enumerate(cuerpo):
        if re.search(r"\bS(18\d|19\d|2[01]\d)\b", l):
            m = set(re.findall(EST, l)) & CIERRE
            if m:
                marcas.append((j, sorted(m), l.strip()[:200]))
    mixto = bool(marcas) and not (e_enc & CIERRE)
    return e_enc, marcas, mixto


def main():
    e, m, mx = analizar("## D99 — X — **ABIERTA**", ["> ⚠️ **S190 (A113): RESUELTA en producción**"])
    assert mx and e == {"ABIERTA"}, "control falla"
    e, m, mx = analizar("## D98 — Y — **ABIERTA**", ["texto sin marca"])
    assert not mx, "control negativo falla"
    txt = subprocess.run(["git", "-C", REPO, "show", f"{MAIN}:docs/MIROVA_DIVERGENCES.md"], capture_output=True,
                         text=True, encoding="utf-8", env={**os.environ, "MSYS_NO_PATHCONV": "1"}).stdout
    n = 0
    abiertas = []
    for ln, enc, cuerpo in secciones(txt):
        n += 1
        e_enc, marcas, mixto = analizar(enc, cuerpo)
        did = re.match(r"^#+ (D\d+'?)", enc).group(1)
        if "ABIERTA" in e_enc:
            abiertas.append(did)
        tag = "MIXTO " if mixto else ("mixto-encabezado " if (e_enc & CIERRE and "ABIERTA" in e_enc) else "")
        print(f"{tag}{did} (l. {ln}) encabezado={sorted(e_enc)} marcas_cierre_S180+={len(marcas)}")
        for j, mm, t in marcas[:3]:
            print(f"    l. {ln + 1 + j}: {mm} :: {t}")
    print(f"secciones D: {n}; con ABIERTA en el encabezado: {len(abiertas)}: {', '.join(abiertas)}")


main()
