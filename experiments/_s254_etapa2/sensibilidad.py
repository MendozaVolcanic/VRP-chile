"""S254: ¿cambia algún veredicto si además se sacan las pasadas de s251/envivo/dobles.pkl?

POR QUÉ. El verificador encontró que el sellado no lee archivos .pkl, y ése trae pasadas de la ventana que la lateral «en vivo»
miró (registros dobles del mismo satélite). La lista sellada no se toca: esto se informa aparte, como sensibilidad.

Uso: python sensibilidad.py
"""
import contextlib
import io
import pickle

import leer as L

extra = set()
for volcan, _sensor, par in pickle.load(open("C:/vrp-trabajo/temporales/s251/envivo/dobles.pkl", "rb")):
    extra |= {(volcan, int(L.CM.t(x[0]).timestamp() // 60)) for x in par if L.DESDE <= x[0][:10] <= L.HASTA}
base = L.miradas()


def vista(v, h):
    return base(v, h) or any((v, int(L.CM.t(h).timestamp() // 60) + k) in extra for k in range(-2, 3))


print("pasadas de dobles.pkl en la ventana:", len(extra))
for nom, fn in (("B", L.cond_b), ("C", L.cond_c), ("D", L.cond_d)):
    a, b = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(a):
        x = fn(base)
    with contextlib.redirect_stdout(b):
        y = fn(vista)
    corto = lambda s: [ln for ln in s.getvalue().split("\n") if ln.startswith(("== D", "-- ", "   VIIRS375:", "   VIIRS750:", "   juntos", "3:", "4:", "2:"))]
    print(nom, "igual" if corto(a) == corto(b) else "CAMBIA", *corto(b), sep="\n  ")
