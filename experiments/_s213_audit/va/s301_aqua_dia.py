# s301_aqua_dia.py (VA). P1: ¿Aqua llega de dia (szn<=90) desde 12-04? Si Aqua estuviera muerta, el conteo diurno seria 0.
# P2 control: Terra diurno debe ser 0 desde 12-02 (cese conocido) y VIIRS debe seguir; si el script estuviera muerto todo daria 0.
# Denominador: records de 11 Tier A en e956bd923, 2026-11-25..2026-12-06, por sensor y por szn>90 (noche) / <=90 (dia), y hora UTC.
import json, subprocess, collections
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
TIER_A = ["Chaiten","Copahue","Isluga","Lascar","Lastarria","Llaima","NevadosDeChillan","PlanchonPeteroa","PuyehueCordonCaulle","Tupungatito","Villarrica"]
c = collections.defaultdict(collections.Counter)
szn_aqua = {}
for v in TIER_A:
    recs = json.loads(subprocess.run(["git","-C",REPO,"show",f"e956bd923:data/mirova_equivalent/{v}.json"],capture_output=True,check=True).stdout)["records"]
    for r in recs:
        d = r["datetime_utc"][:10]
        if d < "2026-11-28": continue
        if r["sensor"] in ("MODIS_AQUA","MODIS_TERRA"):
            sz = r.get("solar_zenith_deg")
            c[(r["sensor"], "noche" if (sz is not None and sz>90) else "dia")][d] += 1
            if r["sensor"]=="MODIS_AQUA" and v=="Isluga": szn_aqua[r["datetime_utc"]] = sz
for k in sorted(c): print(k, dict(sorted(c[k].items())))
print("\nAqua en Isluga: datetime_utc -> solar_zenith (ultimos 12)")
for t in sorted(szn_aqua)[-12:]: print(t, szn_aqua[t])
