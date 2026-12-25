# -*- coding: utf-8 -*-
"""A-09 (S236, ronda 18 de Codex): después del rebase y antes del push, ¿siguen estando todas las pasadas publicadas?

POR QUÉ, COMO GEÓLOGO. Una pasada del satélite es una observación que no se repite. El NRT, los barridos y los reprocesos
escriben el mismo archivo por volcán. Si otro proceso sube mientras éste trabaja, `git pull --rebase -X theirs` mezcla los dos
JSON como texto y, en cada tramo en conflicto, se queda con el commit propio (en un rebase, «theirs» es el commit que se
vuelve a aplicar, no el remoto). Cuando las dos pasadas nuevas quedan pegadas, la ajena desaparece con el JSON válido y el
trabajo en verde: en el tablero esa noche se lee como «sin anomalía».

QUÉ HACE. Para cada JSON de records que toca el commit propio:
1. Si nadie más tocó ese archivo (lo normal: cada trabajo escribe un volcán), lo que sube es el archivo propio. No se lee
   ningún JSON: sólo se comparan identificadores de git.
2. Si otro lo tocó, une por pasada (datetime_utc, sensor) sobre la punta remota, mirando también la versión de la que partió
   el commit propio, para distinguir «lo agregó el otro» de «lo quité yo». En una clave que cambiaron los dos gana la recién
   procesada aquí. Lo que un escritor quitó a propósito (reproceso, limpieza de repetidos, cese) no revive ni se bloquea.
3. Comprueba aparte que no falte ninguna pasada de ninguno de los dos. Si falta, o algo no se puede leer, sale con 1: el
   flujo no empuja, reintenta y, si persiste, queda rojo nombrando el volcán.
Siempre parte del commit propio original, así que un reintento da lo mismo sin importar cómo quedó el intento anterior. Si el
remoto cambia entre esta comprobación y el push, git rechaza el push y el flujo repite todo.
No juzga valores ni cambia detecciones.

Uso, justo después de `git pull --rebase -X theirs origin main`:
    python scripts/validar_tras_rebase.py <commit propio antes del rebase>
Prueba: tests/test_dos_escritores_s236.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

RECORDS = re.compile(r"data/(mirova_equivalent|experimental|mirova|sombra_34)/[^/]+\.json")


def _git(*args) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def _blob(rev: str, ruta: str) -> str | None:
    """Identificador del archivo en esa versión, o None si ahí no existe."""
    linea = _git("ls-tree", rev, "--", ruta).split()
    return linea[2].decode() if linea else None


def _leer(blob: str | None) -> dict:
    d = json.loads(_git("cat-file", "blob", blob)) if blob else {"records": []}
    if not isinstance(d.get("records"), list):
        raise ValueError("el JSON no trae la lista de records")
    return d


def _por_clave(records: list) -> dict:
    grupos: dict = {}
    for r in records:
        grupos.setdefault((r["datetime_utc"], r["sensor"]), []).append(r)
    return grupos


def unir(base, propio, remoto):
    """Records de los dos escritores, en orden de fecha. `base` es la versión de la que partió el commit propio."""
    b, p, r = _por_clave(base), _por_clave(propio), _por_clave(remoto)
    salida = []
    for clave in {**r, **p}:                       # el orden del remoto y después lo nuevo propio
        if p.get(clave) == b.get(clave):           # aquí no se tocó: vale lo publicado (también si lo quitaron)
            salida += r.get(clave, [])
        elif clave in p:                           # recién procesada aquí
            salida += p[clave]
        elif r[clave] != b[clave]:                 # quitada aquí, pero el otro la cambió: ante la duda, se conserva
            salida += r[clave]
    return sorted(salida, key=lambda x: x["datetime_utc"])


def perdidas(base, propio, remoto, final) -> set:
    """Pasadas de uno de los dos escritores que no están en `final` y que el otro no quitó a propósito."""
    b, p, r, f = (set(_por_clave(x)) for x in (base, propio, remoto, final))
    return ((r - f) - (b - p)) | ((p - f) - (b - r))


def revisar(ruta: str, propio: str, remoto: str) -> bool:
    """Deja `ruta` lista en el índice si hubo que rehacerla. True = hay que rehacer el commit."""
    volcan = Path(ruta).stem
    b_base, b_propio, b_remoto, b_head = (_blob(x, ruta) for x in (propio + "^", propio, remoto, "HEAD"))
    if b_remoto in (b_base, b_propio):             # nadie más lo tocó (o dejó lo mismo): sube el propio, sin leerlo
        if b_head == b_propio:
            return False
        nuevo = _git("cat-file", "blob", b_propio) if b_propio else None
    else:
        base, mio, otro = _leer(b_base), _leer(b_propio), _leer(b_remoto)
        records = unir(base["records"], mio["records"], otro["records"])
        faltan = perdidas(base["records"], mio["records"], otro["records"], records)
        if faltan:
            raise ValueError(f"se perderían {len(faltan)} pasadas, p. ej. {sorted(faltan)[0]}")
        ajenas = len(set(_por_clave(otro["records"])) - set(_por_clave(mio["records"])))
        print(f"{volcan}: otro proceso cambió {ruta} mientras tanto; se conservan sus pasadas ({ajenas} que aquí no estaban)")
        try:
            if _leer(b_head)["records"] == records:
                return False
        except ValueError:
            pass                                   # la mezcla de texto dejó un JSON ilegible: se rehace
        total = {**otro, **mio, "records": records, "updated": max(str(otro.get("updated", "")), str(mio.get("updated", "")))}
        nuevo = json.dumps(total, indent=2).encode("utf-8")   # el formato de pipeline/store.py::_save
    if nuevo is None:
        _git("rm", "-q", "--cached", "--ignore-unmatch", "--", ruta)
        Path(ruta).unlink(missing_ok=True)
    else:
        Path(ruta).write_bytes(nuevo)
        _git("add", "--", ruta)
    print(f"{volcan}: {ruta} se rehízo por pasada, no por texto")
    return True


def main(propio: str) -> int:
    ruta = "(sin archivo)"
    try:
        remoto = _git("rev-parse", "FETCH_HEAD").decode().strip()     # la punta que acaba de bajar `git pull`
        rutas = [x for x in _git("diff", "--name-only", propio + "^", propio).decode("utf-8").splitlines()
                 if RECORDS.fullmatch(x)]
        rehacer = False
        for ruta in rutas:
            rehacer |= revisar(ruta, propio, remoto)
        if rehacer:
            # Si el rebase dejó vacío el commit propio, HEAD es el commit del otro: ése no se modifica, se agrega uno.
            vacio = _git("rev-parse", "HEAD").decode().strip() == remoto
            _git("commit", "-q", *(["-C", propio] if vacio else ["--amend", "--no-edit"]), "--allow-empty")
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        detalle = getattr(e, "stderr", None) or str(e)
        print(f"::error::{Path(ruta).stem}: no se sube, no se pudo asegurar que {ruta} conserve lo publicado: "
              f"{type(e).__name__}: {detalle if isinstance(detalle, str) else detalle.decode('utf-8', 'replace').strip()}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
