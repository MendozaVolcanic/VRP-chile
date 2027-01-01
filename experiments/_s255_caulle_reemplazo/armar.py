"""S255: arma el paquete de Cordón Caulle (VIIRS 375) con la caja corregida y lo ensaya sobre una copia de origin/main. No escribe en data/.

POR QUÉ sólo VIIRS 375: es el único sensor que usa el rectángulo del cráter de 2011. Lo demás se deja fuera de la unión, así el
reemplazo no lo puede tocar. Lo corre .github/workflows/s255-caulle-recalculo.yml en la rama s255-caulle-recalculo, desde los recortes
guardados en GitHub: no le pide nada a NASA.

Uso: python armar.py --medido DIR (una carpeta por corrida, con sus compartido-*) --trabajo DIR_TEMPORAL
"""
import argparse
import collections
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
for _d in ("_s249_historia", "_s249_compartida", "_s180_reemplazo_via"):
    sys.path.insert(0, str(RAIZ / "experiments" / _d))
import aplicar_historia as A  # noqa: E402
import separar_trozos as S  # noqa: E402
import unir_trozos as U  # noqa: E402

V, PERFIL, DESDE, HASTA = "PuyehueCordonCaulle", "_s172_retro_s251", "2026-01-01", "2026-12-29"
VIEJA = "v375_caja_2500m_r-4000_-250_5000_8750"
# Tres diurnas de Aqua en 0 MW (2026-12-11 21:10, 2026-12-20 21:55 y 2026-12-28 20:30) ya estaban con el método anterior y siguen igual.
SIN_PAR = 3


def git(*a):
    r = subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True)
    assert r.returncode == 0, r.stderr.decode()[:200]
    return r.stdout


def corre(args, salida):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
    Path(salida).write_text(r.stdout + r.stderr, encoding="utf-8", newline="\n")
    return r.returncode


def leer(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--medido", required=True)
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()
    t = Path(a.trabajo)
    shutil.rmtree(t, ignore_errors=True)
    (t / "pub" / "data" / "mirova_equivalent").mkdir(parents=True)

    # 1. la unión
    faltan = S.separar(sorted(p for p in Path(a.medido).iterdir() if p.is_dir()), t / "trozos", PERFIL, V, f"{DESDE}:{HASTA}")
    print("días que faltan:", faltan)
    stores, informe = U.unir([t / "trozos"], PERFIL)
    u, i = stores[V], informe["volcanes"][V]
    u["records"] = [r for r in u["records"] if U.familia(r["sensor"]) == "VIIRS375"]
    i["records"], i["sensores"] = len(u["records"]), "sólo VIIRS 375"
    i.pop("marcas", None)
    d = AQUI / "union"
    shutil.rmtree(d, ignore_errors=True)
    U.escribir_gz(d / f"{V}.json.gz", u)
    (d / "informe_union.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    shas = sorted({r["regimen"]["codigo_sha"] for r in u["records"]})
    print("records", len(u["records"]), "| commits", shas)

    # 2. el guion
    args = ["--perfil", PERFIL, "--volcanes", V, "--desde", DESDE, "--hasta", HASTA, "--codigo-sha", ",".join(shas),
            "--reglas-retiradas", VIEJA, "--max-sin-par", str(SIN_PAR), "--max-agregados", "0", "--sin-rapidas"]
    (AQUI / "aplicar_caulle.sh").write_text("\n".join([
        "#!/usr/bin/env bash",
        "# S255 (D43): vuelve a medir Cordón Caulle en VIIRS 375, del 1-ene al 29-dic-2026, con el borde norte de la caja sensible en 8375 m.",
        "# POR QUÉ: con el borde en 8750 entraba una fila de más y el 2026-11-29 04:36 salía 0,891 MW; MIROVA da 0,78 y ahora sale 0,775.",
        "# Lo corre .github/workflows/aplicar-reemplazo.yml en cada intento sobre origin/main fresco: es determinista y todo o nada.",
        f"# Tope de {SIN_PAR} sin par: tres diurnas de Aqua en 0 MW que ya estaban con el método anterior y siguen como estaban.",
        "# VUELTA ATRÁS: aplicar_historia.py --volcanes PuyehueCordonCaulle --restaurar-desde con la serie del tag previo.",
        "set -euo pipefail",
        "AQUI=experiments/_s255_caulle_reemplazo",
        'python experiments/_s249_historia/aplicar_historia.py --union "$AQUI/union" \\',
        "  " + " ".join(args) + " \\",
        '  --informe "$AQUI/aplicado/informe.json" --aplicar']) + "\n", encoding="utf-8", newline="\n")

    # 3. el ensayo, sobre una copia de lo publicado
    pub, datos = t / "pub" / "data" / "mirova_equivalent", t / "ensayo" / "data" / "mirova_equivalent"
    for n in git("ls-tree", "--name-only", "origin/main:data/mirova_equivalent").decode().split():
        if n.endswith(".json") and not n.endswith("_recent.json"):
            (pub / n).write_bytes(git("show", f"origin/main:data/mirova_equivalent/{n}"))
    (t / "cons.csv").write_bytes(git("show", "origin/main:data/mirova_reference/mirova_v1_snapshot/registro_vrp_consolidado.csv"))
    shutil.copytree(pub, datos)
    e = AQUI / "ensayo"
    shutil.rmtree(e, ignore_errors=True)
    e.mkdir()
    aplicar = ["experiments/_s249_historia/aplicar_historia.py"]
    rc = corre([*aplicar, "--union", d, *args, "--datos", datos, "--informe", t / "informe.json", "--aplicar"], t / "aplicar.txt")
    print((t / "aplicar.txt").read_text(encoding="utf-8")[-1500:])
    assert rc == 0, "el ensayo se rehusó"
    inf = leer(t / "informe.json")["volcanes"][V]
    (e / "cambios.json").write_text(json.dumps(inf["cambios"], ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    # qué cambia en cada record, fuera de la marca, la hora y el commit
    antes, desp = ({A.clave(r): r for r in leer(x / f"{V}.json")["records"]} for x in (pub, datos))
    campos, ciegos = collections.Counter(), []
    for k in antes:
        x, y = antes[k], desp[k]
        if x == y:
            continue
        campos["records distintos"] += 1
        for c in set(x) | set(y):
            if c not in ("diag_codigo_mirova", "processed_utc", "regimen") and x.get(c) != y.get(c):
                campos[c] += 1
        gx, gy = A._diag(x), A._diag(y)
        for c in set(gx) | set(gy):
            if c not in ("reglas_mirova", "roi") and gx.get(c) != gy.get(c):
                campos["diag." + c] += 1
        if A.crater_ciego(x) != A.crater_ciego(y):
            ciegos.append([*k, A.crater_ciego(x), A.crater_ciego(y)])
    otros = sorted({v.name for v in pub.iterdir() if v.read_bytes() != (datos / v.name).read_bytes()})
    resumen = {"en_ventana": inf["en_ventana"], "reemplazados": inf["reemplazados"], "agregados": inf["agregados"], "sin_par": inf["sin_par"],
               "archivos_que_cambian": otros, "campos": dict(campos.most_common()), "cambian_de_crater_no_visto": ciegos,
               "cambios_visibles": len(inf["cambios"])}

    rc = corre(["experiments/_s249_historia/comparar_mirova.py", "--antes", pub, "--despues", datos, "--tabla", t / "cons.csv", "--desde", DESDE,
                "--hasta", HASTA, "--autocontrol", "--salida", t / "comp.json"], e / "comparacion.txt")
    print("comparar rc", rc)
    rc = corre(["scripts/inventario_alertas_reemplazo.py", "--antes", "origin/main", "--despues-dir", t / "ensayo", "--carpeta",
                "data/mirova_equivalent", "--salida", t / "inventario.json"], e / "inventario.txt")
    inv = leer(t / "inventario.json")
    resumen["inventario"] = {"salida": rc, **{k: inv[k] for k in ("perdidas", "sin_explicar", "nuevas")}}

    # la vuelta atrás tiene que dejar los mismos bytes
    vuelta = t / "vuelta"
    shutil.copytree(datos, vuelta)
    rc = corre([*aplicar, "--perfil", PERFIL, "--volcanes", V, "--desde", DESDE, "--hasta", HASTA, "--restaurar-desde", pub, "--datos", vuelta,
                "--informe", t / "vuelta.json", "--aplicar"], t / "vuelta.txt")
    resumen["vuelta_atras_repone_los_mismos_records"] = rc == 0 and leer(vuelta / f"{V}.json") == leer(pub / f"{V}.json")
    (e / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    for f in (e / "inventario.txt", e / "comparacion.txt"):      # el repositorio es público: rutas relativas
        f.write_text(f.read_text(encoding="utf-8").replace(str(RAIZ) + "/", "").replace(str(t) + "/", ""), encoding="utf-8", newline="\n")
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    print(json.dumps(inf["cambios"], ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main()
