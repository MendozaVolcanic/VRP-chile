# -*- coding: utf-8 -*-
"""R9FW-111 (S234): ¿se puede publicar lo que el NRT alcanzó a procesar antes de fallar?

POR QUÉ: el commit normal corre sólo si el pipeline terminó bien. Al publicar después de una falla hay que descartar que
el archivo haya quedado a medias o haya perdido historia. Se compara con lo publicado (HEAD) y, ante cualquier duda, no se
publica: la corrida siguiente lo rehace, como antes de este arreglo. No juzga valores: el detector y store.py son los mismos.

Uso: python scripts/validar_parcial_nrt.py <volcán>   (0 = publicable, 1 = no)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _claves(records: list) -> list:
    return [(r.get("datetime_utc"), r.get("sensor")) for r in records]


def problemas(antes, despues) -> list[str]:
    """Razones para no publicar `despues` sobre `antes` (los dos JSON del volcán ya leídos). Vacía = publicable."""
    records = despues.get("records") if isinstance(despues, dict) else None
    if not isinstance(records, list) or not records:
        return ["el JSON no trae records"]
    if any(not isinstance(r, dict) or not r.get("datetime_utc") or not r.get("sensor") for r in records):
        return ["hay records sin fecha o sin sensor"]
    claves, malas = _claves(records), []
    if [c[0] for c in claves] != sorted(c[0] for c in claves):
        malas.append("los records no están en orden de fecha")
    previas = _claves((antes or {}).get("records", []))
    if len(set(claves)) < len(claves) and len(claves) - len(set(claves)) > len(previas) - len(set(previas)):
        malas.append("hay pasadas repetidas que antes no estaban")
    perdidas = set(previas) - set(claves)
    if perdidas:
        malas.append(f"faltan {len(perdidas)} pasadas ya publicadas, p. ej. {sorted(perdidas, key=str)[0]}")
    return malas


def main(volcan: str) -> int:
    ruta = f"data/mirova_equivalent/{volcan}.json"
    try:
        antes = json.loads(subprocess.run(["git", "show", f"HEAD:{ruta}"], check=True, capture_output=True).stdout)
        despues = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (subprocess.CalledProcessError, OSError, ValueError) as e:
        print(f"::error::{volcan}: no se publica lo parcial, no se pudo leer {ruta}: {type(e).__name__}")
        return 1
    malas = problemas(antes, despues)
    for m in malas:
        print(f"::error::{volcan}: no se publica lo parcial: {m}")
    if not malas:
        print(f"{volcan}: {len(despues['records']) - len(antes.get('records', []))} pasadas nuevas antes de la falla")
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
