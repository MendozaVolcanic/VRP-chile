import json; from pathlib import Path; from collections import defaultdict
import numpy as np
from scipy.io import loadmat
A=Path(__file__).parent; ind=json.load(open(A/'port_resultados.json')); lot=defaultdict(dict)
S={l:loadmat(A/f'sal/{l}_sal.mat') for l in sorted({x['lote'] for x in ind})}
T=defaultdict(lambda:defaultdict(int)); dif=[]; mx=0.0; tam=defaultdict(int)
for x in ind:
    s=S[x['lote']]; k=x['k']; a=[int(v) for v in np.asarray(s['ALE'][k,0]).ravel()]; g=T[(x['familia'],x['grupo'])]
    g['n']+=1; g['alerta']+=bool(a); g['duplicados']+=len(a)!=len(set(a))
    if sorted(set(a))!=x['alertas']: g['ALERTAS_DISTINTAS']+=1; dif.append((x['familia'],x['grupo'],x['etiqueta'],a[:12],x['alertas'][:12]))
    elif a:
        n=len(a); tam['1' if n==1 else '2-4' if n<5 else '5-30' if n<31 else '>30']+=1
        g['sin_fondo_todo']+=x['sin_fondo']==n; g['sin_fondo_parte']+=0<x['sin_fondo']<n; g['negativo']+=x['vrp']<0
        if s['MASC_IGUAL'][k,0]!=1: g['MASCARA_DISTINTA']+=1; dif.append((x['etiqueta'],'mascara'))
        v=float(s['VRP'][k,0]); r=abs(v-x['vrp'])/max(abs(v),1e-9); mx=max(mx,r); g['VRP_DISTINTO']+=r>1e-9
        if r>1e-9: dif.append((x['etiqueta'],v,x['vrp']))
for k in sorted(T): print(*k,dict(T[k]))
print('total',len(ind),'con alerta',sum(g['alerta'] for g in T.values()),'por tamaño',dict(tam)); print('dif relativa max del VRP',mx); print('diferencias',len(dif)); [print(d) for d in dif[:20]]
