# -*- coding: utf-8 -*-
"""Frente E, auditoria S213: censo de cierres escritos DESDE S179 (2026-11-11).

POR QUE. El censo de S145 (experiments/_s145_censo_cierres/censo.py) barre 5 documentos rectores
enteros y 11 patrones. El encargo E pide todo cierre desde S179 en docs/, tasks/, actas de Codex,
CLAUDE.md y memoria. Este censo toma las LINEAS AGREGADAS desde la ultima foto previa a S179
(git diff -U0), asi que mide lo que se escribio despues de esa fecha y no lo viejo.

Dos preguntas del instrumento:
 1. Si los cierres estuvieran todos mal, este censo los veria? NO: solo los inventaria. Es un piso:
    un cierre redactado sin las palabras clave no aparece.
 2. Si el instrumento estuviera muerto, se veria distinto? SI: control positivo y negativo con las
    mismas funciones; el script sale con codigo 1 si fallan. Y el conteo del censo S145 se recalcula
    con sus patrones originales sobre los mismos documentos para declarar cuanto mas encuentra este.

Uso: python censo_e.py   (lee git desde el checkout; escribe censo_e.json y censo_e_salida.txt)
"""
import io, json, os, re, subprocess, sys
from collections import Counter
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = Path(__file__).resolve().parent
REPO = Path(r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile")
MEM = Path(r"C:\Users\nmend\.claude\projects\C--Users-nmend-OneDrive-Escritorio-claude-Volcanologia-VRP-Chile\memory")

RANGOS = {
    # nombre: (desde, hasta, rutas)
    "main": ("62977b4dc0a8ba2a46064bd65c83f5260399fb91", "e956bd92364a2f460b7097304c1cad1003b9fc8d",
             ["docs", "tasks", "CLAUDE.md"]),
    "loop": ("deb8288e78409f1f6b47ed32dac8539ed002a093", "fcca5106e906655bef75194ce1f3429c4a8586dd",
             ["docs", "tasks", "CLAUDE.md"]),
}

PATRONES = [
    ("cerrado", r"\bcerrad[oa]s?\b|\bya cerrad"),
    ("agotado", r"\bagotad[oa]s?\b"),
    ("no_reabrir", r"\bno reabrir\b|\bno se reabre\b|\bsin reabrir\b"),
    ("fiel", r"\bfiel(es)?\b|\bfidelidad (literal )?confirmada\b"),
    ("irreducible", r"\birreducible\b"),
    ("falso", r"\bFALS[OA]S?\b"),
    ("obsoleta", r"\bOBSOLET[OA]S?\b"),
    ("resuelto", r"\bRESUELT[OA]S?\b"),
    ("refutado", r"\brefutad[oa]s?\b|\bREFUTAD"),
    ("descartado", r"\bdescartad[oa]s?\b"),
    ("efecto_nulo", r"\befecto nulo\b|\bnulo hoy\b|\bsin efecto\b"),
]
RESPALDOS = [
    ("script", r"\b[\w/]+\.py\b"), ("run", r"\brun \d{6,}|runs?/\d{6,}"), ("pr", r"#\d{3,4}\b"),
    ("commit", r"\b[0-9a-f]{9,40}\b"), ("doc", r"\b(docs|experiments|tasks)/[\w/\.-]+"),
    ("archivo_linea", r"\.(py|html|yaml|yml|json|md):\d+"),
]
# Patrones originales del censo S145 (para el "cuanto mas")
PAT_S145 = [r"\bCERRADAS?\b|\bCERRADO\b", r"\bRESUELTAS?\b|\bRESUELTO\b", r"\bagotad[oa]s?\b",
            r"\bNO reabrir\b|\bno reabrir\b|\bno se reabre\b", r"\befecto nulo\b|\bnulo hoy\b",
            r"\birreducible\b", r"\bes FIEL\b|\bes fiel\b|\bfidelidad confirmada\b",
            r"\bdespreciable\b|\binvisible hoy\b", r"\bABIERTA, menor\b|\bprioridad baja\b|\bimpacto menor\b",
            r"\bNO ADOPTAR\b", r"\brefutad[oa]s?\b"]
DOCS_S145 = ["docs/MIROVA_DIVERGENCES.md", "CLAUDE.md", "docs/MISSION.md", "docs/HYPOTHESIS_LOG.md",
             "docs/META_RULES_S80.md"]


def tipos(linea):
    return [n for n, rx in PATRONES if re.search(rx, linea, re.IGNORECASE if n not in ("falso", "obsoleta", "resuelto") else 0)]


def respaldos(t):
    return sorted({n for n, rx in RESPALDOS if re.search(rx, t)})


def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env={**os.environ, "MSYS_NO_PATHCONV": "1"}).stdout


def lineas_agregadas(desde, hasta, rutas):
    out = git("diff", "-U0", "--no-color", "--no-renames", desde, hasta, "--", *rutas)
    archivo, n = None, 0
    for l in out.split("\n"):
        if l.startswith("+++ "):
            archivo = l[6:] if l.startswith("+++ b/") else None
        elif l.startswith("@@"):
            m = re.search(r"\+(\d+)", l); n = int(m.group(1))
        elif l.startswith("+") and archivo:
            yield archivo, n, l[1:]; n += 1


def main():
    # Control del instrumento
    assert tipos("Esta divergencia queda CERRADA, no reabrir") == ["cerrado", "no_reabrir"], tipos("Esta divergencia queda CERRADA, no reabrir")
    assert tipos("El anillo de fondo se mide entre 5 y 25 km.") == []
    assert respaldos("medido por censo.py en #535") == ["pr", "script"]
    filas = []
    for nombre, (d, h, rutas) in RANGOS.items():
        for archivo, ln, txt in lineas_agregadas(d, h, rutas):
            t = tipos(txt)
            if t:
                filas.append({"rango": nombre, "ref": h[:9], "archivo": archivo, "linea": ln, "tipos": t,
                              "respaldos": respaldos(txt), "texto": txt.strip()[:400]})
    # Memoria: archivos con mtime >= 2026-11-11 (sin git: se toma el archivo entero)
    import datetime as dt
    lim = dt.datetime(2026, 11, 11).timestamp()
    nmem = 0
    for p in sorted(MEM.glob("*.md")):
        if p.stat().st_mtime < lim:
            continue
        nmem += 1
        for i, txt in enumerate(p.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            t = tipos(txt)
            if t:
                filas.append({"rango": "memoria", "ref": "mtime", "archivo": p.name, "linea": i, "tipos": t,
                              "respaldos": respaldos(txt), "texto": txt.strip()[:400]})
    # Cuanto encontraria el censo S145 con sus patrones y sus 5 documentos sobre las mismas lineas
    n_s145 = sum(1 for f in filas if f["rango"] in ("main", "loop") and f["archivo"] in DOCS_S145
                 and any(re.search(rx, f["texto"]) for rx in PAT_S145))
    c_arch = Counter((f["rango"], f["archivo"]) for f in filas)
    c_tipo = Counter(t for f in filas for t in f["tipos"])
    sin_resp = sum(1 for f in filas if not f["respaldos"])
    (HERE / "censo_e.json").write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"control OK; filas={len(filas)}; memoria archivos mtime>=2026-11-11: {nmem}")
    print(f"por rango: {Counter(f['rango'] for f in filas)}")
    print(f"por tipo: {c_tipo}")
    print(f"sin respaldo citable en la misma linea: {sin_resp}")
    print(f"lo que veria el censo S145 (sus 5 docs y sus patrones) entre estas filas: {n_s145}")
    print("archivos con mas filas:")
    for (r, a), n in c_arch.most_common(60):
        print(f"  {n:4d} {r:7s} {a}")


if __name__ == "__main__":
    main()
