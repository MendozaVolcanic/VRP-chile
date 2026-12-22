# Fuente de la tabla de README.md. Uso, desde la raíz: python experiments/_s232_portada/cifra.py . experiments/_s232_portada
# Control: «como la auditoria», desde ceses, reproduce data/audit_continuous/latest.json del 2026-12-21 (568 de 579 pasadas).
# Recall de MIROVA -> nosotros por pasada, noche y día, con el código de la auditoría semanal.
import sys, os, json
from datetime import datetime, timezone
sys.stdout.reconfigure(encoding='utf-8')
sys.argv[2]=os.path.abspath(sys.argv[2]); R=os.path.abspath(sys.argv[1]); os.chdir(R); sys.path[:0]=[R,os.path.join(R,'scripts')]
import auto_audit_weekly as A
cm=A.cm; win=('2026-10-22','2026-12-21')
al=A.alertas_mirova(); co=A._coords_por_volcan(); fr=A.cargar_filas_referencia()
al=cm.tabla_sobre_ocr(al,tabla=(fr or [])+al); original=al
d9=A.aplicar_d9(al,A.REGLA_MINIMAS,fr)
ce,_=A.leer_ceses(); desde=A.juzga_desde(ce,datetime(2026,12,21).date())
rec,_=A.cargar_records(); via=A.fronteras_via(rec,A.encendidos_de_produccion()); fk=A.leer_frontera_k()
n=A.nuestros_por_noche(rec,win,fk,via_modis=via)
orig=A.es_pasada_diurna_descartada
elev=lambda la,lo,t:A._solar_elevation(la,lo,t)
modos={'como la auditoria':orig,'solo noche':lambda b,la,lo,t:elev(la,lo,t)>0,'solo dia':lambda b,la,lo,t:elev(la,lo,t)<=0 or orig(b,la,lo,t)}
res={}
for corte,regla,filas in ((True,'con D-9, desde ceses',d9),(True,'sin D-9, desde ceses',original),(False,'con D-9, ventana completa',d9),(False,'sin D-9, ventana completa',original)):
  for m,f in modos.items():
    A.es_pasada_diurna_descartada=f
    mir,_,_=A.noches_mirova_con_instante(filas,co,win,techo={}); pas=A.pasadas_mirova(filas,co,win)
    if corte: mir,_=A.partir_por_plataformas(mir,desde)
    mir={k:v for k,v in mir.items() if k[0] in A.VOLS}
    r=A.recall_por_pasada(mir,pas,n['pasadas'],n['vistos'],A.SENSORS,set(A.VOLS))['por_sensor']
    h=sum(round((x['recall_pasada_pct'] or 0)*x['n_pasadas']/100) for x in r.values()); t=sum(x['n_pasadas'] for x in r.values())
    a=sum(x['noches_misma_pasada'] for x in r.values()); b=sum(x['n_noches'] for x in r.values()); s=sum(x['pasadas_sin_record'] for x in r.values())
    res[f'{regla} | {m}']=dict(pasadas=f'{h}/{t}',pct=round(100*h/t,2) if t else None,noches=f'{a}/{b}',pct_noche=round(100*a/b,2) if b else None,sin_record=s,sensor={k:(x['recall_pasada_pct'],x['n_pasadas']) for k,x in r.items()})
for k,v in res.items(): print(k,v)
json.dump(res,open(os.path.join(sys.argv[2],'cifra.json'),'w'),indent=1)
