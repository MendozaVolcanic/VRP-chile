# -*- coding: utf-8 -*-
"""S220: une las tandas del segundo intento en una carpeta por brazo, la entrada de `evaluar_swir.py contar|evaluar`.
No juzga nada ni mira el SWIR.

POR QUÉ. El segundo intento se corre por tandas de 14 días (preregistro §6) y cada tanda deja sus salidas en la rama
`s220-lab-swir/<run>`, en experiments/_s220_lab_swir/salidas/<run>/<brazo>/<Volcán>.json. El primer intento mostró
(R5FA-101, R5FA-105, R6FN-103) que una unión sin controles puede meter duplicados de otro código, noches que no están
en todos los brazos, o dejar huecos y solapes sin avisar. Aquí la unión sigue un manifiesto explícito y se detiene
ante cualquier ambigüedad.

EXIGE (cada falla va a `problemas`; con problemas no se escribe nada y la CLI sale con 2):
  1. las ventanas del manifiesto empiezan en VENTANA_INICIO, son contiguas, sin solape ni hueco;
  2. cada corrida: todos sus trabajos `reproc` en success (la CLI los consulta con gh api);
  3. cada brazo y volcán existe en cada corrida, y cada record cae en la ventana de su corrida;
  4. en cada corrida y volcán, los tres brazos tienen el mismo conjunto de claves (sensor, datetime_utc);
  5. una clave repetida es idéntica salvo processed_utc y first_processed_utc.

Uso: python experiments/_s220_lab_swir/unir_s220.py MANIFIESTO.json SALIDA
  MANIFIESTO.json: [{"run": "<id>", "ini": "AAAA-MM-DD", "fin": "AAAA-MM-DD"}, ...]
  Las ramas se bajan antes: git fetch origin "+refs/heads/s220-lab-swir/*:refs/remotes/origin/s220-lab-swir/*"
"""
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import evaluar_swir as V  # noqa: E402

BRAZOS = ("_s196_lab_sinzona", "_s196_lab_control", "_s196_lab_p250")
VOLCANES = tuple(sorted(V.VOLCANES_ZONA_A + ("PuyehueCordonCaulle",)))
IGNORAR = {"processed_utc", "first_processed_utc"}


def _clave(r):
    return (r.get("sensor"), r.get("datetime_utc"))


def unir(manifiesto, leer, trabajos_ok):
    """manifiesto: lista de {run, ini, fin}. leer(run, brazo, vol) -> lista de records o None. trabajos_ok(run) -> bool o
    None (sin dato). Devuelve (salida {brazo: {vol: [records]}}, problemas [str])."""
    problemas = []
    m = sorted(manifiesto, key=lambda x: x["ini"])
    esperado = date.fromisoformat(V.VENTANA_INICIO)
    for x in m:
        a, b = date.fromisoformat(x["ini"]), date.fromisoformat(x["fin"])
        if a != esperado:
            problemas.append("ventana de %s empieza %s; se esperaba %s (hueco o solape)" % (x["run"], a, esperado))
        if b < a:
            problemas.append("ventana de %s invertida" % x["run"])
        esperado = b + timedelta(days=1)
        ok = trabajos_ok(x["run"])
        if ok is not True:
            problemas.append("corrida %s: trabajos reproc %s" % (x["run"], "sin dato" if ok is None else
                                                                   "con alguno que no terminó en success"))
    salida = {br: {v: {} for v in VOLCANES} for br in BRAZOS}
    for x in m:
        for v in VOLCANES:
            claves = {}
            for br in BRAZOS:
                recs = leer(x["run"], br, v)
                if recs is None:
                    problemas.append("falta %s/%s en la corrida %s" % (br, v, x["run"]))
                    continue
                claves[br] = set()
                for r in recs:
                    k = _clave(r)
                    t = (r.get("datetime_utc") or "")[:10]
                    if not (x["ini"] <= t <= x["fin"]):
                        problemas.append("%s/%s %s fuera de la ventana de %s" % (br, v, k, x["run"]))
                    claves[br].add(k)
                    prev = salida[br][v].get(k)
                    if prev is not None and ({kk: vv for kk, vv in prev.items() if kk not in IGNORAR}
                                             != {kk: vv for kk, vv in r.items() if kk not in IGNORAR}):
                        problemas.append("%s/%s %s repetida con contenido distinto" % (br, v, k))
                    salida[br][v][k] = r
            if len(claves) == len(BRAZOS) and len({frozenset(c) for c in claves.values()}) != 1:
                problemas.append("%s en %s: los brazos no tienen las mismas pasadas" % (v, x["run"]))
    return {br: {v: [d[k] for k in sorted(d, key=lambda z: (z[1] or "", z[0] or ""))] for v, d in vs.items()}
            for br, vs in salida.items()}, problemas


def _leer_rama(run, brazo, vol):
    ruta = "experiments/_s220_lab_swir/salidas/%s/%s/%s.json" % (run, brazo, vol)
    r = subprocess.run(["git", "show", "origin/s220-lab-swir/%s:%s" % (run, ruta)], capture_output=True)
    if r.returncode:
        return None
    d = json.loads(r.stdout.decode("utf-8"))
    return d["records"] if isinstance(d, dict) else d


def _trabajos_ok(run):
    r = subprocess.run(["gh", "api", "--paginate", "--slurp",
                        "repos/MendozaVolcanic/VRP-chile/actions/runs/%s/jobs?per_page=100" % run],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        return None
    jobs = [j for pg in json.loads(r.stdout) for j in pg["jobs"] if j["name"].startswith("reproc")]
    return bool(jobs) and all(j["conclusion"] == "success" for j in jobs)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    a = argv or sys.argv[1:]
    man, dest = json.loads(Path(a[0]).read_text(encoding="utf-8")), Path(a[1])
    if dest.exists():
        print("la carpeta de salida ya existe: %s" % dest)
        return 2
    salida, problemas = unir(man, _leer_rama, _trabajos_ok)
    informe = {"manifiesto": man, "problemas": problemas,
               "records": {br: {v: len(r) for v, r in vs.items()} for br, vs in salida.items()}}
    print(json.dumps(informe, ensure_ascii=False, indent=1))
    if problemas:
        return 2
    for br, vs in salida.items():
        (dest / br).mkdir(parents=True)
        for v, recs in vs.items():
            (dest / br / ("%s.json" % v)).write_text(json.dumps({"records": recs}, ensure_ascii=False), encoding="utf-8")
    (dest / "informe_union.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
