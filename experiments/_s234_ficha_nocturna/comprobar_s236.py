"""S236. ¿La enmienda de validez cambia alguna toma ya publicada? Sin red y sin escribir nada.

Uso: python experiments/_s234_ficha_nocturna/comprobar_s236.py <carpeta landsat_noche de S232>
Para cada toma publicada: si hay banda original en disco, la mide con el código de hoy y compara estado y valores; si no
la hay, dice que no se puede saber cuántos controles tenían dato. Controles del instrumento: a una toma con luz se le vacía
cada control por separado, y la corona; las 22 veces tiene que salir «sin datos». Sale 1 ante cualquier diferencia.
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from swir import noche_landsat as nl  # noqa: E402


def main():
    rec, geo = Path(sys.argv[1]) / "recortes", nl.cargar_geometria()
    tomas = json.loads((RAIZ / nl.SALIDA / "serie.json").read_text(encoding="utf-8"))["tomas"]
    malas, con, sin, luz = [], collections.Counter(), collections.Counter(), None
    for t in tomas:
        p = rec / f"{t['id']}.npz"
        if not p.exists():
            sin[t["estado"]] += 1
            continue
        d = np.load(p); m = nl.medir(d["b7"], d["b10"], geo)
        n = nl.armar_toma(t["id"], t["plataforma"], t["categoria"], t["fecha_utc"], m)
        con[n["estado"]] += 1
        luz = luz or (d if n["estado"] == "luz" else None)
        if m["n_controles"] != 21 or any(n.get(k) != v for k, v in t.items()):
            malas.append((t["id"], t["estado"], n["estado"]))
    print(f"publicadas: {len(tomas)}, sin el conteo guardado: {sum('n_controles' not in t for t in tomas)}")
    print(f"con banda original: {sum(con.values())}, diferencias: {len(malas)}; {dict(sorted(con.items()))}", malas[:5])
    print(f"sin banda original (cuántos controles tenían dato: SIN DATO): {sum(sin.values())}; {dict(sorted(sin.items()))}")
    vaciadas = 0
    for k in geo.discos:
        b7 = luz["b7"].copy(); b7[k] = np.nan
        vaciadas += nl.estado(nl.medir(b7, luz["b10"], geo)) == "sin_datos"
    tb = luz["b10"].copy(); tb[geo.corona] = np.nan
    vaciadas += nl.estado(nl.medir(luz["b7"], tb, geo)) == "sin_datos"
    print(f"control del instrumento, toma con luz y un hueco: {vaciadas} de 22 salen sin datos")
    return int(bool(malas) or vaciadas != 22)


if __name__ == "__main__":
    sys.exit(main())
