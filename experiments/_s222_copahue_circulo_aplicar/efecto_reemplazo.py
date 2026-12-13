# -*- coding: utf-8 -*-
"""Qué cambia en la serie de Copahue con el reemplazo de la caja `circulo` (S222), comparando antes y después.

POR QUÉ. El informe del script dice cuántas pasadas cambian; este control lo comprueba por fuera, sobre los dos JSON:
que todo record que no es VIIRS 750 quede idéntico, que en VIIRS 750 sólo cambien la caja anotada o el record entero de
las pasadas con detección distinta, y que las alertas publicadas de Copahue VIIRS 750 (las pasadas con potencia del
tablero; el predicado del tablero lo aplica `scripts/inventario_alertas_reemplazo.py`) sigan con la misma potencia.

Uso: python efecto_reemplazo.py <antes/Copahue.json> <despues/Copahue.json> [--alerta "AAAA-MM-DD HH:MM|SENSOR" ...]
"""
import argparse
import copy
import json
import sys


def _clave(r):
    return (str(r.get("datetime_utc") or "").replace("T", " ").rstrip("Z")[:16], r.get("sensor"))


def _v750(r):
    s = str(r.get("sensor") or "")
    return s.startswith("VIIRS") and s.endswith("_750")


def comparar(antes: dict, despues: dict):
    a = {_clave(r): r for r in antes["records"]}
    d = {_clave(r): r for r in despues["records"]}
    out = {"records_antes": len(a), "records_despues": len(d), "solo_antes": sorted(set(a) - set(d)),
           "solo_despues": sorted(set(d) - set(a)), "otros_distintos": [], "solo_caja": 0, "record_entero": [],
           "v750_iguales": 0, "iguales_por_tipo": {}, "con_potencia_antes": 0, "con_potencia_misma": 0}
    for k in sorted(set(a) & set(d)):
        ra, rd = a[k], d[k]
        if not _v750(ra):
            if ra != rd:
                out["otros_distintos"].append(k)
            continue
        if (ra.get("vrp_mw") or 0) > 0:
            out["con_potencia_antes"] += 1
            out["con_potencia_misma"] += ra.get("vrp_mw") == rd.get("vrp_mw")
        if ra == rd:
            out["v750_iguales"] += 1
            d_ = ra.get("diag_codigo_mirova") or {}
            t = "ya circulo" if d_.get("roi") == "circulo" else ("de día" if d_.get("dayflag") == 1 else "otra")
            out["iguales_por_tipo"][t] = out["iguales_por_tipo"].get(t, 0) + 1
            continue
        x = copy.deepcopy(ra)
        (x.get("diag_codigo_mirova") or {})["roi"] = (rd.get("diag_codigo_mirova") or {}).get("roi")
        if x == rd:
            out["solo_caja"] += 1
        else:
            out["record_entero"].append((k, ra.get("vrp_mw"), rd.get("vrp_mw")))
    return out, a, d


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("antes")
    ap.add_argument("despues")
    ap.add_argument("--alerta", action="append", default=[])
    a = ap.parse_args(argv)
    out, ra, rd = comparar(json.load(open(a.antes, encoding="utf-8")), json.load(open(a.despues, encoding="utf-8")))
    print(f"records antes {out['records_antes']}, después {out['records_despues']}; sólo antes {len(out['solo_antes'])},"
          f" sólo después {len(out['solo_despues'])}")
    print(f"no VIIRS 750 distintos: {len(out['otros_distintos'])}")
    print(f"VIIRS 750: iguales {out['v750_iguales']} {out['iguales_por_tipo']}, sólo cambia la caja "
          f"{out['solo_caja']}, record entero del reproceso {len(out['record_entero'])}")
    print(f"VIIRS 750 con potencia antes: {out['con_potencia_antes']}, con la misma potencia después: "
          f"{out['con_potencia_misma']}")
    for k, va, vd in out["record_entero"]:
        print(f"  cambia {k[0]} {k[1]}: {va} -> {vd} MW")
    mal = bool(out["solo_antes"] or out["solo_despues"] or out["otros_distintos"]
               or out["con_potencia_misma"] != out["con_potencia_antes"])
    for s in a.alerta:
        k = tuple(s.split("|"))
        va, vd = (ra.get(k) or {}).get("vrp_mw"), (rd.get(k) or {}).get("vrp_mw")
        igual = k in ra and k in rd and va == vd
        mal |= not igual
        print(f"alerta publicada {k[0]} {k[1]}: {va} -> {vd} MW, {'intacta' if igual else 'CAMBIA'}")
    return 1 if mal else 0


if __name__ == "__main__":
    raise SystemExit(main())
