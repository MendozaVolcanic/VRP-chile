"""S254, controles de la condición B (S251_PREREG_D48).

1. «A repite lo que entregó el recálculo en GitHub»: en VIIRS 750 el perfil s251 no cambia nada respecto de s250.
2. «Un brazo con el cuadro agrandado 0,002 grados tiene que ganar menos que B»: si gana lo mismo, no se mide el borde exacto.
   Se corre sólo en las pasadas que B movió (sus recortes son los que quedaron en D:).

Uso: python controles_b.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import leer as L

T, D = L.T, Path("D:/claude/vrp-chile/vrp-trabajo/s254_etapa2/rec")


def identidad():
    a = L.records("main")
    gh = {(f.stem, r["datetime_utc"], r["sensor"]): r for f in (T / "orig").glob("compartido-*/*.json") if f.name != "resumen.json"
          for r in json.loads(f.read_text(encoding="utf-8"))["records"]}
    k750 = [k for k in a if k[2].endswith("_750")]
    n = lambda r: (r.get("n_anomalous_pixels"), (r.get("diag_codigo_mirova") or {}).get("reglas_mirova"))
    malos = [k for k in k750 if k not in gh or n(a[k]) != n(gh[k]) or abs((a[k].get("vrp_mw") or 0) - (gh[k].get("vrp_mw") or 0)) > 0.002]
    print(f"control 1: 750 A contra GitHub: {len(k750)} records, distintos {len(malos)}", malos[:5])


def margen():
    A, B = L.records("main"), L.records("b750")
    guardados = {(f.parent.name, f.name[len("VIIRS750__"):-4]) for f in D.glob("*/*/VIIRS750__*.npz")}
    elegidos = {k for k, r in B.items() if (k[0], r["granule"]) in guardados}
    base = T / "control_margen"
    shutil.rmtree(base, ignore_errors=True)
    orig = base / "original" / "compartido-1-2026-01-01_2026-08-31-intento-1"
    orig.mkdir(parents=True)
    dias = {}
    for v in L.V:
        rs = [B[k] for k in sorted(elegidos) if k[0] == v]
        if rs:
            dias[v] = {r["datetime_utc"][:10]: {"estado": "completo", "motivos": []} for r in rs}
            (orig / f"{v}.json").write_text(json.dumps({"volcano": v, "records": rs}), encoding="utf-8")
    (orig / "resumen.json").write_text(json.dumps({"perfil": L.PF, "volcanes": dias}), encoding="utf-8")
    solo = base / "recortes"
    for v, g in guardados:
        f, = D.glob(f"*/{v}/VIIRS750__{g}.npz")
        (solo / v).mkdir(parents=True, exist_ok=True)
        shutil.copy(f, solo / v / f.name)
    subprocess.run([sys.executable, str(L.AQUI / "b750.py"), "--recortes", str(solo), "--original", str(orig),
                    "--salida", str(base / "salida"), "--procesos", "2", "--margen-cuadro", "0.002"],
                   stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL, check=False)
    M = {}
    for f in (base / "salida").glob("medicion-*/*.json"):
        if f.name != "resumen.json" and "original750" not in str(f):
            for r in json.loads(f.read_text(encoding="utf-8"))["records"]:
                M[f.stem, r["datetime_utc"], r["sensor"]] = r
    mir, vista = L.tabla(), L.miradas()
    for nom, filtro in (("no miradas", False), ("miradas", True)):
        g = {"B": 0, "margen": 0}
        n = 0
        for k in sorted(elegidos):
            m = L.CM.buscar(mir.get((k[0], "VIIRS750"), []), L.CM.t(k[1]))
            if m is None or m[1] <= 0 or vista(k[0], k[1]) != filtro or k not in M:
                continue
            n += 1
            ga = L.CM.da_la_cifra(A[k].get("vrp_mw"), m[1])
            g["B"] += L.CM.da_la_cifra(B[k].get("vrp_mw"), m[1]) and not ga
            g["margen"] += L.CM.da_la_cifra(M[k].get("vrp_mw"), m[1]) and not ga
        print(f"control 2 {nom}: pasadas con calor movidas {n}; ganadas B {g['B']}, margen 0,002 {g['margen']}")
    print("pasadas movidas", len(elegidos), "medidas con margen", len(M))


if __name__ == "__main__":
    identidad()
    margen()
