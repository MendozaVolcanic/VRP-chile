"""S254: arma el paquete de enero a agosto y lo ensaya sobre copias de lo publicado en origin/main. No escribe en data/.

POR QUÉ dos variantes. Enero a agosto hoy publica sólo pasadas de noche; el recálculo trae además las de día. Agregarlas es
publicar algo nuevo, distinto de rehacer lo que ya está, así que cada cosa se puede aprobar por separado:
  union/        todo lo recalculado (reemplaza la noche y agrega el día);
  union_noche/  sólo las pasadas que ya están publicadas.

Uso: python armar.py --union DIR_DE_LA_UNION --trabajo DIR_TEMPORAL
"""
import argparse
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "experiments" / "_s249_historia"))
import aplicar_historia as A  # noqa: E402

PERFIL, DESDE, HASTA = "_s172_retro_s251", "2026-01-01", "2026-08-31"


def git(*a):
    r = subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True)
    assert r.returncode == 0, r.stderr.decode()[:200]
    return r.stdout


def escribir_gz(ruta, obj):
    crudo = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    ruta.write_bytes(gzip.compress(crudo, mtime=0))      # sin hora dentro: mismo contenido, mismos bytes


def corre(args, salida):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
    Path(salida).write_text(r.stdout + r.stderr, encoding="utf-8", newline="\n")
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--union", required=True)
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()
    origen, t = Path(a.union), Path(a.trabajo)
    pub = t / "pub" / "data" / "mirova_equivalent"
    shutil.rmtree(t, ignore_errors=True)
    pub.mkdir(parents=True)
    # La carpeta entera: el inventario compara carpetas, y un volcán que faltara contaría como alertas borradas.
    for n in git("ls-tree", "--name-only", "origin/main:data/mirova_equivalent").decode().split():
        if n.endswith(".json") and not n.endswith("_recent.json"):
            (pub / n).write_bytes(git("show", f"origin/main:data/mirova_equivalent/{n}"))
    (t / "cons.csv").write_bytes(git("show", "origin/main:data/mirova_reference/mirova_v1_snapshot/registro_vrp_consolidado.csv"))
    shas, cuentas = set(), {}
    for nombre in ("union", "union_noche"):
        d = AQUI / nombre
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        shutil.copy(origen / "informe_union.json", d / "informe_union.json")
        for v in A.LOS_11:
            u = json.loads(gzip.decompress((origen / f"{v}.json.gz").read_bytes()))
            shas |= {r["regimen"]["codigo_sha"] for r in u["records"]}
            if nombre == "union_noche":
                ya = {A.clave(r) for r in json.loads((pub / f"{v}.json").read_text(encoding="utf-8"))["records"]}
                u["records"] = [r for r in u["records"] if A.clave(r) in ya]
            escribir_gz(d / f"{v}.json.gz", u)
            cuentas[nombre] = cuentas.get(nombre, 0) + len(u["records"])
    informe = json.loads((AQUI / "union_noche" / "informe_union.json").read_text(encoding="utf-8"))
    for v, i in informe["volcanes"].items():
        i["records"] = len(json.loads(gzip.decompress((AQUI / "union_noche" / f"{v}.json.gz").read_bytes()))["records"])
        i.pop("marcas", None)
    (AQUI / "union_noche" / "informe_union.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print("records", cuentas, "| commits", sorted(shas))
    agregados = cuentas["union"] - cuentas["union_noche"]
    for nombre, guion, union, tope in (("dia_y_noche", "aplicar_etapa2.sh", "union", agregados), ("noche", "aplicar_etapa2_noche.sh", "union_noche", 0)):
        lineas = [
            "#!/usr/bin/env bash",
            f"# S254: reemplaza enero a agosto de 2026 de los 11 volcanes con lo recalculado con las reglas de MIROVA (perfil {PERFIL}).",
            "# " + ("Reemplaza las pasadas publicadas (de noche) y AGREGA las de día, que hoy no se publican en esos meses." if tope
                    else "Reemplaza sólo las pasadas que ya se publican. No agrega las de día."),
            "# POR QUÉ: la serie mide con el método anterior hasta el 31 de agosto, y el escalón que se ve en el gráfico no es del volcán.",
            "# Lo corre .github/workflows/aplicar-reemplazo.yml en cada intento sobre origin/main fresco: es determinista y todo o nada.",
            "# VUELTA ATRÁS: aplicar_historia.py --restaurar-desde con una copia de la serie en el tag previo" +
            (f" (--max-quitados {tope})." if tope else "."),
            "set -euo pipefail",
            "AQUI=experiments/_s254_etapa2_reemplazo",
            f'python experiments/_s249_historia/aplicar_historia.py --perfil {PERFIL} --union "$AQUI/{union}" \\',
            f"  --desde {DESDE} --hasta {HASTA} --codigo-sha {','.join(sorted(shas))} \\",
            f"  --max-sin-par 0 --max-agregados {tope} --sin-rapidas \\",
            f'  --informe "$AQUI/aplicado/informe_{nombre}.json" --aplicar',
        ]
        (AQUI / guion).write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
        datos = t / nombre / "data" / "mirova_equivalent"
        shutil.copytree(pub, datos)
        e = AQUI / "ensayo" / nombre
        e.mkdir(parents=True, exist_ok=True)
        rc = corre(["experiments/_s249_historia/aplicar_historia.py", "--perfil", PERFIL, "--union", AQUI / union, "--desde", DESDE,
                    "--hasta", HASTA, "--codigo-sha", ",".join(sorted(shas)), "--max-sin-par", 0, "--max-agregados", tope,
                    "--sin-rapidas", "--datos", datos, "--informe", t / nombre / "informe.json", "--aplicar"], t / nombre / "aplicar.txt")
        assert rc == 0, (t / nombre / "aplicar.txt").read_text(encoding="utf-8")[-600:]
        corre(["experiments/_s249_historia/comparar_mirova.py", "--antes", pub, "--despues", datos, "--tabla", t / "cons.csv",
               "--desde", DESDE, "--hasta", HASTA, "--autocontrol", "--salida", t / nombre / "comp.json"], e / "comparacion.txt")
        rc = corre(["scripts/inventario_alertas_reemplazo.py", "--antes", "origin/main", "--despues-dir", t / nombre, "--carpeta",
                    "data/mirova_equivalent", "--salida", t / nombre / "inventario.json"], e / "inventario.txt")
        inv = json.loads((t / nombre / "inventario.json").read_text(encoding="utf-8"))
        # El repositorio es público: en las salidas quedan rutas relativas, no las de la máquina que armó el paquete.
        for f in (e / "inventario.txt", e / "comparacion.txt"):
            f.write_text(f.read_text(encoding="utf-8").replace(str(RAIZ) + "\\", "").replace(str(t) + "\\", ""), encoding="utf-8", newline="\n")
        print(nombre, "inventario rc", rc, "perdidas", len(inv["perdidas"]), "sin explicar", len(inv["sin_explicar"]), "nuevas",
              len(inv["nuevas"]), "| MB mayor archivo", max((datos / f"{v}.json").stat().st_size for v in A.LOS_11) // 10**6)


if __name__ == "__main__":
    main()
