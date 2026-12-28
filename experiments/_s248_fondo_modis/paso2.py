"""Paso 2: solo meses IMPARES, noche, mismo N y caliente igual a 0,5 %. Uso: paso2.py FORMA"""
import sys,json,pickle,numpy as np
sys.path.insert(0,'C:/vrp-trabajo/temporales/s248/fondo');from reglas import reglas
O={o['id']:o for o in json.load(open('C:/vrp-trabajo/worktrees/s247-probe-bowtie/experiments/_s248_fondo_modis/objetivos.json',encoding='utf-8'))}
R=pickle.load(open('C:/vrp-trabajo/temporales/s248/fondo/grillas.pkl','rb'));n=sys.argv[1];C={};k=0;out=[]
for i in R:
    if not O[i]['mes']%2 or O[i]['luz']!='noche':continue
    d=R[i][n];al=np.zeros(d['M'].shape,bool);al[tuple(d['al'].T)]=1
    if al.sum()!=O[i]['N'] or abs(d['M'][al].sum()/O[i]['H']-1)>.005:continue
    k+=1
    for b in('M','M21'):
        for r,v in reglas(d[b],al).items():C.setdefault(f'{b} {r}',[]).append(v/O[i]['B']-1)
print(n,'pasadas',k,'reglas',len(C))
pickle.dump((C,),open(f'p2_{n}.pkl','wb'))
for r,v in sorted(C.items(),key=lambda t:-np.mean(np.abs(t[1])<.005))[:14]:v=np.array(v);print(f'   {r:26s} a 0,1 % {np.mean(abs(v)<.001):.2f}  a 0,5 % {np.mean(abs(v)<.005):.2f}  a 2 % {np.mean(abs(v)<.02):.2f}  sesgo {np.nanmedian(v):+.4f}')
