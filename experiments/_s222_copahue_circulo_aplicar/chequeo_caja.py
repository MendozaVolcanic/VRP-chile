# -*- coding: utf-8 -*-
"""¿Queda alguna pasada VIIRS 750 de Copahue publicada con una región sensible distinta de `circulo`? (S222)

POR QUÉ. `aplicar_copahue_v750.sh` reemplaza las pasadas nocturnas hasta el último día del reproceso; las de día no
están en el reproceso (su perfil no procesa VIIRS de día) y quedan con su caja hasta otro paso. Este chequeo es la
prueba de que la serie quedó con una sola caja: cuenta por caja y lista las que no son `circulo`. Sale con 1 si queda
alguna, con 0 si no.

Uso: python chequeo_caja.py <Copahue.json> [--desde 2025-02-15]
"""
import argparse
import collections
import json
import sys

ROI = "circulo"


def contar(store: dict, desde: str):
    v750 = [r for r in store.get("records", []) if str(r.get("sensor") or "").startswith("VIIRS")
            and str(r.get("sensor") or "").endswith("_750") and str(r.get("datetime_utc") or "")[:10] >= desde]
    caja = collections.Counter((r.get("diag_codigo_mirova") or {}).get("roi") for r in v750)
    otras = [(r.get("datetime_utc"), r.get("sensor"), (r.get("diag_codigo_mirova") or {}).get("roi"))
             for r in v750 if (r.get("diag_codigo_mirova") or {}).get("roi") != ROI]
    return len(v750), caja, otras


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("serie")
    ap.add_argument("--desde", default="2025-02-15")
    a = ap.parse_args(argv)
    n, caja, otras = contar(json.load(open(a.serie, encoding="utf-8")), a.desde)
    print(f"VIIRS 750 de Copahue desde {a.desde}: {n} pasadas; por caja {dict(caja)}")
    for o in otras[:60]:
        print("  sin circulo:", *o)
    if len(otras) > 60:
        print(f"  ... y {len(otras) - 60} más")
    return 1 if otras else 0


if __name__ == "__main__":
    raise SystemExit(main())
