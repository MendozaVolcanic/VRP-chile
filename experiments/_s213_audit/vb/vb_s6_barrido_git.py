# vb_s6_barrido_git.py (verificador B, S213). Ruta independiente a vb_s2/s3: en vez del campo first_processed_utc,
# cuenta los records que cada commit "Barrido de huecos ... 2026-11-30" AGREGO a su JSON (clave datetime_utc+sensor,
# comparando con el padre), y los clasifica por solar_zenith_deg del propio record (<90 = dia) y sensor MODIS.
# P1: si el barrido no hubiera publicado dia, "MODIS dia agregados" seria 0. Control positivo: agregados nocturnos de MODIS y VIIRS (>=0) se ven.
# P2: si git show fallara se imprime error (no 0 silencioso).
import json, subprocess, sys, collections
commits = "66c908cd2 ecdc4eecd c087c31d4 155ee34ee 9fa9d593b 1462e9714 00460680f 2a8ef981d 15751e38c b41eb2d91 979d76090".split()
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
def show(ref, path):
    p = subprocess.run(["git", "-C", REPO, "show", f"{ref}:{path}"], capture_output=True)
    if p.returncode != 0: raise SystemExit(f"ERROR git show {ref}:{path}: {p.stderr[:200]!r}")
    return json.loads(p.stdout.decode("utf-8"))
tot = collections.Counter(); alert = []
for c in commits:
    files = subprocess.run(["git", "-C", REPO, "diff-tree", "--no-commit-id", "--name-only", "-r", c], capture_output=True, text=True).stdout.split()
    files = [f for f in files if f.startswith("data/mirova_equivalent/")]
    assert len(files) == 1, (c, files)
    f = files[0]
    new = show(c, f); old = show(c + "^", f)
    ko = {(r["datetime_utc"], r["sensor"]) for r in old["records"]}
    for r in new["records"]:
        k = (r["datetime_utc"], r["sensor"])
        if k in ko: continue
        s = r["sensor"]; sz = r.get("solar_zenith_deg")
        fam = "MODIS" if s.upper().startswith("MODIS") else "VIIRS"
        cl = "sin_sz" if sz is None else ("dia" if sz < 90 else "noche")
        tot[(fam, cl)] += 1
        if fam == "MODIS" and cl == "dia" and (r.get("vrp_mw") or 0) > 0: alert.append((new["volcano"], s, r["datetime_utc"], r["vrp_mw"]))
    print(c, new["volcano"], "agregados:", len(new["records"]) - len(old["records"]), "(tras filtrar claves nuevas ver total)")
print(dict(tot)); print("MODIS dia con vrp>0:", len(alert)); print(alert)
