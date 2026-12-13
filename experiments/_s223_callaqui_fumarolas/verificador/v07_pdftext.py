import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import fitz,sys,io,re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
d=fitz.open(_B+'fuentes/dl3/raga_793.pdf')
for p in (0,6,3):
    t=d[p].get_text(); print('=== p',p+1,len(t)); 
    for m in re.finditer(r'fumarol|Fumarol|resplandor|dos lugares|Cuadro I|XLI|1986',t):
        print(p+1,'>>',t[max(0,m.start()-250):m.end()+250].replace('\n',' '));print('--')
