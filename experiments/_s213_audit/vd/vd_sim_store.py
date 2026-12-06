# -*- coding: utf-8 -*-
"""VD 601/602: ¿ese caso volveria a pasar con pipeline/store.py de hoy? Corre append_record REAL (no una reconstruccion) de dos arboles
en D:, sin tocar el repo: sim_base (pipeline de e956bd923) y sim_hoy (pipeline de origin/main de hoy). Cada caso siembra un JSON con la
version NRT y luego entrega la version posterior; informa que quedo guardado.
Uso: vd_sim_store.py base|hoy
P1 (si el store estuviera roto lo veria): el caso D (control positivo) debe terminar en 'standard' en ambos arboles;
   el caso C (foco que cruza el radio) debe distinguir base (acepta) de hoy (rehusa): si no, el instrumento no ve R11FY-102.
P2 (instrumento muerto): se imprime la ruta de store.py cargada y la linea 'REHUSADO'/'upgrade' que emite el propio store."""
import sys, os, json, copy, shutil, importlib
arbol = sys.argv[1]
ROOT = {"base": r"D:/vrp-trabajo/temporales/s213-audit/vd/sim_base", "hoy": r"D:/vrp-trabajo/temporales/s213-audit/vd/sim_hoy"}[arbol]
os.environ["VRP_PROFILE"] = "mirova_equivalent"
sys.path.insert(0, ROOT)
from pipeline import store
print("store cargado desde:", store.__file__, "| DATA_DIR:", store.DATA_DIR)
assert str(store.DATA_DIR).replace("\\", "/").startswith(ROOT)
TMP = r"D:/vrp-trabajo/temporales/s213-audit/vd"
def rec_de(path, when, sensor):
    d = json.load(open(path, encoding="utf-8"))
    return next(r for r in d["records"] if r["datetime_utc"] == when and r["sensor"] == sensor)
pcc_nrt = rec_de(f"{TMP}/pcc_nrt_ac90b5a16.json", "2026-11-07 06:30", "VIIRS_NOAA20")
pcc_final = rec_de(f"{TMP}/base/data/mirova_equivalent/PuyehueCordonCaulle.json", "2026-11-07 06:30", "VIIRS_NOAA20")
las_nrt = rec_de(f"{TMP}/lascar_nrt_4323fd090.json", "2026-11-08 08:00", "MODIS_AQUA")
las_final = rec_de(f"{TMP}/base/data/mirova_equivalent/Lascar.json", "2026-11-08 08:00", "MODIS_AQUA")
def correr(nombre, vol, nrt, std, inner):
    store.DATA_DIR.mkdir(parents=True, exist_ok=True)
    p = store.DATA_DIR / f"{vol}.json"
    json.dump({"volcano": vol, "updated": "", "records": [copy.deepcopy(nrt)]}, open(p, "w"), indent=2)
    print(f"\n== caso {nombre} ({arbol}): NRT pv={nrt['product_version']} vrp={nrt.get('vrp_mw')} dc={nrt.get('distance_class')} -> entrega Standard pv={std['product_version']} vrp={std.get('vrp_mw')} dc={std.get('distance_class')}")
    store.append_record(vol, copy.deepcopy(std), inner_radius_km=inner)
    d = json.load(open(p))
    r = d["records"][0]
    print(f"   guardado: pv={r['product_version']} vrp_mw={r.get('vrp_mw')} dc={r.get('distance_class')} granule={r['granule'][:30]} alt={r.get('standard_alternativo')}")
    return r["product_version"]
res = {}
res["A_PCC_1107_alerta_NRT_vs_Standard_sin_alerta(real)"] = correr("A PCC 2026-11-07 06:30 NOAA20 (records reales de git)", "PuyehueCordonCaulle", pcc_nrt, pcc_final, 20.0)
res["B_Lascar_1108_NRT_sin_alerta_vs_Standard_0.246(real)"] = correr("B Lascar 2026-11-08 08:00 Aqua (records reales)", "Lascar", las_nrt, las_final, 5.0)
# C: sintetico, alerta en ambos pero el Standard saca el foco del radio (R11FY-102): partimos del NRT real de PCC y le ponemos dc far
c_std = copy.deepcopy(pcc_nrt); c_std["product_version"] = "standard"; c_std["distance_class"] = "far"; c_std["granule"] = c_std["granule"].replace("_NRT", "")
res["C_sintetico_foco_sale_del_radio"] = correr("C SINTETICO (NRT real con alerta summit -> Standard con la misma alerta en 'far')", "PuyehueCordonCaulle", pcc_nrt, c_std, 20.0)
# D: control positivo: Standard con la misma alerta y misma clase -> debe reemplazar
d_std = copy.deepcopy(pcc_nrt); d_std["product_version"] = "standard"; d_std["vrp_mw"] = round(d_std["vrp_mw"] * 1.01, 4); d_std["granule"] = d_std["granule"].replace("_NRT", "")
res["D_control_positivo_misma_alerta"] = correr("D CONTROL (misma alerta summit, valor +1 %)", "PuyehueCordonCaulle", pcc_nrt, d_std, 20.0)
print("\nRESUMEN", arbol, json.dumps(res, ensure_ascii=False))
