import numpy as np
from PIL import Image
im=np.array(Image.open('fig10_a.png').convert('RGB')).astype(int)
g=im.sum(axis=2)
# filas de rejilla: gris claro persistente entre x=1250..1900 columnas sin barras? usar mediana por fila de x 600..650
for (t,b,nom) in ((183,533,'A'),(785,1135,'B')):
    sub=g[t:b+1,:]
    filas=[]
    for y in range(t+2,b-1):
        fila=g[y,150:2190]
        frac=((fila<740)&(fila>560)).mean()
        if frac>0.5: filas.append(y)
    print(nom,'filas rejilla',filas)
