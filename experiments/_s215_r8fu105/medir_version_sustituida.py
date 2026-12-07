"""S215, decisión 13 del acta S213 (E-707): revisión de R8FU-105 con la opción conservadora de R8FU-103 vigente.

Pregunta: cuando append_record reemplaza un record (NRT -> Standard, o overwrite), el JSON no guarda la versión
sustituida. ¿Git la conserva siempre? ¿Y qué se pierde de vista en el JSON (lo que lee el tablero)?

Uso: python -I medir_version_sustituida.py <worktree> <desde_fpu> <hasta_fpu> [control]   (fechas YYYY-MM-DD, sobre
first_processed_utc; con «control» busca sólo en commits anteriores a la primera aparición: control negativo)

Método: en origin/main de hoy, cada record con first_processed_utc distinto de processed_utc tuvo una versión anterior
que el JSON ya no guarda. Se busca esa versión en el historial de git: los commits que tocan el archivo con fecha de
commit en [first_processed_utc, processed_utc] (la versión anterior tuvo que commitearse en ese tramo para que git la
tenga). Se lee el record de la misma clave en esos commits, del más antiguo al más nuevo, y se queda con el último
anterior al reemplazo. Clases:
  recuperada_nrt: git tiene la versión anterior y era NRT.
  recuperada_otra: git tiene una versión anterior distinta y no era NRT (reproceso u overwrite).
  sin_commit: ningún commit del tramo tiene la clave con otro processed_utc: la versión anterior no está en git.
Para las NRT recuperadas se compara con la Standard de hoy: medido o no, alerta, publicación en el cráter (predicado
real del store, _publica_en_crater) y la potencia del tablero (primary_cluster.vrp_mw).
"""
import io, json, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
WT, DESDE, HASTA = sys.argv[1:4]
CONTROL = len(sys.argv) > 4 and sys.argv[4] == "control"
sys.path.insert(0, WT)
from pipeline import store  # noqa: E402


def git(*a):
    return subprocess.run(["git", "-C", WT, *a], capture_output=True, check=True).stdout.decode("utf-8")


class CatFile:
    def __init__(self):
        self.p = subprocess.Popen(["git", "-C", WT, "cat-file", "--batch"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE)

    def show(self, spec):
        self.p.stdin.write((spec + "\n").encode()); self.p.stdin.flush()
        cab = self.p.stdout.readline().decode().split()
        if len(cab) < 3 or cab[1] == "missing":
            return None
        datos = self.p.stdout.read(int(cab[2])); self.p.stdout.read(1)
        return json.loads(datos)


def ep(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


cf = CatFile()
y = yaml.safe_load(git("show", "origin/main:volcanoes.yaml"))
vs = y.get("volcanoes", y) if isinstance(y, dict) else y
CARPETAS = {"mirova_equivalent": {v["name"]: v.get("inner_radius_km") for v in vs if v.get("mirova_monitored")}}
CARPETAS["sombra_34"] = {n.rsplit("/", 1)[1][:-5]: None
                         for n in git("ls-tree", "--name-only", "origin/main", "data/sombra_34/").split()
                         if n.endswith(".json")}
d0 = ep(DESDE + "T00:00:00Z"); d1 = ep(HASTA + "T23:59:59Z")
cnt = Counter(); deltas = []; ejemplos = defaultdict(list)


def alerta(x):
    return bool(x.get("n_anomalous_pixels")) and (x.get("vrp_mw") or 0) > 0


for carpeta, vols in CARPETAS.items():
    for nombre, inner in sorted(vols.items()):
        ruta = f"data/{carpeta}/{nombre}.json"
        hoy = cf.show(f"origin/main:{ruta}")
        if not hoy:
            continue
        objetivo = [r for r in hoy["records"] if r.get("first_processed_utc")
                    and r.get("first_processed_utc") != r.get("processed_utc")
                    and d0 <= ep(r["first_processed_utc"]) <= d1]
        cnt[(carpeta, "sustituidos")] += len(objetivo)
        if not objetivo:
            continue
        commits = [(int(l.split()[1]), l.split()[0]) for l in
                   git("log", "origin/main", "--format=%H %ct", f"--since={DESDE}", "--", ruta).split("\n") if l.strip()]
        commits.sort()
        porcommit = defaultdict(list)
        for r in objetivo:
            a, b = ep(r["first_processed_utc"]), ep(r["processed_utc"])
            if CONTROL:   # control negativo (A110): sólo commits ANTERIORES a la primera aparición; debe dar sin_commit
                tramo = [h for (t, h) in commits if a - 6 * 3600 <= t < a]
            else:
                tramo = [h for (t, h) in commits if a <= t <= b + 3600]
            for h in tramo:
                porcommit[h].append(r)
        previa = {}
        for h in [h for (t, h) in commits if h in porcommit]:
            dd = cf.show(f"{h}:{ruta}")
            idx = {(x.get("datetime_utc"), x.get("sensor")): x for x in dd["records"]}
            for r in porcommit[h]:
                k = (r["datetime_utc"], r["sensor"])
                x = idx.get(k)
                if x is not None and x.get("processed_utc") != r.get("processed_utc"):
                    previa[k] = x   # commits en orden: queda la última versión anterior al reemplazo
        for r in objetivo:
            k = (r["datetime_utc"], r["sensor"])
            x = previa.get(k)
            if x is None:
                cnt[(carpeta, "sin_commit")] += 1
                ejemplos[(carpeta, "sin_commit")].append((nombre, k, r["first_processed_utc"], r["processed_utc"]))
                continue
            if x.get("product_version") != "nrt" or r.get("product_version") != "standard":
                cnt[(carpeta, "recuperada_otra")] += 1
                continue
            cnt[(carpeta, "recuperada_nrt")] += 1
            mn = not (x.get("diag_codigo_mirova") or {}).get("motivo_vacio")
            ms = not (r.get("diag_codigo_mirova") or {}).get("motivo_vacio")
            if not mn or not ms:
                cnt[(carpeta, "nrt->std con alguno no medido: " + ("nrt" if not mn else "") + ("std" if not ms else ""))] += 1
                if not mn and ms and alerta(r):
                    cnt[(carpeta, "  nrt no medido -> std con alerta")] += 1
                continue
            pn = (alerta(x), store._publica_en_crater(x, inner)); ps = (alerta(r), store._publica_en_crater(r, inner))
            if pn != ps:
                cnt[(carpeta, "volteo (alerta o cráter)")] += 1
                ejemplos[(carpeta, "volteo")].append((nombre, k, pn, ps))
            elif pn[0]:
                cnt[(carpeta, "alerta en las dos (corrección de valor)")] += 1
                vn = (x.get("primary_cluster") or {}).get("vrp_mw") or 0
                vs_ = (r.get("primary_cluster") or {}).get("vrp_mw") or 0
                if pn[1]:
                    cnt[(carpeta, "  idem y publicada en el cráter")] += 1
                    deltas.append((abs(vs_ - vn) / max(vn, vs_, 1e-9), nombre, k, vn, vs_))
            else:
                cnt[(carpeta, "sin alerta en las dos")] += 1

for k in sorted(cnt):
    print(k, cnt[k])
deltas.sort(reverse=True)
n = len(deltas)
print("correcciones de valor publicadas en el cráter:", n)
for u in (0.01, 0.10, 0.25, 0.50):
    print(f"  cambio relativo de la potencia del tablero > {u:.0%}:", sum(1 for d in deltas if d[0] > u))
print("  las 10 mayores (rel, volcán, clave, NRT MW, Standard MW):")
for d in deltas[:10]:
    print("   ", round(d[0], 3), d[1], d[2], round(d[3], 3), round(d[4], 3))
for k, v in ejemplos.items():
    print(k, len(v), v[:8])
