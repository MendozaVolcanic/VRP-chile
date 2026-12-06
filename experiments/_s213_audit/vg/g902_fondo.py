"""VG: G-901 / G-902. Censo de `alertados_sin_fondo` en los records de e956bd923 (base), por familia de sensor y directorio.

Pregunta 1 (si lo medido estuviera roto, lo vería?): el censo cuenta records con el campo y valor >0; si el campo no se escribiera,
saldría 0 igual que si no hubiera casos. Por eso reporta aparte 'campo presente' (clave existe en diag_codigo_mirova) y 'valor >0':
distingue «no hay» de «no se guardó». Control positivo: records con n_anomalous_pixels>0 y alertados_sin_fondo no nulo (el campo sí se escribe).
Pregunta 2 (instrumento muerto): si el script no leyera nada, 'records' saldría 0, y se imprime el denominador.
Denominador: todos los records de cada JSON del commit base; ventana: la que traiga cada JSON (se imprime el min y el max datetime_utc).
"""
import json, subprocess, sys, collections

BASE = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
DIRS = sys.argv[1:] or ["data/mirova_equivalent", "data/sombra_34", "data/historia_34"]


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
    return "otro:" + s


for d in DIRS:
    C = collections.defaultdict(lambda: collections.Counter())
    rango = {}
    ejemplos = collections.defaultdict(list)
    for f in ls(d):
        raw = subprocess.run(["git", "show", f"{BASE}:{f}"], cwd=REPO, capture_output=True).stdout
        j = json.loads(raw)
        recs = j["records"] if isinstance(j, dict) else j
        for r in recs:
            fm = fam(r.get("sensor"))
            c = C[fm]
            c["records"] += 1
            dt = r.get("datetime_utc")
            if dt:
                lo, hi = rango.get(fm, (dt, dt))
                rango[fm] = (min(lo, dt), max(hi, dt))
            diag = r.get("diag_codigo_mirova")
            if diag is None:
                c["sin_diag"] += 1
                continue
            c["con_diag"] += 1
            npix = diag.get("n_pix_alertados")  # no existe; se usa n_anomalous_pixels o anomaly_pixels
            na = r.get("n_anomalous_pixels") or 0
            if "alertados_sin_fondo" in diag:
                c["campo_presente"] += 1
            asf = diag.get("alertados_sin_fondo")
            ap = r.get("anomaly_pixels") or []
            tiene_alerta = (r.get("primary_cluster") is not None) or na > 0 or (diag.get("L_hot") is not None)
            if tiene_alerta:
                c["con_alertados"] += 1
            if asf is not None:
                c["asf_no_nulo"] += 1
            if asf:
                c["asf>0"] += 1
                n_alert = len(ap) if ap else na
                # npix verdadero = n_anomalous_pixels (salvo sin_fondo_modis que lo pone 0); anomaly_pixels = lista de píxeles
                if na and asf >= na:
                    c["asf_total"] += 1
                elif na and asf < na:
                    c["asf_parcial"] += 1
                else:
                    c["asf>0_na0"] += 1
                if len(ejemplos[fm]) < 6:
                    ejemplos[fm].append((f.split("/")[-1], r.get("datetime_utc"), r.get("sensor"), na, asf, r.get("vrp_mw"), diag.get("motivo_vacio")))
            if diag.get("motivo_vacio") == "fondo_no_estimado":
                c["motivo_fondo_no_estimado"] += 1
    print(f"## {d}")
    for fm in sorted(C):
        print(fm, dict(C[fm]), "ventana", rango.get(fm))
        for e in ejemplos[fm]:
            print("   ej:", e)
