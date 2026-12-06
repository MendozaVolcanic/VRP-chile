# m702: records MODIS de la vía con px_mir_hueco_crater / px_mir_invalido_crater > 0, base e956bd923.
# Q1: si la doble saturación se perdiera siempre, ¿esto lo vería? Sí SÓLO si el campo existe (desde #1060/v1.61): se declara n con campo.
# Q2: instrumento muerto (campo ausente) daría n_con_campo=0, distinto de 0 hallazgos: se reporta n_con_campo.
# Control positivo: los registros con px_mir_invalido_crater>0 cualquiera (si 0 en todo, el campo no discrimina).
import json, subprocess, collections, sys
M="e956bd92364a2f460b7097304c1cad1003b9fc8d"
R="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
files=subprocess.run(["git","-C",R,"ls-tree","-r","--name-only",M,"data/mirova_equivalent"],capture_output=True,text=True).stdout.split()
files=[f for f in files if f.endswith(".json")]
fechas=[]; tot=collections.Counter(); keys=collections.Counter(); ejemplo=[]
for f in files:
    raw=subprocess.run(["git","-C",R,"show",f"{M}:{f}"],capture_output=True).stdout
    try: d=json.loads(raw)
    except Exception as e: print("ERR",f,e); continue
    for r in d.get("records",[]):
        s=str(r.get("sensor") or "")
        keys[s]+=1
        if "MODIS" not in s.upper() and "MOD" not in s.upper() and "MYD" not in s.upper(): continue
        tot["modis"]+=1
        dg=r.get("diag_codigo_mirova") or {}
        if "px_mir_invalido_crater" in dg:
            tot["con_campo"]+=1; fechas.append(r.get("datetime_utc"))
            if (dg.get("px_mir_invalido_crater") or 0)>0: tot["invalido>0"]+=1
            if (dg.get("px_mir_hueco_crater") or 0)>0:
                tot["hueco>0"]+=1
                if len(ejemplo)<5: ejemplo.append((f,r.get("datetime_utc"),s,dg.get("px_mir_hueco_crater"),dg.get("px_mir_invalido_crater"),r.get("vrp_mw")))
tot["sat_vacio"]=0
print("archivos",len(files)); print("ventana con campo:",min(f for f in fechas if f),max(f for f in fechas if f)); print(dict(tot)); print(keys.most_common(12)); print(ejemplo)
