"""Conteos de la síntesis de la auditoría S213 (docs/AUDIT_S213.md §1).

POR QUÉ: ningún número de la síntesis se transcribe a mano (regla S91). Por frente: hallazgos del auditor por gravedad
(hallazgos.csv del auditor), cuántos pasaron al verificador (la lista sellada en prompts/V<letra>.txt), cuántos quedaron
sin verificar (se publican con su conteo: son la puerta de la próxima auditoría) y cuántas filas propias del verificador
(ids que empiezan con V<letra>-).

Uso: python experiments/_s213_audit/conteo_sintesis.py   (desde la raíz del repo). Salida: conteo_sintesis_salida.txt.
"""
import collections
import csv
import io
import re
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
CARP = Path(__file__).resolve().parent
lineas = []
tot = collections.Counter()
for letra in "ABCDEFG":
    c = letra.lower()
    filas = list(csv.DictReader(open(CARP / c / "hallazgos.csv", encoding="utf-8")))
    grav = collections.Counter(f["gravedad"] for f in filas)
    prompt = (CARP / "prompts" / f"V{letra}.txt").read_text(encoding="utf-8")
    bloque = prompt.split("Hallazgos a verificar", 1)[1].split("</tarea>", 1)[0]
    enviados = re.findall(r"^- (\S+) \| gravedad del auditor", bloque, flags=re.M)
    ids = [f["id"] for f in filas]
    assert set(enviados) <= set(ids), (letra, set(enviados) - set(ids))
    sin_verif = [f for f in filas if f["id"] not in enviados]
    vfilas = list(csv.DictReader(open(CARP / f"v{c}" / "hallazgos.csv", encoding="utf-8")))
    propios = [f for f in vfilas if re.match(rf"V{letra}-\d", f.get("id", "") or "")]
    g_sin = collections.Counter(f["gravedad"] for f in sin_verif)
    lineas.append(
        f"{letra}\thallazgos {len(filas)} (g5 {grav['5']}, g4 {grav['4']}, g3 {grav['3']}, g2 {grav['2']}, g1 {grav['1']})"
        f"\tal verificador {len(enviados)}\tsin verificar {len(sin_verif)} (g2 {g_sin['2']}, g1 {g_sin['1']})"
        f"\tpropios del verificador {len(propios)}"
    )
    tot.update(hallazgos=len(filas), enviados=len(enviados), sin=len(sin_verif), propios=len(propios))
lineas.append(f"TOTAL\thallazgos {tot['hallazgos']}\tal verificador {tot['enviados']}\tsin verificar {tot['sin']}"
              f"\tpropios del verificador {tot['propios']}")
salida = "\n".join(lineas)
print(salida)
(CARP / "conteo_sintesis_salida.txt").write_text(salida + "\n", encoding="utf-8", newline="\n")
