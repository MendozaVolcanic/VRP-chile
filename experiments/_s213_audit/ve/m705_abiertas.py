# m705: encabezados D con ABIERTA en docs/MIROVA_DIVERGENCES.md @ e956bd923; marca de superacion en el encabezado o en las 8 lineas siguientes.
# Q1: si el catalogo tuviera 4 abiertas y no 19, el conteo lo veria (grep del encabezado). Q2: control positivo: debe listar D13 (ABIERTA documental, sin marca).
import re, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
L=open(r'D:\vrp-trabajo\temporales\s213-audit\ve\div.md',encoding='utf-8').read().split('\n')
n=0;m=0;tot=0
for i,l in enumerate(L,1):
    if re.match(r'#{2,4} D\d',l):
        tot+=1
        if 'ABIERTA' in l:
            n+=1
            ctx=' '.join(L[i-1:i+8])
            marca=bool(re.search(r'A113|RESUELTA en producci|ADOPTADA en producci|SIN VERIFICAR',ctx)) or '\u26a0\ufe0f **S1' in l
            m+=marca
            print(i, l[:58], '| marca:', marca)
print("encabezados D:",tot,"| con ABIERTA:",n,"| de ellos con marca de superacion/nota:",m)
