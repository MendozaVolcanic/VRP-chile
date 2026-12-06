# m706: alertas MODIS de la referencia (copia del repo en e956bd923) que existen sólo en el OCR (sin fila CONS de alerta a +-120 s, mismo volcán).
# Q1: si «son 5 hoy» fuera falso (0 o 30), este conteo lo vería; Q2: control positivo: el conteo CONS/OCR totales de MODIS debe ser >0 y el match CONS-CONS consigo mismo debe dar 0 huérfanas.
import pandas as pd, subprocess, io, sys
R="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"; M="e956bd92364a2f460b7097304c1cad1003b9fc8d"
def leer(p): return pd.read_csv(io.BytesIO(subprocess.run(["git","-C",R,"show",f"{M}:{p}"],capture_output=True).stdout),low_memory=False)
cons=leer("latest_consolidado.csv"); ocr=leer("data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv")
for d in (cons,ocr):
    d["t"]=pd.to_datetime(d["Fecha_Satelite_UTC"],errors="coerce"); d["VRP_MW"]=pd.to_numeric(d["VRP_MW"],errors="coerce")
def alerta(d): 
    s=d["Tipo_Registro"].astype(str)
    return d[s.str.startswith("ALERTA") & (s!="ALERTA_SIN_GEOMETRIA_OCR") & (d["VRP_MW"]>0)]
def modis(d): return d[d["Sensor"].astype(str).str.upper().str.startswith("MODIS")]
ca=modis(alerta(cons)); oa=modis(alerta(ocr))
print("CONS MODIS alertas:",len(ca),"| OCR MODIS alertas:",len(oa),"| sensores CONS:",sorted(cons.Sensor.astype(str).unique())[:8])
def huerfanas(oa,ca,tol=120):
    out=[]
    for _,r in oa.iterrows():
        m=ca[(ca.Volcan==r.Volcan)&((ca.t-r.t).abs()<=pd.Timedelta(seconds=tol))]
        if m.empty: out.append(r)
    return pd.DataFrame(out)
h=huerfanas(oa,ca); ctrl=huerfanas(ca,ca)
print("control (CONS contra CONS) huerfanas:",len(ctrl))
for nombre,desde in (("todo el archivo",None),("desde 2026-03-01 (INICIO_DEFECTO)","2026-03-01")):
    x=h if desde is None else h[h.t>=desde]
    hh=x.t.dt.hour
    print(f"{nombre}: huerfanas OCR MODIS = {len(x)}; >=1 MW = {(x.VRP_MW>=1).sum()}; rango fechas OCR MODIS = {oa.t.min()} a {oa.t.max()}")
    print(x[["Volcan","Sensor","Fecha_Satelite_UTC","VRP_MW","Tipo_Registro"]].to_string(index=False))
print("rango CONS:",cons.t.min(),cons.t.max())
