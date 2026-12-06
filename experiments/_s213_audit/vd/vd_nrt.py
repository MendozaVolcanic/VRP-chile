# -*- coding: utf-8 -*-
"""VD: para una lista de pasadas (vol, 'YYYY-MM-DD HH:MM', sensor) compara la version NRT (primer commit que la guardo,
el primero con commit >= first_processed_utc) con la version final de e956bd923 (Standard si ya mejoro).
Uso: vd_nrt.py CSV_CASOS(vol,dt,sensor) SALIDA_CSV
P1: control positivo = Chaiten 2026-11-19 02:30 MODIS_TERRA (NRT y Standard tienen sha de codigo distinto: lo ve).
P2: si no hallara el record en el commit, imprime SIN_NRT y no cuenta como 'igual'."""
import sys, csv, json, subprocess, datetime as dt
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
BASE = r"D:/vrp-trabajo/temporales/s213-audit/vd/base"
REF = "e956bd923"
def resumen(r):
    pc = r.get("primary_cluster") or {}
    return {"pv": r.get("product_version"), "vrp_mw": r.get("vrp_mw"), "pc_vrp": pc.get("vrp_mw"), "dc": r.get("distance_class"),
            "n_px": r.get("n_anomalous_pixels"), "dist": r.get("final_hotspot_dist_km"), "tmax": r.get("t_max_k"),
            "sha": ((r.get("regimen") or {}).get("codigo_sha") or "")[:8], "proc": r.get("processed_utc"),
            "granule": r.get("granule"), "via": r.get("via_codigo_mirova"),
            "motivo_vacio": (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"), "fp": r.get("first_processed_utc"),
            "alt": r.get("standard_alternativo")}
def buscar(vol, when, sensor):
    d = json.load(open(f"{BASE}/data/mirova_equivalent/{vol}.json", encoding="utf-8"))
    fin = next((r for r in d["records"] if r["datetime_utc"] == when and r["sensor"] == sensor), None)
    if fin is None:
        return None, None, None
    fp = fin.get("first_processed_utc") or fin.get("processed_utc")
    t0 = (dt.datetime.strptime(fp, "%Y-%m-%dT%H:%M:%SZ") - dt.timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = f"data/mirova_equivalent/{vol}.json"
    cs = subprocess.run(["git", "-C", REPO, "log", "--reverse", f"--since={t0}", "--format=%h %cI", REF, "--", path],
                        capture_output=True, text=True).stdout.split("\n")
    for l in [x for x in cs if x.strip()][:6]:
        h, t = l.split()
        raw = subprocess.run(["git", "-C", REPO, "show", f"{h}:{path}"], capture_output=True).stdout
        if when.encode() not in raw:
            continue
        for r in json.loads(raw.decode("utf-8"))["records"]:
            if r["datetime_utc"] == when and r["sensor"] == sensor:
                return resumen(r), resumen(fin), (h, t)
    return "SIN_NRT", resumen(fin), None
if __name__ == "__main__":
    casos = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
    out = []
    for c in casos:
        nrt, fin, com = buscar(c["vol"], c["dt"], c["sensor"])
        if nrt is None:
            print("SIN_RECORD", c); continue
        if nrt == "SIN_NRT":
            print("SIN_NRT", c["vol"], c["dt"], c["sensor"]); out.append({**c, "estado": "SIN_NRT"}); continue
        print(f'{c["vol"]} {c["dt"]} {c["sensor"]} | commit {com[0]} {com[1]} | NRT pv={nrt["pv"]} vrp={nrt["vrp_mw"]} pc={nrt["pc_vrp"]} dc={nrt["dc"]} npx={nrt["n_px"]} sha={nrt["sha"]} | FINAL pv={fin["pv"]} vrp={fin["vrp_mw"]} pc={fin["pc_vrp"]} dc={fin["dc"]} npx={fin["n_px"]} sha={fin["sha"]} alt={fin["alt"]}')
        out.append({**c, "estado": "OK", "nrt": json.dumps(nrt), "final": json.dumps(fin), "commit_nrt": com[0]})
    with open(sys.argv[2], "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["vol", "dt", "sensor", "estado", "nrt", "final", "commit_nrt"], extrasaction="ignore"); w.writeheader(); w.writerows(out)
