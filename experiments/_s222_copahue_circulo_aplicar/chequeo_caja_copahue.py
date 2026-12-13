# -*- coding: utf-8 -*-
"""¿Queda alguna pasada VIIRS 750 de Copahue publicada con una región sensible distinta de `circulo`? (S222)

POR QUÉ. `aplicar_copahue_v750.sh` reemplaza las pasadas nocturnas hasta el último día del reproceso. Las de día
anteriores a #1327 no están en el reproceso (su perfil no procesa VIIRS de día) y se conservan con su caja: son 0 MW,
el día en la réplica es una decisión abierta (#813) y reprocesarlas pediría despachar desde una rama con un perfil que
no está en main; desde #1327 el NRT ya las escribe con `circulo`. Este chequeo es la prueba de que la serie quedó con
una sola caja salvo esas: cuenta por caja, separa las de día anteriores a #1327 con 0 MW (explicadas) del resto, y
escribe la frase del informe con los números calculados aquí. Sale con 1 si queda alguna sin `circulo` que no sea de
día, anterior a #1327 y de 0 MW; con 0 si no.

Uso: python chequeo_caja_copahue.py <Copahue.json> [--desde 2025-02-15]
"""
import argparse
import collections
import json
import sys

ROI = "circulo"
MERGE_1327 = "2026-12-13 06:05"  # mergedAt de #1327 (2026-12-13T06:05:28Z), al minuto


def _minuto(dt) -> str:
    return str(dt or "").replace("T", " ").rstrip("Z")[:16]


def _diag(r: dict) -> dict:
    d = r.get("diag_codigo_mirova")
    return d if isinstance(d, dict) else {}


def contar(store: dict, desde: str):
    v750 = [r for r in store.get("records", []) if str(r.get("sensor") or "").startswith("VIIRS")
            and str(r.get("sensor") or "").endswith("_750") and _minuto(r.get("datetime_utc"))[:10] >= desde]
    caja = collections.Counter(_diag(r).get("roi") for r in v750)
    otras = [(r.get("datetime_utc"), r.get("sensor"), _diag(r).get("roi"))
             for r in v750 if _diag(r).get("roi") != ROI]
    return len(v750), caja, otras


def clasificar(store: dict, desde: str):
    """(explicadas, sin_explicar): sin `circulo`, de día, anteriores a #1327 y con 0 MW, contra todo lo demás."""
    explicadas, resto = [], []
    for r in store.get("records", []):
        s = str(r.get("sensor") or "")
        if not (s.startswith("VIIRS") and s.endswith("_750")) or _minuto(r.get("datetime_utc"))[:10] < desde:
            continue
        if _diag(r).get("roi") == ROI:
            continue
        ok = (_diag(r).get("dayflag") == 1 and _minuto(r.get("datetime_utc")) < MERGE_1327
              and not (r.get("vrp_mw") or 0))
        (explicadas if ok else resto).append((r.get("datetime_utc"), r.get("sensor"), _diag(r).get("roi"),
                                              r.get("vrp_mw")))
    return explicadas, resto


def frase(explicadas, resto) -> str:
    n = len(explicadas) + len(resto)
    f = f"{n} sin circulo: {len(explicadas)} de día anteriores a #1327, sin reproceso, todas 0 MW"
    if resto:
        f += f"; {len(resto)} SIN EXPLICAR"
    return f


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("serie")
    ap.add_argument("--desde", default="2025-02-15")
    a = ap.parse_args(argv)
    store = json.load(open(a.serie, encoding="utf-8"))
    n, caja, _ = contar(store, a.desde)
    explicadas, resto = clasificar(store, a.desde)
    print(f"VIIRS 750 de Copahue desde {a.desde}: {n} pasadas; por caja {dict(caja)}")
    print(frase(explicadas, resto))
    for o in resto[:60]:
        print("  sin explicar:", *o)
    return 1 if resto else 0


if __name__ == "__main__":
    raise SystemExit(main())
