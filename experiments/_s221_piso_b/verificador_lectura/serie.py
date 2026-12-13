import re, numpy as np, json
from PIL import Image
LIST=r'D:\vrp-trabajo\worktrees\piso_b\experiments\_s221_piso_b\lascar_2012_2013_buscar_salida.txt'
esc=[]
for l in open(LIST,encoding='utf-8',errors='replace'):
    if 'contiene_volcan=True' not in l: continue
    m=re.match(r'\s*(L[ETC]0?\d)_(\w+)_(\d{3})(\d{3})_(\d{8})_',l)
    if not m: continue
    sens,nivel,path,row,fecha=m.groups()
    esc.append((fecha,sens,path+'/'+row,l.split()[0]))
esc.sort()
print(len(esc))
conSWIR=[e for e in esc if not e[1].startswith('LT08')]
print(len(conSWIR))
# etiquetas del eje x (leidas en la imagen, panel A y B; mismas) -> fechas
etq=['12-01-2012','03-05-2012','22-07-2012','26-10-2012','30-01-2013','12-04-2013','30-05-2013','17-07-2013','03-09-2013','06-11-2013','24-12-2013','30-03-2014','18-06-2014','22-09-2014','27-12-2014','02-04-2015']
def iso(s): d,m,y=s.split('-'); return y+m+d
idx={e[0]:i for i,e in enumerate(conSWIR)}
for a,b in zip(etq[:-1],etq[1:]):
    ia=idx.get(iso(a)); ib=idx.get(iso(b))
    print(a,b,ia,ib,(ib-ia) if ia is not None and ib is not None else None)
json.dump(conSWIR,open('serie.json','w'))
