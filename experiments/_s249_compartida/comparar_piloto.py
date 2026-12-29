# -*- coding: utf-8 -*-
"""Compara campo por campo el piloto que comparte imágenes con el reproceso de hoy (S249).

POR QUÉ. Compartir la imagen no puede cambiar ninguna medida: los mismos bytes por la misma función dan el mismo record. Lo
único que puede variar es la hora de proceso. Todo lo demás distinto se lista con sus dos valores, sin tolerancia.

Uso: python experiments/_s249_compartida/comparar_piloto.py <carpeta A> <carpeta B>   (las dos, salidas de unir_trozos.py)
Salida: 0 idénticos; 1 hay diferencias, o ninguna pasada que comparar."""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

HORA = ("processed_utc", "first_processed_utc")


def _hojas(x, ruta=""):
    """{'d.x[1]': valor} de todas las hojas del record."""
    if isinstance(x, dict) and x:
        return {k: v for c, y in x.items() for k, v in _hojas(y, f"{ruta}.{c}" if ruta else c).items()}
    if isinstance(x, list) and x:
        return {k: v for i, y in enumerate(x) for k, v in _hojas(y, f"{ruta}[{i}]").items()}
    return {ruta: x}


def comparar(a: list, b: list) -> dict:
    a, b = ({f"{r['datetime_utc']} {r['sensor']}": _hojas({k: v for k, v in r.items() if k not in HORA}) for r in rs}
            for rs in (a, b))
    distintas = {}
    for k in sorted(a.keys() & b.keys()):
        d = {c: (a[k].get(c, "no está"), b[k].get(c, "no está")) for c in sorted(a[k].keys() | b[k].keys())
             if a[k].get(c, "no está") != b[k].get(c, "no está")}
        if d:
            distintas[k] = d
    return {"iguales": len(a.keys() & b.keys()) - len(distintas), "distintas": distintas,
            "solo_a": sorted(a.keys() - b.keys()), "solo_b": sorted(b.keys() - a.keys())}


def main() -> int:
    dirs, iguales, mal = [Path(x) for x in sys.argv[1:3]], 0, 0
    for n in sorted({p.name for d in dirs for p in d.glob("*.json.gz")}):
        rs = [json.loads(gzip.decompress((d / n).read_bytes()))["records"] if (d / n).exists() else [] for d in dirs]
        c = comparar(*rs)
        iguales += c["iguales"]
        mal += len(c["distintas"]) + len(c["solo_a"]) + len(c["solo_b"])
        print(f"{n}: {c['iguales']} iguales, {len(c['distintas'])} distintas, sólo A {c['solo_a']}, sólo B {c['solo_b']}")
        for k, d in c["distintas"].items():
            print(f"  {k}: {dict(list(d.items())[:6])}{' y más' if len(d) > 6 else ''}")
    return 0 if iguales and not mal else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
