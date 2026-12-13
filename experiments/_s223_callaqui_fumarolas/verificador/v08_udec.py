import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import fitz,sys,io,re
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
d=fitz.open(_B+'fuentes/dl2/udec.pdf')
print(len(d))
tx=[p.get_text() for p in d]
print(sum(len(t) for t in tx))
for i,t in enumerate(tx):
    for m in re.finditer(r'Callaqui',t):
        s=t[max(0,m.start()-150):m.end()+250].replace('\n',' ')
        if re.search(r'coordenad|ubic|latitud|°|UTM|sector|sur|norte|este|oeste|cráter|fumarol',s,re.I):
            print('p',i+1,s);print('--')
