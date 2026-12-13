import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import fitz,numpy as np,sys,io
from PIL import Image
from scipy import ndimage as ndi
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
d=fitz.open(_B+'fuentes/dl3/raga_793.pdf')
DPI=200
pm=d[3].get_pixmap(dpi=DPI)
a=np.array(Image.frombytes('RGB',(pm.width,pm.height),pm.samples).convert('L'))<128
# marco: filas/columnas con fracción oscura muy alta
fr=a.mean(axis=1); fc=a.mean(axis=0)
rows=np.where(fr>0.5)[0]; cols=np.where(fc>0.5)[0]
print('marco filas',rows.min(),rows.max(),'cols',cols.min(),cols.max())
y0,y1,x0,x1=rows.min(),rows.max(),cols.min(),cols.max()
# etiquetas: componentes conectados fuera del marco
def etiquetas(reg,off,eje):
    lab,n=ndi.label(ndi.binary_dilation(reg,iterations=6))
    out=[]
    for i in range(1,n+1):
        ys,xs=np.where((lab==i)&reg)
        if len(ys)<15: continue
        out.append((xs.mean()+off[1],ys.mean()+off[0],len(ys),xs.min()+off[1],xs.max()+off[1],ys.min()+off[0],ys.max()+off[0]))
    return out
top=a[y0-70:y0-4, x0:x1]; left=a[y0:y1, x0-70:x0-4]
print('TOP (x centro, y, npx, xmin,xmax,ymin,ymax):')
for e in sorted(etiquetas(top,(y0-70,x0),0)): print(' ',[round(v,1) for v in e])
print('LEFT:')
for e in sorted(etiquetas(left,(y0,x0-70),1),key=lambda t:t[1]): print(' ',[round(v,1) for v in e])
# símbolo de la cumbre en 200 dpi: abrir morfológicamente para quitar líneas finas
reg=a[1050:1200, 700:900]
op=ndi.binary_opening(reg,structure=np.ones((5,5)))
lab,n=ndi.label(op)
for i in range(1,n+1):
    ys,xs=np.where(lab==i); print('blob',i,len(ys),'centroide x %.1f y %.1f'%(xs.mean()+700,ys.mean()+1050))
