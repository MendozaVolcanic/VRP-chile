import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import fitz
from PIL import Image
d=fitz.open(_B+'fuentes/dl3/raga_793.pdf')
pm=d[3].get_pixmap(dpi=300)
pm.save('p4_300.png')
im=Image.open('p4_300.png'); print(im.size)
s=300/200
def crop(name,box,rot=0):
    c=im.crop(tuple(int(v*s) for v in box))
    if rot: c=c.rotate(rot,expand=True)
    c.save(name)
crop('c_leyenda.png',(1030,1560,1450,1900),90)
crop('c_cumbre.png',(650,980,900,1230),90)
crop('c_top.png',(600,250,1450,300))
crop('c_left.png',(235,350,290,1850),270)
