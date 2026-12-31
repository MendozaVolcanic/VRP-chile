"""S254: arma la lista de pasadas de enero a agosto de 2026 que alguna prueba o sesión ya miró (tasks/S251_PREREG_ETAPA2.md).

POR QUÉ. Una pasada que sirvió para hallar o elegir una regla no puede juzgarla. La lista se arma ANTES de abrir los recortes
de la etapa 2. Criterio, amplio a propósito:
 1. toda pasada de una lista de objetivos de las pruebas de S247 a S251;
 2. toda pareja volcán y hora de los archivos de resultados de S249, S250 y S251;
 3. el volcán y día completo cuando un informe cita el caso sólo con la fecha, o cuando se volvió a calcular ese día.
Se excluye por volcán y hora (2 minutos), sin distinguir sensor. No cuentan las copias completas del archivo publicado, de las
tablas de MIROVA ni del repositorio: tenerlas en disco no es haber mirado una pasada.

Uso: python sellar_miradas.py   (lee archivos de esta máquina; deja ya_miradas.json y su sha256 junto a este archivo)
"""
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from extraer import de_archivo, vols, walk  # noqa: E402

REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
T = "C:/vrp-trabajo/temporales"
OBJETIVOS = [
    ("origin/main", "experiments/_s247_bowtie_modis/objetivos.json"),
    ("origin/main", "experiments/_s247_triangulacion/objetivos.json"),
    ("origin/main", "experiments/_s248_fondo_modis/objetivos.json"),
    ("origin/main", "experiments/_s248_modis_completo/objetivos.json"),
    ("origin/s249-prueba-modis", "experiments/_s249_prueba_modis/objetivos.json"),
    ("origin/s249-prueba-modis", "experiments/_s249_prueba_modis/usadas_s162.json"),
    ("origin/s249-prueba-v375", "experiments/_s249_prueba_v375/objetivos.json"),
    ("origin/s250-prueba-caja", "experiments/_s250_prueba_caja/objetivos.json"),
    ("origin/s250-prueba-caja", "experiments/_s250_prueba_v375b/objetivos.json"),
    ("origin/s251-prueba-preliminares", "experiments/_s251_prueba_preliminares/objetivos.json"),
    ("origin/s251-aqua-posicion", "experiments/_s251_aqua_posicion/medir_108.json"),
    ("origin/s251-aqua-posicion", "experiments/_s251_aqua_posicion/terra.json"),
]
CARPETAS = [T + "/s249", T + "/s250", T + "/s251", "D:/claude/vrp-chile/vrp-trabajo/s251_suomi"]
# Carpetas que no se recorren: copias del repo, del archivo publicado o de fuentes externas.
NO_ENTRAR = {".git", "__pycache__", "main", "rama", "head", "mut", "mut2", "mutA", "copia", "c2", "repo", "pub", "antes",
             "despues", "union", "union_e1", "records", "e1", "e1n", "datos", "inpe", "src", "verif_tool", "rec_sellados"}
# Archivos sueltos que son copias completas.
COPIA = re.compile(r"^(cons(_viva|30)?\.csv|registro_vrp.*|index_(png|tif)\.csv|calor_hist\.json|tabla\.csv|nch\.json|"
                   r"definitivas.*|pub_.*|_refs\.txt|_citas\.txt|_inv_.*|.*ocr\.csv)$")
MESES = dict(ene=1, feb=2, mar=3, abr=4, may=5, jun=6, jul=7, ago=8)
PROSA = re.compile(r"\b(\d{1,2})[- ](ene|feb|mar|abr|may|jun|jul|ago)\b|2026-(0[1-8])-(\d\d)(?![ T_]?\d\d:?\d\d)")


def git(*a):
    r = subprocess.run(["git", "-C", REPO, *a], capture_output=True)
    if r.returncode:
        sys.exit(f"git {a} falló: {r.stderr.decode()[:200]}")
    return r.stdout.decode("utf-8", "replace")


def fechas_de_prosa(ruta):
    out = set()
    for ln in open(ruta, encoding="utf-8", errors="replace"):
        for m in PROSA.finditer(ln):
            dia, mes = (int(m[1]), MESES[m[2]]) if m[1] else (int(m[4]), int(m[3]))
            try:
                fecha = dt.date(2026, mes, dia).isoformat()
            except ValueError:
                continue
            out |= {(v, fecha) for v in vols(ln)}
    return out


def main():
    pasadas, dias, fuentes = set(), set(), {}
    for ref, ruta in OBJETIVOS:
        s = set()
        walk(json.loads(git("show", f"{ref}:{ruta}")), s)
        pasadas |= s
        fuentes[f"{ref}:{ruta}"] = {"commit": git("rev-parse", ref).strip(), "pasadas": len(s)}
    print("objetivos:", len(pasadas), flush=True)
    for raiz in CARPETAS:
        for d, sub, fs in os.walk(raiz):
            sub[:] = sorted(x for x in sub if x not in NO_ENTRAR and not os.path.isjunction(os.path.join(d, x)))
            for f in sorted(fs):
                p = os.path.join(d, f).replace("\\", "/")
                ext = f.rsplit(".", 1)[-1].lower()
                if ext not in ("json", "jsonl", "txt", "log", "csv", "md", "py") or COPIA.match(f) or os.path.getsize(p) > 20e6:
                    continue
                s = de_archivo(p) or set()
                nd = fechas_de_prosa(p) if ext == "md" else set()
                if s or nd:
                    pasadas |= s
                    dias |= nd
                    fuentes[p] = {"sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "pasadas": len(s), "dias": len(nd)}
        print(raiz, len(pasadas), len(dias), flush=True)
    dias.add(("PuyehueCordonCaulle", "2026-03-16"))  # se volvió a calcular ese día para mirar el caso (s251/caulle16mar)
    lista = [{"volcan": v, "hora": h} for v, h in sorted(pasadas)] + [{"volcan": v, "dia": d} for v, d in sorted(dias)]
    crudo = json.dumps(lista, ensure_ascii=False, separators=(",", ":")).encode()
    with open(os.path.join(AQUI, "ya_miradas.json"), "wb") as fh:
        fh.write(crudo)
    with open(os.path.join(AQUI, "ya_miradas_fuentes.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(fuentes, fh, ensure_ascii=False, indent=0)
    h = hashlib.sha256(crudo).hexdigest()
    with open(os.path.join(AQUI, "ya_miradas.sha256"), "w", newline="\n") as fh:
        fh.write(f"{h}  ya_miradas.json\n")
    print(f"pasadas {len(pasadas)} | volcán-día {len(dias)} | fuentes {len(fuentes)} | sha256 {h} | {dt.datetime.now(dt.UTC):%FT%TZ}")


if __name__ == "__main__":
    main()
