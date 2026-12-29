# -*- coding: utf-8 -*-
"""Separa por volcán lo que entregó el reproceso que comparte imágenes, para que lo lea unir_trozos.py (S249).

POR QUÉ. Cada trabajo trae muchos volcanes y puede traer noches buenas y noches a medio mirar. Una noche con una imagen que
no bajó no es una noche tranquila: si entrara a la historia, taparía lo que ya está publicado. Aquí pasan sólo los días que
`resumen.json` da por completos y el resto sale en una lista.

REGLAS.
- De cada volcán y día se usa el intento más alto en que salió completo.
- Un trabajo con `resumen.json` ilegible, o un día completo cuyo record no está en el archivo del volcán (disco lleno al
  copiar), cuenta como faltante; se avisa y se sigue con los demás.
- El mismo volcán y día completo en dos corridas distintas se rehúsa, igual que en unir_trozos.py.
- Lo que falta se mide contra lo PEDIDO (--volcanes y --ventanas, los del despacho), no contra lo que llegó: un trabajo que
  murió no deja archivo y no se notaría.

Uso:
    python experiments/_s249_compartida/separar_trozos.py --perfil <P> --volcanes <los del despacho> --ventanas <idem> \\
        --salida <carpeta vacía> <carpeta de gh run download> [<otra> ...]
    python experiments/_s180_reemplazo_via/unir_trozos.py --salida <dir> --informe <json> <carpeta de --salida>
Salida: 0 todo; 3 faltan días (igual escribe los demás y da la orden para relanzar los que faltan); 2 rehusado."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
for _p in ("_s180_reemplazo_via", "_s172_retro_paquete"):
    sys.path.insert(0, str(RAIZ / "experiments" / _p))
import plan_trozos as PT  # noqa: E402
import unir_trozos as UT  # noqa: E402

PAT = re.compile(r"^compartido-(\d+)-(\d{4}-\d\d-\d\d)_(\d{4}-\d\d-\d\d)-intento-(\d+)$")


class Rehusado(Exception):
    pass


def _seguidos(dias) -> list[list[str]]:
    """['01', '02', '05'] -> [['01', '02'], ['05']]"""
    out: list = []
    for d in sorted(dias):
        if out and (date.fromisoformat(d) - date.fromisoformat(out[-1][-1])).days == 1:
            out[-1].append(d)
        else:
            out.append([d])
    return out


def _leer(d: Path) -> tuple[str, dict]:
    """(perfil, {volcán: días completos con record en su archivo}) de un trabajo. Lo ilegible se avisa y no se usa."""
    try:
        res = json.loads((d / "resumen.json").read_text(encoding="utf-8"))
        perfil = res["perfil"]
        completos = {v: {dia for dia, x in dias.items() if x["estado"] == "completo"} for v, dias in res["volcanes"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"AVISO: {d.name}: resumen.json no se puede leer ({type(e).__name__}); el trabajo cuenta como incompleto")
        return "", {}
    for v, dias in completos.items():
        if not dias:
            continue
        try:
            con_record = {r["datetime_utc"][:10] for r in json.loads((d / f"{v}.json").read_text(encoding="utf-8"))["records"]}
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"AVISO: {d.name}: {v}.json no se puede leer ({type(e).__name__}); sus días cuentan como incompletos")
            con_record = set()
        if con_record and dias - con_record:
            print(f"AVISO: {d.name}: {v} sin records en {sorted(dias - con_record)}, dados por completos en el resumen")
        elif not con_record:
            print(f"AVISO: {d.name}: {v} sin records en el archivo")
        completos[v] = dias & con_record
    return perfil, completos


def separar(corridas, salida, perfil: str, volcanes: str, ventanas: str) -> dict:
    """Escribe <salida>/trozo-<V>-<i>-<a>_<b>-intento-<n>/<V>.json y devuelve {volcán: [días que faltan]}."""
    salida = Path(salida)
    if salida.exists() and any(salida.iterdir()):
        raise Rehusado(f"REHUSADO: {salida} no está vacía")
    pedidos = PT._ventanas(ventanas, [v.strip() for v in volcanes.split(",") if v.strip()])
    mejor: dict = {}                      # (volcán, día) -> (intento, carpeta del trabajo, corrida)
    for corrida in map(Path, corridas):
        for d in sorted(corrida.iterdir()):
            m = PAT.match(d.name)
            if not m:
                continue
            suyo, completos = _leer(d)
            if suyo and suyo != perfil:
                raise Rehusado(f"REHUSADO: {d.name} es del perfil {suyo!r}")
            for v, dias in completos.items():
                for dia in dias:
                    previo = mejor.get((v, dia))
                    if previo and previo[2] != corrida.name:
                        raise Rehusado(f"REHUSADO: {v} {dia} está completo en dos corridas ({previo[2]} y {corrida.name})")
                    if not previo or int(m[4]) > previo[0]:
                        mejor[(v, dia)] = (int(m[4]), d, corrida.name)
    grupos = defaultdict(list)
    for (v, dia), (n, d, _) in mejor.items():
        grupos[(v, n, d)].append(dia)
    for (v, n, d), dias in grupos.items():
        store = json.loads((d / f"{v}.json").read_text(encoding="utf-8"))
        for tramo in _seguidos(dias):
            destino = salida / f"trozo-{v}-{PAT.match(d.name)[1]}-{tramo[0]}_{tramo[-1]}-intento-{n}"
            destino.mkdir(parents=True)
            recs = [r for r in store["records"] if tramo[0] <= r["datetime_utc"][:10] <= tramo[-1]]
            (destino / f"{v}.json").write_text(json.dumps({**store, "records": recs}), encoding="utf-8")
    faltan = {v: [d for a, b in vs for d in UT._dias(a, b) if (v, d) not in mejor] for v, vs in pedidos.items()}
    return {v: ds for v, ds in faltan.items() if ds}


def para_relanzar(faltan: dict) -> tuple[str, str]:
    """(volcanes, ventanas) para el mismo flujo. Un día por ventana: los volcanes que perdieron la misma imagen vuelven a
    caer en el mismo trabajo y la comparten."""
    return ",".join(faltan), ",".join(f"{v}@{d}:{d}" for v, ds in faltan.items() for d in ds)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("--perfil", "--volcanes", "--ventanas", "--salida"):
        ap.add_argument(x, required=True)
    ap.add_argument("corridas", nargs="+")
    a = ap.parse_args(argv)
    try:
        faltan = separar(a.corridas, a.salida, a.perfil, a.volcanes, a.ventanas)
    except Rehusado as e:
        print(e, file=sys.stderr)
        return 2
    if not faltan:
        print("Todos los días pedidos están completos.")
        return 0
    for v, ds in faltan.items():
        print(f"FALTAN {v}: {', '.join(ds)}")
    vols, vent = para_relanzar(faltan)
    print(f"Para relanzarlos:\ngh workflow run reproc-compartido.yml -f profile={a.perfil} -f volcanoes={vols} -f ventanas={vent}")
    return 3


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
