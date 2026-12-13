import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import fitz
d=fitz.open(_B+'fuentes/dl3/raga_793.pdf')
print(len(d))
for p in (0,3):
    pm=d[p].get_pixmap(dpi=200); pm.save(f'{_B}verificador/ver_p{p+1}.png'); print(pm.width,pm.height)
