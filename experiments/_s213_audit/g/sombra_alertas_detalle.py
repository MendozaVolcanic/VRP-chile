"""Detalle de los records de la vía con alertados en data/sombra_34 (VIIRS 750 y MODIS), con L_hot, L_bk, alertados sin
fondo, t_bg y la potencia que tendría UN píxel sin fondo a la temperatura de su t_max (coef x L_hot / npix).
Uso: python sombra_alertas_detalle.py <repo> <commit>"""
import io, json, subprocess, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit = sys.argv[1:3]
git = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout
for l in git("ls-tree", commit, "data/sombra_34/").decode().splitlines():
    a = l.split("\t")[1]
    if not a.endswith(".json"): continue
    for r in json.loads(git("show", f"{commit}:{a}"))["records"]:
        s = str(r.get("sensor")); n = r.get("n_anomalous_pixels") or 0
        if r.get("via_codigo_mirova") is True and n > 0 and (s.endswith("_750") or s.startswith("MODIS")):
            d = r.get("diag_codigo_mirova") or {}
            print(a.split("/")[-1][:-5], s, r.get("datetime_utc"), "npix", n, "vrp", r.get("vrp_mw"), "L_hot", round(d.get("L_hot") or 0, 4),
                  "L_bk", round(d.get("L_bk") or 0, 4), "sin_fondo", d.get("alertados_sin_fondo"), "t_bg", r.get("t_bg_k"),
                  "t_max", r.get("t_max_k"), "dist", (r.get("primary_cluster") or {}).get("centroid_dist_km"), "dayflag", d.get("dayflag"))
