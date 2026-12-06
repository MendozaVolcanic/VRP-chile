# s301_aqua_amanecer.py (VA). Por que Aqua "deja" de tener noche: su pasada de madrugada se corre y cae sobre el amanecer.
# P1: si la causa fuera un corte de NASA, no habria records Aqua de madrugada despues del 12-03; si es deriva, los hay pero con szn<=90.
# P2 control: 11-30 debe mostrar pasadas de madrugada con szn>90 (instrumento vivo). Denominador: records MODIS_AQUA de 3 volcanes, hora UTC<15, 2026-11-30..12-06.
import json, subprocess
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
for v in ["Isluga","Villarrica","Llaima","PuyehueCordonCaulle"]:
    recs = json.loads(subprocess.run(["git","-C",REPO,"show",f"e956bd923:data/mirova_equivalent/{v}.json"],capture_output=True,check=True).stdout)["records"]
    print(v)
    for r in sorted(recs, key=lambda r:r["datetime_utc"]):
        if r["sensor"]=="MODIS_AQUA" and "2026-11-30"<=r["datetime_utc"][:10]<="2026-12-06" and r["datetime_utc"][11:13]<"15":
            print("  ", r["datetime_utc"], "szn=", r.get("solar_zenith_deg"), "vrp=", r.get("vrp_mw"), "regimen=", r.get("regimen"))
