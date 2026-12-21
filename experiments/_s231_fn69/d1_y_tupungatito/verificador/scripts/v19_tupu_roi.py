import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v02_clasificar import *
import pipeline.mirova_v750_codigo as M
rec=[r for r in records('Tupungatito') if r['sensor']=='VIIRS_NOAA21_750' and r['datetime_utc']=='2026-07-31 06:24'][0]
G=geom('Tupungatito','VIIRS750'); g=G['g']
print('X0Y0 a vent: %.2f km; lado sens/anillo: 7/21 celdas de %.2f km; centro de la grilla (celda n//2)=%d'%(G['d_vent_X0'],G['paso'],G['n']//2))
vl,vo,inner=VENT['Tupungatito']
box_def=M.caja_roi('def',n=g['n'],celda_crater=G['c'],inner_km=inner,lado_sensible=7,lado_anillo=21,paso_m=g['paso'],pos_centro=G['p0'])
box_sens=M.caja_roi('sens',n=g['n'],celda_crater=G['c'],inner_km=inner,lado_sensible=7,lado_anillo=21,paso_m=g['paso'],pos_centro=G['p0'])
for p in rec['anomaly_pixels']:
    f,k=p['fila'],p['col']
    print('px (%d,%d) BT %.1f  dist X0Y0 %.2f km  zona con roi def=%d, con sens=%d'%(f,k,p['bt_k'],np.hypot(f-G['p0'][0],k-G['p0'][1])*G['paso'],box_def[f,k],box_sens[f,k]))
# NTI esperado
lam13,lam15=M.LAMBDA_M13,M.LAMBDA_M15
def nti(t13,t15):
    a=M.temperatura_a_radiancia(np.array([t13]),lam13)[0]; b=M.temperatura_a_radiancia(np.array([t15]),lam15)[0]; return (a-b)/(a+b)
bg=nti(231.04,231.04)
for t in (234.7,236.3,241.4,244.3):
    print('M13 %.1f K con M15 en 231.04: NTI %.5f contra fondo %.5f -> contraste %.5f (umbral zona2 0.003, zona1 0.02)'%(t,nti(t,231.04),bg,nti(t,231.04)-bg))
print('lambdas',lam13,lam15)
