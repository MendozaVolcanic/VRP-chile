# FICHA (SDA, CPLT 372): paso 2 de 2 del reproceso S220 (aprobado por Nicolás el 2026-12-12). Inserta
# diag_codigo_mirova.vrp_mw_valor_archivo, medido en el paso 1 (valores_valor_archivo.json, commiteado junto a este
# script), en los records de data/mirova_equivalent con la misma llave (volcán, fecha, sensor, granule) y donde lo
# recalculado coincidió con lo publicado. No toca ningún otro campo: comprueba que el record, sin la clave nueva, queda
# igual, y que el archivo se reescribe con el formato de pipeline/store.py::_save (json.dump indent=2) sin cambiar
# ninguna otra línea. POR QUÉ así y no store.append_record con overwrite: ver medir_valor_archivo.py.
# Uso: python experiments/_s220_cifra_archivo/aplicar_valor_archivo.py [--raiz R] [--valores V] [--seco]
# Con --seco no escribe: lista lo que cambiaría. Determinista: corre igual sobre cualquier origin/main (aplicar-reemplazo).
import argparse
import copy
import io
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from seleccion import CLAVE, firma, llave, seleccionar  # noqa: E402


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", default=str(AQUI.parents[1]))
    ap.add_argument("--valores", default=str(AQUI / "valores_valor_archivo.json"))
    ap.add_argument("--seco", action="store_true")
    a = ap.parse_args()
    valores = {x["llave"]: x for x in json.load(open(a.valores, encoding="utf-8"))["records"]}
    sel = seleccionar(a.raiz)
    por_archivo, aplicadas, saltadas = {}, [], []
    for p, r in sel:
        x = valores.get(llave(p.stem, r))
        if not x:
            saltadas.append((llave(p.stem, r), "sin medicion", True))
            continue
        if not x.get("coincide"):
            saltadas.append((llave(p.stem, r), f"lo recalculado no coincide con lo publicado (estado {x.get('estado')})", False))
            continue
        if x.get(CLAVE) is None:
            saltadas.append((llave(p.stem, r), "la medición no trae la cifra (null)", False))
            continue
        # verificador de #1318 (C3): lo publicado que se midió tiene que seguir siendo el record de hoy
        if x.get("publicado") != firma(r):
            saltadas.append((llave(p.stem, r), "el record publicado cambió desde la medición", True))
            continue
        por_archivo.setdefault(p, {})[(r["datetime_utc"], r["sensor"], r["granule"])] = x[CLAVE]
    for p, cambios in sorted(por_archivo.items()):
        texto = p.read_text(encoding="utf-8")
        d = json.loads(texto)
        assert json.dumps(d, indent=2) == texto, f"{p.name}: el archivo no tiene el formato de store._save"
        antes = copy.deepcopy(d)
        for r in d["records"]:
            k = (r.get("datetime_utc"), r.get("sensor"), r.get("granule"))
            if k in cambios:
                r["diag_codigo_mirova"][CLAVE] = cambios[k]
                aplicadas.append((p.stem, k, r.get("vrp_mw"), cambios[k]))
        # nada más cambió: quitando la clave nueva de los records tocados, el archivo es el de antes
        for r, r0 in zip(d["records"], antes["records"]):
            if (r.get("datetime_utc"), r.get("sensor"), r.get("granule")) in cambios:
                dg = dict(r["diag_codigo_mirova"]); dg.pop(CLAVE)
                assert dict(r, diag_codigo_mirova=dg) == r0
            else:
                assert r == r0
        assert {k: v for k, v in d.items() if k != "records"} == {k: v for k, v in antes.items() if k != "records"}
        nuevo = json.dumps(d, indent=2)
        lineas_nuevas = len(nuevo.splitlines()) - len(texto.splitlines())
        assert lineas_nuevas == len(cambios), f"{p.name}: {lineas_nuevas} lineas nuevas para {len(cambios)} records"
        if not a.seco:
            p.write_text(nuevo, encoding="utf-8", newline="\n")
    for v, k, vrp, arch in aplicadas:
        print(f"{'SECO ' if a.seco else ''}aplica {v} {k[0]} {k[1]} vrp_mw={vrp} {CLAVE}={arch}")
    for k, motivo, problema in saltadas:
        print(f"SALTA {k}: {motivo}{' (REVISAR)' if problema else ''}")
    print(f"aplicadas {len(aplicadas)}, saltadas {len(saltadas)}, archivos {len(por_archivo)}")
    # verificador de #1318 (C3 y C5): sale con 1 sólo si hay un salto que pide revisar (record sin medición, o publicado
    # que cambió desde la medición). Un record cuyo recálculo no coincidió o sin cifra es un salto legítimo y esperado:
    # queda informado arriba y no pone rojo un reintento idempotente (aplicar-reemplazo.yml corre con set -e).
    return 1 if any(problema for _, _, problema in saltadas) else 0


if __name__ == "__main__":
    sys.exit(main())
