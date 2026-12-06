"""Records de la vía con alertados y L_bk = 0 (ningún alertado con fondo: la potencia es la radiancia entera) que NO
traen la marca alertados_sin_fondo (escritos antes de S192). Por sensor, con su VRP, su clase de distancia y si son
protegidos (>= 1 MW). Busca además la fila de MIROVA (CONS y OCR del repo) a 120 s. Uso: python fondo_cero_sin_marca.py <repo> <commit>
Pregunta 2: el conteo con el campo (alertados_sin_fondo == npix) se informa al lado, para ver que el detector L_bk == 0
coincide con la marca cuando la marca existe."""
import csv, io, json, subprocess, sys
from datetime import datetime
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit = sys.argv[1], sys.argv[2]
MAIN = Path("D:/vrp-trabajo/temporales/s213-audit/main"); sys.path.insert(0, str(MAIN))
from pipeline.mirova_csv_loader import normalize_sensor, normalize_volcano_name
git = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout
fam = lambda s: "MODIS" if s.startswith("MODIS") else ("VIIRS750" if s.endswith("_750") else "VIIRS375")
t = lambda s: datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S") if len(s) >= 19 else datetime.strptime(s[:16], "%Y-%m-%d %H:%M")
ref = []
for p, src in ((MAIN / "latest_consolidado.csv", "CONS"),):
    for r in csv.DictReader(open(p, encoding="utf-8")):
        ref.append((normalize_volcano_name(r["Volcan"]), normalize_sensor(r["Sensor"]), t(r["Fecha_Satelite_UTC"]), r["VRP_MW"], r["Tipo_Registro"], src))
ocr = git("show", f"{commit}:data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv").decode("utf-8-sig")
rd = csv.DictReader(io.StringIO(ocr)); cols = rd.fieldnames
print("columnas OCR:", cols[:12])
for r in rd:
    try:
        fecha = r.get("Fecha_Satelite_UTC") or r.get("fecha_utc") or ""
        ref.append((normalize_volcano_name(r.get("Volcan", "")), normalize_sensor(r.get("Sensor", "")), t(fecha), r.get("VRP_MW"), r.get("Tipo_Registro") or r.get("tipo"), "OCR"))
    except Exception:
        continue
arch = [l.split("\t")[1] for l in git("ls-tree", commit, "data/mirova_equivalent/").decode().splitlines() if l.endswith(".json")]
out = {"sin_marca": [], "con_marca_entera": 0, "con_marca_y_Lbk0": 0}
for a in arch:
    vol = a.split("/")[-1][:-5]
    for r in json.loads(git("show", f"{commit}:{a}"))["records"]:
        d = r.get("diag_codigo_mirova") or {}; n = r.get("n_anomalous_pixels") or 0
        if r.get("via_codigo_mirova") is not True or n <= 0:
            continue
        sf = d.get("alertados_sin_fondo")
        if isinstance(sf, int):
            out["con_marca_entera"] += int(sf == n); out["con_marca_y_Lbk0"] += int(d.get("L_bk") == 0)
        elif d.get("L_bk") == 0:
            f = fam(str(r["sensor"])); tt = t(r["datetime_utc"])
            m = [(x[3], x[4], x[5]) for x in ref if x[0] == vol and x[1] == f and abs((x[2] - tt).total_seconds()) <= 120]
            out["sin_marca"].append({"volcan": vol, "sensor": r["sensor"], "utc": r["datetime_utc"], "npix": n,
                                     "vrp_mw": r.get("vrp_mw"), "clase": r.get("distance_class"),
                                     "protegido_nuestro": (r.get("vrp_mw") or 0) >= 1, "mirova_120s": m})
from collections import Counter
out["resumen_sin_marca_por_sensor"] = Counter(fam(x["sensor"]) for x in out["sin_marca"])
out["resumen_sin_marca_summit_>=1MW"] = sum(1 for x in out["sin_marca"] if x["clase"] == "summit" and x["protegido_nuestro"])
print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
