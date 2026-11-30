"""S206, R6C-105: cuánto tiempo gasta un proceso de producción del NRT buscando (CMR y, para hoy y ayer, LANCE).

Lee los logs de los jobs `process (<volcán>)` de las corridas NRT dadas (los baja con gh y los guarda en cache/).
Por proceso (job) mide, con los timestamps [diag HH:MM:SSZ] de pipeline/fetch.py:
  - ventana_s: suma de elapsed= de las líneas SEARCH_VENTANA (CMR puro, días viejos);
  - dia_s: suma de (SEARCH_START -> SEARCH_DONE) y (SEARCH_DONE -> SEARCH_GEO_DONE) de las búsquedas por día; incluye
    la consulta de hueco y el respaldo LANCE de hoy y ayer, y la búsqueda por ventana cuando cae en la primera búsqueda
    del día (cota superior del tiempo de CMR);
  - ventana_dias_s / recientes_s: dia_s partido en días de la ventana (anteriores a ayer) y hoy/ayer de la corrida;
  - paso_s: duración del paso «mirova_equivalent» según la API de GitHub.
Uso: python medir_cmr_normal.py <run_id> [<run_id> ...]
"""
import io, json, re, subprocess, sys
from datetime import datetime, timedelta
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
AQUI = Path(__file__).resolve().parent
CACHE = AQUI / "cache"
CACHE.mkdir(exist_ok=True)
REPO = "MendozaVolcanic/VRP-chile"
PAT = re.compile(r"\[diag (\d\d):(\d\d):(\d\d)Z\] (\S+)(.*)")
PAT_DIA = re.compile(r">>> .* \| (\d{4}-\d\d-\d\d)")


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def jobs(run):
    out = json.loads(gh("api", f"repos/{REPO}/actions/runs/{run}/jobs?per_page=100"))
    return [j for j in out["jobs"] if j["name"].startswith("process (")]


def log(job_id):
    f = CACHE / f"{job_id}.txt"
    if not f.exists():
        f.write_text(gh("api", f"repos/{REPO}/actions/jobs/{job_id}/logs"), encoding="utf-8")
    return f.read_text(encoding="utf-8")


def paso_s(job):
    for s in job.get("steps", []):
        if "mirova_equivalent" in s["name"] or "production" in s["name"].lower() or "Run pipeline" in s["name"]:
            if s.get("started_at") and s.get("completed_at"):
                a = datetime.fromisoformat(s["started_at"].replace("Z", "+00:00"))
                b = datetime.fromisoformat(s["completed_at"].replace("Z", "+00:00"))
                return (b - a).total_seconds(), s["name"]
    return None, None


def medir(texto, run_dia):
    hoy = run_dia
    ayer = (datetime.strptime(run_dia, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    ventana = 0.0
    dia = {"recientes": 0.0, "ventana": 0.0}
    n_err = 0
    t_ini = None
    dia_actual = None
    for linea in texto.splitlines():
        m = PAT_DIA.search(linea)
        if m:
            dia_actual = m.group(1)
        m = PAT.search(linea)
        if not m:
            continue
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        ev, resto = m.group(4), m.group(5)
        if ev == "SEARCH_VENTANA":
            e = re.search(r"elapsed=([\d.]+)s", resto)
            if e:
                ventana += float(e.group(1))
        if ev in ("SEARCH_VENTANA_ERR", "SEARCH_CMR_TIMEOUT", "SEARCH_DIA_REINTENTO", "SEARCH_STD_PARCIAL_ERROR") \
                or "503" in resto:
            n_err += 1
        if ev == "SEARCH_START":
            t_ini = t
        elif ev in ("SEARCH_DONE", "SEARCH_GEO_DONE") and t_ini is not None:
            d = t - t_ini
            if d < 0:
                d += 86400
            clave = "recientes" if dia_actual in (hoy, ayer) else "ventana"
            dia[clave] += d
            t_ini = t if ev == "SEARCH_DONE" else None
    return ventana, dia, n_err


def main(runs):
    filas = []
    for run in runs:
        info = json.loads(gh("api", f"repos/{REPO}/actions/runs/{run}"))
        run_dia = info["created_at"][:10]
        for j in jobs(run):
            if j.get("conclusion") not in ("success", "failure"):
                continue
            v, d, n_err = medir(log(j["id"]), run_dia)
            p, nombre = paso_s(j)
            filas.append({"run": run, "job": j["name"], "ventana_s": v, "dia_ventana_s": d["ventana"],
                          "dia_recientes_s": d["recientes"], "errores": n_err, "paso_s": p, "paso": nombre})
    json.dump(filas, open(AQUI / "medir_cmr_normal.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("procesos:", len(filas), "corridas:", len(runs))
    for k in ("ventana_s", "dia_ventana_s", "dia_recientes_s", "paso_s"):
        xs = sorted(f[k] for f in filas if f[k] is not None)
        if xs:
            print(f"{k}: mediana {xs[len(xs)//2]:.0f} s, p95 {xs[int(len(xs)*0.95)]:.0f} s, máx {xs[-1]:.0f} s")
    viejos = sorted(filas, key=lambda f: -(f["ventana_s"] + f["dia_ventana_s"]))[:5]
    print("mayor tiempo en días de la ventana (ventana_s + dia_ventana_s):")
    for f in viejos:
        print(" ", f["run"], f["job"], round(f["ventana_s"] + f["dia_ventana_s"]), "s; recientes",
              round(f["dia_recientes_s"]), "s; errores", f["errores"], "; paso", f["paso_s"])
    rec = sorted(filas, key=lambda f: -f["dia_recientes_s"])[:5]
    print("mayor tiempo en hoy y ayer:")
    for f in rec:
        print(" ", f["run"], f["job"], round(f["dia_recientes_s"]), "s; errores", f["errores"], "; paso", f["paso_s"])
    print("procesos con errores de búsqueda:", sum(1 for f in filas if f["errores"]))


if __name__ == "__main__":
    main(sys.argv[1:])
