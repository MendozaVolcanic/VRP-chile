"""VG: G-901/G-902. Censo, sobre los JSON del commit base e956bd923, de los records PUBLICADOS CON ALERTADOS
(primary_cluster no nulo) por familia de sensor: cuántos traen la clave alertados_sin_fondo, cuántos tienen L_bk == 0
(fondo total perdido, inferible en records viejos) y cuántos tienen la marca parcial (0 < asf < n_anomalous_pixels).

Pregunta 1 (¿vería la medición el defecto si todo estuviera roto?): si la vía publicara alertados sin fondo y la clave no existiera,
'con_clave' saldría bajo y 'L_bk0' sí lo vería para el caso total; el parcial sólo se ve donde hay clave (por eso se imprime
'parcial_inobservable' = alertados con vrp>0 sin clave: ahí un parcial no se puede distinguir de «no hay»).
Pregunta 2 (instrumento muerto): se imprime el denominador (records con alertados) y la ventana, y el control positivo
(los records MODIS con motivo fondo_no_estimado, que SIEMPRE tuvieron asf == n) debe aparecer >0.
Ventana: datetime_utc min/max de lo que trae cada JSON; fecha de la primera aparición de la clave por familia.
"""
import json, subprocess, sys, collections

BASE = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
DIRS = sys.argv[1:]


def ls(d):
    out = subprocess.run(["git", "ls-tree", "--name-only", BASE, d + "/"], cwd=REPO, capture_output=True, text=True).stdout
    return [x for x in out.split("\n") if x.endswith(".json")]


def fam(s):
    s = s or ""
    if s.startswith("MODIS"):
        return "MODIS"
    if s.endswith("_750"):
        return "V750"
    if s.startswith("VIIRS"):
        return "V375"
    return "otro"


for d in DIRS:
    C = collections.defaultdict(collections.Counter)
    primera_clave = {}
    ventana = {}
    lista = collections.defaultdict(list)
    files = ls(d)
    for f in files:
        raw = subprocess.run(["git", "show", f"{BASE}:{f}"], cwd=REPO, capture_output=True).stdout
        j = json.loads(raw)
        recs = j["records"] if isinstance(j, dict) else j
        for r in recs:
            fm = fam(r.get("sensor"))
            c = C[fm]
            c["records_total"] += 1
            diag = r.get("diag_codigo_mirova") or {}
            if diag.get("motivo_vacio") == "fondo_no_estimado":
                c["control_pos_motivo_fondo_no_estimado"] += 1
            if r.get("primary_cluster") is None:
                continue
            c["con_alertados_publicados"] += 1
            dt = r.get("datetime_utc") or ""
            lo, hi = ventana.get(fm, (dt, dt))
            ventana[fm] = (min(lo, dt), max(hi, dt))
            na = r.get("n_anomalous_pixels") or 0
            clave = "alertados_sin_fondo" in diag and diag["alertados_sin_fondo"] is not None
            asf = diag.get("alertados_sin_fondo")
            if clave:
                c["con_clave"] += 1
                if fm not in primera_clave or dt < primera_clave[fm]:
                    primera_clave[fm] = dt
            else:
                c["sin_clave"] += 1
            lbk0 = diag.get("L_bk") == 0
            if lbk0:
                c["L_bk0"] += 1
                if not clave:
                    c["L_bk0_sin_clave"] += 1
            if clave and asf:
                if asf >= na:
                    c["asf_total"] += 1
                else:
                    c["asf_parcial"] += 1
                lista[fm].append((f.split("/")[-1], dt, r.get("sensor"), na, asf, r.get("vrp_mw"),
                                  (r.get("primary_cluster") or {}).get("distance_class") or r.get("distance_class")))
            if lbk0:
                lista[fm].append(("L_bk0", f.split("/")[-1], dt, r.get("sensor"), na, asf, r.get("vrp_mw"), r.get("distance_class")))
    print(f"## {d}  ({len(files)} archivos)")
    for fm in sorted(C):
        print(fm, dict(C[fm]), "ventana_alertados", ventana.get(fm), "primera_clave", primera_clave.get(fm))
        for e in lista[fm][:40]:
            print("    ", e)
